#!/usr/bin/env bash
set -uo pipefail
python3 scripts/ci/test_check_required_context_drift.py || exit $?
output_file="$(mktemp)"
set +e
python3 scripts/ci/check_required_context_drift.py --diff-base origin/main 2>&1 | tee "$output_file"
status=${PIPESTATUS[0]}
tail -n 1 "$output_file" >> "$GITHUB_STEP_SUMMARY"
rm -f "$output_file"
exit "$status"
