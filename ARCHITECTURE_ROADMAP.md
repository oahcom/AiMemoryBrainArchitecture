# Architecture Roadmap

## 1. Architecture-First Principle

Architecture is the single source of truth. Implementation, CI gates, migration plans, and evidence must conform to accepted architecture contracts. Code completion or green CI does not independently establish architectural acceptance.

## 2. Four Logical Architecture Pillars

The architecture consists of four logical pillars implemented by 13 physical Rust crates. The logical pillars define ownership and boundaries; they do not require physical crate consolidation.

| Logical pillar | Physical crates | Boundary contract owner | Responsibility |
|---|---|---|---|
| brain-ingress | `bmcp-protocol`, `bmcp-server`, `memory-authorization` | `bmcp-protocol` | Protocol definitions, ingress boundary, request validation and authorization integration |
| brain-storage | `memory-storage`, `memory-storage-sqlite`, `memory-event-store`, `memory-event-store-sqlite`, `memory-store` | `memory-storage` | Logical storage contracts, persistence adapters, event storage and storage coordination; D is the sole logical Fence/Cursor issuer |
| brain-context | `memory-domain`, `memory-compiler`, `memory-context` | `memory-domain` | Domain invariants, typed identity and scope, compilation and context construction |
| brain-adapter-sdk | `agent-integration` | `agent-integration` | External agent integration, adapter contracts and SDK boundary |

### Vertical Slice Assembly Entry

| Role | Physical crate | Responsibility |
|---|---|---|
| E2E vertical-slice assembly entry | `brain-cli` | Integrates the four logical pillars and carries the `E2E-VS-01` executable vertical slice |

The workspace therefore retains exactly 13 physical crates: 3 ingress crates, 5 storage crates, 3 context crates, 1 adapter SDK crate, and 1 vertical-slice assembly crate.

Physical crate consolidation is not an architecture requirement and MUST NOT destructively merge or remove any of the 13 existing physical crates; logical pillar grouping changes ownership organization, not physical crate identity.

A fourteenth physical crate MUST NOT be introduced without an explicitly accepted ADR documenting its necessity, ownership, boundary contract, dependency impact, and migration implications.

## 3. Phase 1 Workstreams

### Workstream A — Specification Baseline Convergence

Consolidate and fold `phase-3.6` through `3.8.x` and BMCP `1.2.0` through `1.2.16` into the `1.2.17` candidate baseline. Preserve provenance, resolve contradictions explicitly, and distinguish accepted requirements from proposals.

### Workstream B — Phase 1 Vertical Slice

Deliver `E2E-VS-01` across four crates:

- `brain-ingress`
- `brain-storage`
- `brain-context`
- `brain-adapter-sdk`

Prove an executable end-to-end path. Eliminate locally generated SQLite Fence sequence divergence; D remains the sole logical Fence/Cursor issuer. Close `SC-04..18` and `TAB-G1..G5` through reproducible evidence. FTS5 remains `CANDIDATE` until explicitly validated and accepted.

### Workstream C — Minimal CI Governance

Reduce CI governance to three non-negotiable gates:

1. Architecture consistency.
2. Protocol consistency.
3. Code and regression tests.

Each gate must enforce a defined contract and produce reviewable failure evidence. Do not duplicate governance through overlapping checks.

## 4. Normalized Specification Queue

Maintain one indexed queue covering `#1865`–`#1875`, organized into four buckets:

1. **Baseline:** accepted architecture and protocol requirements.
2. **Implementation:** required changes and migration dependencies.
3. **Validation:** executable tests and evidence closure.
4. **Governance:** ownership, acceptance, supersession, and unresolved decisions.

Every item must have a stable identifier, owner, status, dependencies, and evidence reference.

## 5. Status Vocabulary

- `DECIDED`: explicitly accepted and authoritative.
- `CANDIDATE`: proposed; not yet accepted as normative.
- `TO_VALIDATE`: specified but awaiting reproducible validation evidence.
- `OPEN`: unresolved; no authoritative decision exists.

No status may be upgraded by implementation claims alone.

## 6. Change Control

Architecture changes require explicit ownership, traceable decisions, impact analysis, and corresponding implementation and evidence updates. This roadmap is the authoritative index of strategic direction; detailed contracts remain authoritative for their respective technical requirements.
