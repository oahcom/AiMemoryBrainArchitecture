---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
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
      supersedes:
        - "04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md"
      supersession_reason: "Unifies Layer-04 compile-time deduplication SSOT: MC-DEDUP-001 supersedes the Issue #3250 candidate draft compiler-deduplication-ssot-and-partition-isolation-contract.md."
      effective_date: "2026-12-12"
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Canonical
    canonical_scope: "Compilation Deduplication and Required Preservation Contract"
    canonical_scope_id: "memory-compiler/compilation-deduplication-and-required-preservation-contract"
    canonical_scope_keywords:
      - "compilation-deduplication-and-required-preservation-contract"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md"
    zh-CN: "docs/zh-CN/04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md"
---
# Compilation Deduplication and Required-Preservation Contract

- Contract ID: `MC-DEDUP-001` (v1.0.0) | Normative SSOT for Layer-04 compile-time candidate deduplication, partition isolation, representative selection, and duplicate lineage prior to Context budget trimming. Does not define canonical-memory identity, runtime retrieval, or persistence transactions; owner ratification and runtime conformance remain separate gates.

## 1. Authority and Precedence
This document is the sole Normative SSOT for compile-time candidate deduplication (unifying Issue `#3250` and superseding `04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md`), aligned with `04-memory-compiler/decision-change-log.md` (no global content-deduplication rule is inferred) and superseding conflicting legacy prose. Reading-guide registrations in `04-memory-compiler/README.md` are non-normative. Payload byte equality is never proof of shared tenant, policy domain, scope, identity, revision, or authority.

## 2. Single Trusted Partition Key
Every candidate MUST be assigned exactly one typed partition key: `CompilationPartitionKey = (tenant_id, policy_domain, canonical_scope_set, identity_key, revision)`.
| Component | Required source | Canonicalization rule |
|---|---|---|
| `tenant_id` | Authenticated trusted tenant context | Stable typed tenant identifier; never extracted from model text. |
| `policy_domain` | Trusted policy/authorization context | Stable registered policy-domain identifier; no display-name fallback. |
| `canonical_scope_set` | Validated `ScopeContext` only | Typed scope references: validate, deduplicate, sort by canonical encoding, serialize unambiguously. |
| `identity_key` | Validated compiler identity input | Exact typed identity key; never a content hash or model-inferred scope. |
| `revision` | Authoritative revision metadata | Exact non-negative revision value; no content-hash substitution. |
`canonical_scope_set` MUST be derived solely from trusted, authorized `ScopeContext`; model output, prompt text, or caller labels MUST NOT widen or construct it. Partition encoding MUST be versioned, typed, deterministic, and length-delimited. Missing or untrusted `tenant_id`, `policy_domain`, or `ScopeContext` MUST reject compilation Fail-Closed before deduplication (no default tenant, empty-scope, or best-effort fallback).

## 3. Equality, Canonical Digest Profile, and Prohibited Merges
A duplicate group contains only candidates with identical complete `CompilationPartitionKey` and identical canonical semantic digest. Same-key/different-digest is a conflict requiring explicit rejection or quarantine. Distinct revisions are never deduplicated together; they pass to `invalidate_superseded` (§4).

