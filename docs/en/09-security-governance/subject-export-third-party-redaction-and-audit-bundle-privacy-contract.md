---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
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
      last_verification_note: null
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/subject-export-third-party-redaction-and-audit-bundle-privacy-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/subject-export-third-party-redaction-and-audit-bundle-privacy-contract.md"
---

- Source: [Normative source specification](../../../09-security-governance/subject-export-third-party-redaction-and-audit-bundle-privacy-contract.md)
- Source revision: 9fa4fb327030cf41781f00f0bb20620c835933f3

# Subject Export, Multi-Party Third-Party PII Redaction & Zero-Plaintext DSSE Audit-Bundle Contract (SEC16-06)

## 1. Scope, Authority & Zero-Overlap Boundaries
- **Closure**: Stage 1 zero-collision normative contract closing `SEC16-06` (`#3489`) for GDPR Art. 15/20 subject exports, multi-party third-party PII redaction, non-canonical export projection digests, and zero-plaintext DSSE audit bundles (closing `external-recipient proof OPEN` and `INT-P0-03 OPEN`).
- **Deferred Stage 2 Backlinks**: Post-merge index backlinks will connect `09-security-governance/partial-scope-projection-addendum.md` (§1 Projection Rules) and `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` (§1 Target Inventory & §4 Completion Evidence).
- **Zero-Overlap Boundaries**: Does not overlap with `PG4-05` (`#3427`), `SEC14-04` (`#3407`), or `SEC15-06` (`#3451`).
- **Owners**: **Owner I** (Security / Isolation, primary); **Owner D** (Memory Brain), **Owner B** (Schema / Core Contracts), **Owner H** (Protocol / Export Delivery).
- **Invariants Bound**: `I-05`, `I-13`, `I-20`, `I-23`, `I-24`.

## 2. SubjectExportAuthorizationEnvelope & Pre-Release N9 Recheck
- Every export execution MUST be authorized by a signed `SubjectExportAuthorizationEnvelope`: `(export_request_id, subject_principal_id, requester_principal_id, delegation_proof_ref, export_kind, legal_basis_filter, snapshot_cursor, i_permission_epoch, authoritative_forget_fence_generation, expires_at_utc <= 24h)`.
- `export_kind` is closed to `{DSAR_ART15_ACCESS, PORTABILITY_ART20_EXPORT, COMPLIANCE_AUDIT_BUNDLE}`.
- **Mandatory `pre_release_n9_recheck`**: Immediately prior to byte release, the runtime MUST re-verify `i_permission_epoch` and `authoritative_forget_fence_generation`. Any mismatch fails closed with `DENY_EPOCH_DRIFT` or `DENY_FENCE_ADVANCE` and releases `0` bytes.

## 3. MultiPartyRedactionPipelineContract (4 Deterministic Stages)
1. **Stage 1 — ForgetFence & Scope Filter**: Drop all records excluded by `authoritative_forget_fence_generation` or scope bounds. For `PORTABILITY_ART20_EXPORT`, retain ONLY `{CONSENT, CONTRACT}` provided or observed data and drop all `INFERRED_OR_DERIVED` records.
2. **Stage 2 — Third-Party PII & Co-Owned Claim Projection**: Redact non-subject third-party PII and co-owned claim spans deterministically with `[REDACTED_THIRD_PARTY]`.
3. **Stage 3 — Graph-Edge / Count / Summary Re-Projection + Option B Digest**: Filter excluded graph edge references, recompute aggregate counts strictly over surviving records, discard cached pre-redaction summaries, strip canonical `content_digest`, and mint non-canonical `export_projection_id` and `projection_content_digest` using ephemeral key `K_export_ephemeral`.
4. **Stage 4 — Deterministic Provenance Substitution**: Replace missing provenance links with `provenance_unavailable_reason` in `{"redacted_by_third_party_privacy", "redacted_by_forget_fence"}`, preferring `"redacted_by_third_party_privacy"` when both apply, emitting zero deleted edge IDs or exact redacted counts.

## 4. ZeroPlaintextExportAuditReceipt (DSSE)
- Emitted as a DSSE envelope with `payloadType: "application/vnd.aimba.export-audit-receipt.v1+json"`.
- **Required Fields**: periodic HMAC subject/requester pseudonyms, `n9_pre_release_recheck_digest`, `non_canonical_export_bundle_sha256`, `external_recipient_proof_ref` (mandatory for Art. 20 direct controller-to-controller transfers, closing `external-recipient proof OPEN` & `INT-P0-03 OPEN`), and `k >= 5` bucketed record counts restricted to `{"0", "1..4_SUPPRESSED", "5..24", "25..99", "100+"}`.
- **Zero-Plaintext Guarantee**: Receipts MUST contain zero raw memory plaintext, zero summary text, and zero canonical `content_digest` values.

## 5. Falsifiable Verification Gates
- `GATE-SEC16-06-01`: Verify `expires_at_utc > 24h` is rejected and `pre_release_n9_recheck` returns `DENY_EPOCH_DRIFT` or `DENY_FENCE_ADVANCE` with `0` bytes released on drift.
- `GATE-SEC16-06-02`: Verify `PORTABILITY_ART20_EXPORT` retains only `{CONSENT, CONTRACT}` provided/observed data and excludes all `INFERRED_OR_DERIVED` items.
- `GATE-SEC16-06-03`: Verify third-party PII and co-owned spans are projected as `[REDACTED_THIRD_PARTY]` with cached summaries discarded and counts recomputed.
- `GATE-SEC16-06-04`: Verify canonical `content_digest` is stripped and Option B `export_projection_id` / `projection_content_digest` are minted via `K_export_ephemeral`.
- `GATE-SEC16-06-05`: Verify Stage 4 prefers `"redacted_by_third_party_privacy"` over `"redacted_by_forget_fence"` and emits zero deleted edge IDs.
- `GATE-SEC16-06-06`: Verify DSSE receipt uses `application/vnd.aimba.export-audit-receipt.v1+json`, enforces `k >= 5` count buckets, requires `external_recipient_proof_ref` for Art. 20 transfers, and contains zero plaintext or canonical `content_digest`.
