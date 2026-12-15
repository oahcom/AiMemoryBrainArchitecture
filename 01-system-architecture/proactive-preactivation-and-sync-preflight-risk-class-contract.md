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
        - "Issue #3494 (CM16-05): ActionRiskClassTaxonomy (DF-06), AdapterTierPreflightObligationMatrix, and MetacognitivePreflightDecisionEnvelope"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3494 (CM16-05); runtime conformance remains OPEN/Unverified."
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
    source: null
    en: "docs/en/01-system-architecture/proactive-preactivation-and-sync-preflight-risk-class-contract.md"
    zh-CN: "docs/zh-CN/01-system-architecture/proactive-preactivation-and-sync-preflight-risk-class-contract.md"
  steward: "Architecture Governance"
---

# Proactive Pre-Activation, Sync Preflight Risk-Class Taxonomy, and Metacognitive Decision Envelope Contract (`CM16-05`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3494` / `CM16-05`, closing `DF-06`)
> **Authority & Boundaries**: Complements `01-system-architecture/data-flows.md` (`DF-06`), `01-system-architecture/component-interactions.md`, and `01-system-architecture/system-architecture-specification.md` via deferred Stage-2 back-links for zero file collision. Strictly binds to `I-06`, `I-10`, `I-12`, `I-14`, `I-22`, `I-23`, `I-24` (strictly within the 24 canonical invariants `I-01`–`I-24`).

## 1. `ActionRiskClassTaxonomy` (Closes `DF-06`)

All agent actions MUST classify into a closed 4-tier risk taxonomy:
- `R0_OBSERVATIONAL_READ`: Read-only observational queries (async prefetch permitted unless conflict override applies).
- `R1_REVERSIBLE_LOCAL_DRAFT`: Locally reversible draft/staging actions.
- `R2_EXTERNAL_OR_SHARED_MUTATION`: External or shared-state mutations requiring mandatory synchronous preflight.
- `R3_IRREVERSIBLE_OR_PRIVILEGED_ACTION`: Irreversible, destructive, or privileged operations requiring strict fail-closed synchronous preflight.
- **Fail-Closed Default**: Any unclassified or unknown action MUST default to `R3_IRREVERSIBLE_OR_PRIVILEGED_ACTION`.
- **Conflict Override (`I-14`)**: Whenever `active_conflict_flag == true`, even `R0`/`R1` actions MUST escalate to `MANDATORY_SYNC_PREFLIGHT`.

## 2. `AdapterTierPreflightObligationMatrix`

| Adapter Tier | `R0` / `R1` (No Conflict) | `R2` or `active_conflict_flag == true` | `R3_IRREVERSIBLE_OR_PRIVILEGED_ACTION` |
|---|---|---|---|
| `TIER_1_NATIVE` | Async pre-activation allowed | Mandatory sync preflight | Mandatory sync preflight; timeout -> `BLOCK_AND_ESCALATE` |
| `TIER_2_SIDECAR` | Async pre-activation allowed | Mandatory sync preflight | Mandatory sync preflight; timeout -> `BLOCK_AND_ESCALATE` |
| `TIER_3_PROXY` | Async pre-activation allowed | Mandatory sync preflight + single-use `preflight_receipt_ref` | **UNCONDITIONALLY FORBIDDEN** (`FAIL_CLOSED_UNSUPPORTED`, `enforcement_guarantee = NONE`, per `data-flows.md` `DF-06` / `#3201` / `#4246`); `preflight_receipt_ref` MUST NOT unlock `R3` on `TIER_3_PROXY` |

- Any timeout, unavailability, or invalid/expired/replayed `preflight_receipt_ref` on `R2_EXTERNAL_OR_SHARED_MUTATION` (or `active_conflict_flag == true`) or `R3_IRREVERSIBLE_OR_PRIVILEGED_ACTION` MUST fail closed (`BLOCK_PREFLIGHT_UNAVAILABLE` / `BLOCK_AND_ESCALATE`, zero fail-open execution).
- Single-use `preflight_receipt_ref` (applicable to `R2_EXTERNAL_OR_SHARED_MUTATION` on `TIER_3_PROXY` ONLY; NEVER sufficient to unlock `R3_IRREVERSIBLE_OR_PRIVILEGED_ACTION` on `TIER_3_PROXY`) MUST cryptographically bind `(action_payload_sha256, memory_snapshot_epoch, lookup_provenance_digest, expires_at_utc)`.

## 3. `MetacognitivePreflightDecisionEnvelope`

- 4-state `decision_code ∈ {PROCEED_GROUNDED, PROCEED_WITH_CONFLICT_DISCLOSURE, ABSTAIN_INSUFFICIENT_MEMORY, BLOCK_PREFLIGHT_UNAVAILABLE}`.
- Immutable constant `memory_trust_label: "UNTRUSTED_DATA"` (`I-12`).
- Immutable constant `execution_state: "PREFLIGHT_ONLY_NOT_APPLIED"` (`I-06`, `I-10`).
- All latency and hit-rate calibration budgets remain explicitly marked `TO_VALIDATE` (`I-22`).

## 4. Falsifiable Acceptance Gates (`GATE-CM16-05-01`..`06`)

- `GATE-CM16-05-01`: Unclassified action risk tier defaults fail-closed to `R3_IRREVERSIBLE_OR_PRIVILEGED_ACTION`.
- `GATE-CM16-05-02`: `active_conflict_flag == true` forces `MANDATORY_SYNC_PREFLIGHT` and forbids `PROCEED_GROUNDED` without conflict disclosure (`I-14`).
- `GATE-CM16-05-03`: Simulated preflight timeout, unavailability, or invalid receipt on `R2` or `R3` yields `BLOCK_PREFLIGHT_UNAVAILABLE` (`BLOCK_AND_ESCALATE`) with zero fail-open execution.
- `GATE-CM16-05-04`: `TIER_3_PROXY` attempting `R3_IRREVERSIBLE_OR_PRIVILEGED_ACTION` (`Irreversible-External` / `Policy-Sensitive`) ALWAYS fails closed unconditionally with `FAIL_CLOSED_UNSUPPORTED` (`enforcement_guarantee = NONE`) even if a valid `preflight_receipt_ref` is presented; on `R2`, `TIER_3_PROXY` MUST verify all four bound fields `(action_payload_sha256, memory_snapshot_epoch, lookup_provenance_digest, expires_at_utc)`, non-expiration, and single-use replay rejection.
- `GATE-CM16-05-05`: Any envelope omitting `memory_trust_label == "UNTRUSTED_DATA"` or emitting `execution_state != "PREFLIGHT_ONLY_NOT_APPLIED"` fails CI (`I-06`, `I-10`, `I-12`).
- `GATE-CM16-05-06`: `I-22` honesty & `I-23`/`I-24` bilingual parity confirm latency/hit-rate targets stay `TO_VALIDATE` and all 3 bilingual files ship together.
