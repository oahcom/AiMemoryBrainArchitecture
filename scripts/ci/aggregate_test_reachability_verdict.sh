#!/usr/bin/env bash
set -euo pipefail

GITHUB_EVENT_NAME="${GITHUB_EVENT_NAME:-}"
FAST_PASS="${FAST_PASS:-false}"
PR_BASE_REF="${PR_BASE_REF:-}"
PR_HEAD_REF="${PR_HEAD_REF:-}"
PR_IS_DRAFT="${PR_IS_DRAFT:-${IS_DRAFT:-false}}"
AIMBA_REQUIRE_UNVERIFIED_INDEX="${AIMBA_REQUIRE_UNVERIFIED_INDEX:-1}"
OUT_PR_ISSUE_LINKAGE_REMEDIATION_ENFORCED="${OUT_PR_ISSUE_LINKAGE_REMEDIATION_ENFORCED:-false}"

is_protected_base_guard_target=false
if { [ "$GITHUB_EVENT_NAME" = "pull_request" ] && [ -z "$PR_BASE_REF" ]; } || [[ "$PR_BASE_REF" == release/* ]] || [[ "$PR_BASE_REF" == hotfix/* ]] || { [ "$PR_BASE_REF" = "main" ] && [[ "$PR_HEAD_REF" == hotfix/* ]]; }; then
  is_protected_base_guard_target=true
fi

is_hard_skip_allowed() {
  local label="$1"
  case "$label" in
    release_boarding_preflight)
      # Runs on all non-draft pull_request events (never skipped by fast-pass).
      [ "$PR_IS_DRAFT" = "true" ] || { [ -n "$GITHUB_EVENT_NAME" ] && [ "$GITHUB_EVENT_NAME" != "pull_request" ]; }
      ;;
    release_pr_owner_gate)
      # Runs on all non-draft pull_request events targeting release/* (never skipped by fast-pass).
      [ "$PR_IS_DRAFT" = "true" ] || { [ -n "$GITHUB_EVENT_NAME" ] && [ "$GITHUB_EVENT_NAME" != "pull_request" ]; } || { [ -n "$PR_BASE_REF" ] && [[ "$PR_BASE_REF" != release/* ]]; }
      ;;
    *)
      [ "$FAST_PASS" = "true" ]
      ;;
  esac
}

{
  echo "## Test reachability — Consolidated Summary"
  echo ""
  echo "### Required Hard Gate (blocking)"
  echo "| Check | Outcome | Status |"
  echo "|---|---|---|"
} >> "$GITHUB_STEP_SUMMARY"

hard_failed=()
hard_pairs=(
  "checkout_head=${OUT_CHECKOUT_HEAD:-}"
  "python_deps=${OUT_PYTHON_DEPS:-}"
  "test_reachability=${OUT_TEST_REACHABILITY:-}"
  "clean_merge_base_tests=${OUT_CLEAN_MERGE_BASE_TESTS:-}"
  "required_context_execution_tests=${OUT_REQUIRED_CONTEXT_EXECUTION_TESTS:-}"
  "fast_track_workflow_tests=${OUT_FAST_TRACK_WORKFLOW_TESTS:-}"
  "release_boarding_preflight_tests=${OUT_RELEASE_BOARDING_PREFLIGHT_TESTS:-}"
  "release_boarding_preflight=${OUT_RELEASE_BOARDING_PREFLIGHT:-}"
  "release_pr_owner_gate_tests=${OUT_RELEASE_PR_OWNER_GATE_TESTS:-}"
  "release_pr_owner_gate=${OUT_RELEASE_PR_OWNER_GATE:-}"
)
if [ "$GITHUB_EVENT_NAME" = "pull_request" ]; then
  hard_pairs+=("issue_closure_unit_tests=${OUT_ISSUE_CLOSURE_UNIT_TESTS:-}")
  hard_pairs+=("PR-Issue linkage unit tests=${OUT_PR_ISSUE_LINKAGE_UNIT_TESTS:-}")
  hard_pairs+=("Validate PR-Issue linkage=${OUT_PR_ISSUE_LINKAGE:-}")
  if [ "$is_protected_base_guard_target" = "true" ]; then
    hard_pairs+=("PR Base Release Guard=${OUT_PR_BASE_RELEASE_GUARD:-}")
  fi
fi

for pair in "${hard_pairs[@]}"; do
  label="${pair%%=*}"
  val="${pair#*=}"
  case "$val" in
    success) status="PASS" ;;
    skipped)
      if is_hard_skip_allowed "$label"; then
        if [ "$FAST_PASS" = "true" ] && [ "$label" != "release_boarding_preflight" ] && [ "$label" != "release_pr_owner_gate" ]; then
          status="SKIPPED (fast-pass)"
        else
          status="SKIPPED"
        fi
      else
        status="FAIL (unexpected skip)"
        hard_failed+=("${label} (unexpected skipped)")
      fi
      ;;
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

advisory_pairs=(
  "setup_python=${OUT_SETUP_PYTHON:-}"
  "pr_context=${OUT_PR_CONTEXT:-}"
  "Branch freshness vs base=${OUT_BRANCH_FRESHNESS:-}"
  "Required context drift=${OUT_REQUIRED_CONTEXT_DRIFT:-}"
  "checkout_base=${OUT_CHECKOUT_BASE:-}"
  "Session Evidence self-test=${OUT_SE_SELFTEST:-}"
  "Session Evidence validate=${OUT_SE_VALIDATE:-}"
  "Session Evidence bind=${OUT_SE_BIND:-}"
  "Session identity ratchet=${OUT_SESSION_IDENTITY_RATCHET:-}"
  "Validate Fast-Track Owner ACKs=${OUT_FAST_TRACK_OWNER_ACK:-}"
  "PR File Overlap Guard=${OUT_PR_FILE_OVERLAP_GUARD:-}"
)
if [ "$GITHUB_EVENT_NAME" != "pull_request" ] || [ "$is_protected_base_guard_target" != "true" ]; then
  advisory_pairs+=("PR Base Release Guard=${OUT_PR_BASE_RELEASE_GUARD:-}")
fi

for pair in "${advisory_pairs[@]}"; do
  label="${pair%%=*}"
  val="${pair#*=}"
  case "$val" in
    success) status="PASS" ;;
    skipped) status="SKIPPED" ;;
    *) status="WARN (non-blocking)"; echo "::warning::Advisory check '${label}' finished with outcome=${val:-unknown} (non-blocking)." ;;
  esac
  echo "| ${label} | \`${val:-unknown}\` | ${status} |" >> "$GITHUB_STEP_SUMMARY"
done

if { [ "$GITHUB_EVENT_NAME" = "pull_request" ] || [ "$GITHUB_EVENT_NAME" = "merge_group" ]; } && [ "${OUT_CHECKOUT_BASE:-}" != "success" ]; then
  hard_failed+=("Trusted-base checkout required for PR-Issue linkage and Same-Issue Remediation Gate (${OUT_CHECKOUT_BASE:-unknown})")
fi

if [ "$GITHUB_EVENT_NAME" = "pull_request" ] && { [ -z "$PR_BASE_REF" ] || [[ "$PR_BASE_REF" == release/* ]] || [[ "$PR_BASE_REF" == hotfix/* ]] || [ "$PR_BASE_REF" = "main" ]; } && [ "$AIMBA_REQUIRE_UNVERIFIED_INDEX" != "0" ] && [ "${OUT_PR_ISSUE_LINKAGE:-}" != "success" ]; then
  hard_failed+=("Same-Issue Remediation Gate required by AIMBA_REQUIRE_UNVERIFIED_INDEX=${AIMBA_REQUIRE_UNVERIFIED_INDEX} (${OUT_PR_ISSUE_LINKAGE:-unknown})")
fi

if [ "$OUT_PR_ISSUE_LINKAGE_REMEDIATION_ENFORCED" = "true" ] && [ "${OUT_PR_ISSUE_LINKAGE:-}" != "success" ]; then
  hard_failed+=("Same-Issue Remediation Gate (${OUT_PR_ISSUE_LINKAGE:-unknown})")
fi

if [ "$FAST_PASS" = "true" ] && { [[ "$PR_BASE_REF" == hotfix/* ]] || [[ "$PR_HEAD_REF" == hotfix/* ]]; }; then
  hard_failed+=("hotfix/* PRs cannot use clean merge-base fast-pass (base=${PR_BASE_REF:-none}, head=${PR_HEAD_REF:-none})")
fi

if [ "${#hard_failed[@]}" -gt 0 ]; then
  echo "::error::Required hard gate Test reachability failed: ${hard_failed[*]}"
  exit 1
fi
echo "Required hard gate Test reachability passed (advisory outcomes recorded in step summary)."
