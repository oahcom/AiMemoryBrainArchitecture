#!/usr/bin/env bash
# Consolidated step helpers for the test-reachability job in .github/workflows/pr-gate.yml.
set -uo pipefail

cmd_required_context_drift() {
  python3 scripts/ci/test_check_required_context_drift.py || exit $?
  output_file="$(mktemp)"
  set +e
  python3 scripts/ci/check_required_context_drift.py --diff-base origin/main 2>&1 | tee "$output_file"
  status=${PIPESTATUS[0]}
  tail -n 1 "$output_file" >> "$GITHUB_STEP_SUMMARY"
  rm -f "$output_file"
  exit "$status"
}

cmd_se_selftest() {
  set -euo pipefail
  if [ -d _trusted_base/tests/session_evidence ]; then
    (cd _trusted_base && python3 -m unittest discover -s tests/session_evidence -p "test_*.py")
  else
    echo "AI-SESSION-EVIDENCE: NOT_APPLICABLE (base tree has no tests/session_evidence)"
  fi
  if [ -d tests/session_evidence ]; then
    python3 -m unittest discover -s tests/session_evidence -p "test_*.py"
  else
    echo "AI-SESSION-EVIDENCE: NOT_APPLICABLE (PR head tree has no tests/session_evidence)"
  fi
  if [ -d tests/merge_group ]; then
    python3 -m unittest discover -s tests/merge_group -p "test_*.py" -v
  else
    echo "::error::PR head lacks tests/merge_group"
    exit 1
  fi
}

cmd_se_bind() {
  set -euo pipefail
  if [ -z "${PR_NUMBER:-}" ]; then
    PR_NUMBER=$(printf '%s' "$GITHUB_REF" | sed -n 's#.*/pr-\([0-9]\+\)-.*#\1#p')
  fi
  if [ -z "${PR_NUMBER:-}" ]; then
    echo "::error::Cannot resolve PR number for body binding"
    exit 1
  fi
  digest=$(python3 - "$GITHUB_API_URL" "$GITHUB_REPOSITORY" "$PR_NUMBER" "$GH_TOKEN" <<'PY'
import hashlib, json, sys, time, urllib.error, urllib.request
api_root, repository, pr_number, token = sys.argv[1:]
url = api_root.rstrip("/") + "/repos/" + repository + "/pulls/" + pr_number
headers = {
    "Accept": "application/vnd.github+json",
    "Authorization": f"Bearer {token}",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "session-evidence-body-digest",
}
payload = None
for attempt in range(3):
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        break
    except urllib.error.HTTPError as exc:
        if not (500 <= exc.code <= 599) or attempt == 2:
            raise SystemExit(1)
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
        if attempt == 2:
            raise SystemExit(1)
    time.sleep((1, 2)[attempt])
body = payload.get("body")
if body is None:
    body = ""
elif not isinstance(body, str):
    raise SystemExit(1)
print(hashlib.sha256(body.encode("utf-8")).hexdigest())
PY
  )
  if ! printf '%s' "$digest" | grep -Eq '^[0-9a-f]{64}$'; then
    echo "::error::Invalid PR body SHA-256"
    exit 1
  fi
  echo "AI-SESSION-EVIDENCE-BODY-SHA256: $digest" >> "$GITHUB_STEP_SUMMARY"
  if ! grep -q '^AI-SESSION-EVIDENCE: ' "$GITHUB_STEP_SUMMARY" 2>/dev/null; then
    if [ "$VALIDATION_OUTCOME" = "success" ]; then
      echo "AI-SESSION-EVIDENCE: PRESENT" >> "$GITHUB_STEP_SUMMARY"
    else
      echo "AI-SESSION-EVIDENCE: MISSING" >> "$GITHUB_STEP_SUMMARY"
    fi
  fi
  binder="_trusted_base/scripts/ci/bind_session_evidence_input.py"
  if ! grep -q "active_check_run_name" "$binder" 2>/dev/null; then
    echo "::notice::Trusted base binder lacks CHECK_RUN_NAME override (bootstrap); using PR head binder."
    binder="scripts/ci/bind_session_evidence_input.py"
  fi
  PR_NUMBER="$PR_NUMBER" BODY_SHA256="$digest" python3 "$binder" capture
  python3 "$binder" finalize
}

cmd_session_identity_ratchet() {
  source scripts/ci/ci_segment_lib.sh
  init_segment "Session identity ratchet"
  if ! printf '%s' "$PR_BASE_SHA" | grep -Eq '^[0-9a-fA-F]{40}$'; then
    echo "::error::Base SHA is missing or invalid: $PR_BASE_SHA"
    exit 2
  fi
  git cat-file -e "${PR_BASE_SHA}^{commit}"
  run_check "preflight" python3 scripts/ci/check_session_identity.py --preflight --base-ref "$PR_BASE_SHA"
  run_check "unit_tests" python3 -m unittest discover -s scripts/ci -p 'test_check_session_identity.py' -v
  run_check "ratchet" python3 scripts/ci/check_session_identity.py --baseline scripts/ci/baselines/session-identity.txt
  finish_segment
}

cmd_fast_track_owner_ack() {
  set -euo pipefail
  if [ -f "_trusted_base/scripts/ci/fast_track/owner_ack_validator.py" ] && [ -f "_trusted_base/tests/ci/fast_track/test_owner_ack_validator.py" ]; then
    (
      cd _trusted_base
      python3 -m unittest \
        tests.ci.fast_track.test_path_owner_resolver \
        tests.ci.fast_track.test_owner_ack_validator \
        tests.ci.fast_track.test_owner_ack_validator_p1 \
        -v
      python3 -m scripts.ci.fast_track.owner_ack_validator \
        --repo "${GITHUB_REPOSITORY}" \
        --pr-number "${PR_NUMBER}" \
        --output-json "${RUNNER_TEMP}/fast_track_ack_verdict.v1.json" \
        --output-markdown "${RUNNER_TEMP}/fast_track_ack_status.md" \
        --post-comment
    )
  else
    python3 -m unittest \
      tests.ci.fast_track.test_path_owner_resolver \
      tests.ci.fast_track.test_owner_ack_validator \
      tests.ci.fast_track.test_owner_ack_validator_p1 \
      -v
    echo "Bootstrap mode: owner_ack_validator.py not yet on base commit; live Owner ACK evaluation disabled per P1-7."
  fi
}

case "${1:-}" in
  required_context_drift) cmd_required_context_drift ;;
  se_selftest) cmd_se_selftest ;;
  se_bind) cmd_se_bind ;;
  session_identity_ratchet) cmd_session_identity_ratchet ;;
  fast_track_owner_ack) cmd_fast_track_owner_ack ;;
  *) echo "::error::Unknown pr_gate_test_reachability subcommand: ${1:-}" >&2; exit 2 ;;
esac
