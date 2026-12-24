"""Data assembly, filtering and descriptive statistics of 150 financial series (Table 1)."""

import pandas as pd

from exp.common import load_run, save_table, setup_logging
from src import config, paper_values
from src.comparison import Comparison
from src.descriptive import sample_summary
from src.monitoring import SampleRun, evaluation_and_training_forecasts, evaluation_mask

# metric -> printed decimals in Table 1
METRICS = {
    "series": 0, "observations": 0, "annualised_volatility": 2, "excess_kurtosis": 1,
    "tail_ratio": 0, "squared_autocorrelation": 2, "cycles": 0, "forecasts": 0,
}


def analyse(run: SampleRun) -> dict[str, float]:
    """Table 1 statistics of one sample, with its evaluation cycles and forecasts."""
    forecasts = evaluation_and_training_forecasts(run)
    summary = sample_summary(run.panel)
    summary["cycles"] = int(evaluation_mask(run).sum())
    summary["forecasts"] = int(forecasts["evaluation"].sum())
    return summary


def main() -> None:
    """Reproduce Table 1 and record the source and inclusion status of every series."""
    setup_logging()
    rows, sources, comparison = [], [], Comparison()
    for position, sample in enumerate(config.SAMPLES):
        run, meta = load_run(sample)
        summary = analyse(run)
        rows.append({"sample": sample, **summary})
        for metric, decimals in METRICS.items():
            paper = paper_values.TABLE1[metric][position]
            if paper is not None:
                comparison.value(sample, "Table 1", metric, paper, summary[metric], decimals)
        for name, source in meta["sources"].items():
            sources.append((sample, name, source, name in run.panel.series, run.panel.excluded.get(name, "")))
        for name, reason in run.panel.excluded.items():
            if name not in meta["sources"]:
                sources.append((sample, name, "none", False, reason))
    table = pd.DataFrame(rows)
    comparison.value(
        "all", "Section 4.1", "total_observations", paper_values.TOTAL_OBSERVATIONS,
        table["total_observations"].sum(), 0,
    )
    save_table(table, "table1_descriptive")
    save_table(pd.DataFrame(sources, columns=["sample", "series", "source", "included", "exclusion_reason"]),
               "series_sources")
    save_table(comparison.table(), "comparison_exp1")


if __name__ == "__main__":
    main()
