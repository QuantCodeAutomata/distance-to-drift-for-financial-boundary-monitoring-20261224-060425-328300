"""Verdicts of replicated values against the values printed in the paper."""

import pandas as pd

REPRODUCED = "reproduced"
PARTIAL = "partially reproduced"
NOT_REPRODUCED = "not reproduced"
RELATIVE_CLOSE = 0.10  # largest relative difference counted as reproduced
RELATIVE_MATERIAL = 0.50  # relative difference above which a value is not reproduced
COLUMNS = ["sample", "setting", "metric", "paper", "replication", "verdict"]


def verdict(value: float, paper: float, decimals: int, interval: tuple[float, float] | None = None) -> str:
    """Compare ``value`` with the printed ``paper`` value.

    Reproduced: inside the paper's interval, or with the same sign within 10% of the
    paper's value or within the rounding of its ``decimals``. Not reproduced: opposite
    sign or more than 50% away. Otherwise partially reproduced.
    """
    if interval is not None and interval[0] <= value <= interval[1]:
        return REPRODUCED
    difference = abs(value - paper)
    rounding = 0.5 * 10.0**-decimals
    if difference <= rounding:
        return REPRODUCED
    if value * paper < 0 or difference > RELATIVE_MATERIAL * abs(paper):
        return NOT_REPRODUCED
    return REPRODUCED if difference <= RELATIVE_CLOSE * abs(paper) else PARTIAL


def range_verdict(value: float, bounds: tuple[float, float], decimals: int) -> str:
    """Reproduced if ``value`` lies in the range stated by the paper, at its printed rounding."""
    rounding = 0.5 * 10.0**-decimals
    return REPRODUCED if bounds[0] - rounding <= value <= bounds[1] + rounding else NOT_REPRODUCED


class Comparison:
    """Rows of a paper-against-replication table."""

    def __init__(self) -> None:
        self.rows: list[tuple] = []

    def value(
        self, sample: str, setting: str, metric: str, paper: float, value: float, decimals: int,
        interval: tuple[float, float] | None = None,
    ) -> None:
        """Add a printed value."""
        outcome = verdict(value, paper, decimals, interval)
        printed = f"{paper:.{decimals}f}"
        if interval is not None:
            printed += f" [{interval[0]:.{decimals}f}, {interval[1]:.{decimals}f}]"
        self.rows.append((sample, setting, metric, printed, f"{value:.{decimals + 1 if decimals else 1}f}", outcome))

    def within(
        self, sample: str, setting: str, metric: str, bounds: tuple[float, float], value: float, decimals: int
    ) -> None:
        """Add a value for which the paper states a range."""
        printed = f"{bounds[0]:.{decimals}f} to {bounds[1]:.{decimals}f}"
        outcome = range_verdict(value, bounds, decimals)
        self.rows.append((sample, setting, metric, printed, f"{value:.{decimals + 1}f}", outcome))

    def claim(self, sample: str, setting: str, metric: str, paper: str, value: str, holds: bool) -> None:
        """Add a qualitative result of the paper."""
        self.rows.append((sample, setting, metric, paper, value, REPRODUCED if holds else NOT_REPRODUCED))

    def table(self) -> pd.DataFrame:
        """The collected rows."""
        return pd.DataFrame(self.rows, columns=COLUMNS)
