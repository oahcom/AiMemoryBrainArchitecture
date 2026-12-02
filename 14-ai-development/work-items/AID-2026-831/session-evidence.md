---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-831/prompt-v1.md"
        - "14-ai-development/work-items/AID-2026-831/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-831 session evidence

## What was executed

Single worktree `D:\code\_aimb\wt-l0`, branch
`refactor/2026-12-02-l0-types-to-domain`, rebased onto `origin/main`
(`c7779b2a82e94862b0144b18fae1161ddb02fe95`).

1. Committed the pre-existing uncommitted dedup edits as `wip: l0 dedup
   (pre-rebase)` instead of discarding them, then rebased.
2. `memory-domain` keeps the only definitions of `PermissionEpoch`,
   `ForgetFenceCursor`, `CanonicalCommitCursor`, `LifecycleEventCursor` and
   `CanonicalFenceTargetKind`. `memory-authorization`, `memory-runtime`,
   `memory-event-store-sqlite` and `memory-storage-sqlite` now re-export the
   domain types; the second definitions are gone, so the second type identities
   are gone too.
3. `IndexWatermark` now has exactly one definition, in
   `crates/memory-storage/src/watermark.rs`. The runtime and FTS5 copies were
   deleted; the FTS5 adapter maps its i64 columns into the shared struct and
   rejects negative columns as `InvalidSchema` instead of wrapping them.
4. `DerivedIndexWatermark` gained `Option` fields so "unknown" is representable.
   `impl From<IndexWatermark> for DerivedIndexWatermark` in
   `crates/memory-runtime/src/verified_read.rs` is the only conversion in the
   workspace; `rt_07_watermark_conversion.rs` re-derives that count from the
   source tree on every run.
5. `scripts/ci/rt_gates.json`: only RT-05 and RT-07 `planned_test_path` changed.
6. `scripts/ci/crate_layers.json`: one registered self dev edge
   (`memory-runtime -> memory-runtime`) so the integration tests can reach the
   `test-fixtures` evidence issuers, mirroring the existing
   `memory-compiler -> memory-compiler` entry. The rebase also surfaced that
   `origin/main` had dropped the normal `memory-runtime -> memory-storage` edge;
   it is restored here (L4 -> L1, the allowed direction) and registered in the
   same baseline, because `memory-storage` is the single `IndexWatermark` owner.
   `memory-domain` still declares `serde` only.

## Commands and outcomes

| command | outcome |
| --- | --- |
| `cargo test -p memory-domain` | ok, incl. 6 `rt_05_cursor_epoch_isolation` tests |
| `cargo test -p memory-runtime` | ok, incl. 5 replay and 6 conversion tests |
| `cargo test -p memory-storage` | ok |
| `cargo test -p memory-storage-sqlite` | ok |
| `cargo build --workspace` | ok |
| `cargo clippy --workspace --all-targets -- -D warnings` | ok |
| `cargo fmt --all -- --check` | ok |
| `python -X utf8 scripts/ci/check_crate_layering.py` | `RESULT: PASS`, dev edges 14 = 14 |
| `python -X utf8 scripts/ci/check_rt_gates.py` | `RT gate registry validation: PASS` |

## Notes on the negative tests

`crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs` does not assert
"does not compile" in a comment. It stages the workspace rlibs into one search
path and invokes `rustc` on each snippet; a snippet that compiles fails the
test. A positive control snippet must compile and a deliberately broken one must
not, so a mis-staged toolchain cannot turn the suite green.

## Deferred

`claim_work_item.py --id AID-2026-831 --pull-request <PR>` was not run: the
GitHub REST core quota was 0/5000 (`reset` ~`2026-12-02T13:35:25Z`). The claim
ref is the first thing to create after the reset, together with the pull
request itself. `git push` of the branch is unaffected.
