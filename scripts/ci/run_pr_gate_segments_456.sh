#!/usr/bin/env bash
set -euo pipefail

# Required PR Gate subprocess tests run before the metadata-only fast path too.
python -m unittest scripts.ci.test_run_captured scripts.ci.test_git_batch_reader scripts.ci.test_git_close_reap scripts.ci.test_git_batch_exception_contracts -v

if [ "$GITHUB_EVENT_NAME" = "pull_request" ] && [ "$GITHUB_EVENT_ACTION" = "edited" ] && [ "${GITHUB_EVENT_BASE_CHANGED:-false}" != "true" ]; then
  echo "::notice::pull_request:edited fast-path (base unchanged) — running PR-body path-claims check only."
  source scripts/ci/ci_segment_lib.sh
  init_segment "Repository hygiene"
  run_check "check_pr_body_path_claims_live" run_pr_body_live_check
  if finish_segment; then
    echo "seg_repository_hygiene=success" >> "$GITHUB_OUTPUT"
    rc4=0
  else
    echo "seg_repository_hygiene=failure" >> "$GITHUB_OUTPUT"
    rc4=1
  fi
  echo "seg_work_item_manifest_schema=skipped" >> "$GITHUB_OUTPUT"
  echo "seg_gov_doc_002=skipped" >> "$GITHUB_OUTPUT"
  exit "$rc4"
fi

# Pre-fetch shared git refs sequentially once before parallel read-only segments
# so concurrent git processes never contend on .git/FETCH_HEAD or ref locks.
if [ -n "${BASELINE_REF:-}" ] && ! git cat-file -e "${BASELINE_REF}^{commit}" 2>/dev/null; then
  git fetch --no-tags origin "$BASELINE_REF" || true
fi
if [ "$EVENT_NAME" = "pull_request" ]; then
  git fetch --no-tags origin main || true
fi
if [ "$EVENT_NAME" != "workflow_dispatch" ]; then
  git fetch origin "+refs/heads/work-item-claims:refs/remotes/origin/work-item-claims" || true
  if [ "$EVENT_NAME" = "pull_request" ] && [ -n "${BASE_REF:-}" ]; then
    git fetch origin "+refs/heads/${BASE_REF}:refs/remotes/origin/${BASE_REF}" || true
  fi
fi

seg_dir="${RUNNER_TEMP:-/tmp}/pr-gate-parallel-456"
mkdir -p "$seg_dir"
rm -f "$seg_dir"/seg{4,5,6}.{log,rc,summary.md}
REAL_STEP_SUMMARY="${GITHUB_STEP_SUMMARY:-}"

