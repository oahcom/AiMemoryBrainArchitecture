---
document_metadata:
  domain: consistency-recovery
  role: design-specification
  steward: "Owner D (co-sign Owner E)"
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
      last_verified_date: "2026-12-10"
      last_verification_note: "Pure-architecture Phase 1 contract for Issue #3118; does not claim Tier 2 runtime crash/power-loss verification."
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
    canonical_scope: "Phase 1 SQLiteDurabilityProfile-V1 Intent/Lease fencing, authority boundary, and CMS §17 conflict resolution for Issue #3118"
    canonical_scope_id: "consistency-recovery/sqlite-durability-profile-v1-intent-lease-fencing-contract"
    canonical_scope_keywords:
      - "sqlite"
      - "durability"
      - "intent-lease"
      - "fencing"
      - "storage-consistency"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md"
---

# Phase 1 SQLiteDurabilityProfile-V1 Intent/Lease Fencing and Authority Boundary Contract

- Source: [10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md](../../../10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md)
- Source revision: 2b5891ad172a5adf6b5c6e4f7a6fde7a175ee205
- Status: **Draft Proposed Contract / Informative (Pending Owner D/E Ratification)**
- Authority note: This document is a **Draft Proposed Contract** (`normative_status: Informative`) pending Owner D/E ratification. RFC 2119 keywords (`MUST`, `MUST NOT`) in §§1–4 express **proposed** contract requirements that become binding only upon formal Owner ratification and promotion to `Normative`; this document does not claim current normative authority or Tier 2 runtime conformance.


## 1. Authority Boundary and CMS §17 Conflict Resolution

Owner D (`03-memory-brain`) is the sole logical authority for `CanonicalCommitCursor` and `ForgetFence`. In Phase 1, `10-storage-consistency` operates strictly as a physical durability and atomicity adapter contract (`SQLiteDurabilityProfile-V1`) and MUST NOT act as an independent logical authority. Historical wording in `03-memory-brain/canonical-memory-store.md` §17 attributing Forget Fence authority to Owner I is superseded by `AID-2026-089` and `01-system-architecture/forget-fence-and-completion-contract.md`; zero dual-authority semantics are permitted.

## 2. Anti-Split-Brain Intent/Lease State Machine

Lease expiration is governed by SQLite-persisted monotonic logical lease deadlines with an explicit bounded clock-skew grace window. Every commit MUST atomically CAS-verify a strictly monotonic `lease_epoch`, and `commit_watermark` MUST be allocated atomically inside the single-writer `BEGIN IMMEDIATE` commit point without gaps (`ABORTED` and `EXPIRED` intents MUST NOT consume or stall the watermark).

| Current State | Trigger / Event | Next State | Normative Invariant & Error Code |
|---|---|---|---|
| `PENDING` | Acquire valid lease (`epoch + 1`) | `LEASED` | Single active writer holds strictly monotonic `lease_epoch`. |
| `PENDING` | Orphan crash recovery timeout (reclaimable TTL expiry) | `EXPIRED` | Unleased orphan intent expires into reclaimable state; MUST NOT consume or stall `commit_watermark`. |
| `PENDING` | Orphan crash recovery (unrecoverable / unleased orphan abort) | `ABORTED` | Terminal hidden state; orphan aborted fail-closed without lease acquisition MUST NOT consume or stall `commit_watermark`. |
| `PENDING` | Explicit cancel or validation reject | `ABORTED` | Terminal hidden state; zero visible side effects; MUST NOT consume or stall `commit_watermark`. |
| `LEASED` | Valid CAS(`lease_epoch`) commit | `COMMITTED` | Atomically allocates gap-free `commit_watermark`; visible snapshot. |
| `LEASED` | Writer abort or fail-closed error | `ABORTED` | Terminal hidden state; readers observe only prior `COMMITTED` snapshots. |
| `LEASED` | Logical lease deadline + grace exceeded | `EXPIRED` | Stale writer loses fencing right; subsequent commit returns `LEASE_EPOCH_STALE`. |
| `EXPIRED` | Re-lease recovery (`epoch + 1`) | `LEASED` | New writer increments `lease_epoch`; prior holder remains fenced. |
| `EXPIRED` | Recovery abort | `ABORTED` | Terminal hidden state; watermark unaffected. |
| `COMMITTED` | Idempotent crash-reentry on same intent | `COMMITTED` | MUST return `ALREADY_COMMITTED` for deterministic receipt reconstruction. |

**Orphan Crash Recovery Boundary (`PENDING -> ABORTED | EXPIRED`)**: During crash recovery of an unleased `PENDING` intent, the recovery coordinator MUST transition the intent directly to `ABORTED` when the intent is unrecoverable (for example, incomplete/corrupt payload, invalidated scope, or policy-disallowed retry) and to `EXPIRED` only when the intent remains structurally valid past its bounded orphan recovery timeout and is eligible for explicit re-lease (`EXPIRED -> LEASED`) or deferred cleanup (`EXPIRED -> ABORTED`). Under both outcomes, the fail-closed watermark invariant holds strictly: an `ABORTED` or `EXPIRED` intent MUST NOT allocate, consume, advance, or stall `commit_watermark`.


## 3. Short `BEGIN IMMEDIATE` Invariant and Durability Baseline

Inside an open `BEGIN IMMEDIATE` transaction, implementations MUST perform bounded local metadata and intent writes only and MUST NOT perform network I/O, external callbacks, LLM or inference calls, or unbounded scans. Baseline durability requires SQLite WAL mode, synchronous durable flush semantics, and single-writer serialization. On lock contention, `SQLITE_BUSY` MUST return retryable `STORAGE_BUSY_RETRYABLE` and MUST NOT silently downgrade durability.

## 4. F8 Two-Tier Gate Separation and Fail-Closed Vectors

| Gate Tier | Scope | Verification Boundary |
|---|---|---|
| Tier 1 (Proposed Normative Contract — Pending Ratification) | Phase 1 authority boundary, Intent/Lease state machine, short `BEGIN IMMEDIATE` invariant | Proposed pure-architecture contract pending Owner D/E ratification in `10-storage-consistency`; zero `crates/**` edits. |
| Tier 2 (Runtime Evidence) | Crash, power-loss, and `SQLITE_BUSY` fault-injection tests | Downstream runtime verification evidence; NOT claimed by this Phase 1 design contract. |

Negative Fail-Closed vectors: (1) stale `lease_epoch` commit MUST fail with `LEASE_EPOCH_STALE`; (2) duplicate commit on a `COMMITTED` intent MUST return `ALREADY_COMMITTED`; (3) lock contention MUST surface `STORAGE_BUSY_RETRYABLE`; (4) any forbidden transaction-interior I/O or external wait MUST fail closed without partial writes or ghost states.
