---
document_metadata:
  domain: consistency-recovery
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
        - "Issue #3118: Phase 1 SQLiteDurabilityProfile-V1 Intent/Lease fencing contract"
        - "Issue #3472 (SR20-05): consolidated into this single Phase 1 Intent/Lease SSOT"
        - "Issue #4245 (SSOT-4): unified monotonic-clock Intent/Lease SSOT, state machine, and error codes"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror of pure-architecture Phase 1 unified SSOT contract for Issues #3118, #3472, and #4245; does not claim Tier 2 runtime verification."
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
    canonical_scope: "English mirror of unified Phase 1 SQLiteDurabilityProfile-V1 Intent/Lease SSOT (#3118, #3472, #4245)"
    canonical_scope_id: "consistency-recovery/sqlite-durability-profile-v1-intent-lease-fencing-contract"
    canonical_scope_keywords:
      - "sqlite"
      - "durability"
      - "intent-lease"
      - "fencing"
      - "storage-consistency"
      - "monotonic-clock"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md"
---

- Source: [Canonical source](../../../10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md)
- Source revision: e217f9a3cd22a9e9744041f5fb66ba24260ec2ce
# Phase 1 SQLiteDurabilityProfile-V1 Intent/Lease Fencing and Authority Boundary Contract (Unified SSOT)

- Status: **Draft Proposed Contract / Informative (Pending Owner D/E/G Ratification)**
- Authority & Consolidation Notice: This document is the **sole unified Phase 1 Intent/Lease & Short-Transaction SSOT** consolidating `#3118` and `#3472` (`SR20-05`) under Issue `#4245` (`SSOT-4`). Companion document `10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md` (`SR20-05`) is a non-canonical alignment shim pointing here. RFC 2119 keywords (`MUST`, `MUST NOT`) in §§1–5 express **proposed** contract requirements that become binding only upon formal Owner ratification; this document introduces zero new top-level invariants beyond `I-01`–`I-24` and claims zero Tier 2 runtime conformance.

## 1. Authority Boundary, Mode A Scope, and CMS §17 Conflict Resolution

Owner D (`03-memory-brain`) is the sole logical authority for `CanonicalCommitCursor` and `ForgetFence`. In **Phase 1 (Mode A: Single-DB `brain.sqlite` co-located primary store, V3 OD-01)**, `10-storage-consistency` operates strictly as a physical durability and atomicity adapter contract (`SQLiteDurabilityProfile-V1`) and MUST NOT act as an independent logical authority. Per `OPEN-STORAGE-01`, Owner G physical intent/visibility receipts record storage persistence state ONLY and MUST NOT advance Owner D (canonical/forget), Owner E (compiler), or Owner I (authorization/erasure) semantic state machines. Historical wording in `03-memory-brain/canonical-memory-store.md` §17 attributing Forget Fence authority to Owner I is superseded by `AID-2026-089` and `01-system-architecture/forget-fence-and-completion-contract.md`; zero dual-authority semantics are permitted. Local `lease_epoch` / `storage_fencing_clock` tokens are scoped strictly to Phase 1 `brain.sqlite` and MUST NOT be conflated with Phase 2+ distributed `fencing_epoch` or `barrier_epoch`.

## 2. Anti-Split-Brain Intent/Lease State Machine & Monotonic Clock Invariant

**Monotonic Clock & Bounded Skew Window (Wall-Clock Prohibited):** Lease expiration and orphan reclamation MUST be governed strictly by SQLite-persisted **monotonic logical lease deadlines** (`lease_deadline_mono_ms`) plus an explicit bounded clock-skew grace window (`clock_skew_grace_ms`, aligned with `five-domain-physical-consistency-and-lock-order.md` §2.4). Using UTC wall-clock comparison (`now_utc > lease_expires_at_utc`) for lease expiration or orphan cleanup is **strictly prohibited** because NTP adjustments and sleep/wake jumps can prematurely fence active writers or strand orphans indefinitely. Audit timestamps (`created_at_utc`, `updated_at_utc`) are informative telemetry only.

