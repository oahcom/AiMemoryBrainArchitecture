---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-440/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Records the supplied execution prompt for AID-2026-440. This is a governed prompt snapshot with repository instructions and measured facts; prompt hash, Git blob hash, and byte count are maintained separately in the manifest."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Executed prompt snapshot for AID-2026-440 required-context API diagnostics"
    canonical_scope_id: "ai-development/aid-2026-440-prompt-snapshot"
    canonical_scope_keywords:
      - "AID-2026-440"
      - "prompt snapshot"
      - "required-context-audit"
      - "API diagnostics"
      - "implementation instructions"
      - "repository measurements"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# Reconciliation: main moved under us — re-scope to the part that is still missing

Between our base (`e7ecf40dc`) and now, `main` gained commits that already implement part of what you designed. Your branch now conflicts with `origin/main` in three files, and I will not resolve them by guessing which side wins. Decide it, and emit the reconciled files.

## Measured facts about current `origin/main` (head `10caf9276`)

1. `scripts/ci/check_required_context_execution.py` on main no longer has the dict-only gate. It now has:   - `def _api_get(path, token) -> Any:` — plain `json.load(response)` inside `with urllib.request.urlopen(...)`, **no** HTTPError/URLError handling, **no** status, **no** body excerpt;
   - `def _api_get_object(path, token) -> dict[str, Any]:` — raises `IncompleteError("GitHub API returned a non-object payload")` (no path, no status, no body);
   - `def _api_get_list(path, token) -> list[Any]:` — raises `IncompleteError("GitHub API returned a non-list payload")`;
   - `evaluate_pr`/`evaluate` default `api_get = _api_get_object`; `open_pull_requests` defaults `api_get = _api_get_list`.
   So **the array/dict root cause you diagnosed is already fixed on main**, by a different design. Your `allow_array` parameter is redundant.
2. `.github/workflows/protection-fingerprint.yml` on main already maps `GITHUB_TOKEN: ${{ secrets.PROTECTION_FINGERPRINT_TOKEN }}`. That secret exists (`GET /actions/secrets` returns `PROTECTION_FINGERPRINT_TOKEN` and `REPO_ADMIN_TOKEN`), and the workflow **succeeds on main**: run `46377870840` at `10caf9276`, conclusion `success`. So the protection-fingerprint red is already closed; `REPO_ADMIN_TOKEN` is not needed there.
3. `required-context-audit` on main still exits 2, but **not** because of the API client. Run `46377871047` at `10caf9276` prints one line per open PR and then `##[error]Process completed with exit code 2`:
   ```
   #1767 STALE head=5bd359b8... mergeable=dirty merge_ref_fresh=None
   #1766 STALE head=64cb9286... mergeable=dirty merge_ref_fresh=None
   #1761 INCOMPLETE head=109ca4c9... mergeable=behind merge_ref_fresh=True
   ...
   #1699 STALE head=1f28dc04... mergeable=dirty merge_ref_fresh=False
   ```
   i.e. the audit now works and is reporting real per-PR conditions. Its exit code is a function of the open PR population, not of a code defect. Nothing in your scope can turn that green while eleven PRs are dirty/behind.

## What is still genuinely missing, and is worth this PR

Only the **diagnostic quality** of API failures. Today, an HTTP 403, a transport error, invalid JSON, or a wrong payload type produces a message with no HTTP status, no endpoint, and no response excerpt — which is exactly the class of message that made the original failure take a log dive to diagnose (`GitHub API returned a non-object payload`, with no status and no body).

So the PR becomes: **add endpoint/status/bounded-body diagnostics to main's `_api_get` family, with offline regression tests. Nothing else.**

## Your decisions, then the files

1. Protection workflow: leave `PROTECTION_FINGERPRINT_TOKEN` exactly as main has it. Do not introduce `REPO_ADMIN_TOKEN`. If you disagree, say so in one sentence and justify with a measured fact; otherwise emit no change for that file.
2. `_api_get` diagnostics design: keep main's `_api_get` / `_api_get_object` / `_api_get_list` shape (other call sites and the offline tests depend on it). Add, inside that shape:
   - HTTPError → `IncompleteError` carrying the endpoint path, `HTTP <code>`, the reason, and a whitespace-collapsed excerpt of `exc.read()` bounded to 200 characters (append `...` when truncated);
   - URLError → `IncompleteError` with the path and `exc.reason`;
   - invalid JSON / UnicodeDecodeError → `IncompleteError` with path, HTTP status, and the bounded body excerpt;
   - non-object / non-list payload → the existing messages must gain the path, the HTTP status, and the bounded body excerpt (the payload itself may be re-serialised, but bound it to 200 characters the same way).
   Use one small helper for the excerpt. No new imports beyond the stdlib ones already imported (`urllib.error` must be imported if it is not).
