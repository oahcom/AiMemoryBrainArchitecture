---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-1225/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Prompt snapshot for Issue #3880 (AID-2027-1225)."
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
    canonical_scope: "Executed prompt snapshot for Issue #3880 (AID-2027-1225)."
    canonical_scope_id: "ai-development/aid-2027-1225-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-3880"
      - "aid-2027-1225"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Executed Prompt Snapshot — AID-2027-1225 (Issue #3880)

Complete the pure-architecture post-merge wiring and bilingual navigation closure for Issue `#3880` (replacing `#3149`) on `origin/release/2026-12-12`:
1. Wire `09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md` (and its `docs/en/` and `docs/zh-CN/` mirrors) into `09-security-governance/README.md` (+ mirrors) and `09-security-governance/threat-model-and-adversarial-test-plan.md` (+ mirrors, `ADV-14`).
2. Record `#3880` replacement traceability and update bilingual `Source revision` / `源版本` blob pointers.
3. Register unique Work Item `AID-2027-1225`, verify all repository gates (`GOV-DOC-001/002`, pure-arch boundary, manifest schema, uniqueness, `<1000` lines, `<= 28,672 B`), and open a compliant PR targeting `release/2026-12-12`.
