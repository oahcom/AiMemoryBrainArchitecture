# Memory Versioning and Historical Semantics

- Document ID: D-VERSIONING-001
- Version: 1.0
- Source branch: session-d-memory-brain-2026-11-16
- Source revision: DEREFERENCED — historical source blob `af747f339d03bdd4684b6ed60fca05957dc8e1fb` retained; original normative source path is absent from the current main tree.
- Source branch head audited: 6b654d5cffaeb71b01f2b0750daa0abc14eb64b3
- Source: DEREFERENCED — original normative path `03-memory-brain/memory-versioning.md` is absent from the current main tree; alternative: [surviving Chinese counterpart](../../zh-CN/03-memory-brain/memory-versioning.md) (reading translation only, not a normative replacement).
- Chinese counterpart: [Memory Versioning 与历史语义](../../zh-CN/03-memory-brain/memory-versioning.md)
- Status: Claim identity and immutable ClaimRevision semantics DECIDED FOR CONVERGENCE (Option A); concrete Schema representation and exact transaction/time representation CANDIDATE/OPEN
- Related: INT-P0-01/03, INT-P1-01/02/06; DM-002/003/006/008/009/013

## 1. Purpose

Define how canonical Memory, Claim, Entity and Relation changes are represented without destructive overwrite; provide deterministic historical queries, concurrency control, idempotency, reconciliation and Forget-aware history semantics.

## 2. Scope and ownership

Covers MemoryVersion, candidate ClaimRevision, EntityVersion, RelationRevision, LifecycleEvent sequence, canonical commit receipts, time semantics, historical reference resolution and migration records. ContextVersion and ChangeSet are G-owned.

D defines immutable revision semantics and parentage; Canonical Store persists revisions and commit records; Lifecycle Manager owns lifecycle events; B owns domain/epistemic/time semantics; I owns authorization and Forget policy.

## 3. Responsibilities and non-responsibilities

Responsibilities: immutable revision identity/parent relationships; CAS and stale-write behavior; separate valid-time and record/transaction-time history; exact historical/as-of reads; idempotent retries and explicit conflicts; preserve Entity merge/split and Relation migration history; coordinate version/dependency enumeration with Forget.

Not responsible for ContextVersion state, delivery/Applied, Event ingestion sequence, BMCP version negotiation, global permission policy, storage engine choice or physical erasure.

## 4. Domain objects

- **MemoryVersion:** immutable snapshot for one Memory; per-Memory monotonic sequence, parent version, canonical commit sequence, digest, actor, reason, schema version, recorded time, references and content snapshot.
- **ClaimRevision (identity/revision semantics: DECIDED FOR CONVERGENCE — Option A; concrete Schema representation: CANDIDATE):** immutable revision semantics for a stable Claim identity; the listed fields are a candidate representation only: revision ID, claim ID, sequence, parent revision, proposition, epistemic status, valid time, source/Evidence refs, Provenance refs, ScopeRefs, actor, recorded time, method and digest. Fact-specific modeling and Fact approval remain OPEN.
- **EntityVersion:** immutable attribute/alias profile revision for stable Entity ID.
- **RelationRevision:** immutable predicate/endpoints/validity/evidence/lifecycle revision for stable Relation ID.
- **LifecycleEvent:** authoritative append-only transition with per-aggregate sequence; current state is a fold/projection.
- **CanonicalCommitReceipt:** idempotency key, request digest, expected base, committed version, commit sequence, outcome and timestamp.
- **MigrationRecord:** explicit old/new typed refs, operation kind, mapping/partition, actor, evidence, scope, sequence and reason.

## 5. Data model and time semantics

All revisions are immutable, opaque-ID-addressed, schema-versioned and scope-bound. Each revision has one parent except genesis. A branch/fork is never silently merged: canonical aggregate head advances with CAS; competing revisions become rejected proposals or explicit reconciliation candidates.

Time axes:
- Event Time: when represented occurrence happened.
- Recorded At: when Brain accepted/recorded it.
- Valid Time: interval during which proposition/relation is asserted to hold.
- Commit/Transaction Time: when canonical version became authoritative.

Candidate TimeValue fields: lower_bound, upper_bound, precision, timezone, certainty, original_phrase, source_ref. TimeInterval includes start/end TimeValue, half-open boundary convention and explicit unknown/unbounded markers. Unknown is not infinity; missing does not mean timeless.

Historical query: “valid at T” filters Valid Time; “known by T2” filters canonical transaction/record time. Results identify exact revision/version and whether current, superseded, retracted, archived or unavailable due to Forget.

## 6. Claim identity alternatives (INT-P1-02)

| Dimension | Option A: stable Claim ID + immutable ClaimRevision | Option B: new Claim ID per correction/successor |
|---|---|---|
| Identity | Proposition thread persists; revision identifies exact assertion | Each assertion/correction is a new identity linked by successor |
| Evidence | Links to exact revision; shared evidence linked explicitly | Naturally binds to Claim but repeated links proliferate |
| Lifecycle | Epistemic status revisions append; retraction is revision/event | Old Claim retracts and successor/new Claim is created |
| Versioning | MemoryVersion pins ClaimRevision IDs | MemoryVersion pins Claim IDs; correction causes identity churn |
| Conflict | ConflictSet references exact revisions | ConflictSet references separate Claim identities |
| Query | “Claim as known then” selects revision | Easier immutable assertion query; harder grouping of evolving proposition |
| Permissions | Scope on Claim identity and every revision | Scope evaluated per new Claim; successor links separately authorized |
| Storage | Revision table + identity index | More identities and successor graph |

