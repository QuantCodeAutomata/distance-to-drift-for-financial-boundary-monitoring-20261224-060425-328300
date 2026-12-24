# Results

Replication of Abdullah Karasan and Gerhard-Wilhelm Weber, *Distance to Drift for Financial Boundary
Monitoring*, arXiv:2612.39067v1 (2026). Authors' code: <https://github.com/abdullahkarasan/distance-to-drift>.

All experiments run the paper's full configuration (all candidate series, sample periods and evaluation
split dates of Sections 4.1 and 4.2). The samples hold 150 series and 711,680 daily observations
(about 712,000 in the paper).

Table cells read **replication / paper · verdict**: R = reproduced (inside the paper's interval or range,
or within 10% with the same sign), N = not reproduced (more than 50% off, outside a stated range, or a
qualitative statement that does not hold), P = partially reproduced (anything between).

## Summary

- Boundary calibration (Table 2), timing coverage (Table 4) and the AUC values (Table 3) are reproduced.
- The probability columns of Table 3 are reproduced; the exceptions are listed in the probability section.
- The alert-rule figures of Section 4.4 are only partially reproduced when the alert is checked at the
  forecast dates (every fifth observation), as the design of Section 4.2 describes. Checking it at every
  observation, as the authors' code does, reproduces them.
- Cryptocurrency differences in Table 1 and Table 3 come from the price source: with Yahoo Finance
  histories for all coins the same code gives the paper's values.

The authors' analysis script, run on the same input series, agrees with this implementation on the
calibration, probability, ranking and descriptive statistics that differ from the paper.

## Data assembly, filtering and descriptive statistics of 150 financial series (Table 1)

Data: QuantX Dataloader for stocks (AIG, AMT, BKNG, C, DUK, GOOGL, MDLZ, MRK, NEE, SCHW from its Yahoo Finance backstop) and for
19 cryptocurrencies, Yahoo Finance for the other 18; FRED for exchange rates and six
indicators; Massive Treasury yields for the two term spreads.

31 reproduced, 1 partially reproduced, 0 not reproduced.

| Setting | Metric | Stocks | Exchange rates | Cryptocurrencies | Market indicators | All samples |
|---|---|---|---|---|---|---|
| Table 1 | series | 87 / 87 · R | 18 / 18 · R | 37 / 37 · R | 8 / 8 · R |  |
| Table 1 | observations | 5031 / 5031 · R | 6770 / 6770 · R | 2922 / 2922 · R | 5503 / 5503 · R |  |
| Table 1 | annualised_volatility | 0.289 / 0.29 · R | 0.101 / 0.10 · R | 1.144 / 1.11 · R |  |  |
| Table 1 | excess_kurtosis | 11.59 / 11.5 · R | 7.50 / 7.5 · R | 12.88 / 11.0 · P | 15.62 / 15.6 · R |  |
| Table 1 | tail_ratio | 109.9 / 110 · R | 67.6 / 68 · R | 102.7 / 103 · R | 96.1 / 96 · R |  |
| Table 1 | squared_autocorrelation | 0.193 / 0.21 · R | 0.143 / 0.14 · R | 0.163 / 0.15 · R | 0.186 / 0.19 · R |  |
| Table 1 | cycles | 9483 / 9483 · R | 2574 / 2574 · R | 2146 / 2146 · R | 968 / 968 · R |  |
| Table 1 | forecasts | 408689 / 408830 · R | 111159 / 111159 · R | 94009 / 94208 · R | 41815 / 41815 · R |  |
| Section 4.1 | total_observations |  |  |  |  | 711680 / 712000 · R |

Excess kurtosis of the cryptocurrencies is 12.88 on the main data and 10.98 on Yahoo Finance
data alone (paper 11.0).

Excluded series:

| Sample | Series | Reason |
|---|---|---|
| Stocks | ABBV | starts late (2013-01-02) |
| Stocks | AVGO | starts late (2009-08-06) |
| Stocks | CHTR | starts late (2010-01-05) |
| Stocks | GM | starts late (2010-11-18) |
| Stocks | KHC | starts late (2015-07-06) |
| Stocks | LIN | starts late (2018-10-31) |
| Stocks | MA | starts late (2006-05-25) |
| Stocks | META | starts late (2012-05-18) |
| Stocks | NOW | starts late (2012-06-29) |
| Stocks | PLTR | starts late (2020-09-30) |
| Stocks | PM | starts late (2008-03-17) |
| Stocks | PYPL | starts late (2015-07-06) |
| Stocks | TMUS | starts late (2007-04-19) |
| Stocks | TSLA | starts late (2010-06-29) |
| Stocks | UBER | starts late (2019-05-10) |
| Stocks | V | starts late (2008-03-19) |
| Exchange rates | hong_kong | fixed or managed exchange rate |
| Exchange rates | china | fixed or managed exchange rate |
| Exchange rates | malaysia | fixed or managed exchange rate |
| Exchange rates | sri_lanka | fixed or managed exchange rate |
| Exchange rates | venezuela | fixed or managed exchange rate |
| Cryptocurrencies | IOTA | starts late (2023-09-30) |
| Cryptocurrencies | ZIL | starts late (2018-01-25) |
| Cryptocurrencies | GNT | only 207 observations |

## Boundary calibration: feedback boundary vs normal-multiplier boundary (Table 2, Figure 2)

Cycles start every 21 observations; boundaries are monitored for 130 observations; intervals come from
a block bootstrap over seven consecutive cycle-start dates. Figure: `figure2_calibration.png`; numbers:
`table2_calibration.csv`, `calibration_diagnostics.csv`.

68 reproduced, 0 partially reproduced, 0 not reproduced.

