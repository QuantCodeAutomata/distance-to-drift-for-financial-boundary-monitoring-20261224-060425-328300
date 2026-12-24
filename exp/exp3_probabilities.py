"""Crossing probability forecasts: calibration, Brier skill and isotonic recalibration (Table 3, Figure 3a-b)."""

import matplotlib.pyplot as plt
import pandas as pd

from exp.common import COLOURS, LABELS, MARKERS, load_run, save_figure, save_table, setup_logging
from src import config, paper_values
from src.comparison import Comparison
from src.evaluation import (
    fit_isotonic_maps,
    low_probability_diagnosis,
    probability_table,
    reliability_table,
    variance_ratio_summary,
)
from src.monitoring import SampleRun, evaluation_and_training_forecasts

# Section 4.4: ranges of the observed-to-target ratios stated in the text
PO_FORMULA_RANGES = {"stocks": (0.84, 0.89), "crypto": (0.72, 0.97)}
PO_MAPPED_RANGES = {"stocks": (0.92, 0.99), "indicators": (0.92, 0.99), "fx": (1.06, 1.29), "crypto": (1.22, 1.42)}


def analyse(run: SampleRun) -> dict:
    """Probability table, reliability bins and low-probability diagnosis of one sample."""
    forecasts = evaluation_and_training_forecasts(run)
    maps = fit_isotonic_maps(forecasts)
    return {
        "probabilities": probability_table(forecasts, maps),
        "reliability": reliability_table(forecasts, maps),
        "diagnosis": {**low_probability_diagnosis(forecasts, maps), **variance_ratio_summary(forecasts)},
    }


def compare_table3(sample: str, table: pd.DataFrame, comparison: Comparison) -> None:
    """Printed values of Table 3 and the statements of Section 4.4 on them."""
    for row, printed in zip(table.to_dict("records"), paper_values.TABLE3[sample]):
        setting = f"Table 3, h={row['horizon']}"
        observed, formula, mapped, skill, *_ = printed
        comparison.value(sample, setting, "observed_percent", observed, 100 * row["observed"], 1)
        for label, (ratio, lower, upper) in (("formula", formula), ("mapped", mapped)):
            comparison.value(sample, setting, f"po_{label}", ratio, row[f"po_{label}"], 2, (lower, upper))
        comparison.value(sample, setting, "brier_skill", skill, row["brier_skill_formula"], 2)
        comparison.claim(sample, setting, "Brier skill positive", "yes",
                         f"{row['brier_skill_formula']:.3f}", row["brier_skill_formula"] > 0)
        interval = f"[{row['po_formula_lower']:.2f}, {row['po_formula_upper']:.2f}]"
        contains_one = row["po_formula_lower"] <= 1 <= row["po_formula_upper"]
        if sample == "stocks":
            comparison.claim(sample, setting, "formula P/O interval contains 1", "yes", interval, contains_one)
        elif sample in ("fx", "indicators"):
            comparison.claim(sample, setting, "formula P/O interval excludes 1", "yes", interval, not contains_one)
    for label, ranges in (("formula", PO_FORMULA_RANGES), ("mapped", PO_MAPPED_RANGES)):
        if sample in ranges:
            column = table[f"po_{label}"]
            for end, value in (("smallest", column.min()), ("largest", column.max())):
                comparison.within(sample, "Section 4.4", f"{end} po_{label}", ranges[sample], value, 2)
    if sample == "crypto":
        first, last = table["brier_skill_formula"].iloc[[0, -1]]
        comparison.claim(sample, "Section 4.4", "Brier skill falls from h=5 to h=60", "0.19 to 0.03",
                         f"{first:.2f} to {last:.2f}", last < first)


def compare_diagnosis(sample: str, diagnosis: dict, comparison: Comparison) -> None:
    """Low-probability regime and variance ratios of Section 4.4."""
    for metric, bounds in paper_values.LOW_PROBABILITY_RANGES.items():
        decimals = 3 if metric == "low_observed" else 2
        comparison.within(sample, "forecasts below 0.01", metric, bounds, diagnosis[metric], decimals)
    comparison.value(sample, "forecasts below 0.01", "low_mean_probability",
                     paper_values.LOW_PROBABILITY_MEAN, diagnosis["low_mean_probability"], 3)
    for metric, bounds in paper_values.VARIANCE_RATIO_RANGES.items():
        comparison.within(sample, "next 60 observations", metric, bounds, diagnosis[metric], 2)


def plot_reliability(tables: dict[str, pd.DataFrame]) -> None:
    """Figure 3, panels (a) and (b): observed frequency against predicted probability, log axes."""
    figure, axes = plt.subplots(1, 2, figsize=(9, 4.3), sharey=True)
    panels = (("formula", "(a) Formula, 30 observations"), ("mapped", "(b) Empirical map, 30 observations"))
    for axis, (label, title) in zip(axes, panels):
        for sample, table in tables.items():
            rows = table[(table["forecast"] == label) & (table["count"] >= config.RELIABILITY_MIN_COUNT)]
            rows = rows[(rows["predicted"] > 0) & (rows["observed"] > 0)]
            axis.plot(rows["predicted"], rows["observed"], marker=MARKERS[sample], color=COLOURS[sample],
                      label=LABELS[sample])
        axis.plot([5e-4, 1], [5e-4, 1], color="black", linestyle="--", label="Perfect reliability")
        axis.set(title=title, xlabel="Predicted probability of a crossing", xscale="log", yscale="log",
                 xlim=(5e-4, 1), ylim=(5e-3, 1))
        axis.legend(fontsize=7)
    axes[0].set_ylabel("Observed frequency")
    save_figure(figure, "figure3ab_reliability")


def main() -> None:
    """Reproduce Table 3 (probability columns), Figure 3a-b and the low-probability diagnosis."""
    setup_logging()
    probabilities, diagnoses, reliability, comparison = [], [], {}, Comparison()
    for sample in config.SAMPLES:
        run, _ = load_run(sample)
        result = analyse(run)
        compare_table3(sample, result["probabilities"], comparison)
        compare_diagnosis(sample, result["diagnosis"], comparison)
        probabilities.append(result["probabilities"].assign(sample=sample))
        diagnoses.append({"sample": sample, **result["diagnosis"]})
        reliability[sample] = result["reliability"]
    plot_reliability(reliability)
    table = pd.concat(probabilities, ignore_index=True)
    save_table(table[["sample", *table.columns.drop("sample")]], "table3_probabilities")
    save_table(pd.DataFrame(diagnoses), "low_probability_diagnosis")
    save_table(pd.concat([t.assign(sample=s) for s, t in reliability.items()], ignore_index=True),
               "figure3ab_reliability_bins")
    save_table(comparison.table(), "comparison_exp3")


if __name__ == "__main__":
    main()
