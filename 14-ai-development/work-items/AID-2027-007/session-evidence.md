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

# AID-2027-007 Session Evidence - Re-pin the DM-14 historical-archive baseline

## Session role / use case

This record documents the AI-assisted authoring and coordinator verification of
work item AID-2027-007: re-pinning the measured `historical-archive` membership
in `00-governance/document-scope-registry.yaml` so that `GOV-DOC-002 metadata
checks` stops failing on `main`, and registering that repair as a governed work
item.

The repository is based on `origin/main` at:

```text
1e65bf10be90943bad25baf724d43ee896d08634
```

## Actual AI input

The executed prompt snapshot is recorded at
`14-ai-development/work-items/AID-2027-007/prompt-v1.md`.

Measured snapshot properties:

- SHA-256: `1da7b0f1211cddefb0b931f979b93d7cf4255f9d2d8743c2216bd18528ff85c4`
- Bytes: `3245`
- Git blob: `d5d25ddf0f8829d8aceaaa0843ab896d71a0911e`

The prompt supplied the base commit, the measured `GOV-DOC-002` error text, the
constraint that no checker logic may change, and the instruction to re-pin only
through the repository's own `--pin` path. The provenance of the prompt snapshot
as an independently authenticated record of model execution is NOT_VERIFIED.

## AI-visible output

The session produced three local-artifact classes, all present in this change:

1. A re-pinned `categorized_scopes.historical-archive.baseline` block in
   `00-governance/document-scope-registry.yaml`, written by
   `scripts/check_document_management.py --list-missing --json --pin HEAD`
   rather than by hand.
2. The three work-item files under
   `14-ai-development/work-items/AID-2027-007/`.
3. One appended row in `14-ai-development/work-items/INDEX.md`.

## Evidence

Red on clean `origin/main` `1e65bf10be`:

```text
$ python -X utf8 scripts/check_document_management.py --list-missing --json --pin 1e65bf10be90943bad25baf724d43ee896d08634
FAIL: 1 error(s)
  DM-14 categorized_scopes 'historical-archive' baseline is stale: 2 document(s) now match \
  (14-ai-development/work-items/AID-2026-967/prompt-v1.md, \
  14-ai-development/work-items/AID-2026-967/session-evidence.md); \
  0 pinned path(s) no longer match (none). Re-pin the membership in this change with `--pin`.
```

After the re-pin, the same command exits `0`, and a second consecutive run
also exits `0` with no `FAIL` line.

Related local gates on the changed tree:

- `check_repository_hygiene.py --base 1e65bf10be --head <head>`: exit 0,
  `directories=413 linked=413` (was `412 linked=412` before this registration).
- `check_traceability.py --index-only`: no error names AID-2027-007.
- `check_manifest_blob_pins.py --commit HEAD --diff-base 1e65bf10be`: exit 0
  for the added manifest and its prompt pin.

## What this change does not repair (measured on the same base)

Two `Repository hygiene (hard gate)` failures are present on
`1e65bf10be90943bad25baf724d43ee896d08634` and are not caused by this change:

- `check_source_revision_pointers.py` reports `BAD=30` (28 `STALE`, 2
  `NON_BLOB_REFERENCE`) across `docs/en/**` and `docs/zh-CN/**` source
  revision pointers.
- `check_traceability.py --index-only` reports one error:
  `T-04 manifest .../AID-2026-1000/manifest.yaml exists on disk but is not
  indexed`, because the INDEX link pattern matches a three-digit AID number and
  `AID-2026-1000` has four digits.

The `Repository hygiene (hard gate)` entry in
`scripts/ci/config/base-health-allowlist.yaml` is therefore not stale on this
base and is deliberately not deleted here: deleting it would turn an exempted
red into an unexempted one.

## Scope boundary

No checker, workflow, ratchet baseline or exemption register is edited. The only
governance register touched is the pin value that the shipped `--pin` path owns.

## Not asserted

Exact-Head CI, independent review, and Owner acceptance are not asserted by this
record.
