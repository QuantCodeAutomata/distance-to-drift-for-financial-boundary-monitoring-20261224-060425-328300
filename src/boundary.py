"""Monitoring cycles and review boundaries (Sections 3.8 and 4.2, Definition 2)."""

import numpy as np
import pandas as pd
from scipy.signal import lfilter
from scipy.stats import norm

from src import config
from src.panel import Panel


def ewma_variance(
    changes: np.ndarray, lam: float = config.EWMA_LAMBDA, init_obs: int = config.EWMA_INIT_OBS
) -> np.ndarray:
    """EWMA variance of the daily changes, Equation (15).

    ``changes[i]`` is X_{i+1} - X_i and the returned element ``i`` uses changes up to and
    including it. The first ``init_obs`` elements hold the sample variance of the first
    ``init_obs`` changes, which starts the recursion (the paper does not specify it).
    """
    changes = np.asarray(changes, dtype=float)
    if len(changes) <= init_obs:
        raise ValueError(f"Need more than {init_obs} changes, got {len(changes)}")
    variance = np.full(len(changes), np.var(changes[:init_obs], ddof=1))
    # v_i = lam * v_{i-1} + (1 - lam) * changes_i^2, as a linear filter started at v_{init_obs - 1}
    variance[init_obs:], _ = lfilter(
        [1.0 - lam], [1.0, -lam], changes[init_obs:] ** 2, zi=[lam * variance[init_obs - 1]]
    )
    return variance


def normal_multiplier(alpha: float, horizon: int = config.REVIEW_HORIZON, beta: float = config.BETA) -> float:
    """Gaussian boundary in daily volatilities: Phi^{-1}(1 - alpha/4) sqrt(T) - beta (Corollary 1)."""
    if not 0 < alpha < 1:
        raise ValueError(f"alpha must lie in (0, 1), got {alpha}")
    return float(norm.ppf(1 - alpha / 4) * np.sqrt(horizon) - beta)


def calendar_origins(
    panel: Panel,
    step: int = config.CYCLE_STEP,
    burn_in: int = config.CALENDAR_BURN_IN,
    follow_up: int = config.FOLLOW_UP,
) -> np.ndarray:
    """Cycle-start dates: every ``step`` observations of the calendar of the sample.

    The calendar is the union of the observation dates of the sample. It starts after
    ``burn_in`` observations and ends where a follow-up of ``follow_up`` observations
    no longer fits.
    """
    calendar = np.unique(np.concatenate([series.dates for series in panel.series.values()]))
    return calendar[burn_in : len(calendar) - follow_up - 1 : step]


def build_cycles(
    panel: Panel,
    origins: np.ndarray,
    horizon: int = config.REVIEW_HORIZON,
    follow_up: int = config.FOLLOW_UP,
    min_history: int = config.MIN_HISTORY_OBS,
) -> pd.DataFrame:
    """One row per series and cycle-start date with a complete follow-up.

    Columns: ``series``, ``start_index`` (position in ``origins``), ``origin_pos``
    (position of the reference observation in the series), ``start_date`` (cycle-start
    date in the sample calendar), ``origin_date`` (date of the reference observation),
    ``completion_date`` (end of the review horizon), ``end_date`` (end of the follow-up),
    ``sigma`` (EWMA scale at the origin) and ``departure``, the standardised largest
    departure M of Equation (16).
    """
    rows = []
    for name, series in panel.series.items():
        x = series.x
        variance = ewma_variance(np.diff(x))
        positions = np.searchsorted(series.dates, origins, side="right") - 1
        for start_index, pos in enumerate(positions):
            if pos < min_history or pos + follow_up >= len(x):
                continue
            sigma = np.sqrt(variance[pos - 1])  # uses changes up to the origin only
            largest = np.abs(x[pos + 1 : pos + horizon + 1] - x[pos]).max()
            rows.append((name, start_index, pos, origins[start_index], series.dates[pos], series.dates[pos + horizon],
                         series.dates[pos + follow_up], sigma, largest / sigma))
    cycles = pd.DataFrame(rows, columns=["series", "start_index", "origin_pos", "start_date",
                                         "origin_date",
                                         "completion_date", "end_date", "sigma", "departure"])
    if cycles.empty:
        raise ValueError("No cycle has a complete follow-up")
    assert (cycles["sigma"] > 0).all(), "EWMA scale must be positive"
    return cycles


def feedback_multipliers(
    cycles: pd.DataFrame,
    origins: np.ndarray,
    alphas: tuple[float, ...] = config.ALPHAS_FIGURE2,
    window_days: int = config.BOUNDARY_WINDOW_DAYS,
    min_values: int = config.MIN_COMPLETED_VALUES,
    horizon: int = config.REVIEW_HORIZON,
) -> pd.DataFrame:
    """Feedback multiplier k_c(alpha) of Definition 2 at every cycle-start date.

    k_c is the empirical (1 - alpha) quantile of the departures of all series of the
    sample whose origins lie in the preceding ``window_days`` calendar days and whose
    review horizons are completed (s + T <= c). The Gaussian multiplier is used when
    fewer than ``min_values`` completed values exist.
    """
    started = cycles["origin_date"].to_numpy()
    completed = cycles["completion_date"].to_numpy()
    departures = cycles["departure"].to_numpy()
    window = np.timedelta64(window_days, "D")
    table = np.empty((len(origins), len(alphas)))
    counts = np.empty(len(origins), dtype=int)
    for i, origin in enumerate(origins):
        past = departures[(completed <= origin) & (started >= origin - window)]
        counts[i] = len(past)
        if len(past) >= min_values:
            table[i] = np.quantile(past, [1 - alpha for alpha in alphas])
        else:
            table[i] = [normal_multiplier(alpha, horizon) for alpha in alphas]
    multipliers = pd.DataFrame(table, columns=list(alphas))
    multipliers["completed_values"] = counts
    return multipliers
