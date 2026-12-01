---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

Implement the production `brain restore-authoritative` CLI verb for Pillar B (#1874), accepting the authoritative fence, backup, live-store paths, and required D-fence generation and I-permission epoch, and enforcing the authoritative restore gate with fail-closed behavior. Add an executable CLI end-to-end regression test that verifies stale authorization is rejected, valid authorization restores successfully, forgotten user events remain purged, and unrelated user events survive, proving that backup restoration cannot resurrect forgotten data.
