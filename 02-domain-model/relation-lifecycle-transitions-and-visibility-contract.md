---
document_metadata:
  domain: domain-model
  role: normative-standard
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
      last_verification_note: "SPEC-DEFINED normative contract recording Owner Decision on Issue #1163 (2026-11-25); no runtime code change authorized."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Candidate
    canonical_scope: "relation-lifecycle-transitions-and-visibility-contract"
    canonical_scope_id: "domain-model/relation-lifecycle-transitions-and-visibility-contract"
    canonical_scope_keywords:
      - "relation-lifecycle"
      - "lifecycle-transitions"
      - "historical-visibility"
      - "issue-1163"
    normative_status: Normative
    canonical_conflict_status: None
    canonical_conflict_resolution: null
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: null
    en: "docs/en/02-domain-model/relation-lifecycle-transitions-and-visibility-contract.md"
    zh-CN: "docs/zh-CN/02-domain-model/relation-lifecycle-transitions-and-visibility-contract.md"
---

# Relation Lifecycle Transitions and Current-Versus-Historical Visibility Contract
**Scope & Status:** Issue `#1163` (`SPEC-DEFINED`, Owner Decision 2026-11-25; no runtime code change or `IMPL-VERIFIED` claim). Reconciles Owner B's lifecycle enum (`02-domain-model/core-entities.md` §7, `relationships-and-provenance.md` §3), `#1159` D-1 immutable revision identity, `#1173` governed reinstatement, and Owner D's branch-pinned proposal (`entity-and-relationship-manager.md` §7) into **one unified revision-based state machine** where every Relation has a stable `relation_id` and immutable `relation_revision_id` payloads (never mutated in place).

## 1. Cross-Owner Authority Boundaries
| Owner | Authoritative Responsibility | Explicit Non-Responsibility |
|---|---|---|
| **Owner B (`domain-model`)** | Owns Relation lifecycle taxonomy, allowed/forbidden transition rules, guard predicates, supersession/retraction/reinstatement semantics, and current-vs-historical visibility semantics. | Does not decide graph retrieval ranking (Owner F), storage DDL/indexes (Owner D), or authorization/Forget policy (Owner I). |
| **Owner D (`memory-brain`)** | Owns canonical write serialization, atomic revision commit, CAS concurrency/idempotency execution, historical revision lookup, and `Forget`/`ForgetFence` dependency traversal. | Does not redefine lifecycle transition rules or weaken Owner I authorization checks. |
| **Owner I (`security-policy`)** | Owns `Scope`/`Permission` authorization policy, actor authority verification, and `Forget` policy. | Does not redefine Domain Model state taxonomy. |
| **Owner F (`memory-retrieval`)** | Consumes `read_current` and explicit historical revision reads for graph retrieval and ranking. | MUST NOT surface `Superseded`, `Retracted`, `Proposed`, or `Rejected` revisions in current graph traversal. |

## 2. Unified Relation Lifecycle State Machine
Every immutable `RelationRevision` carries exactly one `lifecycle_state` from the closed set:
| State | Meaning | Terminal for Revision? | Visible in `read_current`? |
|---|---|---|---|
| `Proposed` | Candidate Relation revision awaiting activation or rejection. | No | No |
| `Active` | Authoritatively committed, currently serving Relation revision. | No | **Yes (sole state)** |
| `Rejected` | Proposed Relation revision declined before activation. | **Yes** | No |
| `Superseded` | Formerly `Active` revision replaced by a governed successor revision of the same `relation_id`. | **Yes** | No |
| `Retracted` | Formerly `Active` revision withdrawn from current truth with preserved retraction reason and history. | **Yes** | No |
- **Allowed transitions (exhaustive):** (1) `(none) -> Proposed` (proposal workflow) or `(none) -> Active` (direct governed commit when policy permits, subject to Section 3 guards); (2) `Proposed -> Active`; (3) `Proposed -> Rejected`; (4) `Active -> Superseded`; (5) `Active -> Retracted`.
- **Forbidden transitions (MUST fail closed):** Any terminal-state exit (`Superseded -> *`, `Retracted -> *`, `Rejected -> *`); direct reinstatement (`Retracted -> Active`, which MUST follow Section 4 per `#1173`); and reverse/skip transitions (`Active -> Proposed`, `Active -> Rejected`, `Proposed -> Superseded`, `Proposed -> Retracted`).

## 3. Mandatory Transition Guards
Every lifecycle transition MUST be evaluated atomically at Owner D's write serialization point and MUST satisfy all five guards:
1. **Non-empty `reason`:** Structured, non-empty `transition_reason` is mandatory; missing/empty reason is treated as unauthorized silent deletion and MUST be rejected (`MISSING_TRANSITION_REASON`).
2. **Authenticated `actor`:** A verifiable `ActorRef` identifying the initiating principal MUST be present (`MISSING_TRANSITION_ACTOR`).
3. **Transition `authority`:** The actor MUST hold explicit authority for the specific transition kind (`INSUFFICIENT_TRANSITION_AUTHORITY`).
4. **Owner I `Scope`/`Permission` check:** Owner I authorization MUST be verified against canonical `ScopeRef`s and target operation at the write serialization point (never cached from an earlier read) (`AUTHORIZATION_SCOPE_DENIED`).
5. **Required `evidence`:** Transitions asserting or withdrawing facts (`Proposed -> Active`, `Active -> Superseded`, `Active -> Retracted`) MUST attach provenance/evidence per `02-domain-model/relationships-and-provenance.md` (`MISSING_TRANSITION_EVIDENCE`).

