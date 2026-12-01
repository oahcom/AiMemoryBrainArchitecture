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

Implement the production `brain forget-authoritative` CLI verb and add the executable CLI vertical-slice regression test `e2e_vs_01_cli_forget_authoritative_is_reachable_and_fails_closed_on_regression`, validating successful authoritative forgetting, preservation of unrelated memory, and fail-closed behavior on fence-generation regression. This work delivers Pillar B of `ARCHITECTURE_ROADMAP.md` and tracks GitHub issue #1874.
