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
      last_verification_note: "English mirror of 03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md at blob 421b78809c5cd64d561ae71d467da07cf026d972; gates GATE-SR-MPD-01..06 are SPECIFIED / NOT RUN."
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
- Source revision: 421b78809c5cd64d561ae71d467da07cf026d972

# Multi-PolicyDomain JF-10 Non-Blocking Atomicity and Storage Prepared-XID Crash Recovery Contract

**Status**: Candidate (Stage 1 Pure Architecture Specification) | **Issue**: `#3410` (`SR17-01`) | **Work Item**: `AID-2027-127` | **Umbrella**: `#1867`
**Invariants**: `I-13`, `I-16`, `I-20`, `I-23`, `I-24` (strictly within the 24 canonical invariants `I-01`–`I-24`) | **Owners**: Owner D (sole fence & barrier seal), Owner I (multi-PolicyDomain isolation), Owner A (cross-backend recovery); no tenth Owner outside Owners A-I.

## 1. Scope and Authority Boundaries

**Phase Classification (`PHASE2_DEFERRED` / `BLOCKED / NOT ACCEPTED` for Phase 1)**: Aligned with `03-memory-brain/forget-fence-operation-and-publication-gate.md` (§7.1 & Phase 3.6.2), cross-`PolicyDomain` distributed atomicity, `BarrierDecisionProof(SEALED_COMMIT)` cross-domain quorum sealing, and optional `POSTGRES_NATIVE_2PC` (`pg_prepared_xacts.gid`) recovery specified in this document are strictly **`PHASE2_DEFERRED` (`BLOCKED / NOT ACCEPTED` for Phase 1)**. In Phase 1 (`SQLiteDurabilityProfile-V1`), multi-`PolicyDomain` forget coordination MUST use the non-atomic two-phase fail-closed coordinator in `03-memory-brain/multi-policy-domain-forget-coordination-and-jf10-conformance-contract.md` (`SR22-02`, zero cross-`PolicyDomain` XA/2PC dependencies). This Phase 2 deferred specification defines the future non-blocking cross-`PolicyDomain` `JF-10` atomicity protocol and `Storage` Prepared-XID crash recovery contract without holding distributed physical database locks across `PolicyDomain` boundaries, gated on future joint Owner D and Owner I acceptance, with Storage providing physical execution and conformance evidence under their governance (no tenth Owner outside Owners A-I). It governs normative protocol states, ledger schema, fail-closed negative assertions, and verification gates (`GATE-SR-MPD-01`..`06`). Runtime implementation details, `crates/**` layout, and Stage 2 back-pointers in `03-memory-brain/forget-fence-operation-and-publication-gate.md` remain out of scope for Stage 1.

- **Owner D** MUST be the sole authority that allocates monotonic `fence_epoch`, issues `global_op_id`, and seals `BarrierDecisionProof` (`SEALED_COMMIT` or `SEALED_ABORT`).
- **Owner I** MUST enforce strict `PolicyDomain` isolation so a hung or failed target domain MUST NOT stall unrelated domains via physical locks.
- **Owner A** MUST execute deterministic cross-backend crash recovery strictly from `StoragePreparedXidRecoveryLedger` and verified `BarrierDecisionProof` without inventing a tenth Owner.

## 2. Five-Phase Non-Blocking Deterministic Protocol

Strictly under the **`PHASE2_DEFERRED`** protocol (upon future joint Owner D and Owner I ratification; Phase 1 MUST use `SR22-02` non-atomic two-phase fail-closed coordination with zero cross-`PolicyDomain` XA/2PC or `SEALED_ABORT` compensation), cross-domain `JF-10` execution MUST follow five monotonic phases:

1. **`INTENT_REGISTERED`**: Owner D allocates monotonic `fence_epoch`, shared cross-domain `global_op_id`, and canonical length-prefixed, domain-separated per-domain identifier `xid_i = lowercase_hex(SHA256("aimba:jf10:xid:v1" || u64_be(fence_epoch) || u32_be(len(policy_domain_id_i)) || utf8(policy_domain_id_i) || u32_be(len(intent_digest)) || ascii(intent_digest))[0..16])` (truncate raw SHA-256 digest to the first 16 bytes / 128 bits, then lowercase hex-encode to exactly 32 ASCII hex chars = 32 bytes, `<= 64` bytes; persisted as each domain's `xid_id`; eliminates both concatenation prefix-collision and digest-byte-vs-hex-char length ambiguity).
2. **`DOMAIN_FENCED_PREPARED`**: Before accepting a domain's prepare intent, each participating `PolicyDomain` MUST validate caller `Scope` and permission authorization for that exact `policy_domain_id` against Owner I's authoritative `PermissionEpoch` (`I-13`); any unauthorized, cross-scope, or unverifiable prepare intent MUST be rejected fail-closed before persisting to the ledger or activating a logical fence. Upon passing per-domain `Scope` and permission validation, each participating `PolicyDomain` executes a local ACID short transaction that persists the intent row into `StoragePreparedXidRecoveryLedger` and activates its logical fence mask, then releases local physical DB locks immediately. Owner D MUST NOT hold physical database locks across domains.
3. **`BARRIER_QUORUM_SEALED` (`PHASE2_DEFERRED` only)**: Once all participating domains pass Owner I's pre-seal per-domain `Scope`, permission, revocation, and `PermissionEpoch` freshness gating and acknowledge `DOMAIN_FENCED_PREPARED` (`PrepareIntentAck`), sole Owner D atomically persists `BarrierDecisionProof(SEALED_COMMIT, fence_epoch)` as the cross-`PolicyDomain` logical atomicity and visibility-commit point (`I-20`). Each `global_op_id` MUST have at most one immutable terminal decision (`SEALED_COMMIT` XOR `SEALED_ABORT`): in any race between the final participant ACK and lease expiry, the first atomically persisted Owner D decision wins exclusively; solely under this `PHASE2_DEFERRED` protocol, any domain rejection, Owner I pre-seal authorization/revocation/epoch-freshness failure, or lease timeout prior to commit seal MUST cause Owner D to seal `SEALED_ABORT` before any physical erasure begins (whereas in Phase 1 per `SR22-02`, multi-domain timeout or partial fence failure MUST NOT issue `SEALED_ABORT` cross-domain 2PC rollback/compensation and MUST enter forward-only quarantine `PARTIAL_DOMAIN_FAILED_QUARANTINED` returning `ERR_CROSS_DOMAIN_FORGET_QUARANTINE`, preserving `I-13`/`I-20`). Owner I's fail-closed `PolicyDomain` authorization, revocation, and `PermissionEpoch` gating is enforced strictly pre-seal (`I-13`); Owner D's global sealing of `BarrierDecisionProof` MUST explicitly bind Owner I sequencer's durable terminal decision (`COMMIT` or `ABORT`) and Canonical Authority DB receipt-consumption evidence alongside each participating domain's `PrepareIntentAck` (per `forget-fence-operation-and-publication-gate.md` §Phase 3.6.2 and `phase-3.6.2-jf10-cross-authority-recovery-protocol.md` §B), without superseding Owner I's sequencer/receipt-consumption ownership and while preserving the architecture-stage `BLOCKED / NOT ACCEPTED` boundary for multi-PolicyDomain atomicity until independently evidenced by Storage execution/conformance proof and jointly accepted by Owners D and I under their governance. Once Owner D persists `BarrierDecisionProof(SEALED_COMMIT)`, that sealed decision is immutable across all participating domains without holding physical database locks.
4. **`COMMIT_PROPAGATING -> CONVERGED_COMMITTED | ABORT_COMPENSATED` (`PHASE2_DEFERRED` only)**: Upon verifying Owner D's immutable `BarrierDecisionProof` (`SEALED_COMMIT` or `SEALED_ABORT`), each participating domain MUST converge idempotently to `COMMITTED` or `ABORTED` and clear residual backend handles (`I-16`, `I-20`; `ABORT_COMPENSATED` applies strictly under `PHASE2_DEFERRED` after joint Owner D/I ratification, never overriding Phase 1 `SR22-02` forward-only `PARTIAL_DOMAIN_FAILED_QUARANTINED`); post-seal Owner I revocation or `PermissionEpoch` changes MUST NOT veto or revert an already-sealed `BarrierDecisionProof(SEALED_COMMIT)` during Phase 4 propagation (all Owner I authorization/revocation gating occurred pre-seal). The cross-domain Owner D barrier MUST NOT close unless all three joint conditions hold: (a) verified Owner D `BarrierDecisionProof` (`SEALED_COMMIT` or `SEALED_ABORT`) explicitly bound to Owner I sequencer's durable terminal decision (`COMMIT` or `ABORT`), receipt-consumption evidence, and pre-seal per-domain `PermissionEpoch` authorization, (b) Storage commit/rollback resolution evidence correlated by the shared `global_op_id` and each participating domain's deterministic per-domain `xid_i` (`xid_id = xid_i`), and (c) all Owner D lineage obligations satisfied. Single-PolicyDomain JF-10 v2 architecture acceptance does not lift the multi-PolicyDomain atomicity `BLOCKED / NOT ACCEPTED` boundary.
5. **`IN_DOUBT_QUARANTINED` (`PHASE2_DEFERRED` only)**: On `lock_lease_expires_at` expiry or Owner D outage without a verified `BarrierDecisionProof`, the domain MUST transition the entry to `IN_DOUBT_QUARANTINED` (fail-closed, aligned with Phase 1 `SR22-02` `PARTIAL_DOMAIN_FAILED_QUARANTINED` isolation) and MUST NOT silently roll back or silently release the logical fence. If an isolated or quarantined domain later receives a verified `BarrierDecisionProof(SEALED_COMMIT)`, it MUST converge idempotently to `COMMITTED` without reverting the sealed decision.

## 3. `StoragePreparedXidRecoveryLedger` Contract and Backend Mapping

| Field | Type / Constraint | Normative Rule |
| :--- | :--- | :--- |
| `xid_id` | `TEXT PK` (exact 32 lowercase ASCII hex chars / 32 B; `<= 64` B; PG `< 200` B) | Deterministic `xid_i` (`lowercase_hex(SHA256(...)[0..16])`); idempotent upsert key across restarts |
| `global_op_id` | `TEXT NOT NULL` | Correlates all participating `PolicyDomain` entries |
| `fence_epoch` | `INTEGER NOT NULL` | Strictly monotonic epoch issued solely by Owner D |
| `policy_domain_id` | `TEXT NOT NULL` | Target domain scope; bound into `xid_i` derivation |
| `intent_digest` | `TEXT NOT NULL` (64-char SHA-256) | Verified on every replay/recovery; mismatch MUST fail `DIGEST_MISMATCH` |
| `storage_backend_kind` | Enum (`SQLITE_WAL`, `SQLITE_JOURNAL`, `POSTGRES_LEDGER`, `POSTGRES_NATIVE_2PC` [`PHASE2_DEFERRED`]) | Selects deterministic backend recovery path; `POSTGRES_NATIVE_2PC` is forbidden in Phase 1 (`SR22-02` `GATE-SR22-02-01`) |
| `backend_tx_handle` | `TEXT NULL` | `pg_prepared_xacts.gid` strictly for `PHASE2_DEFERRED` `POSTGRES_NATIVE_2PC` (forbidden in Phase 1); `NULL` for SQLite and `POSTGRES_LEDGER` |
| `state` | Enum (`INTENT_REGISTERED`, `PREPARED_INTENT`, `IN_DOUBT_QUARANTINED`, `COMMITTED`, `ABORTED` [`PHASE2_DEFERRED`]) | Terminal states (`COMMITTED`, `ABORTED`) are immutable; cross-domain `SEALED_ABORT`/`ABORTED` compensation is `PHASE2_DEFERRED` only (Phase 1 uses `SR22-02` `PARTIAL_DOMAIN_FAILED_QUARANTINED`) |
| `lock_lease_expires_at` | Timestamp (`<= 5,000 ms` default; hard cap `30,000 ms`) | Bounds in-doubt detection; MUST NOT exceed hard cap |
| `fence_decision_proof` | `TEXT NULL` | Signed/verifiable `BarrierDecisionProof` from Owner D |
| `recovery_attempt_count` | `INTEGER NOT NULL DEFAULT 0` | Monotonic retry counter for observability and bounded backoff |
| `in_doubt_quarantine_reason` | `TEXT NULL` | Mandatory non-empty diagnostic reason when `IN_DOUBT_QUARANTINED` |

- `SQLITE_WAL` and `SQLITE_JOURNAL` backends MUST use ledger-driven local ACID transactions with `backend_tx_handle = NULL` and MUST NOT depend on XA/2PC primitives.
- `POSTGRES_LEDGER` MUST follow the ledger-only path; `POSTGRES_NATIVE_2PC` is strictly **`PHASE2_DEFERRED`** (forbidden as a Phase 1 dependency per `SR22-02` `GATE-SR22-02-01` and `forget-fence-operation-and-publication-gate.md` §7.1) and, solely upon future Phase 2 multi-`PolicyDomain` ratification, MAY bind `backend_tx_handle` to `pg_prepared_xacts.gid` (`< 200` bytes) while reconciling or clearing `pg_prepared_xacts` within `<= 1` recovery cycle after Owner D returns so `xmin` horizon and `VACUUM` are unblocked.

## 4. Fail-Closed Negative Assertions

- **No Unauthorized Cross-Domain Prepare**: A participating `PolicyDomain` MUST NOT accept or persist a prepare intent without prior per-domain `Scope` and permission validation against Owner I's authoritative `PermissionEpoch` (`I-13`); any missing, mismatched, or unverifiable authorization MUST fail closed.
- **No Duplicate-GID Failure**: Restarting recovery with the same `xid_id` and matching `intent_digest` MUST be idempotent and MUST NOT fail with duplicate-GID errors.
- **No Silent Digest Mutation**: Re-submitting an existing `xid_id` with a different `intent_digest` MUST be rejected deterministically with `DIGEST_MISMATCH`.
- **No Silent Quarantine Escape**: Sweeper or restart routines MUST NOT release a logical fence or erase/commit a `PREPARED_INTENT` entry without a verified `BarrierDecisionProof`.
- **No Visibility Tear or Resurrection**: Once `BarrierDecisionProof(SEALED_COMMIT)` is sealed, forgotten records MUST NOT resurrect across crash recovery in any participating domain (`I-16`, `I-20`).

## 5. Verification Gates (`GATE-SR-MPD-01`..`06`, Status: `SPECIFIED / NOT RUN`)

| Gate ID | Fault / Scenario | Deterministic Pass Assertion | Invariants |
| :--- | :--- | :--- | :--- |
| `GATE-SR-MPD-01` | `[PHASE2_DEFERRED]` 3-domain hang on Domain C during Phase 2 | Phase 2 only: Owner D seals `SEALED_ABORT`; Domains A/B P99 latency delta `< 15%`; 0 physical lock stalls (Phase 1 governed by `SR22-02` `JF10-01` -> `PARTIAL_DOMAIN_FAILED_QUARANTINED`) | `I-13`, `I-20` |
| `GATE-SR-MPD-02` | `[PHASE2_DEFERRED]` PostgreSQL `PREPARE` + `SIGKILL` + same-XID restart | Phase 2 only (`POSTGRES_NATIVE_2PC` forbidden in Phase 1 per `SR22-02` `GATE-SR22-02-01`): 0 duplicate-GID errors; 0 residual `pg_prepared_xacts` rows after convergence | `I-16` |
| `GATE-SR-MPD-03` | SQLite WAL multi-DB crash after Phase 2 | Idempotent convergence via ledger + `BarrierDecisionProof`; 0 visibility tears or resurrections | `I-16`, `I-20` |
| `GATE-SR-MPD-04` | Owner D outage `> 3x lock_lease_expires_at` + sweeper | 100% entries enter `IN_DOUBT_QUARANTINED`; 0 silent fence releases or rollbacks | `I-16`, `I-20` |
| `GATE-SR-MPD-05` | Replay same `xid_id` with mutated `intent_digest` | 100% rejected with `DIGEST_MISMATCH`; ledger row unchanged | `I-16` |
| `GATE-SR-MPD-06` | Post-Owner-D recovery + bilingual doc parity check | `<= 1` cycle clears `pg_prepared_xacts` unblocking `xmin`/`VACUUM`; `docs/{en,zh-CN}/` 100% parity | `I-23`, `I-24` |
