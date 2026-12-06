---
document_metadata:
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative architecture convergence only; no implementation verification is claimed."
    usage_status: Active
    modification_status: New
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
  steward: "Architecture Governance"
---

# Context Version Contract Convergence

**Scope:** #1870, #961, #1120, #1121, #1142, #1143, #2621.

**Authority:** G owns ContextVersion, ContextEntryVersion and ChangeSet
semantics. I owns authorization decisions. D owns canonical revision
resolution and Forget currentness. Storage owns durable persistence.

**Relationship:** This document supplements
`context-versioning.md` and
`context-version-immutability-decision.md`.
For the invariants and historical coverage rows explicitly identified
below, this document is the controlling normative clarification.
It does not replace unrelated requirements in either source document.

## 1. Normative status vocabulary

The following status vocabulary applies to architecture coverage
statements governed by this convergence:

| Status | Meaning |
|---|---|
| SPEC-DEFINED | The normative requirement and its acceptance predicate are defined. Implementation status is not established by this status. |
| IMPL-VERIFIED | Implementation behavior has been independently verified against the stated predicate with reproducible evidence. This document assigns this status to no requirement. |
| SUPERSEDED | A historical statement has been replaced by an identified controlling requirement. The original evidence remains traceable. |

No architecture requirement may infer implementation completion from
document approval, issue closure, a type declaration, or a historical
test name.

## 2. Exact revision lineage

### 2.1 Required reference identity

Every committed ContextVersion and every ContextEntryVersion MUST
preserve the exact immutable source and evidence revisions from which
its content and meaning are derived.

A protected reference MUST identify, at minimum:

- authority/domain and reference kind;
- stable source object identity;
- exact immutable revision identity;
- applicable ContextEntry identity;
- dependency role (source or evidence);
- applicable ForgetFence identity where required.

The logical reference set MUST distinguish at least:

- ClaimRevisionRef;
- FactRevisionRef;
- MemoryVersionRef;
- DerivedArtifactRevisionRef.

An untyped opaque identifier, a mutable object identifier, a current-head
reference, or rendered text without its canonical revision dependency
is not an exact revision reference.

### 2.2 Entry lineage presence

Every committed ContextEntryVersion MUST contain at least one
well-formed source lineage reference.

Every supplied source_refs and evidence_refs member MUST identify an
exact immutable revision of its declared type.

The ContextVersion dependency closure MUST be reconstructible from
the committed entry set. An independent FactRevision MUST be included
even when it is not embedded in a MemoryVersion.

The following conditions are mandatory:

1. No committed entry has an empty source lineage.
2. No entry substitutes a current Claim or Fact head for a pinned revision.
3. No unresolved reference is silently accepted as a valid reference.
4. No source or evidence reference may be reinterpreted as another type.
5. Serialization, replay and delivery preserve the exact revision identity.

### 2.3 Authority boundary

**D owns resolution.** D is responsible for resolving canonical
revision references against the authoritative canonical state,
including applicable Forget and currentness requirements.

**G owns presence and shape.** G MUST require lineage presence, validate
the declared reference shape and type, preserve the dependency closure,
and reject missing or structurally inconsistent references.

G MUST NOT invent a canonical revision, resolve a mutable head as a
substitute for a pinned revision, or claim that structural validation
proves D's canonical currentness decision.

### 2.4 Rejection semantics

The following conditions MUST reject the proposed commit:

| Condition | Required disposition |
|---|---|
| Empty source lineage | MISSING_ENTRY_LINEAGE |
| Missing revision identity | MISSING_REVISION_ID |
| Untyped or malformed reference | INVALID_LINEAGE_REFERENCE |
| Unresolved canonical revision | SOURCE_REVISION_UNRESOLVED |
| Reference belongs to a different Context dependency binding | LINEAGE_BINDING_CONFLICT |
| Currentness or Forget decision unavailable | AUTHORITY_STATE_UNKNOWN |

Rejection MUST leave the committed ContextVersion, Context head and
durable idempotency outcome unchanged.

### 2.5 Governed unavailable disposition

The only permitted exception to an ordinary source-reference
requirement is an explicit, typed, governed unavailable disposition.

It MUST include an immutable authority decision reference, a reason,
the affected entry and the applicable scope of the exception.
The responsible authority MUST authorize that disposition.

