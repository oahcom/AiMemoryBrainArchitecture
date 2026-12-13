#!/usr/bin/env bash
# Shared shell helpers for .github/workflows/ci-docs-protocol-hygiene.yml.

init_segment() {
  SEGMENT_NAME="$1"
  failed=()
}

run_check() {
  local label="$1"
  shift
  echo "::group::${SEGMENT_NAME}: ${label}"
  if ! "$@"; then
    failed+=("$label")
  fi
  echo "::endgroup::"
}

finish_segment() {
  if [ "${#failed[@]}" -gt 0 ]; then
    echo "::error::Segment ${SEGMENT_NAME} failed (${#failed[@]} sub-check(s)): ${failed[*]}"
    exit 1
  fi
}

resolve_push_before_sha() {
  set -euo pipefail
  local before_sha="${EVENT_BEFORE:-}"
  local zero_sha="0000000000000000000000000000000000000000"
  local fallback_reason=""
  if [ "${GITHUB_EVENT_NAME:-}" = "workflow_dispatch" ]; then
    git rev-parse --verify origin/main >/dev/null 2>&1 || git fetch --no-tags origin +refs/heads/main:refs/remotes/origin/main || {
      echo "::error::INCOMPLETE: failed to fetch origin/main for workflow_dispatch" >&2
      exit 2
    }
    before_sha="$(git merge-base HEAD origin/main)" || {
      echo "::error::INCOMPLETE: failed to resolve authoritative merge-base against origin/main" >&2
      exit 2
    }
    test -n "$before_sha" || {
      echo "::error::INCOMPLETE: empty merge-base against origin/main" >&2
      exit 2
    }
  elif [ "${GITHUB_EVENT_NAME:-}" = "push" ]; then
    if [ "$before_sha" = "$zero_sha" ]; then
      fallback_reason="all-zero push before SHA"
    else
      [[ "$before_sha" =~ ^[0-9a-f]{40}$ ]] || {
        echo "::error::INCOMPLETE: push.before unavailable (${before_sha:-empty})" >&2
        exit 2
      }
      if [ "$(git rev-parse --is-shallow-repository)" = "true" ]; then
        git fetch --no-tags --unshallow origin 2>/dev/null || true
      fi
      if ! git cat-file -e "${before_sha}^{commit}" 2>/dev/null; then
        git fetch --no-tags origin "$before_sha" 2>/dev/null || true
      fi
      if [ "${GITHUB_REF_NAME:-}" = "main" ] || [ "${GITHUB_REF:-}" = "refs/heads/main" ] || [[ "${GITHUB_REF_NAME:-}" == release/* ]] || [[ "${GITHUB_REF:-}" == refs/heads/release/* ]]; then
        git cat-file -e "${before_sha}^{commit}" 2>/dev/null || {
          echo "::error::INCOMPLETE: push before commit is unavailable on protected branch (${before_sha})" >&2
          exit 2
        }
        git merge-base --is-ancestor "$before_sha" HEAD 2>/dev/null || {
          echo "::error::INCOMPLETE: push before commit is not an ancestor of HEAD on protected branch (${before_sha})" >&2
          exit 2
        }
      elif ! git cat-file -e "${before_sha}^{commit}" 2>/dev/null || ! git merge-base --is-ancestor "$before_sha" HEAD 2>/dev/null; then
        fallback_reason="unresolvable or non-ancestor push before SHA (${before_sha})"
      fi
    fi
    if [ -n "$fallback_reason" ]; then
      if [ "${GITHUB_REF:-}" = "refs/heads/main" ] || [ "${GITHUB_REF_NAME:-}" = "main" ]; then
        echo "::error::INCOMPLETE: refusing origin/main fallback on main branch push (would self-anchor to HEAD) for ${fallback_reason}" >&2
        exit 2
      fi
      echo "::notice::Falling back to merge-base HEAD origin/main for ${fallback_reason}" >&2
      if [ "$(git rev-parse --is-shallow-repository)" = "true" ]; then
        git fetch --no-tags --unshallow origin
      fi
      git rev-parse --verify origin/main >/dev/null 2>&1 || git fetch --no-tags origin +refs/heads/main:refs/remotes/origin/main || {
        echo "::error::INCOMPLETE: failed to fetch origin/main for ${fallback_reason}" >&2
        exit 2
      }
      before_sha="$(git merge-base HEAD origin/main)" || {
        echo "::error::INCOMPLETE: failed to resolve authoritative merge-base against origin/main for ${fallback_reason}" >&2
        exit 2
      }
      test -n "$before_sha" || {
        echo "::error::INCOMPLETE: empty merge-base against origin/main for ${fallback_reason}" >&2
        exit 2
      }
      if [ "$before_sha" = "$(git rev-parse HEAD)" ]; then
        echo "::error::INCOMPLETE: fallback merge-base against origin/main self-anchors to HEAD for ${fallback_reason}" >&2
        exit 2
      fi
    fi
  fi
  echo "before_sha=${before_sha}" >> "$GITHUB_OUTPUT"
  if [ "${GITHUB_EVENT_NAME:-}" = "workflow_dispatch" ]; then
    echo "BASE_SHA=${before_sha}" >> "$GITHUB_ENV"
    echo "HEAD_SHA=${GITHUB_SHA}" >> "$GITHUB_ENV"
  fi
}

run_pr_body_live_check() {
  local live_env rc
  live_env="$(mktemp)" || return $?
  if ! GITHUB_ENV="$live_env" python3 scripts/ci/pr_context.py --github-env --live-pr; then
    rc=$?
    rm -f "$live_env"
    return "$rc"
  fi
  python3 - "$live_env" <<'PY'
import os, subprocess, sys
env = os.environ.copy()
lines = open(sys.argv[1], encoding="utf-8").read().splitlines()
i = 0
while i < len(lines):
    line = lines[i]
    if "<<" in line:
        key, delim = line.split("<<", 1)
        i += 1
        buf = []
        while i < len(lines) and lines[i] != delim:
            buf.append(lines[i])
            i += 1
        env[key] = "\n".join(buf)
    elif "=" in line:
        key, val = line.split("=", 1)
        env[key] = val
    i += 1
raise SystemExit(subprocess.call(["python3", "scripts/ci/check_pr_body_path_claims.py"], env=env))
PY
  rc=$?
  rm -f "$live_env"
  return "$rc"
}

run_req01_signature_mutation_test() {
  python3 scripts/ci/check_req_assessment_signatures.py || return $?
  python3 -m unittest scripts.ci.test_check_req_assessment_signatures || return $?
  local root f field
  root="$(mktemp -d)" || return $?
  trap 'rm -rf "${root:-}"; trap - RETURN' RETURN
  for f in reviews/architecture/SYS-RISK-001.en.md reviews/architecture/SYS-RISK-001.zh-CN.md \
           reviews/complexity/architecture-complexity-assessment.en.md \
           reviews/complexity/architecture-complexity-assessment.zh-CN.md; do
    for field in assessor assessed_version evidence_baseline; do
      rm -rf "$root" || return $?
      mkdir -p "$root/reviews/architecture" "$root/reviews/complexity" || return $?
      cp reviews/architecture/SYS-RISK-001.*.md "$root/reviews/architecture/" || return $?
      cp reviews/complexity/architecture-complexity-assessment.*.md "$root/reviews/complexity/" || return $?
      grep -v "^- $field:" "$root/$f" > "$root/$f.tmp" || return $?
      mv "$root/$f.tmp" "$root/$f" || return $?
      if python3 scripts/ci/check_req_assessment_signatures.py --root "$root" >/dev/null 2>&1; then
        echo "MUTATION SURVIVED: $f / $field"
        return 1
      fi
    done
  done
  return 0
}

run_pct_historical_regression() {
  local regression_head=bdb4b0d4
  local regression_base=460f437e
  local tmp_dir="${RUNNER_TEMP:-/tmp}"
  local rc=0
  git cat-file -e "${regression_head}^{commit}" || return $?
  git cat-file -e "${regression_base}^{commit}" || return $?
  python3 scripts/ci/check_prompt_commit_trace.py --commit "$regression_base" --base "$regression_base" \
    --emit-baseline "$tmp_dir/historical-base-snapshot.json" > "$tmp_dir/historical-base-snapshot.stdout.json" || return $?
  python3 scripts/ci/check_prompt_commit_trace.py --commit "$regression_head" --base "$regression_base" \
    --baseline "$tmp_dir/historical-base-snapshot.json" --base-snapshot "$tmp_dir/historical-base-snapshot.json" \
    > "$tmp_dir/historical-ratchet.stdout.txt" 2>&1 || rc=$?
  cat "$tmp_dir/historical-ratchet.stdout.txt" || return $?
  if grep -Fq "RATCHET NEW_FINDINGS:AID-2026-265:" "$tmp_dir/historical-ratchet.stdout.txt"; then
    echo "::error::AID-2026-265 was incorrectly classified as new"
    return 1
  fi
  if grep -Fq "RATCHET NEW_FINDINGS:AID-2026-291:" "$tmp_dir/historical-ratchet.stdout.txt"; then
    echo "::error::base-existing AID-2026-291 NO_TRACE was incorrectly classified as new"
    return 1
  fi
  if grep -Eq "RATCHET NEW_FINDINGS:AID-2026-10(1|2):" "$tmp_dir/historical-ratchet.stdout.txt"; then
    echo "::error::AID-2026-101/102 base-existing findings were incorrectly classified as new"
    return 1
  fi
  if [ "$rc" -ne 0 ]; then
    echo "::error::historical ratchet invocation exited $rc"
    return "$rc"
  fi
  echo "HISTORICAL_RATCHET_REGRESSION: PASS"
  return 0
}

check_aggregate_verdict() {
  set -euo pipefail
  local workflow_name="$1"
  shift
  local failed_items=()
  local skipped_items=()
  local pair label val
  for pair in "$@"; do
    label="${pair%%=*}"
    val="${pair#*=}"
    case "$val" in
      success) ;;
      skipped) skipped_items+=("$label") ;;
      *) failed_items+=("${label} (${val:-unknown})") ;;
    esac
  done
  if [ "${#skipped_items[@]}" -gt 0 ]; then
    echo "Skipped segments (${#skipped_items[@]}): ${skipped_items[*]}"
  fi
  if [ "${#failed_items[@]}" -gt 0 ]; then
    echo "::error::${workflow_name} aggregated verdict failed (${#failed_items[@]} segment(s)): ${failed_items[*]}"
    if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
      {
        echo "## ${workflow_name} failed segments"
        for item in "${failed_items[@]}"; do
          echo "- ${item}"
        done
      } >> "$GITHUB_STEP_SUMMARY"
    fi
    exit 1
  fi
  echo "All applicable ${workflow_name} segments passed."
}
