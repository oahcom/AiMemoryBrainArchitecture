---
document_metadata:
  domain: "memory-compiler"
  role: "design-specification"
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: "Approved"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "1d6b182a523ae4bcef66a958971936ad2d6112d9b4515307166a6bc578099cee"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Applicable-To-Current-Version"
      evidence_reference:
        - "Owner E design-stage review 2026-12-02 (normative contract approved; implementation unverified)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: "2026-12-01"
      last_verification_note: "This document is a normative amendment converging the memory-compiler producer path onto BMCP 1.2.17; Owner approval not obtained; implementation not verified."
    usage_status: "Active"
    modification_status: "Modified"
  authority:
    canonical_status: "Non-Canonical"
    normative_status: "Normative"
    canonical_conflict_status: "None"
---

# Phase 3.8.7-E — BMCP 1.2.17 ProducerRegistrationHighWater Convergence (Memory Compiler)

## 1. Document identity and status

This document is a design-specification amendment for the E module (`memory-compiler`). Its subject is the producer-registration side of BMCP 1.2.17, specifically the typed `ProducerRegistrationHighWater` contract, its D-owned namespace and equality bindings, its sequence cutoff, and the obligations imposed on the compiler's producer `compile` path.

**Status:** Approved (Normative Design) / Unverified / Non-Canonical — approval is design-stage only and does not represent implementation or verification.

The terms MUST, MUST NOT, REQUIRED, SHALL, SHALL NOT, SHOULD, SHOULD NOT, and MAY are to be interpreted as RFC-2119 normative keywords. Unless a clause explicitly identifies another authority, MUST and MUST NOT in this document apply to the memory-compiler producer path, including its registration request handling, registration-result handling, and decisions to admit work for subsequent processing.

The semantic contract is authoritative for the obligations stated here. It does not define a callable D transport, endpoint, wire schema, or error-code vocabulary. The compiler consumes D-authoritative semantic operations. The transport through which those operations are invoked remains OPEN.

### 1.1 Closure conditions

This document counts as landed only when all of the following machine-checkable conditions are satisfied:

| Closure ID | Machine-checkable criterion | Required evidence |
|---|---|---|
| MC-CLOSE-01 | The producer registration request handling carries the stable `ProducerWorkItemId` and request digest used for idempotent resolution. | Compiler request type and `compile` call-site references. |
| MC-CLOSE-02 | Registration response handling represents the D-owned `ProducerRegistrationReceipt`, `ProducerRegistrationSequence`, `ProducerRegistryVersion`, and `ProducerRegistrationHighWater` as distinct typed or explicitly provenance-bound values. | Compiler response type and conversion implementation references. |
| MC-CLOSE-03 | Registration handling retains the D producer-registration namespace reference as `producer_registration_sequence_namespace_ref`; it does not derive this identity from another counter or namespace. | Compiler request/response binding references and namespace conformance cases. |
| MC-CLOSE-04 | The compiler validates the three-party namespace equality between proof, row, and snapshot, and the three-party Owner identity requirement. | Conformance cases MC-NS-01 and MC-NS-02. |
| MC-CLOSE-05 | The compiler's typed high-water conversion requires the complete four-field unique equality and the row-to-proof binding. | Conformance case MC-HW-01 and conversion implementation reference. |
| MC-CLOSE-06 | No producer-path conversion uses `admission_high_water` or `work_item_high_water` as a substitute for `producer_registration_high_water`. | Negative conformance cases MC-HW-02 and MC-HW-03, plus source-level search evidence. |
| MC-CLOSE-07 | The producer sequence cutoff uses one D-domain truth: `owner_local_sequence <= producer_registration_high_water`. | Conformance case MC-CUTOFF-01 and compile-path decision reference. |
| MC-CLOSE-08 | Registration is durably resolved before enqueue, lease acquisition, protected source dereference, or execution. | Conformance case MC-ORDER-01 and compile-path ordering references. |
| MC-CLOSE-09 | A definite present-field conflict produces `INVALID`, never `UNKNOWN`; missing authoritative material or genuinely undetermined verification remains `UNKNOWN`. | Conformance cases MC-RESULT-01 through MC-RESULT-04. |
| MC-CLOSE-10 | Failed or unresolved registration leaves the work item blocked and preserves the evidence required for same-identity recovery. | Conformance case MC-FAIL-01 and failure-state references. |
| MC-CLOSE-11 | The carrier statements identified in §2 that are marked `NOT STATED` have been replaced by explicit, verifiable producer-path requirements or implementation references. | Updated carrier line references for each previously unstated obligation. |
| MC-CLOSE-12 | Every conformance case introduced by this amendment has an explicit execution status; no case is represented as passed without recorded execution evidence. | Conformance table with case IDs and execution status. |

