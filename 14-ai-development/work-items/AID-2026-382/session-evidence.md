---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-382/manifest.yaml"
        - "14-ai-development/work-items/AID-2026-382/evidence.md"
        - "#1128"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "The repository change and supplied checker measurements are recorded in the evidence artifact. The implementing session identifier and exact prompt transmission provenance must be verified from the actual implementation session."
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
    canonical_scope: "Red-before and green-after execution evidence for AID-2026-382."
    canonical_scope_id: "ai-development/aid-2026-382-evidence"
    canonical_scope_keywords:
      - "AID-2026-382"
      - "session evidence"
      - "executed prompt"
      - "read_version_row"
      - "aggregate metadata"
      - "#1128"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Session evidence — AID-2026-382

## 1. Session identification

| Field | Value |
|---|---|
| Work item | AID-2026-382 |
| Tracking issue | #1128 |
| Implementing AI session | `NOT_RECORDED` |
| Executed prompt provenance | `NOT_VERIFIED` |
| Session reference status | `NOT_RECORDED` |
| Attribution | user-authorized operator (delegated by account owner) |

The implementing session identifier and exact prompt transmission provenance have not been independently established from the actual implementation session.

## 2. Executed prompt snapshot

- File: `14-ai-development/work-items/AID-2026-382/prompt-v1-executed.md`
- Bytes: 4254
- SHA-256: `0bcebaca069bebcfd417c5a919e6301a8c77876d413830501fc468b8b44e0e86`
- Git blob: `eafb4e2641a4772fb2755d42f057614434967162`

## 3. Original prompt artifact

- File: `14-ai-development/work-items/AID-2026-382/prompt-v1.md`
- Bytes: 3426
- SHA-256: `a4d888db2e47c7ac539c18b476ae27b69fc74a4912004a07ba084d44dfd6b771`
- Git blob: `f5807644dce2f922f5548ce279f73359fa2dabed`

## 4. Execution evidence references

- Tracking issue: #1128
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `a30cd767b5a9df0f367cab5706096cba775445ad`
- Implementation file: `crates/memory-storage-sqlite/src/lib.rs`
- Implementation function: `read_version_row`
- Branch: `fix/1128-aggregate-scope-leak`
- Worktree: `D:\code\wt-1128`

The red-before and green-after test measurements are recorded in `evidence.md`.

## 5. Verification limitations

The following distinctions are intentional:

- Test execution results are recorded as supplied execution evidence.
- The implementing AI session identifier remains `NOT_RECORDED`.
- Executed prompt provenance remains `NOT_VERIFIED`.
- Session reference status remains `NOT_RECORDED`.
- No independent review is asserted.
- No Owner acceptance is asserted.
- No CI result or merge is asserted.

---
