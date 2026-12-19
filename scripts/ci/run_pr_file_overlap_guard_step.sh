#!/usr/bin/env bash
set -euo pipefail

if [ "${CHECKOUT_BASE_OUTCOME:-}" != "success" ]; then
  echo "::error::PR File Overlap Guard failed closed: trusted base checkout did not succeed." >&2
  exit 1
fi

git fetch --no-tags origin "+refs/heads/main:refs/remotes/origin/main" "+refs/heads/${BASE_REF}:refs/remotes/origin/${BASE_REF}"

SCRIPT_REL="scripts/ci/check_pr_file_overlap.py"
if [ ! -f "_trusted_base/${SCRIPT_REL}" ]; then
  mkdir -p _trusted_base/scripts/ci
  if git cat-file -e "origin/main:${SCRIPT_REL}" 2>/dev/null; then
    git show "origin/main:${SCRIPT_REL}" > "_trusted_base/${SCRIPT_REL}"
  elif git cat-file -e "origin/${BASE_REF}:${SCRIPT_REL}" 2>/dev/null; then
    git show "origin/${BASE_REF}:${SCRIPT_REL}" > "_trusted_base/${SCRIPT_REL}"
  else
    echo "::notice::PR File Overlap Guard bootstrap pass: ${SCRIPT_REL} is not yet present on trusted base, origin/main, or origin/${BASE_REF}."
    exit 0
  fi
fi

env -u PYTHONPATH python3 "_trusted_base/${SCRIPT_REL}" --event-path "$GH_EVENT_PATH" --base-ref "${BASE_REF}"