**DECIDED FOR CONVERGENCE — Option A:** Stable Claim identity plus immutable ClaimRevision. It provides durable referential identity while keeping each historical assertion immutable. Correction creates a new revision and explicit correction/supersession relation; retraction creates a new epistemic revision/event and does not erase prior assertions. Option B remains documented as an alternative identity model, not the selected convergence direction. If ADR approves independent Fact object, FactRecord gets its own immutable revision stream linked to exact ClaimRevision(s).

This decision establishes identity semantics only. It does not approve Claim/Fact Schema, DDL, public API, or Wire Contract.

## 7. State machine

Revision: Draft → Validated → Committed. Committed revisions are immutable; successor points to prior committed revision. Retraction is a new revision/status event, not mutation of prior revision. Lifecycle remains separate and is owned by Lifecycle Manager.

Entity/Relation versions use the same append-only parent/CAS pattern. Merge/split creates migration records and never rewrites old refs. ContextVersion/ChangeSet are G-owned and pin MemoryVersion IDs.

## 8. Operations and concurrency

Operations: ReadHead; ReadRevision; ReadAsOf(valid_at, known_by); CommitRevision(expected_parent); RetractClaim(expected_revision); SupersedeRelation; MergeEntity; SplitEntity; ReconcileConflict; ResolveHistoricalRef; EnumerateVersionDependenciesForForget.

Concurrent update:
1. Read head revision/version.
2. Submit mutation with expected parent and idempotency key.
3. Brain validates schema, scope, permission result, references and evidence.
4. CAS advances head once.
5. Loser receives STALE_VERSION with current visible head ref if authorized.
6. Caller rereads and submits a reconciled operation; no automatic last-write-wins.

Idempotency key is scoped by ActorRef + operation + resource + relevant ScopeRef; request digest binds canonical payload. Same key/same digest returns original receipt; same key/different digest conflicts. Receipt retention must coordinate with Forget and must not retain forgotten content.

## 9. Invariants

- No committed revision is updated in place.
- Every revision has stable identity and parent lineage.
- One authoritative head per aggregate; concurrent forks require explicit reconciliation.
- Historical query returns exact revision identity and time basis.
- Event, valid, recorded and transaction time are not conflated.
- Correction does not silently rewrite past validity or epistemic status.
- Merge/split and relation migration preserve historical refs.
- Context references pin exact MemoryVersion, not moving current pointer.
- Forget can make content unavailable without falsifying historical sequence metadata.

## 10. Interfaces

E submits candidate revision with expected base, source Event/Evidence refs, Provenance, actor/scope/time and idempotency. Brain returns accepted canonical revision/MemoryVersion refs or structured conflict/defer. F reads exact revision/as-of state and surfaces stale/partial projections. G stores Memory ID + MemoryVersion ID in Context Entry and independently versions Context/ChangeSet (INT-P1-01). H serializes opaque version refs. I authorizes revisions/Forget and defines which historical metadata may survive. Cross-module operations carry schema version, ActorRef, ScopeRefs, correlation/causation and idempotency as applicable.

## 11. Errors

STALE_VERSION; REVISION_PARENT_MISMATCH; IDEMPOTENCY_CONFLICT; INVALID_TIME_INTERVAL; TIME_PRECISION_LOSS; SCOPE_MISMATCH; PERMISSION_DENIED; REVISION_NOT_FOUND_OR_NOT_VISIBLE; HISTORY_UNAVAILABLE_DUE_TO_FORGET; MIGRATION_MAPPING_INCOMPLETE; SCHEMA_VERSION_UNSUPPORTED.

## 12. Consistency

Aggregate head update and immutable revision append commit atomically with receipt and outbox. Historical reads use committed transaction sequence, not projection arrival order. LifecycleEvent sequence is unique per Memory aggregate and deterministically folded. Projection rebuild records watermark/schema compatibility. Entity/Relation migration and successor refs commit with canonical version and outbox intent.

## End-to-End Claim/Fact Protected Publication Protocol

### 1. Logical transaction boundary

The end-to-end protocol MUST preserve one auditable logical order across:

- Authorization and Scope resolution.
- Serialized and recoverable Forget Fence evaluation and Producer Admission.
- Durable registration of the complete direct and transitive dependency set under the protected Admission boundary.
- Private immutable E staging without public visibility.
- D canonical ClaimRevision/FactRevision commit, including exact parent links, authorization evidence and required Provenance references.
- Atomic or recoverable association of committed revisions with dependency registration and publication intent.
- Idempotent and recoverable E publication.
- Storage visibility advancement after the required canonical records and dependency registration are confirmed.
- G ContextVersion commit using the same protected visibility boundary and exact canonical revision references.
- Logical operation completion only after all required visibility conditions are satisfied.

The protocol MUST NOT expose an intermediate state as a fully published state.

G ContextVersion commit and participant reconciliation MUST follow the applicable authoritative visibility outcome.

### 2. Required ordering

The required logical order is:

A. Resolve authorization and Scope.

B. Under one serialized and recoverable admission boundary, evaluate the current Forget Fence and perform Producer Admission.

C. Durably register the complete direct and transitive dependency set under the same protected Admission boundary.

D. Create private immutable E staging artifacts. Staging MUST NOT create public visibility.

E. Commit ClaimRevision and FactRevision, exact parent links, authorization evidence and required Provenance references within D's canonical commit boundary.

F. Atomically or recoverably associate the committed revisions with their dependency registration and publication intent.

G. Complete E publication through an idempotent, recoverable publication protocol.

H. Advance Storage visibility only after the required canonical records and dependency registration are confirmed.

I. Commit G ContextVersion using the same protected visibility boundary and exact canonical revision references.

J. Mark the logical operation complete only after all required visibility conditions are satisfied.

#### End-to-end transaction sequence diagram

The following diagram is an independent execution view of the
normative A-J ordering above. Arrows indicate required progression;
they do not imply independent transaction commits.

