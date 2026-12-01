# Architecture Roadmap

## 1. Architecture-First Principle

Architecture is the single source of truth. Implementation, CI gates, migration plans, and evidence must conform to accepted architecture contracts. Code completion or green CI does not independently establish architectural acceptance.

## 2. Three Strategic Pillars

### Pillar A — Specification Baseline Convergence

Consolidate and fold `phase-3.6` through `3.8.x` and BMCP `1.2.0` through `1.2.16` into the `1.2.17` candidate baseline. Preserve provenance, resolve contradictions explicitly, and distinguish accepted requirements from proposals.

### Pillar B — Phase 1 Vertical Slice

Deliver `E2E-VS-01` across four crates:

- `brain-ingress`
- `brain-storage`
- `brain-context`
- `brain-adapter-sdk`

Prove an executable end-to-end path. Eliminate locally generated SQLite Fence sequence divergence; D remains the sole logical Fence/Cursor issuer. Close `SC-04..18` and `TAB-G1..G5` through reproducible evidence. FTS5 remains `CANDIDATE` until explicitly validated and accepted.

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

No status may be upgraded by implementation claims alone.

## 5. Change Control

Architecture changes require explicit ownership, traceable decisions, impact analysis, and corresponding implementation and evidence updates. This roadmap is the authoritative index of strategic direction; detailed contracts remain authoritative for their respective technical requirements.
