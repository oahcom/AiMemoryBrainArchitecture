---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft proposal; pending formal review and dual-owner approval."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Candidate
    canonical_scope: "BMCP protocol artifact version release and supersession"
    canonical_scope_id: "protocol/version-release-and-supersession"
    canonical_scope_keywords:
      - BMCP
      - version-release
      - supersession
      - canonical-current
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "08-bmcp-protocol/version-release-and-supersession-rule.en.md"
    zh-CN: "08-bmcp-protocol/version-release-and-supersession-rule.md"
---

# BMCP Version Release and Supersession Rules

## 1. Document Status and Scope

**Status: DRAFT — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION.**

This document defines the rules for BMCP schema artifact registration, version ordering, canonical-current declarations, supersession, and archival.

This document is currently a proposal only. It does not constitute an approved protocol rule, establish a canonical baseline, supersede any existing artifact, or authorize any artifact to enter the `SUPERSEDED` or `ARCHIVED` state.

Formal effectiveness requires all of the following:

1. The BMCP Protocol Owner (Owner H) signs and approves the release and supersession rules defined herein.
2. The Architecture Owner signs and approves the canonical-current declaration mechanism.
3. Each specific canonical declaration or supersession decision has a complete signature record satisfying this document.
4. The machine-verifiable policy, schema artifacts, and protocol index are mutually consistent.

A unilateral opinion, filename ordering, version number, Git commit timestamp, or directory ordering cannot substitute for these approvals.

## 2. Version Identity and Ordering

### 2.1 Version Identity

A BMCP schema artifact uses:

`bmcp.<family>-<major>.<minor>.<patch>`

as its logical artifact identifier.

The version consists of three non-negative integers:

- `major`: major version.
- `minor`: minor version.
- `patch`: patch version.

Version comparison MUST use a tuple of three integers:

`(major, minor, patch)`

String lexicographical comparison is prohibited.

For example:

- `1.2.9` is less than `1.2.10`.
- `1.9.0` is less than `1.10.0`.
- `2.0.0` is greater than `1.99.99`.

Version numbers MUST use canonical decimal notation, without leading zeroes, negative values, or missing components.

### 2.2 Filename and Logical Identity

The logical artifact identifier, on-disk filename, and JSON Schema `$id` are three distinct identity fields.

The machine policy MUST register each artifact's:

1. Family.
2. Version.
3. Complete on-disk filename.
4. Complete `$id`.

It MUST NOT assume that a filename necessarily ends in `-<version>.schema.json`.

It MUST NOT assume that all `$id` values use the same domain.

It MUST NOT derive a `$id` suffix from a filename suffix.

Existing artifact filenames and `$id` values are established identity facts. Changes to these fields MUST be handled as separate controlled changes.

### 2.3 Version Registration

Every version family MUST have an explicit registered version set.

The checker MUST verify that:

- No registered version is duplicated.
- Registered versions are strictly ascending by numeric order.
- No patch gap exists within a major/minor patch series.
- Every policy-registered artifact exists on disk.
- Every on-disk artifact is registered in the policy.
- Filenames, logical versions, and `$id` values exactly match their registrations.

Unrecognized filenames, versions, families, or `$id` values MUST cause validation failure.

Unknown artifacts MUST NOT be silently ignored.

## 3. Artifact Status

### 3.1 Default Status

An artifact without a valid approval record MUST have the status:

`CANDIDATE`

`CANDIDATE` is the default status.

It is not equivalent to:

- `CURRENT`
- `CANONICAL`
- `SUPERSEDED`
- `ARCHIVED`

The highest version number, latest publication date, or last filename in sort order does not automatically acquire canonical status.

### 3.2 Canonical Status

Only a canonical declaration signed by both the H Owner and Architecture Owner can establish a canonical current artifact.

A canonical declaration MUST contain at least:

- Declaration record ID.
- Logical artifact identifier.
- Canonical scope.
- Canonical scope ID.
- Signing date.
- Decision basis and evidence references.
- SHA-256 digest of the artifact content.
- Record signature.
- H Owner signing information.
- Architecture Owner signing information.

The two signers MUST have separate signing records and identifiable signing identities, roles, dates, and signature evidence references.

A canonical declaration is invalid if either signer, signing identity, signing date, signature evidence, or decision basis is missing.

### 3.3 Content Digest

The SHA-256 in a canonical declaration MUST be calculated over the original bytes of the on-disk artifact.

The digest MUST cover the complete file, including newline characters and the final byte.

The digest MUST NOT be calculated by reserializing the JSON.

A digest mismatch MUST invalidate the canonical declaration.

### 3.4 Index Consistency

The `canonical current version:` declaration in `protocol-index.md` MUST agree with the machine policy.

When the policy has no valid canonical declaration, the index MUST explicitly state:

`NOT DECLARED`

When the policy contains a valid canonical declaration, the index MUST identify the corresponding logical artifact identifier.

The index MUST NOT infer canonical status from filename ordering, version magnitude, or a proposed baseline.

## 4. Supersession Rules

### 4.1 Exclusive Trigger

Supersession MUST be triggered exclusively by a complete and valid dual-signed decision record.

