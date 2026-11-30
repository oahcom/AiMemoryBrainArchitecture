# Task: two main-branch CI gates are red — design the exact fix (you are the sole author)

You are the design authority. Produce **complete file contents** (or exact unified diffs) that a coordinator applies verbatim with a script. No prose-only advice. Every file you touch must be emitted as a ` ```file path=<repo-relative-path> ` block containing the entire file.

Repository: `oahcom/AiMemoryBrainArchitecture`
Base branch: `main`
Base commit: `e7ecf40dc41850ddec3a853d6a32f17e93056e4a`
Working branch the coordinator will push: `fix/main-gate-token-and-diagnostics`
Work Item ID (already atomically claimed by create-only ref `refs/heads/aid-claims/AID-2026-440`): `AID-2026-440`
Related issue: `#1555`
Language for code/comments: English. Line endings: LF. Python: `scripts/ci/*.py` are run with `python3` on `ubuntu-latest`, stdlib only (no new third-party dependencies).

---

## 1. The two failures on `main` (verbatim key lines from the Actions logs)

### Failure A — `required-context-audit` (workflow run on `main` @ e7ecf40dc)

```
##[group]GITHUB_TOKEN Permissions
Checks: read
Contents: read
Metadata: read
PullRequests: read
Statuses: read
##[endgroup]
...
##[group]Run python3 scripts/ci/test_check_required_context_execution.py
.......................
Ran 23 tests in 0.010s
OK
##[endgroup]
##[group]Run python3 scripts/ci/check_required_context_execution.py \
python3 scripts/ci/check_required_context_execution.py \
  --all-open \
  --require-test-merge
shell: /usr/bin/bash -e {0}
env:
  GH_TOKEN: ***
##[endgroup]
INCOMPLETE: cannot list open pull requests: GitHub API returned a non-object payload
##[error]Process completed with exit code 2.
```

So the 23 offline tests pass; only the live call fails. Note `PullRequests: read` **is** already granted by the workflow (`permissions:` block already declares `pull-requests: read`), and the request is authenticated (`GH_TOKEN: ***`).

### Failure B — `Protection fingerprint` (same run, `e7ecf40dc`)

```
##[group]GITHUB_TOKEN Permissions
Contents: read
Metadata: read
##[endgroup]
...
##[group]Run set -euo pipefail
...
python3 scripts/ci/check_protection_fingerprint.py \
  --repo "${GITHUB_REPOSITORY}" \
  --branch main 2>&1 | tee "$output_file"
...
env:
  ...
  GITHUB_TOKEN: ***
##[endgroup]
DEGRADED: /protection returned HTTP 403; using the branch summary endpoint.
FIELD enabled: recorded=true live=true DIRECTION=UNCHANGED
FIELD contexts: recorded=[...16 names...] live=[...19 names...] DIRECTION=TIGHTENED
NOTICE: contexts tightened; review and synchronize the fingerprint baseline.
FIELD enforcement_level: recorded="everyone" live="everyone" DIRECTION=UNCHANGED
UNVERIFIABLE strict (requires a successful Administration-authorized /protection read)
UNVERIFIABLE required_signatures (requires a successful Administration-authorized /protection read)
UNVERIFIABLE enforce_admins (requires a successful Administration-authorized /protection read)
UNVERIFIABLE required_linear_history (requires a successful Administration-authorized /protection read)
UNVERIFIABLE allow_force_pushes (requires a successful Administration-authorized /protection read)
UNVERIFIABLE allow_deletions (requires a successful Administration-authorized /protection read)
UNVERIFIABLE block_creations (requires a successful Administration-authorized /protection read)
UNVERIFIABLE required_conversation_resolution (requires a successful Administration-authorized /protection read)
UNVERIFIABLE lock_branch (requires a successful Administration-authorized /protection read)
UNVERIFIABLE allow_fork_syncing (requires a successful Administration-authorized /protection read)
UNVERIFIABLE required_pull_request_reviews (requires a successful Administration-authorized /protection read)
INCOMPLETE: full branch-protection fingerprint was not verified; summary-only results cannot establish full compliance.
PROTECTION FINGERPRINT: DEGRADED 3 summary field(s) compared, 11 full-fingerprint field(s) unverifiable
##[error]Process completed with exit code 2.
```