It MUST NOT be used to disguise an unresolved existing revision,
an omitted source reference, an authorization failure or a failed
Forget check.

There is no caller-controlled bypass, implicit latest-reference
fallback or post-commit repair exception.

**Status: SPEC-DEFINED.** This section resolves #1120 and #1121.

## 3. I-07 — immutable committed version and complete entry lineage

I-07 is the combined decision invariant supplementing
`context-version-immutability-decision.md`.
It does not weaken CVI-01 through CVI-08.

### I-07.1 Committed-version immutability

A committed ContextVersion MUST be immutable in identity, sequence,
parent relationship, ordered entries, entry revisions, content,
source/evidence references, snapshot reference, snapshot digest and
commit attribution.

Any attempted in-place modification MUST be rejected as
CONTEXT_VERSION_IMMUTABLE.

### I-07.2 Mandatory entry lineage

Every entry included in a committed ContextVersion MUST satisfy
Sections 2.1 and 2.2, or the narrowly governed unavailable disposition
in Section 2.5.

Missing or malformed lineage MUST reject the entire proposed
ChangeSet. Partial acceptance of an otherwise invalid entry set
is prohibited.

### I-07.3 Successor-only correction

Corrections, replacements, removals, source-revision changes and
Forget invalidations MUST create a new authorized ChangeSet and
successor ContextVersion.

They MUST NOT rewrite an existing committed version or retroactively
replace its source references.

### I-07.4 Deterministic review predicate

I-07 PASS requires all of the following:

1. Every committed version is immutable.
2. Every committed entry has complete typed source lineage.
3. Every supplied evidence reference identifies an exact revision.
4. Every reference remains bound to its declared source identity.
5. Missing or unresolved mandatory evidence rejects the whole commit.
6. Any correction follows the successor-only path.

Failure of any predicate is I-07 FAIL.

The governed unavailable disposition is the sole narrowly scoped
lineage exception; it never authorizes mutation of an existing version.

**Status: SPEC-DEFINED.**

## 4. I authorization and actor binding

### 4.1 Authorization credential

Every committing ContextChangeSet MUST carry an I-issued authorization
decision reference or credential.

The authorization decision MUST be bound to:

- authenticated Principal/workload;
- authorized Actor;
- target Context ID;
- applicable Scope;
- permitted operation;
- normalized ChangeSet payload digest;
- current policy epoch.

A caller-supplied policy epoch or matching integer fields are not
authorization evidence.

### 4.2 Actor equality

The actor recorded in the prepared ChangeSet MUST equal the actor
recorded in the committed ContextVersion metadata:

`ChangeSet.actor_ref == VersionMetadata.actor_ref`

Any mismatch MUST reject the commit as ACTOR_ATTRIBUTION_MISMATCH.
The committed actor MUST NOT be silently replaced by another actor.

### 4.3 Ownership

Issuance and cryptographic verification of I authorization credentials,
including authoritative validity and revocation decisions, belong to
the I/D boundary.

G owns the required field shape, presence, binding consistency and
actor-equality rejection predicate. G MUST NOT claim that its shape
validation is a successful I signature verification.

Missing, malformed, stale or unverified authorization evidence MUST
not produce a committed ContextVersion.

**Status: SPEC-DEFINED.** This section resolves #1142.

## 5. Context-scoped idempotency

### 5.1 Key namespace

The logical ChangeSet idempotency key MUST include:

- authenticated Principal or authorized Actor identity;
- exact context_id;
- operation family;
- caller idempotency key;
- applicable retention window.

Context identity is mandatory. Principal plus caller key alone is
insufficient.

### 5.2 Replay predicate

An idempotency hit MUST validate:

1. stored context_id equals incoming context_id;
2. authenticated actor/principal binding matches;
3. operation family matches;
4. normalized payload digest matches;
5. the stored result identifies the original committed ChangeSet
   and its exact resulting ContextVersion.

Only when every predicate matches may the original result be replayed.

If the stored and incoming context_id differ, the request MUST return
IDEMPOTENCY_CONTEXT_CONFLICT. It MUST NOT return the other Context's
version or entries as a successful replay.

Same Context and same identity/digest is idempotent.
Same Context and different digest is IDEMPOTENCY_KEY_REUSE.
Different Context is always a conflict, never a replay.

### 5.3 Persistence boundary

