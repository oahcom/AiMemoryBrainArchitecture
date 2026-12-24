#!/usr/bin/env bash
set -euo pipefail
python3 scripts/ci/test_check_branch_freshness.py
python3 -m unittest scripts/ci/test_check_branch_freshness_contract.py -v
python3 scripts/ci/check_branch_freshness.py
