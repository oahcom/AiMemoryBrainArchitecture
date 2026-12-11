---
document_metadata:
  domain: memory-context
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
      last_verification_note: "Normative architecture convergence only; baseline implementation evidence is scoped explicitly in Section 6.6; PR CI reran only the baseline-listed tests whose exact names appear in the CI log, and no test absent from that log is claimed as CI-verified."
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
    normative_status: Normative
    canonical_conflict_status: None
    canonical_conflict_resolution: null
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: null
    en: "docs/en/06-memory-context/context-version-contract-convergence.md"
    zh-CN: "docs/zh-CN/06-memory-context/context-version-contract-convergence.md"
---

# Context Version Contract Convergence

**Scope:** #1870, #961, #1120, #1121, #1142, #1143, #1146, #2621.

## 0. Normative authority and document relationship

G owns the ContextVersion, ContextEntryVersion and ChangeSet domain contract.
I is the sole authority for authorization decisions, issuance of authorization evidence, and authoritative validity and revocation decisions for that evidence.
D owns authoritative canonical revision resolution and Forget currentness only.
Storage owns durable persistence, uniqueness enforcement, transactionality and recovery of committed state and idempotency records.

These responsibilities are distinct:

- **I:** decides whether a Principal may perform a specified operation as a specified Actor on a Context and Scope, issues the decision evidence, and remains authoritative for its validity and revocation.
- **D:** resolves exact canonical revision references and decides applicable Forget/currentness state. D does not issue or validate I authorization.
- **G:** defines Context data and commit semantics; checks required fields, shape, presence, bindings, equality predicates and rejection outcomes. G does not become the authority for I authorization or D canonical state.
- **Storage:** enforces durable uniqueness and atomic persistence. Storage does not redefine the logical authorization or lineage contract.

This document supplements `context-versioning.md` and `context-version-immutability-decision.md`. It is the controlling clarification for the clauses and historical coverage records explicitly identified here. Unrelated requirements in those documents remain in force. This document is paired with `context-version-contract-convergence.zh-CN.md` and mirrored under `docs/en/06-memory-context/context-version-contract-convergence.md` and `docs/zh-CN/06-memory-context/context-version-contract-convergence.md`.

Normative requirements in this document are **SPEC-DEFINED** unless an independent implementation verification record explicitly establishes otherwise. Section 6.6 records implementation status per entry and may classify entries as `IMPL-UNVERIFIED`; CI logs provide limited corroboration only for tests whose names explicitly appear in the logs. `IMPL-VERIFIED` remains defined in the status vocabulary below, but is not asserted for any Section 6.6 registration.

## 1. Normative status vocabulary

| Status | Meaning |
|---|---|
| SPEC-DEFINED | The normative requirement and its acceptance predicate are defined. This does not establish implementation state. |
| IMPL-VERIFIED | Implementation behavior has been independently verified against the stated predicate with reproducible evidence. In Section 6.6, this status is limited to the specific baseline test/evidence scope stated in each row; PR CI corroboration is limited to the baseline-listed test names explicitly present in the CI log and does not expand that evidence scope. |
| IMPL-UNVERIFIED | An implementation claim has not been established by sufficient current, reproducible evidence for the stated predicate. |
| SUPERSEDED | A historical statement has been replaced by an identified controlling requirement. The original statement and its evidence remain traceable. |

A deleted symbol, historical test name, issue closure, document approval, or type declaration is not by itself implementation evidence. An evidence record establishes only the behavior within its demonstrated scope.

## 2. Exact revision lineage

### 2.1 Typed immutable reference identity

Every committed ContextVersion and ContextEntryVersion MUST preserve the exact immutable source and evidence revisions from which its content and meaning are derived.

Every typed revision reference MUST identify, at minimum:

- authority/domain and reference kind;
- stable canonical source-object identity;
- exact immutable revision identity;
- owning ContextEntry identity;
- dependency role (`source` or `evidence`);
- applicable ForgetFence cursor/reference where required.

The logical reference model MUST distinguish at least:

- `ClaimRevisionRef`;
- `FactRevisionRef`;
- `MemoryVersionRef`;
- `DerivedArtifactRevisionRef`.

An opaque untyped identifier, mutable object identifier, current-head pointer, or rendered text without its canonical revision dependency is not an exact revision reference.

A reference MUST NOT be silently retyped, rebound to another source object, or upgraded from a mutable head to an asserted immutable revision.

### 2.2 Required reference types by Entry source

The required reference type is determined by the canonical origin of the content represented by the Entry. A ContextEntry MAY carry multiple references when its rendered content has multiple independent dependencies.

| Entry source/content dependency | Required reference |
|---|---|
| Content derived from a Claim revision | `ClaimRevisionRef` for the exact Claim revision |
| Content derived from an independent Fact revision | `FactRevisionRef` for the exact Fact revision |
| Content sourced from a Memory version | `MemoryVersionRef` for the exact Memory version |
| Content derived from a non-Memory artifact | `DerivedArtifactRevisionRef` for the exact artifact revision, plus its required upstream lineage closure |
| Content combining multiple source kinds | Every applicable typed reference in the rows above, with the complete dependency closure |

A `MemoryVersionRef` is mandatory for an Entry whose canonical source is a Memory version. It is not a substitute for an independent `FactRevisionRef`. Where a Memory version embeds Claim-derived content, the Entry MUST preserve the exact Claim revision dependency whenever that dependency is independently represented by the canonical source model; the Memory version reference alone MUST NOT be used to conceal a missing independent Claim revision.

A non-Memory derived artifact MUST be represented by `DerivedArtifactRevisionRef`. Its lineage MUST include the transitive upstream typed revision references required to reconstruct the artifact's semantic dependencies. The artifact reference alone is insufficient when its upstream dependencies are separately addressable canonical revisions.

The following baseline rejection rules apply. The complete rejection-code catalog is defined in Section 2.4:

- If an Entry has no source lineage at all, reject with `MISSING_ENTRY_LINEAGE`.
- If an Entry has lineage but omits a required reference type for its declared source/content dependency, reject with `MISSING_REQUIRED_LINEAGE_REFERENCE`.
- If a supplied reference is untyped or malformed, reject with `INVALID_LINEAGE_REFERENCE`.
- If the exact canonical revision cannot be resolved, reject with `SOURCE_REVISION_UNRESOLVED`.

`MISSING_REVISION_ID` is a distinct rejection category: the reference object is present, but its immutable revision identity is absent. It is not a subtype or alias of `INVALID_LINEAGE_REFERENCE`, which concerns an untyped, malformed or incorrectly typed reference.

A caller MUST NOT downgrade a missing required reference to an optional reference merely by changing a caller-supplied type label.

### 2.3 Authority boundary for lineage

**D owns authoritative canonical revision resolution and Forget currentness.** D resolves each exact canonical revision reference against authoritative canonical state and decides applicable Forget/currentness conditions.

**G owns lineage presence, shape and binding checks.** G MUST require all reference types mandated by Section 2.2, validate type and structural shape, bind each reference to its Entry and Context dependency identity, preserve the declared dependency closure, and reject missing or inconsistent bindings.

G MUST NOT invent a canonical revision, resolve a mutable head as a substitute for a pinned revision, or claim that structural validation proves D's canonical revision resolution or Forget/currentness decision.

I authorization is independent of D revision resolution. A successful D resolution MUST NOT be treated as I authorization, and an I authorization decision MUST NOT be treated as proof that a source revision is current or survives Forget.

### 2.4 Lineage and unavailable-disposition rejection catalog

The following catalog is authoritative for the lineage and governed-unavailable rejection categories in this document.

| Condition | Required rejection code |
|---|---|
| Entry has no source lineage | `MISSING_ENTRY_LINEAGE` |
| Required typed reference omitted for the Entry source | `MISSING_REQUIRED_LINEAGE_REFERENCE` |
| Reference exists but immutable revision identity is absent | `MISSING_REVISION_ID` |
| Reference untyped, malformed or retyped | `INVALID_LINEAGE_REFERENCE` |
| Exact canonical revision unresolved | `SOURCE_REVISION_UNRESOLVED` |
| Reference bound to a different Entry or Context dependency | `LINEAGE_BINDING_CONFLICT` |
| D currentness or Forget decision unavailable | `AUTHORITY_STATE_UNKNOWN` |
| The ChangeSet's canonical-source declaration for an Entry of a Section 2.2 typed source kind carries an immutable source-state declaration, issued by the responsible canonical authority, that formally declares the source unavailable under one of the Section 2.5 reasons, but the ChangeSet supplies no disposition | `UNAVAILABLE_DISPOSITION_MISSING`; an unresolved revision without that formal authority-issued unavailable declaration remains `SOURCE_REVISION_UNRESOLVED`, and absent ordinary lineage remains subject to the Section 2.4 lineage codes |
| Governed unavailable disposition has invalid structure or missing required fields, including an absent, malformed or unresolved `canonical_source_unavailable_declaration_ref` | `UNAVAILABLE_DISPOSITION_MALFORMED` |
| Authoritative D decision reference is absent, unresolved, or does not approve both the exact immutable unavailable-source declaration revision and the exact disposition identity/payload | `UNAVAILABLE_DECISION_REFERENCE_INVALID` |
| Required immutable audit fields are incomplete | `UNAVAILABLE_AUDIT_INCOMPLETE` |
| Disposition reason is not in the closed allowed-reason set | `UNAVAILABLE_REASON_NOT_ALLOWED` |
| Disposition is bound to an Entry other than the submitted Entry | `UNAVAILABLE_ENTRY_BINDING_CONFLICT` |

For ordinary lineage validation, all applicable checks MUST be evaluated and exactly one primary rejection code MUST be emitted using this fixed precedence, highest first: `MISSING_ENTRY_LINEAGE`, `MISSING_REQUIRED_LINEAGE_REFERENCE`, `INVALID_LINEAGE_REFERENCE`, `MISSING_REVISION_ID`, `SOURCE_REVISION_UNRESOLVED`, `LINEAGE_BINDING_CONFLICT`, then `AUTHORITY_STATE_UNKNOWN`. Independent checks MUST continue even when a higher-priority check fails; a check MAY be skipped only when its required input is absent or a prerequisite makes evaluation impossible, and such a skip MUST NOT replace the selected primary code.
The six `UNAVAILABLE_*` codes are submission-level rejection codes for validation failures in a governed unavailable disposition. They are distinct from `I_07_FAIL`, which is an aggregate review predicate and MUST NOT be used as a substitute for a specific submission rejection.

