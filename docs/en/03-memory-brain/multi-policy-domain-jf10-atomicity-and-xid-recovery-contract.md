---
document_metadata:
  domain: memory-brain
  role: design-specification
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-127/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror of 03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md at blob abcf72806a1ad41c1bcf48eea6f431bdb792b359; gates GATE-SR-MPD-01..06 are SPECIFIED / NOT RUN."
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
    canonical_scope: "English mirror of multi-PolicyDomain JF-10 non-blocking atomicity and Storage Prepared-XID crash recovery contract (Issue #3410 / SR17-01)."
    canonical_scope_id: "memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract"
    canonical_scope_keywords:
      - "multi-policy-domain"
      - "jf-10"
      - "prepared-xid"
      - "crash-recovery"
      - "sr17-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md"
---
- Source: [`03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md`](../../../03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md)
- Source revision: abcf72806a1ad41c1bcf48eea6f431bdb792b359

# Multi-PolicyDomain JF-10 Non-Blocking Atomicity and Storage Prepared-XID Crash Recovery Contract

**Status**: Candidate (Stage 1 Pure Architecture Specification) | **Issue**: `#3410` (`SR17-01`) | **Work Item**: `AID-2027-127` | **Umbrella**: `#1867`
**Invariants**: `I-13`, `I-16`, `I-20`, `I-23`, `I-24` (strictly within the 24 canonical invariants `I-01`–`I-24`) | **Owners**: Owner D (sole fence & barrier seal), Owner I (multi-PolicyDomain isolation), Owner A (cross-backend recovery); no tenth Owner outside Owners A-I.

## 1. Scope and Authority Boundaries

**Hard Cross-Domain 2PC Ban & Forward-Only Saga Authority Alignment**: Aligned with `09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md` (`SEC19-01`), `03-memory-brain/multi-policy-domain-forget-coordination-and-jf10-conformance-contract.md` (`SR22-02`), and `03-memory-brain/forget-fence-operation-and-publication-gate.md` (§7.1 & Phase 3.6.2), **synchronous cross-`PolicyDomain` 2PC/XA (including `POSTGRES_NATIVE_2PC` / `pg_prepared_xacts.gid` across `PolicyDomain` boundaries) is strictly FORBIDDEN across all phases (`I-13`)**. Multi-`PolicyDomain` forget and compensation MUST strictly use asynchronous forward-only Saga compensation plus idempotent fencing/outbox ledgers (`SEC19-01` 8-state forward-only Saga + `SR22-02` non-atomic two-phase fail-closed coordinator with `PARTIAL_DOMAIN_FAILED_QUARANTINED` and zero cross-`PolicyDomain` XA/2PC dependencies). Cross-`PolicyDomain` quorum-sealed coordination beyond Phase 1 remains `PHASE2_DEFERRED` (`BLOCKED / NOT ACCEPTED` for Phase 1) and is gated on future joint Owner D and Owner I acceptance under the same no-cross-domain-2PC invariant, with Storage providing physical execution and conformance evidence under their governance (no tenth Owner outside Owners A-I). It governs normative protocol states, ledger schema, fail-closed negative assertions, and verification gates (`GATE-SR-MPD-01`..`06`). Runtime implementation details, `crates/**` layout, and Stage 2 back-pointers in `03-memory-brain/forget-fence-operation-and-publication-gate.md` remain out of scope for Stage 1.

- **Owner D** MUST be the sole authority that allocates monotonic `fence_epoch`, issues `global_op_id`, and seals `BarrierDecisionProof` (`SEALED_COMMIT`, or `ABORTED_PRE_QUARANTINE` strictly prior to `QUARANTINED_PREPARED` per `SEC19-01` §2).
- **Owner I** MUST enforce strict `PolicyDomain` isolation so a hung or failed target domain MUST NOT stall unrelated domains via physical locks.
- **Owner A** MUST execute deterministic cross-backend crash recovery strictly from `StoragePreparedXidRecoveryLedger` and verified `BarrierDecisionProof` without inventing a tenth Owner.

## 2. Five-Phase Non-Blocking Deterministic Protocol

Strictly enforcing the **no-cross-domain-2PC** hard invariant (`I-13`, `I-20`) and aligned with `09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md` (`SEC19-01` §2: `INIT -> PREPARING -> QUARANTINED_PREPARED -> {QUARANTINE_HOLD_FAIL_CLOSED | COMMITTING | COMPENSATING_FORWARD} -> SEALED_FORGOTTEN`) and `SR22-02` (`PARTIAL_DOMAIN_FAILED_QUARANTINED`), cross-domain `JF-10` execution MUST use asynchronous forward-only Saga compensation plus idempotent fencing/outbox ledgers (never synchronous cross-domain 2PC or post-quarantine rollback to a readable state) across five monotonic phases:

