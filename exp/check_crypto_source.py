"""Data-source check: the cryptocurrency sample with every series from Yahoo Finance (Section 4.1).

The main experiments take crypto bars from the QuantX Dataloader where it covers the whole
window. This script repeats the crypto statistics on Yahoo Finance histories only, to
separate the effect of the data source from that of the method.
"""

import pandas as pd

from data.data_loader import load_crypto_yahoo, series_names
from exp import exp1_descriptive, exp3_probabilities, exp4_alerts
from exp.common import load_run, save_table, setup_logging
from src import config, paper_values
from src.monitoring import SampleRun, run_monitoring
from src.panel import build_panel

SAMPLE = "crypto"


def crypto_metrics(run: SampleRun) -> dict[str, float]:
    """Crypto statistics of Table 1, Table 3 and the alert rule, keyed by metric name."""
    description = exp1_descriptive.analyse(run)
    metrics = {name: description[name] for name in exp1_descriptive.METRICS}
    for row in exp3_probabilities.analyse(run)["probabilities"].to_dict("records"):
        for column in ("po_formula", "po_mapped", "brier_skill_formula"):
            metrics[f"{column}_h{row['horizon']}"] = row[column]
    for cadence, summary in exp4_alerts.analyse(run).items():
        for name in exp4_alerts.DECIMALS:
            metrics[f"{name} ({cadence})"] = summary[name]
    return metrics


def paper_crypto_values() -> dict[str, float]:
    """The values printed in the paper for the metrics of :func:`crypto_metrics`."""
    position = config.SAMPLES.index(SAMPLE)
    values = {name: paper_values.TABLE1[name][position] for name in exp1_descriptive.METRICS}
    for horizon, printed in zip(config.HORIZONS, paper_values.TABLE3[SAMPLE]):
        _, formula, mapped, skill, *_ = printed
        values |= {f"po_formula_h{horizon}": formula[0], f"po_mapped_h{horizon}": mapped[0],
                   f"brier_skill_formula_h{horizon}": skill}
    for cadence in exp4_alerts.CADENCES:
        for name in exp4_alerts.DECIMALS:
            values[f"{name} ({cadence})"] = paper_values.ALERT[name][position]
    return values


def main() -> None:
    """Save the crypto statistics of both data paths next to the paper's values."""
    setup_logging()
    mixed, _ = load_run(SAMPLE)
    spec = mixed.panel.spec
    yahoo = load_crypto_yahoo(series_names(SAMPLE), spec.start, spec.end)
    yahoo_run = run_monitoring(build_panel(yahoo, SAMPLE))
    paper, main_path, yahoo_only = paper_crypto_values(), crypto_metrics(mixed), crypto_metrics(yahoo_run)
    save_table(pd.DataFrame({
        "metric": list(paper),
        "paper": list(paper.values()),
        "main_data": [main_path[name] for name in paper],
        "yahoo_only": [yahoo_only[name] for name in paper],
    }), "crypto_source_check")


if __name__ == "__main__":
    main()
