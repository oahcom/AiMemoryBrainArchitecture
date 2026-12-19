---
document_metadata:
  domain: "consistency-recovery"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3472 (SR20-05): Phase-1 SQLite BEGIN IMMEDIATE short-txn discipline, intent lease fencing, hidden isolation, and OPEN-STORAGE-01 boundary"
        - "Issue #4245 (SSOT-4): consolidated into sqlite-durability-profile-v1-intent-lease-fencing-contract.md (monotonic clock, unified 5-state machine, LEASE_EPOCH_STALE)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Consolidated non-canonical alignment shim for Issue #3472 (SR20-05) under Issue #4245; authoritative Phase 1 Intent/Lease SSOT is sqlite-durability-profile-v1-intent-lease-fencing-contract.md; runtime conformance remains OPEN/Unverified."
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
    canonical_scope: "Phase-1 SQLite SR20-05 acceptance-gate alignment shim pointing to unified Phase 1 Intent/Lease SSOT (sqlite-durability-profile-v1-intent-lease-fencing-contract.md)"
    canonical_scope_id: "consistency-recovery/phase1-sqlite-intent-lease-short-txn-prepared-hidden"
    canonical_scope_keywords:
      - "sqlite-short-txn"
      - "intent-lease-fencing"
      - "prepared-hidden"
      - "open-storage-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: "docs/en/10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md"
    zh-CN: "docs/zh-CN/10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md"
  steward: "Architecture Governance"
---

# Phase-1 SQLite Intent Lease, Short-Transaction, and Hidden Visibility Alignment Contract (`SR20-05`)

> **Status**: `Draft` / `Unverified` / `Non-Canonical` / `Informative` (Consolidated Alignment Shim for Issue `#3472` / `SR20-05`, converged by Issue `#4245` / `SSOT-4`)
> **Single Source of Truth (SSOT)**: All normative Phase 1 `SQLiteDurabilityProfile-V1` Intent/Lease rules, monotonic-clock lease deadlines, the unified 5-state machine `{PENDING, LEASED, COMMITTED, ABORTED, EXPIRED}`, and canonical error codes (`LEASE_EPOCH_STALE`, `ALREADY_COMMITTED`, `STORAGE_BUSY_RETRYABLE`, `ERR_LOCK_HOLD_VIOLATION`) are consolidated in **`10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md`**. Prior `#3472` UTC wall-clock expiration (`now_utc > lease_expires_at_utc`), 4-state naming, and `ERR_STALE_FENCING_TOKEN` are **retired** under `#4245`. Strictly binds to `I-13`, `I-16`, `I-20`, `I-22`, and `GOV-DOC-001`/`GOV-DOC-002`; introduces zero new invariants beyond `I-24`.

## 1. `BEGIN IMMEDIATE` & Lock-Free Coordination Discipline (Rank 0)

Every Phase-1 SQLite write transaction MUST open with `BEGIN IMMEDIATE`, enforce a unified `PRAGMA busy_timeout` (5s baseline), and obey `max_write_txn_ms` (default `50 ms`, `I-22`):
- **Zero External I/O Under Write Lock**: Executing outbound RPCs, cross-service coordination, Owner I remote authorization waits, LLM/model inference, or human/policy approval waits while holding a SQLite write lock is strictly forbidden (`ERR_LOCK_HOLD_VIOLATION`).

## 2. Logical Storage Tables & Monotonic Clock Alignment

| Logical Table | Aligned Schema & Invariants (SSOT: `sqlite-durability-profile-v1-intent-lease-fencing-contract.md` §2) |
|---|---|
| `storage_fencing_clock` | `(scope_key PK, highest_fencing_token)` — strictly monotonic per-scope local fencing counter (`I-13`, `I-16`) |
| `storage_write_intents` | `(intent_id PK, idempotency_key UNIQUE, operation_type, target_scope_ref, lease_owner, lease_epoch, boot_id, clock_epoch, lease_deadline_mono_ms, clock_skew_grace_ms, state ∈ {PENDING, LEASED, COMMITTED, ABORTED, EXPIRED}, owner_domain_ref, created_at_utc, updated_at_utc)` — **monotonic `lease_deadline_mono_ms` + `clock_skew_grace_ms` scoped to `(boot_id, clock_epoch)` only; UTC wall-clock expiration and cross-restart raw monotonic comparison (`ERR_CLOCK_DOMAIN_MISMATCH`) are strictly prohibited** (`created_at_utc`/`updated_at_utc` are audit-only). |

