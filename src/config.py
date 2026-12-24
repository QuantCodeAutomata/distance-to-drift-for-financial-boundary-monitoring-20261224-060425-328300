"""Parameters of the replication of "Distance to Drift for Financial Boundary Monitoring".

Section, equation and table numbers refer to the paper (Karasan and Weber, arXiv:2612.39067v1).
"Authors' code" refers to https://github.com/abdullahkarasan/distance-to-drift.
"""

# --- Data (Section 4.1) -------------------------------------------------------------
STOCKS_START = "2006-01-01"  # start of the equity window (Section 4.1: January 2006)
FX_START = "1999-01-01"  # start of the exchange-rate window (Section 4.1: January 1999)
CRYPTO_START = "2018-01-01"  # start of the cryptocurrency window (Section 4.1: January 2018)
INDICATORS_START = "2004-01-01"  # start of the indicator window (Section 4.1: January 2004)
SAMPLE_END = "2025-12-31"  # end of every window (Section 4.1: December 2025)
EDGE_TOLERANCE_DAYS = 10  # calendar days; allowed distance of first/last date (Section 4.1)
MAX_GAP_DAYS = 10  # calendar days; longest allowed gap between observations (Section 4.1)
MIN_SERIES_OBS = 300  # observations; shortest usable series (authors' code)

SAMPLES = ("stocks", "fx", "crypto", "indicators")  # sample names, in the order of Table 1

# S&P 100 constituents as of 2025 (Section 4.1 reports 102 firms; the authors' code lists these 103 tickers)
STOCK_TICKERS = tuple(
    "AAPL ABBV ABT ACN ADBE AIG AMD AMGN AMT AMZN AVGO AXP BA BAC BK BKNG BLK BMY BRK.B C CAT "
    "CHTR CL CMCSA COF COP COST CRM CSCO CVS CVX DE DHR DIS DUK EMR F FDX GD GE GILD GM GOOGL "
    "GS HD HON IBM INTC INTU ISRG JNJ JPM KHC KO LIN LLY LMT LOW MA MCD MDLZ MDT MET META MMM "
    "MO MRK MS MSFT NEE NFLX NKE NOW NVDA ORCL PEP PFE PG PLTR PM PYPL QCOM RTX SBUX SCHW SO "
    "SPG T TGT TMO TMUS TSLA TXN UBER UNH UNP UPS USB V VZ WFC WMT XOM".split()
)

# Dates on which these tickers identify the constituent, so that the history runs unbroken
# through the 2007 Bank of New York Mellon merger and the 2010 class B share split.
STOCK_IDENTITY_DATES = {"BK": "2006-06-30", "BRK.B": "2009-12-31"}

# 40 crypto-assets priced in USD (Section 4.1; list from the authors' code)
CRYPTO_TICKERS = tuple(
    "BTC ETH XRP LTC BCH ADA XLM XMR DASH ETC ZEC DOGE TRX EOS NEO XTZ LINK BNB BAT ZRX QTUM "
    "WAVES DCR ICX XEM DGB SC BTG KMD MANA ENJ MKR IOTA LSK STEEM ZIL OMG REP GNT SNT".split()
)

# 23 non-dollar currencies of the H.10 release as (name, FRED series id) (Section 4.1)
FX_SERIES = (
    ("euro", "DEXUSEU"), ("japan", "DEXJPUS"), ("uk", "DEXUSUK"), ("canada", "DEXCAUS"),
    ("switzerland", "DEXSZUS"), ("australia", "DEXUSAL"), ("new_zealand", "DEXUSNZ"),
    ("sweden", "DEXSDUS"), ("norway", "DEXNOUS"), ("denmark", "DEXDNUS"), ("mexico", "DEXMXUS"),
    ("brazil", "DEXBZUS"), ("south_korea", "DEXKOUS"), ("india", "DEXINUS"),
    ("south_africa", "DEXSFUS"), ("singapore", "DEXSIUS"), ("thailand", "DEXTHUS"),
    ("taiwan", "DEXTAUS"), ("hong_kong", "DEXHKUS"), ("china", "DEXCHUS"),
    ("malaysia", "DEXMAUS"), ("sri_lanka", "DEXSLUS"), ("venezuela", "DEXVZUS"),
)
EXCLUDED_FX = ("china", "hong_kong", "malaysia", "sri_lanka", "venezuela")  # fixed/managed (Section 4.1)

# Market indicators taken from FRED as (name, FRED series id) (Section 4.1)
FRED_INDICATORS = (
    ("vix", "VIXCLS"), ("baa_spread", "BAA10Y"), ("aaa_spread", "AAA10Y"),
    ("breakeven_5y", "T5YIE"), ("breakeven_10y", "T10YIE"), ("real_yield_10y", "DFII10"),
)
# Term spreads computed from Massive Treasury yields as (name, long maturity, short maturity)
MASSIVE_TERM_SPREADS = (
    ("term_10y2y", "yield_10_year", "yield_2_year"),
    ("term_10y3m", "yield_10_year", "yield_3_month"),
)

