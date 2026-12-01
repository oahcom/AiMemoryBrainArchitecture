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
      last_verification_note: "Task snapshot records the authorized scope; prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-710 - SC-04/SC-05 crash-cut and restart-recovery evidence tests

Repository: `oahcom/AiMemoryBrainArchitecture`; base `main` at `d448fd6f657c70e6748870745848e81989e65983`; date 2026-12-01.

## Assignment

Add `crates/brain-cli/tests/sc_durability_commit_recovery.rs` producing reproducible evidence for SC-04 and SC-05 of
`10-storage-consistency/storage-physical-consistency-contract.md`. Tests only: no `src/`
change, no new dependency, no checkpoint PASS claimed. Contract section 9 forbids closing
these checks with tests alone.
