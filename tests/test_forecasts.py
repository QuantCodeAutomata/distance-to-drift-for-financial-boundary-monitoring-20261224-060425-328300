"""Equation (8), Proposition 3, Distance to Drift, within-cycle forecasts and the alert rule."""

import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm

from src import config
from src.alerts import alert_summary
from src.forecasts import (
    alert_records,
    crossing_probability,
    cycle_forecasts,
    cycle_path,
    distance_to_drift,
    first_exit,
    timing_horizon,
)
from src.monitoring import SampleRun, cycle_boundaries


def test_crossing_probability_formula_and_monotonicity() -> None:
    y, boundary, sigma, h = 0.05, 0.20, 0.02, 30
    scale = sigma * np.sqrt(h)
    edge = boundary + config.BETA * sigma
    expected = 2 * norm.cdf(-(edge - y) / scale) + 2 * norm.cdf(-(edge + y) / scale)
    assert crossing_probability(y, boundary, sigma, h) == pytest.approx(expected)
    probabilities = [float(crossing_probability(v, boundary, sigma, h)) for v in (0.0, 0.05, 0.10, 0.19)]
    assert probabilities == sorted(probabilities)
    assert crossing_probability(y, boundary, sigma, 60) > crossing_probability(y, boundary, sigma, 5)
    assert crossing_probability(-y, boundary, sigma, h) == pytest.approx(expected)
    assert crossing_probability(0.2, 0.2, 1.0, 60) == 1.0


def test_timing_horizon_inverts_one_boundary_probability() -> None:
    y, boundary, sigma = -0.05, 0.25, 0.02
    for p in (0.25, 0.5, 0.75):
        h = timing_horizon(y, boundary, sigma, p)
        distance = boundary + config.BETA * sigma - abs(y)
        assert 2 * norm.cdf(-distance / (sigma * np.sqrt(h))) == pytest.approx(p)
    assert timing_horizon(y, boundary, sigma, 0.25) < timing_horizon(y, boundary, sigma, 0.75)


def test_distance_to_drift() -> None:
    assert distance_to_drift(-0.1, 0.3, 0.02, 25) == pytest.approx(2.0)


def test_first_exit_is_strict_and_starts_after_the_origin() -> None:
    path = np.array([0.0, 1.0, -1.0, 1.5])
    assert first_exit(path, 1.0) == 3
    assert first_exit(path, 2.0) == np.inf


def test_volatility_uses_only_past_changes() -> None:
    x = np.cumsum(np.random.default_rng(4).standard_normal(400))
    y, sigma = cycle_path(x, origin_pos=100)
    assert y[0] == 0 and len(y) == len(sigma) == config.FOLLOW_UP + 1
    assert sigma[7] == pytest.approx(np.diff(x[100 + 7 - 60 : 100 + 7 + 1]).std(ddof=1))
    altered = x.copy()
    altered[150:] += 100 * np.arange(250)
    assert np.allclose(cycle_path(altered, 100)[1][:50], sigma[:50])
    with pytest.raises(ValueError):
        cycle_path(x, origin_pos=10)


def test_forecasts_stop_at_the_crossing_and_mask_unobservable_outcomes() -> None:
    y = np.zeros(241)
    y[23:] = 2.0
    frame = cycle_forecasts(y, np.full(241, 0.1), boundary=1.0)
    assert frame["offset"].tolist() == [0, 5, 10, 15, 20]
    assert frame["time_to_cross"].tolist() == [23, 18, 13, 8, 3]
    assert frame["outcome_5"].tolist() == [0, 0, 0, 0, 1]
    assert frame["outcome_15"].tolist() == [0, 0, 1, 1, 1]
    quiet = cycle_forecasts(np.zeros(241), np.full(241, 0.1), boundary=1.0)
    assert quiet.loc[quiet["offset"] > 180, "outcome_60"].isna().all()
    assert quiet.loc[quiet["offset"] <= 180, "outcome_60"].eq(0).all()


def test_alert_records_and_summary(synthetic_run: SampleRun) -> None:
    boundaries = cycle_boundaries(synthetic_run)
    weekly = alert_records(synthetic_run.panel, synthetic_run.cycles, boundaries)
    daily = alert_records(synthetic_run.panel, synthetic_run.cycles, boundaries, step=1)
    crossed = weekly[weekly["crossed"] & weekly["alerted"]]
    assert (crossed["lead"] >= 1).all()
    assert (daily["alerted"] >= weekly["alerted"]).all()
    summary = alert_summary(daily)
    assert 0 <= summary["at_least_min_notice"] <= summary["preceded_by_alert"] <= 1


def test_alert_summary_known_value() -> None:
    records = pd.DataFrame({
        "crossed": [True, True, True, False, False],
        "alerted": [True, True, False, True, False],
        "lead": [2.0, 10.0, np.nan, np.nan, np.nan],
    })
    summary = alert_summary(records)
    assert summary["preceded_by_alert"] == pytest.approx(2 / 3)
    assert summary["median_lead"] == 6
    assert summary["at_least_min_notice"] == pytest.approx(1 / 3)
    assert summary["alert_without_crossing"] == 0.5
    with pytest.raises(ValueError):
        alert_summary(records[records["crossed"]])
