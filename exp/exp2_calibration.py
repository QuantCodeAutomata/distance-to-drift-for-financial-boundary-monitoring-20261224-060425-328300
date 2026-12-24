"""Boundary calibration: feedback boundary against the normal multiplier (Table 2, Figure 2)."""

import matplotlib.pyplot as plt
import pandas as pd

from exp.common import COLOURS, LABELS, MARKERS, load_run, save_figure, save_table, setup_logging
from src import config, paper_values
from src.boundary import normal_multiplier
from src.calibration import calibration_diagnostics, calibration_table
from src.comparison import Comparison
from src.monitoring import SampleRun


def compare(sample: str, position: int, table: pd.DataFrame, diagnostics: dict, comparison: Comparison) -> None:
    """Add the Table 2 ratios and the Section 4.3 diagnostics of one sample."""
    for rule in ("normal", "feedback"):
        for alpha, (ratio, lower, upper) in zip(config.ALPHAS_TABLE2, paper_values.TABLE2[sample][rule]):
            row = table[(table["boundary"] == rule) & (table["alpha"] == alpha)].iloc[0]
            comparison.value(sample, f"{rule}, alpha={alpha}", "ratio", ratio, row["ratio"], 2, (lower, upper))
            if rule == "feedback":
                comparison.claim(sample, f"feedback, alpha={alpha}", "interval contains 1", "yes",
                                 f"[{row['lower']:.2f}, {row['upper']:.2f}]", row["lower"] <= 1 <= row["upper"])
            elif alpha <= config.ALPHA_MAIN:
                comparison.claim(sample, f"normal, alpha={alpha}", "interval above 1", "yes",
                                 f"[{row['lower']:.2f}, {row['upper']:.2f}]", row["lower"] > 1)
    feedback = table[(table["boundary"] == "feedback") & table["alpha"].isin(config.ALPHAS_TABLE2)]
    for label, value in (("smallest", feedback["ratio"].min()), ("largest", feedback["ratio"].max())):
        comparison.within(sample, "feedback", f"{label} ratio", paper_values.FEEDBACK_RATIO_RANGE, value, 2)
    for metric, values in paper_values.DIAGNOSTICS.items():
        comparison.value(sample, "Section 4.3", metric, values[position], diagnostics[metric], 2)
    comparison.within(sample, "alpha=0.1", "mean_multiplier", paper_values.MEAN_MULTIPLIER_RANGE,
                      diagnostics["mean_multiplier"], 1)


def analyse(run: SampleRun) -> tuple[pd.DataFrame, dict]:
    """Crossing frequencies of both rules and the concentration diagnostics of one sample."""
    return calibration_table(run), calibration_diagnostics(run)


def main() -> None:
    """Reproduce Table 2, Figure 2 and the concentration diagnostics of Section 4.3."""
    setup_logging()
    tables, diagnostics_rows, comparison = [], [], Comparison()
    figure, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    for position, sample in enumerate(config.SAMPLES):
        run, _ = load_run(sample)
        table, diagnostics = analyse(run)
        compare(sample, position, table, diagnostics, comparison)
        tables.append(table.assign(sample=sample))
        diagnostics_rows.append({"sample": sample, **diagnostics})

        style = {"color": COLOURS[sample], "label": LABELS[sample]}
        axes[0].plot(run.origins, run.multipliers[config.ALPHA_MAIN], **style)
        split = run.origins >= pd.Timestamp(run.panel.spec.split).to_datetime64()
        axes[0].plot(run.origins[split][0], run.multipliers[config.ALPHA_MAIN].to_numpy()[split][0],
                     MARKERS[sample], color=COLOURS[sample])
        for axis, rule in ((axes[1], "normal"), (axes[2], "feedback")):
            rows = table[table["boundary"] == rule]
            axis.plot(rows["alpha"], rows["frequency"], marker=MARKERS[sample], **style)

    axes[0].axhline(normal_multiplier(config.ALPHA_MAIN), color="black", linestyle="--", label="Normal multiplier")
    axes[0].set(title="(a) Learned multiplier, alpha = 0.10", xlabel="Cycle-start date",
                ylabel="Boundary in daily volatilities")
    axes[0].legend(fontsize=7)
    for axis, title in ((axes[1], "(b) Normal multiplier"), (axes[2], "(c) Feedback boundary")):
        axis.plot([0, 0.4], [0, 0.4], color="black", linestyle="--", label="Target")
        axis.set(title=title, xlabel="Target probability alpha", ylabel="Observed crossing frequency",
                 xlim=(0, 0.4), ylim=(0, 0.45))
        axis.legend(fontsize=7)
    save_figure(figure, "figure2_calibration")
    columns = ["sample", "boundary", "alpha", "cycles", "frequency", "ratio", "lower", "upper"]
    save_table(pd.concat(tables, ignore_index=True)[columns], "table2_calibration")
    save_table(pd.DataFrame(diagnostics_rows), "calibration_diagnostics")
    save_table(comparison.table(), "comparison_exp2")


if __name__ == "__main__":
    main()