3. Tests: add to `scripts/ci/test_check_required_context_execution.py` (main's version) three offline tests, patching `check_required_context_execution.urllib.request.urlopen`:
   - array payload through the real `open_pull_requests` path → numbers returned;
   - `HTTPError(403)` → message contains `HTTP 403`, the path, `page=1` and a body excerpt ≤ 203 chars, and contains neither `PASS` nor `ABSENT`;
   - object endpoint given an array → message contains the path, `HTTP 200`, and the excerpt.
   (You may keep main's existing tests untouched; do not delete any.)

## Deliverable format (same as last time)

1. ```diff path=scripts/ci/check_required_context_execution.py — a unified diff **against `origin/main`** (`10caf9276`), correct hunk line numbers for main's file, 3 lines of context.
2. ```diff path=scripts/ci/test_check_required_context_execution.py — unified diff against main's file (append the new methods after the last existing method).
3. ```file path=14-ai-development/work-items/AID-2026-440/manifest.yaml — full replacement, re-scoped:
   - drop `.github/workflows/protection-fingerprint.yml` and `.github/workflows/required-context-audit.yml` from `files_to_change`, `documentation`, `implementation.files_changed`;
   - `scope.decisions` must record: main already fixed the array/dict defect and already wired a working administrator credential (`PROTECTION_FINGERPRINT_TOKEN`, run `46377870840` success), so this work item is reduced to API failure diagnostics;
   - **keep** `prompt_sha256: "PENDING_PIN"`, `prompt_file_blob_sha: "PENDING_PIN"`, `executed_prompt_sha256: "PENDING_PIN"`, `executed_prompt_bytes: 0`;
   - **must** declare a top-level `executed_prompt_snapshot_file: 14-ai-development/work-items/AID-2026-440/prompt-v1.md` line, because the repository ratchet reads the top-level `executed_prompt_sha256` / `executed_prompt_bytes` pins against that key and reports `PATH_MISSING path=<not-declared>` without it (this is a measured failure of the version you delivered, not a style preference);
   - `carrier.pull_request: 1766`.
4. ```file path=14-ai-development/work-items/AID-2026-440/evidence.md — full replacement, same front matter shape, scope corrected to diagnostics-only, and it must state the measured main facts above (with run ids) as evidence of what is already closed.
5. ```file path=14-ai-development/work-items/AID-2026-440/session-evidence.md — full replacement, same shape, same `implementing_ai_session: 6c1f2e4a-9d33-4a71-b0c8-2f5d7a91ee40` line, scope corrected.
6. One replacement `INDEX.md` row line (it is already inserted at line 51 of the table; I will replace that row in place — same column count, same trailing `|`).
7. Complete PR body between `<<<NEW_PR_BODY` / `NEW_PR_BODY>>>`, re-scoped:
   - keep the same field bullets and the same `| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |` table;
   - `## Root cause (measured)` must now say: the two original main-branch reds were closed on main by `e7ecf40dc..10caf9276` (array/dict split into `_api_get_list`/`_api_get_object`; `PROTECTION_FINGERPRINT_TOKEN` wired, run `46377870840` success), **and** that the remaining defect is diagnostic quality, quoting the exact current message `GitHub API returned a non-object payload` as the example of a message that cannot be diagnosed without a log dive;
   - `## What changed` = one row for the checker, one for its tests;
   - keep the fail-closed argument, but drop the credential-wiring claims that no longer apply;
   - `Base and head`: base `main`, base SHA `10caf9276` (full SHA below), head `PENDING_PUSH`;
   - `Verification`: commands only, results `NOT_RECORDED`.

Full SHAs you may need (use them literally):
- `origin/main` = `68ea15d87f83712bf723af41c6efff4aeb6b7d49`. The two files you touch are byte-identical between `10caf9276` and this SHA, so diffing against either is equivalent.
- Base SHA for the PR body: `68ea15d87f83712bf723af41c6efff4aeb6b7d49`.
- The commit that split the API client: `f56c80fe9` ("validate required-context API response types", PR #1757). The commit that wired the administration-scoped token: `0085ca713` ("read the protection fingerprint with an administration-scoped token", PR #1755). Cite both by short SHA and PR number in the root-cause section.

Nothing before item 1, nothing after item 7 except one line stating your decision on item (1) of "Your decisions".
