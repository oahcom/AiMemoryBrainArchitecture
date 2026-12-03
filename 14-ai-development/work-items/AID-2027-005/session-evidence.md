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
      last_verified_date: "2026-12-03"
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

# AID-2027-005 Session Evidence — Revert the CachePolicy default to Balanced

## Session role / use case

This record documents the AI-assisted authoring and coordinator verification of
work item AID-2027-005: reverting the `CachePolicy` default that `#2524` changed
from the OD-03-approved `Balanced` to `HighCache`, and restoring the three test
literals that were flipped to match.

The repository is based on `origin/main` at:

```text
daf939ed152b05e2c4a48ec6ea3b9170e1b60bb1
```

## Actual AI input

The executed prompt snapshot is recorded at
`14-ai-development/work-items/AID-2027-005/prompt-v1.md`.

Measured snapshot properties:

- SHA-256: `82582f44a15fd8a0e816367a34705facf790c423503ce0a020ce8829277c3185`
- Bytes: `2883`
- Git blob: `f3fd76c40553dd26afa352321c14e44e9826cf64`

The prompt supplied the current code, the `#2524` diff, and the constraint that
`PRAGMA secure_delete=ON` must not be touched. The revert patch was produced by
a ChatGPT session (`6b113b13-88b0-83ec-b8fe-b07b571bf464`, acct3) and applied
verbatim by the coordinator. The provenance of the prompt snapshot as an
independently authenticated record of model execution is NOT_VERIFIED.

## Evidence

Red on clean `origin/main` `daf939ed15`, an integration test asserting
`CachePolicy::default() == CachePolicy::Balanced` exited `101` and recorded
`CachePolicy::default() == HighCache`.

After applying the revert, the same assertion exited `0` and recorded
`CachePolicy::default() == Balanced`. The temporary integration test file was
then removed; the assertion lives permanently in the restored unit test
`balanced_is_the_default_cache_policy`.

Local gates on the reverted tree:

- `cargo test -p memory-context`: exit 0.
- `cargo test --workspace --no-fail-fast`: exit 0.
- `cargo clippy -p memory-context --all-targets -- -D warnings`: exit 0.
- `cargo fmt --all --check`: exit 0.

## Scope boundary

`crates/memory-storage-sqlite/src/lib.rs` is not modified: the
`PRAGMA secure_delete=ON` half of `#2524` is retained byte-for-byte.

## Not asserted

Exact-Head CI, independent review, and Owner acceptance are not asserted by
this record.