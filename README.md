# Distance to Drift for Financial Boundary Monitoring

Replication of Abdullah Karasan and Gerhard-Wilhelm Weber, *Distance to Drift for Financial
Boundary Monitoring*, arXiv:2612.39067v1 (2026). Authors' code:
<https://github.com/abdullahkarasan/distance-to-drift>.

The paper monitors financial series against a review boundary that is fixed for each
monitoring cycle. It turns the distance to that boundary, scaled by volatility (the
*Distance to Drift*), into crossing probabilities, times to crossing and review priorities.

## Experiments

| Command | Content | Paper |
|---|---|---|
| `python -m exp.exp1_descriptive` | Data, inclusion criteria, descriptive statistics | Section 4.1, Table 1 |
| `python -m exp.exp2_calibration` | Feedback and normal-multiplier boundaries | Section 4.3, Table 2, Figure 2 |
| `python -m exp.exp3_probabilities` | Crossing probabilities, isotonic recalibration | Section 4.4, Table 3, Figure 3a-b |
| `python -m exp.exp4_alerts` | Alert rule at a 30-observation probability of 0.25 | Section 4.4 |
| `python -m exp.exp5_timing` | Coverage of the timing forecast | Section 4.5, Table 4, Figure 3c |
| `python -m exp.exp6_ranking` | Ranking by Distance to Drift and by proximity | Section 4.6, Table 3 |
| `python -m exp.exp7_example` | JPMorgan Chase cycle from 7 January 2020 | Section 4.2, Figure 1 |

Tables and figures are written to `results/`; `results/RESULTS.md` compares them with the paper.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # then fill in both API keys
```

## Running

```bash
python -m pytest                          # all tests
python -m pytest -m "not market_data"     # tests that need no data access
./reproduce.sh                            # tests and all experiments
```

Every experiment runs the paper's full configuration: the whole universe and sample period.

## Data

| Sample | Source |
|---|---|
| S&P 100 stocks | QuantX Dataloader (dividend- and split-adjusted daily bars) |
| Exchange rates | FRED, Federal Reserve H.10 series |
| Cryptocurrencies | QuantX Dataloader; Yahoo Finance for histories the Dataloader does not cover |
| Market indicators | FRED; the two term spreads from Massive Treasury yields |

Downloads are cached in the system temporary directory and are not part of the repository.

## Layout

- `src/` method: panel, boundaries, forecasts, evaluation, ranking; parameters in `src/config.py`
- `exp/` experiment scripts
- `data/data_loader.py` data loading
- `tests/` unit tests on synthetic series and workflow tests on a market-data slice