(
  set +e; set -uo pipefail
  export GITHUB_STEP_SUMMARY="$seg_dir/seg4.summary.md"
  export PR_BASE_SHA="$SEG4_PR_BASE_SHA"
  export PR_HEAD_SHA="$SEG4_PR_HEAD_SHA"
  source scripts/ci/ci_segment_lib.sh
  init_segment "Repository hygiene"
  run_check "test_check_repository_hygiene" python3 scripts/test_check_repository_hygiene.py
  run_check "test_check_repository_hygiene_trusted_roots" python3 scripts/test_check_repository_hygiene_trusted_roots.py
  run_check "test_hygiene_schema_rules" python3 scripts/ci/test_hygiene_schema_rules.py
  run_check "test_repository_hygiene_push_before" python3 -m unittest scripts.ci.test_repository_hygiene_push_before -v
  run_check "check_repository_hygiene" python3 scripts/ci/check_repository_hygiene.py --base "$PR_BASE_SHA" --head "$PR_HEAD_SHA"
  run_check "test_check_pr_body_path_claims" python3 scripts/ci/test_check_pr_body_path_claims.py
  run_check "test_precheck_pr_body" python3 -m scripts.ci.test_precheck_pr_body
  if [ "$GITHUB_EVENT_NAME" = "pull_request" ]; then
    run_check "check_pr_body_path_claims_live" run_pr_body_live_check
  elif [ "$GITHUB_EVENT_NAME" = "merge_group" ]; then
    run_check "check_pr_body_path_claims_merge_group" bash -euo pipefail -c '
      test -f scripts/governance/merge_group/candidate.py || { echo "::error::Missing scripts/governance/merge_group/candidate.py"; exit 2; }
      python3 scripts/governance/merge_group/candidate.py --output "$RUNNER_TEMP/merge-group-members.json" --exec "python3 scripts/ci/check_pr_body_path_claims.py"
    '
  else
    echo "SKIPPED(no-pull-request-body): ${GITHUB_EVENT_NAME} event"
  fi
  run_check "test_check_manifest_parse" bash -euo pipefail -c 'cd scripts/ci && python3 -m unittest test_check_manifest_parse'
  run_check "check_manifest_parse" python3 scripts/ci/check_manifest_parse.py
  run_check "manifest_blob_pin_baseline_and_negative" bash -euo pipefail -c '
    BASE_SHA="$(python3 scripts/ci/resolve_manifest_blob_pin_base.py)"
    set +e
    python3 scripts/ci/check_manifest_blob_pins.py --commit "$BASE_SHA" --allow-missing-ledger --allow-missing-reference-mode --allow-legacy-prompt-pairs; base_status=$?
    python3 scripts/ci/assert_manifest_blob_pin_negative.py --commit 9a2063ae1fa5d905b3817cd4eddba065a06daa73; negative_status=$?
    python3 scripts/ci/check_manifest_blob_pins.py --commit "$GITHUB_SHA" --diff-base "$BASE_SHA"; candidate_status=$?
    set -e
    [ "$base_status" -gt 1 ] && echo "::warning::Base manifest blob-pin measurement incomplete (ref=$BASE_SHA, exit=$base_status)"
    if [ "$negative_status" -gt 1 ] || [ "$candidate_status" -gt 1 ]; then exit 2; fi
    if [ "$negative_status" -ne 0 ] || [ "$candidate_status" -ne 0 ]; then exit 1; fi
  '
  run_check "ratchet_manifest_blob_pins" bash -euo pipefail -c '
    test -n "$BASELINE_REF" || exit 2
    git cat-file -e "${BASELINE_REF}^{commit}" 2>/dev/null || exit 2
    python3 scripts/ci/gate_ratchet.py --baseline-id manifest-blob-pins --baseline scripts/ci/baselines/manifest-blob-pins.txt --baseline-ref "$BASELINE_REF" --format schema --command "python3 scripts/ci/filter_manifest_blob_pin_diagnostics.py --scope blob -- python3 scripts/ci/check_manifest_blob_pins.py --commit HEAD"
    python3 scripts/ci/gate_ratchet.py --baseline-id manifest-blob-pins-unresolved --baseline scripts/ci/baselines/manifest-blob-pins-unresolved.txt --baseline-ref "$BASELINE_REF" --format schema --command "python3 scripts/ci/filter_manifest_blob_pin_diagnostics.py --scope unresolved -- python3 scripts/ci/check_manifest_blob_pins.py --commit HEAD"
  '
  run_check "test_manifest_blob_pin_suite" bash -euo pipefail -c '
    python3 scripts/ci/test_check_manifest_blob_pins.py
    python3 scripts/ci/test_manifest_blob_pins_batch.py
    python3 scripts/ci/test_failure_set_diff.py
    python3 tests/test_manifest_pin_ledger.py
    python3 scripts/ci/test_filter_manifest_blob_pin_diagnostics.py
    python3 -m unittest scripts.ci.test_repository_hygiene_ratchet
    python3 -m unittest discover -s scripts/ci/tests -p "test_review_contract_baseline.py"
    python3 -m unittest discover -s scripts/ci/tests -p "test_migrate_review_contract.py"
    python3 -m unittest scripts/ci/test_resolve_manifest_blob_pin_base.py scripts/ci/test_assert_manifest_blob_pin_negative.py
  '
  run_check "manifest_base_pointer_baseline_and_ratchet" bash -euo pipefail -c '
    BASE_SHA="$(python3 scripts/ci/resolve_manifest_blob_pin_base.py)"
    set +e
    base_output="$(python3 scripts/ci/check_manifest_base_pointers.py --commit "$BASE_SHA" --baseline scripts/ci/baselines/manifest-base-pointers.txt 2>&1)"; base_status=$?
    printf "%s\n" "$base_output"
    base_new_only=0
    if [ "$base_status" -eq 1 ] && printf "%s\n" "$base_output" | grep -q "^BASELINE_NEW " && ! printf "%s\n" "$base_output" | grep -q "^BASELINE_STALE "; then base_new_only=1; fi
    python3 scripts/ci/test_check_manifest_base_pointers.py && python3 scripts/ci/test_check_manifest_base_pointers_release_promotion.py; negative_status=$?
    python3 scripts/ci/check_manifest_base_pointers.py --commit "$GITHUB_SHA" --baseline scripts/ci/baselines/manifest-base-pointers.txt; candidate_status=$?
    set -e
    if [ "$base_status" -gt 1 ] || [ "$negative_status" -gt 1 ] || [ "$candidate_status" -gt 1 ]; then exit 2; fi
    if [ "$negative_status" -ne 0 ] || [ "$candidate_status" -ne 0 ]; then exit 1; fi
    if [ "$base_status" -ne 0 ] && [ "$base_new_only" -ne 1 ]; then exit 1; fi
    CANDIDATE_SHA="$(git rev-parse HEAD)"
    python3 scripts/ci/gate_ratchet.py --baseline-ref "$BASELINE_REF" --baseline-id manifest-base-pointers --baseline scripts/ci/baselines/manifest-base-pointers.txt --format schema --command "python3 scripts/ci/check_manifest_base_pointers.py --commit \"$CANDIDATE_SHA\" | sed -n '\''/^INVALID /p; /^POLICY /p; /^INCOMPLETE /p'\''"
  '
  run_check "line_endings" bash -euo pipefail -c 'python3 scripts/test_check_line_endings.py && python3 scripts/ci/check_line_endings.py'
  run_check "test_reachability_unit_and_ledgers" bash -euo pipefail -c '
    python3 scripts/ci/test_check_test_reachability.py
    python3 -m unittest discover -s scripts/ci -p "test_work_item_id_width.py" -v
    python3 scripts/ci/test_scope_classification_ledgers.py
  '
  run_check "source_revision_pointers" bash -euo pipefail -c '
    source scripts/ci/ci_segment_lib.sh
    python3 scripts/test_check_source_revision_pointers.py
    case "${GITHUB_EVENT_NAME:-${EVENT_NAME:-}}" in
      pull_request|merge_group|push)
        base_ref="$(resolve_source_revision_pointer_base_ref)"
        python3 scripts/check_source_revision_pointers.py --base-ref "$base_ref"
        ;;
      *)
        python3 scripts/check_source_revision_pointers.py
        ;;
    esac
  '
  run_check "unreachable_self_checks" bash -euo pipefail -c '
    for f in \
      08-bmcp-protocol/tests/test_protocol_index_consistency.py \
      scripts/ci/test_bind_session_evidence_input.py \
      scripts/ci/test_bind_gov_doc_001_input.py \
      scripts/ci/test_bind_gov_doc_001_live_capture.py \
      scripts/ci/test_bind_gov_doc_001_input_cli.py \
      scripts/ci/test_red_required_merges_debt.py \
      scripts/ci/test_roadmap_crate_topology.py \
      scripts/ci/test_claim_issue.py \
      scripts/ci/test_release_approval.py \
      13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-remediation/reference-model/test_i_authorization_security.py \
      reviews/architecture-breakthrough/memory-ir-compiler/prototype/test_shadow_corpus.py \
      reviews/req06-evaluation-pilot/test_evaluate.py \
      scripts/governance/bilingual/test_bilingual_scripts.py \
      scripts/governance/evidence/test_evidence_tiering.py \
      scripts/governance/evidence/test_template_example_executable.py \
      scripts/test_check_source_revision_pointers.py \
      scripts/test_precheck_delivery.py \
      tests/test_check_bilingual_docs_full.py \
      tests/test_policy_inheritance.py; do
      python3 -m unittest "$f"
    done
    (cd experiments/req08-local-agent-exchange-proof && python3 -m unittest test_exchange_demo)
    (cd experiments/req08-portable-exchange-fixture && python3 -m unittest test_portable_exchange)
    (cd scripts/governance/status_migration && python3 -m unittest test_status_migration)
    python3 -m unittest discover -s scripts/ci -p "test_check_base_branch_health.py" -v
    (cd scripts && python3 -m unittest test_check_traceability test_check_traceability_rules test_check_traceability_sanitize)
  '
  run_check "index_traceability" python3 scripts/check_traceability.py --index-only
  run_check "declared_check_contexts" bash -euo pipefail -c '
    python3 scripts/check_declared_check_contexts.py
    (cd scripts && python3 -m unittest -v test_check_declared_check_contexts)
    python3 scripts/check_required_contexts_merge_group.py
    (cd scripts && python3 -m unittest -v test_check_required_contexts_merge_group)
    python3 scripts/probe_declared_check_contexts.py
    python3 scripts/run_declared_check_contexts_mutation_tests.py
  '
  run_check "session_evidence_shape_and_claim_carrier" bash -euo pipefail -c '
    python3 scripts/check_session_evidence_workflow_shape.py
    (cd scripts && python3 -m unittest test_check_session_evidence_workflow_shape)
    python3 scripts/ci/verify_claim_carrier.py --root .
    python3 -m unittest tests.claim_carrier.test_verify_claim_carrier -v
  '
  finish_segment
) >"$seg_dir/seg4.log" 2>&1 &
pid4=$!

