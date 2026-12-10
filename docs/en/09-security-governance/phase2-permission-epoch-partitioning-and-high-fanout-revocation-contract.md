---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (Owner I primary; Owner D, Owner F, Owner G co-sign; candidate contract pending Owner ratification)"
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
        - "AID-2027-420; Issue #3488 (SEC16-05); candidate only; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate architecture contract only; Owner approval and implementation verification are pending."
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
      - "permission-epoch"
      - "partitioning"
      - "high-fanout-revocation"
      - "split-brain-quarantine"
      - "SEC16-05"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md"
---

# Phase 2 Partitioned PermissionEpoch, High-Fanout Revocation Propagation, and Split-Brain Quarantine/Rejoin Contract (SEC16-05)

> **Contract status:** Candidate / pending Owner ratification (`Draft`, `Unverified`, `Non-Canonical`, `Informative`). This specification defines the Phase 2 partitioned `PermissionEpoch`, high-fanout revocation propagation, and split-brain quarantine/rejoin architecture for Issue #3488 (`SEC16-05`) under the Pure-Arch boundary. It asserts zero runtime implementation and strictly preserves the canonical invariant set `I-01`–`I-24`.

- Source: [Normative source specification](../../../09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md)
- Source revision: a1cb563017451fc28be7e2516c153337d9cd5519

## 1. Scope, Anchor Alignment, and Deduplication Boundary

This contract closes the Phase 2 candidate items deferred in:

- `09-security-governance/principal-actor-and-authorization-contract.md` (line 267: `epoch partitioning` and `consistency SLAs` marked `CANDIDATE (Phase 2)`)
- `09-security-governance/scope-and-revocation-policy.md` (line 245: high-fanout propagation details marked `CANDIDATE (Phase 2)`)
- Baseline commit `dee449a0c` (`#3259`), which bounded Phase 1 global scalar `i_permission_epoch` resync timeouts and domain-isolated fail-closed behavior without covering partitioning, high-fanout propagation, or split-brain quarantine.

- **Stage 1 (this PR, zero-collision additive-only):** Introduces this standalone specification and its 1:1 `docs/en/` and `docs/zh-CN/` mirrors without modifying existing contested files.
- **Stage 2 (deferred follow-up after overlapping PRs merge):** Minimal pointer back-links in `principal-actor-and-authorization-contract.md` and `scope-and-revocation-policy.md`.
- **Deduplication boundary:** Zero overlap with `SEC13-02` (`#3381` JointEpochVector), `SEC15-02` (`#3447` delegation-chain storm breaker), or `PG5-04` (`#3478` Owner Snapshot key revocation).
- **Bound canonical invariants:** `I-13` (scope/tenant isolation), `I-16` (idempotent propagation & rejoin), `I-20` (forget & revocation coverage), `I-22` (propagation SLAs marked `TO_VALIDATE` until hardware/topology measurements), `I-23` / `I-24` (bilingual parity).

## 2. `PartitionedPermissionEpochKey` and Zero-Downgrade Migration

1. **Deterministic Partitioned Tuple:** Every Phase 2 permission epoch proof MUST bind the signed tuple:
   $$\big(\text{tenant\_partition\_id},\ \text{policy\_domain\_id},\ \text{partition\_epoch}: \text{u64},\ \text{global\_security\_floor\_epoch}: \text{u64},\ \text{epoch\_signature},\ \text{key\_id}\big)$$
   where `policy_domain_id` $\in \{\text{MEMORY\_BRAIN\_D},\ \text{RUNTIME\_EXEC\_F},\ \text{STORAGE\_CTX\_G},\ \text{AUTH\_CONTROL\_I}\}$.
2. **Cross-Layer Epoch Orthogonality:** `PartitionedPermissionEpochKey` remains strictly orthogonal to `authoritative_forget_fence_generation` (Owner D) and `barrier_epoch` (Owner G); neither may substitute for the other.
3. **Zero-Downgrade Cutover from Phase 1:**
   - When migrating from the Phase 1 global scalar maximum $E_{\text{p1\_max}}$, every partition initializes at and sets $\text{global\_security\_floor\_epoch} = E_{\text{p1\_max}} + 1$.
   - Once Phase 2 partitioning is active, any legacy Phase 1 scalar token below `global_security_floor_epoch` MUST fail closed with `DENY_EPOCH_DOWNGRADE`.
   - Any cross-partition replay where `(tenant_partition_id, policy_domain_id)` mismatches the target request MUST fail closed with `DENY_PARTITION_MISMATCH`.

## 3. `HighFanoutRevocationPropagationContract`

1. **Hierarchical Hybrid Push/Pull Tree (Max Depth $\le 3$):**
   - Topology: `Authority -> Regional Relay -> Leaf Verifier` (maximum tree depth $\le 3$).
   - **Push path (RFC 8935 / OpenID CAEP style):** Low-latency signed incremental revocation deltas pushed down the relay tree.
   - **Pull path (RFC 8936 style ACK-bearing watermark poll):** Triggered on detected epoch gap, lease half-life threshold, or reconnect to guarantee bounded staleness even under silent packet loss.
   - Duplicate delivery of the same epoch is strictly idempotent (`I-16`).
2. **Three-Tier Bandwidth Isolation Queues:**
   - **`EMERGENCY_REVOCATION`:** Hard reservation of $\ge 40\%$ link/queue bandwidth with strict preemption over lower tiers.
   - **`STANDARD_REVOCATION`:** Per-`tenant_partition_id` token-bucket rate limiting and epoch coalescing so noisy tenants cannot head-of-line block unrelated tenants or emergency revocations.
   - **`BACKGROUND_RECONCILE`:** Best-effort catch-up traffic strictly subordinate to emergency and standard revocation lanes.
