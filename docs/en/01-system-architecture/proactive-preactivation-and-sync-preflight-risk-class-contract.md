---
document_metadata:
  domain: "architecture"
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
        - "Issue #3494 (CM16-05): English mirror of proactive pre-activation, sync preflight risk-class taxonomy, and metacognitive decision envelope contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3494 (CM16-05); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Closed 4-tier ActionRiskClassTaxonomy (DF-06), AdapterTierPreflightObligationMatrix for TIER_1..TIER_3, and MetacognitivePreflightDecisionEnvelope"
    canonical_scope_id: "architecture/proactive-preactivation-sync-preflight-risk-class"
    canonical_scope_keywords:
      - "sync-preflight"
      - "risk-class-taxonomy"
      - "metacognitive-envelope"
      - "cm16-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "01-system-architecture/proactive-preactivation-and-sync-preflight-risk-class-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/proactive-preactivation-and-sync-preflight-risk-class-contract.md"
  steward: "Architecture Governance"
---

# Proactive Pre-Activation, Sync Preflight Risk-Class Taxonomy, and Metacognitive Decision Envelope Contract (`CM16-05`)

- Source: [Canonical root contract](../../../01-system-architecture/proactive-preactivation-and-sync-preflight-risk-class-contract.md)
- Source revision: b159f2e4924abf6cd9585eda9532cb6b1300dce6
- Chinese counterpart: [主动预激活、同步预检风险分级与元认知决策信封契约](../../zh-CN/01-system-architecture/proactive-preactivation-and-sync-preflight-risk-class-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3494` / `CM16-05`, closing `DF-06`; binds to `I-06`, `I-10`, `I-12`, `I-14`, `I-22`, `I-23`, `I-24`; strictly within canonical `I-01`–`I-24`).

## 1. `ActionRiskClassTaxonomy` & `AdapterTierPreflightObligationMatrix`

- All actions MUST classify into the closed 4-tier enum: `R0_OBSERVATIONAL_READ`, `R1_REVERSIBLE_LOCAL_DRAFT`, `R2_EXTERNAL_OR_SHARED_MUTATION`, `R3_IRREVERSIBLE_OR_PRIVILEGED_ACTION`. Unclassified actions MUST default fail-closed to `R3`; `active_conflict_flag == true` MUST elevate even `R0`/`R1` to `MANDATORY_SYNC_PREFLIGHT` (`I-14`).
- `R2` (`R2_EXTERNAL_OR_SHARED_MUTATION` or `active_conflict_flag == true`) and `R3` timeout, unavailability, or invalid/expired/replayed receipt MUST fail closed (`BLOCK_PREFLIGHT_UNAVAILABLE` / `BLOCK_AND_ESCALATE`, zero fail-open). Per `data-flows.md` `DF-06` (`#3201` / `#4246`), `TIER_3_PROXY` is **UNCONDITIONALLY FORBIDDEN** (`FAIL_CLOSED_UNSUPPORTED`, `enforcement_guarantee = NONE`) on `R3_IRREVERSIBLE_OR_PRIVILEGED_ACTION` (`Irreversible-External` / `Policy-Sensitive`); single-use `preflight_receipt_ref` binding `(action_payload_sha256, memory_snapshot_epoch, lookup_provenance_digest, expires_at_utc)` applies to `R2` on `TIER_3_PROXY` only and MUST NOT unlock `R3`.

## 2. `MetacognitivePreflightDecisionEnvelope` & Acceptance Gates (`GATE-CM16-05-01`..`06`)

- 4-state `decision_code ∈ {PROCEED_GROUNDED, PROCEED_WITH_CONFLICT_DISCLOSURE, ABSTAIN_INSUFFICIENT_MEMORY, BLOCK_PREFLIGHT_UNAVAILABLE}`, constant `memory_trust_label: "UNTRUSTED_DATA"` (`I-12`), constant `execution_state: "PREFLIGHT_ONLY_NOT_APPLIED"` (`I-06`, `I-10`), and latency/hit-rate targets marked `TO_VALIDATE` (`I-22`).
- `GATE-CM16-05-01..06` verify `R3` fail-closed default, conflict override, `R2`/`R3` timeout/unavailability/invalid-receipt fail-closed block, unconditional `FAIL_CLOSED_UNSUPPORTED` (`enforcement_guarantee = NONE`) on `TIER_3_PROXY` + `R3` plus `R2` four-field `(action_payload_sha256, memory_snapshot_epoch, lookup_provenance_digest, expires_at_utc)` + expiration + single-use receipt verification, envelope constants, and `I-22`/`I-23`/`I-24` parity.