---

## 2. Confirmed environment facts (measured by the repository operator, not inferred)

- `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` with the repository **administrator** token → **HTTP 200**.
- `GET /repos/oahcom/AiMemoryBrainArchitecture/pulls?state=open` with the same token → **HTTP 200**.
- That token's `permissions` object: `{admin: true, maintain: true, push: true}`.
- Therefore the 403 is **not** caused by protection being disabled; it is caused by the workflow only using `secrets.GITHUB_TOKEN`, which cannot obtain Administration (read).
- A repository Actions secret named **`REPO_ADMIN_TOKEN`** has been created (`PUT /repos/.../actions/secrets/REPO_ADMIN_TOKEN` → 201; visible in `GET /actions/secrets`). Its value has `administration: read` and can list pull requests.
- Conclusion to design against: the secret exists; wiring is missing. Nothing about branch protection itself may change.

---

## 3. Current repository content you must work from

### 3.1 `.github/workflows/protection-fingerprint.yml` (complete current file)

```yaml
name: Protection fingerprint

on:
  push:
    branches:
      - main
  schedule:
    - cron: "0 3 * * *"
  workflow_dispatch:

permissions:
  contents: read

jobs:
  protection-fingerprint:
    name: Protection fingerprint
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.x"

      - name: Run offline tests
        working-directory: scripts/ci
        run: python3 -m unittest -v test_check_protection_fingerprint

      - name: Check live protection fingerprint
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        shell: bash
        run: |
          set -euo pipefail
          output_file="$(mktemp)"
          trap 'rm -f "$output_file"' EXIT
          set +e
          python3 scripts/ci/check_protection_fingerprint.py \
            --repo "${GITHUB_REPOSITORY}" \
            --branch main 2>&1 | tee "$output_file"
          checker_status=${PIPESTATUS[0]}
          set -e
          grep '^PROTECTION FINGERPRINT:' "$output_file" >> "$GITHUB_STEP_SUMMARY" || true
          exit "$checker_status"
```

### 3.2 `.github/workflows/required-context-audit.yml` (complete current file)

```yaml
name: Required Context Audit

# Read-only drift alarm for the 19 required contexts. It audits the check runs
# that GitHub actually attached to each open pull request's head SHA and, when
# `--require-test-merge` is set, also refuses a head whose
# `refs/pull/N/merge` does not witness it. That second condition is what makes
# a merge conflict visible: `pull_request` workflows are not scheduled for a
# conflicting pull request, so the head carries no runs at all and the required
# contexts stay ABSENT instead of silently passing.
#
# This workflow is not a required context and does not replace any of them. It
# only reports; blocking still comes from the existing required checks.

on:
  push:
    branches:
      - main
  schedule:
    - cron: "17 */2 * * *"
  workflow_dispatch:

permissions:
  contents: read
  pull-requests: read
  checks: read
  statuses: read

jobs:
  required-context-audit:
    name: required-context-audit
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Self-check the audit
        run: python3 scripts/ci/test_check_required_context_execution.py
      - name: Audit every open pull request
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          python3 scripts/ci/check_required_context_execution.py \
            --all-open \
            --require-test-merge
```

### 3.3 `scripts/ci/check_required_context_execution.py` — the defect (lines 120-142 and 730-760)

```python
def _api_get(path: str, token: str) -> dict[str, Any]:
    """GET a GitHub REST API endpoint. Injectable for offline tests."""
    request = urllib.request.Request(
        f"{os.environ.get('GITHUB_API_URL', DEFAULT_API).rstrip('/')}/{path.lstrip('/')}",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "required-context-execution-audit",
        },
    )

    with urllib.request.urlopen(
        request, timeout=TIMEOUT_SECONDS
    ) as response:
        payload = json.load(response)

    if not isinstance(payload, dict):
        raise IncompleteError(
            "GitHub API returned a non-object payload"
        )

    return payload
```