1. **`INTENT_REGISTERED`**: Owner D allocates monotonic `fence_epoch`, shared cross-domain `global_op_id`, and canonical length-prefixed, domain-separated per-domain identifier `xid_i = lowercase_hex(SHA256("aimba:jf10:xid:v1" || u64_be(fence_epoch) || u32_be(len(policy_domain_id_i)) || utf8(policy_domain_id_i) || u32_be(len(intent_digest)) || ascii(intent_digest))[0..16])` (truncate raw SHA-256 digest to the first 16 bytes / 128 bits, then lowercase hex-encode to exactly 32 ASCII hex chars = 32 bytes, `<= 64` bytes; persisted as each domain's `xid_id`; eliminates both concatenation prefix-collision and digest-byte-vs-hex-char length ambiguity).
2. **`DOMAIN_FENCED_PREPARED`**: Before accepting a domain's prepare intent, each participating `PolicyDomain` MUST validate caller `Scope` and permission authorization for that exact `policy_domain_id` against Owner I's authoritative `PermissionEpoch` (`I-13`); any unauthorized, cross-scope, or unverifiable prepare intent MUST be rejected fail-closed before persisting to the ledger or activating a logical fence. Upon passing per-domain `Scope` and permission validation, each participating `PolicyDomain` executes a local ACID short transaction that persists the intent row into `StoragePreparedXidRecoveryLedger` and activates its logical fence mask, then releases local physical DB locks immediately. Owner D MUST NOT hold physical database locks across domains.
3. **`BARRIER_QUORUM_SEALED` (Forward-Only Saga Seal)**: Once all participating domains pass Owner I's pre-seal per-domain `Scope`, permission, revocation, and `PermissionEpoch` freshness gating and acknowledge `DOMAIN_FENCED_PREPARED` (`PrepareIntentAck`), sole Owner D atomically persists `BarrierDecisionProof(SEALED_COMMIT, fence_epoch)` as the cross-`PolicyDomain` logical visibility-commit point (`I-20`). Pre-quarantine rejection (`ABORTED_PRE_QUARANTINE`) is permitted ONLY prior to `QUARANTINED_PREPARED` per `SEC19-01` §2; once any participating domain enters `DOMAIN_FENCED_PREPARED` / `QUARANTINED_PREPARED`, multi-domain timeout or partial domain failure MUST NOT issue synchronous cross-domain 2PC rollback or revert to a readable state and MUST enter forward-only quarantine (`PARTIAL_DOMAIN_FAILED_QUARANTINED` / `QUARANTINE_HOLD_FAIL_CLOSED`, returning `ERR_CROSS_DOMAIN_FORGET_QUARANTINE`, preserving `I-13`/`I-20`) with asynchronous Saga roll-forward (`COMPENSATING_FORWARD -> SEALED_FORGOTTEN`). Owner I's fail-closed `PolicyDomain` authorization, revocation, and `PermissionEpoch` gating is enforced strictly pre-seal (`I-13`); Owner D's global sealing of `BarrierDecisionProof` MUST explicitly bind Owner I sequencer's durable terminal decision and Canonical Authority DB receipt-consumption evidence alongside each participating domain's `PrepareIntentAck` (per `forget-fence-operation-and-publication-gate.md` §Phase 3.6.2 and `phase-3.6.2-jf10-cross-authority-recovery-protocol.md` §B), without superseding Owner I's sequencer/receipt-consumption ownership and while preserving the architecture-stage `BLOCKED / NOT ACCEPTED` boundary for Phase 2 multi-PolicyDomain quorum sealing until independently evidenced by Storage execution/conformance proof and jointly accepted by Owners D and I under their governance. Once Owner D persists `BarrierDecisionProof(SEALED_COMMIT)`, that sealed decision is immutable across all participating domains without holding physical database locks.
4. **`COMMIT_PROPAGATING -> CONVERGED_COMMITTED | FORWARD_COMPENSATED` (Idempotent Saga Outbox Convergence)**: Upon verifying Owner D's immutable `BarrierDecisionProof(SEALED_COMMIT)` or forward-only Saga compensation receipt (`MultiDomainSagaCompensationReceipt` per `SEC19-01` §3), each participating domain MUST converge idempotently via its local fencing/outbox ledger to `COMMITTED` / `SEALED_FORGOTTEN` (or `ABORTED_PRE_QUARANTINE` strictly if aborted prior to `QUARANTINED_PREPARED`) (`I-16`, `I-20`); post-seal Owner I revocation or `PermissionEpoch` changes MUST NOT veto or revert an already-sealed `BarrierDecisionProof(SEALED_COMMIT)` during Phase 4 propagation (all Owner I authorization/revocation gating occurred pre-seal). The cross-domain Owner D barrier MUST NOT close unless all three joint conditions hold: (a) verified Owner D `BarrierDecisionProof` explicitly bound to Owner I sequencer's durable terminal decision, receipt-consumption evidence, and pre-seal per-domain `PermissionEpoch` authorization, (b) Storage local-ledger/outbox resolution evidence correlated by the shared `global_op_id` and each participating domain's deterministic per-domain `xid_i` (`xid_id = xid_i`), and (c) all Owner D lineage obligations satisfied. Single-PolicyDomain JF-10 v2 architecture acceptance does not lift the multi-PolicyDomain quorum-sealing `BLOCKED / NOT ACCEPTED` boundary.
5. **`IN_DOUBT_QUARANTINED` (Fail-Closed Quarantine & Observer Roll-Forward)**: On `lock_lease_expires_at` expiry or Owner D outage without a verified `BarrierDecisionProof`, the domain MUST transition the entry to `IN_DOUBT_QUARANTINED` (fail-closed, aligned with `SR22-02` `PARTIAL_DOMAIN_FAILED_QUARANTINED` and `SEC19-01` `QUARANTINE_HOLD_FAIL_CLOSED`) and MUST NOT silently roll back to a readable state or silently release the logical fence. Aligned with `SEC19-01` §2, any observer holding the signed barrier envelope MAY drive forward-only quarantine/compensation, and if a quarantined domain later receives a verified `BarrierDecisionProof(SEALED_COMMIT)`, it MUST converge idempotently to `COMMITTED` without reverting the sealed decision.

## 3. `StoragePreparedXidRecoveryLedger` Contract and Backend Mapping

| Field | Type / Constraint | Normative Rule |
| :--- | :--- | :--- |
| `xid_id` | `TEXT PK` (exact 32 lowercase ASCII hex chars / 32 B; `<= 64` B; PG `< 200` B) | Deterministic `xid_i` (`lowercase_hex(SHA256(...)[0..16])`); idempotent upsert key across restarts |
| `global_op_id` | `TEXT NOT NULL` | Correlates all participating `PolicyDomain` entries |
| `fence_epoch` | `INTEGER NOT NULL` | Strictly monotonic epoch issued solely by Owner D |
| `policy_domain_id` | `TEXT NOT NULL` | Target domain scope; bound into `xid_i` derivation |
| `intent_digest` | `TEXT NOT NULL` (64-char SHA-256) | Verified on every replay/recovery; mismatch MUST fail `DIGEST_MISMATCH` |
| `storage_backend_kind` | Enum (`SQLITE_WAL`, `SQLITE_JOURNAL`, `POSTGRES_LEDGER`) | Selects deterministic local-ACID ledger + idempotent fencing/outbox recovery path; synchronous cross-domain 2PC/XA (including `POSTGRES_NATIVE_2PC`) is strictly FORBIDDEN across all phases (`I-13`, `SR22-02` `GATE-SR22-02-01`, `SEC19-01`) |
| `backend_tx_handle` | `TEXT NULL` | MUST be `NULL` for all ledger-driven backends (`SQLITE_WAL`, `SQLITE_JOURNAL`, `POSTGRES_LEDGER`); cross-domain `pg_prepared_xacts.gid` binding is strictly FORBIDDEN |
| `state` | Enum (`INTENT_REGISTERED`, `PREPARED_INTENT`, `IN_DOUBT_QUARANTINED`, `COMMITTED`, `ABORTED_PRE_QUARANTINE`) | Terminal states (`COMMITTED`, `ABORTED_PRE_QUARANTINE`) are immutable; `ABORTED_PRE_QUARANTINE` is permitted strictly prior to `QUARANTINED_PREPARED` (`SEC19-01` §2); post-quarantine rollback to a readable state is FORBIDDEN (forward-only Saga quarantine `PARTIAL_DOMAIN_FAILED_QUARANTINED` / `QUARANTINE_HOLD_FAIL_CLOSED` applies) |
| `lock_lease_expires_at` | Timestamp (`<= 5,000 ms` default; hard cap `30,000 ms`) | Bounds in-doubt detection; MUST NOT exceed hard cap |
| `fence_decision_proof` | `TEXT NULL` | Signed/verifiable `BarrierDecisionProof` from Owner D |
| `recovery_attempt_count` | `INTEGER NOT NULL DEFAULT 0` | Monotonic retry counter for observability and bounded backoff |
| `in_doubt_quarantine_reason` | `TEXT NULL` | Mandatory non-empty diagnostic reason when `IN_DOUBT_QUARANTINED` |

- `SQLITE_WAL` and `SQLITE_JOURNAL` backends MUST use ledger-driven local ACID transactions with `backend_tx_handle = NULL` and MUST NOT depend on XA/2PC primitives.
- `POSTGRES_LEDGER` MUST strictly follow the local-ACID ledger + idempotent fencing/outbox path with `backend_tx_handle = NULL`; synchronous cross-`PolicyDomain` 2PC/XA (including `POSTGRES_NATIVE_2PC` / `pg_prepared_xacts.gid`) is strictly **FORBIDDEN across all phases** (`I-13`, `SR22-02` `GATE-SR22-02-01`, `SEC19-01`), ensuring zero distributed physical locks and zero `pg_prepared_xacts` `xmin`/`VACUUM` stalls.

## 4. Fail-Closed Negative Assertions

- **No Unauthorized Cross-Domain Prepare**: A participating `PolicyDomain` MUST NOT accept or persist a prepare intent without prior per-domain `Scope` and permission validation against Owner I's authoritative `PermissionEpoch` (`I-13`); any missing, mismatched, or unverifiable authorization MUST fail closed.
- **No Duplicate-GID Failure**: Restarting recovery with the same `xid_id` and matching `intent_digest` MUST be idempotent and MUST NOT fail with duplicate-GID errors.
- **No Silent Digest Mutation**: Re-submitting an existing `xid_id` with a different `intent_digest` MUST be rejected deterministically with `DIGEST_MISMATCH`.
- **No Silent Quarantine Escape**: Sweeper or restart routines MUST NOT release a logical fence or erase/commit a `PREPARED_INTENT` entry without a verified `BarrierDecisionProof`.
- **No Visibility Tear or Resurrection**: Once `BarrierDecisionProof(SEALED_COMMIT)` is sealed, forgotten records MUST NOT resurrect across crash recovery in any participating domain (`I-16`, `I-20`).

## 5. Verification Gates (`GATE-SR-MPD-01`..`06`, Status: `SPECIFIED / NOT RUN`)

| Gate ID | Fault / Scenario | Deterministic Pass Assertion | Invariants |
| :--- | :--- | :--- | :--- |
| `GATE-SR-MPD-01` | 3-domain hang on Domain C during `DOMAIN_FENCED_PREPARED` | Forward-only Saga quarantine (`PARTIAL_DOMAIN_FAILED_QUARANTINED` / `QUARANTINE_HOLD_FAIL_CLOSED` per `SR22-02` `JF10-01` & `SEC19-01` §2); 0 cross-domain 2PC rollbacks to readable state; 0 physical lock stalls on healthy Domains A/B | `I-13`, `I-20` |
| `GATE-SR-MPD-02` | PostgreSQL `POSTGRES_LEDGER` fencing/outbox prepare + `SIGKILL` + same-XID restart | 0 duplicate-GID errors via idempotent ledger upsert; 0 cross-domain `pg_prepared_xacts` rows (any `POSTGRES_NATIVE_2PC` / XA attempt rejected fail-closed) | `I-16` |
| `GATE-SR-MPD-03` | SQLite WAL multi-DB crash after Phase 2 | Idempotent convergence via ledger + `BarrierDecisionProof`; 0 visibility tears or resurrections | `I-16`, `I-20` |
| `GATE-SR-MPD-04` | Owner D outage `> 3x lock_lease_expires_at` + sweeper | 100% entries enter `IN_DOUBT_QUARANTINED`; 0 silent fence releases or rollbacks | `I-16`, `I-20` |
| `GATE-SR-MPD-05` | Replay same `xid_id` with mutated `intent_digest` | 100% rejected with `DIGEST_MISMATCH`; ledger row unchanged | `I-16` |
| `GATE-SR-MPD-06` | Post-Owner-D Saga outbox recovery + bilingual doc parity check | Idempotent ledger/outbox reconciliation completes with 0 cross-domain `pg_prepared_xacts` 2PC dependency; `docs/{en,zh-CN}/` 100% parity | `I-23`, `I-24` |
