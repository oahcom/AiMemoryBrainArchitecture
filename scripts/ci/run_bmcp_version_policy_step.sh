#!/usr/bin/env bash
set -euo pipefail

python3 08-bmcp-protocol/scripts/check_version_release_policy.py
python3 08-bmcp-protocol/tests/test_version_release_policy.py
python3 08-bmcp-protocol/validators/canonical_validator.py --verify-coverage