```
[1] Authorization / Scope
      |
      v
[2] D Fence
      |
      v
    Admission
      |
      v
[3] Dependency Registration
      |
      v
[4] E Staging (private, immutable)
      |
      v
[5] D Canonical Commit
      |
      v
[6] Association
    (canonical revisions + dependency receipt
     + publication intent)
      |
      v
[7] E Publication
      |
      v
[8] Storage Visibility
      |
      v
[9] G Context Commit
      |
      v
[10] Logical Completion
```

Fence-first branch (T17):

```
D Fence linearizes before Admission
      |
      +--> Admission MUST reject
      +--> Steps 3-10 MUST NOT execute
```

Participant-first branch (T18):

```
+------------------------------------------------------+
| Authoritative serialized Fence / Admission boundary  |
|                                                      |
| Producer Admission + exact Participant record       |
| persisted as ONE INDIVISIBLE operation               |
| (Participant persistence failure => Admission       |
|  MUST NOT report success)                            |
+------------------------------------------------------+
                    |
                    v
      Admission success becomes observable
                    |
                    v
      A later Fence MUST wait until that exact
      Participant record is durably visible to
      its Participant Barrier
```

Component responsibility boundaries:

- D Fence: authoritative Forget Fence ordering and linearization.
- Admission: serialized Producer Admission and atomic durable
  Participant recording.
- D Canonical Commit: immutable canonical revision commit,
  exact parent/reference binding and durable receipt.
- E Publication: idempotent publication of admitted,
  committed canonical objects.
- Storage Visibility: controlled advancement after all
  required canonical and dependency records are confirmed.
- G Context Commit: immutable ContextVersion commit using
  exact canonical revision references.

Recovery boundaries (normative failure matrix: §16.1):

- UNKNOWN: remain non-final; do not infer success.
- Crash: recover the original logical Operation identity.
- Lost ACK: resolve the original operation and receipt;
  do not create a second logical commit.
- Retry: reuse the original idempotency identity and
  reconcile the existing participant/publication state.

No recovery path may bypass the required ordering,
T17, T18 or the authoritative six-component failure matrix.


### 2.1 T17 — Fence-first

A Forget Fence that linearizes before Producer Admission MUST prevent admission and publication.

No staging, canonical commit, publication intent, or visibility transition may bypass that decision.

### 2.2 T18 — Participant-first

Once Producer Admission has successfully linearized, the exact admitted operation MUST be durably recorded as a participant.

Successful Producer Admission and durable recording of
the exact admitted participant MUST form one indivisible
operation under the authoritative serialized
Fence/Admission boundary.

A subsequent Forget Fence MUST NOT linearize or complete
its participant-barrier evaluation until the admitted
participant record is durably visible to that barrier.

A later Forget Fence MUST NOT silently skip, erase, or misclassify that admitted participant.

The operation MUST be reconciled under the serialized Fence/Admission ordering.

Its completion or suppression MUST follow the declared Forget policy and preserve the exact participant identity, dependency closure and auditable outcome.

#### Second-stage Admission race matrix

The following four timing cases are normative.
They distinguish Producer Admission races from
PublicationParticipant Admission races.

T17-P and T18-P refine the existing T17 and T18
scenarios respectively. They MUST preserve the
existing meanings of Fence before Admission and
Fence after Admission.

T17-PUB and T18-PUB describe the independent
PublicationParticipant Admission race. They MUST NOT
reinterpret or replace the first-stage scenarios.

| Scenario | D Fence ordering | Producer Admission and dependency closure | Canonical Revision visibility | Existing E Publication | PREPARED_HIDDEN tuple | PublicationParticipant disposition | Recovery and retry invariant |
|---|---|---|---|---|---|---|---|
| T17-P | Fence linearizes before Producer Admission | Producer Admission MUST reject; dependency registration MUST NOT authorize subsequent components | No new canonical commit; any pre-existing revision MUST remain non-public | No new publication | MUST NOT be created by the rejected operation | No Producer participant is admitted | Original rejection MUST be authoritative; retry MUST NOT create a new admission |
| T18-P | Producer Admission linearizes before Fence | Exact Producer participant MUST be durably recorded; complete dependency closure MUST be registered or remain explicitly incomplete and blocked | MAY be committed only under the original admitted operation; MUST remain non-public until independently authorized | MAY exist only under the original operation and MUST remain non-public until second-stage admission and visibility authorization | MAY be durably prepared and MUST remain hidden | First-stage participant MUST remain identifiable; subsequent disposition MUST be associated with that exact participant | Fence MUST account for the original participant; recovery MUST NOT substitute a new Operation identity or omit its dependencies |
| T17-PUB | Fence linearizes before PublicationParticipant Admission | Earlier Producer Admission and dependency registration MUST remain recorded and MUST NOT be erased or narrowed | Already committed revision MAY remain committed but MUST stay non-public | Existing E Publication MUST be withdrawn from public visibility or quarantined | MUST be cancelled or quarantined; MUST remain non-visible | PublicationParticipant Admission MUST reject; the first-stage Producer participant MUST receive an auditable suppression disposition covering the rejected publication | Recovery MUST preserve rejection and quarantine; no replay, retry, or alternate publication path may expose the tuple |
| T18-PUB | PublicationParticipant Admission linearizes before Fence | Original Producer participant and complete registered dependency closure MUST remain identifiable | Already committed revision MAY remain committed; visibility MUST follow the exact authorized terminal disposition | Existing E Publication MUST remain bound to the original publication identity; it MUST NOT independently become visible | MUST remain durably identifiable; MAY be retained hidden for authorized disposition or recovery | Successful PublicationParticipant MUST be included in the Fence barrier and receive an auditable completion or suppression disposition | Recovery MUST resolve the original publication identity and Fence disposition; no duplicate admission or visibility advancement is permitted |