**Cross-Restart Monotonic Clock Domain (`boot_id` / `clock_epoch`), Restart Fencing, and Rebasing (Fail-Closed):** Because monotonic clocks reset across process, container, VM, or host restarts, raw `lease_deadline_mono_ms` and `permission_attestation.expires_at_mono_ms` values are valid **strictly within a single `(boot_id, clock_epoch)` clock domain** (and for authorization attestations, a single `lease_epoch`); comparing a persisted `lease_deadline_mono_ms` or `expires_at_mono_ms` against a live monotonic reading from a different `boot_id` or `clock_epoch` is **strictly prohibited** (`ERR_CLOCK_DOMAIN_MISMATCH`). On every startup/recovery, the coordinator MUST atomically establish `(current_boot_id, current_clock_epoch = prior.clock_epoch + 1)` in `storage_clock_domain` inside a short `BEGIN IMMEDIATE` transaction. Any non-terminal intent (`PENDING`, `LEASED`, or `EXPIRED`) whose persisted `persisted.boot_id != current_boot_id` OR `persisted.clock_epoch != current_clock_epoch` MUST be **immediately treated as expired/preemptable (Fail-Closed)** without comparing raw monotonic deadlines: (1) every prior-domain `LEASED` intent MUST immediately transition `LEASED -> EXPIRED` and strictly advance `storage_fencing_clock.highest_fencing_token` (`T' > T`) so any surviving zombie writer receives `LEASE_EPOCH_STALE`; (2) every prior-domain `PENDING` intent MUST immediately enter the Orphan Crash Recovery Boundary (`PENDING -> ABORTED` if unrecoverable, or `PENDING -> EXPIRED` if reclaimable); (3) explicit re-lease (`EXPIRED -> LEASED`) or any lease renewal MUST rebase `(boot_id, clock_epoch)` to `(current_boot_id, current_clock_epoch)`, increment `lease_epoch`, compute a fresh `lease_deadline_mono_ms` strictly relative to the new clock domain, and **invalidate any prior Owner I `permission_attestation`**; and (4) Txn 2 MUST verify exact equality `(permission_attestation.boot_id, permission_attestation.clock_epoch, permission_attestation.lease_epoch) == (storage_clock_domain.current_boot_id, storage_clock_domain.clock_epoch, current_intent.lease_epoch)` before evaluating `now_mono_ms <= expires_at_mono_ms`, forcing fresh Rank 0 re-authorization after any restart or lease renewal.

**Logical Storage Tables:**
- `storage_clock_domain(domain_key PK, current_boot_id, clock_epoch)` — durable monotonic clock-domain identity and strictly monotonic incarnation counter incremented on every restart.
- `storage_fencing_clock(scope_key PK, highest_fencing_token)` — strictly monotonic per-scope local fencing counter (`I-13`, `I-16`).
- `storage_write_intents(intent_id PK, idempotency_key UNIQUE, operation_type, target_scope_ref, lease_owner, lease_epoch, boot_id, clock_epoch, lease_deadline_mono_ms, clock_skew_grace_ms, state ∈ {PENDING, LEASED, COMMITTED, ABORTED, EXPIRED}, owner_domain_ref, created_at_utc, updated_at_utc)`.

