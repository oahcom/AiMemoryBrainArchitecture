---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3399"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Issue #3399 PG3-04 protocol slot promotion, four-proof retirement state machine, and LegacyCompatGrant contract; pending ratification."
    usage_status: Active
    modification_status: Pending-Reapproval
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
# Protocol Slot Promotion, Four-Proof Drain, and LegacyCompatGrant Contract

- Source: [Normative source specification](../../../08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md)
- Source revision: 6cb540141eedbc55ae7720234ed788e69b4439e9
- Chinese counterpart: [协议槽位晋升、退役四证排空与 LegacyCompatGrant 防扩散契约](../../zh-CN/08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md)

**Authority & Scope:** Protocol directory governance contract under `08-bmcp-protocol/` tracking Issue #3399 (related: #1873, #3366). **Owner H (BMCP Protocol)** holds primary responsibility for protocol lifecycle and slot contracts; **Owner A (System Architecture)** co-signs baseline promotion and gate verification. This specification **introduces zero parallel lifecycle states**; it projects directly onto `08-bmcp-protocol/version-lifecycle-state-machine.md` and `08-bmcp-protocol/version-release-policy.yaml`, and decouples cryptographic signature verification (`PG2-03` / #3366) via `verification_envelope_ref`. Strictly 24 architecture invariants (`I-01`–`I-24`) apply.

## 1. Authoritative Standards & Audit Closure

This contract closes three normative gaps identified in `historical-schema-retirement-and-validator-governance.md` and `version-release-policy.yaml`:
1. **IETF RFC 9745 (`Deprecation`) & RFC 8594 (`Sunset`):** Deprecation signaling MUST NOT alter runtime wire semantics, and `sunset_at_utc` defines a hard machine-enforceable cutoff timestamp.
2. **Kubernetes API Deprecation & Graceful Drain:** Serving ingress closure MUST be isolated from historical storage decoding (`HISTORICAL_STORAGE_DECODE`), and readiness probes MUST degrade before admission closure enforcement.
3. **Buf / Protobuf Wire Compatibility:** Retired or deleted field numbers and enum tags MUST remain permanently `reserved` in wire schemas.
4. **TUF & Sigstore Anti-Rollback:** Slot registries MUST enforce monotonic `slot_epoch`, bounded `expires_at_utc` against freeze attacks, and threshold multi-owner approval.

## 2. Four-Proof Causal Retirement State Machine

Protocol version retirement MUST follow the strict causal chain `Active -> Deprecated -> Draining -> Quiescent -> WindowClosed -> Superseded`. Implementations MUST NOT skip states or infer retirement from SemVer ordering or wall-clock timestamps alone.

| Transition | Required Proof Artifact | Mandatory Predicate | Fail-Closed Behavior |
|---|---|---|---|
| `Active -> Deprecated` | Joint Deprecation Notice | `Owner H + Owner A` sign-off and `sunset_at_utc` set | Reject transition (`RETIREMENT_UNAPPROVED`) |
| `Deprecated -> Draining` | `AdmissionCloseFence` | `gateway_ack_ratio == 1.0` and `readiness_probe_degraded_at_utc <= enforced_at_utc` | Block drain (`ADMISSION_FENCE_INCOMPLETE`) |
| `Draining -> Quiescent` | `ZeroInFlightDrainProof` | All 5 in-flight watermarks equal `0` continuously over quiet window | Abort quiescence (`INFLIGHT_DRAIN_NONZERO`) |
| `Quiescent -> WindowClosed` | `CompatibilityWindowClosureProof` | `closed_at_utc >= sunset_at_utc` and `active_compat_grants_remaining == 0` | Keep window open (`COMPAT_WINDOW_OPEN`) |
| `WindowClosed -> Superseded` | `EquivalenceEvidenceRef` | `reserved_slot_audit_passed == true` and `storage_decode_preserved == true` | Block supersession (`EQUIVALENCE_UNVERIFIED`) |

