"""Within-cycle forecasts: crossing probability, timing and Distance to Drift (Sections 3.4-3.5)."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view
from scipy.special import ndtr
from scipy.stats import norm

from src import config
from src.panel import Panel


def crossing_probability(
    y: np.ndarray, boundary: np.ndarray, sigma: np.ndarray, horizon: float, beta: float = config.BETA
) -> np.ndarray:
    """Probability of leaving (-L, L) within ``horizon`` observations, Equation (8).

    min{1, 2 Phi(-(L + beta sigma - y)/(sigma sqrt(h))) + 2 Phi(-(L + beta sigma + y)/(sigma sqrt(h)))}
    """
    scale = sigma * np.sqrt(horizon)
    corrected = boundary + beta * sigma
    return np.minimum(2 * (ndtr(-(corrected - y) / scale) + ndtr(-(corrected + y) / scale)), 1.0)


def timing_horizon(
    y: np.ndarray, boundary: np.ndarray, sigma: np.ndarray, p: float, beta: float = config.BETA
) -> np.ndarray:
    """Real-valued one-boundary horizon h_near(p) = (d / (sigma z_p))^2, Proposition 3.

    d = L + beta sigma - |y| and z_p = Phi^{-1}(1 - p/2).
    """
    distance = boundary + beta * sigma - np.abs(y)
    return (distance / (sigma * norm.ppf(1 - p / 2))) ** 2


def distance_to_drift(y: np.ndarray, boundary: np.ndarray, sigma: np.ndarray, horizon: float) -> np.ndarray:
    """DD_t(h) = (L - |y|) / (sigma sqrt(h)); smaller values mean higher crossing risk."""
    return (boundary - np.abs(y)) / (sigma * np.sqrt(horizon))


def first_exit(path: np.ndarray, boundary: float) -> float:
    """First offset t >= 1 with |path[t]| > boundary, or infinity."""
    outside = np.flatnonzero(np.abs(path[1:]) > boundary)
    return float(outside[0] + 1) if len(outside) else np.inf


def cycle_path(
    x: np.ndarray, origin_pos: int, vol_window: int = config.VOL_WINDOW, follow_up: int = config.FOLLOW_UP
) -> tuple[np.ndarray, np.ndarray]:
    """Y_t = X_t - X_c and the forecast volatility for offsets 0..``follow_up``.

    The volatility at offset t is the standard deviation of the ``vol_window`` daily
    changes ending at t (the paper does not specify the estimator beyond the window).
    """
    if origin_pos < vol_window or origin_pos + follow_up >= len(x):
        raise ValueError("The cycle needs vol_window observations before and follow_up after its origin")
    changes = np.diff(x[origin_pos - vol_window : origin_pos + follow_up + 1])
    sigma = sliding_window_view(changes, vol_window).std(axis=1, ddof=1)
    y = x[origin_pos : origin_pos + follow_up + 1] - x[origin_pos]
    return y, sigma


def cycle_forecasts(
    y: np.ndarray,
    sigma: np.ndarray,
    boundary: float,
    step: int = config.FORECAST_STEP,
    horizons: tuple[int, ...] = config.HORIZONS,
    variance_window: int = config.VARIANCE_WINDOW,
) -> pd.DataFrame:
    """Forecasts every ``step`` observations of one cycle until its first crossing.

    ``y`` and ``sigma`` come from :func:`cycle_path`. The outcome and probability of
    horizon h are missing when t + h lies beyond the follow-up of the cycle.
    """
    follow_up = len(y) - 1
    exit_offset = first_exit(y, boundary)
    offsets = np.arange(0, int(min(exit_offset, follow_up)), step)
    position, scale = y[offsets], sigma[offsets]
    assert (scale > 0).all(), "Forecast volatility must be positive"
    time_to_cross = exit_offset - offsets
    squared = np.concatenate([[0.0], np.cumsum(np.diff(y) ** 2)])
    observable = offsets + variance_window <= follow_up
    later = np.minimum(offsets + variance_window, follow_up)
    realised = (squared[later] - squared[offsets]) / variance_window
    frame = pd.DataFrame({
        "offset": offsets,
        "y": position,
        "sigma": scale,
        "boundary": boundary,
        "time_to_cross": time_to_cross,
        "remaining": follow_up - offsets,
        "variance_ratio": np.where(observable, realised / scale**2, np.nan),
    })
    for h in horizons:
        seen = offsets + h <= follow_up
        frame[f"outcome_{h}"] = np.where(seen, time_to_cross <= h, np.nan)
        frame[f"probability_{h}"] = np.where(seen, crossing_probability(position, boundary, scale, h), np.nan)
    return frame


def build_forecasts(
    panel: Panel,
    cycles: pd.DataFrame,
    boundaries: np.ndarray,
    horizons: tuple[int, ...] = config.HORIZONS,
    step: int = config.FORECAST_STEP,
    vol_window: int = config.VOL_WINDOW,
    follow_up: int = config.FOLLOW_UP,
) -> pd.DataFrame:
    """Forecasts of every cycle; ``boundaries[i]`` is the boundary of ``cycles`` row ``i``.

    Adds ``series``, ``start_index``, ``evaluation`` (cycle-start date on or after the split)
    and ``training`` (the follow-up of the cycle ends before the split).
    """
    split = np.datetime64(panel.spec.split)
    parts, lengths = [], []
    for row, boundary in zip(cycles.itertuples(index=False), boundaries, strict=True):
        y, sigma = cycle_path(panel.series[row.series].x, row.origin_pos, vol_window, follow_up)
        parts.append(cycle_forecasts(y, sigma, boundary, step, horizons))
        lengths.append(len(parts[-1]))
    forecasts = pd.concat(parts, ignore_index=True)
    for column, values in (
        ("series", cycles["series"].to_numpy()),
        ("start_index", cycles["start_index"].to_numpy()),
        ("evaluation", cycles["start_date"].to_numpy() >= split),
        ("training", cycles["end_date"].to_numpy() < split),
    ):
        forecasts[column] = np.repeat(values, lengths)
    forecasts["series"] = forecasts["series"].astype("category")
    return forecasts


def alert_records(
    panel: Panel,
    cycles: pd.DataFrame,
    boundaries: np.ndarray,
    step: int = config.FORECAST_STEP,
    horizon: int = config.ALERT_HORIZON,
    threshold: float = config.ALERT_THRESHOLD,
    vol_window: int = config.VOL_WINDOW,
    follow_up: int = config.FOLLOW_UP,
) -> pd.DataFrame:
    """Alert outcome of every cycle (Section 4.4).

    An alert is issued at the first forecast, one every ``step`` observations before the
    first crossing, whose ``horizon``-observation crossing probability is at least
    ``threshold``. ``lead`` counts observations from the alert to the crossing.
    """
    rows = []
    for row, boundary in zip(cycles.itertuples(index=False), boundaries, strict=True):
        y, sigma = cycle_path(panel.series[row.series].x, row.origin_pos, vol_window, follow_up)
        exit_offset = first_exit(y, boundary)
        offsets = np.arange(0, int(min(exit_offset, follow_up)), step)
        probability = crossing_probability(y[offsets], boundary, sigma[offsets], horizon)
        above = offsets[probability >= threshold]
        crossed, alerted = bool(np.isfinite(exit_offset)), bool(len(above))
        lead = exit_offset - above[0] if crossed and alerted else np.nan
        rows.append((row.series, row.start_index, crossed, alerted, lead))
    return pd.DataFrame(rows, columns=["series", "start_index", "crossed", "alerted", "lead"])


def example_cycle(
    panel: Panel,
    series_name: str,
    origin_pos: int,
    boundary: float,
    horizon: int = config.ALERT_HORIZON,
    vol_window: int = config.VOL_WINDOW,
    follow_up: int = config.FOLLOW_UP,
) -> pd.DataFrame:
    """Daily path of one cycle: Y, the 30-observation probability and the median timing h_near(0.5).

    The forecast columns are missing from the first crossing on.
    """
    series = panel.series[series_name]
    y, sigma = cycle_path(series.x, origin_pos, vol_window, follow_up)
    exit_offset = first_exit(y, boundary)
    active = np.arange(follow_up + 1) < exit_offset
    return pd.DataFrame({
        "date": series.dates[origin_pos : origin_pos + follow_up + 1],
        "offset": np.arange(follow_up + 1),
        "y": y,
        "sigma": sigma,
        "boundary": boundary,
        "probability": np.where(active, crossing_probability(y, boundary, sigma, horizon), np.nan),
        "median_time": np.where(active, timing_horizon(y, boundary, sigma, 0.5), np.nan),
    })
