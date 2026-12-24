"""Boundaries (Definition 2, Equation 15), crossing frequencies and the block bootstrap."""

import numpy as np
import pandas as pd
import pytest

from conftest import synthetic_prices
from src import config
from src.bootstrap import block_bootstrap_ratio, block_labels
from src.boundary import build_cycles, calendar_origins, ewma_variance, feedback_multipliers, normal_multiplier
from src.calibration import calibration_diagnostics, calibration_table, crossing_concentration
from src.monitoring import SampleRun, cycle_boundaries, run_monitoring
from src.panel import Panel, Series, sample_spec


def test_normal_multiplier_matches_paper() -> None:
    assert normal_multiplier(0.10) == pytest.approx(21.8, abs=0.05)
    assert normal_multiplier(0.05) == pytest.approx(25.0, abs=0.05)
    with pytest.raises(ValueError):
        normal_multiplier(1.5)


def test_ewma_recursion() -> None:
    changes = np.random.default_rng(1).standard_normal(100)
    variance = ewma_variance(changes, lam=0.94, init_obs=20)
    expected = np.var(changes[:20], ddof=1)
    for change in changes[20:]:
        expected = 0.94 * expected + 0.06 * change**2
    assert variance[-1] == pytest.approx(expected)
    with pytest.raises(ValueError):
        ewma_variance(changes[:10])


def test_cycle_scale_and_departure_use_the_right_observations(synthetic_panel: Panel) -> None:
    origins = calendar_origins(synthetic_panel)
    cycles = build_cycles(synthetic_panel, origins)
    cycle = cycles.iloc[40]
    x = synthetic_panel.series[cycle["series"]].x
    pos = cycle["origin_pos"]
    altered = x.copy()
    altered[pos + 1 :] += np.linspace(0, 5, len(x) - pos - 1)
    panel = Panel(synthetic_panel.spec, {cycle["series"]: Series(synthetic_panel.series[cycle["series"]].dates, altered)}, {})
    changed = build_cycles(panel, origins)
    changed = changed[changed["origin_pos"] == pos].iloc[0]
    assert changed["sigma"] == pytest.approx(cycle["sigma"])
    largest = np.abs(x[pos + 1 : pos + config.REVIEW_HORIZON + 1] - x[pos]).max()
    assert cycle["departure"] == pytest.approx(largest / cycle["sigma"])


def test_cycle_starts_are_21_observations_apart(synthetic_panel: Panel) -> None:
    origins = calendar_origins(synthetic_panel)
    calendar = synthetic_panel.series["S0"].dates
    assert set(np.diff(np.searchsorted(calendar, origins))) == {config.CYCLE_STEP}


def test_feedback_multiplier_uses_completed_departures_of_the_window_only() -> None:
    days = np.arange(np.datetime64("2010-01-01"), np.datetime64("2020-01-01"), np.timedelta64(10, "D"))
    cycles = pd.DataFrame({
        "origin_date": days.astype("datetime64[ns]"),
        "completion_date": (days + np.timedelta64(200, "D")).astype("datetime64[ns]"),
        "departure": np.arange(len(days), dtype=float),
    })
    origin = np.datetime64("2018-01-01", "ns")
    table = feedback_multipliers(cycles, np.array([origin]), (0.10,), window_days=1825, min_values=100)
    known = cycles[(cycles["completion_date"] <= origin) & (cycles["origin_date"] >= origin - np.timedelta64(1825, "D"))]
    assert table.loc[0, "completed_values"] == len(known) > 100
    assert table.loc[0, 0.10] == pytest.approx(np.quantile(known["departure"], 0.9))
    early = feedback_multipliers(cycles, np.array([np.datetime64("2011-01-01", "ns")]), (0.10,))
    assert early.loc[0, 0.10] == pytest.approx(normal_multiplier(0.10))


def test_boundaries_do_not_depend_on_later_prices() -> None:
    raw = {f"S{i}": synthetic_prices(i, 2000) for i in range(3)}
    cut = 1500
    spec = sample_spec("stocks")
    panels = []
    for shock in (0.0, 3.0):
        series = {}
        for name, values in raw.items():
            x = np.log(values.to_numpy())
            x[cut:] += shock * np.arange(len(x) - cut) / 100
            series[name] = Series(values.index.to_numpy(), x)
        panels.append(run_monitoring(Panel(spec, series, {})))
    before = panels[0].cycles["origin_pos"] < cut
    assert before.sum() > 100
    for alpha in (0.05, 0.25):
        first, second = (cycle_boundaries(run, alpha)[before.to_numpy()] for run in panels)
        assert np.allclose(first, second)


def test_crossing_frequency_falls_as_alpha_falls(synthetic_run: SampleRun) -> None:
    table = calibration_table(synthetic_run)
    for _, rows in table.groupby("boundary"):
        assert rows.sort_values("alpha")["frequency"].is_monotonic_increasing
    assert ((table["lower"] <= table["ratio"]) & (table["ratio"] <= table["upper"])).all()


def test_diagnostics_are_shares(synthetic_run: SampleRun) -> None:
    diagnostics = calibration_diagnostics(synthetic_run)
    for name in ("upper_share", "top_dates_share", "no_crossing_dates"):
        assert 0 <= diagnostics[name] <= 1
    assert diagnostics["min_multiplier"] <= diagnostics["mean_multiplier"] <= diagnostics["max_multiplier"]


def test_concentration_known_value() -> None:
    result = crossing_concentration(np.array([1, 1, 1, 0, 0, 0, 0, 0, 0, 1]), np.array([0, 0, 0, 1, 2, 3, 4, 5, 6, 9]))
    assert result["start_dates"] == 8
    assert result["top_dates_share"] == pytest.approx(0.75)
    assert result["no_crossing_dates"] == pytest.approx(0.75)


def test_block_bootstrap() -> None:
    assert block_labels(np.array([0, 6, 7, 14])).tolist() == [0, 0, 1, 2]
    hits = np.random.default_rng(3).random(2000) < 0.1
    interval = block_bootstrap_ratio(hits, np.ones(2000), np.arange(2000) // 4, scale=0.1)
    assert interval.lower < interval.estimate < interval.upper
    assert interval.estimate == pytest.approx(hits.mean() / 0.1)
    single = block_bootstrap_ratio(np.array([1.0]), np.array([2.0]), np.array([0]))
    assert single == (0.5, 0.5, 0.5)
    with pytest.raises(ValueError):
        block_bootstrap_ratio(np.array([]), np.array([]), np.array([]))
