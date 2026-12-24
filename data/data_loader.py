"""Market data for the four samples of Section 4.1.

Stock and cryptocurrency bars come from the QuantX Dataloader, term spreads from Massive
Treasury yields, exchange rates and the other indicators from FRED, and cryptocurrency
histories that the Dataloader does not cover from Yahoo Finance. Downloads are cached
outside the repository.
"""

import hashlib
import io
import json
import logging
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf
from dotenv import load_dotenv

from src import config
from src.panel import clean_prices, inclusion_failure, sample_spec

API_ROOT = "https://quantx-api.limex.pro/apis/dataloader"
MASSIVE_ROOT = "https://api.massive.com"
FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
BATCH_SIZE = 15  # tickers per request; batches are split by ticker, never by date
MAX_PARALLEL = 4  # concurrent requests
PRICE_DECIMALS = 8  # keeps small dividend-adjusted and crypto prices from rounding
RETRY_STATUSES = {429, 500, 502, 503, 504}
CACHE_DIR = Path(tempfile.gettempdir()) / "distance_to_drift_cache"

logger = logging.getLogger(__name__)


class DataError(RuntimeError):
    """A failed request, missing credentials or a response without the expected data."""


def _key(name: str) -> str:
    load_dotenv()
    value = os.environ.get(name)
    if not value:
        raise DataError(f"{name} must be set")
    return value


def _send(method: str, url: str, **kwargs) -> requests.Response:
    """Send a request, retrying transient statuses with exponential backoff."""
    for attempt in range(4):
        response = requests.request(method, url, **kwargs)
        if response.status_code not in RETRY_STATUSES or attempt == 3:
            break
        time.sleep(float(response.headers.get("Retry-After") or 3 * 2**attempt))
    return response


def _dataloader(method: str, route: str, body: dict | None = None) -> dict:
    headers = {"Authorization": f"Bearer {_key('DATALOADER_API_KEY')}"}
    if route == "/fetch-ohlcvs":
        headers["X-Massive-Api-Key"] = _key("MASSIVE_API_KEY")
    # Market data: QuantX Dataloader — https://quantx.limex.pro/
    #
    # Price history in this project is loaded through the QuantX Dataloader, a
    # research-ready market-data service available through a REST API and as an
    # MCP server for AI agents. It is built on market data from Massive
    # (https://massive.com/) and prepares every stock history for backtesting:
    #   - prices adjusted for dividends, ready for total-return research;
    #   - one continuous history when a company changes its ticker;
    #   - clean separation when a ticker has belonged to different companies;
    #   - careful corporate-action handling and fine-grained data polishing.
    #
    # Get your DATALOADER_API_KEY at https://quantx.limex.pro/ and your
    # MASSIVE_API_KEY at https://massive.com/.
    response = _send(method, API_ROOT + route, json=body, headers=headers, timeout=900)
    if response.status_code != 200:
        raise DataError(f"{route}: HTTP {response.status_code}: {response.text[:300]}")
    return response.json()


def _wide_bars(answer: dict, request: dict, batch: int) -> pd.DataFrame:
    """The wide table of one answer: inline rows, or one CSV export when stored."""
    result = answer["result"]
    if not result.get("data_stored"):
        return pd.DataFrame(result["ohlcv_df"]["rows"])
    export = _dataloader("POST", "/save-dataframe", {
        "result_id": result["result_id"],
        "ticker": f"batch{batch}",  # a file label: the export holds every ticker
        "dataset_name": "ohlcv",
        "timeframe": request["timeframe"],
        "start_date": request["start_date"],
        "end_date": request["end_date"],
        "file_format": "csv",
        "data_kind": "ohlcv",
    })
    link = _dataloader("GET", f"/artifacts/{export['result']['artifact_id']}/download")
    # Signed link: plain GET without credentials; never logged or stored.
    csv = requests.get(link["result"]["url"], timeout=600)
    csv.raise_for_status()
    return pd.read_csv(io.BytesIO(csv.content))