**T17-P and T18-P correspondence**

- T17-P is the existing Fence before Admission (T17).
  The word Admission in that original scenario means
  Producer Admission. A Fence that linearizes first
  MUST reject Producer Admission.
- T18-P is the existing Fence after Admission (T18).
  The word Admission in that original scenario means
  Producer Admission. The Fence MUST observe the
  durable Producer participant record and MUST NOT
  omit that participant from its barrier.

**T17-PUB and T18-PUB correspondence**

- T17-PUB means Fence-first relative to the second
  admission. It does not undo the earlier successful
  Producer Admission, canonical commit, E Publication,
  or PREPARED_HIDDEN persistence. It prevents the
  subsequent PublicationParticipant Admission and
  visibility advancement.
- T18-PUB means PublicationParticipant Admission-first
  relative to the second Fence. The Fence MUST observe
  the exact admitted PublicationParticipant and MUST
  include it in its barrier.

The following anti-resurrection requirements apply
to all four scenarios:

1. Every PREPARED_HIDDEN tuple MUST bind to its exact
   publication identity, original Operation identity,
   Producer participant, registered dependency closure,
   and authoritative ForgetFence disposition.
2. A rejected PublicationParticipant Admission MUST
   produce an auditable suppression disposition linked
   to the original Producer participant. The absence
   of a second-stage admission MUST NOT erase or
   bypass the first-stage participant obligation.
3. Recovery MUST verify the authoritative admission,
   Fence, and suppression or completion records before
   any visibility advancement.
4. Retry MUST reuse the original Operation identity and
   publication identity. It MUST NOT create another
   participant or reinterpret a rejected admission
   as successful.
5. An alternate publication path MUST enforce the same
   ForgetFence and PublicationParticipant authorization
   boundary. It MUST NOT bypass the rejected or
   unresolved second-stage admission.
6. A tuple without a proven successful second-stage
   admission and authorized visibility outcome MUST
   remain non-visible. Missing, conflicting, or UNKNOWN
   evidence MUST fail closed.

UNKNOWN MUST remain non-final until the authoritative operation outcome is resolved.

Recovery MUST use the original operation identity and MUST reconcile Fence, Admission, dependency registration, canonical commit, E publication, Storage visibility and G ContextVersion state.

Recovery MUST NOT manufacture a successful terminal state from missing evidence.
### 3. Staging and dependency invariant

Staging is private and is not publication.

Dependency enumeration MUST precede durable dependency registration.

Dependency registration MUST be complete before the canonical publication can become eligible for visibility.

UNKNOWN or incomplete dependency state MUST remain private and MUST NOT be admitted as a fully prepared publication.

### 4. Canonical commit invariant

ClaimRevision and FactRevision are immutable canonical revisions.

D's canonical commit MUST bind:

- Exact revision identity and parent linkage.
- Aggregate head CAS update.
- Exact Claim/Fact cross-reference binding.
- Evidence and Provenance dependency references.
- Scope and temporal metadata.
- Validated I AuthorizationDecisionRef for Fact attestation.
- Required Forget dependency registration.
- CanonicalCommitCursor allocation.
- Durable commit receipt and recoverable outbox intent.

A revision MUST NOT be reported committed while required authorization evidence or dependency registration remains absent.

A lost acknowledgement MUST be resolved using the original idempotency identity and exact request digest. It MUST NOT create a second revision.

### 5. PREPARED_HIDDEN and Admission invariant

Producer Admission MUST linearize under the serialized and recoverable admission boundary before dependency registration and E staging.

The successful Admission result MUST NOT be reported
until the exact participant record is durably committed.

Failure to persist the participant record MUST cause
Admission to fail or remain non-successful.

A Forget Fence MUST wait for the authoritative
Fence/Admission boundary to establish whether an
admission has successfully committed. It MUST NOT
ignore an admitted operation whose participant
recording is incomplete or unresolved.

The exact admitted operation MUST be durably recorded as a participant.

A Forget Fence that linearizes before Producer Admission MUST prevent the affected operation from entering dependency registration, E staging, canonical commit or publication.

A later Forget Fence MUST account for every previously admitted participant under the authoritative Fence/Admission ordering. It MUST NOT silently skip or misclassify an admitted participant.

PREPARED_HIDDEN remains a durable but non-public publication state.

The prepared publication tuple MUST bind to the exact previously admitted operation and its dependency-registration evidence.

PREPARED_HIDDEN MUST NOT itself imply that Producer Admission has occurred.

Storage MUST NOT advance final visibility unless the exact admitted participant, dependency registration, prepared tuple and applicable Forget Fence conditions have been verified.

### 6. I Commit Authorization

I MUST authorize the exact operation and applicable publication tuple.

The authorization decision MUST be bound to its identity, validity, revocation state, Scope and applicable policy version.

Missing, ambiguous, expired, revoked or unverifiable authorization MUST prevent final visibility.

### 7. Storage Visibility

Storage final visibility MUST occur only after the preceding canonical commit, PREPARED_HIDDEN and Admission requirements have been satisfied.

The visibility transition MUST preserve the applicable per-BrainAuthorityRef serialization anchor.

No process-local transaction, asynchronous message, retry or independent participant success may substitute for the protected ordering.

### 8. G Context visibility

A ContextVersion referencing ClaimRevision, FactRevision or derived artifacts MUST bind exact immutable revision references and the applicable ForgetFenceCursor.

G MUST:

- Revalidate current I authorization.
- Revalidate the applicable D Forget Fence.
- Verify all referenced Claim/Fact revisions.
- Verify complete dependency-registration receipts.
- Verify the exact Storage visibility outcome where a published artifact is included.
- Commit the immutable ContextVersion through the protected visibility protocol.
- Publish only after authoritative commit resolution.

