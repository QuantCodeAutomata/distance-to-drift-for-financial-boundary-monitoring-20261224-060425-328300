"""Loading, saving and logging shared by the experiment scripts."""

import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from data.data_loader import load_sample
from src.monitoring import SampleRun, run_monitoring
from src.panel import build_panel

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"
LABELS = {"stocks": "Stocks", "fx": "Exchange rates", "crypto": "Cryptocurrencies", "indicators": "Market indicators"}
COLOURS = {"stocks": "#0072B2", "fx": "#D55E00", "crypto": "#009E73", "indicators": "#CC79A7"}
MARKERS = {"stocks": "o", "fx": "s", "crypto": "^", "indicators": "D"}

logger = logging.getLogger("exp")


def load_run(sample: str) -> tuple[SampleRun, dict]:
    """Load a sample, apply the inclusion criteria and build its cycles and multipliers."""
    data, meta = load_sample(sample)
    run = run_monitoring(build_panel(data, sample))
    series = run.panel.series.values()
    logger.info(
        "%s: %d of %d series, %d observations, %s to %s, %d cycles",
        sample, len(run.panel.series), len(data), sum(len(s.x) for s in series),
        min(s.dates[0] for s in series).astype("datetime64[D]"),
        max(s.dates[-1] for s in series).astype("datetime64[D]"), len(run.cycles),
    )
    return run, meta


def save_table(table: pd.DataFrame, name: str) -> None:
    """Write an aggregate table to results/ and print it."""
    RESULTS_DIR.mkdir(exist_ok=True)
    table.to_csv(RESULTS_DIR / f"{name}.csv", index=False, float_format="%.6g")
    print(f"\n{name}\n{table.to_string(index=False)}")


def save_figure(figure: plt.Figure, name: str) -> None:
    """Write a static figure to results/."""
    RESULTS_DIR.mkdir(exist_ok=True)
    figure.tight_layout()
    figure.savefig(RESULTS_DIR / f"{name}.png", dpi=200)
    plt.close(figure)


def setup_logging() -> None:
    """Configure the log format of the experiment scripts."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
