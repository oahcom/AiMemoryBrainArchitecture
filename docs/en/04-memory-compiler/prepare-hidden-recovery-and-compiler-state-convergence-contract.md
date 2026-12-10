---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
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
      last_verified_date: "2026-12-10"
      last_verification_note: "English mirror aligned 1:1 to canonical root blob 97366b55b188bba2abae0907f45bc5036f89dd2b for Issue #2914 (Bug-08)."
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
    canonical_status: Non-Canonical
    canonical_scope: "Prepare-Hidden Cross-Authority Recovery and Compiler State Machine Convergence Contract"
    canonical_scope_id: "memory-compiler/prepare-hidden-recovery-and-compiler-state-convergence-contract"
    canonical_scope_keywords:
      - "prepare-hidden"
      - "crash-recovery"
      - "compiler-state-machine"
      - "recovery-convergence-budget"
      - "bug-08"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/prepare-hidden-recovery-and-compiler-state-convergence-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/prepare-hidden-recovery-and-compiler-state-convergence-contract.md"
---
# Prepare-Hidden Cross-Authority Recovery and Compiler State Machine Convergence Contract

- Source: [`04-memory-compiler/prepare-hidden-recovery-and-compiler-state-convergence-contract.md`](../../../04-memory-compiler/prepare-hidden-recovery-and-compiler-state-convergence-contract.md)
- Source revision: 97366b55b188bba2abae0907f45bc5036f89dd2b
- Chinese counterpart: [Prepare-Hidden 跨权威恢复与编译器状态机收敛契约](../../zh-CN/04-memory-compiler/prepare-hidden-recovery-and-compiler-state-convergence-contract.md)
- **Status:** CANDIDATE architecture convergence specification for Issue `#2914` (`Bug-08`, Execution Layer `L2`, Parent Umbrella `#1868`, Linked Umbrellas `#1867`, `#1869`).
- **Owner:** Owner E (Memory Compiler) leads compiler state convergence; Owner D holds sole normative commit, cursor, and `ForgetFence` logical authority.

## 1. Architecture Target, Phase 1 Scope, and Authority Boundaries (A9-1)

### 1.1 Architecture Target and Phase 1 Domain Bound

1. `Prepare-Hidden` is explicitly specified as a cross-authority **architecture target** and is not implemented in `crates/**`.
2. Phase 1 scope `MUST` remain strictly bounded to a **single-policy-domain** execution boundary; multi-policy-domain and cross-tenant atomic transactions are deferred to **Phase 2**.
3. Implementations `MUST NOT` expose `STAGED_PRIVATE`, `PREPARE_HIDDEN`, `DECISION_PENDING`, or `COMMIT_DECIDED` artifacts to retrieval or external read paths prior to `PUBLISHED`.

### 1.2 Owner Authority Matrix and Mutual Exclusions

| Authority | Normative Responsibility | Explicit Boundary |
|---|---|---|
| Owner E (Memory Compiler) | Leads compiler state-machine convergence and `04-memory-compiler/` lifecycle tracking | `MUST NOT` unilaterally advance D commit or cursor state |
| Owner D (Ledger / Commit Authority) | Sole normative authority for commit decision, partition cursor, and `ForgetFence` logical state | `MUST` issue durable commit decision before publication |
| Owner F (Retrieval) | Enforces read-path visibility filtering (`PUBLISHED` gate) | `MUST NOT` surface non-published or ambiguous artifacts |
| Owner I (Control-Plane Governance) | Independent anti-rollback control-plane governance and audit | `MUST NOT` co-sign or advance Owner D's logical `ForgetFence` |
| Storage / Consistency | Physical execution and durable physical receipts only | Holds zero normative authority; is not a 10th Owner |
| Owner C (Agent / Context) | Participates only when agent-side context or reasoning boundary proofs are affected | `MAY` contribute boundary proofs; no unilateral commit right |

Mutual exclusions:
- Bug-08 cross-authority commit success is strictly distinct from Bug-05 Agent Applied fact.
- Partition cursor ordering invariants belong to Bug-04.
- Forget anti-rollback monotonic enforcement belongs to Bug-07.

## 2. Four-Scenario Crash Recovery Decision Table (A9-2)

