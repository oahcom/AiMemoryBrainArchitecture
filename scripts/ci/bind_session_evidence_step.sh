#!/usr/bin/env bash
set -euo pipefail

if [ -z "${PR_NUMBER:-}" ]; then
  PR_NUMBER=$(printf '%s' "${GITHUB_REF:-}" | sed -n 's#.*/pr-\([0-9]\+\)-.*#\1#p')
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
  if [ "${VALIDATION_OUTCOME:-}" = "success" ]; then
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