### 3.1 Canonical Semantic Digest Profile (`aimba:dedup-semantic-digest:v1`)
Layer-04 is the sole authority for compile-time semantic-digest profile `aimba:dedup-semantic-digest:v1` (version `1`), governing Layer-04 deduplication only (closing only the Layer-04 digest/canonicalization portion of `OPEN-REC-02` in `decision-change-log.md`; B/H/I wire serialization remains B/H/I-owned). Canonicalization MUST use RFC 8785 JCS encoded as UTF-8 bytes; digest MUST be lowercase hex `SHA-256(UTF8("aimba:dedup-semantic-digest:v1") || 0x00 || canonical_bytes)`.
The closed five-key top-level JCS object MUST include only `$.profile_id`, `$.profile_version`, `$.semantic_content`, `$.trust_taint`, and `$.epistemic_qualifiers`, and MUST NOT include `required`, `entry_id`, partition-key fields, `source_refs`, `evidence_refs`, `DroppedDuplicate`, opaque `content_hash`, or transport metadata (so `required: true` and `required: false` duplicates yield identical digests). All five top-level keys MUST be present and non-`null`; omitted optional leaf keys remain absent while explicit `null` serializes as `null` (distinct digests). Ordered sequences MUST preserve order; unordered sets MUST deduplicate and sort by RFC 8785 JCS UTF-8 byte order; ambiguous ordering, unknown/extension keys, duplicate keys, non-finite numbers, invalid UTF-8, or missing/mismatched/unsupported profile metadata MUST reject Fail-Closed before grouping. Digests from different profile IDs/versions MUST NOT compare equal; evolution is additive and verifiers MUST retain required historical versions or reject/quarantine.
| JCS Path | Presence | Type & Canonical Normalization | Missing / `null` & Ordering Rule |
|---|---|---|---|
| `$.profile_id` | Required | UTF-8 literal `"aimba:dedup-semantic-digest:v1"` | Present, non-`null`; must match hash prefix and metadata. |
| `$.profile_version` | Required | JSON integer `1` | Present, non-`null`; mismatch rejects Fail-Closed. |
| `$.semantic_content` | Required | Closed object (allowlist leaf keys below only) | Present, non-`null`; unknown keys reject Fail-Closed. |
| `$.semantic_content.content_kind` | Required | UTF-8 NFC string (registered enum) | Present, non-empty, non-`null`. |
| `$.semantic_content.canonical_text` | Required | UTF-8 NFC string (no unpaired surrogates) | Present, non-`null` (`""` only if allowed by `content_kind`). |
| `$.semantic_content.subject_ref` | Optional | UTF-8 NFC string (typed subject ID) | Omit when absent; explicit `null` serializes as `null`. |
| `$.semantic_content.predicate` | Optional | UTF-8 NFC string (typed predicate ID) | Omit when absent; explicit `null` serializes as `null`. |
| `$.semantic_content.object_value` | Optional | `CanonicalJcsValueV1` (max depth `8`) | Omit when absent; explicit `null` -> `null`; strict array & grammar rules. |
| `$.trust_taint` | Required | Closed object (allowlist leaf keys below only) | Present, non-`null`; unknown keys reject Fail-Closed. |
| `$.trust_taint.trust_level` | Required | UTF-8 NFC string (registered enum) | Present, non-empty, non-`null`. |
| `$.trust_taint.taint_tags` | Required | Unique UTF-8 NFC string array | Present, non-`null` (`[]` if untainted); deduplicated & JCS-byte sorted. |
| `$.trust_taint.source_class` | Required | UTF-8 NFC string (registered enum) | Present, non-empty, non-`null`. |
| `$.epistemic_qualifiers` | Required | Closed object (allowlist leaf keys below only) | Present, non-`null`; unknown keys reject Fail-Closed. |
| `$.epistemic_qualifiers.epistemic_status` | Required | UTF-8 NFC string (registered enum) | Present, non-empty, non-`null`. |
| `$.epistemic_qualifiers.confidence_bps` | Required | JSON integer `0..=10000` (basis points) | Present, non-`null`; fractional or out-of-range rejects Fail-Closed. |
| `$.epistemic_qualifiers.valid_from_rfc3339_utc` | Optional | Canonical RFC 3339 UTC (`...Z`, trimmed fraction) | Omit when absent; explicit `null` -> `null`; non-UTC rejects Fail-Closed. |
| `$.epistemic_qualifiers.valid_until_rfc3339_utc` | Optional | Canonical RFC 3339 UTC (`...Z`, trimmed fraction) | Omit when absent; `valid_until < valid_from` rejects Fail-Closed. |
**Closed recursive grammar (`CanonicalJcsValueV1`):** `null | boolean | signed 64-bit integer in IEEE-754 safe range [-(2^53-1), 2^53-1] (floats forbidden) | UTF-8 NFC string | array<CanonicalJcsValueV1> | object<snake_case ASCII key (^[a-z][a-z0-9_]*$) -> CanonicalJcsValueV1>`, max nesting depth `8` (root = `0`). Any violation MUST reject Fail-Closed before grouping.
**Prohibited strategies:** (1) global `content_hash`-only folding; (2) cross-tenant/policy/scope merging; (3) Union-Find or transitive-closure grouping; (4) bridge-induced equivalence (counterexample: A–B same content, B–C same identity/revision, A–C unrelated -> A MUST NOT merge with C); (5) treating content equality as identity/scope/revision proof.

## 4. Deterministic Representative Selection & Revision Supersession
Within one exact duplicate group: (1) `required: true` MUST beat `required: false`; (2) distinct revisions stay separate for `invalidate_superseded`, which MUST retain the authoritative highest revision; (3) equal required/revision breaks ties by lexicographically smallest stable `entry_id`; (4) any residual tie uses documented typed field order (never iteration/hash/clock/model order). `trim_to_budget` runs after deduplication and supersession and MUST retain all surviving `required: true` entries, reporting `required_overflow` rather than dropping required entries.
**Revision supersession namespace:** `invalidate_superseded` MUST group strictly by the four-field key `(tenant_id, policy_domain, canonical_scope_set, identity_key)` derived from trusted `ScopeContext`; a higher revision in another tenant, policy domain, or canonical scope MUST NOT supersede this candidate.