3. **SLA Envelopes (`I-22` `TO_VALIDATE`) and `SEC16-01` Joint Cap:**
   - `p99_propagation_ms`: `TO_VALIDATE` (must be bound to reproducible hardware/topology benchmark before promotion).
   - `max_fanout_branching_factor`: `TO_VALIDATE`.
   - `watermark_lease_ttl_ms`: `TO_VALIDATE`.
   - **Joint Lease Ceiling (`SEC16-01` alignment):** Whenever `SEC16-01` Decision Leases are active, verifiers MUST enforce:
     $$\text{effective\_lease\_ttl\_ms} \le \min(\text{decision\_lease\_ttl\_ms}, \text{watermark\_lease\_ttl\_ms})$$

## 4. `SplitBrainQuarantineAndRejoinFSM` (Four-State Verifier State Machine)

Every verifier executes a strict four-state fail-closed lifecycle:

`HEALTHY_SYNCED -> RESYNC_GRACE -> QUARANTINED_FAIL_CLOSED -> REJOIN_VERIFIED -> HEALTHY_SYNCED`

| State | Entry Condition | Local `ALLOW` Policy | Required Transition |
|---|---|---|---|
| `HEALTHY_SYNCED` | Valid heartbeat watermark lease active (`CLOCK_MONOTONIC`) | Permitted within valid epoch & lease bounds | On missed heartbeat or epoch gap -> `RESYNC_GRACE` |
| `RESYNC_GRACE` | Watermark poll in flight within remaining `watermark_lease_ttl_ms` | Permitted only until `watermark_lease_ttl_ms` expires | On valid watermark ACK -> `HEALTHY_SYNCED`; on lease expiry (`watermark_lease_ttl_ms + 1 ms`) -> `QUARANTINED_FAIL_CLOSED` |
| `QUARANTINED_FAIL_CLOSED` | Watermark lease expired, partition timeout, or cold boot / crash restart | **100% forbidden**; purge local `ALLOW` cache immediately and return `DENY_VERIFIER_QUARANTINED` | Exit strictly forbidden via Push deltas alone; requires authenticated Pull of nonce-bound `SignedMonotonicFloorProof` -> `REJOIN_VERIFIED` |
| `REJOIN_VERIFIED` | Verified `SignedMonotonicFloorProof` bound to fresh single-use `rejoin_nonce` proving non-regressing `global_security_floor_epoch` and per-partition `partition_epoch` | **Still fail-closed** until 1 consecutive clean heartbeat and audit log entry complete | After 1 consecutive clean heartbeat + audit record -> `HEALTHY_SYNCED`; any regression or nonce replay -> `QUARANTINED_FAIL_CLOSED` |

## 5. Falsifiable Red-Team Acceptance Gates (Pure-Arch Specification Level)

- **`GATE-SEC16-05-01` (Cross-Tenant Storm Isolation):** Injecting a high-frequency revocation storm on `(tenant_A, MEMORY_BRAIN_D)` produces 0 cache invalidations and 0 epoch increments on unrelated `(tenant_B, MEMORY_BRAIN_D)` and `(tenant_A, RUNTIME_EXEC_F)`.
- **`GATE-SEC16-05-02` (Cross-Partition Confusion & Downgrade Interception):** Replaying a validly signed proof across partitions or presenting a Phase 1 scalar token below `global_security_floor_epoch` returns `DENY_PARTITION_MISMATCH` / `DENY_EPOCH_DOWNGRADE` 100%.
- **`GATE-SEC16-05-03` (Split-Brain Lease Expiry Fail-Closed):** Partitioning a verifier for `watermark_lease_ttl_ms + 1 ms` forces transition to `QUARANTINED_FAIL_CLOSED` with 0 local `ALLOW` decisions (`DENY_VERIFIER_QUARANTINED`).
- **`GATE-SEC16-05-04` (Monotonic Rejoin & Anti-Replay):** Attempting to exit quarantine without a `rejoin_nonce`-bound `SignedMonotonicFloorProof`, reusing an old `rejoin_nonce`, or relying solely on Push deltas keeps the verifier in `QUARANTINED_FAIL_CLOSED` 100%; duplicate epoch delivery remains strictly idempotent (`I-16`).
- **`GATE-SEC16-05-05` (Emergency Preemption & Backpressure):** Under saturated `STANDARD_REVOCATION` load, `EMERGENCY_REVOCATION` maintains $\ge 40\%$ reserved bandwidth with zero head-of-line blocking by noisy tenants.
- **`GATE-SEC16-05-06` (`I-23`/`I-24` Parity & `I-22` Honesty):** EN/ZH mirrors, four-state FSM, error codes, and `TO_VALIDATE` SLA labels align 100%.

## 6. Primary References

- Google Zanzibar (USENIX ATC 2019): `https://www.usenix.org/system/files/atc19-pang.pdf`
- IETF RFC 8417 (SET): `https://www.rfc-editor.org/info/rfc8417/`, RFC 8935 (Push SET): `https://www.rfc-editor.org/info/rfc8935/`, RFC 8936 (Poll SET): `https://www.rfc-editor.org/info/rfc8936/`
- OpenID Shared Signals Framework 1.0 Final (`https://openid.net/specs/openid-sharedsignals-framework-1_0-final.html`) & OpenID CAEP 1.0 Final (`https://openid.net/specs/openid-caep-1_0-final.html`)
- Envoy `ext_authz` Filter (`failure_mode_allow: false`): `https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_authz_filter`
- AWS Cedar (`https://arxiv.org/abs/2403.04651`) & AuthZed SpiceDB Architecture (`https://authzed.com/blog/spicedb-architecture`)
