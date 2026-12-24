"""Time-to-crossing forecasts h_near(p) against observed crossings (Table 4, Figure 3c)."""

import matplotlib.pyplot as plt
import pandas as pd

from exp.common import COLOURS, LABELS, MARKERS, load_run, save_figure, save_table, setup_logging
from src import config, paper_values
from src.comparison import Comparison
from src.monitoring import SampleRun, evaluation_and_training_forecasts
from src.timing import timing_table


def analyse(run: SampleRun) -> dict[str, pd.DataFrame]:
    """Coverage of h_near(p) for the values of Table 4 and the nine values of Figure 3c."""
    forecasts = evaluation_and_training_forecasts(run)
    return {
        "table4": timing_table(forecasts, config.TIMING_PS_TABLE4),
        "figure3c": timing_table(forecasts, config.TIMING_PS_FIGURE3),
    }


def compare(sample: str, table: pd.DataFrame, comparison: Comparison) -> None:
    """Table 4 values and the statements of Section 4.5; ``table`` holds the rows of Table 4."""
    for row, (observed, lower, upper) in zip(table.to_dict("records"), paper_values.TABLE4[sample]):
        comparison.value(sample, f"Table 4, p={row['p']}", "observed_fraction", observed, row["observed"], 2,
                         (lower, upper))
    if sample != "crypto":
        deviation = (table["observed"] - table["p"]).abs().max()
        comparison.claim(sample, "Table 4", "largest |observed - p| at most 0.07", "yes",
                         f"{deviation:.3f}", round(deviation, 2) <= paper_values.MAX_TIMING_DEVIATION)
    else:
        comparison.claim(sample, "Table 4", "crossings arrive later than predicted", "observed below p",
                         ", ".join(f"{v:.2f}" for v in table["observed"]), bool((table["observed"] < table["p"]).all()))


def plot_coverage(tables: dict[str, pd.DataFrame]) -> None:
    """Figure 3c: observed fraction of crossings within h_near(p) against p."""
    figure, axis = plt.subplots(figsize=(5, 4.3))
    for sample, table in tables.items():
        axis.plot(table["p"], table["observed"], marker=MARKERS[sample], color=COLOURS[sample], label=LABELS[sample])
    axis.plot([0, 1], [0, 1], color="black", linestyle="--", label="Nominal")
    axis.set(title="(c) Time to crossing", xlabel="Nominal probability p",
             ylabel="Observed fraction crossed within the horizon", xlim=(0, 1), ylim=(0, 1))
    axis.legend(fontsize=8)
    save_figure(figure, "figure3c_timing")


def main() -> None:
    """Reproduce Table 4 and Figure 3c."""
    setup_logging()
    table4, figure3c, comparison = [], {}, Comparison()
    for sample in config.SAMPLES:
        run, _ = load_run(sample)
        result = analyse(run)
        compare(sample, result["table4"], comparison)
        table4.append(result["table4"].assign(sample=sample))
        figure3c[sample] = result["figure3c"]
    plot_coverage(figure3c)
    table = pd.concat(table4, ignore_index=True)
    for label, value, paper in zip(("smallest", "largest"),
                                   (table["median_horizon"].min(), table["median_horizon"].max()),
                                   paper_values.MEDIAN_HORIZON_RANGE):
        comparison.value("all", "Table 4", f"{label} median horizon", paper, value, 0)
    save_table(table[["sample", *table.columns.drop("sample")]], "table4_timing")
    extended = pd.concat([t.assign(sample=s) for s, t in figure3c.items()], ignore_index=True)
    save_table(extended[["sample", *extended.columns.drop("sample")]], "figure3c_timing_coverage")
    save_table(comparison.table(), "comparison_exp5")


if __name__ == "__main__":
    main()
