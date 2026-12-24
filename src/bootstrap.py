"""Block bootstrap over consecutive cycle-start dates (Section 4.2)."""

from typing import NamedTuple

import numpy as np

from src import config


class Interval(NamedTuple):
    """Point estimate with a percentile bootstrap interval."""

    estimate: float
    lower: float
    upper: float


def block_labels(start_index: np.ndarray, block: int = config.BOOTSTRAP_BLOCK) -> np.ndarray:
    """Block of each observation: ``block`` consecutive cycle-start dates form one block."""
    return np.asarray(start_index) // block


def block_bootstrap_ratio(
    numerator: np.ndarray,
    denominator: np.ndarray,
    start_index: np.ndarray,
    scale: float = 1.0,
    block: int = config.BOOTSTRAP_BLOCK,
    draws: int = config.BOOTSTRAP_DRAWS,
    level: float = config.BOOTSTRAP_LEVEL,
    seed: int = config.RANDOM_SEED,
) -> Interval:
    """sum(numerator) / sum(denominator) / scale with blocks of start dates resampled."""
    if not len(numerator) == len(denominator) == len(start_index) > 0:
        raise ValueError("numerator, denominator and start_index need the same positive length")
    _, inverse = np.unique(block_labels(start_index, block), return_inverse=True)
    top = np.bincount(inverse, weights=np.asarray(numerator, dtype=float))
    bottom = np.bincount(inverse, weights=np.asarray(denominator, dtype=float))
    picks = np.random.default_rng(seed).integers(0, len(top), (draws, len(top)))
    ratios = top[picks].sum(axis=1) / bottom[picks].sum(axis=1) / scale
    tail = (1 - level) / 2
    lower, upper = np.quantile(ratios, [tail, 1 - tail])
    return Interval(float(top.sum() / bottom.sum() / scale), float(lower), float(upper))
