"""Coverage of the real-valued one-boundary timing forecast h_near(p) (Section 4.5, Table 4, Figure 3c)."""

import pandas as pd

from src import config
from src.bootstrap import block_bootstrap_ratio
from src.forecasts import timing_horizon


def timing_table(forecasts: pd.DataFrame, ps: tuple[float, ...] = config.TIMING_PS_FIGURE3) -> pd.DataFrame:
    """Observed fraction of crossings within h_near(p), evaluation forecasts.

    Only forecasts whose horizon fits in the remaining follow-up are eligible. Columns:
    ``p``, ``eligible``, ``median_horizon``, ``observed``, ``lower``, ``upper``.
    """
    data = forecasts[forecasts["evaluation"]]
    rows = []
    for p in ps:
        horizon = timing_horizon(data["y"].to_numpy(), data["boundary"].to_numpy(), data["sigma"].to_numpy(), p)
        eligible = horizon <= data["remaining"].to_numpy()
        if not eligible.any():
            raise ValueError(f"No forecast has a horizon within the follow-up for p={p}")
        crossed = data["time_to_cross"].to_numpy()[eligible] <= horizon[eligible]
        starts = data["start_index"].to_numpy()[eligible]
        interval = block_bootstrap_ratio(crossed, crossed * 0 + 1, starts)
        rows.append((p, int(eligible.sum()), float(pd.Series(horizon[eligible]).median()), *interval))
    return pd.DataFrame(rows, columns=["p", "eligible", "median_horizon", "observed", "lower", "upper"])