Until the relevant evidence exists, each criterion remains open. Merely adding this document does not satisfy the implementation or verification criteria.

## 2. Scope

This amendment inherits the producer-side obligations of BMCP 1.2.17 §§3–4. The following table records the existing memory-compiler carrier evidence. A cited line establishes only the proposition actually stated on that line; it does not establish that the complete 1.2.17 obligation is implemented.

| Obligation ID | 1.2.17 clause | One-sentence obligation | Carrier status in this module's existing text |
|---|---|---|---|
| MC-SCOPE-01 | §3.1 Definition | `ProducerRegistrationHighWater` MUST represent the D-owned ProducerWork Registration Ledger cutoff for the relevant Canonical Memory Authority and ForgetOperation context, and MUST remain distinct from every other counter domain. | `04-memory-compiler/compiler-state-and-producer-admission.md:251` — `D's ProducerWork RegistrationReceipt includes ProducerRegistrationSequence and ProducerRegistryVersion.` |
| MC-SCOPE-02 | §3.2 Namespace field | The compiler MUST retain the D-authoritative producer-registration namespace reference and MUST NOT derive or substitute it from another namespace. | NOT STATED |
| MC-SCOPE-03 | §3.3 Relationship to `owner_sequence_namespace` | The compiler MUST enforce equality of the proof, row, and snapshot namespace references and require D as the Owner in all three locations. | NOT STATED |
| MC-SCOPE-04 | §3.4 Snapshot and membership proof fields | The compiler MUST consume the snapshot and proof fields for the typed producer-registration counter and its namespace reference without fabricating an authoritative namespace identifier. | `04-memory-compiler/compiler-state-and-producer-admission.md:253` — `D InstallForgetFence captures ProducerRegistryVersion and ProducerRegistrationHighWater in the same durable linearization point` |
| MC-SCOPE-05 | §3.5 Unique equality | The compiler MUST derive the typed D counter only from the complete row/proof/snapshot equality and MUST NOT substitute generic admission or work-item high-water fields. | `04-memory-compiler/compiler-state-and-producer-admission.md:251` — `D's ProducerWork RegistrationReceipt includes ProducerRegistrationSequence and ProducerRegistryVersion.` |
| MC-SCOPE-06 | §3.6 Judgment table | The compiler MUST distinguish definite invalidity from missing or undetermined authoritative evidence and MUST never conceal a definite conflict as `UNKNOWN`. | NOT STATED |
| MC-SCOPE-07 | §3.7 Sequence cutoff | The compiler MUST use `owner_local_sequence <= producer_registration_high_water` as the single D-domain cutoff and MUST NOT maintain an independently acceptable generic cutoff. | `04-memory-compiler/compiler-state-and-producer-admission.md:112` — `D's Forget contract requires every work item admitted before the fence's producer-registration high-water mark to reach a durable terminal disposition.` |
| MC-SCOPE-08 | §4.1 Required namespace identity | The compiler MUST treat the producer-registration namespace as an identity binding, distinct from ForgetFence, I inventory, Storage, and generic admission namespaces. | NOT STATED |
| MC-SCOPE-09 | §4.2 Snapshot, proof and row binding | The compiler MUST validate all specified namespace, Owner, and high-water equalities before accepting the D producer-registration binding. | NOT STATED |
| MC-SCOPE-10 | §4.3 Judgment order | The compiler MUST apply the specified D-domain judgment order and reject definite conflicts before a successful signature result can establish validity. | NOT STATED |
| MC-SCOPE-11 | §4.4 Missing authoritative namespace material | The compiler MUST leave authority-dependent verification unavailable when D has not supplied the authoritative namespace identifier format, authority binding, and canonicalization rules. | `04-memory-compiler/compiler-state-and-producer-admission.md:297` — `**DECIDED by D:** ProducerClass/WorkItem distinction; RegisterProducerWork/InstallForgetFence shared ordering; immutable ProducerRegistryVersion + ProducerRegistrationHighWater;` |

### 2.1 Boundary of this amendment

The scope is restricted to the producer side of BMCP 1.2.17:

