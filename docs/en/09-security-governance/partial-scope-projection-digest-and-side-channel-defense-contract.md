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
        - "Issue #3407 (SEC14-04): English mirror of partial-scope projection digest, stateless AEAD cursor, and side-channel defense contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3407 (SEC14-04); runtime verification remains OPEN/Unverified."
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
    canonical_status: "Non-Canonical"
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
    source: "09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md"
  steward: "Owner I (Lead Security Governance), Owner F (Runtime Retrieval & Pagination), Owner B (Projection Envelope Model), Owner G (Context Projection)"
---

# Partial-Scope Projection Domain-Separated Digest, Stateless AEAD Cursor, and Side-Channel Defense Contract (`SEC14-04`)

- Source specification: [Canonical root contract](../../../09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md)
- Source revision: 3c0c9d9438ab44322223f2e19cdb75a19b1798f3
- Chinese counterpart: [Partial-Scope 投影域分离摘要、防短页泄露无状态 AEAD 游标与抗存在性/时序侧信道契约](../../zh-CN/09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Normative Contract for Issue `#3407` / `SEC14-04`; enforces `I-13` and `GOV-DOC-001`/`GOV-DOC-002`; does not introduce `I-25`).

## 1. `ScopedProjectionEnvelope` and Domain-Separated Digest

- **Effective Scope (`I-13`)**: Compute `effective_scope = AuthoritativePrincipalScopes ∩ RequestedScopeSelector` (never widen via client selectors).
- **Mandatory vs. Forbidden Fields**: Emit `is_canonical: false`, opaque `projection_id`, `projection_digest`, `items[]`, and optional `next_cursor`. Strictly forbid `memory_version_id`, canonical full `content_digest`, `total_count`, `filtered_count`, `redacted_count`, and `hidden_ref_count`.
- **Digest Formula (RFC 8785 JCS)**: `projection_digest = "sha256:" || hex(SHA256("aimba:scoped-proj:v1\n" || JCS(authorized_subset)))`. Before JCS serialization, prune `entity_refs`, `relation_refs`, `source_refs`, and `provenance_refs` to visible authorized elements only and sort lexicographically.

## 2. Full-Page Invariant, Stateless AEAD Cursor, and Side-Channel Bounds

- **Pre-Emission Full-Page Invariant**: Filter before pagination; every non-terminal page MUST satisfy `len(items) == page_size` whenever authorized records remain (zero short-page leakage).
- **Stateless Fixed-Length AEAD Cursor**: Encrypt and pad `next_cursor` to fixed length with AAD `(tenant_id, principal_id, effective_scope_hash, query_fingerprint, key_epoch)`; reject cross-principal, cross-scope, or 1-bit tampered cursors with a uniform error shape.
- **Quantitative Side-Channel Defenses**: Identical `404` shape for unauthorized vs. non-existent single objects (empty list `[]` for list queries; RFC 9110 / CWE-204), timing Welch's `|t| < 4.5` (CWE-208 / DudeCT), and BudgetLeak MIA ROC AUC `<= 0.52`.

## 3. Red-Team and CI Verification Gates (`GATE-SEC-PROJ-01`..`06`)

- `GATE-SEC-PROJ-01`: Fail if any forbidden field or `is_canonical != false` appears.
- `GATE-SEC-PROJ-02`: Bit-identical `projection_digest` when hidden fields or `provenance_refs` mutate.
- `GATE-SEC-PROJ-03`: 90%-hidden dataset pagination strictly satisfies `len(items) == page_size` on all non-terminal pages.
- `GATE-SEC-PROJ-04`: 100% uniform rejection of cross-principal or 1-bit tampered `next_cursor`.
- `GATE-SEC-PROJ-05`: Verify uniform `404`/empty shapes, Welch's `|t| < 4.5`, and BudgetLeak MIA ROC AUC `<= 0.52`.
- `GATE-SEC-PROJ-06`: 100% EN/zh-CN parity on digest formula, AAD fields, and statistical thresholds (`GOV-DOC-001`/`GOV-DOC-002`).