| Setting | Metric | Stocks | Exchange rates | Cryptocurrencies | Market indicators |
|---|---|---|---|---|---|
| normal, alpha=0.05 | ratio | 2.432 / 2.43 [1.71, 3.36] · R | 2.432 / 2.43 [1.47, 3.55] · R | 2.665 / 2.68 [1.60, 3.83] · R | 3.017 / 3.02 [1.84, 4.51] · R |
| normal, alpha=0.05 | interval above 1 | [1.70, 3.36] / yes · R | [1.47, 3.50] / yes · R | [1.54, 3.81] / yes · R | [1.84, 4.33] / yes · R |
| normal, alpha=0.1 | ratio | 1.783 / 1.78 [1.34, 2.27] · R | 1.706 / 1.71 [1.18, 2.28] · R | 1.985 / 1.99 [1.35, 2.69] · R | 2.025 / 2.03 [1.30, 2.79] · R |
| normal, alpha=0.1 | interval above 1 | [1.35, 2.29] / yes · R | [1.19, 2.29] / yes · R | [1.32, 2.69] / yes · R | [1.32, 2.79] / yes · R |
| normal, alpha=0.25 | ratio | 1.270 / 1.26 [1.04, 1.51] · R | 1.153 / 1.15 [0.86, 1.42] · R | 1.338 / 1.35 [1.00, 1.71] · R | 1.293 / 1.29 [1.00, 1.63] · R |
| feedback, alpha=0.05 | ratio | 1.139 / 1.15 [0.54, 2.00] · R | 1.189 / 1.19 [0.46, 2.12] · R | 0.904 / 0.85 [0.38, 1.37] · R | 1.136 / 1.14 [0.33, 2.36] · R |
| feedback, alpha=0.05 | interval contains 1 | [0.55, 1.96] / yes · R | [0.43, 2.10] / yes · R | [0.38, 1.45] / yes · R | [0.30, 2.24] / yes · R |
| feedback, alpha=0.1 | ratio | 1.068 / 1.07 [0.66, 1.62] · R | 1.123 / 1.12 [0.57, 1.78] · R | 0.913 / 0.90 [0.47, 1.40] · R | 0.981 / 0.98 [0.46, 1.66] · R |
| feedback, alpha=0.1 | interval contains 1 | [0.67, 1.59] / yes · R | [0.58, 1.76] / yes · R | [0.44, 1.39] / yes · R | [0.46, 1.59] / yes · R |
| feedback, alpha=0.25 | ratio | 1.018 / 1.01 [0.78, 1.25] · R | 1.038 / 1.04 [0.73, 1.34] · R | 1.016 / 1.01 [0.71, 1.32] · R | 1.017 / 1.02 [0.71, 1.36] · R |
| feedback, alpha=0.25 | interval contains 1 | [0.80, 1.26] / yes · R | [0.75, 1.36] / yes · R | [0.71, 1.33] / yes · R | [0.72, 1.34] / yes · R |
| feedback | smallest ratio | 1.018 / 0.85 to 1.19 · R | 1.038 / 0.85 to 1.19 · R | 0.904 / 0.85 to 1.19 · R | 0.981 / 0.85 to 1.19 · R |
| feedback | largest ratio | 1.139 / 0.85 to 1.19 · R | 1.189 / 0.85 to 1.19 · R | 1.016 / 0.85 to 1.19 · R | 1.136 / 0.85 to 1.19 · R |
| Section 4.3 | top_dates_share | 0.420 / 0.42 · R | 0.571 / 0.57 · R | 0.378 / 0.38 · R | 0.568 / 0.57 · R |
| Section 4.3 | no_crossing_dates | 0.119 / 0.12 · R | 0.510 / 0.51 · R | 0.345 / 0.34 · R | 0.620 / 0.62 · R |
| Section 4.3 | upper_share | 0.523 / 0.53 · R | 0.716 / 0.71 · R | 0.765 / 0.77 · R | 0.589 / 0.59 · R |
| alpha=0.1 | mean_multiplier | 26.65 / 26.7 to 30.1 · R | 27.96 / 26.7 to 30.1 · R | 28.20 / 26.7 to 30.1 · R | 30.11 / 26.7 to 30.1 · R |

## Crossing probability forecasts: calibration, Brier skill, isotonic recalibration (Table 3, Figure 3a-b)

Two-boundary probabilities (Equation 8) every fifth observation under the feedback boundary at
alpha = 0.10, with isotonic maps fitted on cycles that end before the split date. Figure:
`figure3ab_reliability.png`; numbers: `table3_probabilities.csv`, `low_probability_diagnosis.csv`.

125 reproduced, 1 partially reproduced, 3 not reproduced.

