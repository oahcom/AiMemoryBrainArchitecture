---
document_metadata:
  domain: system-architecture
  role: architecture-roadmap
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Approved
      approver: "USER-PRINCIPAL-DELEGATED (Architecture Owner Convergence)"
      decision_date: "2026-12-02"
      approved_version:
        scheme: content-hash
        value: "4d0530c2957aa04ede121c6fdaac934aa51913c549a5669104fb7ef6bedd480f"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-905/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "2026-12-02 design-stage convergence: corrected 14-crate count (including crates/memory-runtime, excluding benchmarks/brain-bench) in §2/§2.1 and added canonical §4 Architecture Implementation Order (DECIDED); implementation verification remains Unverified."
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
    canonical_status: Canonical
    canonical_scope: "Authoritative architecture roadmap and strategic direction"
    canonical_scope_id: "system-architecture/architecture-roadmap"
    canonical_scope_keywords:
      - "architecture-roadmap"
      - "crate-topology"
      - "implementation-order"
      - "vertical-slice"
      - "storage-consistency"
      - "owner-rulings"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
# Architecture Roadmap

## 1. Architecture-First Principle

Architecture is the single source of truth. Implementation, CI gates, migration plans, and evidence must conform to accepted architecture contracts. Code completion or green CI does not independently establish architectural acceptance.

## 2. Three Strategic Pillars

### Pillar A — Specification Baseline Convergence

Consolidate and fold `phase-3.6` through `3.8.x` and BMCP `1.2.0` through `1.2.16` into the `1.2.17` candidate baseline. Preserve provenance, resolve contradictions explicitly, and distinguish accepted requirements from proposals.

### Pillar B — Phase 1 Vertical Slice

Deliver `E2E-VS-01` through the four logical architecture pillars and the `crates/brain-cli` vertical-slice assembly entry point.

The authoritative mapping from four logical pillars to fourteen physical application crates (under `crates/*`, excluding benchmark member `benchmarks/brain-bench`) is:

| Logical pillar | Physical crates | Note |
| --- | --- | --- |
| `brain-ingress` | `crates/bmcp-protocol`, `crates/bmcp-server`, `crates/memory-authorization` | Ingress protocol, server, and authorization responsibilities |
| `brain-storage` | `crates/memory-storage`, `crates/memory-storage-sqlite`, `crates/memory-event-store`, `crates/memory-event-store-sqlite`, `crates/memory-store` | Storage abstractions, SQLite implementations, event storage, and store responsibilities |
| `brain-context` | `crates/memory-domain`, `crates/memory-compiler`, `crates/memory-context`, `crates/memory-runtime` | Domain, compilation, context, and runtime retrieval contracts (no DDL) |
| `brain-adapter-sdk` | `crates/agent-integration` | Agent integration and adapter SDK responsibilities |
| Vertical-slice assembly | `crates/brain-cli` | `E2E-VS-01` end-to-end executable closure |

The fourteen physical application crates under `crates/*` remain in `Cargo.toml` (excluding `benchmarks/brain-bench`). The four logical pillars are architectural groupings, not instructions to merge physical crates. No destructive crate merging or code rework is authorized.

Ruling date 2026-12-01, OWNER DECIDED, zero code rework.

Prove an executable end-to-end path through `crates/brain-cli`. D remains the sole logical Fence/Cursor issuer (`DECIDED`); local SQLite auto-increment sequence divergence is prohibited. Close `SC-04..18` and `TAB-G1..G5` through reproducible evidence. FTS5 remains `TO_VALIDATE` under the storage admission and automatic promotion conditions defined in `10-storage-consistency/`.

### Pillar C — Minimal CI Governance

Reduce CI governance to three non-negotiable gates:

1. Architecture consistency.
2. Protocol consistency.
3. Code and regression tests.

Each gate must enforce a defined contract and produce reviewable failure evidence. Do not duplicate governance through overlapping checks.

## 2.1 Crate Topology (Owner Ruling 2026-12-01)

The owner-approved topology distinguishes four logical pillars from the fourteen physical application Cargo crates (excluding `benchmarks/brain-bench`). The logical pillar is the documentation and architecture-vocabulary unit; each physical crate remains an independent compilation and dependency unit.