```python
def open_pull_requests(
    repo: str = DEFAULT_REPO,
    token: str | None = None,
    api_get: Callable[[str, str], dict[str, Any]] | None = None,
) -> list[int]:
    """List every open pull request number, following pagination."""
    api_get = api_get or _api_get

    numbers: list[int] = []

    for page in range(1, CHECK_RUNS_PAGE_LIMIT + 1):
        batch = api_get(
            f"repos/{repo}/pulls?state=open&per_page=100&page={page}",
            token,
        )

        if not isinstance(batch, list):
            raise IncompleteError(
                "open pull request listing is not a list"
            )

        for item in batch:
            if isinstance(item, dict) and isinstance(
                item.get("number"), int
            ):
                numbers.append(item["number"])

        if len(batch) < 100:
            break

    return numbers
```

and the caller in `main()` (lines 822-846):

```python
    token = (
        os.environ.get("GITHUB_TOKEN")
        or os.environ.get("GH_TOKEN")
    )
...
    if args.all_open:
        try:
            numbers = open_pull_requests(repo=args.repo, token=token)
        except Exception as exc:
            print(
                f"INCOMPLETE: cannot list open pull requests: {exc}",
                file=sys.stderr,
            )
            return 2
```

**Root cause (verified by the coordinator, state it back in the PR body):** `_api_get` unconditionally requires the parsed JSON to be a `dict`, but `GET /pulls` returns a JSON **array**. Every successful list call therefore raises `IncompleteError("GitHub API returned a non-object payload")` before `open_pull_requests`' own `isinstance(batch, list)` check is ever reached. The offline test `test_all_open_lists_every_page` passes only because it injects a fake `api_get` that returns a list, bypassing `_api_get` entirely — so the defect has no offline coverage.

The existing offline tests are in `scripts/ci/test_check_required_context_execution.py` (23 tests). The relevant existing test that must keep passing, plus the pattern they use:

```python
    def test_all_open_lists_every_page(self):
        pages = {
            1: [{"number": 1}, {"number": 2}],
        }

        def api_get(path, token):
            page = int(path.rsplit("page=", 1)[1])
            return pages.get(page, [])

        numbers = checker.open_pull_requests(
            repo="oahcom/AiMemoryBrainArchitecture",
            token="test-token",
            api_get=api_get,
        )

        self.assertEqual(numbers, [1, 2])
```

Other call sites of `api_get` inside the checker expect a **dict** (`repos/{repo}/pulls/{pr}`, `.../check-runs`, `.../commits/{sha}`, `git/ref/pull/{pr}/merge`), so whatever you change must not turn those into unvalidated `Any` without keeping their existing failure semantics (a non-object payload there must still be INCOMPLETE, never ABSENT/PASS).

### 3.4 `scripts/ci/check_protection_fingerprint.py` — the credential read (lines 240-268, 540-560)

```python
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        raise ApiError(
            f"GitHub {label} API HTTP {exc.code}: {exc.reason}", exc.code
        ) from exc
    except urllib.error.URLError as exc:
        raise ApiError(f"GitHub {label} API transport error: {exc.reason}") from exc
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"GitHub {label} API returned invalid JSON: {exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise IncompleteError(f"GitHub {label} API response must be a JSON object")
    return payload


def fetch_payload(repo: str, branch: str, token: str) -> dict[str, Any]:
    return _request_json(_api_url(repo, branch, "/protection"), token, "protection")


def fetch_summary_payload(repo: str, branch: str, token: str) -> dict[str, Any]:
    return _request_json(_api_url(repo, branch), token, "branch summary")
```

```python
def main(
    argv: list[str] | None = None,
    payload_fetcher: Callable[[str, str, str], dict[str, Any]] = fetch_payload,
    environ: dict[str, str] | None = None,
    summary_payload_fetcher: Callable[
        [str, str, str], dict[str, Any]
    ] = fetch_summary_payload,
) -> int:
    args = build_parser().parse_args(argv)
    env = os.environ if environ is None else environ
    token = env.get("GITHUB_TOKEN", "").strip()
```

and the tail of `main()` that decides the exit status:

```python
        if selected_endpoint == "full":
            assert live_full is not None
            _, loosened, _ = compare(baseline["fingerprint"], live_full)
            return 1 if loosened else 0

        assert live_summary is not None
        compare_summary(
            baseline["summary_fingerprint"], live_summary, degraded
        )
        return 2
```

`FALLBACK_HTTP_STATUSES = {401, 403, 404}` — a full-endpoint 401/403/404 degrades to summary-only, which is why the run ends DEGRADED/INCOMPLETE/exit 2.

