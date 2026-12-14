#!/usr/bin/env bash
set -uo pipefail
source scripts/ci/ci_segment_lib.sh
init_segment "Session identity ratchet"
if ! printf '%s' "$PR_BASE_SHA" | grep -Eq '^[0-9a-fA-F]{40}$'; then
  echo "::error::Base SHA is missing or invalid: $PR_BASE_SHA"
  exit 2
fi
git cat-file -e "${PR_BASE_SHA}^{commit}"
run_check "preflight" python3 scripts/ci/check_session_identity.py --preflight --base-ref "$PR_BASE_SHA"
run_check "unit_tests" python3 -m unittest discover -s scripts/ci -p 'test_check_session_identity.py' -v
run_check "ratchet" python3 scripts/ci/check_session_identity.py --baseline scripts/ci/baselines/session-identity.txt
finish_segment
