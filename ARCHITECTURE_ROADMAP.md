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

## 3. Phase 1 Logical Pillars and Physical Crate Topology

Owner decision, 2026-12-01:

Phase 1 retains four logical architecture pillars while preserving the
existing thirteen physical Rust crates. The logical pillars are architectural
groupings, not instructions to merge crates or change crate boundaries.

| Logical pillar | Physical crates | Responsibility |
|---|---|---|
| `brain-ingress` | `crates/bmcp-protocol` | BMCP protocol types, validation and protocol contract |
| `brain-ingress` | `crates/bmcp-server` | BMCP server ingress and protocol-facing service boundary |
| `brain-ingress` | `crates/memory-authorization` | Principal, ActorRef, ScopeRef, authorization and PermissionEpoch boundary |
| `brain-storage` | `crates/memory-storage` | Storage abstraction and shared storage contracts |
| `brain-storage` | `crates/memory-storage-sqlite` | SQLite storage implementation |
| `brain-storage` | `crates/memory-event-store` | Event-store abstraction and shared event-store contracts |
| `brain-storage` | `crates/memory-event-store-sqlite` | SQLite event-store implementation |
| `brain-storage` | `crates/memory-store` | Canonical memory-store integration and persistence boundary |
| `brain-context` | `crates/memory-domain` | Typed domain model and authoritative domain references |
| `brain-context` | `crates/memory-compiler` | Source compilation, normalization and producer orchestration |
| `brain-context` | `crates/memory-context` | Context planning, composition and context-state boundary |
| `brain-adapter-sdk` | `crates/agent-integration` | Agent integration and Adapter-facing SDK boundary |

### Vertical-slice assembly entry point

`crates/brain-cli` is the vertical-slice assembly and executable integration
entry point. It composes the four logical pillars and owns the executable
end-to-end path for `E2E-VS-01`. It is an assembly entry point, not a fifth
logical pillar and not a replacement for the thirteen physical crates.

### Physical crate preservation

All thirteen existing physical crates are retained. This decision requires
zero destructive crate merges, zero crate-topology rewrite, and zero code
rework solely to make physical crate boundaries imitate the four logical
pillars. Logical grouping is documented here; physical crate ownership and
dependency boundaries remain explicit in the Rust workspace.

### Phase 1 protocol baseline

The sole DECIDED Phase 1 protocol baseline is BMCP `1.2.17`. Features beyond
that baseline, including `1.3.0` additions, are Phase 2 evolution items and
MUST NOT block Phase 1 freeze or acceptance.

### Security and identity baseline

The Phase 1 typed-reference authority baseline is the merged strong-type
implementation in `crates/memory-domain` and `crates/memory-authorization`.
`ActorRef`, `ScopeRef`, and monotonic `PermissionEpoch` remain distinct typed
concepts. External issuer federation, credential federation, key lifecycle
and key rotation details are Phase 2.

### Fence/Cursor authority

D is the sole logical issuer of Fence generations and logical Fence/Cursor
identities. Storage engines, including SQLite, may persist D-issued values
and maintain rebuildable projections, but MUST NOT create an independent
authoritative Fence/Cursor sequence.

### FTS5 validation status

FTS5 remains `TO_VALIDATE`. It may be integrated as an external content index
and included in concurrency testing. It may be promoted to `DECIDED` only
after `SC-04..18`, `TAB-G1..G5`, and Forget erasure-consistency validation have
all passed with reproducible evidence. Until then, FTS5 is not a Phase 1
acceptance claim or blocker.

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