## 3. Two-Phase Short-Txn Visibility Flip & `v_visible_*` Read Isolation

Multi-step or externally coordinated writes MUST split into two short `BEGIN IMMEDIATE` transactions separated by Rank 0 lock-free coordination:
1. **Txn 1 (Prepare Hidden Intent)**: Atomically increment `storage_fencing_clock.highest_fencing_token` / `lease_epoch` to `T`, insert `storage_write_intents` in `LEASED` (hidden; retiring legacy `PREPARED_HIDDEN`), persist hidden payload rows, and commit immediately.
2. **Rank 0 Lock-Free Coordination**: Perform external coordination, Owner I authorization attestation, or artifact staging without holding any SQLite lock.
3. **Txn 2 (CAS Visibility Flip)**: Execute atomic CAS guarded by `state = 'LEASED' AND lease_epoch = :T` -> transition intent and payload rows to `COMMITTED` (retiring legacy `VISIBLE_COMMITTED`) with gap-free `commit_watermark`. If fenced or mismatched, abort fail-closed and return `LEASE_EPOCH_STALE` (superseding `ERR_STALE_FENCING_TOKEN`, `I-16`).
- **Normal Read Isolation (`v_visible_*`)**: All normal read queries MUST filter `state = 'COMMITTED'` (via `v_visible_*` views/predicates); `PENDING`, `LEASED`, `EXPIRED`, and `ABORTED` rows MUST have zero exposure to normal readers (`I-13`, `I-20`).

## 4. Monotonic Orphan Reconciler & `OPEN-STORAGE-01` Authority Boundary

- **Monotonic Expired Orphan Fencing**: A background reconciler detects intents whose **monotonic** `lease_deadline_mono_ms + clock_skew_grace_ms` has elapsed (never wall-clock `now_utc > lease_expires_at_utc`), atomically increments `storage_fencing_clock.highest_fencing_token` to `T' > T`, transitions the orphan through `EXPIRED` -> `ABORTED` (retiring `ABORTED_CLEANED`), and reclaims hidden rows without consuming or stalling `commit_watermark`, so any delayed holder of `T` receives `LEASE_EPOCH_STALE`.
- **`OPEN-STORAGE-01` Strict Boundary**: Owner G physical intent/visibility receipts record storage persistence state ONLY and MUST NOT advance Owner D (canonical/forget), Owner E (compiler), or Owner I (authorization/erasure) semantic state machines.

## 5. Falsifiable Acceptance Gates (`GATE-SR20-05-01`..`06`)

- `GATE-SR20-05-01`: All Phase-1 write paths use `BEGIN IMMEDIATE` + unified `PRAGMA busy_timeout` + `max_write_txn_ms` (default `50 ms`); injected outbound RPC inside write lock returns `ERR_LOCK_HOLD_VIOLATION`.
- `GATE-SR20-05-02`: Txn 1 hidden (`PENDING`/`LEASED`) rows remain 100% invisible to concurrent `v_visible_*` readers until Txn 2 CAS commits `COMMITTED`.
- `GATE-SR20-05-03`: Background reconciler uses strictly monotonic `lease_deadline_mono_ms + clock_skew_grace_ms` (zero wall-clock comparison), advances `highest_fencing_token` to `T' > T`, transitions expired orphans `EXPIRED -> ABORTED`, and rejects delayed writer `T` with `LEASE_EPOCH_STALE`.
- `GATE-SR20-05-04`: Duplicate `idempotency_key` replay on a `COMMITTED` intent returns `ALREADY_COMMITTED` with zero double visibility flip (`I-16`) and zero cross-`scope_key` fencing interference (`I-13`).
- `GATE-SR20-05-05`: `OPEN-STORAGE-01` conformance proves Owner G physical receipts never mutate D/E/I domain state transitions.
- `GATE-SR20-05-06`: Full EN/zh-CN mirror parity, zero new top-level invariants beyond `I-24`, and zero physical crate bindings pass `GOV-DOC-001` and `GOV-DOC-002`.