def _closes(wide: pd.DataFrame, detail: dict) -> pd.Series:
    """Daily closes of one ticker, indexed by trading date."""
    ticker, alias = detail["ticker"], detail.get("alias") or ""
    by_lower = {column.lower(): column for column in wide.columns}
    # Inline answers name columns by ticker, CSV exports in lower case (by ticker or alias).
    for name in (f"{ticker}_close", f"{alias}_close", "close"):
        column = by_lower.get(name.lower())
        if column:
            break
    else:
        raise DataError(f"{ticker}: no close column in the answer")
    stamps = pd.to_datetime(wide["timestamp"], utc=True)
    # Crypto bars are stamped at midnight UTC, stock bars at midnight New York time.
    if not ticker.startswith("X:"):
        stamps = stamps.dt.tz_convert("America/New_York")
    closes = pd.Series(wide[column].to_numpy(), index=pd.DatetimeIndex(stamps.dt.date), dtype=float)
    return closes.dropna()


def _load_batch(request: dict, batch: int) -> tuple[dict[str, pd.Series], list[dict]]:
    try:
        answer = _dataloader("POST", "/fetch-ohlcvs", request)
    except DataError as error:
        # A request for a single ticker without any bars fails as a whole.
        if len(request["tickers"]) == 1 and "empty dataset" in str(error):
            return {}, [{"ticker": request["tickers"][0], "error": {"message": str(error)}}]
        raise
    details = answer["result"].get("ticker_details") or []
    loaded = [d for d in details if not d.get("error")]
    wide = _wide_bars(answer, request, batch) if loaded else pd.DataFrame()
    return {d["ticker"]: _closes(wide, d) for d in loaded}, details


def _cache_path(label: str, payload: dict) -> Path:
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{label}-{digest}.csv"


def _write_table(path: Path, series: dict[str, pd.Series]) -> None:
    pd.DataFrame(series).to_csv(path, index_label="date")


def _read_table(path: Path) -> dict[str, pd.Series]:
    table = pd.read_csv(path, index_col="date", parse_dates=True)
    return {name: table[name].dropna() for name in table.columns}


def load_dataloader_closes(
    tickers: list[str], start: str, end: str, identity_date: str | None = None
) -> tuple[dict[str, pd.Series], dict]:
    """Dividend-adjusted daily closes from ``POST /fetch-ohlcvs``.

    Returns the closes by ticker and the provenance of every requested ticker
    (``data_source``, warnings or error message). Stocks are requested in batches,
    prefixed symbols one by one because they are loaded exactly as given.
    """
    request = {
        "timeframe": "1d", "start_date": start, "end_date": end, "source": "massive",
        "adjust_dividends": True, "identity_date": identity_date or end, "price_decimals": PRICE_DECIMALS,
    }
    path = _cache_path("bars", {**request, "tickers": sorted(tickers)})
    meta_path = path.with_suffix(".json")
    if path.exists() and meta_path.exists():
        return _read_table(path), json.loads(meta_path.read_text())
    size = 1 if all(t.startswith("X:") for t in tickers) else BATCH_SIZE
    batches = [tickers[i:i + size] for i in range(0, len(tickers), size)]
    with ThreadPoolExecutor(MAX_PARALLEL) as pool:
        results = list(pool.map(
            lambda item: _load_batch({**request, "tickers": list(item[1])}, item[0]), enumerate(batches)
        ))
    closes, meta = {}, {}
    for batch_closes, details in results:
        closes.update(batch_closes)
        for detail in details:
            meta[detail["ticker"]] = {
                "data_source": detail.get("data_source"),
                "warnings": detail.get("warnings"),
                "error": (detail.get("error") or {}).get("message"),
            }
    if not closes and not all(t.startswith("X:") for t in tickers):
        raise DataError(f"No ticker loaded: {meta}")
    _write_table(path, closes)
    meta_path.write_text(json.dumps(meta, default=str))
    return closes, meta


