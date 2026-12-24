"""Alert rule on the 30-observation crossing probability (Section 4.4)."""

import pandas as pd

from src import config


def alert_summary(records: pd.DataFrame, min_notice: int = config.ALERT_MIN_NOTICE) -> dict[str, float]:
    """Coverage, lead time and false alerts from the records of :func:`src.forecasts.alert_records`.

    An alert is always issued before the first crossing, so ``alerted`` among crossed
    cycles is the share of crossings preceded by an alert.
    """
    crossed = records[records["crossed"]]
    quiet = records[~records["crossed"]]
    if crossed.empty or quiet.empty:
        raise ValueError("Both cycles with and without a crossing are needed")
    return {
        "cycles": len(records),
        "crossings": len(crossed),
        "preceded_by_alert": float(crossed["alerted"].mean()),
        "median_lead": float(crossed["lead"].median()),
        "at_least_min_notice": float((crossed["lead"] >= min_notice).mean()),
        "alert_without_crossing": float(quiet["alerted"].mean()),
    }