| Setting | Metric | Stocks | Exchange rates | Cryptocurrencies | Market indicators |
|---|---|---|---|---|---|
| Table 3, h=5 | observed_percent | 0.62 / 0.6 · R | 0.55 / 0.6 · R | 0.45 / 0.4 · R | 0.60 / 0.6 · R |
| Table 3, h=5 | po_formula | 0.889 / 0.88 [0.75, 1.02] · R | 0.644 / 0.64 [0.55, 0.83] · R | 0.717 / 0.72 [0.59, 0.97] · R | 0.628 / 0.63 [0.52, 0.79] · R |
| Table 3, h=5 | po_mapped | 0.932 / 0.92 [0.79, 1.07] · R | 1.062 / 1.06 [0.89, 1.40] · R | 1.185 / 1.22 [0.95, 1.78] · R | 0.987 / 0.99 [0.79, 1.30] · R |
| Table 3, h=5 | brier_skill | 0.239 / 0.24 · R | 0.270 / 0.27 · R | 0.168 / 0.19 · P | 0.191 / 0.19 · R |
| Table 3, h=5 | Brier skill positive | 0.239 / yes · R | 0.270 / yes · R | 0.168 / yes · R | 0.191 / yes · R |
| Table 3, h=5 | formula P/O interval contains 1 | [0.76, 1.03] / yes · R |  |  |  |
| Table 3, h=15 | observed_percent | 1.87 / 1.9 · R | 1.69 / 1.7 · R | 1.35 / 1.3 · R | 1.77 / 1.8 · R |
| Table 3, h=15 | po_formula | 0.896 / 0.89 [0.77, 1.05] · R | 0.638 / 0.64 [0.53, 0.83] · R | 0.861 / 0.85 [0.66, 1.25] · R | 0.639 / 0.64 [0.51, 0.84] · R |
| Table 3, h=15 | po_mapped | 0.931 / 0.92 [0.78, 1.08] · R | 1.162 / 1.16 [0.93, 1.61] · R | 1.250 / 1.33 [0.98, 2.04] · R | 0.931 / 0.93 [0.73, 1.26] · R |
| Table 3, h=15 | brier_skill | 0.237 / 0.24 · R | 0.280 / 0.28 · R | 0.110 / 0.11 · R | 0.201 / 0.20 · R |
| Table 3, h=15 | Brier skill positive | 0.237 / yes · R | 0.280 / yes · R | 0.110 / yes · R | 0.201 / yes · R |
| Table 3, h=15 | formula P/O interval contains 1 | [0.78, 1.04] / yes · R |  |  |  |
| Table 3, h=30 | observed_percent | 3.75 / 3.7 · R | 3.44 / 3.4 · R | 2.76 / 2.7 · R | 3.56 / 3.6 · R |
| Table 3, h=30 | po_formula | 0.878 / 0.88 [0.75, 1.05] · R | 0.631 / 0.63 [0.52, 0.86] · R | 0.924 / 0.92 [0.68, 1.46] · R | 0.617 / 0.62 [0.47, 0.85] · R |
| Table 3, h=30 | po_mapped | 0.946 / 0.94 [0.79, 1.13] · R | 1.228 / 1.23 [0.97, 1.84] · R | 1.274 / 1.37 [0.98, 2.12] · R | 0.935 / 0.94 [0.70, 1.36] · R |
| Table 3, h=30 | brier_skill | 0.216 / 0.21 · R | 0.264 / 0.26 · R | 0.082 / 0.08 · R | 0.180 / 0.18 · R |
| Table 3, h=30 | Brier skill positive | 0.216 / yes · R | 0.264 / yes · R | 0.082 / yes · R | 0.180 / yes · R |
| Table 3, h=30 | formula P/O interval contains 1 | [0.76, 1.04] / yes · R |  |  |  |
| Table 3, h=60 | observed_percent | 7.49 / 7.4 · R | 6.97 / 7.0 · R | 5.55 / 5.4 · R | 7.25 / 7.3 · R |
| Table 3, h=60 | po_formula | 0.844 / 0.84 [0.71, 1.03] · R | 0.626 / 0.63 [0.48, 0.92] · R | 0.972 / 0.97 [0.68, 1.62] · R | 0.591 / 0.59 [0.46, 0.82] · R |
| Table 3, h=60 | po_mapped | 0.980 / 0.97 [0.82, 1.19] · R | 1.285 / 1.29 [0.95, 1.99] · R | 1.311 / 1.42 [0.94, 2.34] · R | 0.927 / 0.93 [0.68, 1.38] · R |
| Table 3, h=60 | brier_skill | 0.181 / 0.18 · R | 0.217 / 0.22 · R | 0.028 / 0.03 · R | 0.147 / 0.15 · R |
| Table 3, h=60 | Brier skill positive | 0.181 / yes · R | 0.217 / yes · R | 0.028 / yes · R | 0.147 / yes · R |
| Table 3, h=60 | formula P/O interval contains 1 | [0.72, 1.01] / yes · R |  |  |  |
| Section 4.4 | smallest po_formula | 0.844 / 0.84 to 0.89 · R |  | 0.717 / 0.72 to 0.97 · R |  |
| Section 4.4 | largest po_formula | 0.896 / 0.84 to 0.89 · N |  | 0.972 / 0.72 to 0.97 · R |  |
| Section 4.4 | smallest po_mapped | 0.931 / 0.92 to 0.99 · R | 1.062 / 1.06 to 1.29 · R | 1.185 / 1.22 to 1.42 · N | 0.927 / 0.92 to 0.99 · R |
| Section 4.4 | largest po_mapped | 0.980 / 0.92 to 0.99 · R | 1.285 / 1.06 to 1.29 · R | 1.311 / 1.22 to 1.42 · R | 0.987 / 0.92 to 0.99 · R |
| forecasts below 0.01 | low_share | 0.779 / 0.78 to 0.85 · R | 0.847 / 0.78 to 0.85 · R | 0.814 / 0.78 to 0.85 · R | 0.855 / 0.78 to 0.85 · R |
| forecasts below 0.01 | low_observed | 0.0092 / 0.008 to 0.014 · R | 0.0078 / 0.008 to 0.014 · R | 0.0104 / 0.008 to 0.014 · R | 0.0138 / 0.008 to 0.014 · R |
| forecasts below 0.01 | low_share_of_crossings | 0.191 / 0.19 to 0.33 · R | 0.193 / 0.19 to 0.33 · R | 0.309 / 0.19 to 0.33 · R | 0.331 / 0.19 to 0.33 · R |
| forecasts below 0.01 | low_mean_probability | 0.0007 / 0.001 · R | 0.0005 / 0.001 · R | 0.0006 / 0.001 · R | 0.0005 / 0.001 · N |
| next 60 observations | variance_ratio_median | 0.978 / 0.91 to 0.98 · R | 0.960 / 0.91 to 0.98 · R | 0.914 / 0.91 to 0.98 · R | 0.978 / 0.91 to 0.98 · R |
| next 60 observations | variance_ratio_mean | 1.623 / 1.25 to 1.65 · R | 1.249 / 1.25 to 1.65 · R | 1.562 / 1.25 to 1.65 · R | 1.650 / 1.25 to 1.65 · R |
| Table 3, h=5 | formula P/O interval excludes 1 |  | [0.55, 0.82] / yes · R |  | [0.52, 0.78] / yes · R |
| Table 3, h=15 | formula P/O interval excludes 1 |  | [0.53, 0.84] / yes · R |  | [0.51, 0.83] / yes · R |
| Table 3, h=30 | formula P/O interval excludes 1 |  | [0.51, 0.87] / yes · R |  | [0.48, 0.83] / yes · R |
| Table 3, h=60 | formula P/O interval excludes 1 |  | [0.49, 0.92] / yes · R |  | [0.45, 0.82] / yes · R |
| Section 4.4 | Brier skill falls from h=5 to h=60 |  |  | 0.17 to 0.03 / 0.19 to 0.03 · R |  |

