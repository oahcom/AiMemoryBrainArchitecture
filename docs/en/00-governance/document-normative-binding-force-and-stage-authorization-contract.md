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
        - "Issue #3729 (PG7-06): English mirror of document normative binding-force firewall (DEC-19 -> DEC-20), 5-axis authority-inflation prevention, and engineering-handoff gate contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3729 (PG7-06) pinned to root blob ee9f1c4fa31e46e789725eee6552e264e8dbb370; runtime verification remains OPEN/Unverified."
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
    canonical_scope: "5-axis 432-combination short-circuit binding-force truth table, DEC-19->DEC-20 non-self-approved stage2 envelope, and DEC-18/I-21 downstream firewall"
    canonical_scope_id: "security-governance/document-normative-binding-force-stage-authorization"
    canonical_scope_keywords:
      - "binding-force-firewall"
      - "authority-inflation"
      - "dec-19-dec-20"
      - "pg7-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "00-governance/document-normative-binding-force-and-stage-authorization-contract.md"
    en: null
    zh-CN: "docs/zh-CN/00-governance/document-normative-binding-force-and-stage-authorization-contract.md"
  steward: "Owner A (Primary: Release Governance), Owner B-I"
---

# Document Normative Binding-Force Firewall (`DEC-19 -> DEC-20`), 5-Axis Authority-Inflation Prevention, and Engineering-Handoff Authorization Gate Contract (`PG7-06`)

- Source: [Canonical root contract](../../../00-governance/document-normative-binding-force-and-stage-authorization-contract.md)
- Source revision: e97e4b4f320ad7666103ffadcf168b20c70c6194
- Chinese counterpart: [文档规范绑定力防火墙（DEC-19 -> DEC-20）、5 轴权威膨胀防控与工程交接授权门禁契约](../../zh-CN/00-governance/document-normative-binding-force-and-stage-authorization-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3729` / `PG7-06`; binds to `I-05`, `I-14`, `I-21`, `I-22`, `I-23`, `I-24`; MUST NOT introduce any invariant beyond `I-01..I-24`).

## 1. `binding_force_evaluation_record` (5-Axis 432-Combination Short-Circuit Truth Table)

- Establishes an 11-level priority short-circuit rule mapping all `432` combinations of 5-axis document metadata deterministically to `BINDING_REQUIREMENT | INFORMATIVE_RECORD_ONLY | PROHIBITED_COMBINATION`.
- Explicitly blocks authority-inflation combinations (`Approved + Active + Canonical + Informative + Unverified` or `Unverified` entering `BINDING_REQUIREMENT`) and adjudicates existing repository drift samples (`context-staging-and-cache-policy.md`, `forget-fence-operation-and-publication-gate.md`, `phase-1-domain-model-freeze.md`).

## 2. `stage2_authorization_envelope` (`DEC-19 -> DEC-20`) & `downstream_consumption_firewall` (`DEC-18`, `I-21`)

- **Stage-2 Authorization Envelope**: Requires `DEC-19` (`#1037`) `VERIFIED_COMPLETE` proof reference, `closed_target_whitelist[]`, separation of duties (`author_id != approver_id`), and explicit `authorizes_downstream_crates: false`.
- **Downstream Consumption Firewall (`oahcom/AiMemoryBrain`)**: Read-only consumption permits ONLY frozen, verified `BINDING_REQUIREMENT` slices; `INFORMATIVE_RECORD_ONLY`, `Unverified`, `OPEN`, `CANDIDATE`, and `TO_VALIDATE` items are hard-blocked.
- **11 Fail-Closed Error Codes**: 7 `ERR_BINDING_*`, 2 `ERR_STAGE2_*`, and 2 `ERR_FIREWALL_*` codes.

## 3. Falsifiable Acceptance Gates (`GATE-PG7-06-01`..`06`)

- `GATE-PG7-06-01`: Exhaustive 5-axis `432`-combination truth table with 0 unmapped cells and detection of all 3 repository samples.
- `GATE-PG7-06-02`: `Approved+Active+Canonical+Informative+Unverified` returns `PROHIBITED_COMBINATION` + `ERR_BINDING_*`.
- `GATE-PG7-06-03`: Missing `#1037 VERIFIED_COMPLETE` or self-approval returns `ERR_STAGE2_*`.
- `GATE-PG7-06-04`: Enforces `closed_target_whitelist[]` and `authorizes_downstream_crates: false`.
- `GATE-PG7-06-05`: Downstream firewall blocks `OPEN`/`TO_VALIDATE` items (`DEC-18`, `I-21`).
- `GATE-PG7-06-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity passes (`I-23`/`I-24`).
