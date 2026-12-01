---
document_metadata:
  domain: system-architecture
  role: architecture-roadmap
  steward: "account owner (OWNER DECIDED)"
  lifecycle:
    approval:
      decision_status: Decided
      approver: "account owner (OWNER DECIDED)"
      decision_date: "2026-12-01"
      approved_version: "2026-12-01"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-905/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-01"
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

Deliver `E2E-VS-01` across the four logical architecture boundaries (not assertions that the logical pillar names are existing Rust crate names), through the `crates/brain-cli` vertical-slice assembly entry point:

- `brain-ingress`
- `brain-storage`
- `brain-context`
- `brain-adapter-sdk`

The authoritative mapping from four logical pillars to thirteen physical crates is:

| Logical pillar | Physical crates | Note |
| --- | --- | --- |
| `brain-ingress` | `crates/bmcp-protocol`, `crates/bmcp-server`, `crates/memory-authorization` | Ingress protocol, server, and authorization responsibilities |
| `brain-storage` | `crates/memory-storage`, `crates/memory-storage-sqlite`, `crates/memory-event-store`, `crates/memory-event-store-sqlite`, `crates/memory-store` | Storage abstractions, SQLite implementations, event storage, and store responsibilities |
| `brain-context` | `crates/memory-domain`, `crates/memory-compiler`, `crates/memory-context` | Domain, compilation, and context responsibilities |
| `brain-adapter-sdk` | `crates/agent-integration` | Agent integration and adapter SDK responsibilities |
| Vertical-slice assembly | `crates/brain-cli` | `E2E-VS-01` end-to-end executable closure |

The thirteen physical crates remain in `Cargo.toml`. The four logical pillars are architectural groupings, not instructions to merge physical crates. No destructive crate merging or code rework is authorized. The logical pillar names identify architectural boundaries and must not be interpreted as additional Rust crate names or as evidence that corresponding directories exist under `crates/` independently of the authoritative physical crate mapping in this section and Section 2.1.

Ruling date 2026-12-01, OWNER DECIDED, zero code rework.

Prove an executable end-to-end path through `crates/brain-cli`. D remains the sole logical Fence/Cursor issuer (`DECIDED`); local SQLite auto-increment sequence divergence is prohibited. Close `SC-04..18` and `TAB-G1..G5` through reproducible evidence. FTS5 remains `TO_VALIDATE` under the storage admission and automatic promotion conditions defined in `10-storage-consistency/`. The bounded first colocated lexical retrieval decision in ADR-REQ02-LEXICAL-001 does not constitute system-wide technology selection acceptance and does not upgrade TEC-006.

### Pillar C — Minimal CI Governance

Reduce CI governance to three non-negotiable gates:

1. Architecture consistency.
2. Protocol consistency.
3. Code and regression tests.

Each gate must enforce a defined contract and produce reviewable failure evidence. Do not duplicate governance through overlapping checks.

## 2.1 Crate Topology (Owner Ruling 2026-12-01)

The owner-approved topology distinguishes four logical pillars from the thirteen physical Cargo crates. The logical pillar is the documentation and architecture-vocabulary unit; each physical crate remains an independent compilation and dependency unit.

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
| `brain-adapter-sdk` | `crates/agent-integration` | Agent integration SDK |
| Vertical-slice assembly entry | `crates/brain-cli` | End-to-end assembly entry point; carries `E2E-VS-01` |

The physical crate count MUST remain thirteen; merging logical pillars MUST NOT reduce the number of physical crates. Logical pillars are documentation and architecture-vocabulary units; physical crates are compilation and dependency units.

**Phase boundary:** Phase 1 protocol baseline is BMCP `1.2.17`; `1.3.0` features are Phase 2 evolution items. FTS5 remains `TO_VALIDATE`. D is the sole logical Fence/Cursor issuer.

## 2.1 Crate Topology (Owner Ruling 2026-12-01)

The owner-approved topology distinguishes four logical pillars from the thirteen physical Cargo crates. The logical pillar is the documentation and architecture-vocabulary unit; each physical crate remains an independent compilation and dependency unit.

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
| `brain-adapter-sdk` | `crates/agent-integration` | Agent integration SDK |
| Vertical-slice assembly entry | `crates/brain-cli` | End-to-end assembly entry point; carries `E2E-VS-01` |

The physical crate count MUST remain thirteen; merging logical pillars MUST NOT reduce the number of physical crates. Logical pillars are documentation and architecture-vocabulary units; physical crates are compilation and dependency units.

**Phase boundary:** Phase 1 protocol baseline is BMCP `1.2.17`; `1.3.0` features are Phase 2 evolution items. FTS5 remains `TO_VALIDATE`. D is the sole logical Fence/Cursor issuer.

## 3. Normalized Specification Queue

Maintain one indexed queue covering `#1865`–`#1875`, organized into four buckets:

1. **Baseline:** accepted architecture and protocol requirements.
2. **Implementation:** required changes and migration dependencies.
3. **Validation:** executable tests and evidence closure.
4. **Governance:** ownership, acceptance, supersession, and unresolved decisions.

Every item must have a stable identifier, owner, status, dependencies, and evidence reference.

## 4. Status Vocabulary

- `DECIDED`: explicitly accepted and authoritative.
- `CANDIDATE`: proposed; not yet accepted as normative.
- `TO_VALIDATE`: specified but awaiting reproducible validation evidence.
- `OPEN`: unresolved; no authoritative decision exists.

Phase-2 evolution items are identified as `CANDIDATE (Phase-2)` and are not Phase 1 blocking items.

No status may be upgraded by implementation claims alone. The FTS5 status is `TO_VALIDATE` until all owner-defined promotion conditions pass.

## 5. Change Control

Architecture changes require explicit ownership, traceable decisions, impact analysis, and corresponding implementation and evidence updates. This roadmap is the authoritative index of strategic direction; detailed contracts remain authoritative for their respective technical requirements.
