---
document_metadata:
  domain: "memory-runtime"
  role: "design-specification"
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "da8512553f03a2cfff9cd5b6e44016b8a4f1ec69890978271c9ddf9527b8cd07"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Owner F/R design-stage approval 2026-12-02 (sections 3.1-3.6 & 4.1-4.4 approved; implementation unverified)"
        - "Issue #3121 §1.3 repository-landing closure converged with 05-memory-runtime/fence-aware-runtime-preflight-and-sufficiency-convergence-contract.md (2026-12-09)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: "2026-12-09"
      last_verification_note: "§1.3 documentation-only repository-landing conditions closed under Issue #3121 on release/2026-12-09; downstream schema and runtime implementation conformance remain Unverified/NOT RUN."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
  authority:
    canonical_status: "Non-Canonical"
    normative_status: "Normative"
    canonical_conflict_status: "None"
---

# Phase 3.8.1-R — BMCP 1.2.17 Fence-Aware Activation and Retrieval Convergence (05-memory-runtime)

## 1. Document identity and status

### 1.1 Identity

- **Domain:** Memory Runtime (`05-memory-runtime`), Owner F.
- **Document role:** Normative runtime-side amendment.
- **Contract baseline:** BMCP 1.2.17, specifically its Forget Fence Generation and `forgetFenceCurrentnessProof` requirements in Sections 5–7.
- **Primary concern:** Runtime consumption and enforcement of D-authoritative Forget Fence state across activation, retrieval, scheduling, Working Set, and cache operations.
- **Authority boundary:** D owns and issues authoritative Forget Fence state and determines its currentness. F consumes that state and enforces suppression. This document does not grant F authority to issue, advance, reconstruct, or independently certify a D Forget Fence.

The current root directory inventory contains eight files:

1. `README.md`
2. `activation-policy-engine.md`
3. `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`
4. `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md`
5. `retrieval-engine.md`
6. `runtime-overview.md`
7. `runtime-scheduling.md`
8. `working-set-and-cache.md`

The directory contains five core Runtime design specifications, one navigation index, and one bilingual Phase 3.8.1-R amendment pair.

The current metadata of the core specifications records Approved / Canonical / Normative status, with evidence verification still Unverified. The current Phase 3.8.1-R amendment records Under-Review / Non-Canonical / Normative status, with implementation and closure evidence still Unverified. The metadata retains a historical design-stage approval record dated 2026-12-02 for the previous content-hash version identified by `approved_version`; that historical record does not apply to the current version.

These metadata states must not be conflated:

- Approval of a document is not implementation acceptance.
- Canonical document status does not grant its Owner authority over another subsystem.
- A normative consumer requirement does not establish that its producer-side schema or authority has been implemented.
- Bilingual document presence does not independently establish semantic parity.

The directory index requires a separate consistency correction: its existing descriptive text and inventory count do not consistently represent the eight-file root inventory or the current approval metadata. This amendment does not treat the index as an independent source of subsystem authority.

### 1.2 Lifecycle and normative interpretation

This amendment is **Under-Review / Unverified / Non-Canonical**. The metadata retains a historical design-stage approval record dated 2026-12-02 for the previous content-hash version identified by `approved_version`; that historical record does not apply to this current version. The §1.3 documentation-only repository-landing conditions are satisfied on `release/2026-12-09`, while downstream schema/runtime implementation and acceptance remain Unverified / `NOT RUN`. Its normative status describes the requirements this amendment proposes for runtime behavior; it does not make this document a canonical authority over BMCP or D-owned state.

The key words **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, and **MAY** are to be interpreted as normative requirement levels:

- **MUST / MUST NOT** define an unconditional requirement or prohibition for conforming runtime behavior.
- **SHOULD / SHOULD NOT** define a strong recommendation that may be departed from only for a documented reason that does not violate a MUST or MUST NOT requirement.
- **MAY** identifies a permitted option.
- **NOT STATED** means that the supplied authoritative baseline or cited runtime source does not state the relevant requirement. It is not permission to infer, weaken, or silently fill the requirement.

No Owner approver or approval date applicable to the current version is supplied. The approver and decision date retained in the metadata refer only to the previous content-hash version identified by `approved_version` and do not establish approval of the current version. No implementation verification is supplied. This document MUST NOT be described as approved, certified, verified, implemented, or accepted by an Owner.

### 1.3 Closure conditions for repository landing

This PR is a documentation-only amendment. Landing this amendment through this PR requires only the following repository-facing documentation and evidence conditions; downstream schema and runtime implementation artefacts are not prerequisites for this PR:

1. The English document and its Chinese mirror MUST both be present in the same change, and their section structure, normative requirements, scope statements, and closure conditions MUST remain semantically aligned. The distinction in this section between documentation-only landing and future downstream acceptance MUST agree with §5.
2. The applicable documentation and bilingual validation gates for the two changed documents MUST pass. At minimum, `git diff --check` MUST exit successfully. Any repository-configured documentation, bilingual-parity, and formatting gates applicable to these changed documents MUST also exit successfully. Schema validation and runtime conformance suites are not gates for landing this documentation-only amendment.
3. The landing record MUST identify the exact tested commit and the actual command results. Missing artefacts, missing command results, or unrun checks MUST be recorded as `NOT_SUPPLIED` or `NOT RUN`, not represented as passing.
4. The index row, inventory count, and descriptive-text correction for `05-memory-runtime/README.md`, together with the corresponding external bilingual mirrors, MUST be handled in a separate paired follow-up PR; they are not required changes within this PR.

The following are future downstream acceptance conditions, not repository-landing prerequisites for this documentation-only PR. Before any downstream implementation, schema-conformance, or runtime-conformance acceptance is claimed, the responsible Owners MUST complete and accept the applicable work:

1. E/D/I Owners MUST approve the applicable ownership, issuance, binding, and currentness semantics. In particular, D MUST confirm the authoritative Forget Fence issuance/currentness contract; the amendment itself does not supply that approval.
2. The applicable BMCP schema artifact MUST contain the BMCP 1.2.17 `$defs/forgetFenceGeneration` and `$defs/forgetFenceCurrentnessProof` definitions, including the required proof fields and constraints. The relevant D-owner snapshot, membership-proof, and Forget owner-evidence schema changes MUST be represented at their applicable conditional locations. A schema-only primitive definition MUST NOT be treated as sufficient proof of nominal type safety.
3. The schema validation suite MUST include named checks for:
   - `forget_fence_generation_decimal_format`;
   - `forget_fence_currentness_proof_required_fields`;
   - `forget_fence_currentness_proof_rejects_additional_properties`;
   - `d_owner_snapshot_requires_forget_fence_high_water`;
   - `non_d_owner_snapshot_does_not_require_d_forget_fields`;
   - `d_membership_proof_requires_forget_fence_bindings`;
   - `forget_evidence_requires_operation_target_and_namespace_bindings`.