| Logical pillar | Physical crate | Notes |
|---|---|---|
| `brain-ingress` | `crates/bmcp-protocol` | Protocol ingress and contract types |
| `brain-ingress` | `crates/bmcp-server` | BMCP server ingress |
| `brain-ingress` | `crates/memory-authorization` | Authorization boundary |
| `brain-storage` | `crates/memory-storage` | Storage abstraction |
| `brain-storage` | `crates/memory-storage-sqlite` | SQLite storage implementation |
| `brain-storage` | `crates/memory-event-store` | Event-store abstraction |
| `brain-storage` | `crates/memory-event-store-sqlite` | SQLite event-store implementation |
| `brain-storage` | `crates/memory-store` | Memory-store boundary |
| `brain-context` | `crates/memory-domain` | Domain types and identity |
| `brain-context` | `crates/memory-compiler` | Memory compilation |
| `brain-context` | `crates/memory-context` | Context lifecycle and operations |
| `brain-context` | `crates/memory-runtime` | Runtime retrieval contracts (no DDL) |
| `brain-adapter-sdk` | `crates/agent-integration` | Agent integration SDK |
| Vertical-slice assembly entry | `crates/brain-cli` | End-to-end assembly entry point; carries `E2E-VS-01` |

The physical application crate count under `crates/*` MUST remain fourteen (excluding `benchmarks/brain-bench`); merging logical pillars MUST NOT reduce the number of physical crates. Logical pillars are documentation and architecture-vocabulary units; physical crates are compilation and dependency units.

**Phase boundary:** Phase 1 protocol baseline is BMCP `1.2.17`; `1.3.0` features are Phase 2 evolution items. FTS5 remains `TO_VALIDATE`. D is the sole logical Fence/Cursor issuer.

## 3. Logical Pillars → Physical Crates (DECIDED)

| Logical Pillar | Physical Crates | Status | Source |
|---|---|---|---|
| `brain-ingress` | `crates/bmcp-protocol` + `crates/bmcp-server` + `crates/memory-authorization` | DECIDED | Owner Ruling 2026-12-01 §1 |
| `brain-storage` | `crates/memory-storage` + `crates/memory-storage-sqlite` + `crates/memory-event-store` + `crates/memory-event-store-sqlite` + `crates/memory-store` | DECIDED | Owner Ruling 2026-12-01 §1 |
| `brain-context` | `crates/memory-domain` + `crates/memory-compiler` + `crates/memory-context` + `crates/memory-runtime` | DECIDED | Owner Ruling 2026-12-01 §1; Owner Ruling O-6 |
| `brain-adapter-sdk` | `crates/agent-integration` | DECIDED | Owner Ruling 2026-12-01 §1 |
| Vertical Slice Assembly Entry | `crates/brain-cli` (`E2E-VS-01`) | DECIDED | Owner Ruling 2026-12-01 §1 |

All 14 physical Crates defined in the existing `Cargo.toml` are retained without destructive merging. This decision requires zero code rework and preserves the existing physical crate boundaries. `crates/brain-cli` serves as the vertical slice assembly entry point and carries the `E2E-VS-01` end-to-end executable closure.

DDL ownership is strictly restricted to `crates/memory-storage-sqlite` and `crates/memory-event-store-sqlite`; `crates/memory-runtime` owns runtime retrieval contracts only and holds no DDL.

## 4. Architecture Implementation Order (DECIDED)

`ARCHITECTURE_ROADMAP.md` §4 is the single canonical authority for the architecture implementation sequence over the verified 14-crate physical dependency DAG (`crates/*`, excluding benchmark member `benchmarks/brain-bench`). Detailed P0–P8 phase matrices, Owner obligations, and exit-gate evidence live in `docs/architecture-convergence/ARCH-CONVERGENCE-001-IMPLEMENTATION-ROADMAP.md` (`DRAFT`, subordinate to this section).

### 4.1 Ordering Principles

