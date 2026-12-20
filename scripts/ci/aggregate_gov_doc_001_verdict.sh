#!/usr/bin/env bash
set -euo pipefail

EVENT_NAME="${EVENT_NAME:-}"
EVENT_ACTION="${EVENT_ACTION:-}"
PR_BASE_CHANGED="${PR_BASE_CHANGED:-false}"

pr_edited_no_base_change=false
if [ "$EVENT_NAME" = "pull_request" ] && [ "$EVENT_ACTION" = "edited" ] && [ "$PR_BASE_CHANGED" != "true" ]; then
  pr_edited_no_base_change=true
fi

is_hard_skip_allowed() {
  local label="$1"
  case "$label" in
    pr_context)
      [ "$EVENT_NAME" = "workflow_dispatch" ]
      ;;
    "Work Item manifest schema"|"CM18-03 contract"|"Protection change records")
      [ "$pr_edited_no_base_change" = "true" ]
      ;;
    "pure-arch-guard")
      [ "$pr_edited_no_base_change" = "true" ] || { [ -n "$EVENT_NAME" ] && [ "$EVENT_NAME" != "pull_request" ]; }
      ;;
    "work-item-id-claim")
      [ "$pr_edited_no_base_change" = "true" ] || [ "$EVENT_NAME" = "push" ] || [ "$EVENT_NAME" = "workflow_dispatch" ]
      ;;
    *)
      return 1
      ;;
  esac
}

{
  echo "## GOV-DOC-001 structural checks — Consolidated Summary"
  echo
  echo "### Required Hard Gate (blocking)"
  echo "| Check | Outcome | Status |"
  echo "|---|---|---|"
} >> "$GITHUB_STEP_SUMMARY"

hard_failed=()
hard_pairs=(
  "push_before=${OUT_PUSH_BEFORE:-}"
  "setup_python=${OUT_SETUP_PYTHON:-}"
  "python_deps=${OUT_PYTHON_DEPS:-}"
  "G1 APR-v2 DSSE Anti-Tamper Gate=${OUT_APR_DSSE_GATE:-}"
  "pr_context=${OUT_PR_CONTEXT:-}"
  "GOV-DOC-001=${OUT_GOV_DOC_001:-}"
  "Repository hygiene=${OUT_REPO_HYGIENE:-}"
  "Work Item manifest schema=${OUT_MANIFEST_SCHEMA:-}"
  "pure-arch-guard=${OUT_PURE_ARCH:-}"
  "work-item-id-claim=${OUT_WORK_ITEM_CLAIM:-}"
  "CM18-03 contract=${OUT_CM18_03:-}"
  "Protection change records=${OUT_PROT_RECORDS:-}"
)
for pair in "${hard_pairs[@]}"; do
  label="${pair%%=*}"
  val="${pair#*=}"
  case "$val" in
    success) status="PASS" ;;
    skipped)
      if is_hard_skip_allowed "$label"; then
        status="SKIPPED (verified event condition)"
      else
        status="FAIL (unexpected skip)"
        hard_failed+=("$label (unexpected skipped)")
      fi
      ;;
    *) status="FAIL"; hard_failed+=("$label (${val:-unknown})") ;;
  esac
  printf '| %s | `%s` | **%s** |\n' "$label" "${val:-unknown}" "$status" >> "$GITHUB_STEP_SUMMARY"
done

{
  echo
  echo "### Advisory Checks (explicitly bounded non-blocking)"
  echo "| Check | Outcome | Status |"
  echo "|---|---|---|"
} >> "$GITHUB_STEP_SUMMARY"
# Bounded advisory boundary verified on clean release/2026-12-20 HEAD:
# - GOV-DOC-002: pre-existing DM-12 attestation debt (4 files)
# - actionlint / zizmor: external tool/download dependency + pre-existing workflow lint/audit debt
# - Upload prompt-commit-trace snapshots: artifact upload (non-gating)
advisory_pairs=(
  "GOV-DOC-002=${OUT_GOV_DOC_002:-}"
  "actionlint=${OUT_ACTIONLINT:-}"
  "zizmor=${OUT_ZIZMOR:-}"
  "Upload prompt-commit-trace snapshots=${OUT_UPLOAD_PCT:-}"
)
for pair in "${advisory_pairs[@]}"; do
  label="${pair%%=*}"
  val="${pair#*=}"
  case "$val" in
    success) status="PASS" ;;
    skipped) status="SKIPPED" ;;
    *) status="WARN (advisory)"; echo "::warning::Advisory check '${label}' finished with outcome=${val:-unknown} (non-blocking)." ;;
  esac
  printf '| %s | `%s` | %s |\n' "$label" "${val:-unknown}" "$status" >> "$GITHUB_STEP_SUMMARY"
done

if [ "${#hard_failed[@]}" -gt 0 ]; then
  echo "::error::Required hard gate GOV-DOC-001 structural checks failed: ${hard_failed[*]}"
  exit 1
fi
echo "Required hard gate GOV-DOC-001 structural checks passed (bounded advisory outcomes recorded in step summary)."
