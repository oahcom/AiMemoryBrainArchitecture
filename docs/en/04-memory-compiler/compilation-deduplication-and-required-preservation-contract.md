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
      last_verified_date: null
      last_verification_note: "Normative source; owner ratification and implementation conformance are separate evidence gates."
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_scope: "Compilation Deduplication and Required Preservation Contract"
    canonical_scope_id: "memory-compiler/compilation-deduplication-and-required-preservation-contract"
    canonical_scope_keywords:
      - "compilation-deduplication-and-required-preservation-contract"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md"
---
# Compilation Deduplication and Required-Preservation Contract
- Source: [`04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md`](../../../04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md)
- Source revision: c8649eb4bd67a6c46abfaf21521e6c282314fefd

- Contract ID: MC-DEDUP-001; version: 1.0.0.
- Authority: the sole Normative SSOT for Layer-04 compile-time candidate deduplication, partition isolation, representative selection, and duplicate lineage.
- Scope: compiler candidate normalization before Context budget trimming. This contract does not define canonical-memory identity, runtime retrieval, or storage transactions.
- Conformance: this text freezes the architecture contract. It does not claim that the current Rust implementation conforms; see §9.

## 1. Authority and precedence

This document is the sole normative authority for compile-time candidate deduplication. `04-memory-compiler/decision-change-log.md:604-606` records the decision that no global content-deduplication rule is inferred; the reading-guide asset registration in `04-memory-compiler/README.md:119` is not a behavioral approval. Where older compiler prose or implementation evidence conflicts with this contract, this contract governs the deduplication boundary. No occupied legacy file is edited by this change.

The policy is intentionally narrower than “same bytes means same memory.” Content equality is evidence about payload representation, not proof that two candidates share tenant, policy, scope, identity, revision, or authority.

## 2. Single partition key

Every candidate MUST be assigned exactly one typed partition key:

`CompilationPartitionKey = (tenant_id, policy_domain, canonical_scope_set, identity_key, revision)`

| Component | Required source | Canonicalization rule |
|---|---|---|
| `tenant_id` | Authenticated, trusted tenant context | Stable typed tenant identifier; never extracted from model text. |
| `policy_domain` | Trusted policy/authorization context | Stable registered policy-domain identifier; no caller display-name fallback. |
| `canonical_scope_set` | Validated `ScopeContext` only | Canonical set of typed scope references: validate, deduplicate, sort by canonical encoded value, then serialize unambiguously. |
| `identity_key` | Validated compiler identity input | Exact typed identity key; not a content hash or model-inferred scope. |
| `revision` | Authoritative revision metadata | Exact non-negative revision value; no content-hash substitution. |

`canonical_scope_set` MUST be derived from the trusted `ScopeContext` after authorization and validation. Extracted prose, model output, user-supplied labels, prompt content, or inferred tenant/scope names MUST NOT create or widen the scope set. The canonical encoding MUST be versioned, typed, deterministic, and length-delimited; ambiguous concatenation is forbidden.

Missing or untrusted `tenant_id`, `policy_domain`, or `ScopeContext` MUST reject compilation before deduplication. There is no global/default tenant, empty-scope, “best effort,” or content-hash fallback. A candidate that cannot prove its partition is not eligible for merge.

## 3. Equality and prohibited merge strategies

A duplicate group is formed only from candidates with the same complete `CompilationPartitionKey` and the same canonical semantic content digest. A same-key/different-digest pair is a conflict requiring explicit rejection or quarantine; it is not a duplicate. Different revisions are not deduplicated together: they proceed to `invalidate_superseded` under the authoritative revision rule in §4.

### 3.1 Canonical semantic digest profile

Layer-04 is the sole normative authority and registry for the compile-time semantic-digest profile defined here; this profile governs only the Layer-04 deduplication payload and does not define canonical-memory identity or an external wire format. The registered Profile ID is `aimba:dedup-semantic-digest:v1`, and its Profile version is `1`. Canonicalization MUST use RFC 8785 JSON Canonicalization Scheme (JCS); the canonical representation is the exact JCS output encoded as UTF-8 bytes. The digest MUST be `SHA-256(UTF8("aimba:dedup-semantic-digest:v1") || 0x00 || canonical_bytes)`, rendered as lowercase hexadecimal. The explicit NUL separator is part of the domain-separated hash input.

