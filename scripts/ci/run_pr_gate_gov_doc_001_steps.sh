#!/usr/bin/env bash

cmd="${1:-}"
if [ -z "$cmd" ]; then
  echo "::error::Usage: $0 <gov_doc_001|work_item_id_claim|cm18_03_contract|protection_change_records|gov_doc_001_aggregate>" >&2
  exit 2
fi

case "$cmd" in
  gov_doc_001)
    set -uo pipefail
    source scripts/ci/ci_segment_lib.sh
    init_segment "GOV-DOC-001"
    run_check "test_check_bilingual_docs" python3 scripts/test_check_bilingual_docs.py
    run_check "test_outside_root" bash -euo pipefail -c 'cd scripts && python3 -m unittest test_check_bilingual_docs_outside_root'
    run_check "test_mirror_exception" python3 -m unittest scripts.test_check_bilingual_docs_mirror_exception
    run_check "test_bilingual_v65_helpers" python3 -m unittest scripts.test_bilingual_v65_helpers
    run_check "test_gate_normative_roots" python3 -m unittest scripts.governance.evidence.test_gate_normative_roots
    run_check "test_owner_namespace_refs" bash -euo pipefail -c 'cd tests && python3 -m unittest -v test_check_owner_namespace_references.py'
    run_check "test_ac3_fail_closed_fixtures" bash -euo pipefail -c 'cd tests && python3 -m unittest -v test_ac3_fail_closed_fixtures.py'
    run_check "check_owner_namespace_refs" python3 scripts/check_owner_namespace_references.py --check --require-group-closure
    run_check "test_gov_op_traceability" bash -euo pipefail -c 'cd tests && python3 -m unittest -v test_check_governance_operation_traceability.py'
    run_check "check_gov_op_traceability" python3 scripts/check_governance_operation_traceability.py --check --require-group-closure
    run_check "test_pr_context" python3 scripts/ci/test_pr_context.py
    run_check "test_archival_optional" python3 -m unittest scripts/test_check_document_management_archival_optional.py
    run_check "g_applied_reference_model" python3 -m unittest discover -s 06-memory-context/reference-model -p "test_*.py" -v
    run_check "test_phase1_stateless_auth_conflict_matrix" python3 -m unittest scripts/ci/test_phase1_stateless_auth_conflict_matrix.py -v
    if [ "$GITHUB_EVENT_NAME" = "pull_request" ] || [ "$GITHUB_EVENT_NAME" = "merge_group" ]; then
      run_check "bind_gov_doc_001_capture" python3 scripts/ci/bind_gov_doc_001_input.py capture
    fi
    if [ "$GITHUB_EVENT_NAME" = "merge_group" ]; then
      run_check "check_bilingual_docs_merge_group" bash -euo pipefail -c '
        test -f scripts/governance/merge_group/candidate.py || { echo "::error::QUEUE_MEMBERSHIP_INCOMPLETE: trusted checkout lacks candidate.py"; exit 2; }
        python3 scripts/governance/merge_group/candidate.py --output "$RUNNER_TEMP/merge-group-members.json" --exec "python3 scripts/check_bilingual_docs.py"
      '
    else
      run_check "check_bilingual_docs" python3 scripts/check_bilingual_docs.py
    fi
    if [ "$GITHUB_EVENT_NAME" = "pull_request" ] || [ "$GITHUB_EVENT_NAME" = "merge_group" ]; then
      run_check "bind_gov_doc_001_finalize" python3 scripts/ci/bind_gov_doc_001_input.py finalize
    fi
    finish_segment
    ;;

  work_item_id_claim)
    set -uo pipefail
    source scripts/ci/ci_segment_lib.sh
    init_segment "work-item-id-claim"
    run_check "test_claim_tools" env -u GITHUB_TOKEN -u GH_TOKEN python -m unittest scripts/ci/test_claim_work_item_id.py scripts/ci/test_check_work_item_claims_in_base.py scripts/ci/test_reconcile_work_item_claims.py scripts/ci/test_reconcile_work_item_claims_edge_cases.py
    run_check "verify_work_item_id_claims" bash -euo pipefail -c '
      git fetch origin "+refs/heads/aid-claims/*:refs/remotes/origin/aid-claims/*" || { echo "::error::cannot fetch refs/heads/aid-claims/*; verdict is INCOMPLETE"; exit 2; }
      test -n "${CANDIDATE_SHA}" && test -n "${PR_NUMBER:-}" || exit 2
      case "${EVENT_NAME}" in
        pull_request) test -n "${PR_BASE_REF}" || exit 2; git fetch origin "+refs/heads/${PR_BASE_REF}:refs/remotes/origin/${PR_BASE_REF}"; BASE="refs/remotes/origin/${PR_BASE_REF}" ;;
        merge_group) [[ "${MERGE_GROUP_BASE_SHA}" =~ ^[0-9a-fA-F]{40}$ ]] && [ "${MERGE_GROUP_BASE_SHA}" != "0000000000000000000000000000000000000000" ] || exit 2; BASE="${MERGE_GROUP_BASE_SHA}" ;;
        *) exit 2 ;;
      esac
      python3 scripts/ci/check_work_item_claims.py --base-ref "${BASE}" --head-ref "${CANDIDATE_SHA}" --pull-request "${PR_NUMBER}" --repository "${REPOSITORY}"
    '
    finish_segment
    ;;

  cm18_03_contract)
    set -uo pipefail
    source scripts/ci/ci_segment_lib.sh
    init_segment "CM18-03 contract"
    should_run=0
    if [ "$EVENT_NAME" = "workflow_dispatch" ]; then
      should_run=1
    elif [ -n "$DIFF_BASE" ] && git cat-file -e "${DIFF_BASE}^{commit}" 2>/dev/null; then
      while IFS= read -r changed_path; do
        case "$changed_path" in
          04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md|docs/en/04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md|docs/zh-CN/04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md|scripts/ci/check_cm18_03_contract.py|scripts/ci/test_check_cm18_03_contract.py|.github/workflows/cm18-03-contract.yml|.github/workflows/pr-gate.yml)
            should_run=1
            break
            ;;
        esac
      done < <(git diff --name-only "$DIFF_BASE" HEAD)
    fi
    if [ "$should_run" -eq 0 ]; then
      echo "SKIPPED(no-matching-paths): CM18-03 contract checks"
      exit 0
    fi
    run_check "check_cm18_03_contract" python3 scripts/ci/check_cm18_03_contract.py
    run_check "test_check_cm18_03_contract" python3 -m unittest discover -s scripts/ci -p "test_check_cm18_03_contract.py" -v
    finish_segment
    ;;

  protection_change_records)
    set -uo pipefail
    source scripts/ci/ci_segment_lib.sh
    init_segment "Protection change records"
    should_run=0
    if [ "$EVENT_NAME" = "workflow_dispatch" ] || [ "$EVENT_NAME" = "merge_group" ] || [ "$EVENT_NAME" = "push" ]; then
      should_run=1
    elif [ -n "$DIFF_BASE" ] && git cat-file -e "${DIFF_BASE}^{commit}" 2>/dev/null; then
      while IFS= read -r changed_path; do
        case "$changed_path" in
          14-ai-development/governance/protection-change-records/*|scripts/governance/check_protection_change_records.py|tests/test_check_protection_change_records.py|.github/workflows/protection-change-records.yml|.github/workflows/pr-gate.yml)
            should_run=1
            break
            ;;
        esac
      done < <(git diff --name-only "$DIFF_BASE" HEAD)
    fi
    if [ "$should_run" -eq 0 ]; then
      echo "SKIPPED(no-matching-paths): Protection change records"
      exit 0
    fi
    run_check "test_check_protection_change_records" python3 -m unittest -v tests/test_check_protection_change_records.py
    run_check "check_protection_change_records" python3 scripts/governance/check_protection_change_records.py
    finish_segment
    ;;

  gov_doc_001_aggregate)
    set -euo pipefail
    {
      echo "## GOV-DOC-001 structural checks — Consolidated Summary"
      echo ""
      echo "### Required Hard Gate (blocking)"
      echo "| Check | Outcome | Status |"
      echo "|---|---|---|"
    } >> "$GITHUB_STEP_SUMMARY"

    hard_failed=()
    for pair in \
      "push_before=${OUTCOME_PUSH_BEFORE:-unknown}" \
      "setup_python=${OUTCOME_SETUP_PYTHON:-unknown}" \
      "python_deps=${OUTCOME_PYTHON_DEPS:-unknown}" \
      "pr_context=${OUTCOME_PR_CONTEXT:-unknown}" \
      "GOV-DOC-001=${OUTCOME_GOV_DOC_001:-unknown}"; do
      label="${pair%%=*}"
      val="${pair#*=}"
      case "$val" in
        success) status="PASS" ;;
        skipped) status="SKIPPED" ;;
        *) status="FAIL"; hard_failed+=("${label} (${val:-unknown})") ;;
      esac
      echo "| ${label} | \`${val:-unknown}\` | **${status}** |" >> "$GITHUB_STEP_SUMMARY"
    done

    {
      echo ""
      echo "### Advisory Checks (non-blocking, continue-on-error)"
      echo "| Check | Outcome | Status |"
      echo "|---|---|---|"
    } >> "$GITHUB_STEP_SUMMARY"

    for pair in \
      "Repository hygiene=${OUTCOME_SEG_REPO_HYGIENE:-unknown}" \
      "Work Item manifest schema=${OUTCOME_SEG_MANIFEST_SCHEMA:-unknown}" \
      "Upload prompt-commit-trace snapshots=${OUTCOME_UPLOAD_PCT:-unknown}" \
      "GOV-DOC-002=${OUTCOME_SEG_GOV_DOC_002:-unknown}" \
      "pure-arch-guard=${OUTCOME_SEG_PURE_ARCH_GUARD:-unknown}" \
      "work-item-id-claim=${OUTCOME_SEG_WORK_ITEM_ID_CLAIM:-unknown}" \
      "CM18-03 contract=${OUTCOME_SEG_CM18_03_CONTRACT:-unknown}" \
      "Protection change records=${OUTCOME_SEG_PROTECTION_RECORDS:-unknown}" \
      "actionlint=${OUTCOME_ACTIONLINT:-unknown}" \
      "zizmor=${OUTCOME_ZIZMOR:-unknown}"; do
      label="${pair%%=*}"
      val="${pair#*=}"
      case "$val" in
        success) status="PASS" ;;
        skipped) status="SKIPPED" ;;
        *) status="WARN (non-blocking)"; echo "::warning::Advisory check '${label}' finished with outcome=${val:-unknown} (non-blocking)." ;;
      esac
      echo "| ${label} | \`${val:-unknown}\` | ${status} |" >> "$GITHUB_STEP_SUMMARY"
    done

    if [ "${#hard_failed[@]}" -gt 0 ]; then
      echo "::error::Required hard gate GOV-DOC-001 structural checks failed: ${hard_failed[*]}"
      exit 1
    fi
    echo "Required hard gate GOV-DOC-001 structural checks passed (advisory outcomes recorded in step summary)."
    ;;

  *)
    echo "::error::Unknown subcommand: $cmd" >&2
    exit 2
    ;;
esac