The protection checker reads **only** `GITHUB_TOKEN` from the environment. Its offline suite is `scripts/ci/test_check_protection_fingerprint.py` (66 tests, currently all green), including `test_missing_token_is_exit_two`, `test_auto_401_403_404_fail_closed_and_list_unverifiable_fields`, `test_auto_403_degrades_but_unchanged_summary_still_fails_closed`, `test_auto_full_success_does_not_call_summary`.

### 3.5 `.github/workflows/required-context-execution.yml` (a second caller, for context only)

```yaml
name: Required context execution audit

on:
  workflow_dispatch:
    inputs:
      pr:
        description: Pull request number
        required: true
        type: string

jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Self-check the audit
        run: python3 scripts/ci/test_check_required_context_execution.py
      - name: Audit required context execution
        env:
          GH_TOKEN: ${{ github.token }}
        run: python3 scripts/ci/check_required_context_execution.py --pr "${{ inputs.pr }}"
```
(This is the complete file. Change it only if your design genuinely requires it; if so emit its full corrected content.)

---

## 4. Required behaviour (acceptance criteria)

1. **Protection fingerprint uses the admin credential.**
   - Wire `REPO_ADMIN_TOKEN` into the protection job so the checker's `/protection` read returns 200.
   - Map it to the environment variable the checker actually reads. You may either (a) keep the checker's variable name and supply the secret there, or (b) add an explicit, documented credential-resolution order in the checker (e.g. a dedicated `GITHUB_ADMIN_TOKEN` first, then `GITHUB_TOKEN`) **and** update the offline tests for that order. Choose one, state which, and emit every file the choice touches.
   - Keep it **fail-closed**: an empty/missing secret must still end the job non-successfully (exit 2 / `INCOMPLETE`), never degrade silently to summary-only and pass. Do not add `continue-on-error`, `|| true`, `|| exit 0`, or any masking around the checker's status. The step must still propagate the checker's exit code (`PIPESTATUS[0]`).
   - Do **not** enable permissions the GITHUB_TOKEN cannot have in a way that becomes a silent no-op: if the design still passes `permissions:` entries, explain why they remain.
   - A secret sent to a workflow that also checks out PR code would be a leak vector; the `protection-fingerprint.yml` workflow only runs on `push: main`, `schedule`, `workflow_dispatch` (never `pull_request`), so the secret is not reachable from a fork PR. Preserve that trigger set exactly.
2. **`required-context-audit` can list open PRs, and any failure is diagnostic.**
   - Fix the list/dict defect at its source so a real `GET /pulls` array is accepted by the list endpoint while object endpoints keep strict dict validation.
   - Any non-object / unparsable / HTTP-error response must raise an error whose message contains the **HTTP status** and a bounded **response summary** (e.g. first 200 characters of the body, whitespace-collapsed), e.g. `INCOMPLETE: cannot list open pull requests: GitHub API HTTP 403: ... body="..."`
   - Include the endpoint path (and page) in the diagnostic so the failing call is identifiable.
   - Failure must still exit 2 and must never be reported as PASS/ABSENT.
   - Keep `--all-open`, `--pr`, `--require-test-merge`, `--json`, `--retries`, `--retry-delay`, `--min-age-seconds`, `--expected-app-id` behaviour.
3. **Add offline regression coverage** for the fixed behaviour, in the existing test files (no new framework, `unittest` only):
   - a test that the real `_api_get` path accepts a JSON **array** for the pulls listing (e.g. patch `urllib.request.urlopen` with a fake response object; assert `open_pull_requests` returns the numbers);
   - a test that a non-object payload for an object endpoint is still INCOMPLETE;
   - a test that an `HTTPError` produces a diagnostic containing the status code and a body excerpt, and never a PASS/ABSENT verdict;
   - for the protection checker, if you changed credential resolution, tests covering the order (admin var present → used; only `GITHUB_TOKEN` present → used; neither → exit 2).