1. The nominal type and semantics of `ProducerRegistrationHighWater`.
2. D ProducerWork Registration Ledger namespace identity.
3. Namespace equality across the membership proof, admission row, and snapshot.
4. D Owner identity and unique high-water equality.
5. The D producer sequence cutoff.
6. The memory-compiler `compile` path's registration timing, rejection behavior, and fail-closed handling.

This amendment does not specify ForgetFenceGeneration currentness proof semantics beyond identifying the D producer-registration cutoff that registration must respect. It does not specify runtime activation or retrieval, context assembly, or the implementation responsibilities of other modules.

### 2.2 Existing producer-path baseline

The existing compiler documentation already states that a durable D Producer Registration Receipt precedes queue insertion, lease acquisition, protected source dereference, and execution. It also states that receipt resolution after a lost acknowledgement uses the same `ProducerWorkItemId` and digest, and that `UNKNOWN` blocks execution. These statements are existing carrier evidence, not proof that every new 1.2.17 type, namespace, equality, and judgment-order obligation has been implemented.

The compiler does not own the ProducerWork Registration Ledger. D owns the ledger and its sequence/high-water values. E MUST consume D's authoritative registration result and MUST NOT mint a registration receipt, registration sequence, registry version, or producer-registration high-water.

## 3. Normative requirements

The following clauses define the producer-side conformance contract. Each clause is a judgment over explicit input, predicate, result, and failure disposition.

### R-MC-01 — Nominal type separation

Given a producer registration result or snapshot containing a counter, the compiler MUST accept it as `ProducerRegistrationHighWater` only if its semantic provenance identifies the D ProducerWork Registration Ledger and its purpose is the producer-registration cutoff for the corresponding Canonical Memory Authority and ForgetOperation context.

A counter belonging to Generic Admission HighWater, `CanonicalCommitCursor`, `ForgetFenceGeneration`, `PermissionEpoch`, I `ProducerDomainInventoryEpoch`, or Storage Commit Position MUST NOT be accepted as this type.

If provenance cannot establish the D producer-registration domain, the compiler MUST reject the conversion as `INVALID` when a conflicting domain is explicitly identified, or preserve `UNKNOWN` when the authoritative provenance material is unavailable.

### R-MC-02 — Namespace identity validation

Given `producer_registration_sequence_namespace_ref`, the compiler MUST establish that the value is the D Owner-authoritatively registered ProducerWork Registration Ledger namespace identity bound to the relevant Canonical Memory Authority.

The predicate is identity binding, including the authoritative namespace, ledger, and authority relationship; non-emptiness, syntactic plausibility, or equality to an arbitrary caller-supplied string alone is insufficient.

If D has not supplied the formal namespace identifier format, authority binding, and canonicalization rules, the compiler MUST NOT treat a proposed namespace value as authoritative. Authority-dependent verification MUST remain unavailable (`UNKNOWN`).

The identifier encoding is `NOT_SUPPLIED` by BMCP 1.2.17. Any namespace string appearing in an implementation fixture or structural example MUST be explicitly labelled as a placeholder, not as an authoritative identifier.

### R-MC-03 — Three-party namespace equality

Given a D membership proof, a D admission row, and a D snapshot, the compiler MUST require:

```python
proof["owner_sequence_namespace"] \
    == row["owner_sequence_namespace"] \
    == snapshot["producer_registration_sequence_namespace_ref"]
```

If all three values are present and any pair differs, the result MUST be `INVALID`. If one or more required values are missing and no present-field conflict has already established invalidity, the result MUST be `UNKNOWN`.

Equality MUST be evaluated on the authoritative identity references, not on unrelated namespace strings or counters.

### R-MC-04 — Three-party Owner identity

Given the proof, row, and snapshot, the compiler MUST require:

```python
proof["owner_kind"] == "D"
row["owner_kind"] == "D"
snapshot["owner"] == "D"
```

If any present Owner identity is not `D`, the result MUST be `INVALID`. If a required Owner identity is absent and no definite conflict exists, the result MUST be `UNKNOWN`.

The compiler MUST NOT infer D ownership from a matching numeric counter, a matching namespace placeholder, or the caller's assertion.

### R-MC-05 — Typed decimal counter format

Given `producer_registration_high_water`, the compiler MUST accept the counter's representation only if it is a non-negative, canonical decimal string representing a D-owned monotonic counter.

The value MUST consist of decimal digits in canonical form. Negative representations, signs, whitespace, non-decimal characters, and non-canonical decimal representations MUST be rejected as `INVALID`.