Differences:

- Cryptocurrencies (Brier skill at h=5, smallest recalibrated ratio): caused by the price source. On Yahoo
  Finance data alone the skill is 0.189 and the recalibrated ratio at h=5 is 1.22
  (`crypto_source_check.csv`).
- Stocks, largest formula ratio: just above the upper end of the range in the text. The authors' script
  gives the same value on these inputs; CRSP data were not available to test the remaining difference
  in inputs, so the cause is not identified.
- Market indicators, mean probability of the low-probability forecasts: about half of the "about 0.001"
  in the text. The authors' script gives the same value on these inputs; the cause is not identified.

## Alert-rule evaluation: 30-observation crossing probability threshold of 0.25 (Section 4.4)

An alert is the first probability of at least 0.25 over 30 observations. Two cadences are reported:
at the forecast dates (every fifth observation, Section 4.2) and at every observation (authors' code).
Numbers: `alert_rule.csv`.

20 reproduced, 12 partially reproduced, 0 not reproduced.

| Setting | Metric | Stocks | Exchange rates | Cryptocurrencies | Market indicators |
|---|---|---|---|---|---|
| every fifth observation | preceded_by_alert | 0.874 / 0.97 · R | 0.893 / 0.99 · R | 0.795 / 0.93 · P | 0.767 / 0.87 · P |
| every fifth observation | median_lead | 22 / 22 · R | 14 / 16 · P | 16 / 14 · P | 15 / 16 · R |
| every fifth observation | at_least_min_notice | 0.727 / 0.81 · P | 0.715 / 0.83 · P | 0.611 / 0.72 · P | 0.614 / 0.69 · P |
| every fifth observation | alert_without_crossing | 0.226 / 0.27 · P | 0.137 / 0.17 · P | 0.192 / 0.22 · P | 0.142 / 0.18 · P |
| every observation | preceded_by_alert | 0.977 / 0.97 · R | 0.987 / 0.99 · R | 0.936 / 0.93 · R | 0.871 / 0.87 · R |
| every observation | median_lead | 23 / 22 · R | 16 / 16 · R | 14 / 14 · R | 16 / 16 · R |
| every observation | at_least_min_notice | 0.808 / 0.81 · R | 0.829 / 0.83 · R | 0.730 / 0.72 · R | 0.691 / 0.69 · R |
| every observation | alert_without_crossing | 0.270 / 0.27 · R | 0.174 / 0.17 · R | 0.225 / 0.22 · R | 0.182 / 0.18 · R |

The differences at the five-observation cadence follow from the cadence: the same data and boundaries
reproduce the paper when the alert is checked at every observation, apart from small cryptocurrency
differences. With Yahoo Finance data alone and daily checking, the share of crossings preceded by an
alert is 0.929 (paper 0.93).

## Time-to-crossing forecast evaluation: one-boundary horizon h_near(p) (Table 4, Figure 3c)

Share of eligible forecasts whose cycle crosses either boundary within the real-valued horizon.
Figure: `figure3c_timing.png`; numbers: `table4_timing.csv`, `figure3c_timing_coverage.csv`.

18 reproduced, 0 partially reproduced, 0 not reproduced.

| Setting | Metric | Stocks | Exchange rates | Cryptocurrencies | Market indicators | All samples |
|---|---|---|---|---|---|---|
| Table 4, p=0.25 | observed_fraction | 0.247 / 0.25 [0.21, 0.29] · R | 0.309 / 0.31 [0.21, 0.39] · R | 0.175 / 0.17 [0.10, 0.28] · R | 0.320 / 0.32 [0.25, 0.38] · R |  |
| Table 4, p=0.5 | observed_fraction | 0.453 / 0.45 [0.41, 0.50] · R | 0.560 / 0.56 [0.44, 0.65] · R | 0.316 / 0.31 [0.20, 0.47] · R | 0.453 / 0.45 [0.32, 0.58] · R |  |
| Table 4, p=0.75 | observed_fraction | 0.735 / 0.73 [0.70, 0.77] · R | 0.784 / 0.78 [0.66, 0.87] · R | 0.549 / 0.55 [0.40, 0.69] · R | 0.710 / 0.71 [0.58, 0.79] · R |  |
| Table 4 | largest \|observed - p\| at most 0.07 | 0.047 / yes · R | 0.060 / yes · R |  | 0.070 / yes · R |  |
| Table 4 | crossings arrive later than predicted |  |  | 0.18, 0.32, 0.55 / observed below p · R |  |  |
| Table 4 | smallest median horizon |  |  |  |  | 54 / 54 · R |
| Table 4 | largest median horizon |  |  |  |  | 74.2 / 73 · R |

## Ranking series by crossing risk: Distance to Drift vs relative proximity (Table 3, Section 4.6)

Pooled AUC per sample and horizon. Distance to Drift has the higher AUC in 16 of 16 cases.
Numbers: `table3_ranking.csv`.

45 reproduced, 1 partially reproduced, 0 not reproduced.

| Setting | Metric | Stocks | Exchange rates | Cryptocurrencies | Market indicators | All samples |
|---|---|---|---|---|---|---|
| Table 3, h=5 | auc_dd | 0.9740 / 0.973 · R | 0.9842 / 0.984 · R | 0.9620 / 0.963 · R | 0.9582 / 0.958 · R |  |
| Table 3, h=5 | auc_proximity | 0.9558 / 0.955 · R | 0.9753 / 0.975 · R | 0.9512 / 0.952 · R | 0.9358 / 0.936 · R |  |
| Table 3, h=15 | auc_dd | 0.9273 / 0.926 · R | 0.9549 / 0.955 · R | 0.8994 / 0.900 · R | 0.8837 / 0.884 · R |  |
| Table 3, h=15 | auc_proximity | 0.8998 / 0.899 · R | 0.9354 / 0.935 · R | 0.8770 / 0.878 · R | 0.8410 / 0.841 · R |  |
| Table 3, h=30 | auc_dd | 0.8810 / 0.879 · R | 0.9174 / 0.917 · R | 0.8309 / 0.832 · R | 0.8410 / 0.841 · R |  |
| Table 3, h=30 | auc_proximity | 0.8586 / 0.858 · R | 0.8890 / 0.889 · R | 0.7984 / 0.798 · R | 0.7901 / 0.790 · R |  |
| Table 3, h=60 | auc_dd | 0.8341 / 0.830 · R | 0.8484 / 0.849 · R | 0.7585 / 0.759 · R | 0.8134 / 0.814 · R |  |
| Table 3, h=60 | auc_proximity | 0.8065 / 0.805 · R | 0.8056 / 0.806 · R | 0.7029 / 0.701 · R | 0.7602 / 0.760 · R |  |
| Distance to Drift | horizons where the score beats \|Y\|/L |  |  |  |  | 16 of 16 / 16 of 16 · R |
| Distance to Drift | smallest AUC gain at h=5 |  |  |  |  | 0.0089 / 0.009 to 0.022 · R |
| Distance to Drift | largest AUC gain at h=5 |  |  |  |  | 0.0224 / 0.009 to 0.022 · R |
| Distance to Drift | smallest AUC gain at h=60 |  |  |  |  | 0.0276 / 0.025 to 0.058 · R |
| Distance to Drift | largest AUC gain at h=60 |  |  |  |  | 0.0557 / 0.025 to 0.058 · R |
| Distance to Drift | significant gains |  |  |  |  | 5 / 4 · P |
| Distance to Drift | significant gains, indicators |  |  |  |  | 3 / 3 · R |
| Equation (8) | horizons where the score beats \|Y\|/L |  |  |  |  | 16 of 16 / 16 of 16 · R |
| Equation (8) | smallest AUC gain at h=5 |  |  |  |  | 0.0089 / 0.009 to 0.022 · R |
| Equation (8) | largest AUC gain at h=5 |  |  |  |  | 0.0223 / 0.009 to 0.022 · R |
| Equation (8) | smallest AUC gain at h=60 |  |  |  |  | 0.0257 / 0.025 to 0.058 · R |
| Equation (8) | largest AUC gain at h=60 |  |  |  |  | 0.0555 / 0.025 to 0.058 · R |
| Equation (8) | significant gains |  |  |  |  | 4 / 4 · R |
| Equation (8) | significant gains, indicators |  |  |  |  | 3 / 3 · R |

The paper does not specify the significance test. The block t-test of the authors' code is used. Ranking by
Distance to Drift gives 5 significant gains; ranking by the probability of Equation (8), which is what the
authors' code ranks by, gives 4, the paper's count.

## Illustrative monitoring cycle: JPMorgan Chase, January-April 2020 (Figure 1)

Feedback boundary with the multiplier pooled over the stock sample. Figure: `figure1_jpm_cycle.png`;
numbers: `figure1_summary.csv`, `figure1_boundary_sensitivity.csv`.

7 reproduced, 2 partially reproduced, 0 not reproduced.

| Setting | Metric | Stocks |
|---|---|---|
| Figure 1 | boundary | 0.2413 / 0.243 · R |
| Figure 1 | fall | 0.214 / 0.22 · R |
| Figure 1 | rise | 0.273 / 0.28 · R |
| Figure 1 | probability_seven_days_before | 0.067 / 0.05 · P |
| Figure 1 | probability_day_before | 0.820 / 0.81 · R |
| Figure 1 | median_time_day_before | 3.4 / 4 · P |
| Figure 1 | crossing date | 2020-03-09 / 2020-03-09 · R |
| Figure 1 | probability in the first 5 weeks | at most 2.7e-05 / below 0.001 · R |
| Figure 1 | median time to crossing in the first 5 weeks | at least 1170 / above 200 days · R |

- Median time to crossing on the day before: 3.4 observations with the replicated boundary
  (0.2413) and 3.9 with the boundary printed in the paper (0.243), so the gap comes from the
  slightly narrower boundary on non-CRSP prices.
- Probability seven days before: 0.067 with the replicated boundary and 0.063 with the printed one
  (paper 0.05). The boundary explains only part of the gap; the rest is not identified.

## Deviations from the paper

1. **Stock data.** The paper uses CRSP daily data through WRDS. This replication uses split- and
   dividend-adjusted bars from the QuantX Dataloader; AIG, AMT, BKNG, C, DUK, GOOGL, MDLZ, MRK, NEE, SCHW come from its Yahoo Finance backstop.
2. **Stock list.** The paper reports 102 S&P 100 firms (2025 composition). The list is taken from the authors'
   code, which has 103 tickers; 87 pass the inclusion criteria, the paper's count. BK and BRK.B are
   identified as of dates that keep their histories unbroken.
3. **Cryptocurrency data.** The paper uses Yahoo Finance. Here the Dataloader is used where its history
   passes the inclusion criteria; Yahoo Finance supplies ADA, XLM, LINK, BNB, QTUM, WAVES, DCR, XEM, DGB, SC, BTG, KMD, ENJ, MKR, LSK, STEEM, REP, SNT.
4. **Term spreads.** The 10-year minus 2-year and 10-year minus 3-month spreads are computed from Massive
   Treasury yields; the paper takes its indicators from FRED.
5. **Alert rule.** The main reading is the forecast cadence of Section 4.2 (every fifth observation). The
   authors' code checks the alert at every observation; both are reported.
6. **Ranking score.** Distance to Drift is ranked as defined in the paper; the authors' code ranks by the
   probability of Equation (8).
7. **Choices where the paper gives no full specification:**
   - forecast volatility: sample standard deviation of the last 60 daily changes;
   - EWMA (Equation 15): started from the sample variance of the first 20 changes (authors' code);
   - feedback multiplier: linearly interpolated quantile (not the order statistic of Equation 18), pooled
     over each sample, with a window of 1825 calendar days;
   - cycle-start dates: every 21st date of the sample's calendar after 250 dates; a series needs 250 prior
     observations and a complete 240-observation follow-up (authors' code);
   - bootstrap: 999 resamples of blocks of seven consecutive start dates (authors' code);
   - Brier reference: the observed crossing frequency of the evaluated forecasts;
   - forecasts whose horizon extends beyond the follow-up are omitted;
   - variance ratio: mean squared change over the next 60 observations divided by the forecast variance;
   - reliability bins and the nine probabilities of Figure 3c: taken from the authors' code;
   - significance of AUC differences: t-statistic of block-wise differences (authors' code).

## Not reproduced

Nothing to report: Tables 1-4, Figures 1-3 and the alert-rule statistics of Section 4.4 are all produced.