def load_fred_series(series_id: str, start: str, end: str) -> pd.Series:
    """One FRED series between ``start`` and ``end`` as published by FRED."""
    path = _cache_path(series_id, {"id": series_id, "start": start, "end": end})
    if path.exists():
        return _read_table(path)[series_id]
    response = _send("GET", FRED_CSV_URL, params={"id": series_id, "cosd": start, "coed": end}, timeout=60)
    if response.status_code != 200:
        raise DataError(f"FRED {series_id}: HTTP {response.status_code}")
    table = pd.read_csv(io.StringIO(response.text), index_col=0, parse_dates=True)
    if series_id not in table.columns:
        raise DataError(f"FRED {series_id}: unexpected columns {list(table.columns)}")
    values = pd.to_numeric(table[series_id], errors="coerce").dropna()
    if values.empty:
        raise DataError(f"FRED {series_id}: no observations")
    _write_table(path, {series_id: values})
    return values


def load_treasury_yields(start: str, end: str) -> pd.DataFrame:
    """Daily constant-maturity Treasury yields (percent) from Massive, all pages."""
    path = _cache_path("treasury", {"start": start, "end": end})
    if path.exists():
        return pd.DataFrame(_read_table(path))
    headers = {"Authorization": f"Bearer {_key('MASSIVE_API_KEY')}"}
    url = f"{MASSIVE_ROOT}/fed/v1/treasury-yields?date.gte={start}&date.lte={end}&limit=1000&sort=date.asc"
    rows, seen = [], set()
    while url and url not in seen:
        seen.add(url)
        response = _send("GET", url, headers=headers, timeout=60)
        if response.status_code != 200:
            raise DataError(f"Treasury yields: HTTP {response.status_code}: {response.text[:200]}")
        payload = response.json()
        rows.extend(payload["results"])
        url = payload.get("next_url")
    if not rows:
        raise DataError("Treasury yields: empty result")
    table = pd.DataFrame(rows).set_index("date")
    table.index = pd.to_datetime(table.index)
    _write_table(path, {column: table[column] for column in table.columns})
    return table


def load_yahoo_closes(symbols: list[str], start: str, end: str) -> dict[str, pd.Series]:
    """Daily closes from Yahoo Finance by symbol; symbols without data are omitted."""
    path = _cache_path("yahoo", {"symbols": sorted(symbols), "start": start, "end": end})
    if path.exists():
        return _read_table(path)
    end_exclusive = str((pd.Timestamp(end) + pd.Timedelta(days=1)).date())
    table = yf.download(symbols, start=start, end=end_exclusive, auto_adjust=True, progress=False)["Close"]
    closes = {s: table[s].dropna() for s in symbols if s in table and table[s].notna().any()}
    if not closes:
        raise DataError("Yahoo Finance returned no data")
    _write_table(path, closes)
    return closes


def _load_stocks(tickers: list[str], start: str, end: str) -> tuple[dict, dict]:
    """Stock closes; tickers in ``config.STOCK_IDENTITY_DATES`` are identified on that date."""
    dated = {t: d for t, d in config.STOCK_IDENTITY_DATES.items() if t in tickers}
    closes, meta = load_dataloader_closes([t for t in tickers if t not in dated], start, end)
    for ticker, identity_date in dated.items():
        extra_closes, extra_meta = load_dataloader_closes([ticker], start, end, identity_date)
        closes.update(extra_closes)
        meta.update(extra_meta)
    sources = {t: f"dataloader:{m['data_source']}" for t, m in meta.items() if t in closes}
    failures = {t: m["error"] for t, m in meta.items() if m["error"]}
    return closes, {"sources": sources, "failures": failures}


