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

One request produced this work item. Its binding constraints, verbatim:

- `#2233` already records `DECIDED` that D is the only Fence/Cursor issuer, and `#2018` only closed
  the compiler-side gap. The storage path still mints its own canonical forget-fence sequence.
- Complete the storage-side migration only: `forget_memory` and `forget_version` must read and return
  the D-issued `authoritative_canonical_fences.d_fence_generation` and must fail closed with
  `StorageError::FenceAuthorityRequired` when no D record exists. No local minting.
- Legacy `canonical_forget_fences` stays readable as a tombstone so a forgotten memory cannot
  reappear, but it is no longer written and its sequence is no longer returned.
- `brain forget` fails closed and points at `brain forget-authoritative`; the legacy
  `ForgetFence::restore_backup` fails closed and points at
  `AuthoritativeForgetFence::restore_backup_with_gate`.
- Do not modify the `#[cfg(test)] FakeStorage` in `crates/memory-store/src/lib.rs`, and keep the
  `fn forget_memory/forget_version(...) -> Result<i64, StorageError>` signatures.
- V-03 (the `commit_log` cursor self-allocation) is deliberately out of scope: the Owner has not
  ruled on it.
- All code and prose must come from the coordinating ChatGPT session; the operator only lands the
  text, runs the commands and reports the failures verbatim.
- Rebase onto the current `origin/main` and resolve conflicts without moving `memory-store` evidence
  types back into `memory-store`.
- Gate: `cargo test --workspace --all-targets --no-fail-fast` 0 failed,
  `cargo fmt --all -- --check` exit 0, `cargo clippy --workspace --all-targets -- -D warnings`
  exit 0, and `python scripts/ci/check_crate_layering.py --mode ratchet` PASS.
