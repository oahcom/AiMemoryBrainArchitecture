
# AI Memory Brain — Architecture Breakthrough Research Overview

- Research ID: ABR-SESSION-0-2026-11-18
- Revision: M21 Round 1
- Status: **CANDIDATE / TO_VALIDATE; not an architecture approval**
- Audit baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Governing architecture: The V3 contract remains the normative governance basis; the historical decision set was Owner-approved, while the current amended contract text is Draft and pending Owner re-approval
- Scope: Forget verification, Memory IR / Compiler, Memory Operating System

## 1. Executive Summary

This research evaluates three possible simplifications to the existing Memory Brain architecture:

1. **Forget verification:** establish whether the independently owned admission, dependency registration, publication, visibility and physical cleanup mechanisms compose into a safe protocol.
2. **Memory IR:** determine whether a typed, versioned intermediate representation can reduce duplicated interpretation between existing compiler stages without creating a second domain or canonical authority.
3. **Runtime resource management:** determine whether shared resource accounting and scheduling can reduce duplicated resource-policy mechanisms while preserving existing domain ownership.

None of these research directions authorizes an implementation change.

The V3 architecture-freeze contract is the governing normative reference. Research recommendations cannot override its decisions, expand its approved implementation scope, or convert unverified requirements into completed capabilities.

The central conclusion remains:

**Preserve the frozen authority model. Investigate narrow mechanism reuse only where measurable benefits justify additional complexity.**

## 2. Authority, Baseline and Evidence

### 2.1 Governing contract

The V3 decision set was historically approved by the Owner and remains normative within its approved scope. The current amended contract text carries `decision_status: Draft` (`approver: null`) and is pending Owner re-approval; the historical approval does not constitute approval of this current text.

The historical approval establishes the architecture decision baseline, not implementation completion.

The following constraints are particularly relevant:

- One physical `brain.sqlite` file for Phase 1.
- One shared `SqliteUnitOfWork` for coordinated writes.
- `memory-event-store-sqlite` as the sole D Fence persistence authority.
- `memory-runtime` as the unique `VerifiedReadAuthority` verification boundary.
- Separate T1 logical Forget and T2 physical cleanup.
- Plaintext SQLite physical-erasure claims are limited to L3.
- Phase 1 uses minimal time semantics and read-only BMCP.
- Full bitemporal queries and BMCP writes remain Phase 2 capabilities.
- Runtime calibration values remain pending empirical verification.

### 2.2 Evidence classification

| Classification | Meaning |
|---|---|
| DECIDED | Explicitly established by the V3 contract |
| CANDIDATE | Research proposal requiring owner review |
| TO_VALIDATE | Requires reproducible implementation or empirical evidence |
| UNRESOLVED | Insufficient evidence or an outstanding decision |
| REJECTED | Incompatible with the frozen architecture or unjustified complexity |

### 2.3 Historical evidence limitations

The original research reports were produced against historical November 2026 source snapshots.

Their historical experiments and observations remain historical evidence. They must not be presented as verification of the December 2026 V3 baseline.

In particular:

- A bounded model result does not prove implementation correctness.
- A synthetic experiment does not prove production performance.
- A documented interface does not prove its implementation exists.
- An approved architecture contract does not establish that its acceptance tests have passed.

## 3. Workstream A — Forget Formal Verification

### 3.1 Research question

Can the Forget protocol prevent resurrection and unauthorized visibility across concurrent admission, publication, indexing, caching, restore and physical cleanup?

The critical boundary is the composition of:

- D: canonical Forget Fence and suppression authority.
- E: compiler work, derivative registration and publication.
- I: authorization, Permission and global governance.
- Storage: atomic persistence and recovery.
- F/G/H: retrieval, Context and Adapter delivery/application.

These responsibilities must not be collapsed into one interchangeable state machine.

### 3.2 Frozen architectural constraints

The V3 contract establishes:

1. T1 atomically commits logical suppression, projection synchronization, index invalidation and durable cleanup enqueue.
2. T2 performs asynchronous physical cleanup.
3. T1 must not wait for `VACUUM`, WAL checkpoint truncation or global connection closure.
4. T1 and T2 have independent completion conditions.
5. The D Fence has one persistence authority.
6. Participating writes use the shared transaction boundary.
7. Unknown or stale authority state must fail closed.
8. Physical-erasure guarantees must not exceed the verified L1–L4 assurance level.

The V3 contract does not permit a research model to substitute for actual database, recovery and fault testing.

### 3.3 Research disposition

<badge color="success">DECIDED</badge> Preserve the V3 T1/T2 and authority boundaries.

<badge color="warning">CANDIDATE</badge> Extend formal models to cover concurrent admission, publication, dependency registration, restore and replay.

<badge color="warning">TO_VALIDATE</badge> Establish refinement between the model, actual SQLite transaction behavior and cross-module execution.

### 3.4 Principal risks

- Partial dependency registration.
- Publication racing with Fence advancement.
- Stale worker execution after lease expiration.
- Lost acknowledgements.
- Restore from a snapshot with older control state.
- Physical cleanup incorrectly reported as complete.
- Local projections incorrectly treated as authoritative Fence state.