A missing counter MUST produce `UNKNOWN` if no present-field conflict independently establishes `INVALID`.

The compiler MUST preserve the counter's type and provenance. Parsing a decimal string into an integer MUST NOT erase the D ledger identity or make the resulting integer interchangeable with another counter domain.

### R-MC-06 — Generic proof counter format

Given `proof["owner_high_water"]`, the compiler MUST validate that the generic proof-envelope counter is present and has the required non-negative canonical decimal representation before comparing it with the typed D value.

A present malformed or non-canonical generic counter MUST produce `INVALID`. A missing generic counter MUST produce `UNKNOWN` unless a separate present-field conflict already establishes `INVALID`.

The generic field's name MUST NOT be interpreted as proof that it belongs to the D producer-registration ledger. Its D meaning is established only by R-MC-07.

### R-MC-07 — Unique high-water equality

Given a D admission row, membership proof, and snapshot, the compiler MUST require the complete equality:

```python
row["owner_high_water"] \
    == proof["owner_high_water"] \
    == proof["producer_registration_high_water"] \
    == snapshot["owner_specific_high_waters"][
        "producer_registration_high_water"
    ]
```

Only after every required value is present, correctly typed, and equal MAY the compiler derive the typed `ProducerRegistrationHighWater` value for the producer path.

If all compared fields are present and any equality fails, the result MUST be `INVALID`. If required authoritative fields are missing and no present-field conflict exists, the result MUST be `UNKNOWN`.

Equal decimal strings never establish equal ledgers, equal provenance, or equal nominal types. Numeric equality is necessary for this binding but is not sufficient to establish its identity or authority.

### R-MC-08 — No generic high-water substitution

Given a D producer admission proof and snapshot, the compiler MUST use the `producer_registration_high_water` field in the D owner-specific high-water structure for the typed binding.

Neither of the following is a permitted substitute:

```python
proof["owner_high_water"] == snapshot["admission_high_water"]
```

```python
proof["owner_high_water"] == snapshot["work_item_high_water"]
```

A matching decimal value in either generic field MUST NOT satisfy R-MC-07. If the required producer-registration field is absent, the result MUST remain `UNKNOWN` unless another present-field conflict establishes `INVALID`.

### R-MC-09 — Single sequence cutoff truth

Given a D producer membership proof with `owner_local_sequence` and the uniquely bound `ProducerRegistrationHighWater`, the compiler MUST evaluate:

```python
owner_local_sequence <= producer_registration_high_water
```

The compiler MUST NOT maintain a second independently acceptable generic cutoff, nor accept `owner_high_water` as an independent cutoff truth.

If both values are present and the local sequence exceeds the typed producer-registration high-water, the membership cutoff judgment MUST be `INVALID`. If either required value is unavailable or cannot be authoritatively interpreted, the cutoff judgment MUST remain `UNKNOWN`.

The generic proof-envelope field `owner_high_water` participates only through the equality required by R-MC-07.

### R-MC-10 — Stable identity for registration

Given a producer `compile` request, the compiler MUST identify the logical work item using its stable `ProducerWorkItemId` and request digest before invoking D registration.

The registration operation MUST be idempotently resolvable by that same identity pair. Repeated processing of the same logical request MUST resolve the existing registration result rather than inventing a new identity to bypass a previous outcome.

If the stable identity or digest is unavailable, the compiler MUST reject the registration attempt before producer work is admitted.

### R-MC-11 — Registration precedes producer admission

Given a producer `compile` request that is eligible for D registration, the compiler MUST obtain and durably resolve the D Producer Registration Receipt and its associated registration identity before any of the following actions:

1. Queue insertion or enqueue.
2. Lease acquisition.
3. Protected source dereference.
4. Producer execution.

A successful local validation, a pending request, a transport acknowledgement without a resolved durable receipt, or an assumed registration result MUST NOT satisfy this requirement.

If the compiler cannot establish the durable D registration result, it MUST block the work item and MUST NOT perform any listed action.

### R-MC-12 — Registration and fence ordering

Given a registration operation concurrent with D's fence installation, the compiler MUST accept registration only according to D's authoritative serialization result.

The registration result MUST establish whether the work item was admitted before the captured producer-registration cutoff or was rejected/quarantined as post-fence work. The compiler MUST NOT independently order the registration against a locally reconstructed or independently maintained cutoff.

