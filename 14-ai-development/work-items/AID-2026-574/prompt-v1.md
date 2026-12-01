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

# AID-2026-574 executing instruction

Repository: `oahcom/AiMemoryBrainArchitecture`. Crate: `crates/memory-compiler`.

## Governing requirement

`02-domain-model/core-entities.md` §13 — "Scope-filter objects and references before disclosure.
Evidence access may be stricter than Memory access."

## Task

`EvidenceRegistry::attachment_decision` decides attachment eligibility from an Evidence id alone and
returns `Attach` for `Available` evidence without any scope check. Add scope-aware attachment
(`attachment_decision_for_scopes`) that requires every citing scope to be present in the evidence's
scope set by full `ScopeRef` identity, and make the existing scope-blind entry point fail closed for
`Available` evidence instead of returning `Attach`.

## Constraints

- Only `crates/memory-compiler/src/evidence.rs` and its integration test `tests/evidence.rs` change.
- No changes to `memory-domain` (shared by 13 crates) and no new dependencies.
- `Evidence::validate_against` stays the single domain validation authority; empty or invalid scopes fail closed.
- `cargo test -p memory-compiler` and `cargo clippy -p memory-compiler -- -D warnings` must be green.

## Required tests

- `available_evidence_attaches_only_when_all_required_scopes_match`
- `available_evidence_defers_when_any_required_scope_is_missing`
- `unscoped_attachment_decision_defers_available_evidence`
- `empty_required_scopes_are_rejected_for_attachment`

