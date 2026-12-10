---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Primary, Security/Auth/Isolation); Owner D/F/G (Cross-Domain Co-Review)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate architecture contract for Issue #3771 (SEC20-04); Owner adjudication and runtime verification pending (Root blob 40a70efe3cf0844fea3b26820e35efee73182959)."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archived_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "phase1-policy-domain-permission-epoch-monotonicity-contract"
    canonical_scope_id: "security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract"
    canonical_scope_keywords:
      - "sec20-04"
      - "permission-epoch"
      - "monotonic-ledger"
      - "exact-match-verifier"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md"
---

# Phase 1 Policy-Domain Permission Epoch Monotonic Ledger and Strict Exact-Match Verifier Contract

- Source: [Normative source specification](../../../09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md)
- Source revision: 40a70efe3cf0844fea3b26820e35efee73182959
- Owner: Owner I (Primary, Security/Auth/Isolation); Owner D/F/G (Cross-Domain Co-Review)
- Status: **CANDIDATE (Architecture Contract)** — Closes Issue `#3771` (`SEC20-04`); invariants `I-13`, `I-16`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `09-security-governance/threat-model-and-adversarial-test-plan.md` (`TM-07` / `DG-OPEN-01`, `ADV-10`), `09-security-governance/forget-anti-rollback-recovery-addendum.md`.

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This pure-architecture contract closes the `SEC20-04` normative gaps for Issue `#3771` on baseline `origin/release/2026-12-11` (invariants `I-13`, `I-16`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`), introduces zero new invariant IDs, makes zero runtime code changes (`crates/**` out of scope), and backlinks `TM-07` (`DG-OPEN-01`) and `ADV-10` in `09-security-governance/threat-model-and-adversarial-test-plan.md`.

- **Non-overlap boundary**: Does not duplicate `SEC16-05` (Phase 2 partitioned epoch propagation and high-fanout split-brain quarantine) or Phase 2 per-`(ActorRef, ScopeRef)` epoch partitioning. Focuses exclusively on Phase 1 per-`policy_domain_id` monotonic CAS epoch ledger persistence, linearizable strict exact-match verification (`proof_epoch == authoritative_current_epoch`), independent anti-rollback recovery anchoring, and cross-domain counter isolation.

### 1.1 Exact Baseline Gap Anchors

- `09-security-governance/threat-model-and-adversarial-test-plan.md` (L43 `TM-07` / `DG-OPEN-01`, L80 `ADV-10` `NOT RUN`, L90 `OPEN` blocking `MO-2`).
- Unfrozen normative gaps closed by this specification: (1) persistent CAS monotonic increment, deployment-scoped durability/linearizability, and independent-anchor anti-rollback ledger; (2) verifier strict exact-match and future-epoch/regression/unreachable fail-closed denial semantics; (3) cross-policy-domain isolation boundaries preventing false denials.

## 2. Production Failure Modes Prevented

1. **FM-01 (Non-atomic increment losing revocation updates)**: Concurrent revocations overwrite, lose, or skip epochs without atomic `expected -> expected + 1` CAS (violates `I-13`/`I-16`).
2. **FM-02 (Stale or positive-cached epoch accepting revoked credentials)**: Verifier accepts `proof_epoch < authoritative_current_epoch`, serves cached positive epoch checks after revocation (cf. CVE-2026-120772, CVE-2026-79624), or reads a non-linearizable lagging replica still reporting `e` after leader committed `e + 1`.
3. **FM-03 (Permissive `>=` comparison accepting forged future epochs)**: Verifier accepts `proof_epoch > authoritative_current_epoch` instead of rejecting with `DENY_FUTURE_EPOCH`.
4. **FM-04 (Replica rollback or whole-store snapshot restore lowering authoritative epoch)**: Stale replica, WAL truncation, or restoring the entire ledger from an older internally consistent snapshot lowers the authoritative epoch below an independently persisted high-water mark without triggering `DENY_EPOCH_REGRESSION`.
5. **FM-05 (Global unpartitioned epoch counter causing cross-domain false denials)**: High-frequency revocation in `domain_A` invalidates or serializes valid credentials in unrelated `domain_B`.

## 3. Normative Field-Level Contracts

### 3.1 `PolicyDomainEpochLedgerRecordV1`

Monotonic advancement MUST occur solely via atomic compare-and-swap (CAS) `expected -> expected + 1` (step size strictly `1`; skipping or decrementing MUST NOT occur).

| Field | Type | Normative Requirement | Fail-Closed Rejection |
|---|---|---|---|
| `schema_version` | `string` | Immutable literal `"policy_domain_epoch_ledger_record.v1"` | Unknown or missing -> `DENY_EPOCH_STORE_UNAVAILABLE` |
| `policy_domain_id` | `string` | Non-empty canonical policy-domain identifier | Empty or malformed -> `ERR_SEC20_04_INVALID_POLICY_DOMAIN` |
| `current_epoch` | `u64` | Strictly monotonic integer (`0` genesis, `>= 1` active); CAS step strictly `+1` | Step `!= 1` or decrement -> `ERR_SEC20_04_CAS_STEP_VIOLATION` |
| `high_water_mark_epoch` | `u64` | Durable monotonic floor; MUST satisfy `high_water_mark_epoch >= current_epoch` | Observed epoch `< high_water_mark_epoch` -> `DENY_EPOCH_REGRESSION` |
| `previous_epoch_digest` | `string` | 64-hex SHA-256 of preceding record's RFC 8785 JCS bytes (`0`x64 at genesis `0`) | Hash-chain break on recovery/replay -> `DENY_EPOCH_REGRESSION` |
| `record_digest` | `string` | 64-hex SHA-256 of this record's RFC 8785 JCS bytes (excluding `record_digest`) | Digest mismatch or corruption -> `DENY_EPOCH_STORE_UNAVAILABLE` |
| `durability_mode` | `enum` | `WAL_FSYNC` (single-node profile ONLY) or `QUORUM_COMMIT` (replicated profile); in-memory-only writes MUST NOT be exposed | Unconfirmed durability or `WAL_FSYNC` in replicated cluster -> `DENY_EPOCH_STORE_UNAVAILABLE` |
| `durability_commit_seq` | `u64` | Strictly monotonic durable commit sequence / Raft term-index | Missing or regressed commit sequence -> `DENY_EPOCH_REGRESSION` |
| `committed_at_utc` | `string` | RFC 3339 UTC timestamp for audit only; MUST NOT replace `current_epoch` ordering | Missing or invalid UTC format -> `DENY_EPOCH_STORE_UNAVAILABLE` |
| `change_id` | `string` | Non-empty caller idempotency token (`I-16`) | Stale `expected` conflict -> `ERR_SEC20_04_CAS_CONFLICT`; payload mismatch -> `ERR_SEC20_04_IDEMPOTENCY_PAYLOAD_MISMATCH` |
| `revocation_reason_code` | `string` | Non-empty canonical audit reason code for epoch advancement | Missing reason code -> `ERR_SEC20_04_CAS_STEP_VIOLATION` |

- **Deployment-scoped durability, linearizability, and atomic anchor-visibility protocol**:
  - `WAL_FSYNC` is permitted ONLY in an explicit single-node local deployment profile where all verifiers read the same single authoritative store instance; `expected + 1` MUST NOT become visible to any reader or verifier until `WAL_FSYNC` durability confirmation completes.
  - Any replicated or multi-node deployment MUST use `QUORUM_COMMIT` for writes and MUST serve verifier reads via linearizable quorum read (e.g., Raft `ReadIndex` / quorum lease verification); serving verifier reads from unverified or eventually consistent followers MUST NOT occur.
  - In any replicated or multi-node deployment, advancing from `expected` to `expected + 1` MUST enforce a **fail-closed coupled commit-and-visibility boundary**: (1) durably stage `(policy_domain_id, expected + 1, change_id, revocation_reason_code)` in the primary ledger via `QUORUM_COMMIT` while keeping `expected + 1` unexposed to readers and verifiers; (2) durably advance the failure-domain-isolated `independent_hwm_anchor[policy_domain_id]` to `>= expected + 1`; (3) ONLY after BOTH primary `QUORUM_COMMIT` and `independent_hwm_anchor` durability confirmations succeed MAY the ledger atomically flip visibility to `expected + 1` and acknowledge success to the caller.
  - **Partial-completion crash recovery and retry reconciliation**: If a crash or timeout occurs after step (1) and before step (2), `expected + 1` MUST remain unexposed; on recovery or idempotent retry with identical `(policy_domain_id, expected_epoch, change_id, revocation_reason_code)`, the coordinator MUST complete step (2) (`independent_hwm_anchor = max(independent_hwm_anchor, expected + 1)`) before exposing `expected + 1`, and if `independent_hwm_anchor` is unreachable, both the advance and replicated verifier reads MUST fail closed with `DENY_EPOCH_STORE_UNAVAILABLE`. If a crash occurs after step (2) (`independent_hwm_anchor >= expected + 1`) and before step (3), any subsequent whole-store snapshot restore to `expected` MUST be rejected on recovery and verification with `DENY_EPOCH_REGRESSION` and `RestoreFenced` quarantine.
- **Retry idempotency (`I-16`)**: Retrying the identical `(policy_domain_id, expected_epoch, change_id, revocation_reason_code)` after commit MUST return the already-committed record at `expected_epoch + 1` without double-advancing; reusing the same `(policy_domain_id, expected_epoch, change_id)` with a different `revocation_reason_code` MUST fail closed with `ERR_SEC20_04_IDEMPOTENCY_PAYLOAD_MISMATCH`; a distinct `change_id` with stale `expected_epoch` MUST fail closed with `ERR_SEC20_04_CAS_CONFLICT`.
- **Independent monotonic recovery anchor and whole-store rollback protection**:
  - Internal ledger fields (`high_water_mark_epoch`, `previous_epoch_digest`, `record_digest`) protect against partial corruption and replica divergence, but cannot alone detect a whole-store snapshot restore that rolls back both data and internal digests together.
  - Therefore, every deployment MUST maintain an independently failure-domain-isolated monotonic anchor per `policy_domain_id` (`independent_hwm_anchor`) aligned with `forget-anti-rollback-recovery-addendum.md` (`RestoreFenced` dual-layer anti-rollback; never assuming universal desktop TPM NV Counter per `ADR-TEC-010`): (a) verifiers MUST durably persist `local_known_hwm[policy_domain_id]` to restart-surviving storage outside the ledger snapshot boundary, and (b) replicated/server deployments MUST additionally bind epoch advances to an independent witness/quorum anchor whose failure domain is disjoint from the primary ledger snapshot volume.
  - On startup, failover, or restore, recovery MUST verify contiguous `+1` transitions, intact `previous_epoch_digest` hash links, and `recovered_epoch >= max(persisted_high_water_mark_epoch, independent_hwm_anchor)`; any gap, broken digest, or regression MUST enter fail-closed `RestoreFenced` quarantine and emit `DENY_EPOCH_REGRESSION` until reconciled.

### 3.2 `StrictEpochExactMatchVerifierV1`

Verification MUST enforce strict equality `proof_epoch == authoritative_current_epoch` over a linearizable read, and Phase 1 MUST enforce `positive_cache_max_ttl_ms: 0` (positive epoch check caching MUST NOT occur, countering CVE-2026-120772 and CVE-2026-79624).

| Parameter / State | Type | Normative Requirement | Fail-Closed Rejection |
|---|---|---|---|
| `policy_domain_id` | `string` | Non-empty policy domain bound to the authenticated request | Empty or malformed -> `ERR_SEC20_04_INVALID_POLICY_DOMAIN` |
| `proof_epoch` | `u64` | Explicit integer epoch carried by the authenticated credential/proof | Missing or non-integer -> `ERR_SEC20_04_INVALID_PROOF_EPOCH` |
| `positive_cache_max_ttl_ms` | `u64` | MUST be `0` in Phase 1 (zero positive-result caching) | Any value `> 0` -> `ERR_SEC20_04_POSITIVE_CACHE_FORBIDDEN` |
| `store_read_timeout_ms` | `u64` | Bounded linearizable authoritative read timeout (`[TO_VALIDATE]` per `I-22`) | Timeout or unreachable store -> `DENY_EPOCH_STORE_UNAVAILABLE` |
| `local_known_hwm` | `Map<policy_domain_id, u64>` | Durably persisted monotonic per-domain verifier floor surviving restart; MUST NEVER decrease or short-circuit `ALLOW` | `authoritative_current_epoch < local_known_hwm` -> `DENY_EPOCH_REGRESSION` |

**Deterministic fail-closed evaluation order**:

1. **Input and config guard**: Reject empty `policy_domain_id` (`ERR_SEC20_04_INVALID_POLICY_DOMAIN`), invalid `proof_epoch` (`ERR_SEC20_04_INVALID_PROOF_EPOCH`), or `positive_cache_max_ttl_ms != 0` (`ERR_SEC20_04_POSITIVE_CACHE_FORBIDDEN`).
2. **Linearizable authoritative read**: Perform a linearizable read (single-node authoritative store or replicated quorum `ReadIndex`) of `PolicyDomainEpochLedgerRecordV1` for `policy_domain_id` within `store_read_timeout_ms` (`[TO_VALIDATE]`) and verify `record_digest` and durability confirmation; any timeout, connectivity error, non-linearizable fallback, missing durability proof, or corrupt record MUST return `DENY_EPOCH_STORE_UNAVAILABLE`.
3. **Anti-regression barrier**: In replicated/multi-node deployments, reading `independent_hwm_anchor[policy_domain_id]` within `store_read_timeout_ms` (`[TO_VALIDATE]`) is MANDATORY (unreachable or timed-out anchor MUST return `DENY_EPOCH_STORE_UNAVAILABLE`); in single-node local deployments, restart-persistent `local_known_hwm[policy_domain_id]` is mandatory (and `independent_hwm_anchor` is additionally enforced whenever present). Compare `record.current_epoch` against `record.high_water_mark_epoch`, `local_known_hwm[policy_domain_id]`, and `independent_hwm_anchor[policy_domain_id]` (mandatory in replicated deployments). If `record.current_epoch` is lower than ANY of those floors, MUST return `DENY_EPOCH_REGRESSION` without lowering any floor; otherwise durably advance `local_known_hwm[policy_domain_id] = max(local_known_hwm[policy_domain_id], record.current_epoch)`.
4. **Strict exact-match check**:
   - `proof_epoch < authoritative_current_epoch` -> `DENY_STALE_EPOCH`
   - `proof_epoch > authoritative_current_epoch` -> `DENY_FUTURE_EPOCH`
5. **Exact match**: Only when `proof_epoch == authoritative_current_epoch` MAY verification emit `ALLOW_EPOCH_EXACT_MATCH` to proceed to remaining authorization checks, with zero positive cache write.

### 3.3 `CrossDomainEpochIsolationContractV1`

- **Independent key namespace**: Every ledger record MUST be keyed strictly under its own `policy_domain_id` namespace (e.g., `epoch/v1/{policy_domain_id}`); sharing a single unpartitioned global epoch counter across policy domains MUST NOT occur (`ERR_SEC20_04_GLOBAL_COUNTER_FORBIDDEN`).
- **Independent lock sharding**: CAS serialization locks and WAL/quorum write queues MUST be sharded per `policy_domain_id` so high-frequency epoch advancement in `domain_A` MUST cause `0%` cross-domain false denials and zero epoch-state mutation on valid `domain_B` credentials.
- **Independent HWM and hash chains**: Each `policy_domain_id` MUST maintain its own `high_water_mark_epoch`, `previous_epoch_digest` chain, `independent_hwm_anchor`, and restart-persistent verifier `local_known_hwm[policy_domain_id]` entry.

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

| Canonical Error Code | Trigger Condition | Mandatory Fail-Closed Action |
|---|---|---|
| `DENY_STALE_EPOCH` | `proof_epoch < authoritative_current_epoch` | Reject request; emit audit denial record |
| `DENY_FUTURE_EPOCH` | `proof_epoch > authoritative_current_epoch` | Reject request; flag potential forgery/clockless skew |
| `DENY_EPOCH_REGRESSION` | Observed epoch `< local_known_hwm` / `independent_hwm_anchor` / `high_water_mark_epoch` or broken digest chain | Reject request; enter `RestoreFenced` domain quarantine until reconciled |
| `DENY_EPOCH_STORE_UNAVAILABLE` | Authoritative store unreachable, timeout (`[TO_VALIDATE]`), non-linearizable read, corrupt digest, or unconfirmed durability | Reject request; MUST NOT fall back to cached `ALLOW` or stale follower |
| `ERR_SEC20_04_CAS_STEP_VIOLATION` | Attempted increment step `!= 1`, decrement, or missing revocation reason | Reject ledger mutation; preserve prior durable epoch |
| `ERR_SEC20_04_CAS_CONFLICT` | Distinct `change_id` submitted against stale `expected_epoch` | Reject ledger mutation; caller MUST re-read and retry |
| `ERR_SEC20_04_IDEMPOTENCY_PAYLOAD_MISMATCH` | Same `(policy_domain_id, expected_epoch, change_id)` reused with different `revocation_reason_code` | Reject ledger mutation fail-closed without advancing epoch |
| `ERR_SEC20_04_POSITIVE_CACHE_FORBIDDEN` | Verifier configured with `positive_cache_max_ttl_ms > 0` in Phase 1 | Reject configuration / admission fail-closed |
| `ERR_SEC20_04_GLOBAL_COUNTER_FORBIDDEN` | Multiple policy domains bound to a shared unpartitioned epoch counter | Reject configuration / topology fail-closed |
| `ERR_SEC20_04_INVALID_POLICY_DOMAIN` | Missing, empty, or malformed `policy_domain_id` | Reject read/write fail-closed |
| `ERR_SEC20_04_INVALID_PROOF_EPOCH` | Missing or non-`u64` `proof_epoch` in credential proof | Reject verification fail-closed |

1. **`GATE-SEC20-04-01`**: Under concurrent CAS increment stress (concurrency level `[TO_VALIDATE]` per `I-22`), `0` lost updates and `0` non-consecutive skips or rollbacks occur; identical `(policy_domain_id, expected_epoch, change_id, revocation_reason_code)` retries do not double-advance, and payload-mismatched retries return `ERR_SEC20_04_IDEMPOTENCY_PAYLOAD_MISMATCH`.
2. **`GATE-SEC20-04-02`**: Under linearizable authoritative reads and `positive_cache_max_ttl_ms: 0`, stale-epoch credentials (`proof_epoch < authoritative_current_epoch`) `100%` trigger `DENY_STALE_EPOCH` immediately after revocation commit, including across replicated clusters where a lagging follower still holds `e` (maps `ADV-10`).
3. **`GATE-SEC20-04-03`**: Forged future epochs (`proof_epoch > authoritative_current_epoch`) `100%` trigger `DENY_FUTURE_EPOCH`.
4. **`GATE-SEC20-04-04`**: Each independent failure mode is verified separately: (a) replica rollback or broken `previous_epoch_digest` chain `100%` triggers `DENY_EPOCH_REGRESSION`; (b) full-store snapshot rollback restoring an older internally consistent ledger after verifier restart `100%` triggers `DENY_EPOCH_REGRESSION` via `independent_hwm_anchor` / persisted `local_known_hwm`; (c) crash injection between primary `QUORUM_COMMIT` and `independent_hwm_anchor` confirmation (and between anchor confirmation and visibility flip), followed by whole-store snapshot restore and failover: unconfirmed `e+1` MUST NEVER become visible before dual confirmation, idempotent retry reconciles without double-advancing, and any post-anchor snapshot restore to `e` `100%` triggers `DENY_EPOCH_REGRESSION`; (d) unreachable or timed-out primary store or mandatory replicated `independent_hwm_anchor` (`store_read_timeout_ms [TO_VALIDATE]`) `100%` triggers `DENY_EPOCH_STORE_UNAVAILABLE`.
5. **`GATE-SEC20-04-05`**: High-frequency epoch flips in `domain_A` yield `0%` false denial rate on valid `domain_B` requests.
6. **`GATE-SEC20-04-06`**: EN and zh-CN specifications, canonical error codes, RFC 2119 normative keywords, and `[TO_VALIDATE]` markers achieve `100%` parity (`I-23`/`I-24`).

## 5. External Authoritative References

- [Martin Kleppmann: How to do distributed locking (Fencing Tokens)](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)
- [etcd v3.5 API Guarantees (Linearizability & Revision Monotonicity)](https://etcd.io/docs/v3.5/learning/api_guarantees/)
- [Kubernetes API Concepts (Resource Versions & Optimistic Concurrency)](https://kubernetes.io/docs/reference/using-api/api-concepts/)
- [NVD CVE-2026-120772: Login Token ID Epoch Invalidation on Revocation](https://nvd.nist.gov/vuln/detail/CVE-2026-120772)
- [Miggo CVE-2026-79624: Apache Answer Stale Visit Tokens After Session Revocation](https://www.miggo.io/vulnerability-database/cve/CVE-2026-79624)
