---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: "ai-development"
  role: "decision-record"
  lifecycle:
    approval:
      decision_status: "Approved"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "51f6c45c82e43ec820647299354a621fb4e53aac536a7d44965d0d6499a4b32e"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "14-ai-development/adr/ADR-RUN-004-typed-engineering-memory.md"
        - "14-ai-development/adr/ADR-RUN-004-typed-engineering-memory.en.md"
        - "Owner B/D/H joint design-stage ADR approval 2026-12-02 (contract design frozen; implementation unauthorized & unverified)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "B/D/H joint design-stage ADR approval completed 2026-12-02 (contract design frozen); implementation remains unauthorized and Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Candidate"
    canonical_scope: "Proposed TypedEngineeringMemory data contract for AIMB and its adapter interoperability boundary."
    canonical_scope_id: "ai-development/typed-engineering-memory-contract"
    canonical_scope_keywords:
      - "TypedEngineeringMemory"
      - "typed-engineering-memory"
      - "engineering-memory"
      - "ADR-RUN-004"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
---

# ADR-RUN-004 — Typed Engineering Memory Contract

- **Status:** APPROVED — bounded joint Owner B/D/H design-stage approval on 2026-12-02 (USER-PRINCIPAL-DELEGATED); contract design frozen; implementation remains unauthorized and Unverified.
- **Date:** 2026-11-30
- **Work Item:** AID-2026-555
- **Risk:** R2 — normative data-contract design only; no implementation, storage migration, runtime integration, or CI modification is included.
- **Decision authority:** USER-PRINCIPAL-DELEGATED; records the bounded joint Owner B/D/H design-stage ADR approval dated 2026-12-02, authorizing only the freeze of the normative contract design. No implementation, storage migration, runtime integration, or CI modification is authorized; all implementation remains Unverified.
- **Related:** AID-2026-517; PR #1854; adapter `docs/architecture/engineering-memory-model.md`; adapter contract change #121.

## 1. Context

AIMB needs a typed engineering-memory contract that can represent durable engineering constraints, decisions, unresolved findings, execution history, reusable anti-patterns, and immutable repository/CI observations.

The existing `EngineeringMemory` type in `bmcp-protocol` is a legacy, MA-compatible data structure. PR #1854 added that legacy contract and its strict parser; it did not implement the proposed typed engineering-memory model.

The existing legacy structure contains:

| Field | Type | Meaning |
|---|---|---|
| `id` | `String` | Record identifier, UUID-shaped |
| `session_id` | `String` | Source session identifier |
| `work_item_id` | `Option<String>` | Optional work-item association; absent values remain compatible with `None` |
| `content` | `String` | Legacy content |
| `embedding` | `Option<Vec<f32>>` | Optional embedding |
| `metadata` | `serde_json::Value` | Opaque legacy metadata |
| `created_at` | `String` | Creation-time string |
| `access_count` | `i32` | Access counter |
| `last_accessed` | `String` | Last-access-time string |

The legacy parser rejects duplicate JSON keys, including nested duplicates, unknown root fields, wrong field types, invalid UUID shape, blank required strings, negative access counts, and empty or non-finite embeddings. Its digest is based on `SHA256(serde_json::to_vec(self))`.

The following implementation facts are relevant to compatibility:

- `bmcp-protocol` is a pure data crate.
- The existing public symbols are `EngineeringMemory`, `EngineeringMemoryError`, `parse_engineering_memory`, and `engineering_memory_digest`.
- The existing 14 integration tests for the legacy contract must remain intact.
- The legacy structure has no `memory_type`, `supersedes`, `repo`, base/head SHA, PR number, or CI-state fields.
- The adapter's typed engineering-memory model is documented separately and remains a proposed contract pending implementation review.
- The exact byte-level identity and digest rules in adapter change #121 must be checked during implementation alignment. This ADR does not claim that the proposed representation below is already byte-for-byte identical to that adapter document.

This ADR defines the typed contract and its compatibility boundary. It does not claim that the typed contract has been implemented.

## 2. Decision summary

Introduce a new `TypedEngineeringMemory` tagged-union contract alongside the legacy `EngineeringMemory` structure.

