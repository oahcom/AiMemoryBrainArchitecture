#!/usr/bin/env bash
set -uo pipefail
source scripts/ci/ci_segment_lib.sh
init_segment "GOV-DOC-001"
run_check "test_check_bilingual_docs" python3 scripts/test_check_bilingual_docs.py
run_check "test_check_bilingual_docs_manifest" python3 scripts/test_check_bilingual_docs_manifest.py
run_check "test_outside_root" bash -euo pipefail -c 'cd scripts && python3 -m unittest test_check_bilingual_docs_outside_root'
run_check "test_mirror_exception" python3 -m unittest scripts.test_check_bilingual_docs_mirror_exception
run_check "test_bilingual_v65_helpers" python3 -m unittest scripts.test_bilingual_v65_helpers
run_check "test_gate_normative_roots" python3 -m unittest scripts.governance.evidence.test_gate_normative_roots
run_check "test_gate_normative_roots_catchup" python3 -m unittest scripts.governance.evidence.test_gate_normative_roots_catchup
run_check "test_owner_namespace_refs" bash -euo pipefail -c 'cd tests && python3 -m unittest -v test_check_owner_namespace_references.py'
run_check "test_ac3_fail_closed_fixtures" bash -euo pipefail -c 'cd tests && python3 -m unittest -v test_ac3_fail_closed_fixtures.py'
run_check "check_owner_namespace_refs" python3 scripts/check_owner_namespace_references.py --check --require-group-closure
run_check "test_gov_op_traceability" bash -euo pipefail -c 'cd tests && python3 -m unittest -v test_check_governance_operation_traceability.py'
run_check "check_gov_op_traceability" python3 scripts/check_governance_operation_traceability.py --check --require-group-closure
run_check "test_pr_context" python3 scripts/ci/test_pr_context.py
run_check "test_check_issue_closure" python3 -m unittest discover -s scripts/ci -p "test_check_issue_closure_*.py" -v
run_check "test_github_retry" python3 -m unittest scripts/ci/test_github_retry.py -v
run_check "test_archival_optional" python3 -m unittest scripts/test_check_document_management_archival_optional.py
run_check "g_applied_reference_model" python3 -m unittest discover -s 06-memory-context/reference-model -p "test_*.py" -v
run_check "test_phase1_stateless_auth_conflict_matrix" python3 -m unittest scripts/ci/test_phase1_stateless_auth_conflict_matrix.py -v
run_check "validate_verification_evidence_envelope_cli" python3 scripts/ci/validate_verification_evidence_envelope.py --help
run_check "test_verification_evidence_envelope_schema" python3 -m unittest scripts/ci/test_verification_evidence_envelope_schema.py -v
run_check "test_document_management_facade" python3 -m unittest scripts/test_document_management_facade.py
run_check "test_doc_mgmt_archive_dm14" python3 -m unittest scripts/test_doc_mgmt_archive_dm14.py
run_check "test_bind_gov_doc_001_live_capture" python3 -m unittest -v scripts/ci/test_bind_gov_doc_001_live_capture.py
run_check "test_manifest_blob_pins_batch" python3 scripts/ci/test_manifest_blob_pins_batch.py
run_check "test_check_pr_size_guard" python3 -m unittest scripts/ci/test_check_pr_size_guard.py -v
TRUSTED_MAIN_SYNC_EXEMPT=0
if [ "$GITHUB_EVENT_NAME" = "pull_request" ]; then
  # Keep the trusted copy outside the repository worktree so the
  # document-management census (DM-14 top-level dirs) never sees it.
  TRUSTED_SYNC_DIR="$(mktemp -d "${RUNNER_TEMP:-/tmp}/trusted-main-sync.XXXXXX")"
  trap 'rm -rf "$TRUSTED_SYNC_DIR"' EXIT
  TRUSTED_SYNC_SCRIPT="${TRUSTED_SYNC_DIR}/trusted_main_sync.py"
  rm -f "$TRUSTED_SYNC_SCRIPT" "${TRUSTED_SYNC_DIR}/markdown_strip.py"
  if [ -n "${BASE_SHA:-}" ] \
    && git show "${BASE_SHA}:scripts/ci/trusted_main_sync.py" > "$TRUSTED_SYNC_SCRIPT" 2>/dev/null \
    && git show "${BASE_SHA}:scripts/ci/markdown_strip.py" > "${TRUSTED_SYNC_DIR}/markdown_strip.py" 2>/dev/null; then
    :
  else
    rm -f "$TRUSTED_SYNC_SCRIPT" "${TRUSTED_SYNC_DIR}/markdown_strip.py"
    echo "trusted_main_sync not exempted (trusted copy unavailable from base ${BASE_SHA:-unset})"
  fi
  if [ ! -f "$TRUSTED_SYNC_SCRIPT" ]; then
    TRUSTED_MAIN_SYNC_EXEMPT=0
  elif sync_proof_out="$(env -u PYTHONPATH python3 "$TRUSTED_SYNC_SCRIPT" --event-path "${GITHUB_EVENT_PATH:-}" --event-name "${GITHUB_EVENT_NAME:-}" --repo "${GITHUB_REPOSITORY:-}" --repo-root "." --main-ref "origin/main" 2>&1)"; then
    TRUSTED_MAIN_SYNC_EXEMPT=1
    echo "::notice::EXEMPTED(trusted-main-sync-5proof): ${sync_proof_out}"
  else
    TRUSTED_MAIN_SYNC_EXEMPT=0
    echo "trusted_main_sync not exempted (${sync_proof_out})"
  fi
  size_guard_args=(--base "${BASE_SHA:-}" --head "${HEAD_SHA:-}" --base-ref "${GITHUB_BASE_REF:-}" --head-ref "${PR_HEAD_REF:-${GITHUB_HEAD_REF:-}}")
  if [ "$TRUSTED_MAIN_SYNC_EXEMPT" -eq 1 ]; then
    size_guard_args+=(--trusted-main-sync-exempt)
  fi
  run_check "check_pr_size_guard" python3 scripts/ci/check_pr_size_guard.py "${size_guard_args[@]}"