A previously committed ContextVersion does not grant perpetual access. Historical Context reads and replay MUST re-evaluate current authorization and Forget suppression.

### 9. UNKNOWN, lost acknowledgement and recovery

If a participant returns UNKNOWN or loses its acknowledgement:

- The operation MUST remain in a recoverable non-final state.
- Retry MUST use the same operation identity and idempotency scope.
- The participant MUST resolve the prior operation outcome before creating a second logical commit.
- No duplicate ClaimRevision, FactRevision, publication or ContextVersion may become visible.
- Completion MUST NOT be inferred from a timeout.

After a crash, recovery MUST inspect the authoritative operation record and reconcile:

- ForgetFence state.
- Dependency registration.
- Canonical Claim/Fact commit.
- PREPARED_HIDDEN publication tuple.
- PublicationParticipant Admission.
- I Commit Authorization.
- Storage visibility.
- D/E participant terminalization.
- G ContextVersion state.

Recovery MUST either complete the same logical operation or preserve it as incomplete/unknown.

Recovery MUST NOT manufacture a successful terminal state from missing evidence.

### 10. Storage boundary

The existing Storage L1 decision remains unchanged.

This protocol defines logical ordering, protected publication, and observable consistency requirements.

It does not select or approve a physical database, deployment topology, HA/PITR strategy, or Storage L4 design.

Storage L4 remains OPEN and NOT APPROVED.

## 13. Security / Scope

Each revision carries or inherits an explicitly resolved ownership/applicability ScopeRef under documented inheritance; it must not broaden scope. Authorization checks identity and exact revision. Evidence refs are independently authorized. Historical queries cannot bypass current policy or Forget suppression. Forgotten payload cannot be reconstructed from snapshots, logs, reversible side data, caches or Provenance excerpts.

## 14. Performance

Candidate optimization: immutable snapshots plus compact current projections and periodic derived snapshots. Bound historical scans, parent-chain depth, relation migration fan-out and conflict windows. Benchmark snapshot frequency, write amplification, temporal-index selectivity, CAS contention and historical-read latency. Compaction preserves required lineage/retention.

## 15. Observability

Record aggregate ID, version/revision ID, parent ID, commit sequence, actor/scope IDs, request digest, idempotency outcome, CAS conflicts, schema version, transaction/recorded/valid times and projection watermark. Metrics: history depth, conflict rate, stale-write rate, reconciliation latency and historical-query partial rate.

## 16. Failure scenarios

- Concurrent updates: one CAS wins; loser reconciles.
- Duplicate retry after lost response: return original receipt.
- Same idempotency key with altered payload: reject.
- Projection lag: exact canonical read remains available or explicit degraded result.
- Unknown schema: fail safely; never silently reinterpret fields.
- Merge/split projection failure: replay migration records.
- Forget removes payload: retain only I-approved non-reconstructive audit state; historical content read returns unavailable.
- Clock skew: preserve source time/precision and separate commit time; do not order solely by client timestamp.

### 16.1 Protected publication and Forget barrier failure matrix

The following matrix is normative for the logical
Claim/Fact publication operation.

The seven logical components are defined as follows:

1. D Fence
2. Producer Admission
3. D Canonical Commit
4. E Publication
5. PublicationParticipant Admission
6. Storage Visibility
7. G Context Commit

The two Admission stages MUST remain distinct and MUST NOT be
treated as aliases or interchangeable operations.

The normative execution order is:

1. D Fence establishes the authoritative ordering boundary.
2. Producer Admission durably records the exact admitted
   Producer participant.
3. The complete direct and transitive dependency set is
   durably registered.
4. D Canonical Commit commits the exact canonical revision
   and required canonical references.
5. E Publication produces the exact publication artifact.
6. Storage Visibility first durably persists the exact
   publication tuple as PREPARED_HIDDEN.
7. PublicationParticipant Admission evaluates the exact
   committed publication identity against the current
   ForgetFence.
8. Storage Visibility performs only the authorized
   subsequent visibility processing.
9. G Context Commit commits or recovers the exact
   authorized ContextVersion.

PREPARED_HIDDEN is the mandatory entry state of the
Storage Visibility component. Its durable persistence
MUST precede PublicationParticipant Admission, while
visibility advancement MUST follow successful
PublicationParticipant Admission.

Under Phase 1 `SQLiteDurabilityProfile-V1` (single `brain.sqlite`
coordinated by one `SqliteUnitOfWork`), `PREPARED_HIDDEN` persistence,
`PublicationParticipant Admission`, and authorized visibility advancement
MUST execute as **short physical transactions** backed by durable
Intent/Lease state-machine rows (with monotonic fencing tokens) and
asynchronous idempotent reconciliation. Holding a SQLite WAL physical
write lock across coordinator or network waits is strictly PROHIBITED;
COC, multi-partition distributed 2PC, and multi-replica synchronization
are deferred to **Phase 2**.

Successful Producer Admission and durable recording of
the exact admitted Producer participant MUST form one
indivisible operation under the authoritative serialized
Fence/Admission boundary.

Successful PublicationParticipant Admission MUST bind
to the exact committed publication identity and the
dependency closure registered by the original Producer.
It MUST NOT create, replace, narrow, or independently
redefine that dependency closure.

Successful PublicationParticipant Admission and durable recording
of the exact admitted PublicationParticipant identity, its
corresponding StorageVisibilityParticipantRef, and the exact
publication tuple identity bound to the committed publication
identity MUST form one indivisible operation under the
authoritative serialized Fence/Admission boundary. The exact
committed publication identity and all corresponding
PublicationParticipant bindings MUST be durably recorded as
part of that operation. A state in which second-stage
PublicationParticipant Admission has successfully occurred
but its corresponding complete, durable participant record
has not yet been established MUST NOT exist. A Forget Fence
MUST NOT observe successful second-stage Admission without
simultaneously observing the complete, durable participant
record corresponding to that exact Admission.

