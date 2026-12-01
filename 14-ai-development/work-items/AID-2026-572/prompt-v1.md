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

# AID-2026-572 executing instruction

Repository: `oahcom/AiMemoryBrainArchitecture`. Crate: `crates/memory-authorization`.

## Governing requirement

`09-security-governance/principal-actor-and-authorization-contract.md` §4.1 — decision cache entries
must use all bound dimensions and expire no later than the decision, credential, delegation or policy
validity; §4.2 — a previous ALLOW is not a perpetual capability, leases must be short and revocable.

## Task

Order `memory_authorization::Timestamp` by the instant it denotes, not by its raw string, so that
variable-precision RFC 3339 fractions cannot misorder an expiry boundary.

## Constraints

- Only `crates/memory-authorization/src/lib.rs` may change; `memory-domain` is shared by 13 crates.
- No new dependencies (the crate depends only on `memory-domain` and `serde`).
- No `unsafe`; no panic on input that `Timestamp::new` already rejects.
- Stored timestamp text and the accepted wire syntax stay unchanged.
- `cargo test -p memory-authorization` and `cargo clippy -p memory-authorization -- -D warnings`
  must be green.

## Required tests

- `timestamp_order_compares_fractional_seconds_numerically`
- `timestamp_order_treats_equivalent_fractional_forms_as_equal`
- `authorization_decision_accepts_subsecond_positive_lifetime`
- `capability_expires_at_exact_fractional_boundary`

## Supplied context

The session received, verbatim: `crates/memory-authorization/src/lib.rs` (all 1439 lines, split across
two messages), `crates/memory-authorization/Cargo.toml`, and the `is_rfc3339_utc` / `days_in_month`
helpers from `crates/memory-domain/src/canonical_commit.rs`.
