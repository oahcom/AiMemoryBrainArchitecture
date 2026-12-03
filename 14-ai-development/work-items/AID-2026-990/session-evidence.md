---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

Implementation session for AID-2026-990, V3 Lane C slice LC-09: revalidate the authoritative facts at the
`ActiveWriteTx` commit boundary. The session was given the measured defect that
`crates/memory-storage-sqlite/src/uow.rs` `ActiveWriteTx::commit()` executes a bare
`execute_batch("COMMIT")` with no evidence revalidation, and that `tests/uow_atomicity.rs` only covers
rollback and lock contention. The session produced the commit-boundary revalidation, the dedicated error
variant and an independent integration test file. The coordinator applied each `old`/`new` block
mechanically, ran the gates below and recorded every failure it fed back to the session.

Note: the V3 specification names `crates/memory-storage-sqlite/src/unit_of_work.rs`; the file on `main` is
`crates/memory-storage-sqlite/src/uow.rs`. There is no `unit_of_work.rs` in the tree.

implementing_ai_session: 9router-hermes-subagent (AID-2026-990)

## Actual AI input

`prompt-v1.md` in this directory (delivered in three slices to the same conversation because of the known
long-prompt empty-body defect), plus five follow-up turns carrying measured test output:

1. `p0` manifest authoring.
2. `slice1`/`slice2`/`slice3`: task facts, `uow.rs`, `authority.rs`, `memory-storage/src/lib.rs`
   `StorageError`, `watermark.rs`, `tests/uow_atomicity.rs`.
3. Revision 1: `advance_fence` rejects a zero `d_commit_cursor`, so every fence in the first test draft
   would have panicked before reaching the commit boundary.
4. Revision 2: the cursor-vs-authority comparison rejected 8 pre-existing tests that legitimately write
   explicit fences through `apply_authoritative_forget_fence` with cursors unrelated to the mint singleton.
5. Revision 3: equality between fence maxima and the watermark rejected all 15 `vector_index_contract`
   tests, whose fixture seeds `canonical_authority_watermarks` at `(3, 7)` with an empty fence table.
6. Revision 4: `SUM(...)` over an empty `sqlite_schema` match returns `NULL`, not `0`, so the schema probe
   failed on the schema-less in-memory unit tests.

## AI-visible output

- `crates/memory-storage-sqlite/src/uow.rs`: `validate_commit_evidence()` runs inside the already-open
  `BEGIN IMMEDIATE` transaction and compares two same-source groups. Fence facts and their watermark are
  one group: a missing half of the pair fails closed, and `MAX(d_fence_generation)` /
  `MAX(i_permission_epoch)` may not exceed the persisted watermark. `canonical_commit_authority` is an
  independent optional group: when present it must hold its singleton with a non-negative cursor, and it is
  never compared against explicit fence cursors. `commit()` now runs the revalidation, rolls back and
  returns `StorageError::CommitEvidenceMismatch` on a mismatch, and marks the guard committed so `Drop`
  does not roll back twice.
- `crates/memory-storage/src/lib.rs`: one additive `StorageError::CommitEvidenceMismatch` variant, with the
  session's stated reason that no existing variant means "authority facts and their watermark disagree".
- `crates/memory-storage-sqlite/tests/uow_commit_boundary.rs`: consistent evidence commits and is visible
  to an independent connection; inconsistent evidence returns `CommitEvidenceMismatch`, leaves zero fence
  rows and the old watermark, and the same `SqliteMemoryStorage` can begin and commit again afterwards.

## Coordinator verification (measured, not asserted)

- `cargo test -p memory-storage-sqlite --test uow_commit_boundary`: `2 passed; 0 failed`.
- `cargo test -p memory-storage-sqlite -j 2`: every test binary `ok` (92 lib tests plus 25 integration
  binaries), exit 0.
- `cargo fmt --all -- --check`: exit 0.
- `cargo clippy --workspace --all-targets -j 2 -- -D warnings`: exit 0.
- `cargo test --workspace --no-fail-fast -j 2`: exit 0.
- `python -X utf8 scripts/render_work_item_index.py --write`: `rewrote 14-ai-development/work-items/INDEX.md`.

## Semantic compromise (recorded, not hidden)

The commit boundary now proves one direction only: a visible fence fact may not exceed the watermark that
is supposed to summarise it. A watermark ahead of the visible fence rows is allowed, because the existing
fixtures and the existing explicit-fence path both produce that state, and because a pruned fence history
is legitimate. The boundary does not prove the watermark's provenance, does not relate explicit fence
cursors to the mint singleton, and does not detect gaps below the maximum.

## Not verified

- The claim ref cannot be created before a pull request exists: `claim_work_item_id.py claim` refuses an
  unbound claim because claim refs are immutable. The claim is therefore created after the pull request is
  opened, with `--pull-request`, followed by a `PR_BOUND` event.
- Exact-Head CI, independent review and Owner acceptance are not asserted here.
