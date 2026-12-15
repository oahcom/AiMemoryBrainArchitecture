---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/forget-legal-hold-retention-conflict-and-exception-lifecycle-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/forget-legal-hold-retention-conflict-and-exception-lifecycle-contract.md"
---

- Source: [Normative source specification](../../../09-security-governance/forget-legal-hold-retention-conflict-and-exception-lifecycle-contract.md)
- Source revision: 5ad05abe2dc06b6c2398166357c11a6c948fb0a3

# Forget & Legal Hold Dual-Track Split-State, Anti-Zombie Drain & Zero-PII Disclosure Contract (SEC15-06)

## 1. Scope, Authority & Zero-Overlap Boundaries
- **Closure**: Stage 1 zero-collision normative contract resolving the Forget vs. Legal Hold / statutory retention conflict gaps in `09-security-governance/forget-retention-backup-and-erasure-policy.md` (L81, L161, L173, L217–L223) and `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` (L192).
- **Zero-Overlap Delegation**: Consumes `SEC13-05` (`#3384`) `APR-2026-*` DSSE approvals by `apr_ref`, delegates online Tier-3 DEK shredding to `SEC15-01` (`#3446`), and hands off post-release physical purge to `SEC14-02` (`#3405`).
- **Owners**: **Owner I** (primary), **Owner D** (ForgetFence), **Owner G** (Track 2 WORM vault), **Owner F** (Track 1 online purge), **Owner A** (system governance).
- **Invariants**: `I-01`, `I-13`, `I-16`, `I-20`, `I-23`, `I-24`.

## 2. Dual-Track Split-State Precedence
- **Track 1 — Unconditional Online Operational Suppression (`I-20`, `I-13`)**: Regardless of Legal Hold status, the system MUST immediately install `ForgetFence`, purge online Runtime, Cache, vector/inverted indexes, and Context exposure, and shred online Tier-3 DEKs (`SEC15-01`) so active Agent/retrieval visibility is strictly `0`.
- **Track 2 — Conditional Legal Hold Isolated Vault**: Activated ONLY upon a valid `SEC13-05` `APR-2026-*` signed `LegalHoldRecord`. The minimal evidentiary slice is sealed into an isolated WORM/Object-Lock vault (`HOLD_QUARANTINED`) encrypted under a dedicated `kms-legal-hold-isolated` KMS domain (zero key sharing with online Runtime/Storage KMS), readable exclusively by dual-authorized `legal_discovery_read`. Without valid approval, the request MUST stay `Pending/Unknown` and escalate within `<= 72h`, never entering `PolicyException`.

## 3. `LegalHoldRecord` Schema, Anti-Wildcard & Anti-Zombie Lifecycle
- **Mandatory Approval & Basis**: `exception_id`, `apr_ref`, `approver_roles` (`SEALED_NON_DISCLOSURE` or `> 365d` mandates `LEGAL_COUNSEL + DPO_PRIVACY_OFFICER` dual-sign), `legal_basis ∈ { STATUTORY_RETENTION, LITIGATION_HOLD_FRCP37E, REGULATORY_INVESTIGATION, COURT_ORDER_SEALED, FINANCIAL_WORM_17A4 }`, `confidentiality_tier ∈ { STANDARD, SEALED_NON_DISCLOSURE }`.
- **Anti-Wildcard Targeting**: `target_scope: { tenant_id (single-tenant; '*' forbidden), subject_commitment (salted hash; zero plaintext PII), memory_object_ids[], lineage_root_hash, time_window, wildcard_prohibited: true }`.
- **Anti-Zombie Bounded TTL**: `effective_at`, bounded `review_due_at (<= 180d)`, bounded `max_hold_ttl (<= 365d; renewal requires explicit court-order ref)`, and `anti_zombie_auto_drain: { review_warning_lead: "P14D", expiry_grace_period: "P7D", on_unrenewed_expiry: "AUTO_RELEASE_AND_DRAIN" }`.
- **Autonomous Post-Release Drain (`I-16`)**: Explicit release or unrenewed expiry triggers `HOLD_QUARANTINED -> HOLD_RELEASED -> AUTO_REOPEN_PHYSICAL_ERASURE` (destroying `kms-legal-hold-isolated` vault key + handing off to `#3405` physical purge) `-> PhysicalErasureComplete` with zero user resubmission.

## 4. Zero-PII & Anti-Tipping-Off Subject Disclosure
- Subject-facing `ApprovedRetentionException` receipts MUST contain ONLY `{ request_id, operational_suppression_complete: true, deferral_category: "STATUTORY_OR_LEGAL_OBLIGATION", review_window, zero_pii_attestation_digest }`.
- Plaintext PII, docket numbers, agency names, and any schema, status-code, or timing difference distinguishing `COURT_ORDER_SEALED` from `STATUTORY_RETENTION` are strictly forbidden.

## 5. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-SEC15-LH-01` | Items under `ApprovedRetentionException` yield `0` hits across online Agent, Retrieval, Cache, and Index paths (`I-20`, `I-13`). |
| `GATE-SEC15-LH-02` | Missing valid `APR-2026-*` or missing dual-sign on sealed holds blocks `PolicyException`, keeping `Pending/Unknown` while enforcing Track 1 suppression. |
| `GATE-SEC15-LH-03` | `max_hold_ttl: null`, missing `review_due_at`, or `tenant_id: "*"` is rejected `100%` fail-closed. |
| `GATE-SEC15-LH-04` | Advancing clock past `review_due_at + expiry_grace_period` without renewal autonomously completes `HOLD_RELEASED -> AUTO_REOPEN_PHYSICAL_ERASURE -> PhysicalErasureComplete` without user resubmission (`I-16`). |
| `GATE-SEC15-LH-05` | Subject receipts for `STATUTORY_RETENTION` vs. `COURT_ORDER_SEALED` have `0` canary PII leaks and indistinguishable schema, status, and timing. |
| `GATE-SEC15-LH-06` | Online Runtime/Storage KMS credentials fail `100%` to decrypt `kms-legal-hold-isolated` vault slices; zero overlap with `#3384`/`#3405` and 1:1 EN/zh-CN parity (`I-23`, `I-24`). |
