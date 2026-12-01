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
  bilingual_counterpart: {source: null, en: null, zh-CN: null}
---
# Prompt v1: AID-2026-603
Implement the section 3 Delegation rules 5-8 as `validate_delegation_validity(chain, revoked, now, target)` in `crates/memory-authorization/src/delegation_validity.rs`, composing `validate_delegation_chain` (part 1, AID-2026-601) rather than duplicating it, with `delegation_validity_*` unit tests. Track GitHub issue #2010.
