#!/usr/bin/env bash
set -euo pipefail

log="${RUNNER_TEMP:-/tmp}/bmcp-conformance.log"
python3 -m unittest discover -s 08-bmcp-protocol/tests/conformance -p 'test_*.py' -v 2>&1 | tee "$log"
if grep -Eq 'Ran 0 tests|skipped=[1-9]' "$log"; then
  echo "::error::BMCP conformance zero-skip / non-empty gate failed"
  exit 1
fi
python3 -m unittest 08-bmcp-protocol/tests/test_version_release_policy.py
python3 -m unittest scripts/ci/test_bmcp_read_path_restore_fence_contract.py -v