**Atomic 1:1 Cross-Record Identity & Lease Binding (`storage_write_intents` ↔ `compile_outbox`):** Whenever a `storage_write_intents` row backs a compile-outbox publication (`03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md`), `compile_outbox` MUST carry an immutable 1:1 foreign-key identity column `compile_intent_id NOT NULL UNIQUE REFERENCES storage_write_intents(intent_id)` persisted atomically in Txn 1 (with `PRAGMA foreign_keys=ON`), and `storage_write_intents.lease_epoch` and `compile_outbox.lease_fence_token` MUST maintain an **atomic 1:1 binding** inside the same `brain.sqlite` `BEGIN IMMEDIATE` transaction: Txn 1 lease acquisition (`PENDING -> LEASED`), expiry re-lease (`EXPIRED -> LEASED`), preemption, and any `lease_epoch + 1` renewal MUST atomically bind `current_outbox.compile_intent_id == current_intent.intent_id` and set `current_outbox.lease_fence_token == current_intent.lease_epoch` to the identical strictly monotonic value. At Txn 2 (`AtomicWriteUnitOfWork`), cross-intent pairing is strictly prohibited (and because `lease_epoch` is not assumed globally unique across distinct intents, numeric lease equality alone is insufficient): Txn 2 MUST explicitly verify ALL THREE of: (a) end-to-end cross-record identity equality (`incoming.compile_intent_id == current_outbox.compile_intent_id == current_intent.intent_id == permission_attestation.valid_at_intent_id`, `current_intent.state == LEASED`, and `current_outbox.state == IN_FLIGHT`), (b) immutable outbox primary key and payload digest binding (`incoming.outbox_id == current_outbox.outbox_id` and `incoming.payload_digest == current_outbox.payload_digest`), and (c) lease-epoch equality (`permission_attestation.lease_epoch == current_intent.lease_epoch == current_outbox.lease_fence_token == incoming.lease_fence_token`); any `incoming` cross-intent mismatch, `outbox_id`/payload-digest mismatch, state mismatch, divergence, or stale token MUST immediately fail closed and reject with `LEASE_EPOCH_STALE`.

Every commit MUST atomically CAS-verify `incoming.intent_id == current.intent_id` (and for compile-outbox-backed commits, `incoming.compile_intent_id == current_outbox.compile_intent_id == current_intent.intent_id`, `incoming.outbox_id == current_outbox.outbox_id`, and `incoming.payload_digest == current_outbox.payload_digest`) together with `incoming.lease_epoch == current.lease_epoch` (strictly monotonic), and `commit_watermark` MUST be allocated atomically inside the single-writer `BEGIN IMMEDIATE` commit point without gaps (`ABORTED` and `EXPIRED` intents MUST NOT consume or stall the watermark).

**Normal Read Isolation (`v_visible_*`):** All normal read queries MUST filter `state = 'COMMITTED'` (via `v_visible_*` views/predicates). Intents and staged payloads in `PENDING`, `LEASED`, `EXPIRED`, or `ABORTED` MUST have zero exposure to normal readers (`I-13`, `I-20`).

| Current State | Trigger / Event | Next State | Normative Invariant & Canonical Error Code |
|---|---|---|---|
| `PENDING` | Acquire valid lease (`lease_epoch + 1`) | `LEASED` | Single active writer holds strictly monotonic `lease_epoch`; rows remain hidden from `v_visible_*`. |
| `PENDING` | Orphan crash recovery timeout (same-domain monotonic deadline + grace expired, or cross-restart `boot_id`/`clock_epoch` mismatch; reclaimable) | `EXPIRED` | Unleased orphan expires into reclaimable hidden state; MUST NOT consume or stall `commit_watermark`. |
| `PENDING` | Orphan crash recovery (unrecoverable orphan abort) or explicit cancel/validation reject | `ABORTED` | Terminal hidden state; zero visible side effects; MUST NOT consume or stall `commit_watermark`. |
| `LEASED` | Valid CAS(`lease_epoch`) visibility-flip commit | `COMMITTED` | Atomically allocates gap-free `commit_watermark`; transitions payload to `v_visible_*` snapshot. |
| `LEASED` | Writer abort or fail-closed error | `ABORTED` | Terminal hidden state; readers observe only prior `COMMITTED` snapshots. |
| `LEASED` | Same-domain `lease_deadline_mono_ms + clock_skew_grace_ms` exceeded OR cross-restart `boot_id`/`clock_epoch` mismatch | `EXPIRED` | Reconciler immediately advances `storage_fencing_clock` (`T' > T`) without cross-restart raw monotonic comparison; stale writer loses fencing right and receives `LEASE_EPOCH_STALE`. |
| `EXPIRED` | Re-lease recovery (`lease_epoch + 1` + rebase to `(current_boot_id, current_clock_epoch)`) | `LEASED` | New writer increments `lease_epoch`, rebases clock-domain tuple and `lease_deadline_mono_ms`, and forces fresh Rank 0 `permission_attestation` bound to the new `(boot_id, clock_epoch, lease_epoch)`; prior holder and prior attestations remain fenced (`LEASE_EPOCH_STALE` / `ERR_CLOCK_DOMAIN_MISMATCH`). |
| `EXPIRED` | Recovery abort / hidden row reclamation | `ABORTED` | Terminal hidden state; hidden payload rows reclaimed; watermark unaffected. |
| `COMMITTED` | Idempotent crash-reentry on same `(intent_id, idempotency_key)` | `COMMITTED` | MUST return `ALREADY_COMMITTED` for deterministic receipt reconstruction (`I-16`). |

