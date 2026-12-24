"""Crossing frequencies of normal-multiplier and feedback boundaries (Table 2, Figure 2)."""

import numpy as np
import pandas as pd

from src import config
from src.bootstrap import block_bootstrap_ratio
from src.forecasts import first_exit
from src.monitoring import SampleRun, cycle_multipliers, evaluation_mask


def crossing_indicator(run: SampleRun, alpha: float, rule: str) -> np.ndarray:
    """1 if the boundary of a cycle is crossed within the review horizon (M > k)."""
    return run.cycles["departure"].to_numpy() > cycle_multipliers(run, alpha, rule)


def calibration_table(run: SampleRun, alphas: tuple[float, ...] = config.ALPHAS_FIGURE2) -> pd.DataFrame:
    """Observed crossing frequency over alpha for both boundary rules, evaluation cycles.

    Columns: ``alpha``, ``boundary``, ``cycles``, ``frequency``, ``ratio``, ``lower``, ``upper``.
    """
    mask = evaluation_mask(run)
    starts = run.cycles.loc[mask, "start_index"].to_numpy()
    rows = []
    for alpha in alphas:
        for rule in ("normal", "feedback"):
            crossed = crossing_indicator(run, alpha, rule)[mask]
            interval = block_bootstrap_ratio(crossed, np.ones_like(starts), starts, scale=alpha)
            rows.append((alpha, rule, len(starts), crossed.mean(), *interval))
    return pd.DataFrame(rows, columns=["alpha", "boundary", "cycles", "frequency", "ratio", "lower", "upper"])


def upper_crossings(run: SampleRun, boundaries: np.ndarray, horizon: int) -> np.ndarray:
    """For each cycle: 1 (0) if the first crossing within the horizon is upward (downward), else NaN."""
    direction = np.full(len(run.cycles), np.nan)
    for i, (name, pos) in enumerate(zip(run.cycles["series"], run.cycles["origin_pos"])):
        x = run.panel.series[name].x
        path = x[pos : pos + horizon + 1] - x[pos]
        offset = first_exit(path, boundaries[i])
        if np.isfinite(offset):
            direction[i] = float(path[int(offset)] > 0)
    return direction


def crossing_concentration(
    crossed: np.ndarray, start_index: np.ndarray, top_share: float = config.TOP_START_DATE_SHARE
) -> dict[str, float]:
    """Share of crossings from the busiest ``top_share`` of start dates and share of dates without one."""
    counts = pd.Series(np.asarray(crossed, dtype=float)).groupby(np.asarray(start_index)).sum()
    top = max(1, int(len(counts) * top_share))
    total = counts.sum()
    return {
        "start_dates": len(counts),
        "top_dates_share": float(counts.nlargest(top).sum() / total) if total else np.nan,
        "no_crossing_dates": float((counts == 0).mean()),
    }


def calibration_diagnostics(run: SampleRun, alpha: float = config.ALPHA_MAIN) -> dict[str, float]:
    """Learned multiplier and concentration of the feedback-boundary crossings (Section 4.3)."""
    mask = evaluation_mask(run)
    starts = run.cycles.loc[mask, "start_index"].to_numpy()
    multipliers = cycle_multipliers(run, alpha, "feedback")
    boundaries = run.cycles["sigma"].to_numpy() * multipliers
    crossed = crossing_indicator(run, alpha, "feedback")[mask]
    direction = upper_crossings(run, boundaries, run.design.horizon)[mask]
    assert np.array_equal(crossed, ~np.isnan(direction)), "Crossing indicator and first exits disagree"
    learned = run.multipliers[alpha].to_numpy()[np.unique(starts)]
    return {
        "cycles": int(mask.sum()),
        "mean_multiplier": float(learned.mean()),
        "min_multiplier": float(learned.min()),
        "max_multiplier": float(learned.max()),
        "normal_multiplier": float(cycle_multipliers(run, alpha, "normal")[0]),
        "median_boundary": float(np.median(boundaries[mask])),
        "upper_share": float(np.nanmean(direction)),
        **crossing_concentration(crossed, starts),
    }