Storage owns durable idempotency-ledger persistence, transactionality,
crash recovery and uniqueness enforcement.

G defines the logical key structure, replay predicates and conflict
semantics only. An in-memory map or successful process-local retry
does not establish durable idempotency.

**Status: SPEC-DEFINED.** This section resolves #1143.

## 6. #961 — selection, byte budget and coverage authority

### 6.1 Distinct concerns

The following are separate normative concerns:

1. Candidate eligibility and authority admission.
2. Candidate ranking and selection.
3. Entry-count budget.
4. Rendered-byte budget.
5. Selection omission reporting.
6. Sufficiency and coverage reporting.

Passing one concern MUST NOT be interpreted as passing another.

### 6.2 Admission before ranking

Candidates MUST have the required authorization, Scope, Forget,
temporal-validity, environment and evidence decisions before they
can be treated as eligible for ranking.

The owning authority supplies its decision. G validates required
decision presence, binding and admissibility; G does not acquire
I's authorization or D's Forget authority by performing selection.

Unknown or missing mandatory admission evidence MUST NOT be treated
as approval.

### 6.3 Selection and omission

Selection MUST produce both:

- the ordered selected candidate set;
- a deterministic omission set with a reason for each omitted candidate.

Silently discarding candidates is prohibited.
An omission record MUST distinguish at least hard-constraint rejection,
entry-budget exclusion, byte-budget exclusion and zero marginal gain.

### 6.4 Byte-budget semantics

The rendered-byte limit is an independent hard constraint on the
selected result.

Selection MUST account for both entry-count and rendered-byte limits.
A result that fits the entry count but exceeds the byte limit is not
a valid selected result.

The specification does not assert that the existing implementation
performs this combined selection. It defines the required outcome.

### 6.5 Coverage authority

The coverage matrix is an informative evidence index, not an
implementation authority and not a substitute for executable evidence.

Only independently reproducible implementation evidence may justify
IMPL-VERIFIED. This convergence assigns SPEC-DEFINED only.

### 6.6 Historical supersession ledger

The following source rows are superseded as implementation-status
claims. Their original text and historical evidence remain preserved:

| Historical source | Status | Controlling replacement |
|---|---|---|
| `context-implementation-coverage.md:91` — budget implementation claim | SUPERSEDED | Sections 6.1 and 6.4: byte accounting and byte-constrained selection are distinct predicates; implementation is unverified. |
| `context-implementation-coverage.md:94` — `select_candidates` / `selector.rs` hard-constraint implementation claim | SUPERSEDED | Sections 6.2 and 6.3: authority admission, selection and omission reporting are separate requirements; deleted symbols are not implementation evidence. |

The historical row references MUST remain traceable. No replacement
claim may cite deleted functions or tests as current evidence.

The status of a normative requirement is SPEC-DEFINED even when its
implementation has not been verified.

**Status: SPEC-DEFINED.** This section resolves #961.

## 7. Conformance and non-claims

The following are required architecture conformance predicates:

- exact revision references survive Context commit and replay;
- every committed entry has mandatory source lineage;
- committed ContextVersion data cannot be mutated;
- I authorization evidence is required and actor attribution matches;
- idempotency replay is confined to the exact Context identity;
- byte and entry budgets are independently enforced by the selection
  contract;
- selection omissions are explicit and auditable.

This document does not claim:

- that Rust implementation or tests satisfy these predicates;
- that I credential issuance or signature verification is delivered;
- that D canonical revision resolution or Forget currentness is delivered;
- that Storage durable ledger persistence or atomic recovery is delivered;
- that any production Context or Adapter activation is authorized.

The implementation evidence status remains Unverified.

## 8. Issue closure mapping

| Issue | Normative closure in this document |
|---|---|
| #961 | Sections 6.1–6.6; explicit separation of selection, budgets, omissions and coverage authority |
| #1120 | Sections 2.1–2.4; exact ClaimRevision/FactRevision lineage and D/G boundary |
| #1121 | Sections 2.2, 2.4, 2.5 and 3; mandatory entry source lineage |
| #1142 | Section 4; I-issued authorization evidence and actor equality |
| #1143 | Section 5; Context-scoped idempotency and cross-Context conflict |

#1870 remains an umbrella tracking issue; this document does not
claim closure of its other consolidated children.
