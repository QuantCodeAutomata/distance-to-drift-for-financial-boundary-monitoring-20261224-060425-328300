"""Shared fixtures: synthetic panels and a cached slice of the market data."""

import os

import numpy as np
import pandas as pd
import pytest
from dotenv import load_dotenv

from data.data_loader import load_sample
from src.monitoring import Design, SampleRun, run_monitoring
from src.panel import Panel, build_panel

# sample -> (series, start, end); each slice of four or five years straddles the split date of its sample
SLICES = {
    "stocks": (["JPM", "AAPL", "XOM", "MSFT", "BA", "NVDA"], "2013-01-01", "2017-12-31"),
    "fx": (["euro", "japan", "uk", "canada", "brazil", "mexico"], "2010-01-01", "2014-12-31"),
    "crypto": (["BTC", "ETH", "LTC", "XRP", "DOGE", "ZEC"], "2019-01-01", "2024-12-31"),
    "indicators": (["vix", "baa_spread", "aaa_spread", "term_10y2y", "breakeven_5y"], "2012-01-01", "2016-12-31"),
}
# windows shortened in proportion to the short slice
SLICE_DESIGN = Design(horizon=60, follow_up=240, burn_in=80, min_history=80, window_days=365, min_values=20)


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "market_data: needs the API keys and downloads a slice of the data")


def synthetic_prices(seed: int, length: int = 3500, volatility: float = 0.01) -> pd.Series:
    """Geometric random walk with clustered volatility on business days from 2006."""
    rng = np.random.default_rng(seed)
    scale = volatility * np.exp(np.convolve(rng.normal(0, 0.15, length + 49), np.ones(50) / 7, mode="valid"))
    dates = pd.bdate_range("2006-01-02", periods=length)
    return pd.Series(100 * np.exp(np.cumsum(rng.standard_normal(length) * scale)), index=dates)


@pytest.fixture(scope="session")
def synthetic_panel() -> Panel:
    """Six synthetic stock series from 2006 to 2019."""
    raw = {f"S{i}": synthetic_prices(i) for i in range(6)}
    return build_panel(raw, "stocks", end=str(raw["S0"].index[-1].date()))


@pytest.fixture(scope="session")
def synthetic_run(synthetic_panel: Panel) -> SampleRun:
    return run_monitoring(synthetic_panel)


@pytest.fixture(scope="session")
def market_runs(request: pytest.FixtureRequest) -> dict[str, SampleRun]:
    """Pipeline runs on the market-data slices, downloaded once and kept in the pytest cache."""
    load_dotenv()
    if not (os.environ.get("DATALOADER_API_KEY") and os.environ.get("MASSIVE_API_KEY")):
        pytest.skip("DATALOADER_API_KEY and MASSIVE_API_KEY are not set")
    cache = request.config.cache.mkdir("market_slices")
    runs = {}
    for sample, (names, start, end) in SLICES.items():
        path = cache / f"{sample}_{start}_{end}_{len(names)}.csv"
        if not path.exists():
            data, _ = load_sample(sample, names=names, start=start, end=end)
            pd.DataFrame(data).to_csv(path, index_label="date")
        table = pd.read_csv(path, index_col="date", parse_dates=True)
        raw = {name: table[name].dropna() for name in table.columns}
        runs[sample] = run_monitoring(build_panel(raw, sample, start=start, end=end), design=SLICE_DESIGN)
    return runs
