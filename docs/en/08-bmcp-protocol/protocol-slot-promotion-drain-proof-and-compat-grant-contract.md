---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Owner H (BMCP Protocol) / Owner A (Architecture Governance)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3399 (PG3-04): protocol retirement 4-proof causal state machine, LegacyCompatGrant anti-sprawl, and Canonical Current single-active slot isolation"
        - "08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror of pure-architecture normative contract (PG3-04); runtime conformance not yet executed."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md"
---

- Source: [Normative source specification](../../../08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md)
- Source revision: 201f00963e633684d5085e69d2d4a7fdcba46f64

# Protocol Retirement Four-Proof Causal State Machine, LegacyCompatGrant Anti-Sprawl, and Canonical Current Single-Active Slot Isolation Contract

## 1. Scope & Standards Alignment

This contract (Issue `#3399` / `PG3-04`) formalizes the four retirement prerequisites from `08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md` and slot promotion in `08-bmcp-protocol/version-release-policy.yaml`. Owned by **Owner H** and co-signed by **Owner A**, it preserves the 24-invariant ceiling (`I-01..I-24`), decouples signing (`PG2-03` / `#3366`) via `verification_envelope_ref`, and aligns with **RFC 9745** (`Deprecation`), **RFC 8594** (`Sunset`), **Kubernetes API Deprecation & Graceful Drain**, **Buf / Protobuf `reserved` rules**, and **TUF / Sigstore** (`slot_epoch`, `expires_at_utc`, threshold multisig).

## 2. Four-Proof Causal State Machine

Strict linear transitions (no skipping): `Active -> Deprecated -> Draining -> Quiescent -> WindowClosed -> Superseded`.

| Proof | Required Fields & Predicates |
| --- | --- |
| `AdmissionCloseFence` | `gateway_ack_ratio == 1.0`; `readiness_probe_degraded_at_utc <= enforced_at_utc`. |
| `ZeroInFlightDrainProof` | Five watermarks (`short_requests`, `active_sessions`, `active_leases`, `active_watches`, `compat_grant_calls`) sustained at `0` for `>= 300s` (normal) or `>= 60s` (emergency). |
| `CompatibilityWindowClosureProof` | `closed_at_utc >= sunset_at_utc`; `active_compat_grants_remaining == 0`. |
| `EquivalenceEvidenceRef` | `compatibility_tier`, `reserved_slot_audit_passed: true`, `storage_decode_preserved: true`, `verification_envelope_ref`, and honest `unsigned_audit_marker: true` while `cryptographic_verification == NOT_IMPLEMENTED`. |

## 3. `LegacyCompatGrant` & `ProtocolSlotRegistry` Constraints

- **No Wildcards & Bounded TTL**: `caller_identities`, `tenant_ids`, `allowed_operations` forbid `*`; `max_ttl_hours <= 720` (30d) and `<= sunset_at_utc`; `renewable: false` with chained re-issuance forbidden; 2-of-2 approval (`Owner H + Owner A`).
- **Fail-Closed Clock & Revocation**: Monotonic-clock local expiry Fail-Closed; revocation propagation SLA `<= 60s` with synchronous Fail-Closed on timeout.
- **Single-Active Slot Isolation**: Monotonic `slot_epoch` + 30d `expires_at_utc`; `CANONICAL_CURRENT` (`NOT_DECLARED -> DECLARED_SINGLE_ACTIVE`) holds one active slot with `validator_authority_id` disjoint from `PHASE1_BASELINE (1.2.17)`; `single_authority_dispatch: true`, `cross_slot_fallback_allowed: false`, `implicit_version_negotiation_allowed: false`; retirement preserves `HISTORICAL_STORAGE_DECODE`.

## 4. Acceptance Gates (`GATE-BMCP-LIFE-01..06`)

- `GATE-BMCP-LIFE-01`: Four-proof completeness, causal time order, `gateway_ack_ratio == 1.0`.
- `GATE-BMCP-LIFE-02`: All 5 in-flight watermarks at `0` for full quiescent duration (`>= 300s` / `>= 60s`).
- `GATE-BMCP-LIFE-03`: `sunset` closure, 0 remaining grants, `reserved` audit & historical decode preserved.
- `GATE-BMCP-LIFE-04`: `LegacyCompatGrant` anti-wildcard, `<= 720h` TTL, non-renewable, 60s revocation Fail-Closed.
- `GATE-BMCP-LIFE-05`: Monotonic `slot_epoch`, single-active disjoint validator, zero cross-slot fallback.
- `GATE-BMCP-LIFE-06`: Honest `unsigned_audit_marker: true`, bilingual parity, 24-invariant ceiling preserved, zero PR collision.