The contract has six business record types:

1. `invariant`
2. `ruling`
3. `open_finding`
4. `attempt_record`
5. `anti_pattern`
6. `exact_anchor`

The contract has a common envelope, a type-specific payload, deterministic payload hashing, strict validation, and explicit compatibility rules.

The following decisions are binding within this proposed contract:

- Legacy `EngineeringMemory` remains unchanged.
- Typed records are not represented by stuffing structured fields into legacy `metadata`.
- A legacy record is never automatically promoted to an authoritative typed record based on its text or metadata.
- Typed-to-legacy projection is permitted only as an explicitly lossy compatibility projection.
- The reverse projection is not an authoritative migration.
- An unresolved blocking finding must never disappear from a compiled role view.
- Exact anchors are immutable observations, not live pointers to current PR or CI state.
- Unknown or invalid typed data fails closed.

## 3. Type model

### 3.1 Common envelope

Every typed record contains the following envelope:

| Field | Type | Required | Constraint |
|---|---|---:|---|
| `record_id` | UUID string | Yes | Canonical lowercase UUID representation |
| `schema_version` | Integer | Yes | Exactly `1` for this ADR version |
| `work_item_id` | String | Yes | Non-empty after validation; no implicit default |
| `repo` | String | Yes | Canonical `owner/repository` form |
| `created_at` | String | Yes | Non-empty timestamp representation |
| `created_by_role` | Enum string | Yes | `Coordinator`, `Implementer`, `Reviewer`, `Owner`, or `System` |
| `source_event_id` | String | Yes | Non-empty source-event identity |
| `source_sha` | SHA string | Yes | Valid 40- or 64-character hexadecimal commit identifier |
| `payload_hash` | SHA-256 hex string | Yes | SHA-256 of the canonical payload representation |
| `lifecycle_state` | Enum string | Yes | `active`, `superseded`, `revoked`, or `closed` |
| `supersedes_record_id` | UUID string or null | No | References the record explicitly superseded by this record |

`work_item_id` is mandatory for typed records. The legacy optional `work_item_id` behavior does not carry over to the typed contract.

`repo` is mandatory and identifies the repository scope. It must not be inferred from the current working directory, the caller's default repository, or an unrelated session.

The envelope's `lifecycle_state` is distinct from any type-specific status field. For example, an `OpenFinding` has its own finding status; that status does not replace the envelope lifecycle state.

### 3.2 Invariant

An `Invariant` records a constraint that must remain true within its declared scope.

| Field | Type | Required | Constraint |
|---|---|---:|---|
| `invariant_key` | String | Yes | Stable, non-empty identity key |
| `statement` | String | Yes | Normative constraint statement |
| `scope` | String | Yes | Explicit applicability scope |
| `authority` | String | Yes | Authority source or authority class |
| `effective_from` | String | Yes | Effective-time representation |
| `severity` | Enum string | Yes | `info`, `warning`, `blocking`, or `critical` |

Identity key:

`(repo, work_item_id, invariant_key, authority)`

An invariant is not a conversational preference. It is a structured constraint with an explicit authority and scope.

### 3.3 Ruling

A `Ruling` records a decision and its rationale.

| Field | Type | Required | Constraint |
|---|---|---:|---|
| `ruling_key` | String | Yes | Stable, non-empty identity key |
| `decision` | String | Yes | Explicit decision text |
| `rationale` | String | Yes | Non-empty decision rationale |
| `scope` | String | Yes | Explicit applicability scope |
| `authority` | String | Yes | Authority source or authority class |
| `effective_from` | String | Yes | Effective-time representation |

Identity key:

`(repo, work_item_id, ruling_key, authority)`

A ruling does not become an Owner-approved ruling merely because a record says that its author role is `Owner`. Authority must be established by the surrounding authorization system.

### 3.4 OpenFinding

An `OpenFinding` records an unresolved or historically observed issue that requires explicit disposition.

