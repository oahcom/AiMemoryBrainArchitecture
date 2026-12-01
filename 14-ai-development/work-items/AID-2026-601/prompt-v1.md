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
# Prompt v1: AID-2026-601
Implement delegation rules 1-4 of `09-security-governance/principal-actor-and-authorization-contract.md` as an executable, fail-closed Rust chain core in `crates/memory-authorization/src/delegation.rs` (`DelegationGrant`, `DelegationGrantRef`, `DelegationChain`, `EffectiveDelegation`, `DelegationError`, `validate_delegation_chain`), register it from `lib.rs` without touching existing capability validation, and add `delegation_*` unit tests. Track GitHub issue #1962. Rules 5-8 follow in the stacked part 2.
