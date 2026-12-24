"""The monitoring pipeline shared by all experiments: cycles, boundaries and forecasts."""

from typing import NamedTuple

import numpy as np
import pandas as pd

from src import config
from src.boundary import build_cycles, calendar_origins, feedback_multipliers, normal_multiplier
from src.forecasts import build_forecasts
from src.panel import Panel


class Design(NamedTuple):
    """Window lengths of the monitoring design; the defaults are the paper's (Section 4.2)."""

    horizon: int = config.REVIEW_HORIZON
    follow_up: int = config.FOLLOW_UP
    burn_in: int = config.CALENDAR_BURN_IN
    min_history: int = config.MIN_HISTORY_OBS
    window_days: int = config.BOUNDARY_WINDOW_DAYS
    min_values: int = config.MIN_COMPLETED_VALUES
    vol_window: int = config.VOL_WINDOW


class SampleRun(NamedTuple):
    """Cycles and feedback multipliers of one data sample."""

    panel: Panel
    origins: np.ndarray
    cycles: pd.DataFrame
    multipliers: pd.DataFrame
    design: Design


def run_monitoring(
    panel: Panel, alphas: tuple[float, ...] = config.ALPHAS_FIGURE2, design: Design = Design()
) -> SampleRun:
    """Build the cycles of a sample and learn k_c(alpha) at every cycle-start date."""
    origins = calendar_origins(panel, burn_in=design.burn_in, follow_up=design.follow_up)
    cycles = build_cycles(panel, origins, design.horizon, design.follow_up, design.min_history)
    multipliers = feedback_multipliers(
        cycles, origins, alphas, design.window_days, design.min_values, design.horizon
    )
    return SampleRun(panel, origins, cycles, multipliers, design)


def evaluation_mask(run: SampleRun) -> np.ndarray:
    """Cycles whose start date lies on or after the sample split date (Section 4.2)."""
    return run.cycles["start_date"].to_numpy() >= np.datetime64(run.panel.spec.split)


def cycle_multipliers(run: SampleRun, alpha: float, rule: str) -> np.ndarray:
    """Boundary in daily volatilities of every cycle under the ``normal`` or ``feedback`` rule."""
    if rule == "normal":
        return np.full(len(run.cycles), normal_multiplier(alpha, run.design.horizon))
    if rule == "feedback":
        return run.multipliers[alpha].to_numpy()[run.cycles["start_index"].to_numpy()]
    raise ValueError(f"rule must be 'normal' or 'feedback', got {rule!r}")


def cycle_boundaries(run: SampleRun, alpha: float = config.ALPHA_MAIN, rule: str = "feedback") -> np.ndarray:
    """Boundary L_c = sigma_{E,c} k_c(alpha) of every cycle, in units of X."""
    return run.cycles["sigma"].to_numpy() * cycle_multipliers(run, alpha, rule)


def evaluation_and_training_forecasts(run: SampleRun) -> pd.DataFrame:
    """Forecasts of all cycles under the feedback boundary with alpha = 0.10."""
    return build_forecasts(
        run.panel, run.cycles, cycle_boundaries(run),
        vol_window=run.design.vol_window, follow_up=run.design.follow_up,
    )
