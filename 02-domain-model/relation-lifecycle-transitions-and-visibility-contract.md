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
**Scope & Status:** Issue `#1163` (`SPEC-DEFINED`, Owner Decision 2026-11-25; no runtime code change or `IMPL-VERIFIED` claim). Reconciles Owner B's lifecycle enum (`02-domain-model/core-entities.md` §7, `relationships-and-provenance.md` §3), `#1159` D-1 immutable revision identity (`RelationRef`, `RelationRevision` / `RelationRevisionRef`, `parent_revision_ref`, monotonic `revision`, and explicit `current_head_revision_ref`), `#1173` governed reinstatement, and Owner D's branch-pinned proposal (`entity-and-relationship-manager.md` §7) into **one unified revision-based state machine** where every immutable `RelationRevision` payload is never mutated in place and lifecycle transitions are recorded in a separate append-only `RelationRevisionDisposition` carrier.

## 1. Cross-Owner Authority Boundaries
| Owner | Authoritative Responsibility | Explicit Non-Responsibility |
|---|---|---|
| **Owner B (`domain-model`)** | Owns Relation lifecycle taxonomy, allowed/forbidden transition rules, guard predicates, supersession/retraction/reinstatement semantics, and current-vs-historical visibility semantics. | Does not decide graph retrieval ranking (Owner F), storage DDL/indexes (Owner D), or authorization/Forget policy (Owner I). |
| **Owner D (`memory-brain`)** | Owns canonical write serialization, atomic revision commit, CAS concurrency/idempotency execution, historical revision lookup, and `Forget`/`ForgetFence` dependency traversal. | Does not redefine lifecycle transition rules or weaken Owner I authorization checks. |
| **Owner I (`security-policy`)** | Owns `Scope`/`Permission` authorization policy, actor authority verification, and `Forget` policy. | Does not redefine Domain Model state taxonomy. |
| **Owner F (`memory-retrieval`)** | Consumes `read_current` and explicit historical revision reads for graph retrieval and ranking. | MUST NOT surface `Superseded`, `Retracted`, `Proposed`, or `Rejected` revisions in current graph traversal. |

## 2. Unified Relation Lifecycle State Machine
Per `#1159` D-1, every Relation splits stable identity (`RelationRef` / `relation_id`, `relation_type`, `scope_refs`), immutable revision payload (`RelationRevision` / `RelationRevisionRef` carrying `relation_revision_id`, `relation_id`, `parent_revision_ref` — `null` only on initial `revision == 1` and REQUIRED on every successor/reinstatement revision — and strictly monotonic `revision` integer `1, 2, ...`), and an explicit `current_head_revision_ref` pointer (separate from bare `RelationRef`, pointing strictly to the sole `Active` revision or `null` — NEVER to a `Proposed`, `Rejected`, `Superseded`, or `Retracted` revision). `RelationRevision` payload bytes MUST NOT be mutated in place. Lifecycle progression for each `relation_revision_id` is recorded exclusively in a separate append-only `RelationRevisionDisposition` carrier (`disposition_id`, `relation_revision_id`, `from_state`, `to_state`, `transition_reason`, `actor_ref`, `authority_ref`, `evidence_refs`, optional `successor_revision_ref`, `recorded_at`); a revision's effective `lifecycle_state` is its latest appended disposition from the closed set below:
| State | Meaning | Terminal for Revision? | Visible in `read_current`? |
|---|---|---|---|
| `Proposed` | Candidate Relation revision awaiting activation or rejection. | No | No |
| `Active` | Authoritatively committed, currently serving Relation revision. | No | **Yes (sole state)** |
| `Rejected` | Disposition-only terminal state for a `Proposed` candidate revision declined before activation. | **Yes** | No |
| `Superseded` | Formerly `Active` revision replaced by a governed same-`relation_id` successor revision, or by 1-to-N explicit successor `Relation`(s) upon endpoint merge/split. | **Yes** | No |
| `Retracted` | Formerly `Active` revision withdrawn from current truth with preserved retraction reason and history. | **Yes** | No |
- **Normative Derived-Projection & Enum Serialization Mapping (`core-entities.md` §7):** `Relation.lifecycle_state` in `02-domain-model/core-entities.md` §7 is a **read-only derived projection** computed deterministically from the authoritative `RelationRevision` + `RelationRevisionDisposition` head state (never independently mutated). Its 4-value baseline storage/wire enum maps 1:1 with the PascalCase canonical lifecycle states below; per Issue `#1163` Owner Decision (2026-11-25), `Rejected` is normatively bounded as a disposition-level terminal state inside `RelationRevisionDisposition` exclusively for declined pre-activation `Proposed` candidates and MUST NOT be emitted as `Relation.lifecycle_state` in `read_current` or to consumers constrained to `core-entities.md` §7's 4-value baseline enum (any future table update to `core-entities.md` §7 is deferred to a separate coordinated schema-reconciliation work item outside this contract's scope):
  | Canonical State (PascalCase) | `core-entities.md` §7 Storage / Wire Enum (lowercase) | Projection Scope |
  |---|---|---|
  | `Proposed` | `proposed` | Derived `Relation.lifecycle_state` |
  | `Active` | `active` | Derived `Relation.lifecycle_state` (sole `read_current` state) |
  | `Superseded` | `superseded` | Derived `Relation.lifecycle_state` |
  | `Retracted` | `retracted` | Derived `Relation.lifecycle_state` |
