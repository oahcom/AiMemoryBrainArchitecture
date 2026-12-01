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

# AID-2026-671 executing instruction

Repository: `oahcom/AiMemoryBrainArchitecture`. Crate: `crates/memory-authorization`.

## Governing requirement

`09-security-governance/principal-actor-and-authorization-contract.md` §10 "Payload claims versus
authentication" (lines 287-289): payload `ActorRef`, `producer_id`, `adapter_id`, tenant, project,
environment and issuer strings are untrusted claims. The receiving boundary MUST compare each claim
with the authenticated transport/session/workload identity. A match does not replace
signature/session verification. A mismatch is rejected and security-audited. Caller-constructed
`ActorRef` is never accepted as proof of identity.

## Task

Add `crates/memory-authorization/src/binding.rs` with an executable contract plus inline tests:

- `PayloadClaims` carries the seven claim dimensions and a list of unrecognised claim fields.
- `compare_claims(context, claims, correlation_id)` compares every dimension with the authenticated
  context and returns `ClaimMismatch` (error + `SecurityAuditEvent`) on any divergence.
- `AuthenticatedContext` has no public constructor; only `VerifiedTransport::attest` mints one, so a
  claim match can never be exchanged for an authenticated context.
- `ActorRef::authenticate()` and `PayloadClaims::authenticate()` always fail with
  `ClaimsAreNotCredentials`.
- Unknown claim fields, absent claims, blank/wildcard values and absent authenticated dimensions all
  fail closed. The audit event records only the decision, the field name and the correlation id.

## Constraints

- Only `crates/memory-authorization/` changes; `lib.rs` gains `mod binding;` and the re-exports.
- Dependencies stay `memory-domain` + `std`; no new crate.
- Code and tests in `crates/` stay within 400 added lines.
- `cargo test`, `cargo clippy --all-targets -- -D warnings` and `cargo fmt --check` must be green.

## Required tests

- `binding_every_dimension_is_compared_and_audited`
- `binding_matching_claims_are_accepted_but_not_credentials`
- `binding_missing_or_wildcard_claim_fails_closed`
- `binding_missing_authenticated_dimension_fails_closed`
- `binding_caller_constructed_actor_ref_is_not_identity`
- `binding_unknown_claim_field_and_blank_correlation_are_rejected`
