---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Security Governance) with Owner B, Owner F, and Owner G"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-158/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 pure-architecture specification; runtime implementation and red-team gates are not yet verified."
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
    canonical_status: Candidate
    canonical_scope: "English normative mirror of the SEC14-04 partial-Scope projection digest, AEAD cursor, and side-channel defense contract"
    canonical_scope_id: "security-governance/partial-scope-projection-digest-and-side-channel-defense-contract"
    canonical_scope_keywords:
      - partial-scope
      - projection-digest
      - jcs-domain-separation
      - aead-cursor
      - side-channel-defense
      - budgetleak-mia
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md"
---

# Partial-Scope Projection Digest, Stateless AEAD Cursor, and Side-Channel Defense Contract (SEC14-04)

- Source: [Normative source specification](../../../09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md)
- Source revision: bebeb43990f3dec3abce515551d3fafb61f8a274

## 1. Scope, Anchors, and Non-Goals

This Stage 1 pure-architecture specification closes the four measurable side-channel and broken-object-property gaps left open by `09-security-governance/partial-scope-projection-addendum.md` (L51-85) and `09-security-governance/scope-and-revocation-policy.md` (L92-110), enforcing Invariant `I-13` (explicit Scope and permission isolation) and `I-23`/`I-24` (bilingual parity). This specification does not modify `crates/**`, runtime source code, or CI scripts, and does not freeze internal language-specific data layouts beyond normative wire and verification contracts.

## 2. ScopedProjectionEnvelope and Effective Scope Intersection

Every partial-Scope read MUST compute the effective Scope strictly as `effective_scope = AuthoritativePrincipalScopes ∩ RequestedScopeSelector`; a caller-supplied selector MAY narrow visibility and MUST NOT expand authorization beyond Owner I's authoritative grant set. Every returned `ScopedProjectionEnvelope` MUST carry `is_canonical: false`, an opaque `projection_id`, `projection_digest`, `items[]`, and an optional `next_cursor`.

A partial-Scope envelope MUST NOT expose `memory_version_id`, canonical full `content_digest`, `total_count`, `filtered_count`, `redacted_count`, or `hidden_ref_count` at any nesting depth. Any response containing a forbidden field or `is_canonical != false` violates `I-13` and MUST be rejected fail-closed before serialization.

## 3. Domain-Separated Projection Digest (RFC 8785 JCS)

The projection digest MUST be computed strictly over the authorized visible subset using domain separation:

```text
projection_digest = "sha256:" || hex(SHA256("aimba:scoped-proj:v1\n" || JCS(authorized_subset)))
```

Before RFC 8785 JSON Canonicalization Scheme (JCS) serialization, the producer MUST prune `entity_refs`, `relation_refs`, `source_refs`, and `provenance_refs` to independently authorized visible references only and MUST sort each reference list lexicographically. Mutating hidden-Scope fields or inaccessible provenance references MUST NOT alter `projection_digest`.

## 4. Pre-Emission Filtering, Full-Page Invariant, and Stateless AEAD Cursor

Authorization filtering MUST execute prior to pagination and candidate emission; post-filtering after page slicing MUST NOT be used. Whenever additional authorized items remain after the current page, every non-terminal page MUST satisfy `len(items) == page_size` so that hidden records cannot induce short-page cardinality leaks.

Pagination continuation MUST use a stateless, fixed-length padded AEAD ciphertext in `next_cursor` with a unique per-encryption nonce, authentication-tag verification before payload decode, explicit `expires_at` TTL, and bounded-grace `key_epoch` rotation (failing closed on expiry) whose Associated Data (AAD) MUST bind `(tenant_id, principal_id, effective_scope_hash, query_fingerprint, key_epoch)`. Within an active `key_epoch` and TTL, stateless same-principal idempotent pagination reuse MAY occur; deployments requiring strict one-time cursor consumption MUST maintain bounded server-side consumption state. Any tampered, expired, expired-epoch, cross-scope, or cross-principal `next_cursor` MUST be rejected fail-closed with a single uniform error code and MUST NOT emit oracle error details.

