---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Session identity was not recorded. This file records what is knowable without it."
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
    canonical_scope: "Session record for AID-2026-382."
    canonical_scope_id: "ai-development/aid-2026-382-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-382"
      - "session-evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-382 session evidence

`implementing_ai_session: NOT_RECORDED`.

No session identifier is asserted. The implementing agent was a delegated
sub-agent of an orchestrating session; the orchestrator did not pass a session
id, and inventing one would be a false record.

What is recorded instead:

- Prompt snapshot: `prompt-v1.md`, 5085 bytes, SHA-256
  `f3de73471cd0ac616d418325ab1b18db1c51022c21599ca5843ba621bead9ac2`.
- Executed commands and their verbatim output: `evidence.md` sections 5 and 6.
- The claim that authorises the id:
  `refs/heads/aid-claims/AID-2026-382` at
  `aca8d9991f1a26f744563cfc149bbb3196453cd3`.

`executed_prompt_provenance: USER_AUTHORIZED_DELEGATED_REQUEST` states the
route by which the prompt arrived. It does not claim the transmission was
independently verified.
