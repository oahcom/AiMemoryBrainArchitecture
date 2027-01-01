---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: decision-record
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
      last_verification_note: "Pure logical architecture ADR for #3091 layer topology; no implementation manifest or CI validator is edited."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Issue #3091 logical layer topology adjudication and DEP-UP-04 retirement predicates"
    canonical_scope_id: "architecture/issue-3091-layer-topology-reconciliation"
    canonical_scope_keywords:
      - issue-3091
      - layer-topology
      - dep-up-04
      - dependency-dag
      - agent-integration
      - memory-runtime
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: "13-engineering-decisions/issue-3091-layer-topology-reconciliation-adr.md"
    en: null
    zh-CN: "docs/zh-CN/13-engineering-decisions/issue-3091-layer-topology-reconciliation-adr.md"
---
- Source: [Normative source specification](../../../13-engineering-decisions/issue-3091-layer-topology-reconciliation-adr.md)
- Source revision: 0643a0a55046d4cf04b994ce434ab4180e9bbbe7
# ADR-3091 — Logical Layer Topology Reconciliation (`agent-integration` and `memory-runtime`)
- Decision ID: ADR-3091-LAYER-TOPOLOGY-001
- Related issue: #3091
- Status: Proposed normative target; Path A is the target selected by this ADR, with Owner ratification and coordinated governance update pending (Under-Review). This ADR becomes binding only when approved; until then the executable layer map and validator remain authoritative. This ADR is classified `Informative` while Under-Review and carries no binding force; ratification would promote it to `Normative`.
- Decision: Select Path A (assign `agent-integration` to `L4` alongside `memory-runtime` while preserving the V3 target dependency); reject Path B.
## 1. Problem statement and authority precedence
Issue `#3091` identifies a layer-topology inversion in which `agent-integration` is assigned to `L3` while `memory-runtime` is assigned to `L4`, forcing the single upward-dependency exception `DEP-UP-04` (`agent-integration -> memory-runtime`).
Three distinct architectural authorities govern this boundary and MUST NOT be conflated:
1. The architecture freeze V3 contract (`13-engineering-decisions/architecture-freeze-v3-contract.md`) owns the frozen target dependency requiring `agent-integration` to consume `memory-runtime`'s verified-read boundary.
2. Appendix D (`13-engineering-decisions/architecture-freeze-v3-appendix-d-reconciliation-2026-12-08.md`) reconciles historical conflicts and rules that layer-label differences MUST NOT be used to infer or rewrite dependency edges.
3. The executable layer-governance map and validator own the active numeric layer assignments (`L0`–`L4`) and forbidden-edge enforcement until atomically updated together.
## 2. Logical L0–L4 component topology
The architecture partitions in-scope modules into five logical layers (`L0`–`L4`), with offline benchmark harnesses explicitly excluded from normative layering:
| Layer | Logical architectural role |
|---|---|
| `L0` | Core domain model (pure types, identities, and domain invariants) |
| `L1` | Backend-neutral ports and protocol contracts (Storage, EventStore, Authorization, BMCP) |
| `L2` | Persistence adapters and context projection modules |
| `L3` | EventStore persistence adapter, Memory Store composition facade, and (currently) `agent-integration` |
| `L4` | Application/runtime entry points: `memory-runtime`, `memory-compiler`, CLI, and protocol server |
Intended target dependencies, declared production dependencies, and test/development dependencies are strictly distinct categories. A test-only or development-only edge MUST NOT be classified as a production dependency, and an intended V3 target edge MUST NOT be reported as implemented before production verification.
## 3. `DEP-UP-04` semantics and final adjudication (Path A selected)
`DEP-UP-04` forbids all upward `L3 -> L4` dependencies except the single narrow pair `agent-integration -> memory-runtime`, which exists solely as anticipatory policy for V3 freeze decision three. It does not authorize any other `L3 -> L4` edge or persistence-layer bypass.
**Selected target topology — Path A:** `agent-integration` is an `L4` integration entry-point component rather than an `L3` persistence adapter or store-composition facade. Assigning `agent-integration` to `L4` alongside `memory-runtime` converts the preserved V3 target dependency into a legal same-layer (`L4 -> L4`) edge without weakening the `memory-runtime` verified-read authority boundary.
**Rejected alternative — Path B:** Withdrawing the V3 `agent-integration -> memory-runtime` target dependency would discard the frozen verified-read boundary and require a separate V3 supersession plus a replacement authority contract. Path B is rejected.
## 4. Atomic `DEP-UP-04` retirement predicates
This documentation-only ADR does not retire `DEP-UP-04` in isolation. Retirement MUST occur only in one atomic, separately authorized governance change where all five predicates hold on the same commit:
1. The authoritative layer map places `agent-integration` in `L4` and removes it from `L3`, while `memory-runtime` remains in `L4`.
2. The `DEP-UP-04` exception list is reduced to empty (`[]`), leaving zero `L3 -> L4` exceptions.
3. The layer validator self-test is updated atomically in the same commit to assert zero `DEP-UP-04` exceptions, recompute the forbidden-pair set from the new map, and continue rejecting every remaining `L3 -> L4` pair.
4. Full dependency-graph reconciliation passes with normal, optional, and development edges classified separately and zero cycles or undeclared edges.
5. All required platform CI gates pass on the exact commit head with independent architecture review and Owner ratification.
Any partial edit (layer-map-only, validator-only, or deleting the exception without `L4` reassignment) MUST be rejected fail-closed.
## 5. Acceptance and negative vectors (`ADR-3091-01`–`08`)
| Vector | Scenario | Required result |
|---|---|---|
| `ADR-3091-01` | Inspect normative layers `L0`–`L4` | Benchmark harness remains out of scope |
| `ADR-3091-02` | Classify production vs. test/development edges | Test edges MUST NOT count as production edges |
| `ADR-3091-03` | Inspect `DEP-UP-04` prior to coordinated retirement | Exactly one exception (`agent-integration -> memory-runtime`) |
| `ADR-3091-04` | Attempt any other `L3 -> L4` edge | Rejected as forbidden |
| `ADR-3091-05` | Delete `DEP-UP-04` exception without validator update | Rejected fail-closed |
| `ADR-3091-06` | Infer dependency edge solely from layer label | Rejected per Appendix D precedence |
| `ADR-3091-07` | Propose Path B withdrawal of V3 target dependency | Rejected; Path A is the sole selected target |
| `ADR-3091-08` | Apply Path A atomically under all 5 predicates | `agent-integration` in `L4`, `DEP-UP-04` exceptions empty, DAG acyclic |
## 6. Change control and non-goals
Any normative revision to this ADR MUST ship with synchronized English and Chinese mirrors. This ADR does not modify implementation code, CI layer maps, validators, work-item indexes, or V3 freeze documents, and does not reassign storage ownership (governed by `10-storage-consistency`).
The three Phase 1 storage contracts split from this issue close the cross-contract topology for this decision: `STOR-AUTH-BOUNDARY-001` (`10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md`, the `Candidate` authority for the storage authority split), `STOR-OUTBOX-WM-001` (`10-storage-consistency/phase-1-eventstore-outbox-and-watermark-contract.md`), and `STOR-FORGET-REC-001` (`10-storage-consistency/phase-1-forget-projection-and-recovery-contract.md`). This ADR adjudicates layer topology only and MUST NOT be read as a storage authority. None of the three contracts supersedes `02-domain-model/phase-1-sqlite-adapter-contract.md` or `04-memory-compiler/phase-1-event-store-contract.md`, and none may be promoted to `Canonical` without a separate, approved supersession decision. All three contracts are present in the target branch as Under-Review, Unverified, Candidate/Informative documents; their existence provides no approval, no waiver of the review gate, and no `Canonical` authorization. PRs #3429, #3430, and #3431 are closed without merge, so they are not evidence of approval or of a remaining landing-order dependency. This ADR and the three contracts remain subject to independent review and formal approval, and any unresolvable reference MUST still fail closed at merge time. The closure of Issue #3091 is a tracking outcome, not approval of this ADR; broader architecture tracking in Issue #1865 remains OPEN.
