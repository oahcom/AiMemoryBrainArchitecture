---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: decision-record
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3091"
        - "scripts/ci/crate_layers.json at 3bb398e6f0df16377dda100061e5544ecfb274d5"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Read-only reconciliation of the exact release baseline, crate-layer manifest, Cargo manifests, V3 freeze matrix, Appendix D, and crate-layering validator. No crate or CI file was changed."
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
    canonical_scope: "Issue #3091 agent-integration and memory-runtime layer topology adjudication"
    canonical_scope_id: "architecture/issue-3091-layer-topology-reconciliation"
    canonical_scope_keywords:
      - issue-3091
      - crate-layering
      - dep-up-04
      - dependency-dag
      - agent-integration
      - memory-runtime
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/13-engineering-decisions/issue-3091-layer-topology-reconciliation-adr.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/issue-3091-layer-topology-reconciliation-adr.md"
---

# ADR-3091 — Agent Integration and Memory Runtime Layer Topology Reconciliation

- Decision ID: ADR-3091-LAYER-TOPOLOGY-001
- Baseline: origin/release/2026-12-09 at 3bb398e6f0df16377dda100061e5544ecfb274d5
- Related issue: #3091
- Status: Normative target selected; Owner ratification and CI implementation pending (Under-Review).
- Decision class: Select Path A; move agent-integration to L4, preserve the V3 target dependency, and reject Path B.

## 1. Problem statement and scope

Issue #3091 describes agent-integration as L3, memory-runtime as L4, and the DEP-UP-04 exception for agent-integration -> memory-runtime as a live layer inversion. The exact repository baseline contains additional controlling evidence: the edge is a V3 target requirement, the current agent-integration production manifest does not declare the edge, and the crate-layering validator explicitly requires the single exception.

This ADR resolves the ambiguity without changing the frozen dependency graph, CI layer map, validator, or Rust workspace. It does not claim that the exception has been removed. It records why removal is not safe in this documentation-only change and defines the prerequisites for a future retirement.

## 2. Evidence baseline and source precedence

Evidence was read from the exact release commit above:

1. scripts/ci/crate_layers.json: CI layer numbering, rule definitions, and declared dependency baseline.
2. crates/agent-integration/Cargo.toml and crates/memory-runtime/Cargo.toml: current production dependency declarations.
3. 13-engineering-decisions/architecture-freeze-v3-contract.md: V3 decision three and the frozen dependency target.
4. 13-engineering-decisions/architecture-freeze-v3-appendix-d-reconciliation-2026-12-08.md: A1 disposition and the explicit warning not to infer dependency edges from layer labels.
5. scripts/ci/check_crate_layering.py: executable self-test that constrains DEP-UP-04 and the exact exception.

The sources have different scopes. The CI JSON is authoritative for current CI layer numbers and forbidden-edge expansion. The V3 contract is the frozen architecture target. Appendix D reconciles historical differences but does not edit either authority. The checker enforces the current JSON contract. Cargo manifests establish declared dependencies, not intended future dependencies.

## 3. Exact crate inventory and layer assignment

The JSON declares rules_version 4 and these 14 crates:

| Layer | Crates |
|---|---|
| L0 | memory-domain |
| L1 | memory-storage; memory-event-store; memory-authorization; bmcp-protocol |
| L2 | memory-storage-sqlite; memory-context |
| L3 | memory-event-store-sqlite; memory-store; agent-integration |
| L4 | memory-runtime; memory-compiler; brain-cli; bmcp-server |

brain-bench is explicitly out of scope for architecture layering and is a benchmark-only workspace package. It is not a fifteenth normative crate.

The V3 freeze matrix assigns memory-runtime to L4 and leaves agent-integration as an unnumbered entry (—) while listing memory-runtime as its target dependency. Appendix D explicitly rules that CI numbering is authoritative for the current numeric layer assignment and that a layer-label difference MUST NOT be used to infer or rewrite a dependency edge.

## 4. Complete declared normal dependency DAG

An arrow means the source crate depends on the target crate. The following is the complete baseline.declared_normal_edges set: 38 edges, zero optional edges.

| Source | Declared normal dependencies |
|---|---|
| agent-integration | memory-context; memory-domain |
| bmcp-server | bmcp-protocol; memory-domain; memory-storage-sqlite; memory-store |
| brain-cli | agent-integration; memory-authorization; memory-compiler; memory-context; memory-domain; memory-event-store; memory-event-store-sqlite; memory-runtime; memory-storage; memory-storage-sqlite; memory-store |
| memory-authorization | memory-domain |
| memory-compiler | memory-context; memory-domain; memory-event-store; memory-store |
| memory-context | memory-domain |
| memory-event-store | memory-domain |
| memory-event-store-sqlite | memory-domain; memory-event-store; memory-storage-sqlite |
| memory-runtime | memory-authorization; memory-domain; memory-store |
| memory-storage | memory-domain |
| memory-storage-sqlite | memory-authorization; memory-domain; memory-event-store; memory-storage |
| memory-store | memory-domain; memory-event-store; memory-storage |

