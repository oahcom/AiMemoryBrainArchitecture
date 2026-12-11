# Prompt Snapshot — AID-2027-1064 (Issue #1181)

Task CK4: Converge Issue #1181 (`[ARCHITECTURE] Assign or remove the unowned Memory Observer responsibility`) onto `release/2026-12-12` as a non-Draft PR with zero cross-PR file overlap.

Requirements:
1. Record Owner D-9 decision verbatim: `Memory Observer` is a named subcomponent of Owner F (`Memory Runtime`), not an independent owner, not a new deployment service, and not diagram-only shorthand.
2. Specify inputs (normalized telemetry, observed state changes, retrieval/activation triggers, freshness and uncertainty signals) and outputs (bounded signals to F's ranking/activation pipeline and to E's normal Event ingress route; never canonical writes).
3. Separate durable memory-producing observations routed to E as Events from transient interaction-time signals staying inside F/G.
4. Prohibit authority escalation: MUST NOT persist Events of its own authority, infer facts, mint canonical IDs, commit canonical Memory, mutate `ContextVersion`, or issue deliveries (red case: `observer_emits_no_canonical_write`).
5. Reconcile System Overview, Component Interactions, Data Flows, System Architecture Specification, Responsibility Matrix, Cross-Component Telemetry Contract, F Runtime Overview, G Context Architecture, and C Agent Integration Overview consistently across canonical, EN, and ZH-CN mirrors.
6. Strictly forbid edits to `02-domain-model/**`, `crates/**`, `14-ai-development/work-items/INDEX.md`, associated Issue body, or existing `refs/heads/aid-claims/*`.