1. **Physical DAG vs. Governance Gates:** Physical dependency layers (Layer 0–Layer 4) govern compilation and integration order; P0–P8 govern semantic, schema, recovery, and acceptance gates. They are cross-referenced, not interchangeable.
2. **Contract Authority Separation:** Crate implementation responsibility does not transfer architectural contract ownership. D retains sole logical Fence/Cursor and `ForgetFenceGeneration` authority; I owns PEP/`PermissionEpoch`/Authorization; E owns `AcceptedReceipt`/idempotency/compiler; F/R own activation and retrieval (`CanonicalWatermark`/`IndexWatermark` alignment); G owns `ContextVersion`/`Applied`; C/H own BMCP `1.2.17` wire and Adapter ACK; DDL ownership remains strictly restricted to `crates/memory-storage-sqlite` and `crates/memory-event-store-sqlite`.
3. **Hard Gate Boundaries:** P2 schema work cannot authorize contracts lacking P1 approval. P6 recovery retains P3–P5 plus `JF-10` as hard prerequisites. P7 independent acceptance remains mandatory and cannot be replaced by P0–P6 completion. P8 optimization follows P7 acceptance and cannot weaken established invariants.
4. **Feature-Gated SQLite Dependency (`crates/memory-compiler`):** `crates/memory-compiler` is placed in Layer 3 because of its optional/feature-gated (`sqlite`) dependency on `crates/memory-event-store-sqlite`; this qualification does not alter its declared DAG placement.

### 4.2 Ordered Build & Gate Sequence (Layer 0 → Layer 4)

| Layer | Physical Crates (`crates/*`) | Hard Prerequisites | Primary Implementation Scope & Exit Gate Alignment |
| --- | --- | --- | --- |
| **Layer 0** | `crates/memory-domain`, `crates/bmcp-protocol` | P0 (Source Freeze) | Zero internal deps; freeze domain types/invariants & BMCP `1.2.17` wire contracts (P1) |
| **Layer 1** | `crates/memory-authorization`, `crates/memory-storage`, `crates/memory-event-store`, `crates/memory-context`, `crates/bmcp-server` | Layer 0 | Logical service/interface foundations preserving I/D/E/G/C/H contract boundaries (P1/P2 entry) |
| **Layer 2** | `crates/memory-storage-sqlite`, `crates/memory-event-store-sqlite`, `crates/memory-store`, `crates/memory-runtime`, `crates/agent-integration` | Layer 0–1 + P1/P2 | SQLite DDL owners (`*-sqlite`), `memory-store` canonical core (P3), `memory-runtime` safe-read & fence/watermark gate (P4, no DDL), `agent-integration` Context/Applied SDK (P5) |
| **Layer 3** | `crates/memory-compiler` | Layer 0–2 (`memory-domain`, `memory-context`, `memory-storage`, optional `sqlite` feature: `memory-event-store`, `memory-event-store-sqlite`) | `AcceptedReceipt`/idempotency/compiler integration (P3/P6 prerequisites) |
| **Layer 4** | `crates/brain-cli` | Layer 0–3 + P0–P6 | `E2E-VS-01` vertical-slice assembly without mocked critical authorities; precedes P7 independent acceptance and P8 measured optimization |

## 5. Normalized Specification Queue

Maintain one indexed queue covering `#1865`–`#1875`, organized into four buckets:

1. **Baseline:** accepted architecture and protocol requirements.
2. **Implementation:** required changes and migration dependencies.
3. **Validation:** executable tests and evidence closure.
4. **Governance:** ownership, acceptance, supersession, and unresolved decisions.

Every item must have a stable identifier, owner, status, dependencies, and evidence reference.

## 6. Status Vocabulary

- `DECIDED`: explicitly accepted and authoritative.
- `CANDIDATE`: proposed; not yet accepted as normative.
- `TO_VALIDATE`: specified but awaiting reproducible validation evidence.
- `OPEN`: unresolved; no authoritative decision exists.

Phase-2 evolution items are identified as `CANDIDATE (Phase-2)` and are not Phase 1 blocking items.

No status may be upgraded by implementation claims alone. The FTS5 status is `TO_VALIDATE` until all owner-defined promotion conditions pass.

## 7. Change Control

Architecture changes require explicit ownership, traceable decisions, impact analysis, and corresponding implementation and evidence updates. This roadmap is the authoritative index of strategic direction; detailed contracts remain authoritative for their respective technical requirements.
