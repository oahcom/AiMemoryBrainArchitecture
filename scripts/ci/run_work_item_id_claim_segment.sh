#!/usr/bin/env bash
set -uo pipefail

source scripts/ci/ci_segment_lib.sh
init_segment "work-item-id-claim"
run_check "test_claim_tools" env -u GITHUB_TOKEN -u GH_TOKEN python -m unittest \
  scripts/ci/test_claim_work_item_id.py \
  scripts/ci/test_check_work_item_claims_in_base.py \
  scripts/ci/test_reconcile_work_item_claims.py \
  scripts/ci/test_reconcile_work_item_claims_edge_cases.py
run_check "verify_work_item_id_claims" bash -euo pipefail -c '
  git fetch origin "+refs/heads/aid-claims/*:refs/remotes/origin/aid-claims/*" || { echo "::error::cannot fetch refs/heads/aid-claims/*; verdict is INCOMPLETE"; exit 2; }
  test -n "${CANDIDATE_SHA:-}" && test -n "${PR_NUMBER:-}" || exit 2
  case "${EVENT_NAME:-}" in
    pull_request) test -n "${PR_BASE_REF:-}" || exit 2; git fetch origin "+refs/heads/${PR_BASE_REF}:refs/remotes/origin/${PR_BASE_REF}"; BASE="refs/remotes/origin/${PR_BASE_REF}" ;;
    merge_group) [[ "${MERGE_GROUP_BASE_SHA:-}" =~ ^[0-9a-fA-F]{40}$ ]] && [ "${MERGE_GROUP_BASE_SHA:-}" != "0000000000000000000000000000000000000000" ] || exit 2; BASE="${MERGE_GROUP_BASE_SHA}" ;;
    *) exit 2 ;;
  esac
  python3 scripts/ci/check_work_item_claims.py --base-ref "${BASE}" --head-ref "${CANDIDATE_SHA}" --pull-request "${PR_NUMBER}" --repository "${REPOSITORY}"
'
finish_segment