4. The runtime conformance suite MUST include named checks for:
   - `activation_rejects_fenced_candidate_before_relevance`;
   - `retrieval_suppresses_fenced_candidate_at_every_checkpoint`;
   - `late_retrieval_result_cannot_resurrect_fenced_memory`;
   - `working_set_fill_rejects_old_fence_generation`;
   - `cache_hit_revalidates_d_authoritative_currentness`;
   - `generation_change_invalidates_bound_cache_and_working_set_entries`;
   - `queued_request_revalidates_fence_before_execution`;
   - `coalescing_requires_identical_fence_binding`;
   - `prefetch_and_retry_revalidate_current_fence`;
   - `unknown_currentness_fails_closed`;
   - `numeric_generation_order_does_not_establish_currentness`;
   - `restore_reconciles_fence_before_working_set_repopulation`.

These future conditions remain mandatory for their respective downstream acceptance claims, but their absence does not block repository landing of this documentation-only PR. This section does not assert that any downstream artefact, Owner approval, test, or acceptance result currently exists.

**§1.3 Phase-A Documentation-Only Repository-Landing Record (Part of Issue `#3121`, `2026-12-09`):** The four `phase-3.8.1` documentation-only repository-landing conditions above are satisfied on `release/2026-12-09`: (1) EN and ZH-CN files remain semantically aligned in the same change; (2) `git diff --check` and applicable bilingual/hygiene gates (`GOV-DOC-001 structural checks`, `check_bilingual_docs.py`, `check_source_revision_pointers.py`, local `check_repository_hygiene.py`, with remote CI status tracked on PR `#3245`) pass, while pre-existing non-blocking `GOV-DOC-002 metadata checks` remain tracked separately as non-blocking legacy metadata debt; (3) exact tested commit and CI results are tracked on PR `#3245`, and runtime convergence extensions (6-state machine, bounded retry, cache anti-resurrection, deterministic Working Set total-order tie-breaker, and 10/15 Phase 1 bilingual exemption register) are converged in [`fence-aware-runtime-preflight-and-sufficiency-convergence-contract.md`](fence-aware-runtime-preflight-and-sufficiency-convergence-contract.md); and (4) `05-memory-runtime/README.md` (+ external bilingual mirrors) metadata and 10/15 exemption alignment remain explicitly decoupled (`PENDING_PHASE_B` post-`#3046`). Full Issue `#3121` closure is **NOT** claimed by this PR, and downstream schema/runtime acceptance remain `NOT RUN`.
## 2. Scope

### 2.1 Inherited BMCP 1.2.17 obligations and current runtime carriers

The following table maps each inherited BMCP 1.2.17 obligation to the supplied runtime documents. A carrier is identified only where the cited line actually states relevant content. A partial carrier is explicitly labelled as partial and MUST NOT be interpreted as satisfying the complete BMCP obligation. `NOT STATED` means that no supplied runtime line carries any part of the obligation.

