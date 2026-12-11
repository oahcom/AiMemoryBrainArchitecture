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

**Scope:** Issue `#1163` (reconciling Owner B Domain Model, `#1159` D-1 immutable Relation revision identity, `#1173` governed reinstatement, and Owner D's branch-pinned Relation lifecycle proposal).

**Normative Status:** `SPEC-DEFINED` (recording the Owner Decision of 2026-11-25 on Issue `#1163`). No runtime code change is authorized by this specification, and no `IMPL-VERIFIED` claim is asserted for any crate.

## 1. Reconciliation Scope and Authority Boundaries

### 1.1 Reconciliation of B and D Models under D-1 (`#1159`)

Prior to this contract, `02-domain-model/core-entities.md` (§7) and `02-domain-model/relationships-and-provenance.md` (§3) defined Relation lifecycle values (`proposed`, `active`, `superseded`, `retracted`) without a complete transition or serving contract, while Owner D's non-main proposal (`entity-and-relationship-manager.md` §7) remained unmerged and candidate-only.

Per the controlling Owner Decision on Issue `#1163`:

- Owner B's Relation lifecycle taxonomy and Owner D's branch state machine collapse into **one unified revision-based state machine**.
- **`#1159` (Decision D-1) identity model is authoritative:** a Relation has a stable logical `relation_id` and immutable revision objects (`relation_revision_id`), matching the immutable revision model used by `Claim`. Lifecycle transitions operate over immutable revisions and explicit successor links; historical revision payloads are never mutated in place.

### 1.2 Cross-Owner Authority Split

| Owner | Authoritative Responsibility | Explicit Non-Responsibility |
|---|---|---|
| **Owner B (`domain-model`)** | Owns Relation lifecycle state taxonomy, allowed/forbidden transition rules, transition guard predicates, supersession/retraction/reinstatement semantics, and current-versus-historical visibility semantics. | Does not decide graph retrieval ranking (Owner F), storage DDL/indexes (Owner D), or authorization/Forget policy (Owner I). |
| **Owner D (`memory-brain` / canonical commit)** | Owns canonical write serialization, atomic revision commit, CAS concurrency/idempotency execution, historical revision lookup, and `Forget` / `ForgetFence` dependency traversal. | Does not redefine lifecycle transition rules or weaken Owner I authorization checks. |
| **Owner I (`security-policy`)** | Owns `Scope` / `Permission` authorization policy, actor authority verification, and `Forget` policy. | Does not redefine Domain Model state taxonomy. |
| **Owner F (`memory-retrieval`)** | Consumes `read_current` and explicit historical revision reads for graph retrieval and ranking. | MUST NOT surface `Superseded`, `Retracted`, `Proposed`, or `Rejected` revisions in current graph traversal. |

## 2. Unified Relation Lifecycle State Machine

### 2.1 Lifecycle States

Every immutable `RelationRevision` carries exactly one `lifecycle_state` from the closed set:

| State | Meaning | Terminal for Revision? | Visible in `read_current`? |
|---|---|---|---|
| `Proposed` | Candidate Relation revision awaiting activation or rejection. | No | No |
| `Active` | Authoritatively committed, currently serving Relation revision. | No | **Yes (sole state)** |
| `Rejected` | Proposed Relation revision declined before activation. | **Yes** | No |
| `Superseded` | Formerly `Active` revision replaced by a governed successor revision of the same `relation_id`. | **Yes** | No |
| `Retracted` | Formerly `Active` revision withdrawn from current truth with preserved retraction reason and history. | **Yes** | No |

### 2.2 Allowed and Forbidden Transitions

**Allowed transitions (exhaustive):**

1. `(none) -> Proposed` (initial revision creation under proposal workflow) or `(none) -> Active` (direct governed commit when creation policy permits immediate activation, subject to full Section 3 guards).
2. `Proposed -> Active` (activation).
3. `Proposed -> Rejected` (rejection prior to activation).
4. `Active -> Superseded` (supersession by an explicit successor revision).
5. `Active -> Retracted` (retraction).

**Forbidden transitions (MUST fail closed):**

- **Any transition out of a terminal state:** `Superseded -> *`, `Retracted -> *`, and `Rejected -> *` are unconditionally forbidden.
- **Direct reinstatement transition:** `Retracted -> Active` is strictly forbidden. Reinstatement MUST follow Section 4.2 (new governed revision per `#1173`).
- **Reverse or skip transitions:** `Active -> Proposed`, `Active -> Rejected`, `Proposed -> Superseded`, and `Proposed -> Retracted` are forbidden.

## 3. Mandatory Transition Guards

Every lifecycle transition MUST be evaluated atomically at Owner D's write serialization point and MUST satisfy all guard predicates:

1. **Non-empty `reason`:** A structured, non-empty `transition_reason` is mandatory. A transition with an empty or missing reason is treated as an unauthorized silent deletion and MUST be rejected (`MISSING_TRANSITION_REASON`).
2. **Authenticated `actor`:** A verifiable `ActorRef` identifying the initiating principal/actor MUST be present (`MISSING_TRANSITION_ACTOR`).
3. **Transition `authority`:** The actor MUST hold explicit authority to issue the specific lifecycle transition kind (e.g., activation, supersession, retraction) (`INSUFFICIENT_TRANSITION_AUTHORITY`).
4. **Owner I `Scope` / `Permission` check at write serialization point:** Owner I authorization MUST be verified against the Relation's canonical `ScopeRef`s and target operation at the write serialization point (not merely cached from an earlier read) (`AUTHORIZATION_SCOPE_DENIED`).
5. **Required `evidence`:** Transitions that assert or withdraw domain facts (`Proposed -> Active`, `Active -> Superseded`, `Active -> Retracted`) MUST attach required provenance/evidence references per `02-domain-model/relationships-and-provenance.md`; missing required evidence MUST be rejected (`MISSING_TRANSITION_EVIDENCE`).

## 4. Supersession, Retraction, and Reinstatement Semantics

### 4.1 Supersession (`Active -> Superseded`)

Supersession MUST satisfy all invariants atomically in a single write transaction:

- **Mandatory successor revision:** A new immutable successor revision `R_next` MUST exist and be committed atomically with the transition. A `Superseded` transition without a valid `successor_revision_ref` MUST be rejected (`SUPERSESSION_MISSING_SUCCESSOR`).
- **Same logical identity:** `R_next.relation_id == R_prev.relation_id` (`SUPERSESSION_IDENTITY_MISMATCH`).
- **Endpoint and type compatibility:** `R_next` MUST have endpoints and relation type compatible with `R_prev` under `#1106`/`#1110` vocabulary compatibility rules; incompatible endpoint or type changes MUST be modeled as retraction of `R_prev` plus creation of a distinct Relation (`SUPERSESSION_INCOMPATIBLE_ENDPOINTS`).
- **Immutable predecessor preservation:** `R_prev` MUST NOT be mutated or deleted; it remains historically resolvable by its exact `relation_revision_id` under `Superseded` disposition with a forward link to `R_next`.

### 4.2 Retraction (`Active -> Retracted`) and Governed Reinstatement (`#1173`)

- **Terminality:** Retraction is terminal for `R_prev`. `R_prev` MUST retain its original payload, retraction timestamp, actor, authority, evidence, and reason, and remains readable only via explicit historical lookup under its `Retracted` disposition.
- **No silent reactivation:** `Retracted -> Active` on `R_prev` is forbidden (`TERMINAL_STATE_EXIT_FORBIDDEN`).
- **Governed reinstatement (`#1173`):** If a previously retracted relationship is later re-established, the system MUST create a **new immutable revision** (`R_reinstated`) carrying fresh evidence, reason, actor, and Owner I authorization, with an explicit lineage link referencing the prior retracted revision. The retracted predecessor remains immutable and `Retracted`.

## 5. Current-Versus-Historical Visibility Semantics

| Read API / Query Mode | Allowed States Returned | Normative Semantics |
|---|---|---|
| **`read_current` / current graph traversal** | **`Active` only** | MUST exclude `Proposed`, `Rejected`, `Superseded`, and `Retracted` revisions deterministically. |
| **Explicit historical read (`read_revision(relation_revision_id)`)** | Any committed state (`Proposed`, `Active`, `Rejected`, `Superseded`, `Retracted`) | MUST accept an explicit exact `relation_revision_id` and return **that exact revision** with its recorded `lifecycle_state` and disposition — NEVER silently redirecting to or substituting the current `Active` revision. |
| **As-of historical query (`read_as_of(relation_id, as_of_cursor)`)** | Exact revision effective at `as_of_cursor` | Deterministic point-in-time resolution without mutating or hiding superseded/retracted audit history. |

## 6. Concurrency, Idempotency, Pinning, and Forget Interaction

1. **CAS Concurrency & Idempotency:** Transitions execute via compare-and-swap on the current `expected_revision_id` and `expected_lifecycle_state` at Owner D's write serialization point. Conflicting concurrent transitions MUST fail closed (`CONCURRENT_TRANSITION_CONFLICT`); retried requests with identical idempotency key and payload return the recorded outcome without duplicating revisions.
2. **Exact Revision Pinning (`MemoryVersion`, `Evidence`, `Provenance`):** A `MemoryVersion` snapshot or provenance record MUST pin exact immutable `RelationRevisionRef`s (per `#1159` and `#1120`), never a mutable `relation_id` head pointer. Later supersession or retraction of the Relation MUST NOT retroactively rewrite what a historical `MemoryVersion` pinned.
3. **`Forget` Dependency Traversal:** Owner D's `Forget` / `ForgetFence` traversal MUST cover all revisions of a Relation (including `Superseded` and `Retracted` historical revisions) according to Owner I's Forget policy. Forgotten revisions MUST fail closed on both current and historical reads.

## 7. Deterministic Rejection Code Catalog and Conformance Red Cases

| Rejection Code | Trigger Condition |
|---|---|
| `TERMINAL_STATE_EXIT_FORBIDDEN` | Any transition attempted out of `Superseded`, `Retracted`, or `Rejected` (including `Retracted -> Active`). |
| `INVALID_LIFECYCLE_TRANSITION` | Any transition not in Section 2.2's exhaustive allowed list (e.g., `Active -> Proposed`, `Proposed -> Retracted`). |
| `MISSING_TRANSITION_REASON` | Transition omits or supplies an empty `transition_reason`. |
| `MISSING_TRANSITION_ACTOR` | Transition lacks a verifiable `ActorRef`. |
| `INSUFFICIENT_TRANSITION_AUTHORITY` | Actor lacks authority for the requested transition kind. |
| `AUTHORIZATION_SCOPE_DENIED` | Owner I `Scope`/`Permission` check fails at write serialization point. |
| `MISSING_TRANSITION_EVIDENCE` | Required provenance/evidence reference is absent for the transition. |
| `SUPERSESSION_MISSING_SUCCESSOR` | `Active -> Superseded` attempted without an atomic successor revision ref. |
| `SUPERSESSION_IDENTITY_MISMATCH` | Successor revision does not share `relation_id` with predecessor. |
| `SUPERSESSION_INCOMPATIBLE_ENDPOINTS` | Successor revision has incompatible endpoints or relation type. |
| `CONCURRENT_TRANSITION_CONFLICT` | CAS mismatch on `expected_revision_id` or `expected_lifecycle_state`. |

### 7.1 Mandatory Adversarial Red Cases

Any future implementation claiming `IMPL-VERIFIED` for Issue `#1163` MUST pass at minimum these deterministic conformance tests:

| Test Suite / Case ID | Scenario | Expected Outcome |
|---|---|---|
| `relation_transition_rejects_terminal_state_exit` | Attempt `Superseded -> Active`, `Retracted -> Active`, `Retracted -> Superseded`, and `Rejected -> Active` on terminal revisions. | Fail closed with `TERMINAL_STATE_EXIT_FORBIDDEN`; historical revision unchanged. |
| `read_current_excludes_superseded_and_retracted` | Populate graph with `Proposed`, `Active`, `Rejected`, `Superseded`, and `Retracted` revisions; invoke `read_current` and current graph traversal. | Returns **only** `Active` revisions; zero `Proposed`/`Rejected`/`Superseded`/`Retracted` rows returned. |
| `historical_read_returns_exact_revision_without_substitution` | Invoke `read_revision(R_superseded)` and `read_revision(R_retracted)` after a successor or reinstatement revision becomes `Active`. | Returns exact historical revision `R_superseded` / `R_retracted` with its terminal disposition; never silently substitutes current `Active`. |
| `transition_without_reason_rejected_as_deletion` | Attempt `Active -> Retracted` or `Active -> Superseded` with empty/null `transition_reason`. | Fail closed with `MISSING_TRANSITION_REASON`; state unchanged. |
| `supersession_without_successor_or_mismatched_endpoints_rejected` | Attempt `Active -> Superseded` with missing successor ref, mismatched `relation_id`, or incompatible endpoints. | Fail closed with `SUPERSESSION_MISSING_SUCCESSOR` / `SUPERSESSION_IDENTITY_MISMATCH` / `SUPERSESSION_INCOMPATIBLE_ENDPOINTS`. |
| `reinstatement_creates_new_revision_preserving_retracted_predecessor` | Reinstate a retracted relationship per `#1173` via governed new revision. | New `Active` revision created with lineage link; prior `Retracted` revision remains immutable and `Retracted`. |