The manifest records 38 normal edges, 0 optional edges, 19 development edges, and 0 known violations. The declared normal graph contains no agent-integration -> memory-runtime edge. The current crates/agent-integration/Cargo.toml production dependencies are memory-context, memory-domain, and sha2. The current crates/memory-runtime/Cargo.toml production dependencies are memory-authorization, memory-domain, and memory-store.

## 5. Development-only edges are not production edges

The complete baseline.dev_edges set contains 19 entries:

| Source | Development-only dependencies |
|---|---|
| bmcp-server | agent-integration; memory-authorization; memory-context; memory-runtime; memory-storage |
| brain-bench | bmcp-server; memory-compiler; memory-domain; memory-storage; memory-storage-sqlite; memory-store |
| brain-cli | bmcp-server |
| memory-compiler | memory-event-store; memory-storage-sqlite |
| memory-event-store-sqlite | memory-storage |
| memory-runtime | memory-authorization; memory-runtime |
| memory-store | memory-event-store-sqlite; memory-storage-sqlite |

The memory-compiler -> memory-event-store development edge activates the testing feature and is absent from the default/production graph. A development dependency MUST NOT be described as a production dependency. There are zero optional edges in the declared optional baseline.

## 6. DEP-UP-04: exact rule and exception

DEP-UP-04 is a layer rule from source layer L3 to target layer L4. Its reason prohibits L3 integration, persistence-adapter, and store-composition components from depending on L4 entry points. Its sole exception is exactly:

- from: agent-integration
- to: memory-runtime
- rationale: V3 #2180 freeze decision three requires the target dependency; every other L3 -> L4 edge remains forbidden.

The exception is a narrow subtraction from the forbidden pair set. It does not authorize any other L3 -> L4 edge, any SQLite bypass, or any additional dependency. The normal dependency DAG currently does not declare this edge.

Appendix D labels A1 SUPERSEDED only in the sense that the historical rule-conflict disposition has been reconciled with the V3 target. That label does not delete the JSON exception, does not mean the edge exists in Cargo, and does not authorize removing the exception.

## 7. Executable validator constraint

scripts/ci/check_crate_layering.py self_test explicitly asserts all of the following:

1. The permitted pair is agent-integration -> memory-runtime.
2. That pair is not present in the expanded forbidden-pair map.
3. Every other L3 -> L4 pair remains forbidden by DEP-UP-04.
4. DEP-UP-04 carries exactly one exception.
5. An exception outside the rule's generated L3 -> L4 pairs is rejected.
6. The expanded forbidden-pair count is exactly 79.
7. The RT-19 adapter prohibition and the other directional/port rules remain intact.

Consequently, deleting the JSON exception or reassigning layers in isolation would contradict the current executable self-test. This ADR MUST NOT claim that DEP-UP-04 can be retired without a coordinated update to both the JSON and its validator. Those files are explicitly outside this PR's scope.

## 8. Final topology adjudication — Path A selected

**The sole selected target topology is Path A: retain the V3 `agent-integration -> memory-runtime` dependency and place `agent-integration` in L4 alongside `memory-runtime`. Path B is rejected.** This is the normative target-layer decision for ADR-3091; it does not claim that the CI layer map or validator has already been changed, nor does it self-certify Owner A approval. The document's approval metadata remains `Under-Review` until the designated Owner approval process records ratification.

The target is unambiguous: `agent-integration` is an L4 integration/application entry-point component, not an L3 persistence adapter or store-composition component. `memory-runtime` remains L4. The V3 dependency requirement is preserved, and the intended edge is same-layer (L4 -> L4), not an upward L3 -> L4 edge. The V3 freeze matrix's unnumbered `agent-integration` row is not a numeric assignment; this ADR now selects L4 as the target assignment, to be applied to the CI layer map only in the coordinated CI change described below.

The current verified production state is distinct from that target: `crates/agent-integration/Cargo.toml` does not declare `memory-runtime`, and the exact `crate_layers.json` baseline contains **zero** `agent-integration -> memory-runtime` entries in `baseline.declared_normal_edges` (38 normal edges total; 0 optional edges; 19 development edges). Therefore there is no current production dependency edge exercising the inversion. The `DEP-UP-04` exception is anticipatory policy for the V3 target, not evidence of an implemented production edge. A development-only edge, if introduced for tests, does not satisfy or count as the production edge.

**Rejected alternative — Path B (withdraw the V3 dependency):** this ADR does not withdraw or supersede V3 freeze decision three. Removing the target dependency would discard the frozen architecture's explicit `memory-runtime` verified-read authority boundary and would require a separate V3 supersession plus a replacement authority/API contract. That is unnecessary: moving the integration component to L4 makes the preserved target dependency legal without weakening the runtime authority boundary. Path B is rejected as the target topology for Issue #3091.

