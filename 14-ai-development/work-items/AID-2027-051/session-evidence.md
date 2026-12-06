# AID-2027-051 Session Evidence

Work item: `AID-2027-051` (PR #2850, branch `docs/arch-05-runtime-convergence-1869`).
Recorded: 2026-12-06.

## Session role / use case

AI-assisted authoring of the Memory Runtime (F) Phase 3.8.1-R convergence and its bilingual
mirror: align the frontmatter approval state with the current content, remove the Section 1.2
approval contradiction in both languages, and register this work item with its session
evidence. The session produced document text and work-item records only. It made no
implementation, schema, workflow, script or test change, and it invented no approval record,
approver, anchor or date.

## Session identity

| Field | Value |
| --- | --- |
| Coordinator | OpenCode session (Windows PowerShell, worktree `D:\code\wt-adopt-2850`) |
| Account (round 1) | `acct3` |
| Account (round 2) | `acct8` |
| Transport | `scripts/chatgpt_send.py --new --timeout 1800` |
| Authoring-time PR head | `ea51b495f7805bc52348b6028a3087319ec9ca98` |
| Base | `main` @ `40afc35eb83761aa0f64dac893198bb064542a49` |

implementing_ai_session: 6b152995-d17c-83ee-b41d-b0de52c3f176
implementing_ai_session: 6b152ceb-4898-83ec-9bc6-591bb6e95740

## Actual AI input

Literal delivery records from the orchestration stdout of `chatgpt_send.py`:

```text
SEND prompt-v1.md -> 200 in 331s   conversation 6b152995-d17c-83ee-b41d-b0de52c3f176 (acct3)
SEND prompt-v2.md -> 200 in 187s   conversation 6b152ceb-4898-83ec-9bc6-591bb6e95740 (acct8)
```

Both prompts are stored verbatim in this work item; the manifests pin them by SHA-256 and git
blob, so the recorded input is the exact text the sessions received:

- `prompt-v1.md` - 14715 bytes, sha256 `4f84ac137f436922f019d8d9b6c5b59e018ba39aafecbf036755e9677b9e149c`
- `prompt-v2.md` - 8113 bytes, sha256 `d860ea0861b9943f84d3d5ce9a519edc057a38a77fc5b1b179f5243880754266`

## AI-visible output

- Nine substitution texts for the EN document (`decision_status` to `Under-Review`, Section 1.1
  status summary, Section 1.2 approval scope and historical split, Change Log row).
- The matching ZH mirror edits, including the Chinese non-claims item 2.
- The PR body correction: heading renamed so the single canonical
  `- Related issue(s): #1869` declaration survives, and `- Work Item ID: AID-2027-051` added.
- This work item's `manifest.yaml`, `prompt-v1.md`, `prompt-v2.md`, `session-evidence.md` and
  the `INDEX.md` row.

## Root causes and disposition

1. Both documents declared `decision_status: "Approved"` while
   `approval_applicability: "Not-Applicable-To-Current-Version"` and the body no longer matched
   `approved_version`. Fixed by moving the current status to `Under-Review` and keeping the
   2026-12-02 approval scoped to the previous content hash. No approval record was created.
2. Four further `GOV-DOC-002` findings (`13-engineering-decisions/architecture-freeze-v3-contract{,.en}.md`,
   `01-system-architecture/governance/TYPE_OWNERSHIP{,.en}.md`) are byte-identical between base
   and head, so they are main-carried and out of this work item's boundary.
3. `Repository hygiene`: `PATH_MISSING` for `AID-2026-1013/prompt-v1.md`; the manifest is
   byte-identical at base and head and the base measurement already reports `path_missing=2`.
   Main-carried; no prompt file was fabricated.
4. `Test reachability (canary)`: `TypeError: ... local_remote_run() got an unexpected keyword
   argument 'timeout'` in `scripts/ci/test_release_train_integration.py`. The PR does not touch
   `scripts/**`; attribution stays `UNRESOLVED` and the test code was not modified.

## Deliberate non-actions

- No approval record, approver, anchor or date was invented.
- No historical prompt was reconstructed for `AID-2026-1013`.
- No test script, baseline or workflow file was modified.