1. **`AdmissionCloseFence`:** Implementations MUST record `enforced_at_utc`, `readiness_probe_degraded_at_utc`, and `gateway_ack_ratio`. A transition MUST fail-closed unless `gateway_ack_ratio == 1.0` and `readiness_probe_degraded_at_utc <= enforced_at_utc`.
2. **`ZeroInFlightDrainProof`:** Implementations MUST observe five independent in-flight watermarks—`short_requests`, `active_sessions`, `active_leases`, `active_watches`, and `compat_grant_calls`—all continuously at `0` for `>= 300s` (standard retirement) or `>= 60s` (emergency retirement).
3. **`CompatibilityWindowClosureProof`:** Implementations MUST verify `closed_at_utc >= sunset_at_utc` and `active_compat_grants_remaining == 0` before closing the compatibility window.
4. **`EquivalenceEvidenceRef`:** Each `supersession_records` entry MUST include `compatibility_tier`, `reserved_slot_audit_passed: true`, `storage_decode_preserved: true`, and `verification_envelope_ref`. While `cryptographic_verification == NOT_IMPLEMENTED` in `version-release-policy.yaml`, records MUST honestly declare `unsigned_audit_marker: true` and MUST NOT fabricate cryptographic signatures.

## 3. `LegacyCompatGrant` Hard-Bound Anti-Sprawl Contract

Temporary compatibility exemptions (`LegacyCompatGrant`) MUST NOT become permanent backdoors:
1. **Exact Allowlists:** Every grant MUST specify non-empty `caller_identities`, `tenant_ids`, and `allowed_operations`. Wildcard `*` entries MUST be rejected at admission and validation.
2. **Bounded Non-Renewable TTL:** `max_ttl_hours` MUST be `<= 720` (30 days), and grant expiry MUST NOT exceed `sunset_at_utc`. Grants MUST set `renewable: false` and chained re-issuance MUST be prohibited.
3. **Fail-Closed Enforcement & Revocation SLA:** Local evaluators MUST enforce expiry using a monotonic clock and fail-closed on expiry. Revocation propagation SLA MUST be `<= 60s`; if revocation sync times out, evaluators MUST fail-closed synchronously.
4. **Dual-Owner Approval:** Issuing or revoking a `LegacyCompatGrant` MUST carry `Owner H + Owner A` 2-of-2 approval.

## 4. `ProtocolSlotRegistry` Single-Active Promotion & Isolated Routing

1. **Monotonic Epoch & Freeze Protection:** `ProtocolSlotRegistry` MUST maintain a strictly monotonic `slot_epoch` (`uint64`) and a 30-day `expires_at_utc` bound. Stale or expired registry snapshots MUST fail-closed.
2. **Single-Active `CANONICAL_CURRENT` Promotion:** Promoting `CANONICAL_CURRENT` from `NOT_DECLARED` to `DECLARED_SINGLE_ACTIVE` MUST keep at most one active canonical slot globally, and its `validator_authority_id` MUST be strictly disjoint from `PHASE1_BASELINE` (`1.2.17`).
3. **Strict Isolated Routing:** Runtime dispatchers MUST enforce `single_authority_dispatch: true`, `cross_slot_fallback_allowed: false`, and `implicit_version_negotiation_allowed: false`.
4. **Offline Retirement & Storage Decode:** Retiring a slot MUST close online serving admission while preserving `HISTORICAL_STORAGE_DECODE` for persisted historical records.

## 5. Falsifiable Acceptance Gates (`GATE-BMCP-LIFE-01..06`)

| Gate ID | Verification Target | Pass Condition |
|---|---|---|
| `GATE-BMCP-LIFE-01` | Four-proof causal chain & `AdmissionCloseFence` | No skipped states; `gateway_ack_ratio == 1.0` and `readiness_probe_degraded_at_utc <= enforced_at_utc` |
| `GATE-BMCP-LIFE-02` | `ZeroInFlightDrainProof` | All 5 in-flight watermarks equal `0` for `>= 300s` (normal) or `>= 60s` (emergency) |
| `GATE-BMCP-LIFE-03` | `CompatibilityWindowClosureProof` & `EquivalenceEvidenceRef` | `closed_at_utc >= sunset_at_utc`, `active_compat_grants_remaining == 0`, `reserved_slot_audit_passed == true`, `storage_decode_preserved == true` |
| `GATE-BMCP-LIFE-04` | `LegacyCompatGrant` bounds | Zero `*` wildcards; `max_ttl_hours <= 720`; `renewable == false`; `<= 60s` revocation fail-closed; 2-of-2 approval |
| `GATE-BMCP-LIFE-05` | `ProtocolSlotRegistry` single-active isolation | Monotonic `slot_epoch`; disjoint `validator_authority_id`; `cross_slot_fallback_allowed == false`; `implicit_version_negotiation_allowed == false` |
| `GATE-BMCP-LIFE-06` | Honest audit & pure-arch hygiene | `unsigned_audit_marker: true` when unimplemented; EN/ZH parity; zero `crates/**` or 25th invariant |
