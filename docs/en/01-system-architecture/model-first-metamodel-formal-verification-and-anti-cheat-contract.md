---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative Phase 2+ pure-architecture specification; owner ratification and implementation conformance are separate gates."
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Model-First Architecture Metamodel, Formal Verification, and Anti-Cheat Gates Contract"
    canonical_scope_id: "architecture/model-first-metamodel-formal-verification-anti-cheat"
    canonical_scope_keywords:
      - "model-first-metamodel"
      - "formal-verification"
      - "anti-cheat-gates"
      - "calm-likec4-quint"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/model-first-metamodel-formal-verification-and-anti-cheat-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/model-first-metamodel-formal-verification-and-anti-cheat-contract.md"
---
# Model-First Architecture Metamodel, Formal Verification, and Anti-Cheat Gates Contract
- Source: [`01-system-architecture/model-first-metamodel-formal-verification-and-anti-cheat-contract.md`](../../../01-system-architecture/model-first-metamodel-formal-verification-and-anti-cheat-contract.md)
- Source revision: ccf58ca808b76ee5f4b8a943291578274583c583

- Contract ID: `ARCH-MFV-001` (v1.0.0) | Phase 2+ / research-reserve Pure-Architecture normative contract for Model-First architecture metamodeling (FINOS CALM / LikeC4), locked-invariant formal verification (Alloy 6 / Quint / Quint Connect), and five Anti-Cheat Verification Gates (`#3151`). Does not block Phase 1 Local-first release convergence; owner ratification and implementation conformance remain separate gates.

## 1. Scope, Phase-2+ Positioning, and Pure-Architecture Boundary
This contract defines the architecture-level specification boundary for Model-First governance and anti-cheat formal verification under umbrella `#1865` (related: `#3141`, `#3147`, `#2620`). It preserves existing invariants `I-01` through `I-24` and MUST NOT introduce any new invariant identifier (`I-25` or beyond). All executable Rust/SQLite WAL Deterministic Simulation Testbed work (`turmoil`, WAL-capable Custom VFS, `proptest-state-machine`, and Quint Connect ITF drivers) belongs exclusively to `oahcom/AiMemoryBrain#42` (Category 2B split); this repository MUST NOT introduce `crates/**` code, `.rs:<line>` bindings, or Phase 1 runtime dependencies.

## 2. Model-First Architecture Metamodel (CALM + LikeC4)
When Phase 2+ Model-First validation is activated, a three-layer machine-checkable metamodel (Pattern, Standard, Control) conforming to FINOS CALM JSON Schema MUST serve as the single machine-readable topology and policy model. Architecture diagrams MUST be compiled deterministically from the metamodel (e.g., LikeC4 DSL views) rather than hand-edited independently. Any structural or policy drift between declared architecture nodes/flows and the validated metamodel MUST fail closed during verification.

## 3. Locked-Invariant Formal Specification and Bidirectional Oracle
Phase 2+ formal verification MUST separate relational safety modeling (Alloy 6 for permission boundaries, graph reachability, and Forget non-resurrection) from concurrent protocol state machines (Quint). Conformance MUST support bidirectional verification: forward ITF trajectory generation validating state-field and error-condition equivalence, and reverse trace validation against execution logs to detect spec-to-implementation drift.

### 3.1 Initial Target Protocols and `invariants_manifest.toml` Contract
The initial Phase 2+ formal specification targets MUST cover three core protocols:
1. **Forget Anti-Rollback and Non-Resurrection (`I-08`)**: Tombstone fence monotonicity and cross-restore non-resurrection.
2. **Evidence Asynchronous Revocation (`I-07`)**: Provenance preservation and fail-closed revocation propagation.
3. **Delivery State Machine**: Monotonic state transitions, idempotency, and terminal-state finality.

Every locked invariant MUST be registered in a declarative `invariants_manifest.toml` registry specifying `invariant_id`, `protocol_scope`, `spec_artifact_path`, `ast_signature_sha256`, and `owner_authority`. Automated agents MUST NOT edit locked invariant definitions or silently omit invariants from model-checker configuration files.

## 4. Five Anti-Cheat Verification Gates
To prevent LLM verification cheating (silent invariant omission, state-space collapse, proof `assume/admit`, and vacuous assertions), Phase 2+ formal and simulation verification pipelines MUST enforce five Fail-Closed gates:

| Gate | Name | Normative Requirement | Fail-Closed Condition |
|---|---|---|---|
| **Gate 1** | Invariant Immutability Lock | Inject invariants strictly from owner-locked `invariants_manifest.toml` with AST signature verification. | Any unauthorized invariant edit, missing property, or generated `.cfg` override MUST fail closed. |
| **Gate 2** | Anti-Vacuity Gate | Require precondition reachability witness checks, a minimum reachable state-space floor, and a negative broken-fixture test. | Unreachable preconditions, collapsed state spaces, or a green broken fixture MUST fail closed. |
| **Gate 3** | Anti-Tautology Mutation Gate | Run incremental diff-scoped mutation testing on verification targets. | Surviving mutants exceeding the zero-tolerance threshold on locked invariants MUST fail closed. |
| **Gate 4** | Empty-Assertion and Critic Audit | Enforce static AST bans on empty/no-op assertions and require heterogeneous model-family Critic classification (`sound`, `vacuous`, `dead_check`). | Any empty assertion or Critic verdict of `vacuous` or `dead_check` MUST fail closed. |
| **Gate 5** | Deterministic Seed and Cross-Backend Gate | Run golden-seed deterministic fast checks on PRs and high-budget nightly randomized exploration with dual-backend cross-checking. | Nondeterministic replay on a fixed `u64` seed or cross-backend disagreement MUST fail closed. |

## 5. Non-Goals and Conformance Boundary
This contract MUST NOT be interpreted as asserting that CALM, LikeC4, Alloy 6, Quint, or the five CI gates are currently implemented in this repository or required for Phase 1 Local-first release. Implementation of the Rust SQLite WAL deterministic simulation testbed, CI workflow wiring, and executable Quint drivers remains out of scope for AMBA and is tracked in `oahcom/AiMemoryBrain#42`.