(
  set +e; set -uo pipefail
  export GITHUB_STEP_SUMMARY="$seg_dir/seg5.summary.md"
  source scripts/ci/ci_segment_lib.sh
  init_segment "Work Item manifest schema"
  run_check "module_doc_map" bash -euo pipefail -c 'python3 scripts/ci/check_module_doc_map.py --self-test && python3 scripts/ci/check_module_doc_map.py'
  run_check "schema_nonempty_audit" python3 08-bmcp-protocol/schemas/test_nonempty_audit.py
  run_check "req01_signatures" run_req01_signature_mutation_test
  run_check "bilingual_ratchet" bash -euo pipefail -c '
    python3 scripts/ci/test_gate_ratchet.py
    test -n "$BASELINE_REF" || exit 2
    git cat-file -e "${BASELINE_REF}^{commit}" 2>/dev/null || exit 2
    python3 scripts/ci/gate_ratchet.py --baseline-id bilingual-docs --baseline scripts/ci/baselines/bilingual-docs.txt --baseline-ref "$BASELINE_REF" --format paths --command "python3 scripts/check_bilingual_docs_full.py"
  '
  run_check "wi_manifest_tests_and_gates" bash -euo pipefail -c '
    python3 scripts/test_check_document_management_sequence_mapping.py
    python3 scripts/test_check_work_item_manifest_schema.py
    python -m pytest -q scripts/test_build_legacy_ledger.py scripts/test_autofill_work_item_manifests.py scripts/test_apply_manifest_proposals.py
    python3 scripts/ci/test_work_item_manifest_schema_workflow.py
    python3 scripts/ci/test_check_work_item_placeholders.py
    python3 scripts/ci/check_work_item_placeholders.py --root .
    python3 scripts/test_check_work_item_documentation_links.py
    python3 scripts/ci/check_work_item_documentation_links.py --root . --tree HEAD --baseline "$DOC_LINK_BASELINE"
    python3 scripts/ci/test_work_item_manifest_schema_gate.py
    python3 scripts/ci/check_work_item_documentation_links.py --root . --tree HEAD --all
    python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline "14-ai-development/reports/work-item-manifest-ac4-baseline.json" --batch-report
    python -m unittest scripts.ci.test_check_work_item_registry -v
    python scripts/ci/check_work_item_registry.py --tree HEAD
    python -m unittest scripts.test_check_work_item_id_available -v
    python scripts/ci/check_work_item_id_available.py --work-item-id AID-9999-999 --repository oahcom/AiMemoryBrainArchitecture --json
  '
  run_check "prompt_commit_trace" bash -euo pipefail -c '
    python -m unittest scripts.ci.test_check_prompt_commit_trace scripts.ci.test_prompt_commit_trace_initial_registration scripts.ci.test_run_captured -v
    case "$EVENT_NAME" in
      pull_request) test -n "$PR_BASE_SHA" || exit 2; git rev-parse --verify -q refs/remotes/origin/main >/dev/null || exit 2; git cat-file -e "${PR_BASE_SHA}^{commit}" || exit 2; BASE_SHA="$(git merge-base "$HEAD_SHA" "$PR_BASE_SHA")" ;;
      push|workflow_dispatch) [[ "$EVENT_BEFORE" =~ ^[0-9a-f]{40}$ ]] || exit 2; BASE_SHA="$EVENT_BEFORE" ;;
      merge_group) test -n "$MERGE_GROUP_BASE_SHA" || exit 2; BASE_SHA="$MERGE_GROUP_BASE_SHA" ;;
      *) exit 2 ;;
    esac
    git cat-file -e "${BASE_SHA}^{commit}" || exit 2
    export AIMBA_AUDIT_CACHE_HMAC_KEY="$(python -c "import secrets; print(secrets.token_hex(32))")"
    test -n "$AIMBA_AUDIT_CACHE_HMAC_KEY" || exit 2
    python scripts/ci/run_captured.py "$RUNNER_TEMP/main-baseline.stdout.json" -- python scripts/ci/check_prompt_commit_trace.py --commit "$BASE_SHA" --base "$BASE_SHA" --emit-baseline "$RUNNER_TEMP/main-baseline.json" --emit-audit-cache "$RUNNER_TEMP/pct-base-audit.json"
    python scripts/ci/run_captured.py "$RUNNER_TEMP/pr-snapshot.stdout.json" -- python scripts/ci/check_prompt_commit_trace.py --commit "$HEAD_SHA" --base "$BASE_SHA" --emit-baseline "$RUNNER_TEMP/pr-snapshot.json" --emit-audit-cache "$RUNNER_TEMP/pct-head-audit.json"
    python scripts/ci/run_captured.py "$RUNNER_TEMP/main-summary.json" -- python scripts/ci/check_prompt_commit_trace.py --commit "$BASE_SHA" --base "$BASE_SHA" --from-audit-cache "$RUNNER_TEMP/pct-base-audit.json" --baseline "$RUNNER_TEMP/main-baseline.json" --base-snapshot "$RUNNER_TEMP/main-baseline.json" --json
    python scripts/ci/run_captured.py "$RUNNER_TEMP/pr-summary.json" -- python scripts/ci/check_prompt_commit_trace.py --commit "$HEAD_SHA" --base "$BASE_SHA" --from-audit-cache "$RUNNER_TEMP/pct-head-audit.json" --baseline "$RUNNER_TEMP/main-baseline.json" --base-snapshot "$RUNNER_TEMP/main-baseline.json" --json
    test -s 14-ai-development/work-items/AID-2026-291/baseline.json || exit 1
    python scripts/ci/check_prompt_commit_trace.py --commit "$HEAD_SHA" --base "$BASE_SHA" --from-audit-cache "$RUNNER_TEMP/pct-head-audit.json" --baseline 14-ai-development/work-items/AID-2026-291/baseline.json --base-snapshot "$RUNNER_TEMP/main-baseline.json"
  '
  run_check "pct_historical_regression" run_pct_historical_regression
  run_check "prompt_commit_trace_extended_carrier" python -m unittest tests.ci.test_prompt_commit_trace_extended_carrier -v
  # Mainline compatibility bridge: release already emits the head audit cache in
  # the primary step above and skips this block. Older main replays this
  # addition, so it must also run the initial-registration test and the
  # audited-cache emit/replay path without modifying the primary block.
  run_check "prompt_commit_trace_audit_cache" bash -euo pipefail -c '
    if [ -s "$RUNNER_TEMP/pct-head-audit.json" ]; then
      echo "prompt-trace audit cache already produced by primary gate"
      exit 0
    fi
    python -m unittest scripts.ci.test_prompt_commit_trace_initial_registration -v
    case "$EVENT_NAME" in
      pull_request) test -n "$PR_BASE_SHA" || exit 2; git rev-parse --verify -q refs/remotes/origin/main >/dev/null || exit 2; git cat-file -e "${PR_BASE_SHA}^{commit}" || exit 2; BASE_SHA="$(git merge-base "$HEAD_SHA" "$PR_BASE_SHA")" ;;
      push|workflow_dispatch) [[ "$EVENT_BEFORE" =~ ^[0-9a-f]{40}$ ]] || exit 2; BASE_SHA="$EVENT_BEFORE" ;;
      merge_group) test -n "$MERGE_GROUP_BASE_SHA" || exit 2; BASE_SHA="$MERGE_GROUP_BASE_SHA" ;;
      *) exit 2 ;;
    esac
    git cat-file -e "${BASE_SHA}^{commit}" || exit 2
    export AIMBA_AUDIT_CACHE_HMAC_KEY="$(python -c "import secrets; print(secrets.token_hex(32))")"
    test -n "$AIMBA_AUDIT_CACHE_HMAC_KEY" || exit 2
    python scripts/ci/run_captured.py "$RUNNER_TEMP/main-baseline.stdout.json" -- python scripts/ci/check_prompt_commit_trace.py --commit "$BASE_SHA" --base "$BASE_SHA" --emit-baseline "$RUNNER_TEMP/main-baseline.json" --emit-audit-cache "$RUNNER_TEMP/pct-base-audit.json"
    python scripts/ci/run_captured.py "$RUNNER_TEMP/pr-snapshot.stdout.json" -- python scripts/ci/check_prompt_commit_trace.py --commit "$HEAD_SHA" --base "$BASE_SHA" --emit-baseline "$RUNNER_TEMP/pr-snapshot.json" --emit-audit-cache "$RUNNER_TEMP/pct-head-audit.json"
    python scripts/ci/run_captured.py "$RUNNER_TEMP/main-summary.json" -- python scripts/ci/check_prompt_commit_trace.py --commit "$BASE_SHA" --base "$BASE_SHA" --from-audit-cache "$RUNNER_TEMP/pct-base-audit.json" --baseline "$RUNNER_TEMP/main-baseline.json" --base-snapshot "$RUNNER_TEMP/main-baseline.json" --json
    python scripts/ci/run_captured.py "$RUNNER_TEMP/pr-summary.json" -- python scripts/ci/check_prompt_commit_trace.py --commit "$HEAD_SHA" --base "$BASE_SHA" --from-audit-cache "$RUNNER_TEMP/pct-head-audit.json" --baseline "$RUNNER_TEMP/main-baseline.json" --base-snapshot "$RUNNER_TEMP/main-baseline.json" --json
    test -s 14-ai-development/work-items/AID-2026-291/baseline.json || exit 1
    python scripts/ci/check_prompt_commit_trace.py --commit "$HEAD_SHA" --base "$BASE_SHA" --from-audit-cache "$RUNNER_TEMP/pct-head-audit.json" --baseline 14-ai-development/work-items/AID-2026-291/baseline.json --base-snapshot "$RUNNER_TEMP/main-baseline.json"
  '
  finish_segment
) >"$seg_dir/seg5.log" 2>&1 &
pid5=$!