## 5. Uniform Response Shape, Quantitative Side-Channel Bounds, and State Machine

Single-object unauthorized reads and non-existent object reads MUST return an identical `404` status, error code, body schema, and equalized error-envelope byte length, while unauthorized or empty list queries MUST return an equalized-length empty `items: []` envelope and serialized responses MUST apply bounded response-length bucketing or padding so envelope size MUST NOT leak hidden cardinality or field lengths (mitigating CWE-204). Execution paths for unauthorized versus non-existent resources MUST satisfy Welch's `|t| < 4.5` under DudeCT statistical evaluation (mitigating CWE-208). Context-budget truncation MUST operate solely on the pre-filtered authorized subset so that BudgetLeak Membership Inference Attack (MIA) red-team evaluators achieve ROC AUC `<= 0.52`.

| State | Entry Precondition | Normative Transition | Fail-Closed Exit |
|---|---|---|---|
| `UNVALIDATED` | Raw request + principal context | Intersect `AuthoritativePrincipalScopes ∩ RequestedScopeSelector` | `REJECTED_UNIFORM_404` |
| `SCOPE_INTERSECTED` | Verified `effective_scope` + cursor AAD check | Reject tampered, expired, or cross-principal/cross-scope replayed cursor (and same-principal replayed cursor when bounded consumption state is enabled); else push down pre-filter | `REJECTED_CURSOR_INVALID` |
| `PRE_FILTERED` | Authorized subset ready | Fill `page_size` (non-terminal); apply budget strictly post-filter | `REJECTED_UNIFORM_404` |
| `CANONICALIZED` | Pruned + sorted refs, `JCS(authorized_subset)` | Compute domain-separated `projection_digest` | `REJECTED_UNIFORM_404` |
| `ENVELOPE_EMITTED` | Forbidden-field scrub passed, `is_canonical: false` | Emit uniform envelope or `items: []` | `REJECTED_UNIFORM_404` |

## 6. Falsifiable Red-Team Acceptance Gates (`GATE-SEC-PROJ-01..06`)

| Gate ID | Verification Target | Falsifiable Pass Criterion |
|---|---|---|
| `GATE-SEC-PROJ-01` | Forbidden-field static/dynamic scan | Zero occurrences of `memory_version_id`, `content_digest`, `total_count`, `filtered_count`, `redacted_count`, `hidden_ref_count`; `is_canonical === false`. |
| `GATE-SEC-PROJ-02` | Digest indistinguishability | Mutating hidden-Scope fields or hidden `provenance_refs` keeps low-privilege `projection_digest` bit-for-bit identical. |
| `GATE-SEC-PROJ-03` | Full-page invariant | On a dataset with 90% hidden records, all non-terminal pages satisfy `len(items) == page_size` with zero count leak. |
| `GATE-SEC-PROJ-04` | AEAD cursor tamper & cross-principal/scope replay defense | Cross-principal/cross-scope replay, expired cursor/epoch, or 1-bit ciphertext/AAD mutation is 100% rejected with identical non-differentiating error (strict same-principal anti-replay verified when bounded consumption state is enabled). |
| `GATE-SEC-PROJ-05` | Existence, timing, and MIA bounds | Identical `404`/empty-list shape; DudeCT Welch's `|t| < 4.5`; BudgetLeak MIA ROC AUC `<= 0.52`. |
| `GATE-SEC-PROJ-06` | Bilingual normative parity | `docs/en` and `docs/zh-CN` match 100% on digest formula, AAD tuple, forbidden fields, and thresholds (`I-23`/`I-24`). |

## 7. Authoritative References

- OWASP API1:2023 (Broken Object Level Authorization) and OWASP API3:2023 (Broken Object Property Level Authorization)
- RFC 8785 (JSON Canonicalization Scheme), RFC 9380 (Domain Separation), and NIST Domain Separation Glossary
- Zanzibar (USENIX ATC '19) and OpenFGA Search with Permissions
- RFC 9110 (HTTP Semantics 403 vs 404), CWE-204, CWE-208, arXiv:2410.20142v1, and arXiv:2511.12043v1 (BudgetLeak MIA)