| ID | BMCP clause | Inherited obligation | Current runtime carrier |
|---|---|---|---|
| O-05-01 | 5.1 | `ForgetFenceGeneration` MUST be a D-owner-issued monotonic value in the ForgetFence namespace and MUST be bound to one ForgetOperation and its immutable target-set digest, independently of ProducerRegistrationHighWater. | **Partial:** `05-memory-runtime/runtime-overview.md:181` — `Owner D owns Canonical Memory commit-position semantics, aut…`. The line identifies D ownership of `ForgetFenceGeneration` but does not state the namespace, operation binding, target-set digest, monotonicity, or separation from ProducerRegistrationHighWater. |
| O-05-02 | 5.2 | The schema MUST carry the required Forget Fence high-water and typed membership-proof fields at their specified owner-snapshot and proof locations, without imposing D-only fields on other Owners. | NOT STATED |
| O-05-03 | 5.3 | `forgetFenceGeneration` MUST use the canonical decimal-string format `^(0\|[1-9][0-9]*)$`, with its nominal meaning established by field position and owner/namespace/operation binding rather than primitive type alone. | **Partial:** `05-memory-runtime/runtime-overview.md:195` — ``The following are distinct strong types: `CanonicalCommitCur…``; `05-memory-runtime/runtime-overview.md:197` — `Implicit conversion, integer coercion, equality comparison, …`. These lines establish distinct strong types and prohibit coercion, comparison, ordering, and substitution across them. They do not state the required canonical decimal-string format or the complete field-position, Owner, namespace, and operation binding requirements. |
| O-05-04 | 5.4 | `forgetFenceCurrentnessProof` MUST be a closed object with all required proof, D-owner, operation, target, namespace, generation, high-water, snapshot, anti-rollback, status, and signature fields, while remaining an H-side proposal until D confirms issuance and semantics. | NOT STATED |
| O-05-05 | 5.5 | D owner snapshots MUST carry the ForgetFence namespace, generation high-water, and proof reference/digest fields while non-D snapshots MUST NOT be forced to supply D-only fields. | NOT STATED |
| O-05-06 | 5.6 | D membership proofs MUST conditionally carry the required ForgetFence namespace, generation high-water, and proof reference/digest bindings, and non-D Owners MUST NOT use those fields to establish D Fence currentness. | NOT STATED |
| O-05-07 | 5.7 | D Forget owner-evidence branches MUST bind the ForgetOperation, fence generation, target-set digest, and ForgetFence namespace, with the specified conditional requirements for LINEAGE and BARRIER_MEMBERSHIP evidence. | NOT STATED |
| O-05-08 | 5.8 | Runtime validation MUST keep `target_set_digest` distinct from `lineage_manifest_digest` and MUST accept their binding only when an authoritative D manifest explicitly declares it. | NOT STATED |
| O-05-09 | 5.9 | Runtime validation MUST enforce only the specified evidence-to-proof equality relationships and the proof-generation upper bound against its corresponding ForgetFence namespace high-water. | **Partial:** `05-memory-runtime/retrieval-engine.md:181` — ``- D's `ProducerRegistrationSequence/HighWater` is a further di…``. The line carries the prohibition against sourcing or treating Forget Fence high-water as ProducerWork Registration Ledger state: it identifies ProducerRegistrationSequence/HighWater as a distinct ledger position and states that it is not a Forget generation. It does not state the specified evidence-to-proof equality relationships or the proof-generation upper bound against the corresponding ForgetFence namespace high-water. |
| O-06-01 | 6.1 | Runtime validation MUST perform the ordered D identity, operation, target, namespace, decimal-format, equality, high-water, snapshot, anti-rollback, signature, and D-currentness judgments specified by BMCP. | NOT STATED |
| O-06-02 | 6.2 | Runtime validation MUST preserve the BMCP three-valued outcomes: a failed or stale proof is INVALID, an unavailable or indeterminate proof is UNKNOWN, and only a fully passing CURRENT proof is VALID. | NOT STATED |
| O-06-03 | 6.3 | Runtime MUST NOT infer currentness from a generation being numerically below a high-water; only D-authoritative currentness determination can establish that a Fence is the latest applicable Fence. | **Partial:** `05-memory-runtime/retrieval-engine.md:156` — `F never casts, increments, numerically compares or substitut…`. This prohibits numeric comparison of the distinct owner-issued cursor types. It does not expressly define the proof/high-water rule or require a D-authoritative currentness determination. |
| O-07-01 | 7.1 | The schema and runtime contract MUST include the complete BMCP Forget Fence generation, currentness-proof, owner-snapshot, membership-proof, and Forget owner-evidence additions at their specified locations. | NOT STATED |
| O-07-02 | 7.2 | Runtime MUST enforce nominal Forget Fence typing through field position, Owner, namespace, operation binding, snapshot equality, authoritative proof, decimal format, and currentness rather than relying on a JSON primitive alone. | **Partial:** `05-memory-runtime/retrieval-engine.md:154` — `F consumes and stores these as distinct owner-issued types: …`. The line establishes consumption and storage as distinct owner-issued types. It does not state the complete field-position, Owner, namespace, operation, snapshot, proof, decimal-format, and currentness requirements. |
| O-07-03 | 7.3 | The schema and runtime changes MUST be versioned together under the proposed shared contract version, with any schema identifier/filename migration made explicit and not hidden behind an unchanged version. | NOT STATED |

The table is a carrier audit, not a declaration that existing runtime text already conforms. The existing documents contain useful suppression, typed-cursor, authorization, cancellation, and cache-invalidation principles, but the supplied text does not carry most of the specific BMCP 1.2.17 proof/schema obligations. This amendment adds runtime-consumption requirements without claiming that the D-owned schema or issuance obligations have been implemented.

### 2.2 Runtime responsibilities covered

This amendment governs F's consumption of D-authoritative Forget Fence state in:

- activation candidate eligibility and recommendation freshness;
- retrieval candidate generation, index lookup, canonical revalidation, fusion, reranking, materialization, final return, and G handoff;
- scheduling admission, queue entries, coalescing, in-flight work, cancellation, prefetch, retry, and background refresh;
- Working Set and cache key binding, fill admission, cache-hit validation, invalidation, eviction, reconnect, and restore.

The requirements apply whether a runtime path is synchronous, asynchronous, cached, replayed, coalesced, retried, prefetched, restored, or otherwise resumed after a delay.

### 2.3 Central safety invariants

**Fence suppression invariant.** An entry covered by an applicable D Forget Fence MUST NOT be re-activated, reloaded into a Working Set, returned from a cache, disclosed through retrieval, or handed to G as an eligible candidate. A late fill, replay, index projection, prefetch, retry, warmup, reconnect, or restore MUST NOT resurrect it.

**Generation-change invalidation invariant.** When the applicable D Forget Fence generation changes, every cache entry and Working Set entry bound to the old generation MUST become unusable immediately. It MUST be invalidated, denied, evicted, or quarantined. Merely allowing the entry to age out is insufficient. TTL MUST NOT substitute for generation-bound invalidation or currentness revalidation.

**D-authoritative currentness invariant.** A numeric relationship between a proof generation and a high-water value is not, by itself, proof that the generation is the latest applicable Fence. F MUST NOT infer currentness by locally comparing counters. Only a successful D-authoritative currentness determination, represented by a valid proof whose required bindings and verification checks pass, can establish currentness.

**Three-valued outcome invariant.** Runtime currentness evaluation MUST produce exactly one of `VALID`, `INVALID`, or `UNKNOWN`. Runtime code MUST NOT add a fourth outcome or reinterpret `UNKNOWN` as a successful, stale-but-usable, or best-effort authorization state.

### 2.4 F Sub-Capability Ownership and State Separation

Memory Runtime contains three distinct logical sub-capabilities: Runtime Lifecycle, Retrieval, and Activation.

These are architectural responsibility boundaries, not separate processes, services, crates, or independently deployable components.

#### Runtime Lifecycle

F owns:

- Runtime Session identity binding and session-local execution lifecycle;
- request admission, execution state, cancellation and termination;
- bounded request-local coordination state;
- disposable Working Set lifetime and F-local invalidation generation;
- execution deadlines, quotas and resource release.

F does not own:

- Canonical Memory, Claim, Entity or Relation identity;
- canonical Memory Version or lifecycle transitions;
- ForgetOperation, ForgetFence namespace or authoritative Forget generation;
- CanonicalCommitCursor or D-issued lifecycle authority;
- Event acceptance, Event payload custody or compile-outbox terminal state;
- global retention, authorization policy or security audit authority.

Runtime Session termination is not Canonical Memory deletion, Forget completion, Event rejection, or compilation completion.

#### Retrieval

F Retrieval owns:

- Recall request interpretation and execution planning;
- scope-constrained channel routing;
- authorized candidate generation;
- exact-version canonical revalidation;
- candidate fusion, deduplication and ranking;
- per-channel completeness and freshness reporting;
- immutable RetrievalResult construction.

Retrieval consumes D-owned canonical identity and lifecycle state, E-owned index publication and watermark information, and I-owned authorization decisions.

Retrieval MUST NOT create or mutate Canonical Memory, advance D cursors, publish indexes, issue permission evidence, or mutate G ContextVersion.

#### Activation

F Activation owns:

- eligibility evaluation over already authorized and canonically validated candidates;
- relevance, utility, temporal suitability and risk assessment;
- recommendation priority, defer/exclude decisions and reason codes;
- bounded recommendation and cost estimates;
- recommendation freshness and revalidation.

Activation MUST NOT establish canonical truth, override permission or Forget gates, adjudicate Claim conflicts, or commit Context changes.

An ActivationRecommendation is advisory output. It is not a Canonical Memory transition, ContextEntry, ChangeSet, ContextVersion, delivery receipt or Applied acknowledgement.

#### Permitted Data Flow

The permitted logical flow is:

1. Runtime Lifecycle establishes an authenticated and authorized request context.
2. Retrieval obtains and validates eligible candidate references.
3. Activation evaluates only the authorized and canonically valid Retrieval candidates.
4. F returns immutable results and recommendations.
5. G independently revalidates and decides whether to accept any proposal.

Activation MUST NOT invoke an unbounded recursive Retrieval operation.

Retrieval MUST NOT consume an ActivationRecommendation as evidence of canonical eligibility.

Neither capability may mutate Runtime Lifecycle state as a substitute for its own completion or authorization result.

#### State Isolation

The three capabilities MUST NOT create hidden shared mutable authority.

Their internal execution state may be correlated through request IDs, immutable exact-version references, typed authorization evidence, policy epochs and D-issued fence references.

Such references do not transfer ownership.

In particular:

- F-local invalidation generation is not D ForgetFenceGeneration.
- Retrieval completeness is not index publication authority.
- Activation eligibility is not I authorization.
- Runtime Session state is not Canonical Memory lifecycle.
- Recommendation state is not G Context state.

Unknown or conflicting authority state MUST NOT be resolved through local defaults, counter comparison or inferred ownership.

### 2.5 Event Authorization and Compile-Outbox Ownership Boundary

The Event Store is an E-owned durable ingress and processing boundary. F does not own Event acceptance, Event payload custody, compile-outbox persistence, compilation execution state or terminalization.

#### Event Acceptance Authorization

Before an Event becomes durably accepted, the ingress boundary MUST require an I-issued or I-validated authorization decision.

The decision MUST bind, at minimum:

- authenticated Principal or workload identity;
- authenticated producer and Actor/source identity;
- exact producer class and permitted operation;
- authoritative Scope set;
- applicable I policy domain and PermissionEpoch;
- exact EventEnvelope identity and digest;
- the acceptance decision reference.

Caller-supplied ScopeRefs and producer attribution fields are not authorization evidence.

Authorization MUST be valid at the durable acceptance boundary. The ingress path MUST prevent an authorization receipt from being substituted across Events, producers, operations or Scope sets.

If authorization is denied, missing, stale, mismatched or unavailable:

- the Event MUST NOT be durably accepted;
- its payload MUST NOT become durably available through the accepted-event path;
- no eligible compile-outbox intent may be created;
- the caller receives a fail-closed denial or unavailable outcome without disclosing protected information.

Event, payload, initial accepted-processing state and compile intent MUST share the authorized durable acceptance boundary. Their atomicity and recovery MUST follow the applicable E/Storage transaction contract.

#### Event Status and Payload Reads

Event status, ordered Event reads, payload reads, pending-intent reads and replay are separately protected operations.

Every production read MUST require an I-validated authorization decision bound to:

- authenticated Principal/workload;
- exact read operation;
- exact Event ID or cursor/range;
- authoritative Scope;
- applicable PermissionEpoch;
- the requested metadata or payload access.

Payload access MUST NOT be authorized merely because metadata access succeeded.

A caller MUST NOT obtain Event metadata or payload by supplying a matching ScopeRef alone.

Raw Scope-only EventStore interfaces MUST NOT be exposed as production trust boundaries.

Current I authorization and applicable D Forget suppression MUST be revalidated before protected content is disclosed. I/D authority failure MUST fail closed.

#### Compile-Outbox Ownership

E owns the durable compile-outbox state machine and its processing operations.

F MUST NOT:

- claim or lease compile-outbox work;
- advance Event processing state;
- mark Events Compiled, Suppressed or DeadLetter;
- replay dead-lettered compile intents;
- infer successful compilation from an absent pending row;
- treat Runtime Session termination as compile completion.

The compile-outbox is durable E-owned work state, not F Working Set state.

#### Proposed State Model — CANDIDATE, Not Owner-Approved

The existing requirement identifies these states:

- `Pending`
- `Processing`
- `Compiled`
- `Suppressed`
- `DeadLetter`

The following transition model is a candidate for E/D/I review, not a claim that the current V3 contract has already approved every transition:

| Transition | Trigger | Required guard |
|---|---|---|
| Pending -> Processing | E atomic claim | Current I authorization, D Forget eligibility, unique attempt and lease |
| Processing -> Processing | E lease renewal | Same valid lease identity and attempt |
| Processing -> Pending | Retryable failure or expired lease recovery | Conditional transition fenced against stale workers |
| Processing -> Compiled | Successful durable publication | Exact Event/WorkItem binding and durable publication evidence |
| Pending -> Suppressed | Applicable D Forget Fence | Authoritative D fence validation |
| Processing -> Suppressed | Forget races with processing | Fence validation and rejection of late publication |
| Processing -> DeadLetter | Permanent validation failure or exhausted retry policy | Durable failure classification and attempt evidence |
| DeadLetter -> new Pending attempt | Explicit authorized replay | New attempt identity, current I authorization and D Forget revalidation |

`Compiled` and `Suppressed` MUST be irreversible terminal outcomes for the corresponding accepted intent.

`DeadLetter` MUST be excluded from ordinary pending work. Any authorized replay MUST create a separately identifiable attempt and MUST NOT erase the previous attempt's failure evidence.

No retry, replay or recovery operation may reverse Forget suppression or bypass canonical publication idempotency.

#### Required Durability and Recovery Properties

E's eventual contract MUST establish:

1. Stable Event, compile-intent, WorkItem, attempt and lease identities.
2. Atomic claim and lease acquisition.
3. Conditional transitions that reject stale workers.
4. Idempotent completion bound to the exact Event and publication result.
5. Atomic or otherwise provably recoverable relationship between canonical publication evidence and `Compiled`.
6. Durable suppression following applicable D Forget state.
7. Explicit retryable versus permanent failure classification.
8. Restart recovery from durable state rather than process-local memory.
9. DLQ replay that preserves prior attempt history.
10. Queries that exclude Compiled, Suppressed and DeadLetter from ordinary eligible work.

The V3 single-SQLite-file and shared SqliteUnitOfWork constraints apply where these records participate in the same Phase 1 durable transaction. Independent transaction coordinators and false atomicity claims are prohibited.

#### UNRESOLVED — E/D/I Owner Decisions Required

The currently supplied V3 freeze contract and consolidated #1131 requirement do not establish:

- exact lease expiry and renewal policy;
- retryable/permanent error taxonomy;
- maximum retry count and backoff policy;
- authoritative DLQ replay actor and authorization operation;
- exact publication-completion evidence schema;
- the complete crash-window proof for publication versus outbox terminalization;
- the exact serialization contract between D Forget advancement and E processing.

These details MUST NOT be silently promoted from CANDIDATE to Approved.

Until resolved, no implementation or conformance claim may be inferred from this architecture amendment.

## 3. Normative requirements

### 3.1 Typed inputs and authority boundary

**R-05-01 — Consume D-owned Fence state as a distinct typed input.**  
Input: a runtime operation involving a Memory candidate, version, lineage, cache entry, Working Set entry, or Forget-related state. Predicate: the operation's applicable Forget Fence value is supplied as a D-owned `ForgetFenceGeneration`/`ForgetFenceCursor`, with its D namespace and operation/target bindings preserved. Result: F MUST consume the value as an opaque, owner-issued type and MUST NOT mint, increment, normalize into an untyped local counter, or substitute another cursor for it. Failure handling: if the required D-owned typed value or binding is missing, malformed, or unavailable, F MUST suppress the affected content and fail closed.

**R-05-02 — Preserve operation and target-set binding.**  
Input: a Forget Fence generation and its associated ForgetOperation and target-set identity. Predicate: the operation reference, immutable target-set digest, and ForgetFence namespace are all present and refer to the same D-authoritative Fence context. Result: F MUST retain and validate the complete binding as a unit; it MUST NOT treat a generation value alone as identifying a Fence. Failure handling: any missing or mismatched binding MUST yield `INVALID` where a contradiction is established, or `UNKNOWN` where the required authoritative fact cannot be obtained; either outcome MUST suppress affected content.

**R-05-03 — Keep cursor namespaces distinct.**  
Input: `ForgetFenceGeneration`, `ProducerRegistrationHighWater`, `IndexWatermark`, `CanonicalCommitCursor`, `AggregateRevision`, `LifecycleEventCursor`, `PermissionEpoch`, and `ContextVersion`, where present. Predicate: each value is interpreted only within its own owner, namespace, and semantics. Result: F MUST NOT compare, merge, coerce, substitute, or infer equality/order between `ForgetFenceGeneration` and any of the other listed cursor or epoch types. F MUST NOT use ProducerRegistrationHighWater as a ForgetFence high-water. Failure handling: if an operation depends on an unavailable or ambiguous namespace binding, it MUST fail closed rather than select a cursor by numeric coincidence.

**R-05-04 — Enforce the canonical decimal representation.**  
Input: a Forget Fence generation or generation high-water serialized for runtime validation. Predicate: the value is a string matching `^(0|[1-9][0-9]*)$`. Result: F MUST reject non-decimal representations, signs, leading zeroes other than the value `0`, whitespace, fractional forms, and numeric JSON values. Failure handling: a format violation MUST produce `INVALID` and suppress the affected content; a missing value MUST produce `UNKNOWN` and suppress it.

**R-05-05 — Treat the proof schema as a proposed input contract, not proof of D issuance.**  
Input: a value presented as `forgetFenceCurrentnessProof`. Predicate: the proof has the BMCP-defined closed-object shape and required fields, including proof reference/digest, `owner_kind` D, ForgetOperation reference, target-set digest, ForgetFence namespace reference, generation, corresponding generation high-water, ProducerRegistrationHighWater, owner snapshot reference/digest, owner gate generation, anti-rollback anchor reference, currentness status, and signature reference. Result: F MUST validate the required structure and bindings before using the proof. F MUST NOT infer that a structurally conforming object was issued or signed by D merely because it matches the proposed H-side structure. Failure handling: missing or malformed required fields MUST produce `INVALID` or `UNKNOWN` according to whether a contradiction or absence is established; no affected content may be disclosed.

**R-05-06 — Keep target-set and lineage digests semantically distinct.**  
Input: `target_set_digest`, `lineage_manifest_digest`, and any D-authoritative manifest binding between them. Predicate: a digest equality or equivalence is asserted only where the authoritative D manifest explicitly declares that binding and the applicable digest domains/canonicalization are established. Result: F MUST NOT assume `target_set_digest == lineage_manifest_digest`, derive one digest from the other, or use one as a substitute for the other. Failure handling: an undeclared or unverifiable binding MUST be treated as `UNKNOWN`; an explicit contradiction MUST be `INVALID`; both suppress affected content.

### 3.2 Activation

**R-05-07 — Apply Forget suppression as an activation hard gate.**  
Input: an activation candidate and the current D-authoritative Forget Fence state applicable to that candidate's target and lineage. Predicate: the candidate is not covered by an applicable Fence and the required currentness result is `VALID`. Result: F MUST establish this predicate before evaluating relevance, utility, priority, impact, trust weighting, cost, or activation budget. A covered candidate MUST be excluded from activation eligibility. Failure handling: `INVALID` or `UNKNOWN` MUST prevent activation; no relevance score, priority class, budget reservation, or caller urgency may override the gate.

**R-05-08 — Revalidate recommendation freshness before handoff.**  
Input: an ActivationRecommendation and its bound Memory version, authorization context, and Forget Fence binding. Predicate: the candidate's exact version and applicable D Fence remain current and the proof result remains `VALID` at the handoff checkpoint. Result: F MUST mark the recommendation stale and reevaluate or suppress it if the Fence generation, operation, target binding, namespace, or currentness result has changed since recommendation construction. Failure handling: if currentness cannot be established, F MUST NOT hand the affected candidate to G as eligible.

**R-05-09 — Never reactivate an already fenced entry.**  
Input: any candidate or recommendation previously covered by a D Forget Fence, including one recovered from a stale index, event replay, old recommendation, or local runtime state. Predicate: the applicable D-authoritative Fence continues to cover the target or lineage. Result: F MUST keep the entry suppressed and MUST NOT reactivate it on the basis of a newer relevance score, a new query, an old version reference, or a local cache/Working Set hit. Failure handling: where coverage or currentness is unknown, F MUST suppress pending authoritative resolution.

### 3.3 Retrieval

**R-05-10 — Gate candidate generation before candidate emission.**  
Input: an authenticated retrieval request, trusted Scope/Permission context, and D-authoritative Forget Fence state. Predicate: each backend query has the trusted scope predicate bound before candidate emission, and each candidate's target/lineage is not covered by an applicable Fence with currentness `VALID`. Result: only eligible candidates may cross the backend adapter boundary into the runtime candidate buffer. Failure handling: if Fence state or ordering is unavailable, affected candidate emission MUST be blocked; F MUST NOT use global top-K followed by post-filtering as a substitute.

**R-05-11 — Revalidate exact references after index lookup.**  
Input: index hits, exact Memory/version references, index partition metadata, and the current D Fence proof. Predicate: every hit is revalidated against canonical version, lifecycle, source lineage, applicable Forget operation, target-set digest, namespace, and D-authoritative currentness before it can be admitted to later stages. Result: index metadata and watermarks MAY describe projection freshness but MUST NOT establish Forget suppression status or Fence currentness. Failure handling: stale, mismatched, fenced, or unverifiable hits MUST be dropped or quarantined; they MUST NOT enter fusion, counts, reranking, or result materialization.

**R-05-12 — Gate fusion and reranking.**  
Input: candidate streams and evidence references from retrieval channels. Predicate: each candidate has passed scope/permission checks, canonical version/lifecycle checks, and a `VALID` D Forget currentness check. Result: only such candidates and independently authorized evidence may enter fusion, deduplication, ranking, or reranking. Distinct versions and conflict alternatives MUST remain distinct as required by retrieval semantics. Failure handling: any candidate whose currentness becomes `INVALID` or `UNKNOWN` MUST be removed from the affected working result; if the remaining result cannot be safely established, F MUST return a truthful partial, degraded, or unavailable result without disclosing the affected content.

**R-05-13 — Recheck before materialization and final disclosure.**  
Input: a candidate selected for result materialization, serialization, or G handoff. Predicate: the applicable D Fence currentness proof is still `VALID` immediately before protected fields or evidence are read and immediately before final return/handoff. Result: F MUST perform both checks even if earlier stages passed and cancellation notifications were received. Failure handling: if the Fence advances, the proof becomes invalid, or ordering is unknown, F MUST discard the affected materialization and suppress the affected result or fail closed.

**R-05-14 — Prevent late and replayed retrieval resurrection.**  
Input: a delayed channel result, asynchronous retrieval completion, replayed index event, rebuild output, or other result produced under an earlier Fence binding. Predicate: the result's bound Fence context is not the current applicable D-authoritative context, or its currentness cannot be established. Result: F MUST reject the late/replayed result and MUST NOT publish it into a response, cache, Working Set, or G handoff. Failure handling: discard or quarantine the result; do not downgrade it to a cache miss or accept it because its task was previously admitted.

### 3.4 Scheduling and asynchronous work

**R-05-15 — Bind scheduling admission and queue entries to the Fence context.**  
Input: a request submitted for admission or placed in a scheduler queue. Predicate: the request carries its authenticated principal, normalized scopes, permission context, applicable Forget Fence reference/generation and binding, required consistency fence, and request identity. Result: F MUST bind the request and each queue entry to the exact Fence context under which it was admitted. Failure handling: if the required binding is absent or cannot be established, the request MUST be rejected or deferred without protected execution.

**R-05-16 — Revalidate at dequeue and execution start.**  
Input: an admitted queue entry or scheduled child task. Predicate: the bound Fence context remains current and valid when the entry is dequeued and before protected work begins. Result: F MUST revalidate the D-authoritative proof before execution; admission-time validation alone is insufficient. Failure handling: `INVALID` MUST cancel/reject the work; `UNKNOWN` MUST defer or fail closed without executing protected work.

**R-05-17 — Constrain coalescing to identical Fence bindings.**  
Input: two or more requests proposed for shared in-flight execution or refresh coalescing. Predicate: their principal, scopes, environment, permission context, Forget Fence reference/generation, operation/target/namespace binding, query fingerprint, configuration, and consistency requirements are compatible and identical wherever required for safe sharing. Result: F MAY coalesce only when the complete authorization and freshness binding matches. Failure handling: any mismatch or unknown dimension MUST prevent sharing and require isolated execution or rejection.

**R-05-18 — Revalidate prefetch, warmup, and retry.**  
Input: a prefetch, background warmup, refresh, or retry task, including a task resumed after delay or failure. Predicate: the task's original Fence binding still matches the D-authoritative current context and its proof result is `VALID`. Result: F MUST revalidate before the task reads protected content and again before it publishes any result or fill. Failure handling: a fenced, stale, or unverifiable task MUST be cancelled or rejected; retries MUST NOT restore prior authorization or Fence state.

**R-05-19 — Make cancellation subordinate to the final Fence check.**  
Input: in-flight work affected by Forget notification, revocation, cancellation, supersession, or a Fence-generation change. Predicate: any result or fill produced by the work remains subject to current D Fence validation regardless of whether cancellation was observed or completed. Result: cancellation MUST propagate to affected work, but cancellation alone MUST NOT be treated as the safety proof. Failure handling: late completion MUST be discarded, and final return/fill publication MUST independently suppress any affected content.

### 3.5 Working Set and cache

**R-05-20 — Bind protected keys and Working Set namespaces to the full Fence identity.**  
Input: a protected cache key, Working Set namespace, or Working Set entry. Predicate: the applicable key/namespace binds the D ForgetFence reference and generation together with the relevant operation/target/namespace coverage, in addition to the other required authorization, session, exact-version, and query dimensions. Result: F MUST preserve the Fence binding as part of the complete key and entry identity. A key MUST NOT itself be treated as authorization. Failure handling: if a required binding is missing, incomplete, or unverifiable, F MUST NOT admit or serve the protected entry.

**R-05-21 — Require valid currentness before cache fill or Working Set admission.**  
Input: a proposed cache fill or Working Set insertion. Predicate: the candidate has passed canonical and independent authorization checks, is not covered by the current D Fence, and has a `VALID` currentness result at fill admission. Result: F MUST admit only eligible content and MUST record the exact Fence binding under which admission was permitted. Failure handling: `INVALID` or `UNKNOWN` MUST prevent insertion; no late fill may publish content after a Fence change.

**R-05-22 — Revalidate every cache hit and Working Set reuse.**  
Input: a cache hit, Working Set reference, materialized snippet, or other reused runtime-local entry. Predicate: current I authorization, canonical version/lifecycle, applicable D Fence coverage, and D-authoritative currentness all pass before payload access and before return. Result: F MUST treat the cache key as a partitioning aid only and MUST revalidate each read. Failure handling: stale or unverifiable entries MUST be dropped or quarantined, never served with a warning; unavailable D/I authority MUST NOT turn a stale hit into a miss that is then served from the same stale data.

**R-05-23 — Invalidate every old-generation entry on generation change.**  
Input: an authoritative D Fence generation change for a namespace/operation/target context. Predicate: a cache or Working Set entry is bound to the old generation or to an affected target/lineage. Result: F MUST immediately make every affected entry unreadable and unusable, by invalidation, denial, eviction, or quarantine. The rule applies to hot-memory, entity, query, index-derived caches, Working Set references/snippets, and in-flight fills. Failure handling: if invalidation is partial, incomplete, or unconfirmed, all affected namespaces MUST remain fail-closed and quarantined until reconciled. TTL or eventual eviction MUST NOT be used as a substitute.

**R-05-24 — Prevent restore-first behavior.**  
Input: a reconnect, session recovery, process restart, cache restore, or Working Set restoration. Predicate: current I authorization and D Fence state have not yet been obtained and reconciled against the stored entries. Result: F MUST authenticate, obtain current I PermissionEpoch and D Forget Fence state, reconcile the relevant target/delivery state, invalidate old entries, and only then restore independently reauthorized, non-fenced exact versions. Failure handling: if reconciliation or currentness is unavailable, F MUST NOT restore protected entries; restore-first/clean-later behavior is prohibited.

### 3.6 Currentness outcomes and legal predicates

**R-05-25 — Produce exactly three runtime currentness outcomes.**  
Input: the complete proof and all BMCP-required validation results. Predicate: the ordered checks establish either a fully passing CURRENT proof, an explicit contradiction/failure, or an unavailable/indeterminate condition. Result: F MUST map the result to exactly one of:
- `VALID`: every required binding and verification succeeds and D-authoritative currentness returns CURRENT;
- `INVALID`: a required binding or check explicitly fails, including explicit STALE, signature rejection, generation above its corresponding high-water, or a proven mismatch;
- `UNKNOWN`: proof is missing, the authority query is unavailable, status is UNKNOWN, anti-rollback cannot be verified, or another required fact cannot be established.

Failure handling: `INVALID` and `UNKNOWN` both suppress affected content. `UNKNOWN` MUST NOT be converted to `VALID` by retry exhaustion, local numeric comparison, stale cache data, or a best-effort fallback. Runtime code MUST NOT add a fourth state.

**R-05-26 — Enforce only the BMCP-defined equality predicates.**  
Input: Forget owner-evidence fields and the associated `forgetFenceCurrentnessProof`. Predicate: the following equalities are checked exactly as defined:
- `evidence["fence_generation"] == currentness_proof["forget_fence_generation"]`;
- `evidence["forget_operation_ref"] == currentness_proof["forget_operation_ref"]`;
- `evidence["target_set_digest"] == currentness_proof["target_set_digest"]`;
- `evidence["forget_fence_namespace_ref"] == currentness_proof["forget_fence_namespace_ref"]`.

Result: F MUST enforce these bindings as equality predicates and MUST NOT substitute a different field or cursor for any operand. Failure handling: an established inequality MUST yield `INVALID`; a missing or unavailable operand MUST yield `UNKNOWN`; either suppresses affected content.

**R-05-27 — Apply the high-water bound only within its own namespace.**  
Input: proof `forget_fence_generation` and its corresponding `forget_fence_generation_high_water`. Predicate: both values have the required decimal format and belong to the same ForgetFence namespace and D-authoritative proof context; the generation does not exceed that corresponding high-water. Result: a generation greater than its corresponding high-water MUST be `INVALID`. A generation less than or equal to that high-water is only a structural bound check and MUST NOT establish currentness or `VALID`. Failure handling: missing or ambiguous namespace/high-water data MUST be `UNKNOWN`; a proven cross-namespace or value mismatch MUST be `INVALID`.

**R-05-28 — Require D-authoritative currentness for a positive result.**  
Input: a structurally valid proof whose binding, snapshot, anti-rollback, and signature checks have passed. Predicate: D's authoritative currentness operation confirms that the Fence is the latest applicable Fence for the bound ForgetOperation, target set, and namespace, and the proof status is CURRENT. Result: only this D-authoritative result may upgrade the runtime outcome to `VALID`. Failure handling: explicit STALE or rejected proof MUST be `INVALID`; unavailable authority, unavailable query semantics, or UNKNOWN status MUST be `UNKNOWN`; neither outcome permits affected content to be returned.

## 4. Judgment order and failure handling

### 4.1 Mandatory judgment order

F MUST evaluate a proposed `forgetFenceCurrentnessProof` in the following order. A later judgment MUST NOT be used to bypass or repair a failed earlier binding.

1. **D Owner identity.** Establish that the proof is bound to Owner D. A different or unverified Owner cannot establish D Forget Fence currentness.
2. **ForgetOperation reference.** Validate the ForgetOperation reference and its binding to the evidence and proof.
3. **Target-set digest.** Validate the immutable target-set digest and its binding to the applicable operation.
4. **ForgetFence namespace reference.** Validate the namespace reference and ensure the generation and high-water are interpreted within that namespace.
5. **Decimal formats.** Validate the canonical decimal-string representation of generation and generation high-water.
6. **Evidence/proof generation equality.** Require the evidence `fence_generation` to equal the proof `forget_fence_generation`.
7. **Namespace high-water bound.** Reject a proof generation greater than the corresponding ForgetFence namespace high-water. Passing this check MUST NOT be interpreted as proof of currentness.
8. **Owner snapshot reference and digest.** Validate the snapshot reference and digest and the required bindings between the snapshot and proof.
9. **Anti-rollback anchor.** Validate the anti-rollback anchor and its required relationship to the authoritative proof context.
10. **Proof signature.** Verify the proof signature and reject an invalid or untrusted signature.
11. **D Owner ledger currentness.** Query or consume the D-authoritative currentness determination for the bound operation, target set, and namespace. F MUST NOT replace this step with a local counter comparison.
12. **Currentness status.** Map the resulting authoritative status and all preceding checks to exactly `VALID`, `INVALID`, or `UNKNOWN`.

### 4.2 Why the order is nonexchangeable

The checks are ordered because each establishes the context in which the next check has meaning:

- **Identity and binding precede numeric validation.** A generation value has no usable meaning without its Owner, namespace, operation, and target-set binding. Comparing a generation outside that namespace is meaningless.
- **Equality checks precede high-water interpretation.** The evidence generation must first be shown to refer to the same generation as the proof. A high-water bound applied to an unrelated value cannot validate the evidence.
- **Snapshot and anti-rollback checks precede signature acceptance as a positive basis.** The proof must identify the authoritative snapshot and anti-rollback context it claims to represent. A signature cannot make a semantically mismatched snapshot or namespace binding valid.
- **Signature verification precedes positive disclosure.** A proof with an unaccepted signature cannot authorize a positive currentness result.
- **D currentness is last.** The preceding checks establish the integrity and identity of the proof being evaluated. Only D's authoritative currentness determination can establish that the proof represents the latest applicable Fence. No local F comparison can upgrade an otherwise UNKNOWN result.

F MUST NOT reorder these checks in a way that allows a positive disclosure decision before the relevant identity, binding, equality, snapshot, anti-rollback, and signature checks have succeeded.

### 4.3 Failure mapping

| Condition | Runtime outcome | Required runtime behavior |
|---|---|---|
| Missing proof | `UNKNOWN` | Suppress affected content; do not use an old cache or Working Set entry as fallback. |
| D currentness query unavailable | `UNKNOWN` | Fail closed for affected content or return an unavailable result that discloses none of it. |
| Currentness status explicitly UNKNOWN | `UNKNOWN` | Suppress; do not infer currentness from generation order. |
| Anti-rollback cannot be verified | `UNKNOWN` | Quarantine affected entries and suppress disclosure. |
| Explicit STALE status | `INVALID` | Reject proof and suppress affected content. |
| Signature rejected | `INVALID` | Reject proof and suppress affected content. |
| D Owner, operation, target, namespace, or equality mismatch | `INVALID` | Reject proof and suppress affected content. |
| Proof generation greater than its corresponding namespace high-water | `INVALID` | Reject proof and suppress affected content. |
| Generation numerically less than or equal to high-water, with no D currentness result | `UNKNOWN` | Do not treat the bound as proof of latest applicability. |
| Partial cache/Working Set invalidation | `UNKNOWN` for affected namespace until reconciled | Quarantine the entire affected namespace or otherwise deny all affected entries until completeness is established. |
| Authority unreachable during hit, fill, restore, or final return | `UNKNOWN` | Do not serve, publish, or restore affected content. |
| Late completion after a Fence change | `INVALID` or `UNKNOWN`, according to the established evidence | Discard the completion; never publish the stale result. |

### 4.4 Fail-closed requirements

For every `INVALID` or `UNKNOWN` outcome, F MUST:

1. suppress the affected candidate, payload, evidence, cache entry, Working Set entry, or queued result;
2. prevent the affected content from entering fusion, reranking, activation, materialization, serialization, or G handoff;
3. cancel or quarantine affected in-flight work and fills where applicable;
4. avoid reporting an affected result as complete or current;
5. avoid disclosing protected identifiers, counts, scores, existence, or content through errors, omissions, traces, or metrics;
6. retain sufficient policy-safe operational information to diagnose the failed check without treating local diagnostic state as authoritative Fence evidence.

A bounded retry MAY be used to obtain missing authoritative state, provided the retry is read-only/idempotent, respects the request deadline and resource limits, and does not expose or reuse affected content while currentness remains UNKNOWN. Retry success MUST be based on a fresh authoritative result, not a cached positive result from an earlier Fence generation.

## 5. Out of scope and non-claims

This amendment is limited to F's runtime consumption and enforcement of Forget Fence state. It makes none of the following claims:

1. **No implementation claim.** It does not claim that BMCP 1.2.17, this amendment, or any listed runtime behavior has been implemented in any repository, branch, binary, service, or deployment.
2. **No current-version Owner approval claim.** It does not claim that the current version has been approved by Owner D, Owner F, Owner H, or any other Owner. The `approver` and `decision_date` retained in the metadata correspond only to the previous content-hash version identified by `approved_version` and do not apply to the current version; no approver or approval date applicable to the current version is supplied.
3. **No replacement of normative authority.** It does not supersede, amend, or replace the normative authority in `08-bmcp-protocol/`. Where the runtime consumer behavior depends on D-owned semantics, the applicable BMCP and D-owner contracts remain authoritative.
4. **No test-conformance claim.** It does not claim that runtime tests, schema tests, integration tests, or repository gates cover or pass the requirements in this document.
5. **No D issuance claim.** It does not claim that D has issued `forgetFenceCurrentnessProof`, accepted the proposed proof structure, confirmed its signature semantics, or exposed the required currentness query.
6. **No Storage evidence claim.** It does not claim that storage, indexes, projections, replicas, caches, or physical cleanup provide evidence of Forget completion or global erasure.
7. **No proof-authenticity claim.** It does not claim that a proof reference, digest, field set, snapshot, or signature is authentic merely because the runtime can parse it or because it conforms to a proposed schema.
8. **No physical-erasure claim.** Runtime suppression, invalidation, denial (including Event read denial), quarantine, or eviction does not establish physical deletion or global Forget completion.
9. **No schema-completeness claim.** The runtime requirements here do not establish that the BMCP schema additions, D owner-snapshot schema, membership-proof schema, or Forget evidence schema have been landed.
10. **No digest-domain assumption.** It does not define missing canonicalization or digest-domain rules and does not assume that `target_set_digest` and `lineage_manifest_digest` are interchangeable.
11. **No local currentness authority.** F does not own the ForgetFence namespace, its high-water, the latest-applicable-Fence decision, or the issuance and signing of the authoritative currentness proof.
12. **No approval-by-presence claim.** The existence of this document, its README index entry, or its inclusion in a repository commit would not by itself establish Owner acceptance or implementation conformance.

13. **No EventStore authority transfer.** This document does not transfer E's Event ingress, durable Event storage, compile-outbox processing or terminalization authority to F.

14. **No I authorization substitution.** A producer identity, ScopeRef, Event ID, cursor, local Runtime Session or cache key is not an I authorization decision.

15. **No implementation claim for outbox transitions.** The candidate state model in §2.5 is not evidence of a durable claim/lease implementation, terminalization, restart recovery or DLQ replay conformance.


Any required fact not supplied by the applicable authority remains `NOT_SUPPLIED`. Any verification not actually executed remains `NOT RUN`.

## 6. Change log

| Date | Source | Change |
|---|---|---|
| 2026-12-01 | BMCP 1.2.17 | Initial Phase 3.8.1-R runtime-side amendment defining F's normative consumption and enforcement of D-authoritative `ForgetFenceGeneration` and `forgetFenceCurrentnessProof` across activation, retrieval, scheduling, Working Set, and cache paths. Current version: Under-Review; Unverified; Non-Canonical. The metadata retains a historical design-stage approval record dated 2026-12-02 for the previous content-hash version identified by `approved_version`; it does not apply to the current version. §1.3 closure conditions and implementation remain unverified. |
| 2026-12-09 | Issue `#3121` | Closed §1.3 documentation-only repository-landing conditions on `release/2026-12-09` and linked the runtime convergence SSOT `fence-aware-runtime-preflight-and-sufficiency-convergence-contract.md`. Downstream schema/runtime implementation verification remains `NOT RUN`. |
