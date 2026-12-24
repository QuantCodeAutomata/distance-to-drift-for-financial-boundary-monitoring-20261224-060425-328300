"""Ranking series by crossing risk: Distance to Drift against relative proximity (Table 3, Section 4.6)."""

import pandas as pd

from exp.common import load_run, save_table, setup_logging
from src import config, paper_values
from src.comparison import Comparison
from src.monitoring import SampleRun, evaluation_and_training_forecasts
from src.ranking import ranking_table


def analyse(run: SampleRun) -> pd.DataFrame:
    """Pooled AUCs of one sample, one row per horizon."""
    return ranking_table(evaluation_and_training_forecasts(run))


def compare(table: pd.DataFrame, comparison: Comparison) -> None:
    """Table 3 AUCs and the statements of Section 4.6; ``table`` covers all samples."""
    for sample in table["sample"].unique():
        rows = table[table["sample"] == sample].to_dict("records")
        for row, printed in zip(rows, paper_values.TABLE3[sample]):
            auc_dd, auc_proximity = printed[-2:]
            setting = f"Table 3, h={row['horizon']}"
            comparison.value(sample, setting, "auc_dd", auc_dd, row["auc_dd"], 3)
            comparison.value(sample, setting, "auc_proximity", auc_proximity, row["auc_proximity"], 3)
    total = len(table)
    for score, suffix, label in (("auc_dd", "", "Distance to Drift"), ("auc_formula", "_formula", "Equation (8)")):
        better = int((table[score] > table["auc_proximity"]).sum())
        comparison.claim("all", label, "horizons where the score beats |Y|/L", "16 of 16",
                         f"{better} of {total}", better == total)
        for horizon, bounds in paper_values.AUC_GAIN_RANGES.items():
            gains = table.loc[table["horizon"] == horizon, f"gain{suffix}"]
            for end, value in (("smallest", gains.min()), ("largest", gains.max())):
                comparison.within("all", label, f"{end} AUC gain at h={horizon}", bounds, value, 3)
        significant = table[f"significant{suffix}"]
        comparison.value("all", label, "significant gains", paper_values.SIGNIFICANT_GAINS,
                         int(significant.sum()), 0)
        comparison.value("all", label, "significant gains, indicators",
                         paper_values.SIGNIFICANT_GAINS_INDICATORS,
                         int(significant[table["sample"] == "indicators"].sum()), 0)


def main() -> None:
    """Reproduce the AUC columns of Table 3 and the comparison of Section 4.6."""
    setup_logging()
    tables, comparison = [], Comparison()
    for sample in config.SAMPLES:
        run, _ = load_run(sample)
        tables.append(analyse(run).assign(sample=sample))
    table = pd.concat(tables, ignore_index=True)
    table = table[["sample", *table.columns.drop("sample")]]
    compare(table, comparison)
    save_table(table, "table3_ranking")
    save_table(comparison.table(), "comparison_exp6")


if __name__ == "__main__":
    main()
