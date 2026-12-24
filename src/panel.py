"""Sample definitions, inclusion criteria and the monitored series X_t (Section 4.1)."""

from typing import NamedTuple

import numpy as np
import pandas as pd

from src import config


class SampleSpec(NamedTuple):
    """Window, transformation and evaluation split of one data sample."""

    name: str
    start: str
    end: str
    log: bool
    split: str
    annualisation: int


class Series(NamedTuple):
    """One monitored series: observation dates and X_t (log price or raw level)."""

    dates: np.ndarray
    x: np.ndarray


class Panel(NamedTuple):
    """Series of one sample that pass the inclusion criteria, and the reasons for the rest."""

    spec: SampleSpec
    series: dict[str, Series]
    excluded: dict[str, str]


def sample_spec(sample: str) -> SampleSpec:
    """Return the window, transformation and split of ``sample`` (Sections 4.1 and 4.2)."""
    specs = {
        "stocks": (config.STOCKS_START, True, config.STOCKS_SPLIT, config.ANNUALISATION_DAYS),
        "fx": (config.FX_START, True, config.FX_SPLIT, config.ANNUALISATION_DAYS),
        "crypto": (config.CRYPTO_START, True, config.CRYPTO_SPLIT, config.ANNUALISATION_DAYS_CRYPTO),
        "indicators": (config.INDICATORS_START, False, config.INDICATORS_SPLIT, config.ANNUALISATION_DAYS),
    }
    if sample not in specs:
        raise ValueError(f"Unknown sample {sample!r}; expected one of {config.SAMPLES}")
    start, log, split, annualisation = specs[sample]
    return SampleSpec(sample, start, config.SAMPLE_END, log, split, annualisation)


def clean_prices(values: pd.Series, spec: SampleSpec) -> pd.Series:
    """Sort by date, restrict to the window and drop missing (and, for prices, non-positive) values."""
    cleaned = pd.to_numeric(values, errors="coerce").dropna().sort_index()
    cleaned = cleaned[(cleaned.index >= spec.start) & (cleaned.index <= spec.end)]
    if spec.log:
        cleaned = cleaned[cleaned > 0]
    if cleaned.index.has_duplicates:
        raise ValueError("Duplicate observation dates in a series")
    return cleaned


def inclusion_failure(dates: pd.DatetimeIndex, spec: SampleSpec) -> str | None:
    """Reason why a series with these observation dates is excluded, or None (Section 4.1)."""
    if len(dates) < config.MIN_SERIES_OBS:
        return f"only {len(dates)} observations"
    if (dates[0] - pd.Timestamp(spec.start)).days > config.EDGE_TOLERANCE_DAYS:
        return f"starts late ({dates[0].date()})"
    if (pd.Timestamp(spec.end) - dates[-1]).days > config.EDGE_TOLERANCE_DAYS:
        return f"ends early ({dates[-1].date()})"
    longest_gap = int(dates.to_series().diff().dt.days.max())
    if longest_gap > config.MAX_GAP_DAYS:
        return f"gap of {longest_gap} days"
    return None


def build_panel(raw: dict[str, pd.Series], sample: str, start: str | None = None, end: str | None = None) -> Panel:
    """Apply the inclusion criteria and the transformation X_t to price or level series.

    ``raw`` maps a series name to prices (levels for indicators) indexed by date.
    ``start`` and ``end`` replace the sample window when a slice is studied.
    """
    spec = sample_spec(sample)
    spec = spec._replace(start=start or spec.start, end=end or spec.end)
    included, excluded = {}, {}
    for name, values in raw.items():
        if sample == "fx" and name in config.EXCLUDED_FX:
            excluded[name] = "fixed or managed exchange rate"
            continue
        cleaned = clean_prices(values, spec)
        reason = inclusion_failure(pd.DatetimeIndex(cleaned.index), spec)
        if reason:
            excluded[name] = reason
            continue
        x = cleaned.to_numpy(dtype=float)
        included[name] = Series(cleaned.index.to_numpy(), np.log(x) if spec.log else x)
    if not included:
        raise ValueError(f"No series of sample {sample!r} passes the inclusion criteria")
    return Panel(spec, included, excluded)
