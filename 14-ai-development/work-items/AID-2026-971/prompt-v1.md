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

# Executed prompt snapshot

The binding constraints of the request that produced this work item:

- Repository `oahcom/AiMemoryBrainArchitecture`, worktree `D:\code\wt-v3dv2`,
  base `main` at `ca5d965a91`.
- Goal (`#2185`, V3 contract clause 4): CAS/Lease commit boundaries must
  strongly re-verify `PermissionEpoch` + `ForgetFence` + `Revision` inside
  `ActiveWriteTx`.

## Deduplication first

- `git grep -n "revalidat|EpochAdvanced|FenceAdvanced|RevisionMismatch"` over
  `crates/memory-storage-sqlite` and `crates/memory-event-store-sqlite`.
- Read `commit(self)` in `crates/memory-storage-sqlite/src/uow.rs`: it was a
  bare `COMMIT` with no re-validation of any authority dimension.
- Inspect every open pull request for one that edits `uow.rs` or
  `forget_fence.rs`.

## Required behaviour

1. Three reproduction tests, written first, must be red on `main`:
   - inside `ActiveWriteTx`, advance `PermissionEpoch`, then commit -> refuse;
   - inside `ActiveWriteTx`, raise the `ForgetFence` watermark, then commit ->
     refuse;
   - inside `ActiveWriteTx`, move the CAS revision, then commit -> refuse.
   Each refusal must return its own dimension-specific error variant, and the
   transaction's writes must stay invisible, proven with a real
   `SELECT COUNT(*)`, not with the `Result` alone.
2. Minimal implementation: before `COMMIT`, re-read and compare the three
   values inside the same transaction; on any mismatch do not commit, roll back
   explicitly, and return the dimension-specific error. The three dimensions
   must stay distinguishable; one merged `if` is not acceptable.
3. Positive assertion: when all three values still match, the commit succeeds
   and the data is visible with concrete values, not `is_ok()`.
4. Local gates must all exit 0: `cargo test -p memory-storage-sqlite`,
   `cargo test --workspace --no-fail-fast`,
   `cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings`,
   `cargo fmt --all --check`.
5. One pull request, at most 400 changed lines. Do not modify
   `memory-domain`, `memory-authorization`, or the `Cargo.toml` dependency
   graph. Do not rewire the production write sites in this change; list them
   under `Blocking surface`.

## Red lines

No changes to other pull requests or branches, no admin bypass, no force push,
no sleeps and no wait scripts.