(
  set +e; set -uo pipefail
  export GITHUB_STEP_SUMMARY="$seg_dir/seg6.summary.md"
  source scripts/ci/ci_segment_lib.sh
  init_segment "GOV-DOC-002"
  run_check "gov_doc_002_unit_tests" bash -euo pipefail -c '
    python3 scripts/test_check_document_management.py
    python3 -m unittest tests/test_doc_mgmt_bilingual_v4.py tests/test_v3_freeze_ssot.py
    python3 -m unittest scripts/test_doc_mgmt_archive_dm14.py tests/test_dm14_metadata_repair.py
    PYTHONPATH=scripts/governance/merge_group python3 -m unittest scripts/governance/merge_group/test_v65_isolation_and_v14.py scripts/governance/merge_group/test_v65_fail_closed_and_dm14.py
    python3 scripts/ci/test_work_item_uniqueness.py
    python3 scripts/ci/test_work_item_uniqueness_workflow_and_history.py
    python3 scripts/ci/test_work_item_uniqueness_authority.py
    python3 scripts/ci/test_work_item_uniqueness_baselines.py
    python3 scripts/ci/test_work_item_manifest_ownership.py
    python3 scripts/ci/test_bind_claim_to_pull_request.py
    python3 scripts/ci/test_work_item_uniqueness_pr_bound.py
    python3 scripts/ci/test_work_item_uniqueness_pr_bound_liveness.py
    python3 scripts/ci/test_work_item_uniqueness_pr_bound_liveness_edge.py
    python3 scripts/ci/test_work_item_claims.py
    python3 -m unittest scripts/ci/test_audit_stale_work_item_claims.py -v
  '
  run_check "automatic_workflow_stranded_test_suites" python3 -m pytest -q \
    scripts/ai_worker/test_prepare_task.py \
    scripts/ci/test_check_prompt_commit_trace_base_resolution.py \
    scripts/ci/test_document_management_fetch_auth.py \
    scripts/ci/test_release_approval_contracts_and_owners.py \
    scripts/ci/test_release_approval_dispatch_and_session.py \
    scripts/ci/test_release_approval_parser_hardening.py \
    scripts/ci/test_release_approval_schema_and_routing.py \
    scripts/ci/test_work_item_uniqueness_ownership.py
  run_check "v3_freeze_ssot" python3 scripts/check_v3_freeze_ssot.py
  run_check "work_item_uniqueness" bash -euo pipefail -c '
    if [ "$EVENT_NAME" = "workflow_dispatch" ]; then echo "::notice::workflow_dispatch: skipping event-bound work-item uniqueness diff check"; exit 0; fi
    git rev-parse --verify -q "refs/remotes/origin/work-item-claims^{commit}" >/dev/null || exit 3
    MAINTENANCE_AUTH_ARGS=()
    if [ "$EVENT_NAME" = "pull_request" ] && [ "$PR_AUTHOR_ASSOCIATION" = "OWNER" ] && [ "$PR_AUTHOR_LOGIN" = "$REPOSITORY_OWNER" ] && [ "$ACTOR_LOGIN" = "$REPOSITORY_OWNER" ]; then
      MAINTENANCE_AUTH_ARGS+=(--maintenance-actor-authorized)
    fi
    if [ "$EVENT_NAME" = "pull_request" ]; then
      test -n "$BASE_REF" && test -n "$CANDIDATE_SHA" && test -n "${PR_NUMBER:-}" && test -n "$PR_HEAD_REF" || exit 2
      git rev-parse --verify -q "refs/remotes/origin/${BASE_REF}^{commit}" >/dev/null || exit 2
      python3 scripts/ci/check_work_item_uniqueness.py --base "refs/remotes/origin/$BASE_REF" --head "$CANDIDATE_SHA" --registry-ref refs/remotes/origin/work-item-claims --remote origin --pull-request "$PR_NUMBER" --pull-request-head-ref "$PR_HEAD_REF" --pull-request-base-ref "$BASE_REF" --pull-request-head-repo "$PR_HEAD_REPO" --pull-request-head-sha "$PR_HEAD_SHA" --repository "$REPOSITORY" "${MAINTENANCE_AUTH_ARGS[@]}"
    elif [ "$EVENT_NAME" = "merge_group" ]; then
      [[ "$MG_BASE" =~ ^[0-9a-fA-F]{40}$ ]] && [[ "$MG_HEAD" =~ ^[0-9a-fA-F]{40}$ ]] && test -n "$MG_HEAD_REF" && test -n "${PR_NUMBER:-}" && test -n "${PR_HEAD_REF:-}" || exit 2
      python3 scripts/ci/check_work_item_uniqueness.py --base "$MG_BASE" --head "$MG_HEAD" --registry-ref refs/remotes/origin/work-item-claims --remote origin --pull-request "$PR_NUMBER" --pull-request-head-ref "${PR_HEAD_REF}" --repository "$REPOSITORY" --resolve-promotion-from-pr
    elif [ "$EVENT_NAME" = "push" ]; then
      [[ "$PUSH_BEFORE" =~ ^[0-9a-fA-F]{40}$ ]] || exit 2
      python3 scripts/ci/check_work_item_uniqueness.py --base "$PUSH_BEFORE" --head "$CANDIDATE_SHA" --registry-ref refs/remotes/origin/work-item-claims --remote origin
    else exit 2; fi
  '
  run_check "doc_mgmt_census_and_metadata" bash -euo pipefail -c '
    set +e; python3 scripts/check_document_management.py --list-missing --json --pin "${BASE_SHA:-$GITHUB_SHA}"; status=$?; set -e
    if [ "$status" -ne 0 ] && [ "$status" -ne 2 ]; then exit "$status"; fi
    REF="${BASE_SHA:-${PUSH_BEFORE:-}}"
    if [ -n "$REF" ] && [ "$REF" != "0000000000000000000000000000000000000000" ]; then
      python3 scripts/check_document_management.py --require-changed "$REF" || { s=$?; [ "$s" -eq 3 ] && exit 0; exit "$s"; }
    else
      python3 scripts/check_document_management.py
    fi
  '
  run_check "approved_status_provenance" bash -euo pipefail -c '
    BASELINE_BASE="${PR_BASE_SHA:-${MG_BASE:-${PUSH_BEFORE:-}}}"
    if [[ ! "$BASELINE_BASE" =~ ^[0-9a-fA-F]{40}$ ]] || [[ "$BASELINE_BASE" == "0000000000000000000000000000000000000000" ]]; then
      echo "::error::approved-status provenance requires a valid event base SHA"; exit 2
    fi
    python3 scripts/ci/check_approved_status_provenance.py --baseline-base "$BASELINE_BASE"
  '
  run_check "generated_indexes" bash -euo pipefail -c '
    python3 scripts/test_supersession_index.py && python3 scripts/supersession_index.py --check
    (cd scripts && python3 -m unittest test_render_work_item_index) && python3 scripts/render_work_item_index.py --check
  '
  finish_segment
) >"$seg_dir/seg6.log" 2>&1 &
pid6=$!