- **Relation-Level Deterministic Aggregate Projection Rule (Authoritative Lineage Head, Closed over `core-entities.md` §7 4-Value Enum):** `Relation.lifecycle_state` MUST be computed deterministically from verifiable revision lineage and the **latest authoritative lineage head revision's** terminal disposition (NEVER by naively scanning whether any historical `Superseded` revision exists, and NEVER projecting never-`Active` all-`Rejected` candidates to `retracted` so that `Retracted` strictly preserves its invariant of formerly-`Active` withdrawal):
  1. If a current `Active` revision exists -> `Relation.lifecycle_state = active` (`current_head_revision_ref` points to the sole `Active` revision);
  2. Else if any undecided `Proposed` revision exists (including multiple concurrent `Proposed` candidates or candidates with no historical authoritative head) -> `Relation.lifecycle_state = proposed` (`current_head_revision_ref = null`);
  3. Else if verifiable historical authoritative lineage exists, project strictly from the **latest authoritative lineage head revision's** terminal disposition: if that latest authoritative lineage head revision terminated in `Retracted` (e.g., `Active(R1) -> Superseded(R1 by R2) -> Active(R2) -> Retracted(R2)`) -> `Relation.lifecycle_state = retracted` (`current_head_revision_ref = null`); if that latest authoritative lineage head revision terminated in `Superseded` (e.g., cross-entity Merge/Split or replacement without a same-`relation_id` successor) -> `Relation.lifecycle_state = superseded` (`current_head_revision_ref = null`);
  4. Else (no historical `Active` / authoritative head ever existed and all candidate revisions entered `Rejected` with no undecided `Proposed`) -> **do NOT materialize** a `Relation.lifecycle_state` aggregate projection record (the candidate set exits active/materialized Relation views, retains revision-level read-only `Rejected` audit history inside `RelationRevisionDisposition`, MUST NOT emit `retracted`, and does not expand `core-entities.md` §7's 4-value baseline enum).
- **Allowed transitions (exhaustive, per `#1163` Owner Decision):** (1) `(none) -> Proposed` (initial candidate revision creation); (2) `Proposed -> Active`; (3) `Proposed -> Rejected`; (4) `Active -> Superseded`; (5) `Active -> Retracted`.
- **Forbidden transitions (MUST fail closed):** Direct `(none) -> Active` bypass (`INVALID_LIFECYCLE_TRANSITION`; every revision — including initial creation, same-identity `Supersede` successor `R_next`, endpoint merge/split replacement `Relation` initial revisions, and `#1173` reinstatement `R_reinstated` — MUST enter `Proposed` and pass `Proposed -> Active` with all Section 3 guards before `current_head_revision_ref` may reference it); any terminal-state exit (`Superseded -> *`, `Retracted -> *`, `Rejected -> *`); direct reinstatement (`Retracted -> Active`, which MUST follow Section 4 per `#1173`); and reverse/skip transitions (`Active -> Proposed`, `Active -> Rejected`, `Proposed -> Superseded`, `Proposed -> Retracted`).

## 3. Mandatory Transition Guards
Every lifecycle transition MUST be evaluated atomically at Owner D's write serialization point against the five normative guards below, according to the explicit transition-applicability matrix:
1. **Non-empty `reason` (universal — all 5 transitions):** Structured, non-empty `transition_reason` is mandatory; missing/empty reason is treated as unauthorized silent deletion and MUST be rejected (`MISSING_TRANSITION_REASON`).
2. **Authenticated `actor` (universal — all 5 transitions):** A verifiable `ActorRef` identifying the initiating principal MUST be present (`MISSING_TRANSITION_ACTOR`).
3. **Transition `authority` (universal — all 5 transitions):** The actor MUST hold explicit authority for the specific transition kind (`INSUFFICIENT_TRANSITION_AUTHORITY`).
4. **Owner I `Scope`/`Permission` check (universal — all 5 transitions):** Owner I authorization MUST be verified against canonical `ScopeRef`s and target operation at the write serialization point (never cached from an earlier read) (`AUTHORIZATION_SCOPE_DENIED`).
5. **Guard `evidence` (scoped by transition class):** Every transition asserting or withdrawing authoritative facts (`Proposed -> Active`, `Active -> Superseded`, `Active -> Retracted`, including governed reinstatement `R_reinstated` activation) MUST attach provenance/evidence per `02-domain-model/relationships-and-provenance.md` (`MISSING_TRANSITION_EVIDENCE`); no path may bypass `Proposed -> Active` to enter `Active` without evidence. For `(none) -> Proposed` (initial candidate staging), `evidence_refs` MAY be attached at proposal time or deferred until `Proposed -> Active` (activation remains strictly blocked until Guard 5 is satisfied) and the proposal creation record MUST preserve the audit metadata from Guards 1–4. For `Proposed -> Rejected` (declining an unactivated candidate), formal fact-assertion `evidence_refs` is OPTIONAL (not required when declining an unverified or unsupported candidate), while Guards 1–4 (`transition_reason`, `actor`, `authority`, and Owner I `Scope`/`Permission`) remain mandatory and any attached rejection evidence/audit metadata is preserved immutably in the terminal `Rejected` disposition.

| Transition | Guards 1–4 (`reason`, `actor`, `authority`, Owner I `Scope`/`Permission`) | Guard 5 (`evidence`) & Audit Requirement |
|---|---|---|
| `(none) -> Proposed` | **REQUIRED** (fail-closed) | **OPTIONAL / DEFERRED** at staging; candidate creation audit record persisted; activation to `Active` remains blocked until Guard 5 passes. |
| `Proposed -> Rejected` | **REQUIRED** (fail-closed) | **OPTIONAL**; structured `transition_reason` + terminal `Rejected` audit disposition mandatory; any attached evidence preserved immutably. |
| `Proposed -> Active` (incl. `R_reinstated`) | **REQUIRED** (fail-closed) | **REQUIRED** (`MISSING_TRANSITION_EVIDENCE` if missing/empty). |
| `Active -> Superseded` | **REQUIRED** (fail-closed) | **REQUIRED** (`MISSING_TRANSITION_EVIDENCE` if missing/empty). |
| `Active -> Retracted` | **REQUIRED** (fail-closed) | **REQUIRED** (`MISSING_TRANSITION_EVIDENCE` if missing/empty). |

## 4. Supersession, Retraction, and Reinstatement Semantics
- **Supersession (`Active -> Superseded`, single atomic write transaction):**
  - **Same-Identity In-Place Revision Evolution:** When endpoints and `relation_type` remain compatible per `#1106`/`#1110`, supersession MUST execute within **one atomic CAS write transaction** at Owner D's write serialization point in strict logical order: (1) create a single new immutable successor `R_next` in initial state `Proposed` (`(none) -> Proposed`) with `R_next.relation_id == R_prev.relation_id` (`SUPERSESSION_IDENTITY_MISMATCH`), `parent_revision_ref == R_prev.relation_revision_id`, strictly monotonic `R_next.revision == max(all_prior_revisions) + 1` across all prior revisions of the same `relation_id` (including previously `Rejected` `Proposed` revisions; never `R_prev.revision + 1`), and valid `successor_revision_ref` (`SUPERSESSION_MISSING_SUCCESSOR`); (2) evaluate and satisfy **all five Section 3 guards** (`reason`, `actor`, `authority`, Owner I `Scope`/`Permission`, and `evidence`); (3) activate `R_next` via `Proposed -> Active` (appending its `Proposed -> Active` `RelationRevisionDisposition`); (4) transition `R_prev` via `Active -> Superseded` (appending a terminal `Superseded` `RelationRevisionDisposition` for `R_prev` with forward link to `R_next` without mutating or deleting `R_prev`'s immutable payload); and (5) atomically publish `current_head_revision_ref = R_next`. If any step or Section 3 guard fails, the entire CAS transaction MUST abort fail-closed: `current_head_revision_ref` MUST NEVER point to a `Proposed` revision and `R_next` MUST NEVER bypass `Proposed -> Active`. Attempting same-`relation_id` in-place supersession across incompatible endpoints or relation types MUST fail closed (`SUPERSESSION_INCOMPATIBLE_ENDPOINTS`).
  - **Endpoint Merge/Split & Cross-Relation Replacement (`relationships-and-provenance.md` §3):** When either endpoint of an `Active` Relation is merged or split (or replaced across incompatible endpoints), every affected `Active` Relation MUST transition uniformly to **`Superseded`** in one atomic CAS transaction (MUST NOT use `Retracted` for incompatible endpoints on merge/split), atomically clear the superseded Relation's `current_head_revision_ref` to `null`, and record explicit successor references to the **1-to-N** newly created replacement `Relation` record(s) and successor Entity endpoint(s) together with an unambiguous endpoint-to-successor mapping record (explicitly permitting **1-to-N** multiple successor `Relation`s on Endpoint Split). Within the same atomic CAS transaction, each newly created successor `Relation`'s initial revision (`revision == 1`, `parent_revision_ref == null`) MUST traverse `(none) -> Proposed`, satisfy **all five Section 3 guards**, activate via `Proposed -> Active`, and only then atomically publish that successor `Relation`'s own unique `current_head_revision_ref` (aborting the entire CAS transaction fail-closed if any successor fails Section 3 guards), preserving single-head uniqueness, zero `Proposed` head exposure, and consistent `Forget` dependency traversal across superseded and successor Relations.