The JCS semantic-digest input MUST consist exactly of the candidate's existing normalized semantic content, trust/taint, epistemic qualifiers, and this profile's Profile ID and version. It MUST explicitly exclude `required`, `entry_id`, and every other representative-selection or tie-breaker field: `required` is resolved only after semantic duplicate grouping, and `entry_id` is used only by the deterministic representative comparator. Therefore, otherwise identical candidates with `required: true` and `required: false` MUST produce the exact same semantic digest. “Existing normalized semantic content” refers to the candidate content already defined by the applicable Candidate contract; this profile introduces no new candidate field names or schema. The complete five-field `CompilationPartitionKey` (`tenant_id`, `policy_domain`, `canonical_scope_set`, `identity_key`, `revision`) is compared independently and MUST match exactly; it is not a substitute for, or inferred from, the semantic digest. `source_refs` and `evidence_refs` are provenance lineage, not semantic equality inputs: they MUST remain losslessly preserved under §5 but MUST NOT make otherwise identical semantic candidates unequal. The `DroppedDuplicate` audit record is likewise not digest input. An opaque `content_hash` alone MUST NOT stand in for canonical semantic content. Any semantic candidate attribute that the selected profile cannot represent unambiguously MUST cause deterministic rejection; it MUST NOT be silently omitted.

The Profile ID and version MUST be persisted with every semantic digest. A missing, unregistered, or unsupported Profile ID/version MUST cause deterministic Fail-Closed rejection before grouping; no implicit default, legacy fallback, profile guessing, or cross-version comparison is permitted. Digests produced under different Profile IDs or versions MUST never compare equal. Profile evolution is additive: a new version MUST define a new versioned profile without changing the meaning of an existing one, and persisted duplicate/audit records MUST remain verifiable under their recorded version. A verifier MUST retain support for each version needed by persisted records; if that exact version is unavailable, it MUST reject/quarantine rather than reinterpret the record.

**Self-contained deterministic input projection (`aimba:dedup-semantic-digest:v1`):**