| Field | Type | Required | Constraint |
|---|---|---:|---|
| `finding_id` | String | Yes | Stable finding identifier |
| `severity` | Enum string | Yes | `info`, `warning`, `blocking`, or `critical` |
| `category` | String | Yes | Finding category; `blocker` is represented here |
| `statement` | String | Yes | Concrete finding statement |
| `first_seen_sha` | SHA string | Yes | Commit at which the finding was first observed |
| `first_seen_at` | String | Yes | First-observed time |
| `status` | Enum string | Yes | `open`, `acknowledged`, `resolved`, `rejected`, or `superseded` |
| `close_verified_sha` | SHA string | Conditional | Required when status is `resolved` |
| `close_verified_at` | String | Conditional | Required when status is `resolved` |
| `verification_evidence_ref` | String | Conditional | Required when status is `resolved` |

Identity key:

`(repo, work_item_id, finding_id)`

A blocker is not a seventh business type. It is an `OpenFinding` whose category is `blocker` and whose severity is `blocking` (or `critical` when justified by the source).

A finding may not be marked `resolved` solely because an author says that it was fixed. A resolved finding requires all three closure fields: the verification SHA, verification time, and verification evidence reference.

For blocking or critical findings, the evidence must be independently verifiable. An implementation author's assertion alone is not sufficient closure evidence.

`rejected` means that the finding was explicitly rejected with an attributable disposition; it does not mean that the finding was silently discarded. `superseded` requires an explicit successor relationship.

### 3.5 AttemptRecord

An `AttemptRecord` records a bounded execution or engineering attempt.

| Field | Type | Required | Constraint |
|---|---|---:|---|
| `attempt_id` | String | Yes | Stable attempt identifier |
| `role` | String | Yes | Role responsible for the attempt |
| `action` | String | Yes | Explicit action performed or attempted |
| `input_anchor` | String | Yes | Input identity or immutable input reference |
| `result` | Enum string | Yes | `succeeded`, `failed`, `incomplete`, or `cancelled` |
| `error_fingerprint` | String | No | Stable fingerprint for a failure mode |
| `started_at` | String | Yes | Attempt start time |
| `ended_at` | String | Yes | Attempt end time |
| `artifact_refs` | Array of strings | Yes | References to produced evidence or artifacts |
| `related_finding_ids` | Array of strings | Yes | Related finding identifiers; may be empty |

Identity key:

`(repo, work_item_id, attempt_id)`

An attempt record describes what was actually attempted and observed. It must not convert a proposed action into a completed action or infer success from message delivery.

### 3.6 AntiPattern

An `AntiPattern` records a reusable rule for avoiding a known failure mode.

| Field | Type | Required | Constraint |
|---|---|---:|---|
| `pattern_id` | String | Yes | Stable pattern identifier |
| `error_fingerprint` | String | Yes | Non-empty failure fingerprint |
| `symptom` | String | Yes | Observable symptom |
| `known_cause` | String | Yes | Known or explicitly qualified cause |
| `avoidance_rule` | String | Yes | Actionable avoidance rule |
| `source_attempt_ids` | Array of strings | Yes | At least one source attempt |
| `confidence` | Enum string | Yes | `low`, `medium`, or `high` |
| `status` | Enum string | Yes | `active`, `superseded`, or `rejected` |

Identity key:

`(repo, error_fingerprint)`

An anti-pattern must be grounded in at least one source attempt. A speculative warning without a source attempt is not an authoritative anti-pattern.

### 3.7 ExactAnchor

An `ExactAnchor` records an immutable observation of a specific pull-request head and its verification context.

| Field | Type | Required | Constraint |
|---|---|---:|---|
| `pr_number` | Positive integer | Yes | Pull-request number |
| `base_sha` | SHA string | Yes | Exact base commit |
| `head_sha` | SHA string | Yes | Exact head commit |
| `ci_state` | Enum string | Yes | `pending`, `pass`, `fail`, `incomplete`, or `cancelled` |
| `observed_at` | String | Yes | Observation time |
| `checks_digest` | SHA-256 hex string | Yes | Digest of the observed check set |
| `merge_state` | String or null | No | Observed merge state |
| `merge_commit_sha` | SHA string or null | No | Merge commit when observed and available |

The repository scope is supplied by the common envelope.

Identity key:

`(repo, pr_number, base_sha, head_sha)`