- **Retraction (`Active -> Retracted`) & Reinstatement (`#1173`):** Retraction appends a terminal `Retracted` `RelationRevisionDisposition` for `R_prev` and atomically clears `current_head_revision_ref` to `null`; `R_prev` MUST remain immutable and historically resolvable with its original payload plus appended retraction timestamp, actor, authority, evidence, and reason; `Retracted -> Active` on `R_prev` is forbidden (`TERMINAL_STATE_EXIT_FORBIDDEN`). Re-establishing a retracted relationship MUST create a **new immutable revision** (`R_reinstated`) with `parent_revision_ref == R_prev.relation_revision_id` and strictly monotonic `revision == max(all_prior_revisions) + 1` across all prior revisions of the same `relation_id` (including previously `Rejected` `Proposed` revisions; never `R_prev.revision + 1`), progressing through governed `Proposed -> Active` with fresh evidence, reason, actor, and Owner I authorization to set `current_head_revision_ref = R_reinstated`, leaving `R_prev` and its `Retracted` disposition immutable.

## 5. Current-Versus-Historical Visibility Semantics
| Read API / Query Mode | Allowed States Returned | Normative Semantics |
|---|---|---|
| **`read_current` / current graph traversal** | **`Active` only** | MUST resolve strictly via explicit `current_head_revision_ref` (returning empty when `null`) and exclude `Proposed`, `Rejected`, `Superseded`, and `Retracted` revisions deterministically. |
| **Explicit historical read (`read_revision(relation_revision_id)`)** | Any committed state | MUST accept exact `relation_revision_id` and return **that exact immutable `RelationRevision`** (with `parent_revision_ref` and monotonic `revision`) together with its appended `RelationRevisionDisposition` — NEVER silently substituting `current_head_revision_ref`. |
| **As-of historical query (`read_as_of(relation_id, as_of_cursor)`)** | Exact revision at `as_of_cursor` | Deterministic point-in-time resolution of the exact `RelationRevisionRef` and effective disposition at `as_of_cursor` without mutating or hiding superseded/retracted audit history. |