**Publication-Gate Visibility-Projection Labels (`PREPARED_HIDDEN` / `COMMITTED_VISIBLE` / `ABORTED_HIDDEN`) & Retired `#3472` Mapping (Unambiguous Total Function):** The three labels `PREPARED_HIDDEN`, `COMMITTED_VISIBLE`, and `ABORTED_HIDDEN` used in `03-memory-brain/forget-fence-operation-and-publication-gate.md` (§7.1 `PublicationGateCommitProof.intent_state`, Phase 3.6 §3.2, and Phase 1 Decoupling) are **derived publication-gate visibility-projection labels**—NOT an independent second storage state machine and NOT free-form aliases. Physical persistence and CAS transitions MUST execute exclusively on the sole 5-state enum `storage_write_intents.state ∈ {PENDING, LEASED, COMMITTED, ABORTED, EXPIRED}`, and `PublicationGateCommitProof.intent_state` is uniquely derived by the following deterministic total projection:
- `PREPARED_HIDDEN` ← unique projection of physical non-terminal hidden states `{PENDING, LEASED, EXPIRED}` (zero visibility in `v_visible_*`; ambiguous/timed-out intents remain `PREPARED_HIDDEN` and keep overlapping Forget barriers open until reconciled). When migrating legacy `#3472` (`SR20-05`) labels to physical storage state: unleased pre-lease `PREPARED_HIDDEN` -> `PENDING`, active leased `PREPARED_HIDDEN` -> `LEASED`, and `COMMIT_PENDING` -> `LEASED`.
- `COMMITTED_VISIBLE` ← unique 1-to-1 projection of physical terminal state `COMMITTED` (supersedes legacy `#3472` `VISIBLE_COMMITTED`; atomically visible in `v_visible_*` with gap-free `commit_watermark`).
- `ABORTED_HIDDEN` ← unique 1-to-1 projection of physical terminal state `ABORTED` (supersedes legacy `#3472` `ABORTED_CLEANED`; permanently hidden, zero visibility, watermark unaffected).
- **Unique Projection Transition Rule:** Only `PREPARED_HIDDEN -> COMMITTED_VISIBLE` (realized solely by physical `LEASED -> COMMITTED` under valid CAS(`lease_epoch`)) and `PREPARED_HIDDEN -> ABORTED_HIDDEN` (realized solely by physical `{PENDING, LEASED, EXPIRED} -> ABORTED`) are legal visibility-projection transitions; `COMMITTED_VISIBLE` and `ABORTED_HIDDEN` are irreversible terminal projections. Legacy error code `ERR_STALE_FENCING_TOKEN` is superseded by canonical `LEASE_EPOCH_STALE`.

**Orphan Crash Recovery Boundary (`PENDING -> ABORTED | EXPIRED`):** During crash recovery of an unleased `PENDING` intent, the recovery coordinator MUST transition the intent directly to `ABORTED` when unrecoverable (e.g., corrupt payload, invalidated scope, policy-disallowed retry) and to `EXPIRED` only when structurally valid past its monotonic orphan recovery timeout + grace window and eligible for explicit re-lease (`EXPIRED -> LEASED`) or deferred cleanup (`EXPIRED -> ABORTED`). Under both outcomes, `ABORTED` and `EXPIRED` MUST NOT allocate, consume, advance, or stall `commit_watermark`.

## 3. Short `BEGIN IMMEDIATE` Invariant, Rank 0 Lock-Free I/O, and Durability Baseline

