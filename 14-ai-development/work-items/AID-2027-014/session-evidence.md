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
      last_verified_date: "2026-12-05"
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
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

# AID-2027-014 Session Evidence — Bilingual Reusable Master Prompt Library

## Session role / use case

Translate the reusable AD / AIMB engineering master prompt library into Chinese via ChatGPT (`acct11` & `acct12`), preserve the English counterparts, and land a governed bilingual `Draft`/`Informative` reference set under `14-ai-development/master-prompts/` on `origin/main = 1a23a8f2b1ffeffe2bfe2c891882c3585036c68d`.

implementing_ai_session: 6b13109a-4d84-83ee-8d96-868e305bf12d

## Actual AI input

- Work Item ID: `AID-2027-014`
- Authoring ChatGPT Session A (`00`, `T1`–`T4`): `6b13109a-4d84-83ee-8d96-868e305bf12d` (`acct11`)
- Authoring ChatGPT Session B (`T5`–`T8`, `09`, `10`): `6b1310a4-b738-83ee-aa53-14d75d45a810` (`acct12`)
- Prompt snapshot: `14-ai-development/work-items/AID-2027-014/prompt-v1.md`
- SHA-256: `4d102369b5fa6f21c5a4b58ba25c0f6c403b789a1c37260b2333e475fc8c79f5`
- Bytes: `823`
- Git blob: `0d3d9cb77ec6fc3994d63f601ab4550a3db79a8f`

## AI-visible output

- Generated 13 paired Chinese (`.zh-CN.md`) and English (`.en.md`) Markdown documents (26 files total) under `14-ai-development/master-prompts/`.
- Verified local AIMB bilingual, GOV-DOC-002 metadata, owner-governance traceability, markdown link integrity, work-item manifest schema, and session evidence validators.
