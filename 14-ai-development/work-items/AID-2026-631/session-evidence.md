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

# Session evidence — AID-2026-631

Tracking issue: #1989
Branch: `feat/2026-12-01-authz-break-glass`
Implementing session: `ses_dceb50910ffeqRoOKjxGe4p4oq` (AI-assisted work: YES).
The runtime session handle uses the `ses_` prefix, which the session-identity gate
does not parse, so the manifest records `session_reference_status: NOT_RECORDED`
with `implementing_ai_session: NOT_EXPOSED_BY_PLATFORM` rather than an invented id.

## Actual AI input

Implement `crates/memory-authorization/src/break_glass.rs`: make §3.8 break-glass
(a separate, short-lived, reasoned and audited path, not implicit superuser) and
the §4.2 fail-closed rules an executable contract with one unit test per rule.

## AI-visible output

- `cargo test -p memory-authorization`: 29 passed; 0 failed (22 pre-existing + 7 break-glass).
- `cargo clippy -p memory-authorization --all-targets -- -D warnings`: clean.
- `cargo fmt -p memory-authorization --check`: clean.
- Only `crates/memory-authorization/{src/break_glass.rs, src/lib.rs}` changed; no existing
  authorization logic was modified.
