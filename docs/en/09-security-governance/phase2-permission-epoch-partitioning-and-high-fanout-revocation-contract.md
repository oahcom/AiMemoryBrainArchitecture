---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Primary); Owner D/F/G (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-407/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate contract for Issue #3488 (SEC16-05); Owner adjudication and runtime verification pending."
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
    canonical_status: Candidate
    canonical_scope: "phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract"
    canonical_scope_id: "security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract"
    canonical_scope_keywords:
      - "permission-epoch"
      - "partitioning"
      - "high-fanout-revocation"
      - "sec16-05"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md"
---

# Phase 2 Partitioned `PermissionEpoch`, High-Fanout Revocation Propagation, and Split-Brain Quarantine/Rejoin Contract

- Source: [Normative source specification](../../../09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md)
- Source revision: e16931cb7298d116cce03972fb774e2053cf9a11
- Owner: Owner I (Primary, Security/AuthZ); Owner D (Memory Brain); Owner F (Runtime); Owner G (Storage/Context)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3488` (`SEC16-05`); umbrella `#1872`; invariants `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `09-security-governance/principal-actor-and-authorization-contract.md` (L267), `09-security-governance/scope-and-revocation-policy.md` (L245); coordinated with `SEC16-01` (`#3484`) and `SEC13-02` (`#3381`).

## 1. Scope, Baseline Anchors, and Deferred Upstream Consolidation

This companion contract closes the `SEC16-05` normative gaps for Issue `#3488` (pre-policy parent umbrella `#1872`, invariants `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`). It defines `PartitionedPermissionEpochKey` and zero-downgrade Phase 1 to Phase 2 migration, the `HighFanoutRevocationPropagationContract` hybrid push/pull tree with three-tier queue preemption, the four-state `SplitBrainQuarantineAndRejoinFSM` verifier state machine, and the falsifiable red-team gates `GATE-SEC16-05-01` through `GATE-SEC16-05-06`. It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and does not modify runtime code (`rust-impl-out-of-scope`).

To preserve zero file collision with concurrent open PRs, minimal back-link edits to `09-security-governance/principal-actor-and-authorization-contract.md` (L267) and `09-security-governance/scope-and-revocation-policy.md` (L245) are explicitly deferred to Stage 2 mechanical folding.

## 2. `PartitionedPermissionEpochKey` and Zero-Downgrade Migration

1. Every Phase 2 partitioned permission epoch proof MUST bind the deterministic signed tuple `(tenant_partition_id, policy_domain_id, partition_epoch: u64, global_security_floor_epoch: u64, epoch_signature, key_id)`, where `policy_domain_id` MUST be one of `{MEMORY_BRAIN_D, RUNTIME_EXEC_F, STORAGE_CTX_G, AUTH_CONTROL_I}`.
2. `PartitionedPermissionEpochKey` MUST remain strictly orthogonal to Owner D `authoritative_forget_fence_generation` and Owner G `barrier_epoch`; none MAY substitute for another.
3. **Zero-Downgrade Cutover**: Upon cutover from the Phase 1 global scalar maximum `E_p1_max`, every partition MUST initialize `partition_epoch = E_p1_max + 1` and `global_security_floor_epoch = E_p1_max + 1`. Once enabled, any Phase 1 scalar token below `global_security_floor_epoch` MUST fail closed with `DENY_EPOCH_DOWNGRADE`, and any cross-partition replay or tuple mismatch MUST fail closed with `DENY_PARTITION_MISMATCH`.

## 3. `HighFanoutRevocationPropagationContract`

1. **Bounded-Depth Hybrid Push/Pull Topology**: Revocation propagation MUST use a hierarchical tree `Authority -> Regional Relay -> Leaf Verifier` with maximum tree depth `<= 3`. Low-latency signed incremental delivery (RFC 8935 / OpenID CAEP style) MUST be paired with authenticated ACK-bearing pull watermark verification (RFC 8936 style) triggered on epoch gap detection, lease half-life, or reconnect.
2. **Three-Tier Bandwidth Isolation and Preemption**:
   - `EMERGENCY_REVOCATION`: MUST reserve `>= 40%` of propagation channel capacity and strictly preempt lower tiers.
   - `STANDARD_REVOCATION`: MUST enforce per-`tenant_partition_id` token-bucket rate limiting and epoch coalescing so noisy tenants MUST NOT head-of-line block emergency revocations or unrelated partitions.
   - `BACKGROUND_SYNC`: Best-effort reconciliation strictly yielding to emergency and standard queues.
3. **SLA Calibration Honesty (`I-22` `[TO_VALIDATE]`)**: `p99_propagation_ms`, `max_fanout_branching_factor`, and `watermark_lease_ttl_ms` MUST remain explicitly tagged `[TO_VALIDATE]` until bound to reproducible topology benchmarks. Coordinated with `SEC16-01`, every verifier MUST enforce `effective_lease_ttl_ms <= min(decision_lease_ttl_ms, watermark_lease_ttl_ms)`.

## 4. `SplitBrainQuarantineAndRejoinFSM` (Four-State Verifier State Machine)

Every Leaf Verifier and Regional Relay MUST implement the four-state monotonic fail-closed FSM:

`HEALTHY_SYNCED -> RESYNC_GRACE -> QUARANTINED_FAIL_CLOSED -> REJOIN_VERIFIED -> HEALTHY_SYNCED`

| State | Entry Condition | Authorization Behavior | Exit Requirement |
|---|---|---|---|
| `HEALTHY_SYNCED` | Valid heartbeat watermark lease within TTL | Normal evaluation permitted against verified partition epochs. | Transitions to `RESYNC_GRACE` upon missed heartbeat or epoch gap. |
| `RESYNC_GRACE` | Watermark lease past half-life or single missed beat | Authenticated pull resync initiated; local allow bounded strictly by remaining `CLOCK_MONOTONIC` lease. | Returns to `HEALTHY_SYNCED` on valid pull, or transitions to `QUARANTINED_FAIL_CLOSED` at `watermark_lease_ttl_ms + 1 ms`. |
| `QUARANTINED_FAIL_CLOSED` | Heartbeat watermark lease expired, cold start, or crash recovery | MUST purge local `ALLOW` cache immediately and MUST return `DENY_VERIFIER_QUARANTINED` on 100% of local `ALLOW` attempts. | MUST pull a fresh `SignedMonotonicFloorProof` bound to a single-use `rejoin_nonce`; push deltas alone MUST NOT exit quarantine. |
| `REJOIN_VERIFIED` | Valid `SignedMonotonicFloorProof` confirming monotonic `global_security_floor_epoch` and partition epochs | Remains fail-closed to traffic until 1 consecutive clean heartbeat and audit record commit. | Transitions to `HEALTHY_SYNCED` after clean heartbeat + audit commit. |

## 5. Fail-Closed Error Codes and Idempotency (`I-16`)

| Error Code | Trigger Condition | Mandatory Disposition |
|---|---|---|
| `DENY_PARTITION_MISMATCH` | Cross-partition epoch proof replay or mismatched `(tenant_partition_id, policy_domain_id)` | Reject fail-closed; zero cache update. |
| `DENY_EPOCH_DOWNGRADE` | Phase 1 scalar or partition epoch below `global_security_floor_epoch` | Reject fail-closed and emit downgrade security alert. |
| `DENY_VERIFIER_QUARANTINED` | Request evaluated while verifier is in `QUARANTINED_FAIL_CLOSED` or `REJOIN_VERIFIED` | Deny 100% of local `ALLOW` attempts. |
| `ERR_REJOIN_NONCE_INVALID` | Missing, expired, or replayed `rejoin_nonce` on `SignedMonotonicFloorProof` | Hold verifier in `QUARANTINED_FAIL_CLOSED`. |
| `ERR_PROPAGATION_DEPTH_EXCEEDED` | Relay tree depth exceeds 3 hops | Reject relay registration fail-closed. |

Duplicate delivery of an already-applied `(tenant_partition_id, policy_domain_id, partition_epoch)` tuple MUST be strictly idempotent (`I-16`) with zero state regression.

## 6. Falsifiable Red-Team Acceptance Gates

1. **`GATE-SEC16-05-01` (Cross-tenant storm isolation)**: Injecting a high-frequency revocation storm on `(tenant_A, MEMORY_BRAIN_D)` MUST cause zero cache invalidations and zero epoch increments on unrelated `(tenant_B, MEMORY_BRAIN_D)` and `(tenant_A, RUNTIME_EXEC_F)`.
2. **`GATE-SEC16-05-02` (Cross-partition and downgrade blocking)**: Replaying a valid proof across partitions or submitting a Phase 1 scalar below `global_security_floor_epoch` MUST return `DENY_PARTITION_MISMATCH` or `DENY_EPOCH_DOWNGRADE` on 100% of attempts.
3. **`GATE-SEC16-05-03` (Split-brain lease expiry fail-closed)**: Partitioning a verifier beyond `watermark_lease_ttl_ms + 1 ms` MUST force transition to `QUARANTINED_FAIL_CLOSED` with zero local `ALLOW` responses.
4. **`GATE-SEC16-05-04` (Monotonic rejoin and anti-replay)**: Missing `rejoin_nonce`, replaying an old `rejoin_nonce`, or attempting to exit quarantine via push deltas alone MUST keep the verifier in `QUARANTINED_FAIL_CLOSED`; duplicate epoch delivery MUST remain strictly idempotent (`I-16`).
5. **`GATE-SEC16-05-05` (Emergency preemption and backpressure)**: Under saturated `STANDARD_REVOCATION` load, `EMERGENCY_REVOCATION` MUST retain `>= 40%` reserved bandwidth with zero head-of-line blocking by noisy tenants.
6. **`GATE-SEC16-05-06` (`I-23`/`I-24` bilingual parity and `I-22` honesty)**: EN and ZH-CN mirrors MUST maintain 1:1 parity across the four-state FSM, error codes, and `[TO_VALIDATE]` SLA labels.

## 7. Normative External Standards and References

- Google Zanzibar (USENIX ATC 2019): namespace-partitioned ACLs, consistency tokens, and heartbeat watermarks
- IETF RFC 8417 (SET), RFC 8935 (Push-Based SET Delivery), and RFC 8936 (Poll-Based SET Delivery)
- OpenID Shared Signals Framework 1.0 Final and OpenID CAEP 1.0 Final
- Envoy `ext_authz` Filter: `failure_mode_allow: false` fail-closed semantics
- AWS Cedar (`arXiv:2403.04651`) and AuthZed SpiceDB Architecture
