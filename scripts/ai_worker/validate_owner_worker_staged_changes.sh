#!/usr/bin/env bash
# Shared fail-closed validation for staged AI-owner-worker proposals.
# usage: validate_owner_worker_staged_changes.sh [strict|allow-empty]
set -euo pipefail

mode="${1:-strict}"
if ! git diff --cached --raw --no-renames | awk 'BEGIN { bad=0 } { old=$1; sub(/^:/, "", old); new=$2; if ((old != "000000" && old != "100644" && old != "100755") || (new != "000000" && new != "100644" && new != "100755")) { print "Disallowed staged mode:", $0 > "/dev/stderr"; bad=1 } } END { exit bad }'; then
  echo "::error::disallowed staged file mode: symlink changes are not allowed in the pilot (only 000000/100644/100755 permitted)"
  exit 3
fi

changed="$(git -c core.quotePath=false diff --cached --name-only --no-renames)"
if [ -z "$changed" ]; then
  if [ "$mode" = "allow-empty" ]; then
    exit 0
  fi
  echo "::error::proposed patch produced no staged changes"
  exit 3
fi

while IFS= read -r path; do
  case "$path" in
    *.md) ;;
    *) echo "::error::non-Markdown change blocked: $path"; exit 3 ;;
  esac
  case "$path" in
    .github/*|14-ai-development/*|scripts/ai_worker/*|reviews/ai-run-003/*)
      echo "::error::protected path change blocked: $path"; exit 3 ;;
  esac
done <<< "$changed"