If D's ordering result is unavailable or unresolved, the compiler MUST block producer admission and preserve `UNKNOWN`; it MUST NOT assume that the registration preceded the fence.

### R-MC-13 — Registration rejection

Given an explicit D rejection, a definite invalid registration binding, or a definite producer-admission conflict, the compiler MUST reject the current producer `compile` admission.

The compiler MUST preserve the rejection and its associated evidence. It MUST NOT enqueue, lease, dereference protected source material, execute, stage, or publish work on the basis of the rejected registration.

A rejected registration MUST NOT be transformed into acceptance by retrying under a newly minted work-item identity.

### R-MC-14 — UNKNOWN versus INVALID

Given the result of a producer-registration judgment, the compiler MUST use `INVALID` for a definite conflict between present authoritative fields or an explicit authoritative rejection.

The compiler MUST use `UNKNOWN` when the required authoritative material is missing, currentness or authority cannot be established, proof is missing, or verification is genuinely undetermined.

The compiler MUST NOT convert `UNKNOWN` into `VALID`, and MUST NOT report a definite conflict as `UNKNOWN` merely because another field or verification step is unavailable.

Where a definite conflict and missing material coexist, the definite conflict MUST determine the result: `INVALID`.

### R-MC-15 — Signature verification cannot erase conflict

Given a membership proof and the results of the preceding identity, namespace, type, and equality checks, the compiler MUST establish that no definite conflict exists before allowing a successful signature verification result to contribute to a valid producer-admission judgment.

A successful signature verification MUST NOT override an invalid Owner identity, namespace mismatch, malformed counter, unique-equality mismatch, or sequence cutoff violation.

An explicit signature rejection MUST produce `INVALID`. A verifier result of `UNKNOWN` MUST remain `UNKNOWN` unless an already established definite conflict requires `INVALID`.

### R-MC-16 — Failure disposition and evidence preservation

Given any failed or unresolved producer registration judgment, the compiler MUST leave the work item in a blocked, non-admitted state.

It MUST retain, at minimum, the stable `ProducerWorkItemId`, request digest, registration request/result evidence, any D receipt or receipt-resolution evidence, the typed counter and namespace evidence actually received, the failed predicate, and the `UNKNOWN` or `INVALID` disposition.

The compiler MUST NOT proceed with enqueue, lease, protected source dereference, execution, staging, or publication while the registration result remains rejected or unresolved.

Recovery MUST re-resolve the same stable `ProducerWorkItemId` plus digest against D. The compiler MUST NOT mint a new identity to escape an unknown, rejected, or conflicting result.

### R-MC-17 — No compiler-minted D authority

Given any producer registration, cutoff, or receipt-resolution operation, the compiler MUST consume the D-authoritative semantic result and preserve its identity and provenance.

The compiler MUST NOT mint or locally advance a D Producer Registration Receipt, ProducerRegistrationSequence, ProducerRegistryVersion, ProducerRegistrationHighWater, or a replacement D namespace identity.

If the required D-authoritative result cannot be obtained, the compiler MUST fail closed with the disposition required by R-MC-14 and R-MC-16.

### R-MC-18 — Semantic operations and open transport

Given a compiler integration with D, the compiler MUST implement the semantic obligations in this document without assuming a particular callable endpoint, transport schema, wire error code, or serialization format not supplied by the authoritative contract.

The integration MUST preserve the semantic distinction between accepted, rejected, and unresolved registration outcomes. The absence of a specified transport MUST NOT be treated as successful registration.

If the semantic result cannot be established through the available operation, the compiler MUST block admission and retain the unresolved evidence.

## 4. Judgment order and failure handling

### 4.1 Required judgment order

The compiler's producer-admission judgment MUST follow the following order. The order is the D-domain judgment order inherited from BMCP 1.2.17 §4.3, expressed as compiler-side acceptance gates.