## 4. Supersession, Retraction, and Reinstatement Semantics
- **Supersession (`Active -> Superseded`, single atomic write transaction):** MUST commit a new immutable successor `R_next` with valid `successor_revision_ref` (`SUPERSESSION_MISSING_SUCCESSOR`); MUST preserve `R_next.relation_id == R_prev.relation_id` (`SUPERSESSION_IDENTITY_MISMATCH`); MUST satisfy `#1106`/`#1110` endpoint and relation-type compatibility, else retract `R_prev` and create a distinct Relation (`SUPERSESSION_INCOMPATIBLE_ENDPOINTS`); `R_prev` MUST NOT be mutated or deleted and remains historically resolvable under `Superseded` with a forward link to `R_next`.
- **Retraction (`Active -> Retracted`) & Reinstatement (`#1173`):** Retraction is terminal for `R_prev`, which MUST retain original payload, retraction timestamp, actor, authority, evidence, and reason for explicit historical lookup; `Retracted -> Active` on `R_prev` is forbidden (`TERMINAL_STATE_EXIT_FORBIDDEN`). Re-establishing a retracted relationship MUST create a **new immutable revision** (`R_reinstated`) with fresh evidence, reason, actor, Owner I authorization, and lineage link to `R_prev`, leaving `R_prev` immutable and `Retracted`.

## 5. Current-Versus-Historical Visibility Semantics
| Read API / Query Mode | Allowed States Returned | Normative Semantics |
|---|---|---|
| **`read_current` / current graph traversal** | **`Active` only** | MUST exclude `Proposed`, `Rejected`, `Superseded`, and `Retracted` revisions deterministically. |
| **Explicit historical read (`read_revision(relation_revision_id)`)** | Any committed state | MUST accept exact `relation_revision_id` and return **that exact revision** with its `lifecycle_state` and disposition — NEVER silently substituting current `Active`. |
| **As-of historical query (`read_as_of(relation_id, as_of_cursor)`)** | Exact revision at `as_of_cursor` | Deterministic point-in-time resolution without mutating or hiding superseded/retracted audit history. |

## 6. Concurrency, Idempotency, Pinning, and Forget Interaction
1. **CAS Concurrency & Idempotency:** Transitions execute via CAS on `expected_revision_id` and `expected_lifecycle_state` at Owner D's write serialization point; conflicts MUST fail closed (`CONCURRENT_TRANSITION_CONFLICT`), while retries with identical idempotency key and payload return the recorded outcome without duplicating revisions.
2. **Exact Revision Pinning (`MemoryVersion`, `Evidence`, `Provenance`):** MUST pin exact immutable `RelationRevisionRef`s (per `#1159`, `#1120`), never mutable `relation_id` head pointers; later supersession/retraction MUST NOT retroactively rewrite historical pins.
3. **`Forget` Dependency Traversal:** Owner D's `Forget`/`ForgetFence` traversal MUST cover all revisions (including `Superseded` and `Retracted`) per Owner I's Forget policy; forgotten revisions MUST fail closed on both current and historical reads.

## 7. Deterministic Rejection Codes and Mandatory Red Conformance Cases
- **Rejection Codes (all fail-closed):** `TERMINAL_STATE_EXIT_FORBIDDEN` (exit from `Superseded`/`Retracted`/`Rejected`, incl. `Retracted -> Active`); `INVALID_LIFECYCLE_TRANSITION` (not in Section 2 allowed list); `MISSING_TRANSITION_REASON`; `MISSING_TRANSITION_ACTOR`; `INSUFFICIENT_TRANSITION_AUTHORITY`; `AUTHORIZATION_SCOPE_DENIED` (Owner I write-point denial); `MISSING_TRANSITION_EVIDENCE`; `SUPERSESSION_MISSING_SUCCESSOR`; `SUPERSESSION_IDENTITY_MISMATCH`; `SUPERSESSION_INCOMPATIBLE_ENDPOINTS`; `CONCURRENT_TRANSITION_CONFLICT` (CAS mismatch).
- **Mandatory Adversarial Red Cases:** Any future implementation claiming `IMPL-VERIFIED` for Issue `#1163` MUST pass at minimum:
| Test Suite / Case ID | Scenario | Expected Outcome |
|---|---|---|
| `relation_transition_rejects_terminal_state_exit` | Attempt `Superseded -> Active`, `Retracted -> Active`, `Retracted -> Superseded`, `Rejected -> Active`. | Fail closed with `TERMINAL_STATE_EXIT_FORBIDDEN`; revision unchanged. |
| `read_current_excludes_superseded_and_retracted` | Populate `Proposed`/`Active`/`Rejected`/`Superseded`/`Retracted`; invoke `read_current` & current traversal. | Returns **only** `Active`; zero non-`Active` rows returned. |
| `historical_read_returns_exact_revision_without_substitution` | Call `read_revision(R_superseded)` and `read_revision(R_retracted)` after a newer revision becomes `Active`. | Returns exact historical revision with terminal disposition; never substitutes `Active`. |
| `transition_without_reason_rejected_as_deletion` | Attempt `Active -> Retracted` or `Active -> Superseded` with empty/null `transition_reason`. | Fail closed with `MISSING_TRANSITION_REASON`; state unchanged. |
| `supersession_without_successor_or_mismatched_endpoints_rejected` | Attempt `Active -> Superseded` with missing successor ref, mismatched `relation_id`, or incompatible endpoints. | Fail closed with `SUPERSESSION_MISSING_SUCCESSOR` / `SUPERSESSION_IDENTITY_MISMATCH` / `SUPERSESSION_INCOMPATIBLE_ENDPOINTS`. |
| `reinstatement_creates_new_revision_preserving_retracted_predecessor` | Reinstate retracted relationship per `#1173` via governed new revision. | New `Active` revision with lineage link; prior `Retracted` revision remains immutable and `Retracted`. |
