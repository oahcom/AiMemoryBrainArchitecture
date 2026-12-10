---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3091"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Pure logical Phase 1 storage-authority contract; engine bindings and runtime conformance are not asserted."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Phase 1 storage authority split, logical durability profile, and 01 §14-§16 boundary mapping"
    canonical_scope_id: "consistency-recovery/phase-1-storage-authority-and-boundary"
    canonical_scope_keywords:
      - phase-1-storage
      - authority-split
      - durability-boundary
      - storage-port
      - system-boundaries-mapping
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md"
---

- Source: [Normative source specification](../../../10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md)
- Source revision: 64ddafb48bbbd7e11f4fe3b843e209e10085d444

# Phase 1 Storage Authority Split and Boundary Contract

- Document ID: STOR-AUTH-BOUNDARY-001
- Version: 1.0
- Related issue: #3091
- Status: Informative design proposal; Under-Review pending formal approval. This document is classified `Informative` and carries no binding force while `Candidate`; the obligations below become binding only when this contract is approved and promoted, at which point a separate governance update changes its classification to `Normative` and `Canonical`. Until then the existing normative documents named here remain controlling.
- Scope: Phase 1 Local-first single-node storage authority split, backend-neutral persistence profile invariants, Storage Port adapter obligations, and cross-layer supersession mapping.
- Non-claim: This document does not select a storage engine, specify DDL, or assert runtime, power-loss, media-erasure, or production conformance.

## 1. Purpose, authority split, and precedence

On approval, this contract would become the single authoritative home for Phase 1 persistence-boundary obligations previously scattered across domain and compiler specifications; until then the existing specifications named below remain controlling:

1. `02-domain-model` owns pure domain meaning, identity, invariants, and backend-neutral port semantics. Persistence-engine mechanics leave its ownership only when this contract is approved and separately supersedes the relevant decision; until then the approved Phase 1 SQLite adapter decision in `02-domain-model/phase-1-sqlite-adapter-contract.md` remains the controlling statement of that boundary.
2. `04-memory-compiler` owns Event ingress meaning, `Accepted` semantics, nine-state processing lifecycle, and compiler intent. Durable persistence mechanics leave its ownership only when this contract is approved and separately supersedes the relevant decision; until then `04-memory-compiler/phase-1-event-store-contract.md` remains the controlling statement of them.
3. On approval, `10-storage-consistency` would own Phase 1 single-node durability invariants, atomic write-set obligations, recovery handoffs, and authoritative Forget/Tombstone persistence projection; until then those obligations remain with the specifications that currently state them.
4. `03-memory-brain` and Runtime orchestration own application composition and the Memory Store facade boundary; a facade is not a second persistence authority.

A conflict between a persistence mechanism and an owning domain decision MUST be resolved in favor of the domain authority, and storage MUST fail closed until reconciled.

## 2. Non-interchangeable state vocabulary

This table is an interpretive cross-reference index, not a definition: it records how each term must not be read and adds no meaning of its own. The definitions are owned by `04-memory-compiler/phase-1-event-store-contract.md` and the other cited documents; where this index and an owning definition differ, the owning definition controls and this contract MUST fail closed.

| Term | Logical meaning | Must not be interpreted as |
|---|---|---|
| Accepted | `04` has durably accepted the immutable ingress envelope under its state machine | Compiled, verified, indexed, published, or canonical |
| Durable | The atomic persistence unit has crossed its declared commit boundary | Delivered, applied, or multi-node replicated |
| Commit watermark | EventStore append-order position allocated at commit linearization | Domain D `CanonicalCommitCursor`, Owner F `IndexWatermark`, or Runtime `DerivedIndexWatermark` |
| Outbox intent | Durable record that downstream compilation work is required | A dispatched queue message or completed work |
| Unknown | Commit outcome cannot yet be established from durable evidence | Commit, abort, retry with a new identity, or absence |
| Forget projection | Persistent representation of an authoritative Forget instruction | A new Forget authority or proof of media erasure |

The states `Accepted`, `Durable`, `Published`, `Applied`, and `Unknown` MUST remain distinct across interfaces, receipts, logs, and tests. No timeout, process exit, or cache miss may be treated as a terminal state.

## 3. Logical single-node durability profile

The Phase 1 Local-first profile defines one bounded single-node transactional persistence unit, not a distributed transaction coordinator:

- Write admission and the required write set MUST execute within one atomic serialized write transaction.
- Every committed write transaction MUST cross a durable commit boundary before returning success, and MUST leave zero partial externally visible effects on failure.
- Referential integrity constraints MUST remain enforced on every active persistence session.
- Write-lock contention admission MUST be bounded by a finite timeout budget (5 seconds in Phase 1).
- A persistence transaction MUST NOT perform network calls, remote coordinator waits, or unbounded external I/O.
- Ephemeral in-memory stores are test fixtures only and MUST NOT be represented as durable custody or file-backed durability evidence.

## 4. Storage Port persistence obligations

The Storage Port remains a backend-neutral contract; any conforming persistence adapter implementing that port is bound by these invariants:

1. The adapter MUST persist the immutable version, current-version pointer update, idempotency record, and Owner-issued commit reference as one atomic recoverable write set whenever required by the owning contract.
2. The adapter MUST authorize the resolved Scope before returning any idempotency receipt or reading protected state.
3. The adapter MUST NOT mint a Domain D `CanonicalCommitCursor`, `ForgetFence`, `PermissionEpoch`, or any other Owner-issued authority value.
4. The adapter MUST NOT promote a stale projection to canonical state.
5. Replaying an active idempotency key with a different request digest MUST reject with `IdempotencyConflict` and zero mutation.
6. A failed compare-and-swap MUST leave no partial version, pointer, commit-log, idempotency, receipt, or outbox mutation.
7. An indeterminate commit outcome MUST be surfaced as `Unknown` and reconciled using the original operation identity and digest.

## 5. Supersession and `01 §14–§16` authority mapping

Existing specifications remain untouched in this PR; authority boundaries are partitioned as follows:

This contract is published as a `Candidate` authority partition, not as a replacement for an existing normative document.

Authority inside a retained row is delegated, not duplicated, and takes effect only on approval. While this contract remains `Candidate` and `Under-Review`, every existing normative document retains controlling force: where its wording and this contract's wording disagree about a persistence mechanism, the existing document controls and this contract MUST fail closed until a separate, approved supersession decision moves that mechanism here; where the wording describes meaning, the existing specification always controls and this contract MUST NOT restate it. Nothing in this paragraph displaces `02-domain-model/phase-1-sqlite-adapter-contract.md`, whose approved decision remains in force, and nothing is recorded in `lifecycle.supersession.supersedes`, which stays empty because no document is replaced or withdrawn.

| Specification | Retained authority | Authority governed by `10-storage-consistency` |
|---|---|---|
| `02-domain-model` historical persistence adapter record | Historical Phase 1 decision and bounded evidence pointer | Proposed authority for Phase 1 durability profile, write-set atomicity, and recovery once this contract is approved; until then the historical record remains controlling |
| `02-domain-model/phase-1-storage-trait-contract.md` | Backend-neutral Storage Port operations, Scope, CAS, idempotency semantics | Persistence adapter realization, transaction durability, and recovery invariants |
| `02-domain-model/phase-1-memory-store.md` | Application facade validation, Scope propagation, and Port composition | Facade owns no persistence transactions, outbox durability, or crash recovery |
| `04-memory-compiler/phase-1-event-store-contract.md` | Event ingress semantics, nine-state lifecycle, retention policy, compiler intent | Durable transaction write set, outbox persistence, startup backfill, and crash recovery |
| `01-system-architecture/system-boundaries.md` (`§14`–`§16`) | Cross-layer boundary rulings, B1–B5 budgets, FC-01–FC-07 gates, Owner A–I final adjudication (no tenth Owner) | Phase 1 durable execution constraints backing B1–B5: durable commit confirmation (B1), fail-closed cut enforcement (B2), watermark isolation from Owner F (B3), Forget/Tombstone projection and anti-rollback (B4), idempotent backfill and non-`READY` `Unknown` gating (B5) |

Body trimming of `01-system-architecture/system-boundaries.md` `§14`–`§16` is deferred to a non-colliding follow-up PR once in-flight PRs release that file.

## 6. Change control and non-goals

Any normative revision to this authority split or durability profile MUST ship with synchronized English and Chinese mirrors. This document does not authorize changes to implementation code, CI scripts, work-item indexes, or `system-boundaries.md`, and does not specify storage engines, DDL, distributed 2PC, or production SLOs.