A subsequent Forget Fence MUST NOT linearize or complete
its participant-barrier evaluation until every successful
Producer Admission has its exact participant record
durably visible.

PublicationParticipant Admission MUST independently
serialize against the authoritative ForgetFence ordering
boundary. Successful Producer Admission MUST NOT be
interpreted as successful PublicationParticipant Admission.

#### Forget terminal-state × component disposition

This matrix is an implementation-conformance gate.
It defines the mandatory disposition of every logical
component for each Forget terminal state.

The four terminal states are mutually exclusive and
collectively exhaustive. Exactly one terminal state
MUST be declared for a terminal Forget operation.

| Forget terminal state | D Fence | Producer Admission | D Canonical Commit | E Publication | PublicationParticipant Admission | Storage Visibility | G Context Commit |
|---|---|---|---|---|---|---|---|
| Completed | MUST complete | MUST complete | MUST complete | MUST complete | MUST complete | MUST complete | MUST complete |
| CompletedWithPolicyException | MUST complete | MUST complete or have an auditable suppression disposition | MUST complete or remain committed but MUST stay non-public | MUST complete or remain non-public | MUST complete or have an auditable suppression disposition | MUST complete or remain non-visible under an approved residual exception | MAY commit only after all publication prerequisites and exception evidence are complete |
| Failed | MUST complete or preserve its authoritative outcome | MUST have an auditable completion or suppression disposition | MAY remain committed but MUST stay non-public | MAY remain published but MUST be withdrawn or quarantined from public visibility | MUST NOT be newly admitted after the terminating Fence; existing admission MUST have an auditable disposition | MUST remain non-visible or be cancelled or quarantined | MUST NOT commit |
| Cancelled | MUST complete or preserve its authoritative outcome | MUST have an auditable completion or suppression disposition | MAY remain committed but MUST stay non-public | MAY remain published but MUST be withdrawn or quarantined from public visibility | MUST NOT be newly admitted after the terminating Fence; existing admission MUST have an auditable disposition | MUST remain non-visible or be cancelled or quarantined | MUST NOT commit |

The following rules are normative for interpreting
the matrix.

**1. Completed**

- The last permitted visible component is G Context Commit.
- The exact canonical revision MUST remain consistent
  with the completed Forget outcome.
- Every E Artifact MUST have its authorized terminal
  publication disposition.
- Every PREPARED_HIDDEN tuple MUST have completed
  its authorized visibility processing.
- Every admitted participant and every registered
  dependency MUST have an auditable completion or
  suppression disposition.
- Audit evidence MUST establish the exact Forget
  operation identity, ForgetFence outcome, complete
  dependency closure, both Admission outcomes,
  canonical commit receipt, publication identity,
  Storage Visibility outcome, and ContextVersion.
- No unresolved UNKNOWN is permitted.

**2. CompletedWithPolicyException**

- The last permitted visible component is G Context Commit,
  subject to the restrictions in this section.
- The canonical revision MAY remain committed only if
  its public visibility is consistent with the approved
  Forget outcome. An unauthorized canonical revision
  MUST remain non-public.
- An existing E Artifact MAY remain durably stored only
  if it is withdrawn from public visibility or remains
  quarantined.
- A PREPARED_HIDDEN tuple MUST remain non-visible unless
  its exact visibility advancement is independently
  authorized.
- G Context Commit MAY occur only when every prerequisite
  for that exact ContextVersion is satisfied. A policy
  exception MUST NOT authorize an otherwise forbidden
  visibility advancement.
- The exception MUST identify each affected component,
  each residual target, the approved residual state,
  the approving authority, and the applicable evidence.
- The approving I governance authority MUST explicitly
  authorize the residual exception before terminal
  declaration.
- Audit evidence MUST include all Completed evidence
  applicable to completed components and the explicit
  approval and residual inventory.
- No unresolved UNKNOWN is permitted. An UNKNOWN target
  MUST NOT be represented as an approved residual without
  an authoritative resolved disposition.

**3. Failed**

- The last permitted externally visible component is
  the authoritative D Fence and operation-state record.
  Previously committed canonical state MUST NOT thereby
  become publicly visible.
- An already committed Canonical Revision MAY remain
  durably committed, but MUST stay non-public.
- An already published E Artifact MUST be withdrawn
  from public visibility or quarantined. Publication
  MUST NOT be replayed as a successful visible effect.
- Every PREPARED_HIDDEN tuple MUST be cancelled or
  quarantined and MUST remain non-visible.
- An existing PublicationParticipant MUST receive an
  auditable suppression or quarantine disposition.
  A participant that has not successfully passed
  PublicationParticipant Admission MUST NOT be treated
  as admitted.
- G Context Commit MUST NOT occur.
- Audit evidence MUST identify the failure, the exact
  last authoritative component outcome, all admitted
  participants, all registered dependencies, canonical
  receipts, existing publication identities, tuple
  dispositions, and suppression or quarantine evidence.
- No unresolved UNKNOWN is permitted. Failure to resolve
  an authoritative outcome MUST keep the operation
  non-terminal rather than silently converting it
  into Failed.

**4. Cancelled**

- The last permitted externally visible component is
  the authoritative D Fence and operation-state record.
  Previously committed canonical state MUST NOT thereby
  become publicly visible.
- An already committed Canonical Revision MAY remain
  durably committed, but MUST stay non-public.
- An already published E Artifact MUST be withdrawn
  from public visibility or quarantined.
- Every PREPARED_HIDDEN tuple MUST be cancelled or
  quarantined and MUST remain non-visible.
