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

# AID-2027-009 Session Evidence — Refresh stale revision pointers and pin the doc self-test count

## Session role / use case

This record documents the AI-assisted authoring and coordinator verification of
work item AID-2027-009: repairing the two data-registration reds that are open
on `origin/main` — the stale bilingual `Source revision` pointers rejected by
`scripts/check_source_revision_pointers.py`, and the `GOV-DOC-002` self-test
aggregate pin that `2f8b785e76` (#2712) left two cases behind.

The session acted as the implementation author and local verifier only. It did
not review its own change, did not accept it, and did not merge anything.

The repository is based on `origin/main` at:

```text
e71f89de11239c79d0e002896a125bc581fbad48
```

## Actual AI input

The executed prompt snapshot is recorded at
`14-ai-development/work-items/AID-2027-009/prompt-v1.md`.

Measured snapshot properties:

- SHA-256: `66f39ba4941ceaac587be8d32d394dba5cfbcebb5b9e2bb0e3f8c42dd9d77a89`
- Bytes: `2515`
- Git blob: `a5ceec7b705a549802927d7f5223253bde473cf4`

The prompt supplied the measured failure lines (`BAD=30` with `STALE=28` and
`NON_BLOB_REFERENCE=2`; `expected 421 … got 423`), the constraint that only the
repository's own pointer contract may be used to re-pin a value, the
constraint that `check_document_management.py` is not touched, and the PR
requirements. The provenance of the prompt snapshot as an independently
authenticated record of model execution is NOT_VERIFIED.

## AI-visible output

- A re-pin of the 28 stale records to the blob each linked source has at HEAD,
  produced with the checker's own contract (`git rev-parse HEAD:<path>`) by a
  one-off script kept outside the repository; the checker has no write mode.
- A repair of the two `NON_BLOB_REFERENCE` records in the bilingual
  `03-memory-brain/memory-brain-overview.md` pair: the live record now carries
  the current blob and a resolvable `Source:` Markdown link, and the retained
  historical blob `b4ed712ac0626ab127cccfd205c50a9013df01fb` moved to a
  `Historical source revision` line that the pointer regex does not read.
- One expectation change in `scripts/test_check_document_management.py`:
  `EXPECTED_AGGREGATE` 421 to 423, matching the two `DM-15b` cases #2712 added.

## Evidence

Before, on clean `origin/main` `e71f89de11`:

```text
POINTERS=52 ACCURATE=2 STALE=28 DEREFERENCED=22 BAD_DEREFERENCE=0 NON_BLOB_REFERENCE=2 BAD=30
exit 1
FAIL: expected 421 executed and skipped cases, got 423 (422 executed, 1 skipped)
exit 1
```

After the change:

```text
POINTERS=54 ACCURATE=32 STALE=0 DEREFERENCED=22 BAD_DEREFERENCE=0 NON_BLOB_REFERENCE=0 BAD=0
exit 0
422/422;1 skipped
exit 0
```

`git show 2f8b785e76` adds exactly two `record()` calls, `DM-15b committed
baseline contains only pin and missing` and `DM-15b arbitrary derived census
counts are not gate inputs`; neither name exists in the parent revision.

## Scope boundary

`scripts/check_source_revision_pointers.py` and
`scripts/check_document_management.py` are unchanged. No baseline file, no
exemption list, and no workflow is edited. The 22 `DEREFERENCED` records are
untouched.

## Not asserted

Exact-Head CI, independent review, and Owner acceptance are not asserted by
this record.
