#!/usr/bin/env bash
set -euo pipefail
if [ "${GITHUB_EVENT_NAME}" != "pull_request" ] || [ "${GITHUB_EVENT_ACTION}" != "synchronize" ] || [ "${GITHUB_BASE_REF}" = "main" ] || [ -z "${GITHUB_BASE_REF}" ]; then
  printf 'fast_pass=false\nreason=event %s/%s on base %s is not eligible\n' "${GITHUB_EVENT_NAME}" "${GITHUB_EVENT_ACTION}" "${GITHUB_BASE_REF:-none}" >> "$GITHUB_OUTPUT"
  exit 0
fi
auth_hdr="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$GITHUB_TOKEN" | base64 -w0)"
if ! git -c "http.https://github.com/.extraheader=${auth_hdr}" fetch --no-tags --quiet origin "+refs/heads/${GITHUB_BASE_REF}:refs/remotes/origin/${GITHUB_BASE_REF}"; then
  printf 'fast_pass=false\nreason=fail-closed: failed to fetch origin/%s\n' "${GITHUB_BASE_REF}" >> "$GITHUB_OUTPUT"
  exit 0
fi
if ! git cat-file -e "origin/${GITHUB_BASE_REF}:scripts/ci/check_clean_merge_base_skip.py" 2>/dev/null; then
  printf 'fast_pass=false\nreason=fail-closed: trusted base origin/%s lacks check_clean_merge_base_skip.py\n' "${GITHUB_BASE_REF}" >> "$GITHUB_OUTPUT"
  exit 0
fi
tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT
if ! git archive "origin/${GITHUB_BASE_REF}" scripts/ci/check_clean_merge_base_skip.py | tar -x -C "$tmp_dir"; then
  printf 'fast_pass=false\nreason=fail-closed: failed to extract trusted detector from origin/%s\n' "${GITHUB_BASE_REF}" >> "$GITHUB_OUTPUT"
  exit 0
fi
python3 "${tmp_dir}/scripts/ci/check_clean_merge_base_skip.py" --github-output "$GITHUB_OUTPUT" || {
  printf 'fast_pass=false\nreason=fail-closed: detector exited non-zero\n' >> "$GITHUB_OUTPUT"
}
