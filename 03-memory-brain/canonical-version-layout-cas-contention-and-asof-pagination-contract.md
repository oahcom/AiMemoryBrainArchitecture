---
document_metadata:
  domain: "memory-brain"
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
        - "Issue #3469 (SR20-02): Dual-table canonical layout, single-ACID CAS contention/backoff, 4-level outbox backpressure, keyset as-of pagination, and lazy ContentRef budget"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3469 (SR20-02); runtime conformance remains OPEN/Unverified."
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
    canonical_scope: "Dual-table append-only canonical layout, compact current projection, CAS contention/coalescing, 4-level outbox lag, keyset as-of pagination, and lazy ContentRef dereference"
    canonical_scope_id: "memory-brain/canonical-version-layout-cas-asof-pagination"
    canonical_scope_keywords:
      - "canonical-version-layout"
      - "cas-contention"
      - "outbox-backpressure"
      - "keyset-asof-pagination"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md"
  steward: "Owner D (Primary: Memory Brain / Canonical Store), Owner G (Storage / Consistency), Owner E (Memory Compiler), Owner F (Memory Runtime)"
---

# Canonical Version Layout, CAS Contention, and As-Of Pagination Contract (`SR20-02`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3469` / `SR20-02`)
> **Authority & Boundaries**: Complements `03-memory-brain/canonical-memory-store.md` (deferred Stage-2 back-link for zero file collision) and links outbox backpressure to `SR18-01` (`#3439`). Never touches `#3254`. Strictly binds to canonical invariants `I-04`, `I-05`, `I-15`, `I-16`, `I-22`, and `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce new top-level invariants beyond `I-24`.

## 1. Dual-Table Physical Layout & 4-Step Single-ACID Transaction

Canonical storage separates immutable history from hot mutable heads across two tables (`I-04`, `I-15`):
- **`memory_versions_append_only`**: Strictly immutable append-only rows preserving the full 5-axis temporal separation (`I-15`).
- **`memory_current_projection`**: Compact head pointer row capped at `<= 2,048 B` per row (`I-22`). Projection rows MUST avoid overflow pages and maintain compact in-page update density (`fillfactor = 80`, in-page update ratio `>= 85%`).
- **4-Step Single Local ACID Transaction**: Every canonical commit executes strictly within one local database transaction with **zero external RPC or inference calls**: (1) CAS-update `memory_current_projection` on expected version, (2) append immutable row into `memory_versions_append_only`, (3) insert `memory_outbox_events` with `idempotency_key` (`I-16`), and (4) return the committed `(memory_id, version_id, commit_seq)` tuple.

## 2. CAS Contention, Full Jitter Backoff & Owner E Write Coalescing

- On version mismatch, the store returns `CAS_VERSION_CONFLICT` with current head metadata. Callers retry using **Full Jitter** exponential backoff: `T_base = 10 ms`, `T_cap = 320 ms`, `K_max = 5`, total wall budget `T_total <= 1,000 ms`; exceeding budget returns `CAS_RETRY_EXHAUSTED` (`I-22`).
- **Owner E Micro-Batch Coalescing**: Under hot-key contention, Owner E may coalesce concurrent candidate deltas for the same `memory_id` within a bounded window (`<= 50 ms` and `<= 16` candidates) while preserving **100% of `evidence_refs`** without lossy truncation (`I-05`).

## 3. 4-Level Outbox Lag Backpressure (Linked to `SR18-01` / `#3439`)

| Level | Threshold Trigger (Pending Rows / Lag / Log-Queue Bytes) | Mandatory System Action / Error Code |
|---|---|---|
| `L0 Normal` | `< 1k` rows AND `< 5 s` AND `< 1 GB` | Normal admission |
| `L1 Warn` | `>= 1k` rows OR `>= 5 s` OR `>= 1 GB` | Emit `BACKPRESSURE_ADVISORY` telemetry |
| `L2 Throttle` | `>= 10k` rows OR `>= 30 s` OR `>= 5 GB` | Rate-limit non-critical writes (`OUTBOX_LAG_THROTTLED`) |
| `L3 Shed` | `>= 50k` rows OR `>= 180 s` OR `>= 15 GB` OR inactive `> 30 m` | Fail-closed shed low-priority ingestion (`OUTBOX_SATURATED`) |

## 4. Keyset As-Of Pagination & Lazy `ContentRef` Dereference

- **Scope-First & No `OFFSET`**: All composite indexes MUST lead with `scope_id`. SQL `OFFSET` pagination is strictly forbidden and MUST return `INVALID_PAGINATION_MODE` (`I-22`).
- **Snapshot Keyset Cursor**: Cursors encode `(snapshot_commit_seq, sort_axis_value, memory_id, version_id)` and filter strictly by `commit_seq <= snapshot_commit_seq`. Bounded caps: `page_size <= 200` and lineage chain walk `<= 1,000` versions.
- **Lazy `ContentRef` Dereference**: Canonical reads return `ContentRef` handles by default; explicit dereference is bounded to `<= 16` items and `<= 1 MiB` per request (`EVIDENCE_BUDGET_EXCEEDED` on overflow, `EVIDENCE_AUTHZ_DENIED` on missing scope/principal authorization).

## 5. Falsifiable Acceptance Gates (`GATE-SR20-02-01`..`06`)

- `GATE-SR20-02-01`: `memory_current_projection` rows stay `<= 2,048 B` (zero overflow pages; `fillfactor = 80`, in-page update ratio `>= 85%`) and 4-step txn executes zero external RPCs.
- `GATE-SR20-02-02`: Concurrent writers trigger `CAS_VERSION_CONFLICT`, obey Full Jitter (`10 ms`..`320 ms`, `K_max = 5`, `T_total <= 1,000 ms` -> `CAS_RETRY_EXHAUSTED`), and Owner E coalescing (`<= 50 ms`, `<= 16`) preserves 100% of `evidence_refs`.
- `GATE-SR20-02-03`: Outbox lag transitions deterministically across `L0..L3` (`BACKPRESSURE_ADVISORY`, `OUTBOX_LAG_THROTTLED`, `OUTBOX_SATURATED`).
- `GATE-SR20-02-04`: `OFFSET` queries return `INVALID_PAGINATION_MODE`; keyset as-of cursors (`commit_seq <= snapshot_commit_seq`) return duplicate-free pages under concurrent writes with `page_size <= 200` and chain walk `<= 1,000`.
- `GATE-SR20-02-05`: Lazy `ContentRef` dereference enforces `<= 16` items / `<= 1 MiB` (`EVIDENCE_BUDGET_EXCEEDED`) and scope authz (`EVIDENCE_AUTHZ_DENIED`).
- `GATE-SR20-02-06`: Full EN/zh-CN mirror parity, zero new top-level invariants beyond `I-24`, and zero physical crate bindings pass `GOV-DOC-001` and `GOV-DOC-002`.
