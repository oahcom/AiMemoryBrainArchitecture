---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-04"
      last_verification_note: null
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2027-008 prompt v1 - RT-13 maintenance retry contract registration

Register the RT-13 criterion so it is machine-evaluable, without changing the behaviour under test:

1. Add the `RT13_MAINTENANCE_RETRY_AFTER_READER_RELEASE` marker to
   `t2_retry_scheduler_completes_after_reader_releases_during_backoff` in
   `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs`. Change no assertion.
2. Fill `scripts/ci/rt_contract.json` RT-13: `command` runs exactly that case with
   `--exact --nocapture`, `required_paths` names the crate manifest and the test file,
   `coverage_complete: true`, `unverified_reason: ""`.
3. Keep `scripts/ci/rt_gates.json` RT-13 at `Pending`. This slice registers the criterion and its
   marker; it does not record a gate run and does not claim PASS.
4. Evidence: the exact contract command must exit 0 and print the marker; the whole test file must
   exit 0 with six passing cases; `cargo fmt --all --check` must exit 0.
