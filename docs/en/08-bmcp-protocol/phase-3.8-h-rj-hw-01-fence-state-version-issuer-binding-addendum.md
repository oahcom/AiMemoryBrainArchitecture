---
document_metadata:
  domain: "protocol"
  role: "design-specification"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Owner ruling #3324 normative addendum; implementation and conformance remain unverified."
    usage_status: "Active"
    modification_status: "Modified"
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
    canonical_scope: "Phase 3.8 H-RJ-HW-01 Fence state-version and issuer binding normative addendum (Owner ruling #3324)"
    canonical_scope_id: "protocol/phase-3-8-h-rj-hw-01-fence-state-version-issuer-binding-addendum"
    canonical_scope_keywords:
      - "bmcp"
      - "fence-state-version"
      - "issuer-binding"
      - "h-rj-hw-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/phase-3.8-h-rj-hw-01-fence-state-version-issuer-binding-addendum.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/phase-3.8-h-rj-hw-01-fence-state-version-issuer-binding-addendum.md"
---

# Phase 3.8 H-RJ-HW-01 — Fence State-Version and Issuer Binding Addendum (Owner Ruling #3324)

- Source: [08-bmcp-protocol/phase-3.8-h-rj-hw-01-fence-state-version-issuer-binding-addendum.md](../../../08-bmcp-protocol/phase-3.8-h-rj-hw-01-fence-state-version-issuer-binding-addendum.md)
- Source revision: 69e3b26c97b02cb4aeecf6f00548f8ae3bda6fe1
- **Document ID:** `PHASE-3.8-H-RJ-HW-01-FENCE-STATE-VERSION-ISSUER-BINDING-ADDENDUM`
- **Status:** `NORMATIVE ADDENDUM`
- **Related issue:** `#3324`

## 13. Normative Fence state-version and issuer binding (Owner ruling #3324)

Every forgetFenceCurrentnessProof MUST carry three mandatory, independently validated fields: fence_state_version (canonical non-negative decimal string matching ^(0|[1-9][0-9]*)$), issuer_authority_id (stable D-authorized Authority identifier), and issuer_key_id (the actual signing-key identifier). These fields are target normative contract fields for H-RJ-HW-01; their JSON Schema upgrade in `bmcp.recovery-join-1.0.2.schema.json` is deferred to the Rust `bmcp-protocol` implementation phase together with the `bmcp.h-idempotency-receipt-1.0.0.schema.json` (`H_IDEMPOTENCY_RECEIPT`) schema so that the current 22/22 message-type schema inventory remains consistent until implementation. The issuer Authority and Key are separate identities; neither ledger ID nor key ID may substitute for the Authority ID.

D MUST advance fence_state_version monotonically whenever a Fence state change affects proof validity. H MUST compare the proof's version, revocation/replacement state, and issuer authorization against one authoritative D state read at each use. The state version is distinct from forget_fence_generation and its high-water; they MUST NOT be substituted or compared across namespaces. A mismatch or lower/superseded generation without explicit revocation is STALE; malformed or missing fields, explicit binding conflict, explicit Fence revocation, or revoked Authority/Key authorization is INVALID; unavailable or contradictory authoritative state is UNKNOWN. STALE MUST NOT be collapsed into INVALID, and no STALE/UNKNOWN proof authorizes disclosure.

Normal Key rotation does not invalidate historical proofs while their Fence state version remains current and the old Key has not been retroactively revoked. Authority-level revocation invalidates every proof relying on that Authority independently of Key status. Key-level and Authority-level revocation MUST be evaluated separately. These fields provide structural identity/version binding only; schema validation does not authenticate D signatures or establish currentness.
