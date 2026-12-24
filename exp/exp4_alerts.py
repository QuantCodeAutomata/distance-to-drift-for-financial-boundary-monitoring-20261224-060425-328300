"""Alert rule: a 30-observation crossing probability of at least 0.25 (Section 4.4).

The main results evaluate the rule at the forecast dates of Section 4.2 (every fifth
observation). The supplementary rows evaluate it at every observation, as the authors'
code does.
"""

import pandas as pd

from exp.common import load_run, save_table, setup_logging
from src import config, paper_values
from src.alerts import alert_summary
from src.comparison import Comparison
from src.forecasts import alert_records
from src.monitoring import SampleRun, cycle_boundaries, evaluation_mask

# observations between evaluations of the rule
CADENCES = {"every fifth observation": config.FORECAST_STEP, "every observation": 1}
DECIMALS = {"preceded_by_alert": 2, "median_lead": 0, "at_least_min_notice": 2, "alert_without_crossing": 2}


def analyse(run: SampleRun) -> dict[str, dict[str, float]]:
    """Alert statistics of the evaluation cycles under the feedback boundary, by cadence."""
    mask = evaluation_mask(run)
    cycles, boundaries = run.cycles[mask], cycle_boundaries(run)[mask]
    return {
        label: alert_summary(alert_records(
            run.panel, cycles, boundaries, step=step,
            vol_window=run.design.vol_window, follow_up=run.design.follow_up,
        ))
        for label, step in CADENCES.items()
    }


def main() -> None:
    """Coverage, lead times and false alerts of the alert rule in the four samples."""
    setup_logging()
    rows, comparison = [], Comparison()
    for position, sample in enumerate(config.SAMPLES):
        run, _ = load_run(sample)
        for cadence, summary in analyse(run).items():
            rows.append({"sample": sample, "cadence": cadence, **summary})
            for metric, decimals in DECIMALS.items():
                comparison.value(sample, cadence, metric, paper_values.ALERT[metric][position],
                                 summary[metric], decimals)
    save_table(pd.DataFrame(rows), "alert_rule")
    save_table(comparison.table(), "comparison_exp4")


if __name__ == "__main__":
    main()
