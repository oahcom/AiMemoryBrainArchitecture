#!/usr/bin/env bash
set -euo pipefail

mode=""
hard_pairs=()
advisory_pairs=()

for arg in "$@"; do
  case "$arg" in
    --hard)
      mode="hard"
      ;;
    --advisory)
      mode="advisory"
      ;;
    *)
      if [ "$mode" = "hard" ]; then
        hard_pairs+=("$arg")
      elif [ "$mode" = "advisory" ]; then
        advisory_pairs+=("$arg")
      else
        echo "::error::Unexpected argument before --hard/--advisory: $arg" >&2
        exit 2
      fi
      ;;
  esac
done

if [ "${GITHUB_EVENT_NAME:-}" = "pull_request" ]; then
  hard_pairs+=("Validate PR-Issue linkage=${PR_ISSUE_LINKAGE_OUTCOME:-unknown}")
  hard_pairs+=("PR Base Release Guard=${PR_BASE_GUARD_OUTCOME:-unknown}")
else
  advisory_pairs+=("PR Base Release Guard=${PR_BASE_GUARD_OUTCOME:-unknown}")
fi

{
  echo "## Test reachability — Consolidated Summary"
  echo ""
  echo "### Required Hard Gate (blocking)"
  echo "| Check | Outcome | Status |"
  echo "|---|---|---|"
} >> "$GITHUB_STEP_SUMMARY"

hard_failed=()
for pair in "${hard_pairs[@]}"; do
  label="${pair%%=*}"
  val="${pair#*=}"
  case "$val" in
    success)
      status="PASS"
      ;;
    skipped)
      if [ "$label" = "release_pr_owner_gate" ] || [ "$label" = "release_boarding_preflight" ] || [ "$label" = "PR Base Release Guard" ]; then
        status="SKIPPED"
      else
        status="FAIL"
        hard_failed+=("${label} (${val:-unknown})")
      fi
      ;;
    *)
      status="FAIL"
      hard_failed+=("${label} (${val:-unknown})")
      ;;
  esac
  echo "| ${label} | \`${val:-unknown}\` | **${status}** |" >> "$GITHUB_STEP_SUMMARY"
done

{
  echo ""
  echo "### Advisory Checks (non-blocking, continue-on-error)"
  echo "| Check | Outcome | Status |"
  echo "|---|---|---|"
} >> "$GITHUB_STEP_SUMMARY"

for pair in "${advisory_pairs[@]}"; do
  label="${pair%%=*}"
  val="${pair#*=}"
  case "$val" in
    success)
      status="PASS"
      ;;
    skipped)
      status="SKIPPED"
      ;;
    *)
      status="WARN (non-blocking)"
      echo "::warning::Advisory check '${label}' finished with outcome=${val:-unknown} (non-blocking)."
      ;;
  esac
  echo "| ${label} | \`${val:-unknown}\` | ${status} |" >> "$GITHUB_STEP_SUMMARY"
done

if [ "${#hard_failed[@]}" -gt 0 ]; then
  echo "::error::Required hard gate Test reachability failed: ${hard_failed[*]}"
  exit 1
fi
echo "Required hard gate Test reachability passed (advisory outcomes recorded in step summary)."