- Every previously admitted participant MUST receive
  an auditable cancellation or suppression disposition.
  A participant that has not successfully passed
  PublicationParticipant Admission MUST NOT be treated
  as admitted.
- G Context Commit MUST NOT occur.
- Cancellation MUST have an explicit authoritative
  cancellation outcome. An execution failure MUST NOT
  be relabelled Cancelled.
- Audit evidence MUST identify the cancellation authority,
  cancellation outcome, exact last authoritative component,
  all admitted participants, all registered dependencies,
  canonical receipts, publication identities, tuple
  dispositions, and cancellation or suppression evidence.
- No unresolved UNKNOWN is permitted. An unresolved
  cancellation outcome MUST NOT be declared Cancelled.

The following classification rules make the four
terminal states mutually exclusive:

- Completed MUST be declared only when every component
  and every registered dependency satisfies the complete
  terminal requirements without an approved residual
  exception.
- CompletedWithPolicyException MUST be declared only
  when an explicit I governance approval authorizes
  identified residual exceptions and all remaining
  terminal requirements are satisfied.
- Failed MUST be declared when an authoritative execution
  failure prevents successful completion and no
  authoritative cancellation outcome supersedes it.
- Cancelled MUST be declared only when an authoritative
  cancellation outcome exists and the operation is
  terminated under that outcome.

A terminal state MUST NOT be declared while any component
outcome, participant disposition, dependency disposition,
publication identity, or required evidence remains UNKNOWN.

| Scenario | D Fence | Producer Admission | D Canonical Commit | E Publication | Storage Visibility | G Context Commit | Forbidden partial-publication or duplicate-visible effect |
|---|---|---|---|---|---|---|---|
| Fence before Admission (T17) | Fence linearizes first | MUST reject admission | MUST NOT commit | MUST NOT publish | MUST NOT advance | MUST NOT commit | No canonical revision, artifact, serving reference or ContextVersion may become visible |
| Fence after Admission (T18) | Fence observes durable participant | Original admitted operation remains identifiable | Apply declared completion/suppression policy | Only authorized terminal outcome may publish | Only authorized terminal outcome may advance | Only exact authorized outcome may commit | Fence MUST NOT complete its barrier while omitting the admitted participant |
| Crash after Admission | Preserve durable Fence/Admission outcome | Recover original Operation identity and participant record | No inferred commit | No inferred publication | No inferred visibility | No inferred Context commit | No successful Admission without durable participant record; no duplicate participant |
| Crash after Canonical Commit | Preserve participant and Fence state | Resolve original Admission | Recover exact canonical receipt | Publication remains recoverable and idempotent | MUST NOT expose missing publication prerequisites | MUST NOT commit ahead of required visibility | No half-published canonical state; no duplicate revision or receipt |
| Lost ACK | Preserve authoritative operation state | Query original Operation identity | Return original commit receipt | Resolve original publication identity | Return original visibility outcome | Resolve original ContextVersion identity | ACK loss MUST NOT create a second logical operation or duplicate visible effect |
| Retry | Reuse original Operation identity and request digest | Return original admission outcome | Idempotent receipt lookup | Idempotent publication | Idempotent visibility resolution | Idempotent Context commit | No duplicate participant, publication, visibility transition or ContextVersion |
| Crash after Storage Visibility | Preserve exact participant and Fence disposition | Resolve original admission | Verify original canonical commit | Verify original publication | Recover exact committed visibility outcome | Commit or recover exact ContextVersion | No second visibility advancement or duplicate ContextVersion |

UNKNOWN MUST remain non-final until the authoritative
outcome is resolved.

Recovery MUST use the original Operation identity,
not a newly generated identity.

A Fence MUST record an auditable completion or
suppression disposition for every admitted participant.

The matrix MUST preserve the logical ordering in
§2 and MUST NOT change B's ordering contract.

Storage L1 remains unchanged.
Storage L4 remains OPEN / NOT APPROVED.

## 17. Dependencies and open questions

Dependencies: Domain Model time/epistemic semantics; Canonical Store; Lifecycle Manager; E proposal/replay; F historical retrieval; G ContextVersion refs; H ActorRef/wire compatibility; I retention/Forget policy; consistency/recovery.

- DECIDED FOR CONVERGENCE: INT-P0-01 Claim identity semantics, selecting stable Claim identity with immutable ClaimRevision (Option A). The identity decision does not approve Schema, DDL, public API or Wire Contract.
- OPEN: Remaining INT-P0-01 Fact-specific modeling and approval items not settled by the Claim identity decision.
- OPEN: ContextVersion/ChangeSet schema is G-owned; Brain supplies pinned refs only.
- OPEN: uncertain TimeValue normalization/timezone policy (DM-006).
- **SUPERSEDED — historical question resolved:** the former per-aggregate-versus-global-commit-stream choice is no longer open. `CanonicalCommitCursor` is a partition-local partial order only; cross-partition cursors are incomparable. The current contract is defined by [`01-system-architecture/system-boundaries.md` §§15.6–15.7](../01-system-architecture/system-boundaries.md) and [`03-memory-brain/commit-cursor-semantics.md` §10](commit-cursor-semantics.md).
- OPEN: schema/vocabulary registry and migration compatibility (DM-013).
- TO_VALIDATE: immutable snapshot vs delta storage, history query and migration performance.

## Phase 3 remediation — historical cursor notes (SUPERSEDED)