An `ExactAnchor` is an immutable snapshot. It does not mean that the PR is still at that head, that CI is still in the same state, or that the branch remains mergeable.

`pending`, `incomplete`, and `cancelled` are not `pass`. A later observation creates a new anchor; it does not mutate the earlier observation.

The adapter model's `anchor` concept maps to `ExactAnchor`. This ADR does not introduce a second business type named `Anchor`.

## 4. Canonical representation and digest rules

### 4.1 Canonical JSON

Typed payload hashing uses the following canonical JSON rules:

1. Object keys are sorted lexicographically.
2. Array order is preserved.
3. Encoding is UTF-8.
4. No insignificant whitespace is emitted.
5. No implicit trimming, case folding, or Unicode normalization is performed.
6. Non-finite numeric values (`NaN`, positive infinity, negative infinity) are rejected.
7. Optional fields use the contract's explicit null representation; an implementation must not silently switch between omitted and null representations.
8. Strings are serialized using the canonical JSON escaping rules of the selected implementation, and cross-language implementations must pass shared test vectors.

The canonicalization contract must be implemented explicitly. Default serializer output is not, by itself, proof of cross-language canonical equivalence.

### 4.2 Payload hash

`payload_hash` is:

`SHA256(canonical_json(payload))`

The payload is the type-specific payload only. The common envelope is not included in this payload hash.

### 4.3 Full-record digest

The full-record digest is:

`SHA256(canonical_json(record))`

The canonical record includes the envelope, record type, payload, and `payload_hash`. It does not include a separate self-referential full-record digest field.

### 4.4 Relationship to the legacy digest

The legacy `engineering_memory_digest` remains unchanged and continues to hash the legacy `EngineeringMemory` serialization.

The typed contract must expose a separate typed digest API. It must not silently redefine the existing legacy digest or claim that the two digest preimages are equivalent.

The SHA-256 algorithm is reused; the canonical preimage is not.

## 5. Metadata and compatibility

### 5.1 Legacy metadata

The legacy `metadata: serde_json::Value` remains an opaque compatibility field.

Typed records must not be encoded by placing typed payloads, authority declarations, lifecycle states, or identity keys into legacy metadata.

A typed implementation must not reinterpret arbitrary legacy metadata as a typed schema.

### 5.2 Typed-to-legacy projection

A typed record may be projected into a legacy `EngineeringMemory` only through an explicitly named compatibility projection.

The projection is lossy and must report that it is lossy. It must not claim that all typed fields, authority, lifecycle, identity, or evidence were preserved.

Projection rules:

- `content` may contain a human-readable representation of the typed record.
- `metadata` remains opaque legacy metadata; it is not a typed payload transport.
- `session_id` must refer to a real source session. If no real source session exists, projection must report that the required legacy field is unavailable; it must not fabricate a session ID.
- `embedding` is `None` unless a genuine corresponding embedding exists.
- `last_accessed` must be an actual value. It must not be fabricated from `created_at` or the current time.
- The projection must not silently drop unresolved blocking findings without surfacing the loss.

### 5.3 Legacy-to-typed conversion

There is no automatic authoritative reverse conversion.

A legacy record may be imported through a separately identified migration wrapper, but that wrapper:

- is not a seventh business record type;
- must retain the original legacy record as its source;
- must mark inferred or missing fields explicitly;
- must not invent `work_item_id`, repository scope, authority, source SHA, source event, or evidence;
- must not promote conversation text or metadata to an authoritative invariant or ruling;
- must require an explicit authority decision before the imported content becomes an authoritative typed record.

A missing legacy `work_item_id` remains missing. It must not be silently replaced with a default work item.

## 6. Lifecycle and supersession

The common envelope lifecycle is one of:

- `active`
- `superseded`
- `revoked`
- `closed`

The lifecycle describes the record's overall standing. Type-specific state remains separate.

Supersession must be explicit:

- A superseding record carries `supersedes_record_id`.
- The referenced record must exist in the same permitted repository/work-item scope.
- A record must not supersede itself.
- Cycles and ambiguous successor chains are rejected.
- Supersession must not erase the historical record.
- A superseded finding remains available as history and must not be confused with a resolved finding.

