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

# Session role / use case

Builder implementation session for AID-2026-811, delivering executable integration tests proving post-forget delivery revocation and restart-persistent stale-replay rejection at the `agent-integration` boundary (`#1871`, `#1874`).

implementing_ai_session: 6b0ed4b9-62b4-83ec-983d-2034dcc0a08f

## Actual AI input

Implement `crates/agent-integration/tests/authoritative_forget_delivery_revocation.rs` covering in-memory stale replay rejection after post-forget recompilation, file-backed restart persistence rejecting pre-forget replay, and fail-closed version-gap rejection.

## AI-visible output

- `cargo test -p agent-integration --test authoritative_forget_delivery_revocation`: 3/3 PASS (0.00s).
- `cargo clippy -p agent-integration --all-targets -- -D warnings`: PASS.
- `cargo fmt --all -- --check`: PASS.
- `verify_claim_carrier.py`: PASS (26 anchors satisfied).