Every Phase 1 SQLite write transaction MUST open with `BEGIN IMMEDIATE`, enforce a unified `PRAGMA busy_timeout` (5s baseline), and obey `max_write_txn_ms` (default `50 ms`, `I-22`). Multi-step or externally coordinated writes MUST split into two short `BEGIN IMMEDIATE` transactions (Txn 1: persist `PENDING`/`LEASED` hidden intent and commit; Lock-Free Rank 0 coordination/authz; Txn 2: atomic CAS(`lease_epoch`) flip to `COMMITTED`). Inside an open `BEGIN IMMEDIATE` transaction, implementations MUST perform bounded local metadata and intent writes only and MUST NOT perform network I/O, external callbacks, Owner I remote RPCs, LLM/inference calls, or unbounded scans (Rank 0 Lock-Free I/O Iron Law); any attempt to execute forbidden external I/O under a write lock MUST fail fast with `ERR_LOCK_HOLD_VIOLATION`. Baseline durability requires SQLite WAL mode, `PRAGMA synchronous=FULL`, `PRAGMA foreign_keys=ON`, and single-writer serialization. On lock contention, `SQLITE_BUSY` MUST return retryable `STORAGE_BUSY_RETRYABLE` and MUST NOT silently downgrade durability.

## 4. Unified Canonical Error Code Table

| Canonical Error Code | Supersedes | Trigger Condition & Fail-Closed Disposition |
|---|---|---|
| `LEASE_EPOCH_STALE` | `ERR_STALE_FENCING_TOKEN` (`#3472`) | Stale, mismatched, or fenced `lease_epoch` / `storage_fencing_clock` at CAS commit; abort fail-closed with zero visibility. |
| `ALREADY_COMMITTED` | — | Idempotent replay / crash-reentry on an already `COMMITTED` intent; return durable receipt without double visibility flip (`I-16`). |
| `STORAGE_BUSY_RETRYABLE` | — | SQLite `SQLITE_BUSY` / 5s lock-acquisition timeout; abort cleanly without partial writes or durability downgrade. |
| `ERR_LOCK_HOLD_VIOLATION` | — | Outbound RPC, external authz wait, or network I/O attempted inside an active `BEGIN IMMEDIATE` write lock (Rank 0 violation); fail fast. |
| `ERR_CLOCK_DOMAIN_MISMATCH` | — | Persisted `(boot_id, clock_epoch)` differs from active `storage_clock_domain` during live deadline evaluation; fail closed, forbid raw cross-restart monotonic comparison, and force restart-fencing recovery (`-> EXPIRED` + `storage_fencing_clock` advance). |

## 5. F8 Two-Tier Gate Separation and Fail-Closed Vectors

| Gate Tier | Scope | Verification Boundary |
|---|---|---|
| Tier 1 (Proposed Normative Contract — Pending Ratification) | Unified Phase 1 authority boundary, monotonic-clock Intent/Lease 5-state machine, short `BEGIN IMMEDIATE` + Rank 0 lock-free I/O invariant | Proposed pure-architecture SSOT contract pending Owner D/E/G ratification in `10-storage-consistency`; zero `crates/**` edits. |
| Tier 2 (Runtime Evidence) | Crash, power-loss, NTP wall-clock-jump immunity, and `SQLITE_BUSY` fault-injection tests | Downstream runtime verification evidence (`NOT RUN`); NOT claimed by this Phase 1 design contract. |

Negative Fail-Closed vectors: (1) stale `lease_epoch` commit MUST fail with `LEASE_EPOCH_STALE`; (2) duplicate commit on a `COMMITTED` intent MUST return `ALREADY_COMMITTED`; (3) lock contention MUST surface `STORAGE_BUSY_RETRYABLE`; (4) any forbidden transaction-interior I/O or external wait MUST fail fast with `ERR_LOCK_HOLD_VIOLATION` and zero partial writes; (5) NTP wall-clock jump (forward or backward) MUST NOT trigger premature lease expiry or stall monotonic orphan reclamation; (6) after process/host restart (`boot_id` or `clock_epoch` changes), any non-terminal intent from a prior clock domain MUST immediately become `EXPIRED`/preemptable with `storage_fencing_clock` advanced (never surviving via raw cross-restart `lease_deadline_mono_ms` comparison), and re-lease MUST rebase `(boot_id, clock_epoch)` before computing a new deadline.
<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
