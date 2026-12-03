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

API-SNAPSHOT lane, AID-2026-990. The lane was dispatched with a specific defect claim: `public-api-snapshot`
was red on every PR because one type path (`memory_authorization::PermissionEpoch` →
`memory_domain::domain_value_objects::PermissionEpoch`) was left behind in the committed goldens by #2390.

The claim was measured before it was acted on, and it was too narrow. On base `bb8a3b0482` the gate failed
with 16 of 26 goldens stale and 5,696 changed lines across 6 crates: the type-identity moves, plus API that
four already-merged PRs had added or removed without regenerating (`b5f6f02df8` #2390, `0bbf7e031a` #2392,
`5e54d9c9a4` #2406, `5392794bf0` #2372). The lane stopped and reported instead of shipping a 5,696-line
"golden only" PR.

The coordinator then obtained an Owner ruling: proceed as a dedicated re-baseline work item, with a one-PR
exemption from the 400-line cap limited to `scripts/ci/api-snapshot/**`. Before that ruling could be executed,
main moved twice. `dd1f3fdbdc` #2426 (`ci(api): auto-refresh public API goldens when crates change`) shipped the
same 16-file regeneration plus a push-triggered refresh workflow, so the re-baseline this lane had prepared
became redundant. What remained on main `e3385b8823` was a single residual symbol: `054b86f954` #2383 removed
`SqliteMemoryStorage::max_commit_sequence` from source, and both `memory-storage-sqlite` goldens still listed it.

This work item therefore does the smaller thing the ruling still covers: regenerate with the repository's own
`--mode update`, ship the resulting 2 deleted lines, and fix the `## Commands` section that had been truncated
in `scripts/ci/api-snapshot/README.txt` since #2226.

implementing_ai_session: 9router-hermes-subagent (AID-2026-990)

## Actual AI input

`prompt-v1.md` in this directory: the lane brief as dispatched, verbatim.

The prompt's stated rationale: a checker is worthless if its baseline is hand-edited, so drift must be repaired
by the repository's generator; and a regeneration that quietly carries unrelated symbol churn into a
"golden-only" PR is the same failure in a different costume. Both rules pointed at stopping once the measured
diff was 5,696 lines rather than the single line the brief described.

## AI-visible output

- Measured the drift instead of trusting the brief: `--mode check` exit 1 on `bb8a3b0482`, 16/26 files,
  4,480 insertions and 1,216 deletions, of which only two crates were pure path migration.
- Reported it with the per-file and per-symbol breakdown rather than opening a PR that mislabels ~5.7k lines
  of re-baseline as one type move.
- After the Owner ruling, re-based onto current main, found #2426 had already re-baselined 16 of those files,
  and regenerated the remainder with `python -X utf8 scripts/ci/public_api_snapshot.py --mode update`.
- Files: `scripts/ci/api-snapshot/memory-storage-sqlite__default.txt`,
  `scripts/ci/api-snapshot/memory-storage-sqlite__all-features.txt` (one deletion each) and
  `scripts/ci/api-snapshot/README.txt` (Commands section completed).

## Coordinator verification (measured, not asserted)

- Base `e3385b8823`, pre-fix: `--mode check` exit 1, diff exactly 2 lines, both
  `-pub fn memory_storage_sqlite::SqliteMemoryStorage::max_commit_sequence(&self) -> core::result::Result<u64, memory_storage::StorageError>`.
- `--mode update`: exit 0.
- Re-run `--mode check`: exit 0, `Public API snapshots PASS: 13 libraries × 2 feature sets = 26 snapshots.`
- `git status --porcelain -- crates` empty: no `src/` change and no new public symbol.

## Not verified

- Exact-Head CI, independent review and Owner acceptance are not asserted here.
- The 16-file re-baseline described above is #2426's work, not this PR's; this work item claims none of it.
- `cargo test --workspace --no-fail-fast` was not re-run for this PR: no Rust source is touched, and the only
  change is a generated text baseline plus documentation.
