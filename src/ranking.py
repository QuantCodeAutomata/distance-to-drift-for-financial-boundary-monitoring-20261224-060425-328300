"""Ranking of forecasts by crossing risk: Distance to Drift against relative proximity (Section 4.6)."""

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from src import config
from src.bootstrap import block_labels
from src.forecasts import distance_to_drift


def block_gain_t(outcome: np.ndarray, first: np.ndarray, second: np.ndarray, blocks: np.ndarray) -> float:
    """t-statistic of the AUC difference ``first - second`` computed within each block.

    Blocks without both outcomes are skipped (authors' code; the paper does not specify the test).
    """
    frame = pd.DataFrame({"outcome": outcome, "first": first, "second": second, "block": blocks})
    gains = [
        roc_auc_score(group["outcome"], group["first"]) - roc_auc_score(group["outcome"], group["second"])
        for _, group in frame.groupby("block")
        if 0 < group["outcome"].sum() < len(group)
    ]
    if len(gains) < 2:
        return np.nan
    return float(np.mean(gains) / (np.std(gains, ddof=1) / np.sqrt(len(gains))))


def ranking_table(forecasts: pd.DataFrame, horizons: tuple[int, ...] = config.HORIZONS) -> pd.DataFrame:
    """Pooled AUC of Distance to Drift and of relative proximity, one row per horizon.

    The positive class is a crossing within h. Distance to Drift enters with a negative sign
    (smaller means riskier). ``auc_formula`` ranks by the probability of Equation (8), the
    score used in the authors' code.
    """
    data = forecasts[forecasts["evaluation"]]
    rows = []
    for h in horizons:
        known = data.dropna(subset=[f"outcome_{h}"])
        outcome = known[f"outcome_{h}"].to_numpy()
        y, boundary, sigma = (known[c].to_numpy() for c in ("y", "boundary", "sigma"))
        score = -distance_to_drift(y, boundary, sigma, h)
        proximity = np.abs(y) / boundary
        probability = known[f"probability_{h}"].to_numpy()
        blocks = block_labels(known["start_index"].to_numpy())
        auc_dd = roc_auc_score(outcome, score)
        auc_proximity = roc_auc_score(outcome, proximity)
        auc_formula = roc_auc_score(outcome, probability)
        t_dd = block_gain_t(outcome, score, proximity, blocks)
        t_formula = block_gain_t(outcome, probability, proximity, blocks)
        rows.append({
            "horizon": h,
            "auc_dd": auc_dd,
            "auc_proximity": auc_proximity,
            "gain": auc_dd - auc_proximity,
            "gain_t": t_dd,
            "significant": bool(abs(t_dd) > config.SIGNIFICANCE_CRITICAL_T),
            "auc_formula": auc_formula,
            "gain_formula": auc_formula - auc_proximity,
            "gain_formula_t": t_formula,
            "significant_formula": bool(abs(t_formula) > config.SIGNIFICANCE_CRITICAL_T),
        })
    return pd.DataFrame(rows)