| Order | Check | Required predicate | Failure result |
|---:|---|---|---|
| 1 | Owner identity | Proof and row Owner are `D`; snapshot Owner is `D`. | Present mismatch: `INVALID`; missing identity: `UNKNOWN`. |
| 2 | Snapshot completeness and currentness availability | Required authoritative snapshot material is present and its authority-dependent status can be established. | Missing or unprovable material: `UNKNOWN`; definite conflicting material: `INVALID`. |
| 3 | Namespace identity | The namespace is the D-authoritative ProducerWork Registration Ledger identity bound to the relevant authority. | Present identity conflict: `INVALID`; unavailable authority material: `UNKNOWN`. |
| 4 | Typed counter format | `producer_registration_high_water` is a canonical non-negative decimal string. | Malformed or non-canonical present value: `INVALID`; missing value: `UNKNOWN`. |
| 5 | Generic counter format | `owner_high_water` is a canonical non-negative decimal string. | Malformed or non-canonical present value: `INVALID`; missing value: `UNKNOWN`. |
| 6 | Unique equality | Row, proof, typed proof value, and snapshot value satisfy R-MC-07. | Present inequality: `INVALID`; missing required value: `UNKNOWN`. |
| 7 | Sequence cutoff | `owner_local_sequence <= producer_registration_high_water`. | Present cutoff violation: `INVALID`; unavailable value: `UNKNOWN`. |
| 8 | Membership proof signature | The signature is accepted by the applicable verifier. | Explicit rejection: `INVALID`; undetermined verification: `UNKNOWN`. |
| 9 | Other admission bindings | Remaining required admission-row, proof, and snapshot bindings are satisfied. | Present conflict: `INVALID`; missing or undetermined evidence: `UNKNOWN`. |

A later successful check MUST NOT erase an earlier `INVALID`. In particular, a successful signature result cannot repair an identity, namespace, type, equality, or cutoff conflict.

### 4.2 Why the order cannot be commuted

The judgment order is semantically significant. The following adjacent dependencies are mandatory:

| Adjacent checks | Why the order cannot be commuted |
|---|---|
| 1 → 2: Owner identity before snapshot completeness/currentness | The compiler must first establish which Owner domain the snapshot purports to represent. Otherwise, missing or incomplete snapshot material could be attributed to the wrong authority domain, and an explicitly wrong Owner could be obscured as mere unavailability. |
| 2 → 3: Snapshot completeness/currentness before namespace identity | Namespace authority is meaningful only in the context of an authoritative snapshot. An incomplete or unavailable snapshot cannot establish that a namespace reference is the current D-owned identity for the relevant authority. |
| 3 → 4: Namespace identity before typed counter format | A syntactically valid decimal value does not identify its ledger. The compiler must establish the D producer-registration namespace before treating the counter as belonging to the D type domain. |
| 4 → 5: Typed counter format before generic counter format | The typed producer-registration value is the authoritative comparison target. Validating the generic envelope independently first cannot establish its D provenance or make it authoritative. |
| 5 → 6: Generic counter format before unique equality | Equality comparisons require well-formed operands. A malformed generic envelope value is a definite invalidity, not an equality success or a reason to fall back to another counter. |
| 6 → 7: Unique equality before sequence cutoff | The cutoff is meaningful only after the generic envelope value has been bound uniquely to the D producer-registration counter. Otherwise, a different ledger's numeric value could decide producer membership. |
| 7 → 8: Sequence cutoff before signature verification | A valid signature cannot make a sequence greater than the D cutoff eligible. Definite cutoff conflicts must be rejected before a successful signature can contribute to acceptance. |
| 8 → 9: Signature verification before remaining admission bindings | The signature check establishes proof authenticity only after the required identity, namespace, type, equality, and cutoff gates have passed. Remaining bindings are still mandatory; a successful signature cannot waive them. |

This ordering does not authorize the compiler to stop recording a definite conflict merely because a later check is unavailable. The overall result is `INVALID` whenever any definite conflict has been established. `UNKNOWN` is reserved for judgments that remain undetermined without a definite conflict.

### 4.3 Registration write ordering in the `compile` path

The producer `compile` path MUST use the following ordering:

1. Establish the stable `ProducerWorkItemId` and request digest.
2. Validate the locally available request prerequisites and determine whether the work is eligible to request D registration.
3. Submit the semantic registration operation to D.
4. Resolve the result by the same stable identity and digest until the result is durably established as accepted, explicitly rejected, or remains unresolved.
5. Validate the returned D registration identity and all applicable producer-side bindings.
6. Only after durable acceptance and required validation, allow queue insertion, lease acquisition, protected source dereference, or execution.

The registration write is a D-owned ledger operation. The compiler MUST NOT create a local substitute registration record and treat it as equivalent to the D receipt.

Where registration and fence installation race, D's shared serialization domain determines the outcome. The compiler MUST consume that outcome rather than infer an ordering from request timestamps, local queue order, retry order, or independently sampled counter values.

The existing compiler carrier states that the D receipt precedes enqueue, lease, source dereference, and execution. This amendment makes that ordering a normative `compile`-path requirement and adds the explicit type, namespace, equality, cutoff, and failure judgments required by BMCP 1.2.17.