## 6. Concurrency, Idempotency, Pinning, and Forget Interaction
1. **CAS Concurrency & Idempotency:** Transitions and head advances execute via expected-version CAS on `expected_head_revision_ref` (or `expected_revision_id`), monotonic `expected_revision`, and `expected_lifecycle_state` at Owner D's write serialization point; stale expectations or concurrent conflicts MUST fail closed (`CONCURRENT_TRANSITION_CONFLICT`), while retries with identical idempotency key and payload return the recorded outcome without duplicating revisions or dispositions.
2. **Exact Revision Pinning (`MemoryVersion`, `Evidence`, `Provenance`):** MUST pin exact immutable `RelationRevisionRef`s (per `#1159`, `#1120`), never bare `RelationRef` or mutable `current_head_revision_ref` (which is permitted only on a separate explicitly named current-head field for live reads); later supersession/retraction MUST NOT retroactively rewrite historical pins.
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
| `transition_without_actor_rejected` | Attempt `Proposed -> Active`, `Active -> Superseded`, or `Active -> Retracted` with missing/unverifiable `actor_ref`. | Fail closed with `MISSING_TRANSITION_ACTOR`; revision state and `current_head_revision_ref` unchanged. |
| `transition_with_insufficient_authority_rejected` | Attempt lifecycle transition with authenticated `actor_ref` lacking authority (`authority_ref`) for the requested transition kind. | Fail closed with `INSUFFICIENT_TRANSITION_AUTHORITY`; revision state and disposition log unchanged. |
| `transition_denied_by_owner_i_scope_policy` | Attempt lifecycle transition where Owner I `Scope`/`Permission` authorization fails at Owner D's write serialization point (incl. stale cached read). | Fail closed with `AUTHORIZATION_SCOPE_DENIED`; revision state and `current_head_revision_ref` unchanged. |
| `transition_without_evidence_rejected` | Attempt `Proposed -> Active`, `Active -> Superseded`, `Active -> Retracted`, or `R_reinstated` activation with missing/empty `evidence_refs`. | Fail closed with `MISSING_TRANSITION_EVIDENCE`; no revision enters `Active`. |
| `supersession_without_successor_or_mismatched_endpoints_rejected` | Attempt `Active -> Superseded` with missing successor ref, mismatched `relation_id`, or incompatible endpoints. | Fail closed with `SUPERSESSION_MISSING_SUCCESSOR` / `SUPERSESSION_IDENTITY_MISMATCH` / `SUPERSESSION_INCOMPATIBLE_ENDPOINTS`. |
| `reinstatement_creates_new_revision_preserving_retracted_predecessor` | Reinstate retracted relationship per `#1173` via governed new revision after a prior `Rejected` `Proposed` revision. | New `Active` revision with `revision == max(all_prior_revisions) + 1` (no collision with `Rejected` revision) and lineage link; prior `Retracted` revision remains immutable and `Retracted`. |
| `relation_revision_rejects_stale_expected_head` | Attempt supersession/retraction or head advance with stale `expected_head_revision_ref` or stale monotonic `expected_revision`. | Fail closed with `CONCURRENT_TRANSITION_CONFLICT`; `current_head_revision_ref` and disposition log unchanged. |
| `direct_none_to_active_bypass_rejected` | Attempt `(none) -> Active` without entering `Proposed` and satisfying Section 3 guards including evidence. | Fail closed with `INVALID_LIFECYCLE_TRANSITION`; no revision enters `Active`. |
| `aggregate_projection_follows_latest_authoritative_lineage_head` | Execute `Active(R1) -> Superseded(R1->R2) -> Active(R2) -> Retracted(R2)`; also test a never-`Active` `relation_id` whose sole `Proposed` candidate(s) all transition to `Rejected`. | First case projects `Relation.lifecycle_state == retracted` (not `superseded`) with `current_head_revision_ref == null`; second case materializes no `Relation.lifecycle_state` projection (never `retracted`) while preserving revision-level `Rejected` audit records. |
| `guard_matrix_enforces_universal_guards_and_scoped_evidence` | Execute `(none) -> Proposed` and `Proposed -> Rejected` with valid Guards 1–4 and empty `evidence_refs`, then retry both with missing `transition_reason`/`actor`/`authority`/Owner I scope, and attempt `Proposed -> Active` without `evidence_refs`. | Valid Guards 1–4 with empty `evidence_refs` succeed for `(none) -> Proposed` and `Proposed -> Rejected` (with immutable audit disposition); any missing Guard 1–4 fails closed with its deterministic code; `Proposed -> Active` without `evidence_refs` fails closed with `MISSING_TRANSITION_EVIDENCE`. |