## 4. Workstream B — Memory IR / Compiler

### 4.1 Research question

Can a shared typed intermediate representation reduce duplicated stage conversions, improve provenance completeness and make incremental recompilation easier?

The existing Compiler remains the execution and transformation domain.

IR must not become a second canonical data model.

### 4.2 Frozen architectural constraints

- `memory-domain` owns the canonical domain value objects.
- D owns canonical commit and Forget authority.
- The Compiler must coordinate through the approved Ports.
- The Compiler must not establish independent SQLite or D Fence authority.
- Evidence and provenance must remain traceable.
- The V3 temporal and Fact/Claim revision decisions must be respected.
- Phase 2 capabilities must not be silently introduced into Phase 1.

The frozen Fact/Claim relationship is:

`FactRevision -> ClaimRevision 1:N`

This is no longer an unresolved research decision.

### 4.3 Research disposition

<badge color="warning">CANDIDATE</badge> Evaluate a lightweight, typed and versioned IR inside the existing Compiler.

<badge color="success">DECIDED</badge> Canonical identity, lifecycle, authorization, Forget and canonical commit are not IR responsibilities.

<badge color="warning">TO_VALIDATE</badge> Determine whether existing Compiler contracts already provide equivalent capabilities before introducing another representation.

### 4.4 Principal risks

- Duplicate schemas and conversions.
- Confusion between candidate assertions and canonical revisions.
- Provenance loss during transformations.
- Incremental recompilation using obsolete authorization or Fence evidence.
- Historical IR migration costs.
- Introducing a general compiler framework without measurable benefit.

## 5. Workstream C — Memory Operating System

### 5.1 Research question

Can shared resource accounting reduce duplicated budgets and scheduling logic without merging independent domain authorities?

The research target is resource coordination, not a new Memory OS kernel.

### 5.2 Frozen architectural constraints

- Canonical Memory is not an evictable cache.
- Context membership and Context versioning retain their existing ownership.
- Retrieval and Activation are distinct concepts.
- Forget, Permission, Scope and Security are hard gates.
- Resource priority cannot establish authorization.
- Applied Context is not cache residency.
- Phase 1 architecture and acceptance boundaries remain governed by V3.

### 5.3 Research disposition

<badge color="warning">CANDIDATE</badge> Evaluate a shared in-process Runtime Resource Manager.

It may coordinate:

- Resource accounting.
- Hierarchical budgets.
- Admission and scheduling.
- Fairness.
- Cancellation and bounded reservations.
- Reclaim of disposable projections.

It must not own:

- Canonical identity.
- Forget or Permission.
- Context membership.
- Canonical lifecycle.
- Verified reads.
- Adapter application state.

### 5.4 Principal risks

- Resource coordination becoming an accidental authorization layer.
- Cache eviction being confused with Context reduction.
- Cross-owner state coupling.
- A shared allocator becoming a new single point of failure.
- Synthetic fairness improvements hiding retrieval-quality regressions.

## 6. Consolidated Architecture Assessment

| Research direction | Current disposition | What is established | What remains unproven |
|---|---|---|---|
| Forget verification | Preserve V3 contract | T1/T2 and authority boundaries | Full cross-module implementation safety |
| Memory IR | Shadow candidate | Existing Compiler authority boundaries | Incremental and provenance benefits |
| Resource Manager | Shadow candidate | Independent domain ownership | Measurable performance and complexity improvements |
| Full Memory OS kernel | REJECTED | No requirement established | No justification for additional kernel complexity |

No research recommendation supersedes the V3 contract.

## 7. Next Experiments

1. **Forget:** model T1/T2, registration, publication, crash recovery and restore. Compare counterexamples against actual transaction and recovery behavior.
2. **Compiler:** compare the existing pipeline with a narrow Shadow IR using identical inputs, measuring deterministic output, provenance completeness, conversion count and resource overhead.
3. **Runtime:** compare existing resource management with a shared accounting prototype using identical workloads. Measure fairness, retrieval quality, tail latency, resource consumption and starvation.

All experiments must preserve the current production path until the relevant Owners approve a change.

## 8. Open Questions

**OQ-01 — Forget refinement**

What exact model-to-implementation refinement evidence is sufficient to establish the V3 Forget invariants across all participating modules?

**OQ-02 — Compiler representation**

Do the current detailed Compiler contracts already provide equivalent typed intermediate representation and provenance capabilities, making a separate IR unnecessary?

**OQ-03 — Resource coordination**

Can shared resource accounting produce measurable improvements without increasing trusted state, recovery complexity or cross-owner coupling?

## 9. Final Disposition

- V3 architecture: DECIDED.
- Forget formal verification extension: CANDIDATE.
- Memory IR: CANDIDATE.
- Shared Runtime Resource Manager: CANDIDATE.
- Full Memory OS kernel: REJECTED.
- Production implementation approval: NOT GRANTED.
- Production safety certification: NOT ESTABLISHED.

**Conclusion: preserve V3, validate narrow improvements, and do not promote research candidates into normative architecture without Owner approval.**
