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
# Session evidence: AID-2026-603 (delegation validity rules 5-8, issue #2010)
implementing_ai_session: cae8ce8d-b736-8bb1-8768-ed6468dc620a
session_identity_note: "UUIDv8 derived from the platform session id ses_dceb7a8c3ffeqwMVeYvs6PaTKz"
## Actual AI input
Implement rules 5-8 as `validate_delegation_validity(chain, revoked, now, target)` composing `validate_delegation_chain`, with revocation, expiry/uncertainty, ownership-invariant and break-glass target-binding tests.
## AI-visible output
- `cargo-check --test -p memory-authorization`: 32 passed, 0 failed; `cargo clippy ... -D warnings`: exit 0; `cargo fmt --check`: exit 0.
