#!/usr/bin/env bash
set -euo pipefail
step="${1:?step required}"
case "$step" in
  bmcp_protocol_index)
    python3 --version
    python3 08-bmcp-protocol/scripts/check_protocol_index.py
    ;;
  bmcp_version_policy)
    python3 08-bmcp-protocol/scripts/check_version_release_policy.py
    python3 08-bmcp-protocol/tests/test_version_release_policy.py
    ;;
  bmcp_conformance_suite)
    python3 -m unittest discover -s 08-bmcp-protocol/tests/conformance
    python3 -m unittest 08-bmcp-protocol/tests/test_version_release_policy.py
    python3 -m unittest scripts/ci/test_bmcp_read_path_restore_fence_contract.py -v
    ;;
  pr_context)
    python3 scripts/ci/test_pr_context.py
    python3 scripts/ci/pr_context.py --github-env
    ;;
  branch_freshness)
    python3 scripts/ci/test_check_branch_freshness.py
    python3 scripts/ci/check_branch_freshness.py
    ;;
  required_context_execution_tests)
    python3 scripts/ci/test_check_required_context_drift.py
    python3 scripts/ci/test_check_required_context_execution.py
    python3 scripts/ci/test_check_required_context_execution_cli_and_client.py
    ;;
  required_context_drift)
    set -uo pipefail
    python3 scripts/ci/test_check_required_context_drift.py || exit $?
    output_file="$(mktemp)"
    set +e
    python3 scripts/ci/check_required_context_drift.py --diff-base origin/main 2>&1 | tee "$output_file"
    status=${PIPESTATUS[0]}
    tail -n 1 "$output_file" >> "$GITHUB_STEP_SUMMARY"
    rm -f "$output_file"
    exit "$status"
    ;;
  *)
    echo "::error::Unknown step helper: $step"
    exit 2
    ;;
esac