Any one of the six unavailable-disposition failures MUST reject the proposed ChangeSet. Such a failure MUST NOT be downgraded to ordinary lineage absence, treated as a valid unavailable-source exception, or accepted as successful disposition validation.

A rejection MUST leave the committed ContextVersion, Context head and durable idempotency outcome unchanged.

### 2.5 Governed unavailable disposition

The sole exception to requiring an ordinary source revision reference for an individual Entry is an explicit, typed, entry-scoped `GovernedUnavailableDisposition`.

The permitted reason codes are closed:

- `SOURCE_NOT_RETAINED_BY_AUTHORITY`: the responsible canonical authority has formally declared that the source revision is not retained;
- `SOURCE_WITHDRAWN_BEFORE_CAPTURE`: the responsible canonical authority has formally withdrawn the source before the Entry could pin it;
- `SOURCE_AUTHORITY_UNAVAILABLE`: the responsible canonical authority has issued a formal, bounded declaration that the source service is unavailable for this Entry's capture.

No other reason is permitted. In particular, timeout, caller convenience, missing input, unresolved revision, unknown source identity, failed authorization, failed Forget evaluation or implementation incompleteness is not an allowed reason.

**D is the sole approving authority** for this disposition because the exception concerns the authoritative canonical-source/Forget resolution boundary. The disposition MUST contain an immutable D decision reference. G validates the disposition's presence, shape, Entry binding and audit completeness; G MUST NOT self-approve it. I authorization remains separately required and cannot be waived by this disposition.

The exception applies to one identified Entry only. It MUST NOT be applied to an entire Context, ChangeSet, Session, Principal or batch by implication. Each affected Entry requires its own disposition record.

The `GovernedUnavailableDisposition` MUST be a typed object with the following complete field structure. All fields identified below as required MUST be present; null is permitted only where explicitly stated.

The required non-audit envelope fields are:

- `disposition_id`: a non-empty immutable identifier string, unique within its issuing authority's disposition namespace.
- `disposition_type`: the exact literal `GOVERNED_UNAVAILABLE`.
- `source_authority` and `source_domain`: non-empty immutable authority/domain identifiers matching the Entry's declared canonical source.
- `expected_reference_kind`: one typed reference kind permitted for that canonical source by Section 2.2.

The following dedicated validation fields are separate from the envelope and audit checks:

- `d_decision_ref`: a required immutable reference to the authoritative D decision; it MUST resolve to the decision approving both the exact unavailable-source declaration revision and this exact disposition.
- `canonical_source_unavailable_declaration_ref`: a required immutable typed `CanonicalSourceUnavailableDeclarationRef`; absence, malformed structure or an unresolved declaration revision MUST map to `UNAVAILABLE_DISPOSITION_MALFORMED`.
A `CanonicalSourceUnavailableDeclarationRef` MUST identify the literal reference kind `CanonicalSourceUnavailableDeclarationRef`, a stable immutable `declaration_id` and exact immutable `declaration_revision_id`, `issuer_authority_id`, `source_authority` and `source_domain`, the exact `canonical_source_id` and `expected_reference_kind`, a `reason_code` from the closed Section 2.5 allowed-reason set, and the exact `context_id`, `context_session_id`, `entry_id` and `entry_revision_id`. The referenced declaration MUST itself be immutable at that exact revision, issued by the identified authority, and bound to every listed source and submission identity; a mutable latest pointer or caller-authored assertion is invalid. The `GovernedUnavailableDisposition` MUST carry this exact reference. The immutable D decision resolved by `d_decision_ref` MUST explicitly approve both this exact declaration reference, including its revision, and the exact disposition identity, including `disposition_id` and payload digest; approval of either one alone is insufficient. A declaration reason outside the closed set or inconsistent with the disposition reason MUST map to `UNAVAILABLE_REASON_NOT_ALLOWED`; a declaration whose source or Context/Session/Entry bindings do not match the submitted Entry MUST map to `UNAVAILABLE_ENTRY_BINDING_CONFLICT`; a D decision that does not approve both exact objects MUST map to `UNAVAILABLE_DECISION_REFERENCE_INVALID`.
- `reason_code`: one exact enum value from `SOURCE_NOT_RETAINED_BY_AUTHORITY`, `SOURCE_WITHDRAWN_BEFORE_CAPTURE`, or `SOURCE_AUTHORITY_UNAVAILABLE`.
- `context_id`, `context_session_id`, `entry_id`, and `entry_revision_id`: required non-empty immutable identifiers binding the disposition to the exact submitted Context, Session, Entry and Entry revision. Each MUST equal the corresponding submitted identity.

The required `audit` object MUST contain all of these audit-only fields:

- `capture_time` and `decision_time`: required UTC RFC 3339 timestamps.
- `policy_epoch`: a required non-empty immutable policy-epoch identifier applicable to the D decision.
- `d_decision_outcome`: the exact enum value `APPROVED`; `d_decision_version`: a required immutable decision-version identifier.
- `approving_authority_id`: a required immutable identifier of the approving D authority.
- `scope_id` and `operation_id`: required immutable identifiers matching the submitted effective Scope and exact operation.
- `forget_fence_ref`: a required field containing the applicable immutable ForgetFence reference, or explicit null when no such reference applies.
- `payload_digest`: a required lowercase hexadecimal SHA-256 digest of the canonical disposition payload, computed with the digest field excluded.

The envelope fields are only `disposition_id`, `disposition_type`, `source_authority`, `source_domain`, and `expected_reference_kind`. The dedicated D-reference, reason and Entry-binding fields MUST be checked independently. The `audit` object and all its contents are audit-only; missing or invalid audit fields MUST map to `UNAVAILABLE_AUDIT_INCOMPLETE`, not to an envelope error.

G MUST map disposition validation failures to the specific `UNAVAILABLE_*` rejection code in Section 2.4:

- missing disposition → `UNAVAILABLE_DISPOSITION_MISSING`;
- invalid envelope structure or missing required envelope fields → `UNAVAILABLE_DISPOSITION_MALFORMED`;
- absent or unresolved authoritative D decision reference → `UNAVAILABLE_DECISION_REFERENCE_INVALID`;
- incomplete or invalid required audit fields → `UNAVAILABLE_AUDIT_INCOMPLETE`;
- reason outside the closed set → `UNAVAILABLE_REASON_NOT_ALLOWED`;
- missing or mismatched Context, Session, Entry or Entry-revision binding → `UNAVAILABLE_ENTRY_BINDING_CONFLICT`.

A disposition MUST NOT disguise an unresolved existing revision, a missing required typed reference when the source is available, a malformed or mismatched reference, an authorization failure, or a failed/unknown Forget decision. It MUST NOT create an implicit latest-reference fallback or post-commit repair path.

Disposition validation MUST follow this deterministic per-Entry algorithm: (1) determine whether the ChangeSet's canonical-source declaration contains the formal authority-issued unavailable declaration defined in Section 2.4; without it, use ordinary lineage validation and do not infer an exception request from an unresolved or missing source revision; if it is present but the disposition is absent, return `UNAVAILABLE_DISPOSITION_MISSING`; (2) validate the envelope against the complete non-audit envelope field list above; if it fails, return `UNAVAILABLE_DISPOSITION_MALFORMED` as the primary code and do not evaluate audit completeness; (3) independently evaluate D-reference, reason, and all Entry-binding presence/validity even if another check has failed, and require the disposition's `canonical_source_unavailable_declaration_ref` to be exactly identical to the unavailable declaration found in the ChangeSet's canonical-source declaration: `declaration_id`, `declaration_revision_id`, `issuer_authority_id`, `source_authority`, `source_domain`, `canonical_source_id`, `expected_reference_kind`, `reason_code`, `context_id`, `context_session_id`, `entry_id` and `entry_revision_id` MUST all match. The D decision MUST approve that same exact declaration reference/revision and the exact disposition identity/payload; a declaration-reference identity mismatch or D approval of a different declaration MUST map to `UNAVAILABLE_DECISION_REFERENCE_INVALID` as the primary code; (4) evaluate audit completeness only if the envelope passed. If multiple evaluated checks fail, emit exactly one primary code using precedence `UNAVAILABLE_DISPOSITION_MALFORMED`, `UNAVAILABLE_DECISION_REFERENCE_INVALID`, `UNAVAILABLE_REASON_NOT_ALLOWED`, `UNAVAILABLE_ENTRY_BINDING_CONFLICT`, then `UNAVAILABLE_AUDIT_INCOMPLETE`. Thus the same Entry MUST NOT emit both `UNAVAILABLE_DISPOSITION_MALFORMED` and `UNAVAILABLE_AUDIT_INCOMPLETE`, and one failure MUST NOT suppress the other dedicated D-reference/reason/Entry-binding checks.

**Status: SPEC-DEFINED.** This section resolves the lineage exception requirements under #1120 and #1121.

## 3. I-07 — immutable committed version and complete Entry lineage

I-07 supplements the decision in `context-version-immutability-decision.md`. It does not weaken or replace CVI-01 through CVI-08.

### 3.1 I-07.1 — immutable committed-version fields

A committed ContextVersion MUST be immutable in all fields covered by CVI-01..08, including at least:

- Context identity and Context Session ID;
- version identity, sequence and parent-version relationship (enforcing `Parent.context_id == Child.context_id` and `Child.sequence == Parent.sequence + 1` for every non-genesis version, plus resolved canonical Entry Scope containment `context.effective_scope ⊆ entry.scope_refs`);
- ordered Entry identities and Entry revision identities;
- Entry content, content digest, qualifiers and state;
- all typed source/evidence references and their dependency closure;
- canonical serialization profile and serialization profile version;
- snapshot reference and snapshot digest;
- delivery-relevant metadata and delivery binding;
- commit identity, commit attribution and commit time;
- policy/authorization decision references and applicable policy epoch;
- ForgetFence cursor references and currentness evidence captured for commit;
- immutable idempotency binding to the committed ChangeSet and resulting ContextVersion.

**Entry Scope provenance and V1 binding:** `ContextCandidate.scope_refs` MUST be resolved at admission from the relevant Claims embedded in the exact immutable canonical `MemoryVersion` named by `memory_version_id`; untrusted caller hints and mutable `Memory` metadata are not sources of authority. Commit MUST re-resolve that same version and verify the candidate Scope projection. `ContextEntryVersion` retains its frozen 16 fields and binds to the source only through its existing `memory_version_id`; the V1 Entry does not contain a `scope_refs` field. A committed Entry Scope set is therefore recovered by resolving its pinned `MemoryVersion` before enforcing `context.effective_scope ⊆ entry.scope_refs`. Inlining Scope into the V1 Entry or Snapshot is prohibited; it requires a separately versioned canonicalization profile (for example, V2).