Version increments, schema changes, directory additions, Git commits, passing tests, or proposed baselines MUST NOT independently trigger supersession.

### 4.2 Required Record Fields

Every supersession record MUST contain:

- `record_id`: unique decision record ID.
- `artifact`: logical identifier of the artifact being superseded.
- `successor`: logical identifier of the successor artifact.
- `signed_on`: signing date.
- `evidence_refs`: decision basis and evidence references.
- `content_summary`: summary of content changes and supersession rationale.
- `superseded_sha256`: SHA-256 of the original superseded artifact file.
- `successor_sha256`: SHA-256 of the original successor artifact file.
- `record_signature`: decision record signature evidence.
- `signers`: independent H Owner and Architecture Owner signing records.

Each signing record MUST include:

- `role`
- `identity`
- `signed_on`
- `signature_ref`

Both signers MUST be present and have valid signing identities.

### 4.3 Version Relationship

The superseded artifact and successor MUST belong to the same version family.

The successor version MUST be strictly greater than the superseded version under numeric version ordering.

The successor artifact MUST exist, and its content digest MUST match the record.

Supersession of a nonexistent artifact is prohibited.

An artifact MUST NOT identify itself as its successor.

A single record MUST NOT establish a circular supersession relationship.

### 4.4 State Transition

Only a valid supersession record can move the superseded artifact into:

`SUPERSEDED`

A successor artifact does not automatically become canonical as a consequence of supersession.

Canonical status MUST independently satisfy the dual-signature approval requirements.

If a record is missing, a digest is inconsistent, or signatures are incomplete, the checker MUST fail closed and MUST NOT change the artifact state.

## 5. Equivalence Protection

The following schema families and related protocol semantics MUST retain explicit equivalence review:

- Recovery Cutoff.
- Recovery Join.
- I Owner Snapshot Attestation.

Semantic relationships between these artifacts MUST NOT be inferred solely from version ordering.

A higher version MUST NOT automatically supersede a lower version.

Supersession involving Recovery Cutoff, Recovery Join, attestation, or associated schemas MUST provide explicit equivalence analysis evidence and confirmation through the required dual-signed approval record.

Supersession MUST be rejected while equivalence requirements remain unresolved.

## 6. Archival Rules

Archival is a decision distinct from supersession.

`ARCHIVED` means that an artifact is no longer maintained as a normal active maintenance object. It does not mean that another version has replaced it.

Archival MUST have:

- An explicitly identified artifact.
- An archival reason.
- An effective date.
- A decision basis.
- An associated authorization record.

An artifact MUST NOT be automatically archived merely because it is no longer the highest version.

Proposed archival MUST NOT be treated as approved archival.

## 7. Machine Policy and Checker

`version-release-policy.yaml` is the machine-verifiable policy registry corresponding to this document.

`check_version_release_policy.py` MUST perform the following checks:

1. Policy structure and required fields.
2. Version syntax and numeric monotonicity.
3. Version-family registration continuity.
4. Bidirectional consistency between policy registrations and on-disk artifacts.
5. Exact filename and `$id` matching.
6. Validity of canonical dual-signature approval.
7. Validity of supersession signatures, evidence, and digests.
8. Consistency of the protocol index canonical declaration.

An unparseable policy, duplicate key, unknown field, missing required field, or unsupported construct MUST cause validation failure.

The checker MUST NOT depend on PyYAML or any other third-party runtime dependency.

A passing check means only that the current registrations and policy constraints are consistent. It does not mean this document has been approved or that any artifact has acquired canonical status.

## 8. Current Baseline Determination

The current state is:

- No canonical-current declaration signed by both the H Owner and Architecture Owner exists.
- `bmcp.coc-jf10-unified-1.2.17` is the highest currently observed version in its family.
- The status of `bmcp.coc-jf10-unified-1.2.17` is `CANDIDATE`.
- `1.2.17` MUST NOT be marked `CANONICAL` or `CURRENT`.
- `1.2.0` through `1.2.16` MUST NOT be marked `SUPERSEDED`.
- The existing artifact identities of `bmcp.applied-ack-1.1.0` and `1.1.1` MUST remain unchanged.
- The existing `$id` domain of `bmcp.applied-delivery-evidence-1.0.0` MUST remain unchanged.
- No valid supersession decision records exist.

The current machine policy MUST express:

`canonical_declaration: null`

`supersession_records: []`

The current protocol index MUST continue to state:

`canonical current version: NOT DECLARED`

These are current baseline facts, not approvals by Owner H or the Architecture Owner.

## 9. Approval and Effectiveness

This document requires separate records of:

1. H Owner approval of the version release, supersession, and signature-record mechanisms.
2. Architecture Owner approval of the canonical-current declaration mechanism and its governance boundaries.

Approvals MUST have traceable signature evidence and dates.

Approval of this document does not automatically approve any schema as canonical.

Approval of this document also does not automatically supersede any existing schema.

Every canonical declaration, supersession, or archival decision MUST be independently recorded according to its respective decision type.

Until the required approvals are completed, this document remains Draft and the machine policy remains in its current no-canonical state.
