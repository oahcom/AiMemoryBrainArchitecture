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
        - "Issue #3469 (SR20-02): English mirror of canonical version layout, CAS contention, and as-of pagination contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3469 (SR20-02); runtime verification remains OPEN/Unverified."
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
    source: "03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md"
  steward: "Owner D (Primary: Memory Brain / Canonical Store), Owner G (Storage / Consistency), Owner E (Memory Compiler), Owner F (Memory Runtime)"
---

# Canonical Version Layout, CAS Contention, and As-Of Pagination Contract (`SR20-02`)

- Source: [Canonical root contract](../../../03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md)
- Source revision: 037871207cd123a11f2216048f33df576009381f
- Chinese counterpart: [规范版本物理布局、CAS 竞争退避与 As-Of 游标分页契约](../../zh-CN/03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3469` / `SR20-02`; binds to `I-04`, `I-05`, `I-15`, `I-16`, `I-22`, `GOV-DOC-001`/`002`; does not introduce new top-level invariants beyond `I-24`).

## 1. Dual-Table Layout, Single-ACID Commit & CAS Coalescing

- Split immutable `memory_versions_append_only` (5-axis time separation `I-15`) from compact `memory_current_projection` (`<= 2,048 B`/row; projection rows MUST produce zero overflow pages with `fillfactor = 80` and in-page update ratio `>= 85%`).
- Every commit runs in one 4-step local ACID txn (CAS projection -> append version -> `memory_outbox_events` with `idempotency_key` -> return tuple; zero external RPC/inference).
- `CAS_VERSION_CONFLICT` uses Full Jitter (`T_base=10ms`, `T_cap=320ms`, `K_max=5`, `T_total <= 1,000ms` -> `CAS_RETRY_EXHAUSTED`); Owner E micro-batch coalescing caps at `<= 50 ms` and `<= 16` candidates while preserving all `evidence_refs`.

## 2. Outbox Backpressure, Keyset As-Of Pagination & Lazy `ContentRef`

- Linked to `SR18-01` (`#3439`): `L0 Normal` (`<1k/<5s/<1GB`), `L1 Warn` (`BACKPRESSURE_ADVISORY`), `L2 Throttle` (`>=10k/30s/5GB`, `OUTBOX_LAG_THROTTLED`), `L3 Shed` (`>=50k/180s/15GB` or inactive `>30m`, `OUTBOX_SATURATED`).
- Composite indexes MUST lead with `scope_id`; `OFFSET` is forbidden and MUST return `INVALID_PAGINATION_MODE`; keyset cursor `(snapshot_commit_seq, sort_axis_value, memory_id, version_id)` with `commit_seq <= snapshot_commit_seq`, `page_size <= 200`, chain walk `<= 1,000`.
- Lazy `ContentRef` dereference caps at `<= 16` items & `<= 1 MiB` (`EVIDENCE_BUDGET_EXCEEDED`, `EVIDENCE_AUTHZ_DENIED`).

## 3. Falsifiable Acceptance Gates (`GATE-SR20-02-01`..`06`)

- `GATE-SR20-02-01..06` verify: projection size/HOT/zero-RPC txn, CAS Full Jitter + Owner E coalescing `evidence_refs` preservation, `L0..L3` outbox backpressure, `OFFSET` rejection + keyset as-of stability, lazy `ContentRef` budget/authz, and `GOV-DOC-001`/`002` parity.
