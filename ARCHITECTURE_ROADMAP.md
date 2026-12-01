# Architecture Roadmap

## 1. Architecture-First Principle

Architecture is the single source of truth. Implementation, CI gates, migration plans, and evidence must conform to accepted architecture contracts. Code completion or green CI does not independently establish architectural acceptance.

## 2. Three Strategic Pillars

### Pillar A — Specification Baseline Convergence

Consolidate and fold `phase-3.6` through `3.8.x` and BMCP `1.2.0` through `1.2.16` into the `1.2.17` candidate baseline. Preserve provenance, resolve contradictions explicitly, and distinguish accepted requirements from proposals.

### Pillar B — Phase 1 Vertical Slice

Deliver `E2E-VS-01` across four logical architecture boundaries (not assertions of existing Rust crate names):

- `brain-ingress`
- `brain-storage`
- `brain-context`
- `brain-adapter-sdk`

Physical Rust crate mappings are NOT DECLARED and require explicit Architecture Owner ratification. The names above must not be interpreted as existing directories under `crates/`, nor used to infer one-to-one crate mappings.

Prove an executable end-to-end path. Eliminate locally generated SQLite Fence sequence divergence; D remains the sole logical Fence/Cursor issuer. Close `SC-04..18` and `TAB-G1..G5` through reproducible evidence. FTS5 remains `CANDIDATE` for system-wide technology selection until explicitly validated and accepted; the bounded first colocated lexical retrieval decision in ADR-REQ02-LEXICAL-001 does not constitute system-wide acceptance and does not upgrade TEC-006.

### Pillar C — Minimal CI Governance

Reduce CI governance to three non-negotiable gates:

1. Architecture consistency.
2. Protocol consistency.
3. Code and regression tests.

Each gate must enforce a defined contract and produce reviewable failure evidence. Do not duplicate governance through overlapping checks.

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
