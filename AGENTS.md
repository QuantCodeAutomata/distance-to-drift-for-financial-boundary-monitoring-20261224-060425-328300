# Guide for contributors and coding agents

Replication of Abdullah Karasan and Gerhard-Wilhelm Weber, *Distance to Drift for Financial Boundary
Monitoring*, arXiv:2612.39067v1 (2026): Tables 1-4, Figures 1-3 and the alert rule of Section 4.4.

## Layout

- `src/` method code (panel, boundaries, forecasts, evaluation, ranking, comparison with the paper)
- `exp/` experiment scripts; `exp/common.py` holds shared loading and saving
- `data/data_loader.py` the only place that downloads data
- `tests/` pytest tests
- `results/` aggregate tables, figures and `RESULTS.md`

## Commands

```bash
pip install -r requirements.txt
cp .env.example .env                       # fill in both API keys
python -m pytest                           # all tests
python -m pytest -m "not market_data"      # tests without data access
python -m exp.exp1_descriptive             # Table 1
python -m exp.exp2_calibration             # Table 2, Figure 2
python -m exp.exp3_probabilities           # Table 3, Figure 3a-b
python -m exp.exp4_alerts                  # alert rule
python -m exp.exp5_timing                  # Table 4, Figure 3c
python -m exp.exp6_ranking                 # AUC columns of Table 3
python -m exp.exp7_example                 # Figure 1
python -m exp.check_crypto_source          # cryptocurrency results on Yahoo Finance data alone
./reproduce.sh                             # tests and all of the above
```

Every command runs the paper's full configuration.

## Conventions

- Parameters live only in `src/config.py`; printed values of the paper in `src/paper_values.py`.
- Data is loaded only through `data/`; downloads are cached in the system temporary directory and
  never committed, and neither is any date-indexed series.
- Unit tests use synthetic series; tests marked `market_data` use a cached slice of real data and are
  skipped without API keys.
- API keys belong only in an uncommitted `.env`.
- A rerun overwrites the tables and figures in `results/`. Check the numbers and verdicts in
  `results/RESULTS.md` against the new files and update them by hand.
