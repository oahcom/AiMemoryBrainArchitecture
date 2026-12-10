---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (candidate SEC16-05 contract; Owner adjudication pending; no runtime implementation asserted)"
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
        - "AID-2027-410; candidate only; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Candidate SEC16-05 contract for Issue #3488; Owner approval and implementation verification are pending."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract"
    canonical_scope_id: "security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract"
    canonical_scope_keywords:
      - "authorization"
      - "permission-epoch"
      - "partitioning"
      - "revocation"
      - "phase-2"
      - "sec16-05"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md"
---

- Source: [Normative source specification](../../../09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md)
- Source revision: 08d4e8891544f53b1b6ffeeff8c39481466dab63

# Phase 2 Partitioned PermissionEpoch and High-Fanout Revocation Contract

> **Decision record status:** Candidate architecture contract (`SEC16-05`, Issue `#3488`) targeting `release/2026-12-10`. This document is `Draft`, `Unverified`, `Non-Canonical`, and `Informative` pending Owner adjudication. No Rust implementation or runtime conformance is asserted (`rust-impl-out-of-scope`).

## 1. Scope, Invariants, and Anchors

This contract closes the Phase 2 `CANDIDATE` boundaries for `epoch partitioning` and `consistency SLAs` in `09-security-governance/principal-actor-and-authorization-contract.md` (L267) and high-fanout revocation propagation in `09-security-governance/scope-and-revocation-policy.md` (L245), extending the Phase 1 global scalar `i_permission_epoch` baseline (`dee449a0c`).

- **Track / Owner**: `SEC16-05` — `Owner I` (primary: security, authorization), `Owner D` (Memory Brain), `Owner F` (runtime), `Owner G` (storage/context).
- **Bound Invariants (strictly within `I-01..I-24`)**: `I-13` (Scope and tenant isolation), `I-16` (idempotent propagation and rejoin), `I-20` (forget and revocation override), `I-22` (propagation SLA envelopes marked `TO_VALIDATE`), `I-23` / `I-24` (1:1 bilingual parity).
- **Deduplication Boundary**: Orthogonal to `SEC13-02` (`#3381`), `SEC15-02` (`#3447`), `PG5-04` (`#3478`), and `SEC16-01` (`#3484`).

## 2. PartitionedPermissionEpochKey and Zero-Downgrade Cutover

1. Every Phase 2 epoch claim MUST carry the deterministic tuple:
   `(tenant_partition_id, policy_domain_id in {MEMORY_BRAIN_D, RUNTIME_EXEC_F, STORAGE_CTX_G, AUTH_CONTROL_I}, partition_epoch: u64, global_security_floor_epoch: u64, epoch_signature, key_id)`.
2. `PartitionedPermissionEpochKey` MUST remain strictly orthogonal to `authoritative_forget_fence_generation` (`Owner D`) and `barrier_epoch` (`Owner G`); they MUST NOT be substituted for one another.
3. **Zero-Downgrade Cutover**: Upon cutover from Phase 1 scalar `E_p1_max`, every partition initial epoch and `global_security_floor_epoch` MUST be set to `E_p1_max + 1`. Any scalar token below `global_security_floor_epoch` MUST fail closed with `DENY_EPOCH_DOWNGRADE`, and any cross-partition mismatch MUST fail closed with `DENY_PARTITION_MISMATCH`.

## 3. HighFanoutRevocationPropagationContract

1. Revocation propagation MUST use a 3-tier hierarchical hybrid tree (`Authority -> Regional Relay -> Leaf Verifier`, max tree depth `<= 3`) combining RFC 8935 / CAEP-style signed delta push with RFC 8936-style ACKed pull watermark verification on epoch gaps, half-lease expiry, or reconnect.
2. Bandwidth isolation MUST enforce three priority queues:
   - `EMERGENCY_REVOCATION`: MUST reserve `>= 40%` preemptive bandwidth (`TO_VALIDATE`).
   - `STANDARD_REVOCATION`: MUST apply per-`tenant_partition_id` token-bucket rate limiting and epoch coalescing so noisy tenants MUST NOT block emergency revocations.
   - `BACKGROUND_SYNC`: best-effort reconciliation below `STANDARD_REVOCATION`.
3. Propagation SLA envelopes (`p99_propagation_ms`, `max_fanout_branching_factor`, `watermark_lease_ttl_ms`) MUST remain marked `TO_VALIDATE` (`I-22`). When integrated with `SEC16-01`, `effective_lease_ttl_ms <= min(decision_lease_ttl_ms, watermark_lease_ttl_ms)` MUST hold.

## 4. SplitBrainQuarantineAndRejoinFSM

1. Leaf verifiers MUST implement the four-state FSM: `HEALTHY_SYNCED -> RESYNC_GRACE -> QUARANTINED_FAIL_CLOSED -> REJOIN_VERIFIED -> HEALTHY_SYNCED`.
2. When the heartbeat watermark lease expires or resync grace times out, the verifier MUST transition to `QUARANTINED_FAIL_CLOSED`, flush local `ALLOW` caches, and MUST NOT emit local `ALLOW` decisions (`DENY_VERIFIER_QUARANTINED`).
3. Exiting `QUARANTINED_FAIL_CLOSED` (or recovering from cold start/crash) MUST require an authenticated pull of `SignedMonotonicFloorProof` bound to a single-use `rejoin_nonce` (verifying monotonic `global_security_floor_epoch` and per-partition `partition_epoch`), followed by 1 consecutive clean heartbeat and an audit record in `REJOIN_VERIFIED`.

## 5. Red-Team Acceptance Gates (`GATE-SEC16-05-01`–`06`)

| Gate | Scenario | Mandatory Verification Outcome |
|---|---|---|
| `GATE-SEC16-05-01` | High-rate revocation storm on `(tenant_A, MEMORY_BRAIN_D)` | MUST produce 0 cache invalidations and 0 epoch increments on `(tenant_B, MEMORY_BRAIN_D)` and `(tenant_A, RUNTIME_EXEC_F)` |
| `GATE-SEC16-05-02` | Cross-partition proof replay or Phase 1 token `< global_security_floor_epoch` | MUST return `DENY_PARTITION_MISMATCH` or `DENY_EPOCH_DOWNGRADE` |
| `GATE-SEC16-05-03` | Verifier network partition exceeding `watermark_lease_ttl_ms + 1 ms` | MUST enter `QUARANTINED_FAIL_CLOSED` with 0 local `ALLOW` |
| `GATE-SEC16-05-04` | Missing/reused `rejoin_nonce` or push-only exit attempt | MUST remain `QUARANTINED_FAIL_CLOSED`; duplicate epoch delivery MUST be idempotent (`I-16`) |
| `GATE-SEC16-05-05` | `STANDARD_REVOCATION` saturation under load | `EMERGENCY_REVOCATION` MUST retain `>= 40%` reserved bandwidth without head-of-line blocking |
| `GATE-SEC16-05-06` | `I-23`/`I-24` bilingual parity and `I-22` honesty | EN/ZH mirrors, 4-state FSM, and `TO_VALIDATE` SLA tags MUST match 1:1 |