**SUPERSEDED — NOT NORMATIVE.** This dereferenced historical document and the legacy statements retained below are preserved for historical traceability only. Any wording below that describes one authority-wide/global commit order, a global commit stream, or a globally ordered `CanonicalCommitCursor` is superseded by the current normative partition-scoped partial-order contract in [`01-system-architecture/system-boundaries.md` §§15.6–15.7](../01-system-architecture/system-boundaries.md) and [`03-memory-brain/commit-cursor-semantics.md` §10](commit-cursor-semantics.md). The current contract requires: (1) `CanonicalCommitCursor` ordered only within the exact authority + epoch/incarnation + tenant/shard partition, with cross-partition cursors incomparable; (2) an immutable multi-partition snapshot identity and verifiable common-cut proof; (3) one immutable atomic `commit_identity` binding every participant's exact cursor, with all-or-none visibility; and (4) fail-closed recovery plus idempotent Replay keyed by the original `commit_identity`, preserving the distinct Committed / Aborted-Failed / Unknown outcomes. Do not interpret the historical text as a competing or supplementary global-order rule. The source remains DEREFERENCED; this notice does not restore it as a normative source.

The following are distinct types and MUST NOT be compared, added, substituted or serialized as one generic integer:

| Type | Authority / scope | Meaning |
|---|---|---|
| CanonicalCommitCursor | D; one Brain authority | **SUPERSEDED:** formerly described as a globally ordered committed transaction position. Current meaning is partition-scoped; cross-partition incomparable. |
| AggregateRevision | D; one aggregate | Monotonic revision within aggregate; not globally comparable; committed revision also carries CanonicalCommitCursor |
| LifecycleEventCursor | D; one Memory lifecycle stream | (memory_id, lifecycle_event_sequence, event_id); contiguous per Memory; also records enclosing CanonicalCommitCursor |
| IndexWatermark | F; one index/channel/partition | (index_id, partition_id, applied_through: CanonicalCommitCursor, coverage/schema metadata); coverage only, never Forget proof |
| ForgetFenceCursor | D; operation + target set | (forget_operation_id, fence_generation, target_set_digest); monotonic suppression epoch, not commit position or index watermark |

ContextVersion remains G-owned; BMCP delivery/request IDs remain H-owned; I permission/revocation epoch remains I-owned. D does not define their wire encoding.

### Canonical transaction visibility and replay

**SUPERSEDED — historical global-order description:** the following legacy sentence is retained only as a record of the former contract: “It receives one globally ordered CanonicalCommitCursor at commit serialization.” The valid current rule is that each committed transaction receives a cursor ordered only within its exact authority, epoch/incarnation and tenant/shard partition. Cross-partition cursors MUST NOT be compared or assembled into a synthetic global stream. For a multi-partition snapshot, consumers MUST use one immutable snapshot identity plus the verifiable common-cut proof; cross-partition atomic commit MUST use one immutable `commit_identity` binding all participant cursors with all-or-none visibility. Replay is idempotent by that original identity; recovery fails closed and preserves Committed / Aborted-Failed / Unknown as distinct outcomes. See the current normative references above. The remaining historical atomic-visibility wording does not override those requirements.

Consumers resume after last durably applied cursor. Redelivery is allowed and idempotent. No consumer advances past missing commit, failed application or unknown schema. Out-of-order work may be staged but watermark stays at last contiguous prefix. If history expired, bootstrap from consistent snapshot with base cursor, then resume; never jump to latest. Outbox lag/retry cannot change canonical order. Projection watermark reports coverage only.

### Lifecycle event cursor

LifecycleEvent sequence is local to one Memory stream and allocated only when event and enclosing transaction commit. A gap requires replay/reconciliation. Commit cursor orders cross-aggregate transactions; lifecycle cursor orders per-Memory events. Neither substitutes for the other.

## Phase 3 remediation — version and cursor semantics

**DECIDED:** MemoryVersion sequence is a per-Memory AggregateRevision, not global CanonicalCommitCursor. Every committed MemoryVersion records both. EntityVersion and RelationRevision likewise carry their own revision and the commit cursor. Aggregate revision advances only on successful commit; rejected proposals/CAS failures consume none.

**DECIDED:** LifecycleEventCursor is per Memory lifecycle stream and independent of MemoryVersion AggregateRevision and CanonicalCommitCursor. An event may commit in the same transaction as a MemoryVersion, but all three retain separate names/meanings. Lifecycle event records enclosing canonical commit cursor.

**DECIDED:** IndexWatermark is F-owned and scoped to an index/channel partition. It describes a contiguous applied prefix plus coverage/schema metadata. Rebuild starts from consistent canonical snapshot cursor and replays; it checks latest ForgetFence before any candidate becomes visible. Rebuild progress cannot use MemoryVersion sequence or LifecycleEventCursor.

### Historical reads and replay

**SUPERSEDED — historical global-stream phrasing:** historical reads MUST use the applicable partition-scoped committed cursor(s) and an authoritative as-of snapshot/common-cut proof, together with exact aggregate revision refs; projection arrival order is never authoritative. Replay remains idempotent and MUST preserve the original `commit_identity`; a missing cursor blocks advancement within its own partition. If a replay window expires, recovery MUST use an authoritative consistent snapshot with its common-cut proof and participant cursor set, not an independently sampled or synthetic global base cursor. The former phrase “sparse in global commit stream” is retained only as historical wording: aggregate revision history may be sparse relative to unrelated commits, but there is no cross-partition global commit stream or total order. See the current normative references above.

### Claim / ConflictSet freeze gate

Claim identity semantics and immutable ClaimRevision semantics are **DECIDED FOR CONVERGENCE (Option A)**. The concrete ClaimRevision Schema, ConflictSet Schema and field-level refs remain **ADR-BLOCKED** until Architecture Governance + B approve INT-P0-01. Fact-specific modeling and Fact approval remain **OPEN**. Existing ClaimRevision table is an option sketch of field representation only, not a D decision; it does not reopen or qualify the decided Claim identity semantics. D maps approved ADR into immutable revision mechanics after approval; no Schema, DDL, public API or Wire Contract may be frozen in advance.