else
  echo "SKIPPED(non-pull-request-size-guard): ${GITHUB_EVENT_NAME} event"
fi
if [ "$GITHUB_EVENT_NAME" = "pull_request" ] || [ "$GITHUB_EVENT_NAME" = "merge_group" ]; then
  run_check "bind_gov_doc_001_capture" python3 scripts/ci/bind_gov_doc_001_input.py capture
fi
if [ "$GITHUB_EVENT_NAME" = "pull_request" ] && [ -n "${RUNNER_TEMP:-}" ] && [ -f "$RUNNER_TEMP/gov-doc-001-pr-body.txt" ]; then
  IFS= read -r -d '' PR_BODY < "$RUNNER_TEMP/gov-doc-001-pr-body.txt" || true
  export PR_BODY
fi
if [ "$GITHUB_EVENT_NAME" = "merge_group" ]; then
  run_check "check_bilingual_docs_merge_group" bash -euo pipefail -c '
    test -f scripts/governance/merge_group/candidate.py || { echo "::error::QUEUE_MEMBERSHIP_INCOMPLETE: trusted checkout lacks candidate.py"; exit 2; }
    python3 scripts/governance/merge_group/candidate.py --output "$RUNNER_TEMP/merge-group-members.json" --exec "python3 scripts/check_bilingual_docs.py"
  '
elif [ "$TRUSTED_MAIN_SYNC_EXEMPT" -eq 1 ]; then
  run_check "check_bilingual_docs" python3 scripts/check_bilingual_docs.py --trusted-main-sync-exempt
else
  run_check "check_bilingual_docs" python3 scripts/check_bilingual_docs.py
fi
if [ "$GITHUB_EVENT_NAME" = "pull_request" ] || [ "$GITHUB_EVENT_NAME" = "merge_group" ]; then
  run_check "bind_gov_doc_001_finalize" python3 scripts/ci/bind_gov_doc_001_input.py finalize
fi
finish_segment
