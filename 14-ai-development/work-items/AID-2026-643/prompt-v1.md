---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Task snapshot records the authorized scope and coordinator-reported measurements. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-643 — Slice-level evidence for SC-12 / SC-13

Repository: `oahcom/AiMemoryBrainArchitecture`
Pull request: #2002
Branch: `fix/aid-2026-569-sc12-sc13-authority-restore-evidence`
Assigned baseline: `main` at `d448fd6f657c70e6748870745848e81989e65983`
Date: 2026-12-01

## Assignment

Add reproducible, deterministic slice-level evidence for SC-12 and SC-13 of
`10-storage-consistency/storage-physical-consistency-contract.md` §8, at the event-store plus
authoritative-projection layer that the existing `forget_fence` and `e2e_vs_01_vertical_slice` tests do
not cover.

- SC-12 `EVIDENCE_REQUIRED`: PASS iff a missing, stale, corrupt or **underscoped** projection blocks the
  affected read/publication and a rebuild uses D authority; FAIL if a local namespace or sequence is
  treated as sufficient.
- SC-13 `EVIDENCE_REQUIRED`: PASS iff restore validates the latest D fence and I permission epoch plus
  the required independent anti-rollback anchor before exposure; FAIL if a pre-fence backup can
  resurrect data.
- §9: passing unit tests MUST NOT close these checks.

## Implementation requirements

1. New file `crates/brain-cli/tests/sc_authority_restore.rs`; no `src/` change.
2. Only workspace dependencies and `std`; no new dependency; deterministic, offline, no sleeps.
3. Tests must use the public `AuthoritativeForgetFence` / `AuthoritativeFenceProjection` /
   `AuthorityRestoreGate` API.
4. Required test names:
   - `sc_12_underscoped_projection_cannot_authorize_read`
   - `sc_13_restore_rejects_backup_taken_before_fence_commit`
   - `sc_13_restore_gate_fails_closed_on_corrupt_fence_store`
5. The file header must state that the tests produce reproducible evidence for SC-12/SC-13 and do not
   establish PASS; no PASS may be claimed anywhere.
6. Clean up every temporary file the tests create, including `-wal` and `-shm`.
7. Rust source is authored verbatim by the ChatGPT session; the coordinator applies it, runs the
   commands and records the measurements.
