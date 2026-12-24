"""Inclusion criteria, transformation and Table 1 statistics."""

import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm

from conftest import synthetic_prices
from src import config
from src.descriptive import change_statistics, sample_summary
from src.panel import build_panel, inclusion_failure, sample_spec

END = "2007-12-31"


def _series(start: str, end: str) -> pd.Series:
    return pd.Series(1.5, index=pd.bdate_range(start, end))


def test_inclusion_rules() -> None:
    spec = sample_spec("stocks")._replace(end=END)
    assert inclusion_failure(_series("2006-01-02", END).index, spec) is None
    assert "starts late" in inclusion_failure(_series("2006-02-01", END).index, spec)
    assert "ends early" in inclusion_failure(_series("2006-01-02", "2007-12-01").index, spec)
    gap = _series("2006-01-02", END).drop(pd.bdate_range("2006-06-01", "2006-06-15"))
    assert "gap" in inclusion_failure(gap.index, spec)
    assert "observations" in inclusion_failure(pd.DatetimeIndex([]), spec)


def test_prices_are_logged_levels_are_not_and_pegs_are_excluded() -> None:
    raw = {"euro": _series("1999-01-04", END), "china": _series("1999-01-04", END)}
    fx = build_panel(raw, "fx", end=END)
    assert list(fx.series) == ["euro"] and "china" in fx.excluded
    assert np.allclose(fx.series["euro"].x, np.log(1.5))
    levels = build_panel({"vix": _series("2004-01-01", END)}, "indicators", end=END)
    assert np.allclose(levels.series["vix"].x, 1.5)


def test_unknown_sample_and_empty_panel_fail() -> None:
    with pytest.raises(ValueError):
        sample_spec("bonds")
    with pytest.raises(ValueError):
        build_panel({"S": _series("2010-01-01", "2011-01-01")}, "stocks", end=END)


def test_statistics_of_gaussian_changes() -> None:
    changes = np.random.default_rng(0).normal(0, 0.02, 400_000)
    stats = change_statistics(np.concatenate([[0.0], np.cumsum(changes)]), 252)
    assert stats["annualised_volatility"] == pytest.approx(0.02 * np.sqrt(252), rel=0.01)
    assert abs(stats["excess_kurtosis"]) < 0.05
    assert stats["tail_ratio"] == pytest.approx(1.0, abs=0.6)
    assert abs(stats["squared_autocorrelation"]) < 0.01


def test_tail_ratio_known_value() -> None:
    changes = np.tile([1.0, -1.0], 500)
    changes[[10, 11]] = 20.0, -20.0
    stats = change_statistics(np.concatenate([[0.0], np.cumsum(changes)]), 252)
    assert stats["tail_ratio"] == pytest.approx(2 / 1000 / (2 * norm.sf(config.TAIL_SIGMAS)))


def test_short_series_is_rejected() -> None:
    with pytest.raises(ValueError):
        change_statistics(np.array([1.0, 2.0]), 252)


def test_summary_omits_volatility_of_levels() -> None:
    raw = {name: synthetic_prices(i, 1000) for i, name in enumerate(("a", "b"))}
    end = str(raw["a"].index[-1].date())
    summary = sample_summary(build_panel(raw, "indicators", start="2006-01-01", end=end))
    assert np.isnan(summary["annualised_volatility"]) and summary["total_observations"] == 2000