During node or cross-authority crash recovery, every in-flight work item `MUST` be resolved deterministically according to the four scenarios below without exposing partial or unconfirmed state:

| Scenario | Observed Durable State | Visibility Invariant | Deterministic Recovery Action |
|---|---|---|---|
| 1. Prepared, Not Committed | `PREPARE_HIDDEN` present without a durable Owner D commit decision | Strictly hidden (`MUST NOT` be visible) | Execute deterministic cleanup/abort on timeout or missing commit decision |
| 2. Hidden, Not Yet Published | `DECISION_PENDING` or `COMMIT_DECIDED` prior to `PUBLISHED` | Strictly hidden (`MUST NOT` be visible) | Idempotently advance to `PUBLISHED` if a valid durable Owner D commit decision exists; otherwise abort and clean up |
| 3. Single-Side Succeeded, Other Unconfirmed | One authority durable receipt exists while counterparty confirmation is missing | Successful side remains strictly hidden until bilateral confirmation and consistency decision | Execute unified Roll-forward or Rollback strictly per the sole durable commit decision record; prolonged semi-visible state is prohibited |
| 4. Both Sides Unknown | Neither side holds a confirmed durable receipt or commit decision | Mandatory Fail-closed isolation with zero visibility | Run deterministic decision query against authoritative ledger; `MUST NOT` guess-allow |

## 3. Compiler State Machine Convergence (A9-3)

1. All split compiler lifecycle state machines across `04-memory-compiler/` `MUST` converge onto the single canonical state progression defined in `04-memory-compiler/compiler-state-and-producer-admission.md` §2:
   `RECEIVED -> VALIDATING -> ACCEPTED -> D_REGISTRATION_PENDING -> REGISTERED -> QUEUED -> LEASED -> RUNNING -> STAGED_PRIVATE -> DEPENDENCY_REGISTRATION_PENDING -> DEPENDENCIES_COMPLETE -> PREPARE_HIDDEN -> DECISION_PENDING -> COMMIT_DECIDED -> OWNER_COMMIT_PENDING -> PUBLISHED -> TERMINAL`
   (alongside failure terminal transitions `REJECTED -> TERMINAL` and `ABORTED -> TERMINAL`).
2. Legacy state labels in `phase-3.6-joint-producer-publication-decision.md` §2 and `phase-3.6.2-jf10-cross-authority-recovery-protocol.md` (Phase A / Phase B / Phase C) `SHOULD` be treated strictly as compatibility labels mapped onto the canonical §2 states:

| Canonical §2 State(s) | `phase-3.6` §2 Compatibility Label | `phase-3.6.2` Compatibility Label |
|---|---|---|
| `STAGED_PRIVATE`, `DEPENDENCY_REGISTRATION_PENDING`, `DEPENDENCIES_COMPLETE` | Pre-admission / Dependency staging | Phase A (Private Staging) |
| `PREPARE_HIDDEN`, `DECISION_PENDING` | Joint prepare & decision pending | Phase B (Prepare-Hidden & Bilateral Hold) |
| `COMMIT_DECIDED`, `OWNER_COMMIT_PENDING`, `PUBLISHED` | Publication decision & Owner commit | Phase C (Commit & Publication) |
| `REJECTED`, `ABORTED`, `TERMINAL` | Rejected / Aborted terminal | Terminal Cleanup / Abort |

## 4. Recovery Convergence Budget and Invalid Configuration Rejection (A9-4)

1. Node recovery `MUST` enforce an explicit, finite, strictly positive `max_recovery_convergence_duration` (in milliseconds) starting at node recovery initiation.
2. If `max_recovery_convergence_duration` expires while any of the following proofs is below 100% completeness, the node `MUST` remain Fail-closed unready, emit structured timeout diagnostics, and admit zero normal read/write traffic:
   - Partition cursor alignment proof;
   - Anti-rollback catch-up proof;
   - Pending-commit tri-state evidence completeness.
3. Missing, zero (`0`), negative (`< 0`), or unparseable `max_recovery_convergence_duration` configuration `MUST` fail-closed immediately at startup/config validation; implementations `MUST NOT` fall back to an infinite or unbounded wait.
