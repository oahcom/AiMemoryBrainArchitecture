---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-424/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Records the supplied session identifiers and operator-reported repository/test observations. Exact-Head CI, independent review, merge, and Owner acceptance are not verified here."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-424"
      - "Issue #1521"
      - "Stage-0 work-item identity consistency"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

This document records the two AI sessions associated with AID-2026-424 and Issue #1521. The work concerns consistent identity handling across the claim, manifest-schema, and uniqueness checkers.

It records the supplied task-bearing prompt-file identities, the session identifiers, the changed-file boundary, and the operator-reported test and checker outcomes. It does not claim exact-Head CI, independent review, merge, or Owner acceptance.

## Session identities

### Session 1 — authoring

| Field | Recorded value |
|---|---|
| Role | `authoring` |
| Issue reference | `#1521` |
| Implementing AI session | `6b0b9a72-ce68-83ec-bf2c-f7484a5bc0b8` |
| Prompt inputs represented in snapshot | `122a-claim-id.md`; `122b-4.md` |
| Reply references | `reply-6b0b9a72-143801.md`; `reply-6b0b9a72-145622.md` |
| Snapshot file | `14-ai-development/work-items/AID-2026-424/prompt-v1.md` |
| Snapshot provenance | `NOT_VERIFIED` |
| Session evidence reference status | `RECORDED` |

### Session 2 — co-authoring and supporting implementation work

| Field | Recorded value |
|---|---|
| Role | `co_authoring` |
| Issue references | `#1521` |
| Implementing AI session | `6b0d1ce0-e8c4-83ec-a0f1-a8f3bab53c2d` |
| Prompt input represented in snapshot | `122c-2.md` |
| Reply reference | `reply-6b0d1ce0-145553.md` |
| Associated task segments | `122c`, `122d`, and `123` |
| Snapshot file | `14-ai-development/work-items/AID-2026-424/prompt-v1.md` |
| Snapshot provenance | `NOT_VERIFIED` |
| Session evidence reference status | `RECORDED` |

## Prompt snapshot construction

`prompt-v1.md` is a concatenation of three task-bearing instruction files:

1. `122a-claim-id.md` — 20,910 bytes; SHA-256 `498f7041ed8c4a345c01cfb0d5b71294c3877a99d9768bf8eaac7a6f23944dfb`.
2. `122b-4.md` — 12,479 bytes; SHA-256 `ea966d73b77cd1684b88eb3232bf476d342b96d6e6c843f3acdd058e3fe95dd3`.
3. `122c-2.md` — 14,923 bytes; SHA-256 `b4a8bb25fef6970c5a410bd06fc22dfb59cda2e5186088c54864222f8dc47a91`.

The first three 122b shards were payload-only and are not represented as independent task instructions in the composite snapshot. The snapshot is not described as one original message or one complete platform transcript.

The source-file hashes above identify the three input files. The concatenated `prompt-v1.md` has its own independently calculated SHA-256, byte count, and Git blob SHA. Those final-file values are recorded in the manifest and INDEX after the file is assembled. Provenance remains `NOT_VERIFIED`.

## Changed-file boundary

The reported change set contains exactly these ten paths:

1. `scripts/ci/claim_work_item_id.py`
2. `scripts/ci/test_claim_work_item_id.py`
3. `scripts/ci/check_work_item_manifest_schema.py`
4. `scripts/test_check_work_item_manifest_schema.py`
5. `scripts/ci/check_work_item_uniqueness.py`
6. `scripts/ci/test_work_item_uniqueness.py`
7. `14-ai-development/work-items/AID-2026-424/manifest.yaml`
8. `14-ai-development/work-items/AID-2026-424/prompt-v1.md`
9. `14-ai-development/work-items/AID-2026-424/session-evidence.md`
10. `14-ai-development/work-items/INDEX.md`

No existing work-item manifest migration is included in this change set.

## Local test result

The operator-reported focused pytest command was:

## Actual AI input

The retained task-bearing input artifacts for this work item are listed below. These are source files retained on disk; this section does not claim that `prompt-v1.md` is a verbatim, single-message platform transcript.

### Session 6b0b9a72-ce68-83ec-bf2c-f7484a5bc0b8

implementing_ai_session: 6b0b9a72-ce68-83ec-bf2c-f7484a5bc0b8

This session is associated with the following retained task-bearing input files:

- `122a-claim-id.md`
  - Size: 20,910 bytes
  - SHA-256: `498f7041ed8c4a345c01cfb0d5b71294c3877a99d9768bf8eaac7a6f23944dfb`
  - Retained reply artifact: `reply-6b0b9a72-143801.md`
- `122b-4.md`
  - Size: 12,479 bytes
  - SHA-256: `ea966d73b77cd1684b88eb3232bf476d342b96d6e6c843f3acdd058e3fe95dd3`
  - Retained reply artifact: `reply-6b0b9a72-145622.md`

The first three 122b shards were payload-only and are not represented here as independent task-bearing instructions. The two files listed above are the task-bearing inputs attributed to this session.

### Session 6b0d1ce0-e8c4-83ec-a0f1-a8f3bab53c2d

implementing_ai_session: 6b0d1ce0-e8c4-83ec-a0f1-a8f3bab53c2d

This session is associated with the following retained task-bearing input file:

- `122c-2.md`
  - Size: 14,923 bytes
  - SHA-256: `b4a8bb25fef6970c5a410bd06fc22dfb59cda2e5186088c54864222f8dc47a91`
  - Retained reply artifact: `reply-6b0d1ce0-145553.md`

### Snapshot scope and provenance

`prompt-v1.md` is a composite snapshot assembled from the three task-bearing source files listed above. It is not a single-message transcript. The source-file byte counts and SHA-256 values above identify the individual inputs, not the concatenated snapshot.

The concatenated snapshot's own byte count, SHA-256, and Git blob identifier are separate integrity values and must be taken from the committed `prompt-v1.md`.

Executed-prompt provenance: NOT_VERIFIED. The retained files establish the listed source artifacts and their recorded hashes; they do not establish an independently verified, byte-for-byte platform transcript.

## AI-visible output

NOT_RECORDED

The platform interface messages for these sessions were not retained as an independently archived, verbatim platform transcript. Therefore, the exact AI-visible output as displayed by the platform is NOT_RECORDED.

The following reply files are retained on disk and are identifiable as reply artifacts associated with the respective sessions:

- Session `6b0b9a72-ce68-83ec-bf2c-f7484a5bc0b8`:
  - `reply-6b0b9a72-143801.md`
  - `reply-6b0b9a72-145622.md`
- Session `6b0d1ce0-e8c4-83ec-a0f1-a8f3bab53c2d`:
  - `reply-6b0d1ce0-145553.md`

These retained reply files are available artifacts, but are not represented as a complete archive of every platform-visible message or as proof that the platform UI transcript was preserved. The prompt files and reply files are the retained evidence; no unarchived platform message content is reconstructed or inferred here.
