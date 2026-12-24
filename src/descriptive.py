"""Descriptive statistics of daily changes (Table 1)."""

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, norm

from src import config
from src.panel import Panel


def change_statistics(x: np.ndarray, annualisation: int, sigmas: float = config.TAIL_SIGMAS) -> dict[str, float]:
    """Statistics of the daily changes of one series.

    Annualised volatility, excess kurtosis, frequency of |change| > ``sigmas`` standard
    deviations relative to the normal frequency 2 Phi(-sigmas), and the first
    autocorrelation of squared changes.
    """
    changes = np.diff(np.asarray(x, dtype=float))
    if len(changes) < 3:
        raise ValueError("At least four observations are needed")
    deviation = changes.std(ddof=1)
    squared = changes**2
    return {
        "observations": len(x),
        "annualised_volatility": deviation * np.sqrt(annualisation),
        "excess_kurtosis": float(kurtosis(changes, fisher=True)),
        "tail_ratio": float(np.mean(np.abs(changes) > sigmas * deviation) / (2 * norm.sf(sigmas))),
        "squared_autocorrelation": float(np.corrcoef(squared[1:], squared[:-1])[0, 1]),
    }


def sample_summary(panel: Panel) -> dict[str, float]:
    """Medians across the series of a sample, with the series and observation counts."""
    table = pd.DataFrame(
        [change_statistics(series.x, panel.spec.annualisation) for series in panel.series.values()]
    )
    summary = table.median().to_dict()
    if not panel.spec.log:
        summary["annualised_volatility"] = np.nan  # levels in different units; not reported in Table 1
    return {"series": len(table), "total_observations": int(table["observations"].sum()), **summary}
