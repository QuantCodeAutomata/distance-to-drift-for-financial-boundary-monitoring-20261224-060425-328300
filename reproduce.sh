#!/usr/bin/env bash
# Runs the tests and every experiment. Needs DATALOADER_API_KEY and MASSIVE_API_KEY (see .env.example).
set -euo pipefail
cd "$(dirname "$0")"

python -m pytest
python -m exp.exp1_descriptive
python -m exp.exp2_calibration
python -m exp.exp3_probabilities
python -m exp.exp4_alerts
python -m exp.exp5_timing
python -m exp.exp6_ranking
python -m exp.exp7_example
python -m exp.check_crypto_source