### 4.4 Fail-closed state

When registration is explicitly rejected, invalid, or unresolved, the compiler MUST leave the work item in a blocked, non-admitted state.

The state MUST preserve the distinction between:

- `INVALID`: a definite conflict, malformed authoritative value, or explicit authoritative rejection.
- `UNKNOWN`: required authority material or proof is missing, authority cannot be established, or verification remains undetermined without a definite conflict.

The compiler MUST NOT:

- Enqueue the work item.
- Acquire a producer lease.
- Dereference protected source material.
- Execute producer work.
- Stage derived artifacts.
- Register downstream dependencies as if producer admission had succeeded.
- Request or claim a final publication outcome.
- Convert `UNKNOWN` into `VALID`.
- Convert a definite conflict into `UNKNOWN`.
- Delete or overwrite evidence of a rejected or unresolved registration.
- Mint a replacement work-item identity to avoid the existing registration outcome.

The blocked state is not a terminal completion disposition. A failed registration judgment does not establish that producer work was completed, abandoned, or durably reconciled.

### 4.5 Evidence retention

For every rejected or unresolved registration attempt, the compiler MUST retain enough evidence to reproduce the judgment and resolve the same logical request.

At minimum, retained evidence MUST include:

| Evidence | Required content |
|---|---|
| Stable work identity | `ProducerWorkItemId` and request digest. |
| Request evidence | The semantic registration request and the identity under which it was submitted. |
| D response evidence | Any returned receipt, registration sequence, registry version, typed high-water, namespace reference, rejection evidence, or unresolved response. |
| Snapshot evidence | The snapshot identity/version and the producer-registration high-water and namespace fields actually received. |
| Membership evidence | The proof fields and admission-row fields actually received, including Owner identity and namespace references. |
| Judgment evidence | The ordered checks, predicates, present-field conflicts, missing material, and final `UNKNOWN` or `INVALID` disposition. |
| Resolution evidence | Each receipt-resolution attempt and the result associated with the same identity and digest. |

The compiler MUST preserve received values without rewriting their provenance. It MUST NOT replace missing evidence with inferred values or normalize a conflicting value into an accepted value.

### 4.6 Recovery path

Recovery MUST use the original stable `ProducerWorkItemId` and request digest.

The compiler MUST re-resolve the D registration result using that identity pair. If D returns the original durable receipt, the compiler MAY resume the relevant validation gates using that receipt and the applicable authoritative material. If D returns an explicit rejection, the compiler MUST preserve the rejection. If D remains unable to determine the result, the compiler MUST remain blocked.

A retry MUST NOT mint a new work-item identity, registration sequence, registry version, receipt, namespace reference, or high-water value. A new identity is not a valid recovery strategy for an unknown, rejected, or conflicting registration.

Recovery does not itself establish admission. The work item may proceed only after the original identity has a durably resolved accepted D registration result and all applicable producer-side requirements have passed.

### 4.7 Conformance cases

The following cases define the minimum producer-side conformance suite for this amendment. They are specification requirements, not claims of execution.

