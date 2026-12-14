#!/usr/bin/env bash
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
  "Repository hygiene=${OUTCOME_REPOSITORY_HYGIENE:-unknown}" \
  "Work Item manifest schema=${OUTCOME_WORK_ITEM_MANIFEST_SCHEMA:-unknown}" \
  "Upload prompt-commit-trace snapshots=${OUTCOME_UPLOAD_PCT_SNAPSHOTS:-unknown}" \
  "GOV-DOC-002=${OUTCOME_GOV_DOC_002:-unknown}" \
  "pure-arch-guard=${OUTCOME_PURE_ARCH_GUARD:-unknown}" \
  "work-item-id-claim=${OUTCOME_WORK_ITEM_ID_CLAIM:-unknown}" \
  "CM18-03 contract=${OUTCOME_CM18_03_CONTRACT:-unknown}" \
  "Protection change records=${OUTCOME_PROTECTION_CHANGE_RECORDS:-unknown}" \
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