def _load_crypto(coins: list[str], start: str, end: str) -> tuple[dict, dict]:
    """Dataloader bars; coins whose Massive history is incomplete are taken from Yahoo Finance."""
    spec = sample_spec("crypto")._replace(start=start, end=end)
    bars, meta = load_dataloader_closes([f"X:{c}USD" for c in coins], start, end)
    closes, sources, replaced = {}, {}, {}
    for coin in coins:
        symbol = f"X:{coin}USD"
        if symbol in bars:
            values = clean_prices(bars[symbol], spec)
            reason = inclusion_failure(pd.DatetimeIndex(values.index), spec)
        else:
            reason = "no Massive bars"
        if reason is None:
            closes[coin], sources[coin] = bars[symbol], f"dataloader:{meta[symbol]['data_source']}"
        else:
            replaced[coin] = reason
    if replaced:
        yahoo = load_yahoo_closes([f"{c}-USD" for c in replaced], start, end)
        for coin in replaced:
            if f"{coin}-USD" in yahoo:
                closes[coin], sources[coin] = yahoo[f"{coin}-USD"], "yahoo"
    return closes, {"sources": sources, "failures": {}, "massive_incomplete": replaced}


def load_crypto_yahoo(coins: list[str], start: str, end: str) -> dict[str, pd.Series]:
    """Daily closes of crypto-assets from Yahoo Finance, the source named in Section 4.1."""
    yahoo = load_yahoo_closes([f"{c}-USD" for c in coins], start, end)
    return {coin: yahoo[f"{coin}-USD"] for coin in coins if f"{coin}-USD" in yahoo}


def _load_fx(names: list[str], start: str, end: str) -> tuple[dict, dict]:
    ids = dict(config.FX_SERIES)
    with ThreadPoolExecutor(MAX_PARALLEL) as pool:
        values = list(pool.map(lambda n: load_fred_series(ids[n], start, end), names))
    return dict(zip(names, values)), {"sources": {n: "fred" for n in names}, "failures": {}}


def _load_indicators(names: list[str], start: str, end: str) -> tuple[dict, dict]:
    fred_ids = dict(config.FRED_INDICATORS)
    spreads = {name: (long, short) for name, long, short in config.MASSIVE_TERM_SPREADS}
    closes, sources = {}, {}
    for name in names:
        if name in spreads:
            yields = load_treasury_yields(start, end)
            long, short = spreads[name]
            closes[name] = (yields[long] - yields[short]).dropna().round(4)
            sources[name] = "massive:treasury-yields"
        else:
            closes[name] = load_fred_series(fred_ids[name], start, end)
            sources[name] = "fred"
    return closes, {"sources": sources, "failures": {}}


def series_names(sample: str) -> list[str]:
    """Names of all candidate series of a sample, before the inclusion criteria."""
    names = {
        "stocks": list(config.STOCK_TICKERS),
        "crypto": list(config.CRYPTO_TICKERS),
        "fx": [name for name, _ in config.FX_SERIES],
        "indicators": [name for name, *_ in config.FRED_INDICATORS + config.MASSIVE_TERM_SPREADS],
    }
    return names[sample]


def load_sample(
    sample: str, names: list[str] | None = None, start: str | None = None, end: str | None = None
) -> tuple[dict[str, pd.Series], dict]:
    """Daily prices (levels for indicators) of one sample and their provenance.

    ``names``, ``start`` and ``end`` restrict the load to a slice; by default the
    full sample of Section 4.1 is loaded. Returns the series by name and a dict
    with ``sources`` (source of each series), ``failures`` (series without data)
    and, for crypto, ``massive_incomplete`` (reason for using Yahoo Finance).
    """
    spec = sample_spec(sample)
    loaders = {"stocks": _load_stocks, "crypto": _load_crypto, "fx": _load_fx, "indicators": _load_indicators}
    closes, meta = loaders[sample](list(names or series_names(sample)), start or spec.start, end or spec.end)
    logger.info("%s: loaded %d series", sample, len(closes))
    return closes, meta
