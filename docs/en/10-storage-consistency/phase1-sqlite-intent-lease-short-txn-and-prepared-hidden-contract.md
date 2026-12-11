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
        - "Issue #3472 (SR20-05): English mirror of Phase-1 SQLite intent lease, short-transaction, and PREPARED_HIDDEN visibility contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3472 (SR20-05); runtime verification remains OPEN/Unverified."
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
    canonical_status: "Non-Canonical"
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
    source: "10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md"
  steward: "Owner G (Primary: Storage / Consistency), Owner D (Memory Brain), Owner E (Memory Compiler), Owner I (Security / Governance)"
---

# Phase-1 SQLite Intent Lease, Short-Transaction, and `PREPARED_HIDDEN` Visibility Contract (`SR20-05`)

- Source: [Canonical root contract](../../../10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md)
- Source revision: 1aec025aea8604f5e694a566d7725ecdf5e3109c
- Chinese counterpart: [Phase-1 SQLite 意图租约、短事务与 PREPARED_HIDDEN 可见性契约](../../zh-CN/10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3472` / `SR20-05`; binds to `I-13`, `I-16`, `I-20`, `I-22`, `GOV-DOC-001`/`002`; does not introduce new top-level invariants beyond `I-24`).

## 1. Short-Transaction Discipline & Logical Tables

- Phase-1 SQLite writes MUST use `BEGIN IMMEDIATE` + unified `PRAGMA busy_timeout` + `max_write_txn_ms` (default `50 ms`); zero RPC/coordination/LLM/approval while holding write locks (`ERR_LOCK_HOLD_VIOLATION`).
- Logical tables: `storage_fencing_clock(scope_key PK, highest_fencing_token)` and `storage_write_intents(intent_id PK, idempotency_key UNIQUE, operation_type, target_scope_ref, lease_owner, lease_fencing_token, lease_expires_at_utc, state ∈ {PREPARED_HIDDEN, COMMIT_PENDING, VISIBLE_COMMITTED, ABORTED_CLEANED}, owner_domain_ref, created_at_utc, updated_at_utc)`.

## 2. Two-Phase Visibility Flip, Orphan Fencing & `OPEN-STORAGE-01`

- Txn 1 allocates `T` in `PREPARED_HIDDEN` -> lock-free coordination -> Txn 2 CAS `state IN ('PREPARED_HIDDEN','COMMIT_PENDING') AND lease_fencing_token = :T` -> `VISIBLE_COMMITTED` (else `ERR_STALE_FENCING_TOKEN`).
- Normal reads filter `visibility_state = 'VISIBLE_COMMITTED'` (`v_visible_*`, zero exposure of hidden/aborted states). Reconciler fences expired orphans via `T' > T` -> `ABORTED_CLEANED`.
- Under `OPEN-STORAGE-01`, Owner G physical receipts never advance Owner D/E/I semantic state.

## 3. Falsifiable Acceptance Gates (`GATE-SR20-05-01`..`06`)

- `GATE-SR20-05-01..06` verify: `BEGIN IMMEDIATE`/`50 ms` cap + `ERR_LOCK_HOLD_VIOLATION`, `v_visible_*` isolation, orphan `T' > T` fencing (`ERR_STALE_FENCING_TOKEN`), `idempotency_key` replay & `scope_key` isolation, `OPEN-STORAGE-01` boundary, and `GOV-DOC-001`/`002` parity.