1. **Closed top-level JCS object and field paths:** The JCS input MUST be a closed five-key JSON object with exact paths `$.profile_id` (string `"aimba:dedup-semantic-digest:v1"`), `$.profile_version` (integer `1`), `$.semantic_content` (closed projection object of the Candidate contract's existing normalized semantic payload), `$.trust_taint` (closed projection object of the Candidate contract's existing normalized trust/taint attributes), and `$.epistemic_qualifiers` (closed projection object of the Candidate contract's existing normalized epistemic qualifiers). Excluded fields (`required`, `entry_id`, `CompilationPartitionKey` fields, `source_refs`, `evidence_refs`, `DroppedDuplicate`, opaque `content_hash`, and attempt/transport metadata) MUST NOT appear at any path.
2. **Absence vs `null`:** All five top-level projection paths MUST be present and non-`null`; a missing or `null` required path MUST trigger deterministic Fail-Closed rejection before grouping. For optional sub-fields inside `$.semantic_content`, `$.trust_taint`, or `$.epistemic_qualifiers`, an omitted key MUST remain absent while an explicit `null` MUST serialize as JSON `null` (so absence and explicit `null` produce distinct digests unless the governing Candidate contract explicitly defines equivalence). Duplicate JSON object keys, non-finite numbers (`NaN`, `±Infinity`), and invalid UTF-8 or unpaired surrogates MUST reject Fail-Closed.
3. **Array ordering:** Ordered sequences (where element order is semantically meaningful per the Candidate contract) MUST preserve their exact element order. Unordered set-valued arrays (such as taint-label sets or unordered qualifier/tag sets) MUST be validated, deduplicated, and sorted lexicographically by each element's RFC 8785 JCS UTF-8 byte representation before serialization. If an array's ordering semantics (ordered sequence vs unordered set) is unspecified or ambiguous, compilation MUST reject Fail-Closed rather than guessing.
4. **Unknown / extension fields:** The projection schema is strictly closed (allowlist-only). Any unknown, unregistered, or unmapped extension field or attribute that `aimba:dedup-semantic-digest:v1` cannot deterministically project MUST trigger deterministic Fail-Closed rejection before grouping; silent omission, pass-through, or best-effort coercion is forbidden.
5. **Version binding and Fail-Closed rejection:** `profile_id` and `profile_version` MUST match across the persisted digest metadata, the domain-separation hash prefix (`UTF8("aimba:dedup-semantic-digest:v1") || 0x00`), and the JCS object (`$.profile_id` and `$.profile_version`). Any mismatch, missing, unregistered, or unsupported Profile ID/version MUST reject Fail-Closed before grouping.

**Frozen leaf-level JCS key map (`aimba:dedup-semantic-digest:v1`, inline projection only — no external schema file):**

To guarantee byte-for-byte identical digests across independent implementations, each of the three nested projection objects MUST use the following closed allowlist of `snake_case` leaf keys, value types, and normalization rules:

| JCS Path | Presence | Type & Canonical Normalization | Missing / `null` & Ordering Rule |
|---|---|---|---|
| `$.profile_id` | Required | UTF-8 string, exact literal `"aimba:dedup-semantic-digest:v1"` | Must be present and non-`null`; mismatch rejects Fail-Closed. |
| `$.profile_version` | Required | JSON integer, exact literal `1` | Must be present and non-`null`; mismatch rejects Fail-Closed. |
| `$.semantic_content` | Required | Closed JSON object (allowlist leaf keys below only) | Must be present and non-`null`; unknown leaf keys reject Fail-Closed. |
| `$.semantic_content.content_kind` | Required | UTF-8 NFC string (registered candidate content-kind enum) | Must be present, non-empty, and non-`null`. |
| `$.semantic_content.canonical_text` | Required | UTF-8 NFC string (normalized semantic text; no unpaired surrogates) | Must be present and non-`null` (empty string `""` only if allowed by `content_kind`). |
| `$.semantic_content.subject_ref` | Optional | UTF-8 NFC string (typed subject identifier) | Omit key when absent; explicit `null` serializes as `null` (distinct from omission). |
| `$.semantic_content.predicate` | Optional | UTF-8 NFC string (typed predicate identifier) | Omit key when absent; explicit `null` serializes as `null`. |
| `$.semantic_content.object_value` | Optional | `CanonicalJcsValueV1`: `null \| boolean \| signed 64-bit integer in IEEE-754 safe range [-(2^53-1), 2^53-1] (floating-point numbers forbidden) \| UTF-8 NFC string \| array<CanonicalJcsValueV1> \| object<snake_case ASCII key -> CanonicalJcsValueV1>` (max nesting depth `8`) | Omit key when absent; explicit `null` serializes as `null`; ordered sequences preserve order, unordered sets deduplicate and sort by RFC 8785 JCS UTF-8 byte order; undeclared array ordering, duplicate keys, non-`CanonicalJcsValueV1` values, non-`snake_case` ASCII object keys, or excess nesting depth reject Fail-Closed. |
| `$.trust_taint` | Required | Closed JSON object (allowlist leaf keys below only) | Must be present and non-`null`; unknown leaf keys reject Fail-Closed. |
| `$.trust_taint.trust_level` | Required | UTF-8 NFC string (registered trust-level enum) | Must be present, non-empty, and non-`null`. |
| `$.trust_taint.taint_tags` | Required | JSON array of unique UTF-8 NFC strings | Must be present and non-`null` (`[]` when untainted); deduplicated and sorted in ascending UTF-8 code-point (RFC 8785 JCS UTF-8 byte) lexicographical order. |
| `$.trust_taint.source_class` | Required | UTF-8 NFC string (registered source-class enum) | Must be present, non-empty, and non-`null`. |
| `$.epistemic_qualifiers` | Required | Closed JSON object (allowlist leaf keys below only) | Must be present and non-`null`; unknown leaf keys reject Fail-Closed. |
| `$.epistemic_qualifiers.epistemic_status` | Required | UTF-8 NFC string (registered epistemic-status enum) | Must be present, non-empty, and non-`null`. |
| `$.epistemic_qualifiers.confidence_bps` | Required | JSON integer in `0..=10000` (basis points, preventing floating-point drift) | Must be present and non-`null`; fractional, non-integer, or out-of-range values reject Fail-Closed. |
| `$.epistemic_qualifiers.valid_from_rfc3339_utc` | Optional | UTF-8 string in canonical RFC 3339 UTC format (`YYYY-MM-DDTHH:MM:SSZ`, or fractional seconds trimmed of trailing zeros with mandatory `Z` suffix; no numeric offsets) | Omit key when absent; explicit `null` serializes as `null`; non-UTC or unparseable timestamps reject Fail-Closed. |
| `$.epistemic_qualifiers.valid_until_rfc3339_utc` | Optional | UTF-8 string in canonical RFC 3339 UTC format (`YYYY-MM-DDTHH:MM:SSZ` / trimmed fractional `Z`) | Omit key when absent; explicit `null` serializes as `null`; if both bounds are present and `valid_until_rfc3339_utc < valid_from_rfc3339_utc`, reject Fail-Closed. |

**Closed recursive value grammar (`CanonicalJcsValueV1`):** Any field typed as `CanonicalJcsValueV1` MUST conform strictly to the deterministic recursive grammar `null | boolean | signed 64-bit integer within IEEE-754 safe range [-(2^53-1), 2^53-1] (floating-point numbers forbidden) | UTF-8 NFC string | array<CanonicalJcsValueV1> | object<snake_case ASCII key (^[a-z][a-z0-9_]*$) -> CanonicalJcsValueV1>`, with maximum nesting depth `8` (root value = depth `0`). Duplicate object keys, floating-point or out-of-range numbers, invalid UTF-8 or unpaired surrogates, non-`snake_case` ASCII object keys, excess nesting depth, or any type outside this grammar MUST trigger deterministic Fail-Closed rejection before grouping.

This closes only the Layer-04 canonical semantic-digest/canonicalization-profile portion of `04-memory-compiler/decision-change-log.md:434` (`OPEN-REC-02`). B/H/I typed identity and `Scope` wire/line-protocol serialization remain owned and tracked by B/H/I under that OPEN item; this contract does not close or redefine them.

The following are prohibited:

1. Global `content_hash`-only folding, even when rendered bytes are identical.
2. Cross-tenant, cross-policy-domain, or cross-`ScopeContext` merging.
3. Union-Find, connected-component, or any other transitive-closure grouping over overlapping “same content” and “same identity/revision” relations.
4. A bridge candidate that causes two otherwise unrelated candidates to become one equivalence class.
5. Treating content equality as proof of identity, authorization, scope, or revision equality.

**Bridge counterexample:** A and B have equal content hashes; B and C have equal identity/revision; A and C have neither relation. A MUST NOT merge with C. The presence of B does not create a transitive equivalence relation. Implementations MUST use exact partition-key grouping, not graph connectivity.

## 4. Deterministic representative selection

Within one exact duplicate group, choose the representative in this strict order:

1. `required: true` MUST win over `required: false`. A required candidate may never be silently discarded before `trim_to_budget`.
2. Revision conflicts MUST NOT be resolved by content hash or entry ordering. Keep revisions distinct during deduplication; pass them to `invalidate_superseded`, which MUST preserve the authoritative highest revision and MUST NOT allow a lower revision or content hash to replace it.
3. If required status and revision are equal, choose the lexicographically smallest stable `entry_id` as the deterministic tie-breaker.
4. Any remaining exact tie MUST be resolved by a documented stable typed field order; iteration order, hash-map order, clock time, or model output order is not a valid tie-breaker.

Budget trimming occurs only after partitioning, duplicate selection, and authoritative supersession. `trim_to_budget` MUST retain every surviving `required: true` candidate, even when required entries exceed the budget; it MUST report `required_overflow` rather than silently dropping a required entry. Optional candidates may be dropped by the declared budget policy.

### Revision supersession namespace (separate from duplicate equality)

Revision comparison in `invalidate_superseded` MUST be grouped by exactly `(tenant_id, policy_domain, canonical_scope_set, identity_key)`. `canonical_scope_set` MUST be derived exclusively from the trusted, validated `ScopeContext`; it MUST NOT be inferred from candidate text or caller display data. Compare `revision` only inside one identical four-field supersession group. A higher revision in another tenant, policy domain, or canonical scope set MUST NOT invalidate, replace, or otherwise affect this candidate. This four-field grouping key is distinct from the five-field `CompilationPartitionKey`, which includes `revision` for compile-time duplicate partitioning.

## 5. Lossless duplicate lineage

The representative MUST preserve the set-union of all `source_refs` and `evidence_refs` from its exact duplicate group, without deleting provenance or changing the referenced records. Each non-representative MUST produce a `DroppedDuplicate` audit record containing at least its original candidate reference, `kept_entry_id`, partition-key digest, duplicate reason, and the original source/evidence references. The audit record is append-only and deterministically ordered by `entry_id`.

A duplicate is not erased from audit history. No merge may discard `required`, revision, trust/taint, epistemic qualifiers, source references, evidence references, or the reason the candidate was collapsed. If the available receipt shape cannot carry this lineage, the operation MUST fail closed or preserve it in an explicitly linked audit record; silently dropping it is forbidden.

## 6. Required positive and negative consistency vectors

| ID | Input | Required result |
|---|---|---|
| P-01 | Same full partition key and semantic content; candidates differ only in `required: false` versus `required: true` | Digests are identical and candidates enter one duplicate group; `required: true` wins; the optional candidate retains full lineage in a `DroppedDuplicate` record. |
| P-02 | Same full partition key, same digest, both required, different entry IDs | Lexicographically smallest `entry_id` wins; all provenance is retained. |
| P-03 | Same tenant/policy/scope/identity, distinct revisions | No dedup merge; `invalidate_superseded` selects authoritative highest revision. |
| P-04 | Exact duplicate group with distinct source/evidence refs | Representative carries the deterministic union; every dropped candidate has a `DroppedDuplicate` record. |
| P-05 | Required candidates exceed budget | All surviving required entries remain; `required_overflow=true`; only optional entries may be budget-dropped. |
| N-01 | Same content hash, different `tenant_id` | Keep separate; no global content-only fold. |
| N-02 | Same content hash, different `policy_domain` | Keep separate. |
| N-03 | Same content hash, different validated `canonical_scope_set` | Keep separate. |
| N-04 | A-B same content; B-C same identity/revision; A-C unrelated | A and C remain separate; no Union-Find bridge or transitive closure. |
| N-05 | Same full partition key, different semantic digest | Conflict/reject; never silently select by entry ID or hash. |
| N-06 | Missing tenant or missing policy domain | Reject before grouping; no default namespace. |
| N-07 | Missing, malformed, stale, or untrusted `ScopeContext` | Reject before grouping; extracted model text cannot repair it. |
| N-08 | Same full partition key and semantic content; required candidate has a larger entry ID than the optional duplicate | Neither `required` nor `entry_id` enters the digest; digests match, required wins, and the optional candidate retains full lineage in a `DroppedDuplicate` record. |
| N-09 | Higher authoritative revision has a larger entry ID or different content hash | Higher revision is not replaced by lower revision or content hash. |
| N-10 | Duplicate is removed | Source/evidence lineage and a `DroppedDuplicate` record remain available. |
| N-11 | Same `identity_key`, different `tenant_id`, and different revisions | Retain both; revision comparison is isolated by tenant; neither candidate supersedes the other. |
| N-12 | Same `identity_key`, different `policy_domain`, and different revisions | Retain both; revision comparison is isolated by policy domain; neither candidate supersedes the other. |
| N-13 | Same `identity_key`, different trusted `canonical_scope_set`, and different revisions | Retain both; revision comparison is isolated by canonical scope set; neither candidate supersedes the other. |
| N-14 | Missing, unregistered, or unsupported digest Profile ID/version, or mismatch between persisted profile metadata, hash prefix, and JCS `$.profile_id`/`$.profile_version` | Deterministic Fail-Closed rejection before grouping; no default profile, legacy fallback, or guessing. |
| N-15 | Identical semantic payload computed or persisted under two different digest Profile IDs or versions | Digests MUST never compare equal; reject/quarantine cross-version comparison rather than reinterpreting. |
| N-16 | Required projection path missing or `null`; or optional sub-field omitted in one candidate versus explicit `null` in another (without contract-declared equivalence) | Missing/`null` required path rejects Fail-Closed; omitted optional sub-field vs explicit `null` produces distinct digests and triggers conflict under the same partition key. |
| N-17 | Unordered set-valued array with permuted elements vs ordered sequence with permuted elements vs array with ambiguous ordering semantics | Unordered set canonicalizes to identical digest after JCS-byte-order dedup and sort; ordered sequence produces distinct digests (conflict); ambiguous array semantics rejects Fail-Closed. |
| N-18 | Unknown, unregistered, or unmapped extension field present in candidate semantic input | Deterministic Fail-Closed rejection before grouping; never silently dropped or passed through. |

## 7. Fail-closed decision table

| Condition | Decision |
|---|---|
| `tenant_id` absent or untrusted | Reject before deduplication. |
| `policy_domain` absent or untrusted | Reject before deduplication. |
| `ScopeContext` absent, unvalidated, stale, or not trusted | Reject before deduplication. |
| Canonical scope encoding is ambiguous or unsupported | Reject; do not substitute display text. |
| Same partition key but different semantic digest | Conflict; preserve both inputs and emit a deterministic rejection. |
| Revision authority is unavailable or ambiguous | Reject supersession; never choose by content hash. |
| Provenance cannot be preserved | Reject or quarantine; never silently discard lineage. |
| Digest Profile ID/version missing, unregistered, unsupported, or mismatched across metadata/prefix/JCS | Reject or quarantine before grouping; no default, fallback, or cross-version comparison. |
| Required digest projection path missing/`null`, unknown extension field, or ambiguous array ordering semantics | Reject Fail-Closed before grouping; never silently omit, coerce, or guess order. |

## 8. Complexity and 7-question engineering gate

The intended simplification is one typed partition key, one exact equality rule, one representative comparator, and one lineage receipt. It removes pairwise graph edges, Union-Find state, transitive-closure reasoning, global hash-based equivalence, and ambiguous fallback paths. Keyed grouping is deterministic and can be implemented with an ordered map in O(n log n), rather than an all-pairs relation plus graph closure. This is a contract-level complexity target, not a claim about current runtime measurements.

Before accepting any implementation, answer all seven questions:

1. **Boundary:** Is every candidate partitioned by the complete trusted tuple before any equality comparison?
2. **Authority:** Did tenant, policy, and scope originate from authenticated/validated context rather than model text?
3. **State:** Are duplicate, revision-supersession, and budget-trim phases separate and ordered?
4. **Fail-closed:** Does every missing/ambiguous partition or revision input reject without fallback?
5. **Preservation:** Are required flags, source/evidence references, taint, and dropped-candidate lineage lossless?
6. **Determinism/concurrency:** Do identical inputs produce the same representative independent of iteration order, and can concurrent compilation not widen equivalence?
7. **Net complexity:** Does the change remove a relation/state/fallback rather than add a second registry, graph, cache, or policy engine?

## 9. Evidence mapping to current implementation (read-only)

| Evidence | Observed implementation | Contract gap |
|---|---|---|
| `crates/memory-compiler/src/pipeline.rs:9-14` | `CompilableCandidate` contains `identity_key`, `revision`, and `required`, but no tenant, policy-domain, or canonical-scope partition fields. | The full partition key cannot be enforced at this boundary. |
| `crates/memory-compiler/src/pipeline.rs:157-215` | `deduplicate` joins candidates when `same_content || same_identity_revision`. | Global content-only equality crosses namespace boundaries. |
| `crates/memory-compiler/src/pipeline.rs:134-155,183-187` | Union-Find roots and connected groups are computed. | Overlapping relations create transitive bridge merges. |
| `crates/memory-compiler/src/pipeline.rs:193-207` | The first entry-ID-sorted member wins; remaining members become `DroppedDuplicate`. | `required` and revision authority are not used in representative selection. |
| `crates/memory-compiler/src/pipeline.rs:280-310` | Budget trim preserves candidates marked required when they reach this function. | Earlier deduplication can already have removed a required candidate. |
| `crates/memory-compiler/src/pipeline.rs:359-373` | Pipeline order is deduplicate, invalidate superseded, then trim. | Required/revision-aware representative choice must happen before the later phases. |
| `crates/memory-compiler/src/pipeline.rs:223-253` | `invalidate_superseded` uses `BTreeMap<String, usize>` keyed only by `identity_key`, then compares revisions in that group. | Different tenants, policy domains, and canonical scope sets sharing an identity can incorrectly supersede one another. |
| `crates/memory-context/src/lib.rs:71-86` | `ContextCandidate` carries `scope_refs`, `source_refs`, `evidence_refs`, and `content_hash`, but no tenant or policy-domain field. | The compiler contract must require trusted partition context outside model-extracted content. |

The cited Rust files are evidence only. This work changes **zero** files under `crates/**`; implementation remediation requires a separate authorized work item.

## 10. Acceptance and non-goals

Acceptance requires the exact partition tuple, trusted-scope derivation, prohibited merge rules, representative precedence, lossless lineage, all vectors in §6, and zero unresolved authority contradictions. It also requires all bilingual mirrors and relative links to pass their structural checks.

Non-goals: Rust implementation, crate topology changes, global content-addressable storage policy, model prompt changes, retrieval ranking, storage schema, and mutation of occupied README/decision-log files. Historical implementation behavior is not grandfathered as normative policy.
