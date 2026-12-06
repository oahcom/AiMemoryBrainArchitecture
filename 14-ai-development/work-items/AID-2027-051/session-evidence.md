# AID-2027-051 Session Evidence

Work item: `AID-2027-051` (PR #2850, branch `docs/arch-05-runtime-convergence-1869`).
Recorded: 2026-12-06.

## Executing session

| Field | Value |
| --- | --- |
| Coordinator | OpenCode session (Windows PowerShell, worktree `D:\code\wt-adopt-2850`) |
| Reviewing model (round 1) | ChatGPT session `6b152995-d17c-83ee-b41d-b0de52c3f176` (account `acct3`) |
| Reviewing model (round 2) | ChatGPT session `6b152ceb-4898-83ec-9bc6-591bb6e95740` (account `acct8`) |
| Executed prompt snapshot (round 1) | `14-ai-development/work-items/AID-2027-051/prompt-v1.md` (14715 bytes, sha256 `4f84ac137f436922f019d8d9b6c5b59e018ba39aafecbf036755e9677b9e149c`) |
| Executed prompt snapshot (round 2) | `14-ai-development/work-items/AID-2027-051/prompt-v2.md` (8113 bytes, sha256 `d860ea0861b9943f84d3d5ce9a519edc057a38a77fc5b1b179f5243880754266`) |
| Transport | `chatgpt_send.py --new --timeout 1800`; round 1 `SEND -> 200` in 331s, round 2 `SEND -> 200` in 187s |

### Session identity declarations

implementing_ai_session: 6b152995-d17c-83ee-b41d-b0de52c3f176
implementing_ai_session: 6b152ceb-4898-83ec-9bc6-591bb6e95740

## Repository facts observed at authoring time

- PR #2850 head `ea51b495f7805bc52348b6028a3087319ec9ca98`, base `main` `40afc35eb83761aa0f64dac893198bb064542a49`.
- PR diff: `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` and its `.zh-CN.md` mirror only.
- Failing required checks at that head: `GOV-DOC-002 metadata checks`, `Repository hygiene (hard gate)`, `Session Evidence`, `Test reachability (canary)`.

## Root-cause findings

1. `GOV-DOC-002` (PR-attributable part): both documents declared `decision_status: "Approved"` while `approval_applicability: "Not-Applicable-To-Current-Version"` and the body hash no longer matched `approved_version`. Four further findings (`13-engineering-decisions/architecture-freeze-v3-contract{,.en}.md`, `01-system-architecture/governance/TYPE_OWNERSHIP{,.en}.md`) are byte-identical between base and head and therefore main-carried, not introduced here.
2. `Session Evidence`: PR body carried both `- Related issue(s): #1869` and a `## Related issues` heading; `_extract_field` consumes the heading form first and returns an empty value, so `parse_related_issues` raised `PR description: no parseable Related Issues`.
3. `Repository hygiene`: `PATH_MISSING` for `14-ai-development/work-items/AID-2026-1013/prompt-v1.md`; the manifest is byte-identical at base and head and the base measurement reports `path_missing=2`, so it is main-carried. No prompt file was fabricated.
4. `Test reachability (canary)`: `TypeError: ... local_remote_run() got an unexpected keyword argument 'timeout'` in `scripts/ci/test_release_train_integration.py`; the PR does not touch `scripts/**` and main's latest canary runs pass, so attribution is `UNRESOLVED` and the test code was not modified.

## Changes applied under this work item

- `decision_status: "Approved"` -> `"Under-Review"` in both PR documents; approver, decision date, `approved_version` and `approval_applicability` preserved as historical record.
- Section 1.2 approval-statement contradiction removed in both languages: the current version is `Under-Review`, the 2026-12-02 design-stage approval is scoped to the previous content-hash version, and the `MUST NOT be described as approved` restriction is retained.
- Section 1.1 status summary, the Chinese non-claims item 2 and both Change Log rows were aligned to the same historical/current split.
- PR #2850 body heading `## Related issues` renamed to `## Consolidated tracking context`, leaving the single canonical `- Related issue(s): #1869` declaration; `parse_related_issues` returns `[1869]`.

## Deliberate non-actions

- No approval record was created; no approver, anchor or date was invented.
- No historical prompt was reconstructed for `AID-2026-1013`.
- No test script, baseline or workflow file was modified.
