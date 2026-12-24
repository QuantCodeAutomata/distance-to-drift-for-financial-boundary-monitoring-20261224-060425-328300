"""The experiment workflows of exp/ on a slice of the market data."""

import numpy as np
import pytest

from conftest import SLICE_DESIGN, SLICES
from exp import check_crypto_source, exp1_descriptive, exp2_calibration, exp3_probabilities, exp4_alerts
from exp import exp5_timing, exp6_ranking, exp7_example
from src import config
from src.boundary import normal_multiplier
from src.monitoring import SampleRun, cycle_multipliers

pytestmark = pytest.mark.market_data
SAMPLES = tuple(SLICES)


@pytest.mark.parametrize("sample", SAMPLES)
def test_data_and_descriptive_statistics(market_runs: dict[str, SampleRun], sample: str) -> None:
    run = market_runs[sample]
    assert set(run.panel.series) == set(SLICES[sample][0])
    summary = exp1_descriptive.analyse(run)
    assert summary["cycles"] > 0 and summary["forecasts"] > 0
    assert summary["excess_kurtosis"] > 0 and summary["tail_ratio"] > 1  # fat tails (Table 1)
    if sample != "indicators":
        assert 0.03 < summary["annualised_volatility"] < 3


@pytest.mark.parametrize("sample", SAMPLES)
def test_calibration(market_runs: dict[str, SampleRun], sample: str) -> None:
    table, diagnostics = exp2_calibration.analyse(market_runs[sample])
    assert len(table) == 2 * len(config.ALPHAS_FIGURE2)
    assert table["frequency"].between(0, 1).all()
    assert diagnostics["normal_multiplier"] == pytest.approx(normal_multiplier(config.ALPHA_MAIN, SLICE_DESIGN.horizon))


@pytest.mark.parametrize("sample", SAMPLES)
def test_probabilities_alerts_timing_and_ranking(market_runs: dict[str, SampleRun], sample: str) -> None:
    run = market_runs[sample]
    probabilities = exp3_probabilities.analyse(run)["probabilities"]
    assert probabilities["observed"].is_monotonic_increasing
    alerts = exp4_alerts.analyse(run)
    daily, weekly = alerts["every observation"], alerts["every fifth observation"]
    assert daily["preceded_by_alert"] >= weekly["preceded_by_alert"]
    timing = exp5_timing.analyse(run)
    assert timing["figure3c"]["eligible"].is_monotonic_decreasing
    assert timing["figure3c"]["observed"].between(0, 1).all()
    assert len(timing["table4"]) == len(config.TIMING_PS_TABLE4)
    ranking = exp6_ranking.analyse(run)
    assert (ranking["auc_dd"] > 0.5).all()


def test_example_cycle(market_runs: dict[str, SampleRun]) -> None:
    run = market_runs["stocks"]
    own = run.cycles["series"] == config.EXAMPLE_TICKER
    excess = run.cycles["departure"].to_numpy() - cycle_multipliers(run, config.ALPHA_MAIN, "feedback")
    cycle = run.cycles[own].iloc[int(np.argmax(excess[own.to_numpy()]))]
    assert excess[own.to_numpy()].max() > 0, "no cycle of the slice crosses its boundary"
    path, summary = exp7_example.analyse(run, origin=str(cycle["origin_date"].date()))
    assert 1 <= summary["crossing_offset"] <= run.design.horizon
    assert path["probability"].iloc[: summary["crossing_offset"]].between(0, 1).all()
    assert path["probability"].iloc[summary["crossing_offset"] :].isna().all()


def test_crypto_source_check_metrics(market_runs: dict[str, SampleRun]) -> None:
    metrics = check_crypto_source.crypto_metrics(market_runs["crypto"])
    assert set(check_crypto_source.paper_crypto_values()) == set(metrics)


def test_boundary_sensitivity_probability_falls_with_wider_boundary(market_runs: dict[str, SampleRun]) -> None:
    run = market_runs["stocks"]
    own = run.cycles["series"] == config.EXAMPLE_TICKER
    excess = run.cycles["departure"].to_numpy() - cycle_multipliers(run, config.ALPHA_MAIN, "feedback")
    cycle = run.cycles[own].iloc[int(np.argmax(excess[own.to_numpy()]))]
    path, summary = exp7_example.analyse(run, origin=str(cycle["origin_date"].date()))
    if summary["crossing_offset"] < 7:
        pytest.skip("the slice cycle crosses in fewer than seven observations")
    table = exp7_example.boundary_sensitivity(
        path, summary, {"narrow": summary["boundary"], "wide": 1.1 * summary["boundary"]})
    assert table["probability_day_before"].iloc[1] <= table["probability_day_before"].iloc[0]
    assert table["median_time_day_before"].iloc[1] > table["median_time_day_before"].iloc[0]
