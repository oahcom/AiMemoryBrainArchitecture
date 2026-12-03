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

# AID-2026-968 session evidence

## Session identity

- Role: repair authoring and local verification for the `BLOB-PIN-REPAIR` lane.
- Implementing AI session: `NOT_RECORDED`.
- Prompt snapshot: `14-ai-development/work-items/AID-2026-968/prompt-v1.md`.
- Prompt provenance: `NOT_VERIFIED`. The snapshot is the task text this session received; no
  independent dispatch-time capture exists.
- Session reference status: `NOT_RECORDED` (no parseable session identifier is available).

## Reproduction

The absolute scan on clean `main` reports six `DIGEST_MISMATCH` findings:

| work item | field | declared before | committed blob at HEAD |
|---|---|---|---|
| AID-2026-406 | `prompt.top_level.prompt_file` | `e85ca026` / 3712 bytes | `bd585a93` / 3447 bytes |
| AID-2026-406 | `session_evidence[0].executed_prompt_snapshot_file` (sha256) | `e85ca026` | `bd585a93` |
| AID-2026-406 | `session_evidence[0].executed_prompt_snapshot_file` (bytes) | 3712 | 3447 |
| AID-2026-950 | `prompt.top_level.prompt_file` | `9d73fd20` / 2880 bytes | `af4f735b` / 2615 bytes |
| AID-2026-950 | `session_evidence[0].executed_prompt_snapshot_file` (sha256) | `9d73fd20` | `af4f735b` |
| AID-2026-950 | `session_evidence[0].executed_prompt_snapshot_file` (bytes) | 2880 | 2615 |

## Established history

- `e7dd1b6ecb` (#2388) introduced both manifests with pins that matched the prompt blobs it wrote.
- `a8351a95fb` removed the 265-byte `document_metadata` front matter from both `prompt-v1.md`
  files and left the manifests untouched.

## Verification

- `check_manifest_blob_pins.py --commit HEAD`: `mismatch=0`, exit 0.
- `check_work_item_claims.py`: `CLAIM_VALID`, exit 0.
- `render_work_item_index.py --check`: exit 0.

Exact-Head CI, independent review and Owner acceptance are not asserted by this file.