set +e
wait "$pid4"; rc4=$?
wait "$pid5"; rc5=$?
wait "$pid6"; rc6=$?
set -e

for item in "4:Segment 4 - Repository hygiene" "5:Segment 5 - Work Item manifest schema" "6:Segment 6 - GOV-DOC-002"; do
  idx="${item%%:*}"
  title="${item#*:}"
  echo "===== ${title} ====="
  if [ -f "$seg_dir/seg${idx}.log" ]; then
    cat "$seg_dir/seg${idx}.log"
  fi
  if [ -n "$REAL_STEP_SUMMARY" ] && [ -f "$seg_dir/seg${idx}.summary.md" ]; then
    cat "$seg_dir/seg${idx}.summary.md" >> "$REAL_STEP_SUMMARY"
  fi
done

[ "$rc4" -eq 0 ] && echo "seg_repository_hygiene=success" >> "$GITHUB_OUTPUT" || echo "seg_repository_hygiene=failure" >> "$GITHUB_OUTPUT"
[ "$rc5" -eq 0 ] && echo "seg_work_item_manifest_schema=success" >> "$GITHUB_OUTPUT" || echo "seg_work_item_manifest_schema=failure" >> "$GITHUB_OUTPUT"
[ "$rc6" -eq 0 ] && echo "seg_gov_doc_002=success" >> "$GITHUB_OUTPUT" || echo "seg_gov_doc_002=failure" >> "$GITHUB_OUTPUT"

if [ "$rc4" -ne 0 ] || [ "$rc5" -ne 0 ] || [ "$rc6" -ne 0 ]; then
  echo "::error::Parallel segments failed (seg4=$rc4, seg5=$rc5, seg6=$rc6)"
  exit 1
fi