| Case ID | Input or condition | Required result | Execution status |
|---|---|---|---|
| MC-NS-01 | Proof, row, and snapshot contain three present but unequal namespace references. | `INVALID`; no producer admission. | NOT RUN |
| MC-NS-02 | A non-empty namespace string is supplied without D authority, ledger identity, and authority binding. | `UNKNOWN`; no producer admission. | NOT RUN |
| MC-NS-03 | Proof, row, and snapshot namespace references are equal, but the value is only a structural placeholder and D's identifier format remains `NOT_SUPPLIED`. | `UNKNOWN`; equality alone does not establish authoritative identity. | NOT RUN |
| MC-OWNER-01 | Any present proof, row, or snapshot Owner identity is not `D`. | `INVALID`; no producer admission. | NOT RUN |
| MC-OWNER-02 | A required Owner identity is absent and no present conflict exists. | `UNKNOWN`; no producer admission. | NOT RUN |
| MC-HW-01 | All four high-water fields are present, canonical, D-bound, and equal. | Typed conversion is permitted, subject to all other checks. | NOT RUN |
| MC-HW-02 | `owner_high_water` equals `admission_high_water`, but differs from the typed producer-registration value. | `INVALID`; generic admission value cannot substitute. | NOT RUN |
| MC-HW-03 | `owner_high_water` equals `work_item_high_water`, but differs from the typed producer-registration value. | `INVALID`; work-item value cannot substitute. | NOT RUN |
| MC-HW-04 | Two fields contain equal decimal strings but have different or unestablished ledger provenance. | No type conversion; `INVALID` for a present identity conflict, otherwise `UNKNOWN`. | NOT RUN |
| MC-FMT-01 | `producer_registration_high_water` is non-decimal. | `INVALID`. | NOT RUN |
| MC-FMT-02 | `producer_registration_high_water` is negative or non-canonical. | `INVALID`. | NOT RUN |
| MC-FMT-03 | `owner_high_water` is malformed or non-canonical. | `INVALID`. | NOT RUN |
| MC-FMT-04 | A required typed or generic counter is missing, with no present conflict. | `UNKNOWN`. | NOT RUN |
| MC-CUTOFF-01 | `owner_local_sequence` is less than or equal to the uniquely bound typed producer-registration high-water. | Cutoff predicate passes; no independent generic cutoff is consulted. | NOT RUN |
| MC-CUTOFF-02 | `owner_local_sequence` exceeds the uniquely bound typed producer-registration high-water. | `INVALID`; no producer admission. | NOT RUN |
| MC-ORDER-01 | Enqueue, lease, protected source dereference, or execution is attempted before durable D receipt resolution. | The action is blocked. | NOT RUN |
| MC-ORDER-02 | Registration races fence installation and D's serialization outcome is unavailable. | `UNKNOWN`; work remains blocked. | NOT RUN |
| MC-RESULT-01 | A present namespace, Owner, counter, or equality conflict coexists with missing unrelated authoritative material. | `INVALID`, not `UNKNOWN`. | NOT RUN |
| MC-RESULT-02 | Required authoritative snapshot or proof material is absent and no definite conflict exists. | `UNKNOWN`. | NOT RUN |
| MC-RESULT-03 | Verifier returns `UNKNOWN` and no definite conflict exists. | `UNKNOWN`; no producer admission. | NOT RUN |
| MC-RESULT-04 | Verifier explicitly rejects the signature. | `INVALID`; no producer admission. | NOT RUN |
| MC-FAIL-01 | D registration acknowledgement is lost and resolution remains unavailable. | Preserve the same ID and digest; remain blocked; do not enqueue, lease, dereference, execute, stage, or publish. | NOT RUN |
| MC-FAIL-02 | Recovery is attempted after an unresolved or rejected registration. | Re-resolve the original ID and digest; minting a replacement identity is prohibited. | NOT RUN |

## 5. Out of scope and non-claims

1. **No implementation claim.** This document does not claim that BMCP 1.2.17 is implemented in `memory-compiler`, D, or any other module. Its normative requirements are not evidence of code changes or executable conformance.

2. **No Owner approval claim.** This document does not claim Owner approval, approval by D, or approval by the authority responsible for the canonical BMCP contract. Its lifecycle approval status remains Draft.

3. **No replacement of module 08 authority.** This document does not replace, supersede, amend by implication, or weaken the normative authority of module 08. Where module 08 owns an applicable authority or protocol decision, that authority remains controlling.

4. **No runtime test claim.** This document does not claim that runtime behavior is covered by tests or that any runtime test has passed. Every conformance case in §4.7 is marked `NOT RUN`.

5. **No D transport specification.** This document does not define a D endpoint, callable API, transport schema, wire serialization, or error-code set. Those details remain OPEN unless supplied by the responsible authority.

6. **No fabricated namespace identifier.** This document does not establish an authoritative D namespace URI or encoding. BMCP 1.2.17 states that the actual identifier syntax is `NOT_SUPPLIED`. Structural strings used in examples or fixtures are placeholders only.

7. **No Fence Generation currentness specification.** This document does not define the currentness proof semantics for `ForgetFenceGeneration`, nor does it replace the corresponding requirements in the owning protocol or authority modules.

8. **No runtime or context ownership transfer.** This document does not define runtime activation or retrieval, context assembly, global inventory completeness, Storage atomic realization, or other responsibilities owned by F, G, I, D, or Storage.

9. **No independent cutoff authority.** This document does not authorize E to establish a producer cutoff from local state, a generic admission counter, a work-item counter, a locally sampled value, or any counter outside the D ProducerWork Registration Ledger.

## 6. Change log

2026-12-01 — Normative producer-side amendment sourced from BMCP 1.2.17.
