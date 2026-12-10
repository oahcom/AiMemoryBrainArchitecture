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
        - "08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md"
        - "08-bmcp-protocol/version-release-policy.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract (PG3-04); runtime conformance and cryptographic verification remain unimplemented."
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
    source: null
    en: "docs/en/08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md"
---

# Protocol Retirement Four-Proof Causal State Machine, LegacyCompatGrant Anti-Sprawl, and Canonical Current Single-Active Slot Isolation Contract

> **Status**: `Draft` / `Unverified` (Pure-Architecture Normative Contract for Issue `#3399` / `PG3-04`)
> **Authority Scope**: Operationalizes the four retirement prerequisites in `08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md` and slot promotion in `08-bmcp-protocol/version-release-policy.yaml`. Decouples cryptographic signing (`PG2-03` / `#3366`) via `verification_envelope_ref`, preserves the 24-invariant ceiling (`I-01..I-24`), and binds **Owner H** (protocol lifecycle & slot registry) with **Owner A** (baseline promotion & gate co-sign).

## 1. Normative Standards Alignment

- **IETF RFC 9745 & RFC 8594**: `Deprecation` signals retirement without mutating runtime semantics; `Sunset` establishes a hard cutoff timestamp.
- **Kubernetes API Deprecation & Graceful Drain**: Separates online serving shutdown from historical storage decoding (`kube-apiserver` readiness degradation prior to admission close).
- **Buf / Protobuf Wire Compatibility**: Deleted field numbers MUST remain permanently `reserved`; wire-breaking reuse is forbidden.
- **TUF & Sigstore**: Monotonic `slot_epoch` prevents rollback attacks; bounded `expires_at_utc` prevents freeze attacks; threshold multi-signature gates promotion.

## 2. Four-Proof Causal Retirement State Machine

State transitions MUST follow strict linear causality with zero state skipping:
`Active -> Deprecated -> Draining -> Quiescent -> WindowClosed -> Superseded`

| Proof Artifact | Mandatory Fields & Causal Predicates | Fail-Closed Rule |
| --- | --- | --- |
| **`AdmissionCloseFence`** | `gateway_ack_ratio == 1.0`; `readiness_probe_degraded_at_utc <= enforced_at_utc`; `enforced_at_utc` recorded across all ingress gateways. | Any gateway unacknowledged (`< 1.0`) or inverted timestamps blocks `Deprecated -> Draining`. |
| **`ZeroInFlightDrainProof`** | Five in-flight watermarks (`short_requests`, `active_sessions`, `active_leases`, `active_watches`, `compat_grant_calls`) MUST all remain continuously `0` throughout a quiescent window (`>= 300s` normal; `>= 60s` emergency). | Any non-zero watermark resets the quiescent timer and blocks `Draining -> Quiescent`. |
| **`CompatibilityWindowClosureProof`** | `closed_at_utc >= sunset_at_utc`; `active_compat_grants_remaining == 0`. | Early closure or lingering grant blocks `Quiescent -> WindowClosed`. |
| **`EquivalenceEvidenceRef`** | `compatibility_tier`; `reserved_slot_audit_passed: true`; `storage_decode_preserved: true`; `verification_envelope_ref` (decoupled `PG2-03` link). While `cryptographic_verification == NOT_IMPLEMENTED`, MUST honestly declare `unsigned_audit_marker: true`. | Missing proof, failed reserved audit, or fabricated signature claim blocks `WindowClosed -> Superseded`. |

## 3. `LegacyCompatGrant` Anti-Sprawl Hard Constraints

- **Exact Allowlists (No Wildcards)**: `caller_identities`, `tenant_ids`, and `allowed_operations` MUST enumerate exact identifiers; wildcard `*` is strictly forbidden.
- **Bounded Non-Renewable Lifetime**: `max_ttl_hours <= 720` (30 days) AND `expires_at_utc <= sunset_at_utc`. `renewable` is permanently `false`; chained re-issuance for the same caller/operation tuple is forbidden.
- **Fail-Closed Expiry & Revocation**: Expiry is evaluated locally on monotonic clocks (Fail-Closed). Revocation propagation SLA is `<= 60s`; exceeding the propagation deadline triggers synchronous Fail-Closed denial.
- **Dual Governance Approval**: Issuance requires 2-of-2 approval from **Owner H + Owner A**.

## 4. `ProtocolSlotRegistry` Single-Active Promotion & Isolated Routing

- **Anti-Rollback & Anti-Freeze**: Every registry update increments a monotonic `slot_epoch` (`uint64`) and carries a `<= 30`-day `expires_at_utc`.
- **Single-Active `CANONICAL_CURRENT` Promotion**: Transitioning `CANONICAL_CURRENT` from `NOT_DECLARED` to `DECLARED_SINGLE_ACTIVE` enforces strictly one active canonical slot whose `validator_authority_id` is strictly disjoint from `PHASE1_BASELINE (1.2.17)`.
- **Strict Isolated Dispatch**: Enforces `single_authority_dispatch: true`, `cross_slot_fallback_allowed: false`, and `implicit_version_negotiation_allowed: false`.
- **Offline Decode Preservation**: Retiring a slot closes online serving admission only and preserves `HISTORICAL_STORAGE_DECODE` for persisted historical records.

## 5. Falsifiable Acceptance Gates (`GATE-BMCP-LIFE-01..06`)

- **`GATE-BMCP-LIFE-01`**: Verify all four proofs exist with strict causal time ordering and `gateway_ack_ratio == 1.0`.
- **`GATE-BMCP-LIFE-02`**: Verify all 5 in-flight watermarks stay at `0` for the full quiescent window (`>= 300s` normal / `>= 60s` emergency).
- **`GATE-BMCP-LIFE-03`**: Verify `closed_at_utc >= sunset_at_utc`, `active_compat_grants_remaining == 0`, `reserved_slot_audit_passed: true`, and `storage_decode_preserved: true`.
- **`GATE-BMCP-LIFE-04`**: Verify `LegacyCompatGrant` rejects `*` wildcards, `TTL > 720h`, renewals/chained re-issuance, and fails closed on expiry or `> 60s` revocation propagation timeout.
- **`GATE-BMCP-LIFE-05`**: Verify `CANONICAL_CURRENT` monotonic `slot_epoch`, single-active disjoint `validator_authority_id`, and zero cross-slot fallback.
- **`GATE-BMCP-LIFE-06`**: Verify honest `unsigned_audit_marker: true` while `cryptographic_verification == NOT_IMPLEMENTED`, EN/zh-CN mirror parity, 24-invariant ceiling preserved, and zero PR file collision.