## 9. Exact `DEP-UP-04` retirement trigger and implementation sequence

`DEP-UP-04` is **not retired by this documentation-only PR**. It remains in the current CI baseline because `scripts/ci/check_crate_layering.py` self-test requires exactly one exception and currently requires `agent-integration` in L3. No validator or layer-map edit is authorized in this PR.

The exception is eligible for retirement only in one atomic, separately authorized CI change, and only when all of these machine-checkable predicates hold on the same commit:

1. `scripts/ci/crate_layers.json` places `agent-integration` in `layers.L4` and does not place it in `layers.L3`; `memory-runtime` remains in `layers.L4`.
2. The `DEP-UP-04` rule's `exceptions` array is exactly empty (`[]`).
3. The updated `scripts/ci/check_crate_layering.py` self-test asserts that `agent-integration` is not an L3 source, asserts zero `DEP-UP-04` exceptions, and continues to reject every other generated L3 -> L4 pair. It recomputes the forbidden-pair set from the resulting layer map rather than retaining the stale 79-pair constant.
4. The full workspace-derived graph is reconciled in that same change: 14 in-scope crates, all normal/optional/development edges classified separately, no undeclared edge, and cycle detection passes. The `agent-integration -> memory-runtime` edge may be added as a production edge only under the V3 contract and after its implementation acceptance; its current count is zero and must not be reported as implemented.
5. The dedicated CI PR passes all six required platform gates on its exact head and receives the required independent architecture review and Owner approvals.

Until all five predicates are true together, the current exception and validator self-test remain unchanged. The implementation sequence is fixed: (a) update the authoritative layer map to move `agent-integration` from L3 to L4; (b) atomically update the validator self-test and its recomputed expectations; (c) verify the complete graph, forbidden-pair expansion and cycle detector; (d) obtain the six CI passes, independent review and Owner approvals. A layer-map-only edit, validator-only edit, exception deletion without the L4 reassignment, or claim based on the current zero production edge alone is rejected.

## 10. Explicit non-goals and change boundary

This ADR does not change scripts/ci/crate_layers.json, scripts/ci/check_crate_layering.py, any Cargo.toml, any Rust source, any architecture-freeze V3 decision, or any other existing document. It does not move memory-runtime to L3, does not assign agent-integration a new numeric layer, does not assert the future production dependency exists, and does not close any implementation or runtime conformance gate.

The 10-layer physical storage authority is established separately by STOR-EVENT-BOUNDARY-001. The layer ADR does not reassign storage or EventStore ownership.

## 11. Seven-question engineering gate

| Question | Decision and evidence |
|---|---|
| Problem boundary | Distinguishes CI layer numbering, V3 target dependency, actual Cargo production edges, and the validator's enforced exception. |
| Single authority source | CI JSON owns current layer numbers; V3 owns architecture target; Cargo manifests own declared dependency facts; validator enforces the JSON contract. |
| Fail-closed boundary | Unknown or conflicting edge evidence blocks retirement; no inference from layer labels or development edges. |
| State/meaning disambiguation | Intended edge is not an implemented edge; Appendix D SUPERSEDED is not JSON deletion; dev is not production; a layer label is not a dependency. |
| Net complexity reduction | Selects agent-integration and memory-runtime in L4; rejects Path B withdrawal of the V3 target dependency. |
| Zero-file-overlap | New ADR and its two mirrors only; no existing OPEN-PR path is edited. |
| Validator fit | Preserves the current validator in this PR; retirement requires L4 reassignment, a zero-exception self-test, and full graph recomputation in one commit. |

## 12. Acceptance and negative vectors

| Vector | Scenario | Required result |
|---|---|---|
| ADR-3091-01 | Parse the exact layer map | Exactly 14 crates in L0-L4; brain-bench remains out of scope |
| ADR-3091-02 | Count normal/optional/dev/known-violation entries | 38 / 0 / 19 / 0 |
| ADR-3091-03 | Search normal production edges for agent-integration -> memory-runtime | No such edge in the declared normal DAG |
| ADR-3091-04 | Inspect DEP-UP-04 exceptions | Exactly one exception with exact from/to pair |
| ADR-3091-05 | Attempt another L3 -> L4 edge | It remains forbidden |
| ADR-3091-06 | Remove exception without validator update | Reject; current self-test requires the exception |
| ADR-3091-07 | Treat a dev dependency as production | Reject the classification |
| ADR-3091-08 | Infer a new layer from the V3 matrix's unnumbered entry | Reject; use the CI JSON for current numbering |
| ADR-3091-09 | Propose a layer-map-only edit | Reject until owner decision, full DAG reconciliation, and coordinated validator change |
| ADR-3091-10 | Current PR diff | Six new documents: three Storage/EventStore boundary contracts and three ADR documents; zero crates/** and zero scripts/ci/** edits |