## 5. Lossless Duplicate Lineage
The representative MUST preserve the deterministic union of `source_refs` and `evidence_refs`. Every collapsed candidate MUST emit an append-only `DroppedDuplicate` audit record (ordered by `entry_id`) carrying original candidate ref, `kept_entry_id`, partition-key digest, duplicate reason, and original source/evidence refs. If lineage cannot be preserved, compilation MUST fail closed or persist an explicitly linked audit record; silent discard is forbidden.

## 6. Consistency Vectors & Fail-Closed Decision Table
| ID | Scenario / Condition | Required Decision |
|---|---|---|
| P-01/P-02 | Exact partition + digest; `required: false` vs `true` (P-01) or both required with distinct `entry_id` (P-02) | Single group; `required: true` wins (P-01), else smallest `entry_id` (P-02); lossless `DroppedDuplicate` lineage. |
| P-03/P-04/P-05 | Distinct revisions (P-03); distinct refs (P-04); required > budget (P-05) | No dedup merge -> `invalidate_superseded` (P-03); ref union + audit (P-04); retain required + `required_overflow=true` (P-05). |
| N-01..N-03 | Same content hash with different `tenant_id` (N-01), `policy_domain` (N-02), or `canonical_scope_set` (N-03) | Keep strictly separate; no cross-namespace fold. |
| N-04/N-05 | Bridge A-B content + B-C id/rev (N-04); same full key + different digest (N-05) | A and C separate, no Union-Find (N-04); deterministic Conflict reject/quarantine (N-05). |
| N-06/N-07 | Missing/untrusted tenant/policy (N-06) or `ScopeContext` (N-07) | Fail-Closed reject before grouping; no default or model-text repair. |
| N-08/N-09/N-10 | Required has larger `entry_id` (N-08); higher rev has larger `entry_id`/diff hash (N-09); duplicate dropped (N-10) | Required wins (N-08); higher rev preserved (N-09); lineage + `DroppedDuplicate` preserved (N-10). |
| N-11..N-13 | Same `identity_key` + different revisions across tenant (N-11), policy (N-12), or scope (N-13) | Retain both; four-field supersession isolation prevents cross-boundary invalidation. |
| N-14/N-15 | Missing/unregistered/mismatched digest profile (N-14); cross-version digest comparison (N-15) | Fail-Closed reject/quarantine before grouping; never fallback or equate across versions. |
| N-16..N-18 | Missing/`null` required path or omitted vs `null` optional (N-16); set vs sequence/ambiguous array (N-17); unknown extension key (N-18) | Missing/`null` required, ambiguous array, or unknown key rejects Fail-Closed; omitted vs `null` and permuted sequence yield distinct digests; permuted set canonicalizes identically. |
**Fail-Closed Matrix:** Any absent/untrusted `tenant_id`, `policy_domain`, or `ScopeContext`, ambiguous scope encoding, same-key digest mismatch, unavailable revision authority, unpreservable lineage, profile mismatch/unavailability, or closed-schema violation MUST reject or quarantine deterministically before grouping without fallback.

## 7. Complexity, 7-Question Gate, Conformance Boundary & Non-Goals
Keyed partitioning targets deterministic `O(n log n)` ordered grouping, eliminating Union-Find state, transitive graph closure, and global hash folding. Acceptance requires verifying: (1) complete trusted partition boundary; (2) authenticated/validated authority; (3) ordered dedup -> supersession -> trim phases; (4) Fail-Closed rejection on missing/ambiguous inputs; (5) lossless `required`/lineage preservation; (6) order-independent determinism; (7) net complexity reduction without auxiliary registries or fallback engines.
**Pure-Architecture Conformance Boundary:** Any implementation that omits tenant/policy/scope from candidate partitioning, merges via global content hash or transitive Union-Find graphs, selects representatives by `entry_id` before `required`/revision authority, or supersedes revisions solely by `identity_key` violates `MC-DEDUP-001` and requires separate authorized implementation remediation.
**Non-Goals:** Implementation code changes, global content-addressable storage policy, prompt design, retrieval ranking, physical storage layouts, or mutation of occupied legacy files.
