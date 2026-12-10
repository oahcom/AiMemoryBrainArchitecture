---
document_metadata:
  domain: "security-governance"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3407 (SEC14-04): Partial-scope projection domain-separated digest, stateless AEAD cursor, full-page invariant, and existence/timing/MIA side-channel defense"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch normative contract resolving Issue #3407 (SEC14-04); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
    canonical_scope: "Partial-scope projection domain-separated digest, stateless fixed-length AEAD cursor, pre-emission full-page invariant, and existence/timing/BudgetLeak MIA side-channel defense"
    canonical_scope_id: "security-governance/partial-scope-projection-digest-side-channel-defense"
    canonical_scope_keywords:
      - "security-governance"
      - "partial-scope-projection"
      - "aead-cursor"
      - "side-channel-defense"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md"
  steward: "Owner I (Lead Security Governance), Owner F (Runtime Retrieval & Pagination), Owner B (Projection Envelope Model), Owner G (Context Projection)"
---

# Partial-Scope Projection Domain-Separated Digest, Stateless AEAD Cursor, and Side-Channel Defense Contract (`SEC14-04`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Normative Contract for Issue `#3407` / `SEC14-04`)
> **Authority & Invariants**: Normatively hardens `09-security-governance/partial-scope-projection-addendum.md` and `09-security-governance/scope-and-revocation-policy.md` without modifying in-flight hot files (zero collision with `#3123`, `#3332`, and `#3254`). Strictly enforces canonical invariant `I-13` (explicit scope and authorization isolation) and `GOV-DOC-001`/`GOV-DOC-002` bilingual parity; does **not** introduce `I-25`.

## 1. Threat Model and Normative Scope

This contract closes four measurable information-leakage and broken-authorization attack surfaces (OWASP API1:2023 BOLA, OWASP API3:2023 BOPLA, CWE-204, CWE-208, and BudgetLeak MIA):
1. **Cross-scope digest leakage**: Reusing canonical `memory_version_id` or full-record `content_digest` enables low-privilege callers to infer edits or existence of unauthorized fields/scopes.
2. **Post-filtering short-page and count leakage**: Paginating before authorization filtering leaks filtered-out secret counts via `len(items) < page_size` short pages or exposed `total_count`/`filtered_count`.
3. **Cursor tampering and replay**: Plaintext or predictable pagination cursors allow boundary probing or cross-principal replay.
4. **Existence, timing, and budget-truncation side channels**: `403` vs. `404` discrepancies (CWE-204), execution-time differentials (CWE-208), and context-budget truncation membership inference (BudgetLeak MIA).

## 2. `ScopedProjectionEnvelope` and Effective Scope Intersection

- **Effective Scope Formula (`I-13`)**: Every projection request MUST compute `effective_scope = AuthoritativePrincipalScopes ∩ RequestedScopeSelector`. Client selectors MUST NEVER widen authorization beyond `AuthoritativePrincipalScopes`.
- **Mandatory Fields**: `is_canonical: false` (constant; MUST NEVER impersonate a canonical full view), opaque `projection_id`, `projection_digest`, `items[]`, and optional `next_cursor`.
- **Strictly Forbidden Plaintext Fields**: Responses MUST NEVER emit `memory_version_id`, canonical full `content_digest`, `total_count`, `filtered_count`, `redacted_count`, or `hidden_ref_count`.

## 3. Domain-Separated Projection Digest (RFC 8785 JCS)

- **Digest Formula**: `projection_digest = "sha256:" || hex(SHA256("aimba:scoped-proj:v1\n" || JCS(authorized_subset)))`.
- **Pre-JCS Normalization**: Before RFC 8785 JCS serialization, `entity_refs`, `relation_refs`, `source_refs`, and `provenance_refs` MUST be strictly pruned to the **visible authorized subset only** and deterministically sorted in lexicographical order so unauthorized references cannot leak via set hash or array ordering.

## 4. Pre-Emission Full-Page Invariant and Stateless Fixed-Length AEAD Cursor

- **Pre-Emission Filtering & Full-Page Invariant**: Authorization filtering MUST be pushed before page assembly/emission. Whenever the authorized result stream has remaining items, every non-terminal page MUST satisfy `len(items) == page_size` (zero filtering-induced short pages).
- **Stateless Fixed-Length AEAD Cursor**: `next_cursor` MUST be a stateless, fixed-length padded AEAD ciphertext whose AAD cryptographically binds `(tenant_id, principal_id, effective_scope_hash, query_fingerprint, key_epoch)`. Any cross-principal, cross-scope, expired-epoch, or 1-bit tampered cursor MUST be rejected with a uniform, non-differentiating error response.

## 5. Uniform Response Shape and Quantitative Side-Channel Bounds

| Side-Channel Surface | Normative Requirement / Quantitative Threshold |
|---|---|
| Existence Discrepancy (RFC 9110 / CWE-204) | Unauthorized single-object queries MUST return the exact same `404` shape as non-existent objects; unauthorized list queries return an empty set `[]` |
| Timing Side Channel (CWE-208 / DudeCT) | Execution-time statistical difference between unauthorized and non-existent paths MUST satisfy Welch's `|t| < 4.5` |
| Context Budget Membership Inference (BudgetLeak MIA) | Red-team MIA classifier ROC AUC MUST satisfy `<= 0.52` (indistinguishable from random guessing) |

## 6. Falsifiable Red-Team and CI Verification Gates (`GATE-SEC-PROJ-01`..`06`)

1. **`GATE-SEC-PROJ-01` (Forbidden Field Scan)**: Static and runtime response inspection MUST fail immediately if `memory_version_id`, canonical `content_digest`, `total_count`, `filtered_count`, `redacted_count`, `hidden_ref_count`, or `is_canonical != false` appears.
2. **`GATE-SEC-PROJ-02` (Digest Indistinguishability)**: Mutating unauthorized scope fields or hidden `provenance_refs` MUST leave the low-privilege principal's `projection_digest` bit-identical.
3. **`GATE-SEC-PROJ-03` (Full-Page Invariant)**: Paginating over a dataset with 90% unauthorized records MUST satisfy `len(items) == page_size` on every non-terminal page with zero count leakage.
4. **`GATE-SEC-PROJ-04` (AEAD Cursor Anti-Tamper & Anti-Replay)**: Replaying principal A's `next_cursor` as principal B or flipping 1 bit MUST be 100% rejected with a uniform error shape.
5. **`GATE-SEC-PROJ-05` (Existence, Timing & MIA Statistical Gate)**: Verify identical `404`/empty shapes, Welch's `|t| < 4.5`, and BudgetLeak MIA ROC AUC `<= 0.52`.
6. **`GATE-SEC-PROJ-06` (Bilingual Normative Parity)**: `docs/en` and `docs/zh-CN` mirrors MUST maintain 100% parity on the digest formula, AAD tuple, forbidden fields, and quantitative thresholds (`GOV-DOC-001`/`GOV-DOC-002`).