A finding's `status` and the envelope's `lifecycle_state` must be validated together. Implementations must reject contradictory combinations rather than silently reconciling them.

## 7. Role-oriented compilation and information boundaries

Typed records are source data for role-specific context compilation. They are not all exposed indiscriminately to every role.

The compiler must use explicit allowlists and must fail closed on missing authority, scope, identity, or evidence.

| Role | Required context | Excluded or restricted context |
|---|---|---|
| Coordinator | Work-item identity; applicable invariants and rulings; job state; exact anchors; structured status summaries | Unverified claims presented as facts; irrelevant raw implementation narrative |
| Implementer | Applicable constraints; open findings; relevant attempts and anti-patterns; code/test context; exact task scope | Unrelated work-item data; credentials; unsupported authority claims |
| Reviewer | Applicable constraints; exact diff; exact anchors; raw CI/check results; structured change description; finding history | Implementer-private narrative as a substitute for evidence or independent review |

Compiler invariants:

1. Hard allowlists determine which record types and fields each role may receive.
2. Repository and work-item scope must match the target task.
3. SHA references must be consistent with the exact code or PR context being compiled.
4. No open blocking or critical finding may be lost from the relevant compiled view.
5. The compiled context must include a deterministic digest.
6. Permission, parsing, budget, or scope failures must fail closed.
7. A role view must not upgrade an unverified statement into verified evidence.
8. A Reviewer view must preserve the distinction between author assertions and independently observed evidence.

Initial context-budget targets:

| Role | Target budget |
|---|---:|
| Coordinator | 8,000 tokens |
| Implementer | 16,000 tokens |
| Reviewer | 12,000 tokens |

These are initial engineering targets, not permission to truncate mandatory constraints or unresolved blocking findings. If mandatory content cannot fit, compilation must report an explicit failure or require an authorized budget change.

## 8. Fail-closed requirements

A typed parser, validator, storage boundary, or role compiler must reject or fail closed on at least the following conditions:

1. Unknown `record_type` tag.
2. Unknown schema version.
3. Missing required envelope or payload field.
4. Unknown field where the schema is closed.
5. Duplicate JSON keys, including nested duplicates.
6. Wrong JSON value type.
7. Invalid UUID representation.
8. Invalid SHA representation.
9. Missing or blank `work_item_id`.
10. Missing or invalid repository identity.
11. Payload hash mismatch.
12. Invalid canonical representation or non-finite numeric value.
13. A `resolved` finding without `close_verified_sha`, `close_verified_at`, or `verification_evidence_ref`.
14. A blocking or critical finding closed without independently verifiable evidence.
15. An anti-pattern with no source attempt.
16. Invalid, missing, self-referential, cyclic, or cross-scope supersession.
17. Contradictory envelope lifecycle and type-specific status.
18. An ExactAnchor with `pending`, `incomplete`, or `cancelled` CI state treated as PASS.
19. An ExactAnchor whose PR, base SHA, or head SHA is missing or invalid.
20. A role compiler that drops a relevant open blocking or critical finding.
21. A role compiler that includes data outside the permitted repository/work-item scope.
22. A role compiler that exceeds its budget and silently removes mandatory constraints.
23. An attempt record that claims successful completion without an attributable result and evidence.
24. A compatibility projection that fabricates a session, work item, timestamp, authority, or source identity.
25. A legacy record automatically promoted to an authoritative typed record without an explicit migration and authority decision.

No parser, compiler, migration, or projection may turn an unknown, incomplete, or unverifiable condition into success by default.

## 9. Implementation boundary and compatibility requirements

This ADR authorizes a design decision record only. It does not authorize implementation in this work item.

When a separate implementation work item is authorized, the implementation must:

- Keep `EngineeringMemory` and its four existing public symbols unchanged.
- Preserve all existing legacy parser and digest behavior.
- Preserve the existing 14 legacy integration tests.
- Add the typed contract in a separate module, proposed path:

  `crates/bmcp-protocol/src/typed_engineering_memory.rs`

- Add separate typed APIs, proposed names:

  - `parse_typed_engineering_memory`
  - `typed_engineering_memory_digest`