# --- Descriptive statistics (Table 1) -------------------------------------------------
ANNUALISATION_DAYS = 252  # days per year for equities, exchange rates, indicators (Section 4.1)
ANNUALISATION_DAYS_CRYPTO = 365  # days per year for cryptocurrencies (Section 4.1)
TAIL_SIGMAS = 4.0  # standard deviations defining a large daily change (Table 1)

# --- Monitoring cycles and boundaries (Sections 3.8 and 4.2) ----------------------------
CYCLE_STEP = 21  # observations of the sample calendar between cycle origins (Section 4.2)
REVIEW_HORIZON = 130  # observations, T (Section 4.2)
FOLLOW_UP = 240  # observations a cycle is followed (Section 4.2)
CALENDAR_BURN_IN = 250  # calendar observations before the first origin (authors' code)
MIN_HISTORY_OBS = 250  # observations a series needs before a cycle origin (authors' code)
EWMA_LAMBDA = 0.94  # decay of the EWMA variance (Equation 15)
EWMA_INIT_OBS = 20  # changes whose variance starts the EWMA (authors' code; not in the paper)
BETA = 0.5826  # discrete-monitoring correction, -zeta(1/2)/sqrt(2 pi) (Section 3.4)
BOUNDARY_WINDOW_DAYS = 365 * 5  # calendar days of the five-year window B (Definition 2; authors' code)
MIN_COMPLETED_VALUES = 100  # completed departures needed for the feedback multiplier (Definition 2)

# Evaluation split dates (Section 4.2)
STOCKS_SPLIT = "2016-01-01"
FX_SPLIT = "2013-01-01"
CRYPTO_SPLIT = "2022-01-01"
INDICATORS_SPLIT = "2015-01-01"

# --- Boundary calibration (Table 2, Figure 2) ------------------------------------------
ALPHA_MAIN = 0.10  # target crossing probability used for forecasts (Section 4.4)
ALPHAS_TABLE2 = (0.05, 0.10, 0.25)  # target probabilities of Table 2
ALPHAS_FIGURE2 = (0.05, 0.10, 0.15, 0.20, 0.25, 0.30)  # target probabilities of Figure 2
TOP_START_DATE_SHARE = 0.10  # share of start dates with most crossings (Section 4.3)

# --- Bootstrap intervals (Section 4.2) --------------------------------------------------
BOOTSTRAP_BLOCK = 7  # consecutive cycle-start dates per block (Section 4.2)
BOOTSTRAP_DRAWS = 999  # resamples (authors' code; not specified in the paper)
BOOTSTRAP_LEVEL = 0.95  # coverage of the percentile intervals (Section 4.2)
RANDOM_SEED = 2026  # seed of the bootstrap generator (authors' code)

# --- Crossing forecasts (Section 4.4, Table 3, Figure 3) --------------------------------
FORECAST_STEP = 5  # observations between forecasts within a cycle (Section 4.2)
VOL_WINDOW = 60  # daily changes in the forecast volatility (Section 4.2)
HORIZONS = (5, 15, 30, 60)  # forecast horizons in observations (Section 4.2)
RELIABILITY_BIN_EDGES = (0.0, 0.01, 0.02, 0.05, 0.10, 0.20, 0.35, 0.50, 0.75, 1.0001)  # authors' code
RELIABILITY_MIN_COUNT = 50  # forecasts needed to plot a bin (authors' code)
RELIABILITY_HORIZON = 30  # horizon of Figure 3, panels (a) and (b)
LOW_PROBABILITY = 0.01  # threshold of the low-probability diagnosis (Section 4.4)
VARIANCE_WINDOW = 60  # changes in the realised-to-estimated variance ratio (Section 4.4)

# --- Alert rule (Section 4.4) ------------------------------------------------------------
ALERT_HORIZON = 30  # observations (Section 4.4)
ALERT_THRESHOLD = 0.25  # crossing probability that triggers an alert (Section 4.4)
ALERT_MIN_NOTICE = 5  # observations of advance notice counted (Section 4.4)

# --- Time to crossing (Section 4.5, Table 4, Figure 3c) ----------------------------------
TIMING_PS_TABLE4 = (0.25, 0.50, 0.75)  # nominal probabilities of Table 4
TIMING_PS_FIGURE3 = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)  # nine values (authors' code)

# --- Ranking (Section 4.6) ---------------------------------------------------------------
SIGNIFICANCE_CRITICAL_T = 1.96  # two-sided 5% critical value of the block t-test (authors' code)

# --- Illustrative cycle (Figure 1) ---------------------------------------------------------
EXAMPLE_TICKER = "JPM"  # series of Figure 1
EXAMPLE_ORIGIN = "2020-01-07"  # cycle origin of Figure 1
EXAMPLE_PLOT_AFTER_CROSSING = 30  # observations shown after the crossing (authors' code)
