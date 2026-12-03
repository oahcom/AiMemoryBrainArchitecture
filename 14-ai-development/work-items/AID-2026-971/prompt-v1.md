You are writing two repository governance files for a code change that is already implemented and tested. Output them verbatim: one YAML manifest and one Markdown evidence file. No commentary before or after; use exactly these delimiters:

=== FILE: manifest.yaml ===
<yaml>
=== FILE: session-evidence.md ===
<markdown>

## Facts (verified, do not invent beyond them)

Repo: oahcom/AiMemoryBrainArchitecture. Base branch: main. Working branch: feat/uow-commit-boundary-verification.
Work item id: AID-2026-971. Class: CODE/ARCH. Risk: R2.
Today: 2026-12-03.

Slice (V3 lane C, LC-09): verify evidence at the ActiveWriteTx commit boundary.

What the code does now:
- `crates/memory-storage-sqlite/src/uow.rs` (net +87):
  - `SqliteUnitOfWork::begin` reads an authority watermark snapshot at transaction open via `fn read_begin_authority_watermarks(connection: &Connection) -> Result<Option<(i64, i64)>, StorageError>`; a database without the `canonical_authority_watermarks` table yields `None` ("no watermark to hold monotonic").
  - `ActiveWriteTx` gains a private field `begin_authority_watermarks: Option<(i64, i64)>`.
  - `ActiveWriteTx::commit` calls `fn validate_commit_evidence(connection, begin_authority_watermarks) -> Result<(), StorageError>` before issuing `COMMIT`. On mismatch it issues `ROLLBACK`, marks the tx committed=true so Drop does not double-rollback, and returns `StorageError::CommitEvidenceMismatch`. If the rollback itself fails it returns `StorageError::TransactionUnavailable`.
  - `validate_commit_evidence` reads the current `canonical_authority_watermarks` row (singleton = 1) and the maxima from the fence table, rejects negative values, and fails closed when the current watermark moved backwards relative to the snapshot taken at begin.
- `crates/memory-storage-sqlite/tests/uow_commit_boundary.rs` (rewritten, net +162/-273 over the whole diff): two tests
  - `consistent_watermark_advance_commits_and_is_visible_to_independent_reader`
  - `watermark_regression_rolls_back_and_same_store_can_commit_again`
- No new dependency. No `#[allow(...)]`. No test deleted to make things pass. No second unit-of-work implementation introduced.

Gate evidence, already executed by the coordinator in this worktree:
- `cargo fmt --all -- --check` -> exit 0
- `cargo test -p memory-storage-sqlite -j 2` -> ok: 104 passed (lib), 6 passed, 10 passed, 16 passed, 1 passed; 0 failed
- `cargo clippy -p memory-storage-sqlite --all-targets -j 2 -- -D warnings` -> exit 0
- (workspace-wide test and manifest-schema gate will be recorded once they run; do not claim them as passed)

Boundaries to state honestly:
- The adjacent OPEN PR #2416 introduces `sqlite_unit_of_work.rs` (a shared UoW infrastructure file). This change does not touch that file, does not create a second UoW, and takes no position on that PR.
- `advance_commit_cursor` / `advance_fence_for_target` still take `&Connection`; converting them to `&mut ActiveWriteTx` is slice B09 and belongs to another lane. Not done here.
- FTS5 / vector local fence authority removal (B22/B23) is out of scope.

## manifest.yaml requirements

Use the same top-level key set and style as this existing manifest, in this order:
work_item_id, title, class, risk, risk_rationale, status, id_status, sponsor, accountable_owner, acceptance_authority, attribution, date, repository, base_branch, base_commit_sha, working_branch, scope (objective, in_scope, out_of_scope), evidence, documentation, session_evidence, implementation, prompt_file, prompt_file_blob_sha, prompt_commit_trace_initial_registration, tracking_issue, review.

Constraints:
- work_item_id: AID-2026-971
- status: DISPATCHED ; id_status: CLAIMED
- sponsor / accountable_owner / acceptance_authority: USER-PRINCIPAL-DELEGATED
- attribution: implementing_ai_session: NOT_RECORDED ; ai_assisted_work: true ; implementing_role: sole-content-authority ; execution_role: user-authorized-mechanical-coordinator
- date: "2026-12-03"
- base_branch: main ; working_branch: feat/uow-commit-boundary-verification
- base_commit_sha: leave as the literal string "TO_BE_FILLED_BY_COORDINATOR" (the coordinator substitutes the real sha)
- prompt_file: "14-ai-development/work-items/AID-2026-971/prompt-v1.md"
- prompt_file_blob_sha: "TO_BE_FILLED_BY_COORDINATOR"
- prompt_commit_trace_initial_registration: true
- tracking_issue: null
- scope.objective: cite V3 lane C slice LC-09 and say the code already implements it; do not cite documents that are not in the repository tree
- scope.in_scope: bullet the three concrete changes (begin snapshot, commit validation with fail-closed rollback, two tests)
- scope.out_of_scope: B09 (`&Connection` signatures), B22/B23 (local fence authority removal), #2416 shared UoW file, any new dependency
- evidence / documentation / session_evidence / implementation / review: use the same shapes the template uses (nested mappings with lists of repository paths and commands); every repository path you name must be one of the paths listed in the Facts section above
- risk_rationale: explain, in prose, that this changes only the commit path of an existing unit of work, fails closed on evidence mismatch, does not change on-disk schema, and that the residual risk is a transaction that now refuses to commit when authority watermarks regress

## session-evidence.md requirements

Markdown, English, with:
1. `# Session evidence — AID-2026-971`
2. A short "What changed" section naming the two symbols and the two tests.
3. A "Commands executed" fenced block with exactly the four commands above and their observed results.
4. A "Not executed" section listing workspace-wide test and the manifest schema gate as pending, with the reason (they run in the final verification pass).
5. A "Boundaries" section repeating the three boundary statements, in prose.
6. No emoji, no claims of merge, no claims of review approval, no invented sha.

Write in plain declarative English. Keep each file under 120 lines.
