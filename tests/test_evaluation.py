"""Probability evaluation, ranking, timing coverage and verdicts."""

import numpy as np
import pandas as pd
import pytest

from src.comparison import Comparison, range_verdict, verdict
from src.evaluation import brier_skill, fit_isotonic_maps, probability_table, reliability_table
from src.monitoring import SampleRun, evaluation_and_training_forecasts
from src.ranking import block_gain_t, ranking_table
from src.timing import timing_table


@pytest.fixture(scope="module")
def forecasts(synthetic_run: SampleRun) -> pd.DataFrame:
    return evaluation_and_training_forecasts(synthetic_run)


def test_training_cycles_end_before_the_split(synthetic_run: SampleRun, forecasts: pd.DataFrame) -> None:
    split = np.datetime64(synthetic_run.panel.spec.split)
    assert not (forecasts["training"] & forecasts["evaluation"]).any()
    used = forecasts.loc[forecasts["training"], ["series", "start_index"]].drop_duplicates()
    ends = used.astype({"series": str}).merge(synthetic_run.cycles, on=["series", "start_index"])["end_date"]
    assert len(ends) == len(used) > 0 and (ends < split).all()


def test_maps_are_monotone_and_ignore_evaluation_outcomes(forecasts: pd.DataFrame) -> None:
    maps = fit_isotonic_maps(forecasts)
    altered = forecasts.copy()
    altered.loc[altered["evaluation"], [c for c in altered if c.startswith("outcome_")]] = 1.0
    grid = np.linspace(0, 1, 50)
    for h, model in fit_isotonic_maps(altered).items():
        assert np.allclose(model.predict(grid), maps[h].predict(grid))
        assert (np.diff(model.predict(grid)) >= -1e-12).all()


def test_probability_and_reliability_tables(forecasts: pd.DataFrame) -> None:
    maps = fit_isotonic_maps(forecasts)
    table = probability_table(forecasts, maps)
    assert table["observed"].is_monotonic_increasing
    assert (table["brier_skill_formula"] > 0).all()
    bins = reliability_table(forecasts, maps)
    totals = bins.groupby("forecast")["count"].sum()
    assert totals["formula"] == totals["mapped"] == table.loc[table["horizon"] == 30, "forecasts"].item()


def test_brier_skill_reference_points() -> None:
    outcome = np.array([0.0, 0.0, 0.0, 1.0])
    assert brier_skill(outcome, outcome) == 1
    assert brier_skill(outcome, np.full(4, 0.25)) == pytest.approx(0)


def test_ranking_and_block_t(forecasts: pd.DataFrame) -> None:
    table = ranking_table(forecasts)
    assert table[["auc_dd", "auc_proximity", "auc_formula"]].gt(0.5).all().all()
    outcome = np.tile([0, 1, 0, 1], 5)
    blocks = np.repeat(np.arange(5), 4)
    noise = np.random.default_rng(0).random(20)
    assert block_gain_t(outcome, outcome + 0.1 * noise, noise, blocks) > 0
    assert np.isnan(block_gain_t(np.zeros(4), noise[:4], noise[:4], blocks[:4]))


def test_timing_coverage_increases_with_p(forecasts: pd.DataFrame) -> None:
    table = timing_table(forecasts)
    assert table["observed"].is_monotonic_increasing
    assert table["eligible"].is_monotonic_decreasing  # longer horizons fit the follow-up less often


def test_verdict_thresholds() -> None:
    assert verdict(1.05, 1.0, 2) == "reproduced"
    assert verdict(1.3, 1.0, 2) == "partially reproduced"
    assert verdict(1.6, 1.0, 2) == "not reproduced"
    assert verdict(-0.2, 0.2, 2) == "not reproduced"
    assert verdict(1.3, 1.0, 2, (0.8, 1.4)) == "reproduced"
    assert verdict(0.0007, 0.001, 3) == "reproduced"
    assert range_verdict(0.896, (0.84, 0.89), 2) == "not reproduced"
    comparison = Comparison()
    comparison.claim("s", "t", "m", "yes", "no", False)
    assert comparison.table().loc[0, "verdict"] == "not reproduced"