The list is inclusive, not an allowance to mutate other fields that are semantically part of the committed version. Any attempted in-place mutation of a committed version MUST be rejected as `CONTEXT_VERSION_IMMUTABLE`.

### 3.2 I-07.2 — mandatory Entry lineage

Every Entry in a committed ContextVersion MUST satisfy Sections 2.1–2.4, including all required typed source/evidence references and dependency closure, or satisfy the narrowly scoped `GovernedUnavailableDisposition` in Section 2.5.

A missing required reference MUST NOT be excused by a disposition when the source is available and resolvable. A malformed reference, unresolved existing revision, authorization failure or failed/unknown Forget decision MUST reject the proposed ChangeSet.

Missing or malformed lineage MUST reject the entire proposed ChangeSet. Partial acceptance of an otherwise invalid Entry set is prohibited.

### 3.3 I-07.3 — successor-only correction

Corrections, replacements, removals, source-revision changes, metadata corrections and Forget invalidations MUST create a new authorized ChangeSet and successor ContextVersion.

They MUST NOT rewrite an existing committed version, alter its immutable fields, or retroactively replace its source/evidence references.

### 3.4 I-07.4 — deterministic review predicate

I-07 PASS requires every predicate below:

1. Every committed ContextVersion is immutable across all fields listed in Section 3.1 and all applicable CVI-01..08 fields.
2. Every committed Entry has all required typed source lineage under Section 2.2, or satisfies the entry-scoped governed unavailable disposition in Section 2.5.
3. Every supplied evidence reference MUST identify an exact immutable revision. The Section 2.5 governed unavailable disposition is an exception only to the ordinary source revision reference requirement; it MUST NOT waive, replace or satisfy any evidence reference requirement. This document defines no unavailable-evidence exception.
4. Every reference and every disposition remains bound to its declared source identity, Entry, Context and Context Session.
5. Missing required lineage, malformed references, unresolved existing revisions, failed authorization or failed/unknown Forget decisions reject the entire proposed commit; only the narrowly defined Section 2.5 disposition can satisfy its own unavailable-source exception.
6. Every correction, replacement, removal or invalidation follows the successor-only path in Section 3.3.
7. The committed version preserves all applicable CVI-01..08 invariants, including serialization, delivery, commit attribution/time and ForgetFence cursor references.

I-07 PASS explicitly includes **all CVI-01..08 acceptance predicates**. An I-07 PASS MUST NOT be interpreted as a partial CVI pass or as evidence that any implementation has passed those predicates.

Failure of any predicate is `I_07_FAIL`. The governed unavailable disposition is the sole narrowly scoped lineage exception; it never authorizes mutation of an existing version.

**Status: SPEC-DEFINED.**

## 4. I authorization and Actor binding

### 4.1 Authorization decision and seven mandatory bindings

Every committing ContextChangeSet MUST carry an immutable I-issued authorization decision reference/credential. The decision MUST bind all seven fields below to the exact proposed operation:

| Binding field | Required equality/binding | Missing, invalid or mismatched disposition |
|---|---|---|
| Authenticated Principal | Credential Principal equals the authenticated Principal that submits the commit | `AUTH_PRINCIPAL_MISMATCH` |
| Actor | ChangeSet ActorRef and VersionMetadata ActorRef both equal the decision ActorRef | `AUTH_ACTOR_MISMATCH` |
| Context | Decision Context ID equals ChangeSet and target Context ID | `AUTH_CONTEXT_MISMATCH` |
| Scope | Decision Scope equals the effective target Scope and ChangeSet Scope binding | `AUTH_SCOPE_MISMATCH` |
| Operation | Decision operation equals the exact permitted ChangeSet operation/family | `AUTH_OPERATION_MISMATCH` |
| Payload digest | Decision digest equals the canonical digest of the normalized ChangeSet payload | `AUTH_PAYLOAD_DIGEST_MISMATCH` |
| Policy epoch | Decision policy epoch equals the authoritative current policy epoch required for commit | `AUTH_POLICY_EPOCH_INVALID` |

Missing authorization decision evidence MUST be rejected as `AUTHORIZATION_DECISION_MISSING`. An unparseable, malformed or cryptographically invalid credential MUST be rejected as `AUTHORIZATION_CREDENTIAL_INVALID`. A credential whose authoritative validity has expired or been revoked MUST be rejected as `AUTHORIZATION_CREDENTIAL_INACTIVE`.

A caller-supplied policy epoch, matching integer fields, or a caller-asserted authorization boolean is not authorization evidence.

### 4.2 Principal, ActorRef and Permission semantics

These identities are not interchangeable:

- **Principal** is the authenticated security subject making the request. It may identify a human principal or a service/workload principal.
- **ActorRef** identifies the effective operation actor to which the committed ChangeSet is attributed. It is the actor on whose authority the operation is performed, not an arbitrary source author.
- **Permission** is the policy decision/result describing what operation the Principal/Actor is permitted to perform on the target Context/Scope. Permission is not an identity and MUST NOT be used as a Principal or ActorRef.

`ActorRef` MUST declare an actor kind:

- `HUMAN_OPERATION_ACTOR`;
- `SERVICE_OPERATION_ACTOR`;
- `DELEGATED_WORKLOAD_ACTOR`.

For a delegated workload, ActorRef MUST preserve the effective delegate and an immutable delegation reference binding the delegating Principal/Actor, the delegated workload and the permitted operation. Delegation MUST NOT silently replace the authenticated Principal.

A source author or provenance actor is a source-lineage attribute. It MUST NOT be substituted for the operation ActorRef unless the authorization decision explicitly identifies that same identity as the effective operation actor.

### 4.3 Authority and actor equality

I is the sole authority that issues the authorization decision and decides credential validity, expiry and revocation. The commit path MUST obtain or consume the authoritative I decision result before accepting the commit. G MUST NOT claim that field-shape validation constitutes signature verification or an I authorization decision.

D has no role in authorization issuance, signature verification, credential validity or revocation. D's authority is limited to authoritative canonical revision resolution and Forget currentness.

G MUST enforce these exact equalities:

`authenticated_principal == authorization_decision.principal`

`ChangeSet.actor_ref == authorization_decision.actor_ref`

`VersionMetadata.actor_ref == authorization_decision.actor_ref`

Therefore:

`ChangeSet.actor_ref == VersionMetadata.actor_ref`

G MUST also verify that the seven bindings in Section 4.1 are present, well-formed and internally consistent. I remains authoritative for whether the credential is active and valid. G rejects any missing, malformed, unbound or inconsistent evidence using the corresponding code in Section 4.1.

A commit MUST NOT proceed when I validity/revocation state is unavailable. It MUST fail closed as `AUTHORIZATION_STATE_UNKNOWN`; this is not a Section 2.5 lineage-unavailable exception.

**Status: SPEC-DEFINED.** This section resolves #1142.

## 5. Context, Session and Scope-scoped idempotency

### 5.1 Key and uniqueness model

The sole logical idempotency primary key and uniqueness scope MUST be:

`(principal, context_id, operation_family, caller_key)`

