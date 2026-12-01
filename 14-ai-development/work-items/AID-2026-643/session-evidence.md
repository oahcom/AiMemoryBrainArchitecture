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
      last_verified_date: "2026-12-01"
      last_verification_note: "Implementation behavior and local test measurements are coordinator-reported. The session identifier is supplied, but original platform-transmitted prompt bytes and prompt provenance are not independently verified."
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

Authoring session for AID-2026-643. The session was asked for slice-level evidence for SC-12 and SC-13
of `10-storage-consistency/storage-physical-consistency-contract.md` §8: an underscoped authoritative
projection must not be treated as sufficient to authorise or suppress a read, and a restore must
validate the latest D fence and I permission epoch plus its gate before exposing data. It received the
exact public API surface of `crates/memory-event-store-sqlite/src/authoritative_fence.rs`, the test
conventions of `crates/memory-event-store-sqlite/tests/forget_fence.rs` and
`crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs`, and the constraint that no `src/` file may
change. It returned the test file verbatim; the coordinator applied it and ran the commands.

implementing_ai_session: 6b0eaa7f-c4f0-83ec-a549-0d8658b9e588

## Actual AI input

Four messages: (1) the task, API surface, file conventions and the three required test names; (2) the
failing assertion from the first cycle (`user:bob` is also a child of `user`, so a parent-prefix
projection cannot be "unrelated") plus the non-claim paragraph required in the file header; (3) a
compaction request after the first file exceeded the PR budget, with the instruction that no
assertion, test name or helper behaviour may change; (4) one clippy lint fix
(`matches!(…, Err(_))` → `is_err()`), nothing else touched.

## AI-visible output

`crates/brain-cli/tests/sc_authority_restore.rs`: one `authorize_read` read-gate model, shared fixture
helpers, and `sc_12_underscoped_projection_cannot_authorize_read`,
`sc_13_restore_rejects_backup_taken_before_fence_commit`,
`sc_13_restore_gate_fails_closed_on_corrupt_fence_store`.

## Coordinator verification (measured, not asserted)

Rebased onto `d448fd6f657c70e6748870745848e81989e65983`; isolated per-worktree target built from this
tree's sources with the WinGet MinGW-w64 gcc (`…\BrechtSanders.WinLibs.POSIX.UCRT_…\mingw64\bin\gcc.exe`;
the `gcc` on PATH is a shim without `cc1.exe`, and the previously shared
`D:\code\AiMemoryBrainArchitecture\target` carried stale rlibs from newer commits, which produced a
false compile error against a changed authoritative-fence API — both abandoned).

- `cargo test -p brain-cli --test sc_authority_restore`: 3 passed; 0 failed; 0 ignored.
- `cargo test --workspace`: exit 0; 70 suites; 861 passed; 0 failed; 0 ignored.
- `cargo fmt --all -- --check`: clean. `cargo clippy -p brain-cli --all-targets -- -D warnings`: no warnings.
- `git grep -n "next_fence_sequence\|next_seq" -- crates/` reproduces the local sequence authorities:
  `crates/memory-storage-sqlite/src/lib.rs:210` (`fn next_fence_sequence`), called at `:1096` and
  `:1192`; `crates/memory-event-store-sqlite/src/forget_fence.rs:72,127,146` (`fence_meta.next_seq`);
  `crates/memory-store/src/lib.rs:248,273,274`.

## Not verified

- The D/I values used by these tests are caller-supplied literals. The tests prove only that a
  caller-supplied projection is compared against a locally held watermark and against the namespace it
  claims. They do not prove that D/I values originate from D/I authority, and `next_fence_sequence()` /
  `forget_fence.next_seq` remain local sequence authorities in `memory-storage-sqlite`.
- SC-12 and SC-13 remain `EVIDENCE_REQUIRED`. This work item does not close them and claims no PASS.
- Exact-Head CI, independent review and Owner acceptance are not asserted here.