4. **Explicit non-goals (hard):** do not loosen, add, or remove any required context; do not modify `scripts/ci/baselines/protection-fingerprint.json`; do not touch branch protection; do not delete or rename either job; do not narrow `--require-test-merge`; do not make summary-only pass.
5. **Governance artifacts.** Emit these files too, because the PR body must carry `Work Item ID: AID-2026-440` and a real session-evidence path that must exist in the head tree:
   - `14-ai-development/work-items/AID-2026-440/manifest.yaml`
   - `14-ai-development/work-items/AID-2026-440/evidence.md`
   - `14-ai-development/work-items/AID-2026-440/session-evidence.md`
   - `14-ai-development/work-items/AID-2026-440/prompt-v1.md` — **skip this file**, the coordinator writes it from the delivered prompt itself.
   - one appended row for `14-ai-development/work-items/INDEX.md` (emit the row line and say exactly where it goes: the table's first body row, immediately after the header row at the top of the table; do not reorder existing rows).
   Use `AID-2026-434` in this repository as the shape reference (`work_item_id`, `title`, `class: GATE/CI/TEST`, `risk: R1`, `id_status: PROVISIONAL`, `sponsor/accountable_owner: USER-PRINCIPAL-DELEGATED`, `base_commit_sha: "e7ecf40dc41850ddec3a853d6a32f17e93056e4a"`, `scope.objective`, `scope.issue: "#1555"`, `scope.files_to_change`, `documentation`, `session_evidence` with `implementing_ai_session`, `acceptance.required`, `review`, `implementation`, `carrier.branch: fix/main-gate-token-and-diagnostics`).
   Rules that will break CI if violated:
   - `prompt_sha256`, `prompt_file_blob_sha`, `executed_prompt_sha256` must be the literal token `PENDING_PIN`; `executed_prompt_bytes` must be the bare integer `0` (never quoted text, never `"PENDING"` — the field must parse as a nonnegative integer). The coordinator replaces `PENDING_PIN` and `0` with real values mechanically.
   - `session-evidence.md` must contain the exact line `implementing_ai_session: <UUID>` **byte-identical** to `attribution`/`session_evidence[].implementing_ai_session` in the manifest. Pick one UUIDv4-style value and reuse it in both files, on its own line, no backticks.
   - Both `evidence.md` and `session-evidence.md` need the `document_metadata` front-matter block; `modification_status` ∈ {Unchanged, Modified, Active-Modified, Pending-Reapproval}.
   - `INDEX.md` row format: `| [AID-2026-440](AID-2026-440/manifest.yaml) | <title> | USER-PRINCIPAL-DELEGATED | GATE/CI/TEST / R1 | <status> | \`prompt-v1.md\` — SHA-256 \`PENDING_PIN\`, \`0\` bytes; provenance NOT_VERIFIED | <scope> | NOT_ASSIGNED — independent exact-Head review not recorded | PENDING — no Owner acceptance asserted; Issue #1555 |`
6. **PR body.** Emit the complete PR body between the marker lines exactly:
   ```
   <<<NEW_PR_BODY
   ...
   NEW_PR_BODY>>>
   ```
   It must contain, verbatim in this shape:
   ```
   - Work Item ID: AID-2026-440
   - Related issue(s): #1555
   - AI-assisted work: YES
   - Session evidence reference(s): 14-ai-development/work-items/AID-2026-440/session-evidence.md
   ```
   (the evidence path alone on its line, **no backticks**, so the path parser does not keep a stray character), plus `Accountable Owner: USER-PRINCIPAL-DELEGATED`, a per-Issue mapping table row `| #1555 | LEGACY_UNDECLARED | N/A |` under the required three-column header, and sections: root cause (measured), what changed (file table), fail-closed argument, explicit non-goals, verification commands with expected output, base/head SHA placeholders `PENDING_PUSH` for the head.
   Do not claim CI results that have not happened; use `NOT_RECORDED`/`PENDING` where an outcome is unknown.

---

## 5. Output contract (strict)

- Emit every changed file as its own block:
  ```` 
  ```file path=.github/workflows/protection-fingerprint.yml
  <entire file>
  ```
  ````
- Only files that actually change. Full content, never a fragment, never `...`.
- No unified diff blocks: the applier writes full files. (If a file is enormous and you must diff, say so explicitly and give exact context lines.)
- After the file blocks, give: (a) the exact local verification command list, (b) a two-line statement of the credential-resolution decision, (c) the PR body block, (d) the INDEX.md row placement instruction.
