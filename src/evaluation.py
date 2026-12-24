"""Evaluation of the crossing-probability forecasts (Section 4.4, Table 3, Figure 3)."""

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import brier_score_loss

from src import config
from src.bootstrap import block_bootstrap_ratio


def fit_isotonic_maps(
    forecasts: pd.DataFrame, horizons: tuple[int, ...] = config.HORIZONS
) -> dict[int, IsotonicRegression]:
    """Monotone maps m_{a,h} (Section 3.9) fitted on cycles whose follow-up ends before the split."""
    training = forecasts[forecasts["training"]]
    maps = {}
    for h in horizons:
        known = training.dropna(subset=[f"outcome_{h}"])
        if known.empty:
            raise ValueError(f"No pre-split forecast with a known outcome at horizon {h}")
        model = IsotonicRegression(y_min=0.0, y_max=1.0, increasing=True, out_of_bounds="clip")
        maps[h] = model.fit(known[f"probability_{h}"], known[f"outcome_{h}"])
    return maps


def evaluation_forecasts(
    forecasts: pd.DataFrame, maps: dict[int, IsotonicRegression], horizon: int
) -> pd.DataFrame:
    """Evaluation forecasts with a known outcome at ``horizon``.

    Columns: ``start_index``, ``outcome``, ``formula`` (Equation 8) and ``mapped`` (m_{a,h}).
    """
    known = forecasts[forecasts["evaluation"]].dropna(subset=[f"outcome_{horizon}"])
    formula = known[f"probability_{horizon}"].to_numpy()
    return pd.DataFrame({
        "start_index": known["start_index"].to_numpy(),
        "outcome": known[f"outcome_{horizon}"].to_numpy(),
        "formula": formula,
        "mapped": maps[horizon].predict(formula),
    })


def brier_skill(outcome: np.ndarray, probability: np.ndarray) -> float:
    """1 - Brier / Brier of the constant forecast equal to the observed frequency."""
    constant = np.full(len(outcome), np.mean(outcome))
    return float(1 - brier_score_loss(outcome, probability) / brier_score_loss(outcome, constant))


def probability_table(
    forecasts: pd.DataFrame,
    maps: dict[int, IsotonicRegression],
    horizons: tuple[int, ...] = config.HORIZONS,
) -> pd.DataFrame:
    """P/O ratios with intervals and Brier skill, one row per horizon.

    P/O is the mean predicted probability divided by the observed crossing frequency.
    """
    rows = []
    for h in horizons:
        data = evaluation_forecasts(forecasts, maps, h)
        row = {"horizon": h, "forecasts": len(data), "observed": data["outcome"].mean()}
        for label in ("formula", "mapped"):
            interval = block_bootstrap_ratio(data[label], data["outcome"], data["start_index"])
            row |= {f"po_{label}": interval.estimate, f"po_{label}_lower": interval.lower,
                    f"po_{label}_upper": interval.upper,
                    f"brier_skill_{label}": brier_skill(data["outcome"], data[label])}
        rows.append(row)
    return pd.DataFrame(rows)


def reliability_table(
    forecasts: pd.DataFrame,
    maps: dict[int, IsotonicRegression],
    horizon: int = config.RELIABILITY_HORIZON,
    edges: tuple[float, ...] = config.RELIABILITY_BIN_EDGES,
) -> pd.DataFrame:
    """Mean probability and observed frequency per probability bin, before and after recalibration.

    Columns: ``forecast`` (``formula`` or ``mapped``), ``bin_lower``, ``predicted``, ``observed``, ``count``.
    """
    data = evaluation_forecasts(forecasts, maps, horizon)
    tables = []
    for label in ("formula", "mapped"):
        bins = pd.cut(data[label], list(edges), right=False, labels=list(edges[:-1]))
        grouped = data.groupby(bins, observed=True).agg(
            predicted=(label, "mean"), observed=("outcome", "mean"), count=("outcome", "size")
        )
        tables.append(grouped.rename_axis("bin_lower").reset_index().assign(forecast=label))
    table = pd.concat(tables, ignore_index=True)
    return table[["forecast", "bin_lower", "predicted", "observed", "count"]]


def low_probability_diagnosis(
    forecasts: pd.DataFrame,
    maps: dict[int, IsotonicRegression],
    horizon: int = config.RELIABILITY_HORIZON,
    threshold: float = config.LOW_PROBABILITY,
) -> dict[str, float]:
    """Share, mean probability, observed frequency and crossing share of forecasts below ``threshold``."""
    data = evaluation_forecasts(forecasts, maps, horizon)
    low = data["formula"] < threshold
    return {
        "low_share": float(low.mean()),
        "low_mean_probability": float(data.loc[low, "formula"].mean()),
        "low_observed": float(data.loc[low, "outcome"].mean()),
        "low_share_of_crossings": float(data.loc[low, "outcome"].sum() / data["outcome"].sum()),
    }


def variance_ratio_summary(forecasts: pd.DataFrame) -> dict[str, float]:
    """Median and mean of realised over estimated variance for the next 60 observations."""
    ratio = forecasts.loc[forecasts["evaluation"], "variance_ratio"].dropna()
    return {"variance_ratio_median": float(ratio.median()), "variance_ratio_mean": float(ratio.mean())}