- Avoid adding storage, filesystem, network, asynchronous, or runtime dependencies to the pure data crate.
- Add independent tests for every type, canonicalization rule, identity key, lifecycle rule, compatibility boundary, and fail-closed condition.
- Compare the typed contract against the adapter's contract document, including the exact `content_hash` preimage, ExactAnchor identity, and typed-record identity keys, before claiming interoperability.
- Record any differences explicitly and resolve them before asserting contract parity.

The exact names and paths above are design decisions for the future implementation work item; this ADR itself changes no Rust source.

## 10. Non-Goals

This ADR does not:

- Implement `TypedEngineeringMemory` or any parser, serializer, digest function, database table, or storage adapter.
- Change the legacy `EngineeringMemory` structure, parser, digest, or public API.
- Add a seventh business record type for blockers, anchors, or legacy imports.
- Turn `metadata` into a typed schema or transport.
- Automatically classify legacy memories as invariants, rulings, findings, attempts, anti-patterns, or anchors.
- Claim byte-for-byte interoperability with the adapter contract without exact preimage and identity comparison.
- Add SQLite, filesystem, network, asynchronous, MCP, or runtime integration.
- Define a new Owner approval, authorization, or trust model.
- Treat an author role string as proof of authority.
- Treat message delivery, model invocation, or a submitted tool call as proof of local execution or completion.
- Treat a historical ExactAnchor as live PR or CI state.
- Weaken any CI, governance, branch-protection, repository-hygiene, or session-evidence gate.
- Claim implementation, test, CI, review, merge, or production-readiness success.

## 11. Acceptance Criteria

This ADR is ready for document-level acceptance only when all of the following are satisfied:

| ID | Acceptance criterion | Required evidence |
|---|---|---|
| ADR-01 | The Chinese and English documents exist as a paired mirror using the approved `ADR-RUN-004` paths. | Both paths present in the same candidate Git tree; mirror metadata agrees |
| ADR-02 | Both documents contain complete and schema-valid architecture-document metadata. | Document-management checker passes on the exact candidate tree |
| ADR-03 | Both documents express the same six record types and common envelope. | Bilingual content comparison; no missing type or field |
| ADR-04 | Every payload field, requiredness rule, and identity key is represented in both languages. | Field-by-field comparison |
| ADR-05 | Canonical JSON, payload hash, full-record digest, and legacy digest separation are explicit. | Review of both documents |
| ADR-06 | Legacy-to-typed and typed-to-legacy boundaries are explicit and do not fabricate authority or source data. | Review of compatibility sections |
| ADR-07 | Fail-closed conditions include parser, lifecycle, digest, anchor, finding, migration, and compiler failures. | Checklist comparison against both documents |
| ADR-08 | Non-Goals and future implementation boundaries are explicit. | Review of both documents |
| ADR-09 | The AID-2026-555 manifest, prompt snapshot, and session evidence are present and internally consistent. | Manifest schema and Session Evidence checks |
| ADR-10 | The INDEX row accurately distinguishes dispatch, review, and acceptance state. | INDEX read-back and traceability check |
| ADR-11 | No implementation or test change is included in this documentation-only work item. | Exact diff path inventory |
| ADR-12 | No Owner approval, independent review, or CI success is claimed without corresponding evidence. | Metadata, session evidence, manifest, and PR-body consistency |

Passing these document checks does not itself constitute Owner approval of the architecture decision. The decision remains Draft until the authorized Owner records an explicit approval.

## 12. References

- `crates/bmcp-protocol/src/engineering_memory.rs` — legacy EngineeringMemory implementation introduced by PR #1854.
- `crates/bmcp-protocol/tests/engineering_memory.rs` — legacy contract tests introduced by PR #1854.
- `crates/bmcp-protocol/src/lib.rs` — legacy public module declaration.
- Adapter: `docs/architecture/engineering-memory-model.md` — proposed typed engineering-memory model.
- Adapter contract change #121 — `content_hash` preimage, ExactAnchor identity, and typed-record identity definitions requiring exact implementation-time comparison.
- AID-2026-517 — legacy MA-compatible Engineering Memory protocol contract.
- AID-2026-555 — this documentation-only decision record.