Cross-Context global unique indexing on `(principal, caller_key)` is **PROHIBITED** (Issue #3010): different Contexts/sessions owned by the same Principal MUST be permitted to use independent local monotonic caller keys (such as `turn-001`) without false cross-Context collisions. Isolation across Contexts is enforced by authenticating the Principal, authorizing the target `context_id` and Scope via I before ledger lookup, and scoping every lookup and replay strictly to the authorized `context_id` so records from another Context are never returned or disclosed.

The idempotency record MUST additionally store and bind:

- authenticated Principal;
- authorized ActorRef and any delegation reference;
- Context ID;
- Context Session ID;
- effective Scope identity and Scope binding revision;
- operation family and exact operation identity;
- caller key;
- canonical normalized payload digest;
- I authorization decision reference and policy epoch;
- exact committed ChangeSet identity;
- exact resulting ContextVersion identity;
- durable outcome and commit identity;
- `outcome_recorded_at`: a persisted, write-once UTC RFC 3339 timestamp, initially null on reservation and atomically set by Storage's authoritative clock on the first successful terminal transition (commit or abort); it MUST never be overwritten or reset by later retries, re-reservations, commits or aborts.
- `committed_outcome_recorded_at`: a persisted, write-once UTC RFC 3339 timestamp, initially null on reservation and atomically set by Storage's authoritative clock in the first successful commit transaction; it MUST never be overwritten or reset by retries or later transitions.
- immutable `retention_policy_version`, identifying the exact G-defined retention-policy version bound to this operation family.

A caller key MUST NOT be reinterpreted as a globally successful replay merely because a matching payload digest exists.

### 5.2 Mandatory lookup and replay order

The lookup order is normative and MUST be executed atomically with the Context-scoped uniqueness constraint:

1. Authenticate the Principal and obtain the I authorization decision for the exact target `context_id`, Scope, and operation.
2. Look up the Context-scoped primary key `(principal, context_id, operation_family, caller_key)`.
3. If no record exists, atomically reserve/insert the single primary-key record in Storage. A concurrent uniqueness conflict MUST restart the lookup from step 2.
4. If a record exists, verify that its stored `context_id` equals the incoming `context_id` (any storage-level cross-Context corruption or explicit mismatched replay reference MUST reject with `IDEMPOTENCY_CONTEXT_CONFLICT` without disclosing stored data) and compare every replay binding in Section 5.3 before returning the original result.
5. Return the original result only if all replay bindings match exactly.

Because `(principal, context_id, operation_family, caller_key)` is the sole uniqueness boundary, reusing a local key like `turn-001` in a distinct authorized Context creates an independent record rather than a conflict.

### 5.3 Replay predicate and rejection codes

A replay MUST verify all of the following:

| Replay binding | Required condition | Rejection code |
|---|---|---|
| Principal | Stored authenticated Principal equals incoming authenticated Principal | `IDEMPOTENCY_PRINCIPAL_MISMATCH` |
| Actor/delegation | Stored authorized ActorRef and delegation binding equal incoming decision binding | `IDEMPOTENCY_ACTOR_MISMATCH` |
| Context | Stored Context ID equals incoming Context ID | `IDEMPOTENCY_CONTEXT_CONFLICT` |
| Context Session | Stored Context Session ID equals incoming Context Session ID | `IDEMPOTENCY_SESSION_CONFLICT` |
| Scope | Stored effective Scope identity and binding revision equal incoming Scope binding | `IDEMPOTENCY_SCOPE_CONFLICT` |
| Operation | Stored operation family and exact operation identity equal incoming operation | `IDEMPOTENCY_OPERATION_CONFLICT` |
| Payload | Stored canonical normalized payload digest equals incoming digest | `IDEMPOTENCY_KEY_REUSE` |
| Authorization | Stored authorization decision is valid for this replay and all seven Section 4.1 bindings match | `IDEMPOTENCY_AUTHORIZATION_MISMATCH` |
| Result | Stored result is bound to the exact original ChangeSet and resulting ContextVersion | `IDEMPOTENCY_RESULT_BINDING_CONFLICT` |

Only a complete match permits replay of the original result.

The following outcomes are mandatory:

- Same Principal, same caller key, same Context, same Session, same Scope, same operation and same payload: replay the exact original result after authorization validation.
- Same Principal and caller key in a different authorized Context: create or replay an independent Context-scoped record (no cross-Context conflict); an explicit mismatched Context replay reference or storage-level cross-Context corruption MUST reject `IDEMPOTENCY_CONTEXT_CONFLICT`.
- Same Context but a different Session: reject `IDEMPOTENCY_SESSION_CONFLICT`.
- Same Context/Session but a different Scope binding: reject `IDEMPOTENCY_SCOPE_CONFLICT`.
- Same namespace but a different operation: reject `IDEMPOTENCY_OPERATION_CONFLICT`.
- Same operation identity but a different payload digest: reject `IDEMPOTENCY_KEY_REUSE`.

A conflict MUST NOT disclose or return another Context's version or Entries.

### 5.4 Durable persistence boundary

Storage owns durable ledger persistence, the Context-scoped uniqueness constraint, atomic reservation and commit, crash recovery and consistency between the idempotency record and the committed ContextVersion. Before commit, I MUST issue a commit-bound authorization attestation binding all seven Section 4.1 fields and the credential's current validity/revocation epoch; D MUST issue a commit-bound attestation binding every exact canonical revision and the current ForgetFence/currentness epoch. The Storage transaction that atomically persists the ChangeSet, resulting ContextVersion and committed idempotency outcome is the sole commit linearization point. Before writing any of them, that transaction MUST validate both attestations against the authoritative I and D version/epoch records; alternatively, it MUST hold unexpired authority-issued freeze/fencing leases from both I and D that prevent the corresponding credential/policy and canonical-revision/Forget state from changing until the transaction completes. Authority-state updates MUST serialize with this point: an update ordered before it makes validation fail, while an update ordered after it cannot retroactively invalidate the commit. A pre-transaction check without a transaction-bound version/epoch comparison or an active freeze is insufficient. If either attestation or fence is absent, expired, revoked, changed or cannot be confirmed, Storage MUST fail closed and leave the ChangeSet, ContextVersion and idempotency outcome unchanged. For I, a revoked or expired credential maps to `AUTHORIZATION_CREDENTIAL_INACTIVE`, an I policy-epoch mismatch to `AUTH_POLICY_EPOCH_INVALID`, and unavailable I state to `AUTHORIZATION_STATE_UNKNOWN`; for D, an exact canonical revision that no longer resolves maps to `SOURCE_REVISION_UNRESOLVED`, while changed or unconfirmable D currentness/Forget state maps to `AUTHORITY_STATE_UNKNOWN`.

G defines the logical key, lookup order, replay bindings and conflict semantics only. An in-memory map, process-local retry or non-atomic check-then-insert does not establish durable idempotency. G MUST own and publish an append-only immutable retention-policy registry with one active record per `operation_family`; each record MUST contain `operation_family`, `retention_policy_version`, a positive integer `policy_sequence`, and a positive integer `window_seconds`. G defines the window length in exact elapsed seconds; Storage MUST measure it from the applicable persisted UTC RFC 3339 outcome timestamp, and the expiration instant is that timestamp plus `window_seconds`. `retention_policy_version` MUST be a non-empty immutable identifier, and `policy_sequence` MUST increase strictly for each new version within an operation family; a published record MUST never be overwritten or reused. At initial reservation, Storage MUST persist the exact active `retention_policy_version` selected by G for that operation family; neither caller nor Storage may select, change or extend the window. Historical registry records MUST remain resolvable until no idempotency record references them. For an aborted record with no successful commit, expiration MUST use `outcome_recorded_at`; for a committed record, expiration MUST use `committed_outcome_recorded_at`, never an earlier abort timestamp. Lookup, replay, the last hit and the policy version current at lookup or cleanup MUST NOT alter either anchor or the expiration instant. An in-progress reservation MUST NOT expire. A policy-version upgrade MUST NOT retroactively change any existing record's expiration instant. Historical resolution MUST use the exact `(operation_family, retention_policy_version)` registry key; if that record cannot be resolved, cleanup MUST fail closed and MUST NOT substitute the current version, recompute the window or mark the record expired. Storage MUST retain the idempotency record, leave it unexpired, and block cleanup until governance/operator alignment restores the exact historical policy record. Once the applicable persisted timestamp plus `window_seconds` has been reached and the policy version resolves, Storage MUST atomically delete the expired idempotency record in one transaction. Expiration MUST NOT delete or cascade to the committed ChangeSet or ContextVersion. This specification only narrows retention semantics; `context-versioning.md` Section 12, line 188, `TO_VALIDATE: ... retry retention and contention` remains open and is not claimed as closed or validated by this document.

Every in-progress reservation MUST durably store an immutable `owner_id`, a unique immutable `lease_id`, a monotonically increasing `reservation_epoch`, and a Storage-generated UTC `lease_expires_at` on the single Context-scoped idempotency record. The initial lease duration and per-heartbeat renewal extension cap MUST be bounded and configured by Storage policy using Storage's authoritative UTC clock (replacing the superseded non-renewable 5-minute fixed cap); callers MUST NOT supply arbitrary expiry timestamps. While a reservation remains `in-progress` and its lease has not expired, the active owner MAY atomically **heartbeat-renew** `lease_expires_at` by matching its exact `(owner_id, lease_id, reservation_epoch)` in a single conditional Storage transaction; renewal keeps the same `owner_id`, `lease_id`, and `reservation_epoch`, prevents long-running legitimate operations from premature takeover, and MUST NOT reset or alter `outcome_recorded_at` or `committed_outcome_recorded_at`. An owner MAY commit or abort only while the reservation remains `in-progress`, its lease has not expired, and the record contains its exact `(owner_id, lease_id, reservation_epoch)`. A matching request encountering an unexpired `in-progress` reservation MUST NOT create a second reservation or return a successful replay; it MUST retry the normative lookup until the reservation commits, is aborted, or its lease expires. Recovery MAY take over only after `lease_expires_at` has been reached and no terminal outcome exists; takeover MUST execute in one atomic Storage transaction that verifies `in-progress` state and expiry, assigns a fresh `owner_id` and `lease_id`, increments `reservation_epoch`, and sets a new Storage-bounded `lease_expires_at`. Commit, abort, and heartbeat renewal serialize through the same atomic conditional Storage transaction boundary checking state and `(owner_id, lease_id, reservation_epoch)`. Commit and abort are mutually exclusive terminal transitions: an expired, superseded, or aborted owner MUST never commit even if it resumes later. Abort preserves the caller key, original replay bindings, `retention_policy_version`, and reservation history without resetting retention; subsequent re-reservation for the same Principal, Context, caller key, and exact replay bindings atomically transitions `aborted` back to `in-progress` with a fresh lease and incremented `reservation_epoch`.

Storage MUST persist both timestamps from initial reservation, each initially null. On the first successful atomic transition from in-progress to committed or aborted, Storage MUST set `outcome_recorded_at` exactly once using its authoritative UTC clock in the same transaction as the terminal state/outcome. On the first successful commit, including a commit after one or more abort/re-reservation cycles, Storage MUST additionally set `committed_outcome_recorded_at` exactly once in the same transaction that persists the ChangeSet, ContextVersion and committed idempotency outcome. Neither timestamp may ever be overwritten or reset; re-reservation MUST preserve both values, and a successful commit MUST NOT inherit an earlier abort timestamp as its success-retention anchor. Cleanup MAY expire an aborted record with no successful commit only after `outcome_recorded_at + window_seconds` has been reached; cleanup MAY expire a committed record only after `committed_outcome_recorded_at + window_seconds` has been reached. Cleanup MUST NOT use `outcome_recorded_at` to expire a committed record; a committed record missing `committed_outcome_recorded_at` MUST be retained and treated as a cleanup-blocking invariant violation. In either case, cleanup MUST wait until no reservation is in-progress and the exact persisted retention-policy version resolves; an in-progress retry MUST remain non-expiring. Thus a later successful commit receives a fresh success-retention window even when the earlier abort window has elapsed, while abort-only records continue to use their original abort anchor.

**Status: SPEC-DEFINED.** This section resolves #1143.

## 6. #961 — selection, budgets and coverage authority

### 6.1 Distinct normative concerns

The following are independent requirements and MUST NOT be conflated:

1. Candidate authority admission and eligibility.
2. Marginal-coverage scoring/ranking.
3. Candidate selection.
4. Entry-count budget.
5. Rendered-byte budget.
6. Omission reporting.
7. Sufficiency and coverage reporting.

Passing one concern MUST NOT be interpreted as passing another.

### 6.2 Authority admission

A candidate that requires authorization, Scope, Forget, temporal validity, environment or evidence decisions MUST have those decisions before it is treated as eligible for ranking or selection.

The responsible authority supplies its decision. I owns authorization; D owns canonical revision and Forget currentness; G validates required decision presence, shape, binding and admissibility in the Context contract.

Unknown, absent or malformed mandatory admission evidence MUST NOT be treated as approval. Marginal-coverage scoring MUST NOT override a failed or unknown hard admission condition.

This is a normative requirement. It does not claim that the current implementation performs hard-constraint admission.

### 6.3 Marginal coverage and ranking

Marginal-coverage scoring is a ranking concern. It evaluates the incremental coverage contribution of a candidate relative to the already selected set and the declared coverage dimensions.

A marginal-coverage score or ranking result MUST NOT be represented as proof that authorization, Forget, temporal validity, environment or required-evidence admission has passed.

The historical marginal-coverage evidence identified in Section 6.6 is retained only for that scoring concern. It MUST NOT be extended to prove hard-constraint admission or byte-budget enforcement.

### 6.4 Selection, budgets and omissions

The selection contract MUST account independently for:

- entry-count budget;
- rendered-byte budget;
- mandatory authority admission;
- ranking/selection objective;
- deterministic omission reasons.

A result that fits the entry-count budget but exceeds the rendered-byte budget is invalid. A result that fits both budgets but includes a candidate that failed mandatory admission is also invalid.

Selection MUST produce both the ordered selected candidate set and a deterministic omission set. Each omitted candidate MUST carry a reason distinguishing at least:

- hard-constraint rejection;
- entry-budget exclusion;
- byte-budget exclusion;
- zero marginal gain;
- other explicitly defined policy exclusion.

Silently discarding candidates is prohibited by this contract. This specification does not claim that the current implementation produces the required omission set or enforces the combined budgets.

### 6.5 Coverage matrix authority

The coverage matrix is an informative evidence index. It is not an implementation authority and is not a substitute for current, reproducible implementation evidence.

A coverage row MUST separate:

- the normative requirement;
- the implementation claim, if any;
- the exact evidence supporting that claim;
- the scope that evidence actually establishes;
- any unresolved or unverified portion.

A deleted function, module or test name MUST NOT be cited as evidence that a current implementation satisfies a requirement.

### 6.6 Historical coverage register: rows 91 and 94

The following register deliberately splits the historical statements. The source line numbers refer to `06-memory-context/context-implementation-coverage.md` at the reviewed baseline. They are identical in the English and Chinese registers.

| Historical source row | Retained statement/evidence | Unverified or superseded portion | Controlling replacement |
|---|---|---|---|
| `context-implementation-coverage.md:91` — ContextBudget boundary validation | The baseline coverage record marks `ContextBudget` entry-count and rendered-byte limits as `IMPLEMENTED` and names `entry_budget_error_reports_actual_candidate_count`, `byte_budget_error_reports_accumulated_rendered_bytes`, and `exact_entry_and_byte_budget_boundaries_succeed`. The baseline execution record at `context-implementation-coverage.md:160` also lists the 61 unit-test names and records the aggregate `61 passed; 0 failed` result for `cargo test -p memory-context`. Within that inventory, the three named tests support only their stated behaviors: reporting the actual candidate count on entry-budget failure, reporting accumulated rendered bytes on byte-budget failure, and success at the exact entry/byte boundaries. The aggregate result is not a per-test result map and does not prove the complete ContextBudget registration; that registration remains `IMPL-UNVERIFIED`. These tests do not establish selector-level byte-constrained candidate selection. | The three named tests provide limited evidence only for their respective error-reporting and exact-boundary behaviors. The complete ContextBudget registration and selector-level byte-constrained selection remain `IMPL-UNVERIFIED`. | Sections 6.1 and 6.4: entry-count and rendered-byte constraints remain independent; selection enforcement is a separate predicate. |
| `context-implementation-coverage.md:91` — BudgetVector dimensions | The baseline coverage record marks the six `BudgetVector` dimensions `tokens`, `relation_fan_out`, `provenance_depth`, `latency_micros`, `cpu_micros`, and `tier_entries`, together with typed `BudgetVectorError` carrying `actual`/`limit`, as `IMPLEMENTED` and identifies 10 tests. This registration is `IMPL-UNVERIFIED`: the baseline record does not provide per-test execution results. The PR CI log confirms only `dimensions_are_independent_so_satisfying_one_does_not_mask_another_overflow`, `an_exhausted_budget_of_zero_is_not_unbounded`, and `unlisted_tier_is_unbounded_while_a_listed_tier_is_capped`; these three passing tests are limited corroboration and do not verify the complete 10-test baseline registration or every stated behavior. | BudgetVector dimension accounting does not establish selector-level byte-constrained candidate choice. | Sections 6.1 and 6.4: vector budget dimensions and candidate-selection enforcement are separate concerns. |
| `context-implementation-coverage.md:91` — byte-constrained selection | No implementation verification is established for whether candidate selection chooses within the rendered-byte budget. | Byte-constrained selection remains `IMPL-UNVERIFIED`. Neither ContextBudget boundary tests nor BudgetVector dimension tests prove selector behavior. | Section 6.4: selection must independently enforce rendered-byte budget while producing selected and omitted candidate sets. |
| `context-implementation-coverage.md:94` — marginal coverage | The combined baseline registration lists 15 tests. The named tests map to these evidence categories and permitted scopes only: `hard_constraint_violation_excludes_candidate_before_ranking` → hard-constraint admission → historical pre-ranking exclusion category only; `excluded_candidates_consume_no_budget` → exclusion/budget accounting → historical no-budget-consumption category only; `subsequent_selection_scores_only_new_dimensions` → marginal-coverage scoring → historical incremental-dimension scoring category only; `selection_is_deterministic_across_repeated_calls` → determinism → historical repeatability category only. The combined registration provides no per-test execution results, so this marginal-coverage registration is `IMPL-UNVERIFIED`. | The four names identify historical test categories, not current implementation verification. The other tests among the 15 that are not individually mapped here are not evidence for this marginal-coverage registration; no test name alone establishes current behavior. | Section 6.3: marginal-coverage scoring is distinct from hard-constraint admission and budget enforcement; this registration makes no implementation claim. |
| `context-implementation-coverage.md:94` — hard-constraint admission | No current implementation evidence is established by the historical `select_candidates` or `selector.rs` names. Deleted symbols and historical test names are not implementation evidence. | Hard-constraint admission remains `IMPL-UNVERIFIED`. Any historical claim that those deleted symbols implement admission is `SUPERSEDED`. | Sections 6.2 and 6.4: authority admission is a separate mandatory predicate before ranking/selection. |

The three registrations derived from row 91 are independent statements with independent status assignments. The ContextBudget registration remains `IMPL-UNVERIFIED`, but its baseline evidence is not absent: `context-implementation-coverage.md:160` lists the 61 unit-test names and records the aggregate `61 passed; 0 failed` result for `cargo test -p memory-context`, including the three named ContextBudget tests mapped in the table above. That evidence supports only those tests' actual error-reporting and exact-boundary behaviors; it does not provide a per-test result map or establish the complete ContextBudget registration. The BudgetVector registration also remains `IMPL-UNVERIFIED` because its complete set of stated predicates is not established by the available evidence. Neither registration proves byte-constrained candidate selection, which independently remains `IMPL-UNVERIFIED`.

The retained row 91 BudgetVector evidence MUST remain traceable. The ContextBudget boundary-test evidence MUST remain traceable only within its stated boundary-validation scope. The marginal-coverage evidence associated with row 94 MUST remain traceable only within its actual scope. None of these evidence sets may be generalized to byte-constrained selection or hard-constraint admission.

The superseded portion of row 94 MUST NOT be represented as current implementation evidence. The absence of `select_candidates` or `selector.rs` does not prove that an alternative implementation exists.

Byte-constrained selection and hard-constraint admission remain `IMPL-UNVERIFIED`.

**Status: SPEC-DEFINED.** This section resolves #961.

## 7. Conformance predicates and non-claims

The normative conformance predicates are:

- exact typed source/evidence revisions and required upstream lineage survive Context commit, serialization, delivery and replay;
- each committed Entry has the reference types required by its source kind, or its own valid Section 2.5 disposition;
- committed ContextVersion fields covered by CVI-01..08 and Section 3.1 cannot be mutated;
- I authorization binds Principal, Actor, Context, Scope, Operation, payload digest and policy epoch;
- ChangeSet ActorRef and VersionMetadata ActorRef both equal the I decision ActorRef;
- idempotency uses the sole Context-scoped primary key `(principal, context_id, operation_family, caller_key)` (with no cross-Context global unique index), enforces renewable heartbeat lease fencing, and validates Context, Session, Scope and all other replay bindings;
- entry-count and rendered-byte budgets are independent constraints;
- hard admission, marginal coverage and omission reporting are distinct.

This document does not claim:

- that Rust implementation or tests satisfy any predicate beyond the limited baseline evidence scope expressly retained in Section 6.6;
- that I authorization issuance, cryptographic verification, validity or revocation has been delivered;
- that D canonical revision resolution or Forget currentness has been delivered;
- that G lineage validation, actor binding or rejection paths have been implemented;
- that Storage durable uniqueness, atomicity, persistence or recovery has been delivered;
- that byte-constrained selection or hard-constraint admission is implemented;
- that any production Context or Adapter activation is authorized.

Implementation verification status remains **Unverified**, except for the precisely scoped baseline evidence entries explicitly identified in Section 6.6.

## 8. Issue mapping

| Issue | Normative resolution |
|---|---|
| #961 | Sections 6.1–6.6: separate admission, marginal coverage, budgets, omissions and coverage evidence; preserve and split rows 91 and 94 |
| #1120 | Sections 2.1–2.5: exact typed Claim/Fact/Memory/DerivedArtifact revisions, upstream closure and D/G boundary |
| #1121 | Sections 2.2, 2.5 and 3: required Entry lineage, narrowly governed unavailable disposition and I-07 predicates |
| #1142 | Section 4: I-issued decision, seven binding fields, Principal/Actor/Permission semantics and exact Actor equalities |
| #1143 | Section 5: Context-scoped primary key (no cross-Context global unique index), lookup order, renewable heartbeat lease and Context/Session/Scope replay binding |
| #1146 | Authoritative Same-Context Parent Lineage Validation Contract (`BEGIN_ISSUE_1146_PARENT_LINEAGE_CONTRACT`): authoritative parent resolution, same-Context ownership, contiguous sequence, genesis rules, replay enforcement and zero-side-effect rejection |
| #1870 | Umbrella tracking only; this document does not claim closure of all consolidated children |

<!-- BEGIN_ISSUE_3125_C1_CONTRACT -->
## Fence-Checked MVCC Execution Contract (Issue #3125 Commit 1)

> **Provisional `#3116` Error-Code Notice**: Issue `#3116` (and its candidate PR `#3359`) has not yet been merged into the authoritative repository registry. All `#3116` error codes referenced below (`STALE_FENCE`, `BUDGET_EXCEEDED_FAIL`, `CAS_CONFLICT_ABORT`, `RECONCILE_UNRESOLVABLE_CONFLICT`, `MISSING_EXPECTED_BASE_VERSION`, `COMMIT_OUTCOME_UNKNOWN`) are **provisional/candidate mappings** pending `#3116` ratification. In particular, candidate PR `#3359` proposes canonicalizing `CAS_CONFLICT_ABORT` -> `VERSION_CONFLICT`, `BUDGET_EXCEEDED_FAIL` -> `BUDGET_EXCEEDED`, and legacy `STALE_FENCE_ABORT` -> `STALE_FENCE`.

### 1. Execution State Machine
- **Happy Path**: `INIT -> BASE_SNAPSHOT_LOADED -> BUDGET_EVALUATED -> EDITS_STAGED -> RECONCILED -> VERSION_COMMITTED`.
- **Dual-Version Tracking & CAS Operand Separation**:
  - `caller_base_ver`: validated from mandatory `expected_base_version` at `INIT` and strictly **immutable** across the entire request lifecycle; used as the fixed lineage anchor for three-way reconciliation (`D_head = delta(caller_base_ver -> attempt_head_ver)`).
  - `attempt_head_ver` and `attempt_fence_epoch`: authoritative head version and fence epoch observed at `BASE_SNAPSHOT_LOADED` for the current attempt `r` (`attempt_head_ver == caller_base_ver` when no concurrent advance occurred on `r = 0`; freshly reloaded head on each bounded retry `r > 0`).
  - **Commit CAS Operand**: the atomic commit CAS in `VERSION_COMMITTED` ALWAYS checks `live_storage_head == attempt_head_ver` (never comparing `live_storage_head` against stale `caller_base_ver` after a valid disjoint retry, and never mutating `caller_base_ver`).
- **Terminal `ABORTED` State (Zero Side Effects)**: Entered strictly on deterministic pre-commit rejection (missing/invalid `expected_base_version`, stale fence / forgotten ref, pinned-set budget overflow, unresolvable conflict, or retry exhaustion). Every transition to `ABORTED` MUST guarantee zero side effects (`No-Emit / No-Partial-Index / No-Leak-Lock`).
- **Isolated `OUTCOME_UNKNOWN` (`RECONCILIATION_REQUIRED`) State**: If durable commit acknowledgment is lost or indeterminate (`COMMIT_OUTCOME_UNKNOWN`), execution MUST transition to the distinct non-terminal `OUTCOME_UNKNOWN` (`RECONCILIATION_REQUIRED`) state—**NEVER** directly to `ABORTED`. Automatic `r+1` retry is strictly **PROHIBITED** in `OUTCOME_UNKNOWN`. Execution MUST query the durable commit log and idempotency receipt to establish authoritative durable state before converging unidirectionally to `VERSION_COMMITTED` (if durably committed) or `ABORTED` (only if proven uncommitted with zero side effects).

### 2. Mandatory Base Version & Anti-Resurrection Atomic Commit Check
- **Mandatory `expected_base_version` at `INIT`**: Every mutating request MUST supply an explicit, non-null, well-formed `expected_base_version`. If `expected_base_version` is absent, null, or malformed, execution MUST fail closed immediately at `INIT` to `ABORTED` with `MISSING_EXPECTED_BASE_VERSION` (provisional `#3116` candidate); the engine MUST NEVER degrade a CAS into an unconditional write or substitute the current head implicitly.
- **Anti-Resurrection (`no_forgotten_ref`)**: At `EDITS_STAGED`, `RECONCILED`, and inside the single-writer `VERSION_COMMITTED` transaction, the engine MUST enforce `no_forgotten_ref` (`forgotten_at_epoch <= current_fence_epoch` entries MUST NOT be referenced, reinserted, or pinned).
- **Atomic Dual-Guard Commit**: `VERSION_COMMITTED` MUST atomically verify both `live_storage_head == attempt_head_ver` (CAS on the current attempt's observed head, which equals `caller_base_ver` on `r = 0` or the reconciled disjoint head on `r > 0`) and non-advanced `forget_fence_epoch` within the same durable Storage transaction.
- If `forget_fence_epoch` has advanced or any forgotten entry is referenced, the transaction MUST abort to `ABORTED` and return `STALE_FENCE` (provisional `#3116` candidate code; supersedes legacy `STALE_FENCE_ABORT` per candidate PR `#3359`).

### 3. Deterministic Budget & Pinned Set
- `pinned_set` entries are non-evictable during budget enforcement.
- If `size(pinned_set) > budget`, execution MUST fail deterministically to `ABORTED` and return `BUDGET_EXCEEDED_FAIL` (provisional `#3116` candidate code; candidate PR `#3359` canonical name: `BUDGET_EXCEEDED`).
- Non-pinned eviction MUST follow the strict deterministic total-order 5-tuple tie-breaker:
  `(eviction_tier ASC, priority_score ASC, commit_watermark ASC, item_kind_rank ASC, canonical_item_id ASC)`.

### 4. Deterministic Three-Way Reconciliation, Bounded Retry & State-Transition Table
- **Formal Conflict Partial Order & Disjoint Resource Predicate**:
  - Let `D_head = delta(caller_base_ver -> attempt_head_ver)` be the authoritative committed operation set between immutable `caller_base_ver` and the current attempt's `attempt_head_ver`, and `D_req = original_ops` be the caller's proposed operation set.
  - For each operation `op`, define its canonical expanded conflict resource set `R(op) ⊆ { (entry_id, field_or_pin_domain, structural_slot) }` over each entry `E`'s finite canonical slot schema `Slots(E)` (`lifecycle`, every mutable `field:<name>`, `pin_eviction:membership`, and `structure:<slot>`) using mandatory expansion rules so exact set intersection `R(h) ∩ R(q) = ∅` is sound for every supported operation type:
    - **Entry deletion & lifecycle transitions**: Any delete, tombstone, forget, or lifecycle-state transition on `E` MUST expand to the full slot set `{ (E, d, s) | (d, s) ∈ Slots(E) }` (guaranteed non-empty intersection with every field, pin, eviction, or lifecycle mutation on `E`).
    - **Field mutations**: Updating a mutable field `f` of `E` emits `{ (E, field, f) }`, so distinct fields on `E` commute with each other while strictly intersecting any delete or lifecycle transition on `E`.
    - **Pin membership & eviction**: Any `pin(E)` or `unpin(E)` MUST emit the shared entry identity `(E, pin_eviction, membership)`; any `evict(E)` MUST expand to the full slot set `{ (E, d, s) | (d, s) ∈ Slots(E) }` (which includes `(E, pin_eviction, membership)` and every mutable field slot `(E, field, f)`, guaranteeing non-empty intersection with every concurrent field update, pin/unpin, or lifecycle mutation on `E`). Any `pinned_set` membership change, eviction, or budget-envelope mutation MUST also emit `(global, budget, pinned_set)`, guaranteeing pin-vs-evict and concurrent budget-envelope conflicts intersect.
    - **Fail-closed fallback**: Any structural or unmodeled operation MUST expand to full `Slots(E)` (or `(global, structure, all)` for global mutations) so exact intersection never produces a false disjoint classification.
  - Define the causal visibility partial order `<=_c`: `caller_base_ver <=_c attempt_head_ver` holds iff `D_head` is an exact, gap-free committed chain from `caller_base_ver` to `attempt_head_ver`:
    - **Disjoint & Commutative (`D_head ⊥ D_req`) — Reconcilable / Retry-Eligible**: Holds iff `caller_base_ver <=_c attempt_head_ver`, `∀ h ∈ D_head, q ∈ D_req: R(h) ∩ R(q) = ∅`, neither `D_head` nor `D_req` alters the other's `pinned_set` membership or budget-critical invariants, and no entry in `D_req` violates `no_forgotten_ref` at `attempt_fence_epoch`.
      - When `attempt_head_ver > caller_base_ver` is first observed with `D_head ⊥ D_req` and `r < max_retries`, execution triggers `RECONCILE_CONFLICT_RETRY` (`r := r + 1`), reloading `(attempt_head_ver, attempt_fence_epoch)` at `BASE_SNAPSHOT_LOADED` and re-evaluating budget/staging against the new head.
      - Once budget and staging succeed against that reloaded `attempt_head_ver` with `D_head ⊥ D_req` still holding and fence unchanged, execution advances from `EDITS_STAGED` to `RECONCILED` and commits via atomic CAS on `live_storage_head == attempt_head_ver`.
    - **Overlapping or Incomparable (`¬(D_head ⊥ D_req)`) — Non-Retryable Conflict**: Holds if `∃ h ∈ D_head, q ∈ D_req: R(h) ∩ R(q) ≠ ∅` (write-write, delete-update, or pin-evict conflict), or if `caller_base_ver` and `attempt_head_ver` are causally incomparable / missing delta history. MUST immediately transition to `ABORTED` with `RECONCILE_UNRESOLVABLE_CONFLICT` (zero retry).
- **Bounded Retry Limit**: Retry counter `r` initializes to `0` and is strictly bounded by an explicit `max_retries >= 0`. Exhausting `max_retries` on retryable head advances or CAS loss at `VERSION_COMMITTED` MUST transition to `ABORTED` and return `CAS_CONFLICT_ABORT` (provisional `#3116` candidate code; candidate PR `#3359` canonical name: `VERSION_CONFLICT`).
- **Pre-Commit Error-Selection Precedence (Highest First)**: When multiple pre-commit failure conditions co-occur on an attempt, emit exactly one primary `ABORTED` code in fixed order:
  1. `MISSING_EXPECTED_BASE_VERSION`
  2. `STALE_FENCE`
  3. `BUDGET_EXCEEDED_FAIL` (candidate `#3116` / PR `#3359`: `BUDGET_EXCEEDED`)
  4. `RECONCILE_UNRESOLVABLE_CONFLICT`
  5. `CAS_CONFLICT_ABORT` (candidate `#3116` / PR `#3359`: `VERSION_CONFLICT`)
- **Post-Submit Transport Indeterminacy Separation**: `COMMIT_OUTCOME_UNKNOWN` occurs exclusively after submitting the `RECONCILED` commit transaction when durable acknowledgment is lost or indeterminate. It is mutually exclusive with pre-commit rejections, MUST NOT be ranked as a pre-commit abort code, and MUST enter `OUTCOME_UNKNOWN` (`RECONCILIATION_REQUIRED`).

| Current State | Event / Guard Predicate | Next State | Deterministic Code / Outcome |
|---|---|---|---|
| `INIT` | `expected_base_version` absent, null, or malformed | `ABORTED` | `MISSING_EXPECTED_BASE_VERSION` |
| `INIT` | Valid `expected_base_version` captured as immutable `caller_base_ver` | `BASE_SNAPSHOT_LOADED` | Load `(attempt_head_ver, attempt_fence_epoch)` (`r = 0`) |
| `BASE_SNAPSHOT_LOADED` | `size(pinned_set) > budget` | `ABORTED` | `BUDGET_EXCEEDED_FAIL` (PR `#3359`: `BUDGET_EXCEEDED`) |
| `BASE_SNAPSHOT_LOADED` | Budget & deterministic 5-tuple eviction plan valid | `BUDGET_EVALUATED` | Proceed to staging |
| `BUDGET_EVALUATED` | Any staged op violates `no_forgotten_ref` at `attempt_fence_epoch` | `ABORTED` | `STALE_FENCE` |
| `BUDGET_EVALUATED` | All staged ops pass `no_forgotten_ref` | `EDITS_STAGED` | Proceed to reconciliation |
| `EDITS_STAGED` | `attempt_head_ver == caller_base_ver` and fence unchanged | `RECONCILED` | Direct commit candidate (CAS operand = `attempt_head_ver`) |
| `EDITS_STAGED` | `attempt_head_ver > caller_base_ver`, `D_head ⊥ D_req` verified on current reloaded `attempt_head_ver`, and fence unchanged | `RECONCILED` | Reconciled commit candidate (CAS operand = `attempt_head_ver`) |
| `EDITS_STAGED` | Head advanced beyond staged snapshot, `¬(D_head ⊥ D_req)` (overlapping or incomparable) | `ABORTED` | `RECONCILE_UNRESOLVABLE_CONFLICT` |
| `EDITS_STAGED` | Head advanced beyond staged snapshot, `D_head ⊥ D_req`, and `r < max_retries` | `BASE_SNAPSHOT_LOADED` | `RECONCILE_CONFLICT_RETRY` (`r := r + 1`; reload head/fence) |
| `EDITS_STAGED` | Head advanced beyond staged snapshot, `D_head ⊥ D_req`, and `r >= max_retries` | `ABORTED` | `CAS_CONFLICT_ABORT` (PR `#3359`: `VERSION_CONFLICT`) |
| `RECONCILED` | Commit TX detects fence advance or `no_forgotten_ref` violation | `ABORTED` | `STALE_FENCE` |
| `RECONCILED` | Commit TX CAS (`live_storage_head == attempt_head_ver`) fails and `r < max_retries` | `BASE_SNAPSHOT_LOADED` | `RECONCILE_CONFLICT_RETRY` (`r := r + 1`; reload head/fence) |
| `RECONCILED` | Commit TX CAS (`live_storage_head == attempt_head_ver`) fails and `r >= max_retries` | `ABORTED` | `CAS_CONFLICT_ABORT` (PR `#3359`: `VERSION_CONFLICT`) |
| `RECONCILED` | Commit TX succeeds durably | `VERSION_COMMITTED` | Authoritative commit receipt |
| `RECONCILED` | Commit TX acknowledgment lost / indeterminate | `OUTCOME_UNKNOWN` | `COMMIT_OUTCOME_UNKNOWN` (zero `r+1` auto-retry) |
| `OUTCOME_UNKNOWN` | Durable commit-log / idempotency receipt proves commit persisted | `VERSION_COMMITTED` | Replay authoritative committed result |
| `OUTCOME_UNKNOWN` | Durable commit-log / idempotency receipt proves no commit persisted | `ABORTED` | Proven zero-side-effect abort |

### 5. Zero-Side-Effect Abort & Prohibited Semantics
- Every transition to `ABORTED` MUST guarantee `No-Emit / No-Partial-Index / No-Leak-Lock`.
- `COMMIT_OUTCOME_UNKNOWN` MUST NOT transition directly to `ABORTED` before durable commit-log and idempotency-receipt verification proves non-commit.
- Implicit Last-Write-Wins (LWW) and silent auto-rebase are strictly **PROHIBITED**.

### 6. Pre-Closure Traceability Registration for Historical-Archive Phase-3 Addenda (GOV-DOC-001 / DM-02 / DM-14)
- Pursuant to `00-governance/document-scope-registry.yaml` (`historical-archive`, `DM-14` content freeze), the following 14 `06-memory-context/phase-3.*.md` files remain unmodified in-place as immutable historical records.
- Because predecessor Issues `#3118` and `#3121` remain open (`Pending Predecessor Closure`), YAML frontmatter `lifecycle.supersession.supersedes` and `effective_date` intentionally remain empty/`null` (`[]` / `null`) and **do not declare effective supersession yet**. Effective supersession in frontmatter may be activated only after both predecessor issues close:
  - `06-memory-context/phase-3.6-applied-forget-reconciliation-contract.md`
  - `06-memory-context/phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md`
  - `06-memory-context/phase-3.6.3-g-coc-durable-protocol-applied-boundary-acceptance.md`
  - `06-memory-context/phase-3.6.4-g-prepared-participant-gid-applied-acceptance.md`
  - `06-memory-context/phase-3.6.5-g-restore-reconciliation-consumer-acceptance.md`
  - `06-memory-context/phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md`
  - `06-memory-context/phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md`
  - `06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md`
  - `06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.zh-CN.md`
  - `06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md`
  - `06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.zh-CN.md`
  - `06-memory-context/phase-3.8.4-g-c-provider-outcome-consumer-review.md`
  - `06-memory-context/phase-3.8.5-g-storage-logical-serialization-topology-impact-review.md`
  - `06-memory-context/phase-3.8.6-g-review-storage-serialization-anchor.md`

#### 6.1 1:1 Clause Traceability Ledger (14 Phase-3 Files)

> **Predecessor Dependency Gate (Pending Predecessor Closure)**: The 1:1 clause traceability ledger for the 14 historical phase-3 documents below is a pre-closure traceability registration only; final folding and frontmatter supersession effectiveness remain gated on closing predecessor Issues #3118 and #3121 (`Pending Predecessor Closure`). This document does not claim predecessor closure or active frontmatter supersession.

| Clause ID | Source File & Section | Key Normative Clause | Disposition | Target / Superseding Anchor | Tracking Issue & Runtime Fail-Closed Code |
|---|---|---|---|---|---|
| `P3.6-01` | `phase-3.6-applied-forget-reconciliation-contract.md` §1–§3, Addendum #1–#3, CGH-APPLIED-1.0/1.1 | 6-stage Context delivery/Applied lifecycle (`Prepared` to `Execution Started`) and 13-condition Full Applied predicate requiring C/H/COC/I/D/Storage proofs (ACK/`COMMIT_WON` alone insufficient) | `DEFERRED` | Cross-owner Applied closure outside `#3125` MVCC commit path | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.6-02` | `phase-3.6-applied-forget-reconciliation-contract.md` §4, Addendum #4–#5 | Append-only historical Applied truth separated from recomputed current-use eligibility; late ACK cannot roll back newer `ContextVersion` | `DEFERRED` | Cross-owner Applied historical/current-use projection | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.6-03` | `phase-3.6-applied-forget-reconciliation-contract.md` §4, Addendum #4 | Same identity+digest idempotency vs. changed-digest conflict/quarantine; no Last-Write-Wins | `FOLDED` | §5.1–§5.3, Commit 1 §5 | N/A (`IDEMPOTENCY_KEY_REUSE`) |
| `P3.6-04` | `phase-3.6-applied-forget-reconciliation-contract.md` §5–§6, Addendum #7–#8 | Immediate deny tombstone on Forget/revocation; invalidate ContextVersion/ChangeSet/Snapshot/Delta/Delivery; `Context Remove != Canonical Forget` | `FOLDED` | §2.3, §3.1–§3.3, Commit 1 §2 | N/A (`STALE_FENCE` / `FORGET_BLOCKED`) |
| `P3.6-05` | `phase-3.6-applied-forget-reconciliation-contract.md` §7, Addendum #9 | Reconnect trust boundary: re-authenticate session, fetch I `PermissionEpoch` and D `ForgetFence`, reject stale Snapshot/Delta | `DEFERRED` | Reconnect/Adapter session reconciliation | `#1870` / `RECONCILE_REQUIRED` |
| `P3.6-06` | `phase-3.6-applied-forget-reconciliation-contract.md` §8–§10 | Legacy abort code (`STALE_FENCE_ABORT`) and unverified L3/L4 Applied claims (mapping provisional `#3116` candidate codes `BUDGET_EXCEEDED_FAIL` -> PR `#3359` `BUDGET_EXCEEDED` and `CAS_CONFLICT_ABORT` -> PR `#3359` `VERSION_CONFLICT`) | `DEFERRED` | Provisional `#3116` candidate codes (`STALE_FENCE`, `BUDGET_EXCEEDED_FAIL` / `BUDGET_EXCEEDED`, `CAS_CONFLICT_ABORT` / `VERSION_CONFLICT`) in Commit 1 §2–§4; §7 non-claims | `#3116` (pending ratification) |
| `P3.6.2-01` | `phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md` §1–§2 | JF-10/COC bridge is mandatory causal-order evidence for Full Applied, never sufficient alone; COC outage or stale owner high-water blocks promotion | `DEFERRED` | COC/JF-10 Applied bridge validation | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.6.2-02` | `phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md` §3–§4 | G does not own COC consensus, I receipt, D fence, Storage XID, C provider truth, or H crypto; multi-I-PolicyDomain atomicity blocked | `DEFERRED` | Cross-owner Applied & multi-domain closure | `#1870` / `AUTHORITY_STATE_UNKNOWN` |
| `P3.6.3-01` | `phase-3.6.3-g-coc-durable-protocol-applied-boundary-acceptance.md` Clauses 1–5 | COC durable protocol boundary: Full Applied requires C/H/I/D/Storage same-XID and `CausalOrderTerminalProof`; missing COC prefix or unresolved batch blocks | `DEFERRED` | COC durable protocol Applied consumer gate | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.6.4-01` | `phase-3.6.4-g-prepared-participant-gid-applied-acceptance.md` Clauses 1–6 | `PreparedParticipantRef` + `PreparedTransactionGID` + DB incarnation tuple binding; native XID is observation only; unresolved GID stays `UNKNOWN`/`IN_DOUBT` | `DEFERRED` | Storage same-GID Applied proof binding | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.6.5-01` | `phase-3.6.5-g-restore-reconciliation-consumer-acceptance.md` Body | `RestoreReconciliationReceipt` is not Full Applied or delivery permission; restored artifacts must reconcile to COC/I/D/Storage before serving | `DEFERRED` | Restore reconciliation & delivery gate | `#1870` / `RECONCILE_REQUIRED` |
| `P3.7-01` | `phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` §1–§3, §10.1 | G derivative registration with D (`ProducerWorkItemId`, direct/transitive lineage registration before visibility); `Context Remove != Canonical Forget` | `FOLDED` | §2.1–§2.3, §3.1–§3.3, Commit 1 §2 | N/A (`STALE_FENCE` / `MISSING_ENTRY_LINEAGE`) |
| `P3.7-02` | `phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` §4, §10.1–§10.2 | Delivery queue state machine (`Prepared -> Applied`) and D `ParticipantIntentRef` admission required before C provider submit | `DEFERRED` | Delivery queue & provider submit intent gate | `#1870` / `DELIVERY_GAP` |
| `P3.7-03` | `phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` §5–§6 | Recall candidate validation with D/I, budget/sufficiency selection without silent revision substitution, and Context/Entry/Delivery lifecycle split | `FOLDED` | §6.1–§6.4, Commit 1 §3 | N/A (`BUDGET_EXCEEDED_FAIL` / `SUFFICIENCY_INCOMPLETE`) |
| `P3.7-04` | `phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` §7, §10.3 | Restore/reconnect conjunctive manifest (Storage/COC/I/D/G proofs), no merged scalar high-water, nominal type separation (`ContextVersion` vs. `WorkingSet`) | `DEFERRED` | Multi-authority restore manifest verification | `#1870` / `RECONCILE_REQUIRED` |
| `P3.8.18-01` | `phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md` §1–§2 | H Unified 1.2.14 x `CSubmitOutcome` 1.0.1 Outcome x SideEffectStatus matrix; only `HANDOFF_ACCEPTED + PROVEN_OCCURRED` eligible; `UNKNOWN`/`IN_DOUBT` forbidden | `DEFERRED` | C/H Applied consumer outcome mapping | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.8.18-02` | `phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md` §3–§7 | 10-point exact join (`RequestDigest != ManagedRegion` digest), non-self-asserting callbacks, and supersession of Phase 3.8.4 H 1.2.8 / C 1.0.0 pins | `DEFERRED` | C/H full-path join & verifier closure | `#1870` / `AUTHORITY_STATE_UNKNOWN` |
| `P3.8.22-01` | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md` §1–§3 | Four non-interchangeable identities (`CProviderAttemptIdentity`, `HEvidenceIdentity`, `COCParticipantIdentity`, `GAppliedIdentityKey` excluding evidence digests) | `DEFERRED` | Durable G Applied ledger identity schema | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.8.22-02` | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md` §4–§6 | Immutable `AppliedEvidenceRevision`, changed-digest conflict/quarantine, no LWW, and `UNKNOWN`/`IN_DOUBT` crash recovery without `r+1` retry-as-new | `FOLDED` | §5.1–§5.3, Commit 1 §1 & §5 | N/A (`IDEMPOTENCY_KEY_REUSE` / `CAS_CONFLICT_ABORT`) |
| `P3.8.22-03` | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md` §7–§13 | `GRestoreFence` rollback resistance, Forget/revocation race vs. current-use projection, required G Applied fields, and SQLite reference model ceiling | `DEFERRED` | Production G Applied ledger & restore fence | `#1870` / `RECONCILE_REQUIRED` |
| `P3.8.22-ZH-01` | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.zh-CN.md` §4–§6 | Chinese peer of `AppliedEvidenceRevision` conflict/quarantine, no LWW, and `UNKNOWN`/`IN_DOUBT` no retry-as-new | `FOLDED` | §5.1–§5.3, Commit 1 §1 & §5 | N/A (`IDEMPOTENCY_KEY_REUSE` / `CAS_CONFLICT_ABORT`) |
| `P3.8.22-ZH-02` | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.zh-CN.md` §1–§3, §7–§13 | Chinese peer of 4-identity `GAppliedIdentityKey`, `GRestoreFence`, and SQLite reference model evidence ceiling | `DEFERRED` | Production G Applied ledger & restore fence | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.8.23-01` | `phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md` §2.2, §3 (`R-06-01`..`R-06-17`), §4.1–§4.3 | `build_context` 12-step total-order `ForgetFence` currentness check (`CURRENT`/`STALE`/`UNKNOWN`, `ProducerRegistrationHighWater` and `lineage_manifest_digest` non-substitution) | `DEFERRED` | BMCP 1.2.17 consumer currentness path | `#2621` / `STALE_FENCE` |
| `P3.8.23-02` | `phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md` §3.3–§3.6, §4.3 | Core fail-closed fence-advance and anti-resurrection invariant (stale/unknown fence blocks commit/visibility; no stale-snapshot fallback) | `FOLDED` | §2.3, §3.1, Commit 1 §2 | N/A (`STALE_FENCE`) |
| `P3.8.23-ZH-01` | `phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.zh-CN.md` §2.2, §3 (`R-06-01`..`R-06-17`), §4.1–§4.3 | Chinese peer of `build_context` 12-step `ForgetFence` currentness verification and non-substitution rules | `DEFERRED` | BMCP 1.2.17 consumer currentness path | `#2621` / `STALE_FENCE` |
| `P3.8.23-ZH-02` | `phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.zh-CN.md` §3.3–§3.6, §4.3 | Chinese peer of fail-closed fence-advance and no-stale-snapshot-fallback invariant | `FOLDED` | §2.3, §3.1, Commit 1 §2 | N/A (`STALE_FENCE`) |
| `P3.8.4-01` | `phase-3.8.4-g-c-provider-outcome-consumer-review.md` §1–§5 (H 1.2.8 / C 1.0.0 pins) | Historical H 1.2.8 / C 1.0.0 schema mapping pins | `SUPERSEDED` | `phase-3.8.18` (H 1.2.14 / C 1.0.1) & `phase-3.8.22` (H 1.2.15 / C 1.0.1); §7 non-claims | N/A |
| `P3.8.4-02` | `phase-3.8.4-g-c-provider-outcome-consumer-review.md` §1–§3 (G-owned invariants) | Five-value C outcome-to-Applied gating (`HANDOFF_ACCEPTED` necessary not sufficient; `UNKNOWN`/`IN_DOUBT` suppress; `RequestDigest != Region` digest) | `DEFERRED` | C/G Applied consumer gating | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.8.5-01` | `phase-3.8.5-g-storage-logical-serialization-topology-impact-review.md` §1–§4 | Only `COMMITTED_VISIBLE` canonical refs eligible (`PREPARED_HIDDEN` rejected); `ContextVersion` distinct from Storage/D/I/F cursors; `UNKNOWN` suppresses | `FOLDED` | §2.1–§2.3, §3.1–§3.2, §4.3, Commit 1 §2 | N/A (`AUTHORITY_STATE_UNKNOWN` / `SOURCE_REVISION_UNRESOLVED`) |
| `P3.8.6-01` | `phase-3.8.6-g-review-storage-serialization-anchor.md` Clauses 1–5 | Storage serialization anchor is physical D/Storage ordering only; `PREPARED_HIDDEN`/`UNKNOWN` excluded; fail closed on stale visibility pointer | `FOLDED` | §2.3, §3.1, Commit 1 §2 | N/A (`AUTHORITY_STATE_UNKNOWN` / `STALE_FENCE`) |
<!-- END_ISSUE_3125_C1_CONTRACT -->
<!-- BEGIN_ISSUE_1146_PARENT_LINEAGE_CONTRACT -->
## Authoritative Same-Context Parent Lineage Validation Contract (Issue #1146)

### 1. Non-Authority of Caller-Supplied `ContextHead`
`ContextHead` (`context_id`, `version`, `sequence`) is caller-constructible and **MUST NOT** be treated as authoritative proof of parent lineage. Checking only `head.context_id == change_set.context_id` and `head.version == change_set.base_version` is insufficient because a caller can construct a forged `ContextHead` for Context B referencing a `ContextVersion` that belongs to Context A.

### 2. Authoritative Parent Resolution & Four Mandatory Predicates
Before accepting any successor `ContextVersion` commit (or advancing any Context head or idempotency state), G MUST resolve the exact parent `ContextVersion` from the authoritative `ContextVersion` store (backed by Storage) and enforce all of the following predicates fail-closed:

1. **Authoritative Parent Existence (`PARENT_VERSION_NOT_FOUND`)**: For any successor commit (`new_sequence > 1`), `change_set.base_version` and `context_head.version` MUST be non-null and MUST resolve to an existing committed `ContextVersion` in the authoritative store.
2. **Same-Context Ownership (`CROSS_CONTEXT_PARENT_VERSION`)**: The resolved parent MUST satisfy `resolved_parent.context_id == change_set.context_id == context_head.context_id`. A parent version belonging to any other `context_id` MUST be rejected even when `context_head.version == change_set.base_version` and `context_head.context_id == change_set.context_id`.
3. **Contiguous Sequence & Three-Way Identity Binding (`PARENT_SEQUENCE_MISMATCH`, `HEAD_BASE_VERSION_MISMATCH`, `STALE_CONTEXT_HEAD`)**:
   - `resolved_parent.version_id == context_head.version == change_set.base_version`;
   - `resolved_parent.sequence == context_head.sequence`;
   - `resolved_parent.sequence + 1 == new_version.sequence`;
   - `resolved_parent.version_id` MUST equal the authoritative current head version of `change_set.context_id` (`STALE_CONTEXT_HEAD` on mismatch).
4. **Genesis Invariant (`INVALID_GENESIS_PARENT`)**: For an initial ContextVersion (`new_sequence == 1`), `parent_version_id` MUST be `null`, `change_set.base_version` MUST be `null`, `context_head` MUST be empty (`version == null`, `sequence == 0`), and no prior committed version may exist for `change_set.context_id`.

### 3. Deserialization, Durable Replay & Recovery Enforcement
The same-Context parent ownership (`parent.context_id == child.context_id`), parent existence, contiguous sequence (`parent.sequence + 1 == child.sequence`), and genesis (`sequence == 1 => parent_version_id == null`) invariants MUST be enforced on deserialization, durable replay, and crash recovery—not only inside in-memory constructors. Any corrupted or spliced cross-Context lineage encountered during replay MUST fail closed and MUST NOT expose a Context head.

### 4. Zero Side Effects on Rejection & Authority Boundary
- Any rejection under this contract MUST NOT advance any `ContextHead`, emit a new `ContextVersion`, or mutate idempotency state.
- **Normative Status**: `SPEC-DEFINED` (backed by Pure-Arch executable contract validator `scripts/ci/check_context_parent_lineage_contract.py` and adversarial test suite `scripts/ci/test_context_parent_lineage_contract.py`, including red case `commit_rejects_parent_from_other_context`).
- **Authority Boundary**: This contract governs G's `ContextVersion` parent-lineage invariant and Storage's authoritative lookup boundary. It does not decide whether Context branching is allowed, does not authorize `crates/**` implementation/DDL changes, and does not transfer G's `ContextVersion` authority or I's authorization authority.
<!-- END_ISSUE_1146_PARENT_LINEAGE_CONTRACT -->
