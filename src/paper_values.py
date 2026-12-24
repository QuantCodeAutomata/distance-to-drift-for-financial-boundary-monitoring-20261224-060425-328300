"""Values printed in the paper, used as the reference of every comparison.

Samples are keyed as in ``config.SAMPLES`` and tuples follow that order.
"""

# Table 1
TABLE1 = {
    "series": (87, 18, 37, 8),
    "observations": (5031, 6770, 2922, 5503),
    "annualised_volatility": (0.29, 0.10, 1.11, None),
    "excess_kurtosis": (11.5, 7.5, 11.0, 15.6),
    "tail_ratio": (110, 68, 103, 96),
    "squared_autocorrelation": (0.21, 0.14, 0.15, 0.19),
    "cycles": (9483, 2574, 2146, 968),
    "forecasts": (408830, 111159, 94208, 41815),
}
TOTAL_OBSERVATIONS = 712_000  # Section 4.1: "around 712,000"

# Table 2: (ratio, lower, upper) for alpha = 0.05, 0.10, 0.25
TABLE2 = {
    "stocks": {
        "normal": ((2.43, 1.71, 3.36), (1.78, 1.34, 2.27), (1.26, 1.04, 1.51)),
        "feedback": ((1.15, 0.54, 2.00), (1.07, 0.66, 1.62), (1.01, 0.78, 1.25)),
    },
    "fx": {
        "normal": ((2.43, 1.47, 3.55), (1.71, 1.18, 2.28), (1.15, 0.86, 1.42)),
        "feedback": ((1.19, 0.46, 2.12), (1.12, 0.57, 1.78), (1.04, 0.73, 1.34)),
    },
    "crypto": {
        "normal": ((2.68, 1.60, 3.83), (1.99, 1.35, 2.69), (1.35, 1.00, 1.71)),
        "feedback": ((0.85, 0.38, 1.37), (0.90, 0.47, 1.40), (1.01, 0.71, 1.32)),
    },
    "indicators": {
        "normal": ((3.02, 1.84, 4.51), (2.03, 1.30, 2.79), (1.29, 1.00, 1.63)),
        "feedback": ((1.14, 0.33, 2.36), (0.98, 0.46, 1.66), (1.02, 0.71, 1.36)),
    },
}
FEEDBACK_RATIO_RANGE = (0.85, 1.19)  # Section 4.3

# Section 4.3, per sample
DIAGNOSTICS = {
    "top_dates_share": (0.42, 0.57, 0.38, 0.57),
    "no_crossing_dates": (0.12, 0.51, 0.34, 0.62),
    "upper_share": (0.53, 0.71, 0.77, 0.59),
}
MEAN_MULTIPLIER_RANGE = (26.7, 30.1)  # evaluation-period averages across samples (Section 4.3)

# Table 3, rows h = 5, 15, 30, 60:
# (observed %, P/O formula (ratio, lower, upper), P/O map (ratio, lower, upper), Brier skill, AUC DD, AUC |Y|/L)
TABLE3 = {
    "stocks": (
        (0.6, (0.88, 0.75, 1.02), (0.92, 0.79, 1.07), 0.24, 0.973, 0.955),
        (1.9, (0.89, 0.77, 1.05), (0.92, 0.78, 1.08), 0.24, 0.926, 0.899),
        (3.7, (0.88, 0.75, 1.05), (0.94, 0.79, 1.13), 0.21, 0.879, 0.858),
        (7.4, (0.84, 0.71, 1.03), (0.97, 0.82, 1.19), 0.18, 0.830, 0.805),
    ),
    "fx": (
        (0.6, (0.64, 0.55, 0.83), (1.06, 0.89, 1.40), 0.27, 0.984, 0.975),
        (1.7, (0.64, 0.53, 0.83), (1.16, 0.93, 1.61), 0.28, 0.955, 0.935),
        (3.4, (0.63, 0.52, 0.86), (1.23, 0.97, 1.84), 0.26, 0.917, 0.889),
        (7.0, (0.63, 0.48, 0.92), (1.29, 0.95, 1.99), 0.22, 0.849, 0.806),
    ),
    "crypto": (
        (0.4, (0.72, 0.59, 0.97), (1.22, 0.95, 1.78), 0.19, 0.963, 0.952),
        (1.3, (0.85, 0.66, 1.25), (1.33, 0.98, 2.04), 0.11, 0.900, 0.878),
        (2.7, (0.92, 0.68, 1.46), (1.37, 0.98, 2.12), 0.08, 0.832, 0.798),
        (5.4, (0.97, 0.68, 1.62), (1.42, 0.94, 2.34), 0.03, 0.759, 0.701),
    ),
    "indicators": (
        (0.6, (0.63, 0.52, 0.79), (0.99, 0.79, 1.30), 0.19, 0.958, 0.936),
        (1.8, (0.64, 0.51, 0.84), (0.93, 0.73, 1.26), 0.20, 0.884, 0.841),
        (3.6, (0.62, 0.47, 0.85), (0.94, 0.70, 1.36), 0.18, 0.841, 0.790),
        (7.3, (0.59, 0.46, 0.82), (0.93, 0.68, 1.38), 0.15, 0.814, 0.760),
    ),
}

# Section 4.4: ranges across the four samples
LOW_PROBABILITY_RANGES = {
    "low_share": (0.78, 0.85),
    "low_observed": (0.008, 0.014),
    "low_share_of_crossings": (0.19, 0.33),
}
LOW_PROBABILITY_MEAN = 0.001  # "about 0.001"
VARIANCE_RATIO_RANGES = {"variance_ratio_median": (0.91, 0.98), "variance_ratio_mean": (1.25, 1.65)}

# Section 4.4, alert rule, per sample
ALERT = {
    "preceded_by_alert": (0.97, 0.99, 0.93, 0.87),
    "median_lead": (22, 16, 14, 16),
    "at_least_min_notice": (0.81, 0.83, 0.72, 0.69),
    "alert_without_crossing": (0.27, 0.17, 0.22, 0.18),
}

# Table 4: (observed, lower, upper) for p = 0.25, 0.50, 0.75
TABLE4 = {
    "stocks": ((0.25, 0.21, 0.29), (0.45, 0.41, 0.50), (0.73, 0.70, 0.77)),
    "fx": ((0.31, 0.21, 0.39), (0.56, 0.44, 0.65), (0.78, 0.66, 0.87)),
    "crypto": ((0.17, 0.10, 0.28), (0.31, 0.20, 0.47), (0.55, 0.40, 0.69)),
    "indicators": ((0.32, 0.25, 0.38), (0.45, 0.32, 0.58), (0.71, 0.58, 0.79)),
}
MEDIAN_HORIZON_RANGE = (54, 73)  # Section 4.5
MAX_TIMING_DEVIATION = 0.07  # stocks, exchange rates, indicators over nine values of p (Section 4.5)

# Section 4.6
AUC_GAIN_RANGES = {5: (0.009, 0.022), 60: (0.025, 0.058)}
SIGNIFICANT_GAINS = 4
SIGNIFICANT_GAINS_INDICATORS = 3

# Figure 1 and Section 4.2
EXAMPLE = {
    "boundary": 0.243,
    "fall": 0.22,
    "rise": 0.28,
    "crossing_date": "2020-03-09",
    "probability_seven_days_before": 0.05,
    "probability_day_before": 0.81,
    "median_time_day_before": 4,
}
