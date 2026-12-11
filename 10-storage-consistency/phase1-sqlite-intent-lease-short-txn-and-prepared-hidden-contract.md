---
document_metadata:
  domain: "consistency-recovery"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3472 (SR20-05): Phase-1 SQLite BEGIN IMMEDIATE short-txn discipline, intent lease fencing, PREPARED_HIDDEN isolation, and OPEN-STORAGE-01 boundary"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3472 (SR20-05); runtime conformance remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "Phase-1 SQLite BEGIN IMMEDIATE short-transaction cap, storage_fencing_clock intent leases, two-phase PREPARED_HIDDEN visibility flip, and OPEN-STORAGE-01 boundary"
    canonical_scope_id: "consistency-recovery/phase1-sqlite-intent-lease-short-txn-prepared-hidden"
    canonical_scope_keywords:
      - "sqlite-short-txn"
      - "intent-lease-fencing"
      - "prepared-hidden"
      - "open-storage-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md"
    zh-CN: "docs/zh-CN/10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md"
  steward: "Owner G (Primary: Storage / Consistency), Owner D (Memory Brain), Owner E (Memory Compiler), Owner I (Security / Governance)"
---

# Phase-1 SQLite Intent Lease, Short-Transaction, and `PREPARED_HIDDEN` Visibility Contract (`SR20-05`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3472` / `SR20-05`)
> **Authority & Boundaries**: Complements `10-storage-consistency/storage-physical-consistency-contract.md` (deferred Stage-2 back-link for zero file collision) with zero overlap against `SR18-04` (`#3442` WAL/fsync), `SR19-05` (`#3459` recovery fencing), and `SR19-06` (`#3460` FTS5). Strictly binds to canonical invariants `I-13`, `I-16`, `I-20`, `I-22`, and `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce new top-level invariants beyond `I-24`. `lease_fencing_token` is scoped strictly to the Phase-1 local `storage_fencing_clock` and MUST NOT be conflated with distributed `fencing_epoch` or `barrier_epoch`.

## 1. `BEGIN IMMEDIATE` & Lock-Free Coordination Discipline

Every Phase-1 SQLite write transaction MUST open with `BEGIN IMMEDIATE`, enforce a unified `PRAGMA busy_timeout`, and obey `max_write_txn_ms` (default `50 ms`, `I-22`):
- **Zero External I/O Under Write Lock**: Executing outbound RPCs, cross-service coordination, LLM/model inference, or human/policy approval waits while holding a SQLite write lock is strictly forbidden. Any attempt to issue an outbound RPC inside an active write lock MUST fail fast with `ERR_LOCK_HOLD_VIOLATION`.

## 2. Logical Storage Tables (`storage_fencing_clock` & `storage_write_intents`)

| Logical Table | Normative Schema & Invariants |
|---|---|
| `storage_fencing_clock` | `(scope_key PK, highest_fencing_token)` — strictly monotonic per-scope local fencing counter (`I-13`, `I-16`) |
| `storage_write_intents` | `(intent_id PK, idempotency_key UNIQUE, operation_type, target_scope_ref, lease_owner, lease_fencing_token, lease_expires_at_utc, state ∈ {PREPARED_HIDDEN, COMMIT_PENDING, VISIBLE_COMMITTED, ABORTED_CLEANED}, owner_domain_ref, created_at_utc, updated_at_utc)` |

## 3. Two-Phase Short-Txn Visibility Flip & `v_visible_*` Read Isolation

Multi-step or externally coordinated writes MUST split into two short `BEGIN IMMEDIATE` transactions separated by lock-free coordination:
1. **Txn 1 (Prepare-Hidden)**: Atomically increment `storage_fencing_clock.highest_fencing_token` to `T`, insert `storage_write_intents` with `lease_fencing_token = T` and `state = 'PREPARED_HIDDEN'`, persist hidden payload rows with `visibility_state = 'PREPARED_HIDDEN'`, and commit immediately.
2. **Lock-Free Coordination**: Perform external coordination, validation, or artifact staging without holding any SQLite lock.
3. **Txn 2 (CAS Visibility Flip)**: Execute atomic CAS guarded by `state IN ('PREPARED_HIDDEN', 'COMMIT_PENDING') AND lease_fencing_token = :T` -> transition intent and payload rows to `VISIBLE_COMMITTED`. If fenced or mismatched, abort fail-closed and return `ERR_STALE_FENCING_TOKEN` (`I-16`).
- **Normal Read Isolation (`v_visible_*`)**: All normal read queries MUST filter `visibility_state = 'VISIBLE_COMMITTED'` (via `v_visible_*` views/predicates); `PREPARED_HIDDEN`, `COMMIT_PENDING`, and `ABORTED_CLEANED` rows MUST have zero exposure to normal readers (`I-13`, `I-20`).

## 4. Orphan Reconciler & `OPEN-STORAGE-01` Authority Boundary

- **Expired Orphan Fencing**: A background reconciler detects intents with `now_utc > lease_expires_at_utc` in `PREPARED_HIDDEN` or `COMMIT_PENDING`, atomically increments `storage_fencing_clock.highest_fencing_token` to `T' > T`, transitions the orphan to `ABORTED_CLEANED`, and reclaims hidden rows so any delayed holder of `T` receives `ERR_STALE_FENCING_TOKEN`.
- **`OPEN-STORAGE-01` Strict Boundary**: Owner G physical intent/visibility receipts record storage persistence state ONLY and MUST NOT advance Owner D (canonical/forget), Owner E (compiler), or Owner I (authorization/erasure) semantic state machines.

## 5. Falsifiable Acceptance Gates (`GATE-SR20-05-01`..`06`)

- `GATE-SR20-05-01`: All Phase-1 write paths use `BEGIN IMMEDIATE` + unified `PRAGMA busy_timeout` + `max_write_txn_ms` (default `50 ms`); injected outbound RPC inside write lock returns `ERR_LOCK_HOLD_VIOLATION`.
- `GATE-SR20-05-02`: Txn 1 `PREPARED_HIDDEN` rows remain 100% invisible to concurrent `v_visible_*` readers until Txn 2 CAS commits `VISIBLE_COMMITTED`.
- `GATE-SR20-05-03`: Background reconciler advances `highest_fencing_token` to `T' > T` and marks expired orphans `ABORTED_CLEANED`; delayed writer presenting `T` receives `ERR_STALE_FENCING_TOKEN`.
- `GATE-SR20-05-04`: Duplicate `idempotency_key` replay produces idempotent outcome with zero double visibility flip (`I-16`) and zero cross-`scope_key` fencing interference (`I-13`).
- `GATE-SR20-05-05`: `OPEN-STORAGE-01` conformance proves Owner G physical receipts never mutate D/E/I domain state transitions.
- `GATE-SR20-05-06`: Full EN/zh-CN mirror parity, zero new top-level invariants beyond `I-24`, and zero physical crate bindings pass `GOV-DOC-001` and `GOV-DOC-002`.
