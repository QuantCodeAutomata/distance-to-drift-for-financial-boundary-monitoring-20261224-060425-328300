"""Illustrative monitoring cycle: JPMorgan Chase from 7 January 2020 (Figure 1, Section 4.2)."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from exp.common import COLOURS, load_run, save_figure, save_table, setup_logging
from src import config, paper_values
from src.comparison import Comparison
from src.forecasts import crossing_probability, example_cycle, timing_horizon
from src.monitoring import SampleRun, cycle_boundaries

FIRST_WEEKS = 25  # observations in the "initial 5 weeks" of Section 4.2


def analyse(run: SampleRun, series: str = config.EXAMPLE_TICKER, origin: str = config.EXAMPLE_ORIGIN) -> tuple[pd.DataFrame, dict]:
    """Daily path of the cycle of ``series`` starting on ``origin``, and its summary values.

    The boundary uses the feedback multiplier pooled over the sample, as in Definition 2.
    """
    match = (run.cycles["series"] == series) & (run.cycles["origin_date"] == pd.Timestamp(origin))
    if match.sum() != 1:
        raise ValueError(f"Expected one cycle of {series} starting on {origin}, found {int(match.sum())}")
    boundary = cycle_boundaries(run)[match.to_numpy()][0]
    origin_pos = int(run.cycles.loc[match, "origin_pos"].iloc[0])
    path = example_cycle(run.panel, series, origin_pos, boundary,
                         vol_window=run.design.vol_window, follow_up=run.design.follow_up)
    crossed = path.index[(path["offset"] > 0) & (path["y"].abs() > boundary)]
    if not len(crossed):
        raise ValueError(f"The cycle of {series} starting on {origin} never crosses its boundary")
    first = int(crossed[0])
    weekly = path.iloc[0 : min(first, FIRST_WEEKS) + 1 : config.FORECAST_STEP]
    summary = {
        "boundary": float(boundary),
        "fall": float(1 - np.exp(-boundary)),
        "rise": float(np.exp(boundary) - 1),
        "crossing_date": str(path["date"].iloc[first].date()),
        "crossing_offset": first,
        "largest_probability_first_weeks": float(weekly["probability"].max()),
        "smallest_median_time_first_weeks": float(weekly["median_time"].min()),
        "probability_seven_days_before": float(path["probability"].iloc[first - 7]),
        "probability_day_before": float(path["probability"].iloc[first - 1]),
        "median_time_day_before": float(path["median_time"].iloc[first - 1]),
    }
    return path, summary


def boundary_sensitivity(path: pd.DataFrame, summary: dict, boundaries: dict[str, float]) -> pd.DataFrame:
    """Values quoted in Section 4.2 when the same price path is monitored with other boundaries."""
    rows = []
    for label, boundary in boundaries.items():
        before = path.iloc[summary["crossing_offset"] - 7]
        day_before = path.iloc[summary["crossing_offset"] - 1]
        rows.append({
            "case": label,
            "boundary": boundary,
            "probability_seven_days_before": float(crossing_probability(
                before["y"], boundary, before["sigma"], config.ALERT_HORIZON)),
            "probability_day_before": float(crossing_probability(
                day_before["y"], boundary, day_before["sigma"], config.ALERT_HORIZON)),
            "median_time_day_before": float(timing_horizon(day_before["y"], boundary, day_before["sigma"], 0.5)),
        })
    return pd.DataFrame(rows)


def compare(summary: dict, comparison: Comparison) -> None:
    """Values stated in Section 4.2 for the cycle of Figure 1."""
    example = paper_values.EXAMPLE
    for metric, decimals in (("boundary", 3), ("fall", 2), ("rise", 2), ("probability_seven_days_before", 2),
                             ("probability_day_before", 2), ("median_time_day_before", 0)):
        comparison.value("stocks", "Figure 1", metric, example[metric], summary[metric], decimals)
    comparison.claim("stocks", "Figure 1", "crossing date", example["crossing_date"], summary["crossing_date"],
                     summary["crossing_date"] == example["crossing_date"])
    largest = summary["largest_probability_first_weeks"]
    comparison.claim("stocks", "Figure 1", "probability in the first 5 weeks", "below 0.001",
                     f"at most {largest:.2g}", largest < 0.001)
    smallest = summary["smallest_median_time_first_weeks"]
    comparison.claim("stocks", "Figure 1", "median time to crossing in the first 5 weeks", "above 200 days",
                     f"at least {smallest:.0f}", smallest > 200)


def plot_cycle(path: pd.DataFrame, summary: dict) -> None:
    """Figure 1: position and boundary, 30-observation probability, median time to crossing."""
    path = path.iloc[: summary["crossing_offset"] + config.EXAMPLE_PLOT_AFTER_CROSSING + 1]
    crossing = pd.Timestamp(summary["crossing_date"])
    figure, axes = plt.subplots(3, 1, figsize=(7, 8), sharex=True)
    axes[0].plot(path["date"], path["y"], color=COLOURS["stocks"], label="Change since the reference, Y")
    for sign, label in ((1, "Feedback boundary"), (-1, None)):
        axes[0].plot(path["date"], sign * path["boundary"], color="black", linestyle="--", label=label)
    axes[0].set(title="(a) JPMorgan Chase, cycle from 7 January 2020", ylabel="Log change")
    weekly = path.iloc[: summary["crossing_offset"] : config.FORECAST_STEP]
    for axis, column, title, ylabel in (
        (axes[1], "probability", "(b) Probability of a crossing within 30 observations", "Probability"),
        (axes[2], "median_time", "(c) Median time to crossing", "Observations"),
    ):
        axis.plot(path["date"], path[column], color=COLOURS["stocks"], label="Daily")
        axis.plot(weekly["date"], weekly[column], "o", color="black", markersize=3, label="Forecast dates")
        axis.set(title=title, ylabel=ylabel)
    axes[2].set(yscale="log", xlabel="Date")
    for axis in axes:
        axis.axvline(crossing, color="grey", linestyle=":", label="First crossing")
        axis.legend(fontsize=7)
    figure.autofmt_xdate()
    save_figure(figure, "figure1_jpm_cycle")


def main() -> None:
    """Reproduce Figure 1 and the values quoted for it."""
    setup_logging()
    run, _ = load_run("stocks")
    path, summary = analyse(run)
    plot_cycle(path, summary)
    comparison = Comparison()
    compare(summary, comparison)
    save_table(pd.DataFrame({"metric": list(summary), "value": list(summary.values())}), "figure1_summary")
    save_table(comparison.table(), "comparison_exp7")
    boundaries = {"replicated boundary": summary["boundary"],
                  "boundary printed in the paper": paper_values.EXAMPLE["boundary"]}
    save_table(boundary_sensitivity(path, summary, boundaries), "figure1_boundary_sensitivity")


if __name__ == "__main__":
    main()
