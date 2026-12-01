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
  steward: "Architecture Governance"
---

# AID-2026-605 - SC-01/SC-02/SC-03 atomicity and linearization evidence tests

Repository: `oahcom/AiMemoryBrainArchitecture`
Pull request: #2012
Base branch: `main`

## Authorized scope

Author one new `brain-cli` integration test file,
`crates/brain-cli/tests/sc_atomicity_linearization.rs`, that produces reproducible evidence for
SC-01, SC-02 and SC-03 of `10-storage-consistency/storage-physical-consistency-contract.md`
section 8, and record it in this work item. Test-only: no production source, dependency manifest,
workflow, required context or branch-protection change.

## Required tests

1. `sc_01_write_set_commits_atomically_or_not_at_all` - after one successful commit, every one of
   the six write-set items (immutable payload/version, CAS pointer, Owner cursor reference,
   idempotency result, Owner outbox row, receipt) is observable through the public read API and
   mutually consistent.
2. `sc_02_abort_leaks_no_partial_write_or_success_receipt` - a conflict or abort leaves no visible
   subset and no success receipt; retrying the same commit then exposes all six items.
3. `sc_03_linearization_point_is_durable_commit_not_response` - interrupting before the durable
   commit leaves the commit invisible after reopen, while interrupting after the commit returned
   leaves it visible.

## Binding constraints

- The file header must state verbatim that the file produces evidence and does not establish PASS,
  and that SC-01/SC-02/SC-03 remain DOCUMENTED_ONLY pending Owner acceptance.
- Assertions use only the public `MemoryStorage` API; no new dependency, no raw SQL, no change to
  `src/`.
- Deterministic and repeatable: temporary SQLite files under the system temp directory, cleaned up
  with their `-wal` and `-shm` sidecars; no network, no sleeps, no timing dependence.

## Out of scope

- Declaring SC-01, SC-02 or SC-03 PASS, or claiming Owner acceptance or independent review.
- Creating or moving an `aid-claims` ref outside the coordinator's claim runner.
