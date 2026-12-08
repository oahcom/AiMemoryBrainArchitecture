---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3132"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "English mirror of historical schema retirement and validator convergence governance contract (#3132)."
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
    source: "08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md"
---
# Historical Schema Retirement and Validator Convergence Governance

- Source: [Normative source specification](../../../08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md)
- Source revision: 2acc4cd47889cec83e2725306300a791cc57da9a
- Chinese counterpart: [历史 Schema 退场与校验器收敛治理契约](../../zh-CN/08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md)

**Authority & Scope:** Protocol directory governance contract under `08-bmcp-protocol/` tracking Issue #3132 (related: #1873, #3104, #3122). This document **does not introduce a parallel lifecycle state machine**; it projects historical schema freeze, retirement, and validator convergence rules strictly onto the authoritative **6-state BMCP lifecycle** defined in `08-bmcp-protocol/version-lifecycle-state-machine.md` and the machine-checked registry `08-bmcp-protocol/version-release-policy.yaml`.

## 1. Canonical and Phase 1 Baseline Freeze Rules

1. **Authoritative Slot Separation:** Per `version-lifecycle-state-machine.md` (§2, §4), `Phase 1 Baseline` (currently `bmcp.coc-jf10-unified-1.2.17`) and `Canonical Current` (currently `NOT_DECLARED`, at most one active globally) are distinct semantic slots in `version-release-policy.yaml`. Implementations MUST NOT alias or infer `Phase 1 Baseline` as `Canonical Current`.
2. **Closed Registry Enum Preservation:** This governance contract MUST NOT add unknown YAML keys or inject lifecycle state names into `version-release-policy.yaml`'s closed `allowed_artifact_statuses` (`CANDIDATE`, `DECIDED`, `SUPERSEDED`, `ARCHIVED`).
3. **Post-Freeze Immutability & Checksum Pinning:** Once an artifact is frozen in `Phase 1 Baseline` or `Canonical Current`, its normative JSON Schemas, wire error codes, and conformance vectors are immutable in place with exact SHA-256 digests recorded in `version-release-policy.yaml`. Any breaking or additive schema change MUST allocate a new protocol version.

## 2. Historical Schema Retirement Projected onto the Authoritative 6-State Lifecycle

To prevent `08-bmcp-protocol/` from unbounded directory bloat without violating `version-lifecycle-state-machine.md`, every historical version (including `1.2.0`–`1.2.16`) is governed strictly by the authoritative 6-state lifecycle and its mandatory Owner H + Owner A adjudication prerequisites:

| Authoritative 6-State Lifecycle | Schema Mutability | Validator & Directory Governance Rule | Mandatory Transition Prerequisite (per `version-lifecycle-state-machine.md`) |
|---|---|---|---|
| `Candidate` | Draft / under review | No production ingress; must use canonical validator harness (no standalone fork) | Owner H + Owner A joint signature to enter `Phase 1 Baseline` or `Canonical Current` |
| `Phase 1 Baseline` | Frozen (immutable) | Full conformance + schema + negative-vector gates | Owner H + Owner A joint deprecation notice with compatibility window boundary to enter `Deprecated` |
| `Canonical Current` | Frozen (immutable) | Full conformance + schema + negative-vector gates | Owner H + Owner A joint deprecation notice (or emergency supersession requiring Admission Close Fence + zero in-flight proof + compatibility-window closure proof [written ruling that window was never opened and is closed, or closure decision with effective time if previously opened] + complete `supersession_records`) |
| `Deprecated` | Frozen (read-only; zero new features) | Regression-only compatibility verification; zero new standalone validators permitted; all new requests fail-closed absent approved `legacy_compat_grant` | Activate and hold Admission Close Fence + close compatibility window + prove zero in-flight requests + write complete Owner H + A `supersession_records` (with `equivalence_evidence_refs` for protected families) to enter `Superseded` |
| `Superseded` | Frozen (read-only; runtime ingress prohibited) | Runtime ingress rejected fail-closed; excluded from active validator expansion; retains supersession pointer and read-only audit mapping | Historical audit read-only mapping and offline archive integrity check ready to enter `Archived` |
| `Archived` | Frozen terminal read-only archive | Offline audit/provenance integrity check only; zero runtime dispatch; cannot reactivate or roll back | Terminal state (no outgoing transitions) |

**No Automatic Inference for `1.2.0`–`1.2.16`:** Per `version-lifecycle-state-machine.md` §4, historical versions `1.2.0`–`1.2.16` MUST NOT be automatically classified as `Deprecated`, `Superseded`, or `Archived` based on SemVer ordering, file timestamps, or directory listing. Transitioning any historical artifact to `Deprecated` requires an Owner H + Owner A joint deprecation notice with compatibility-window conditions (without requiring or creating a supersession record); transitioning to `Superseded` requires explicit Owner H + Owner A joint adjudication, an active Admission Close Fence, zero in-flight proof, compatibility-window closure proof, and valid `supersession_records` entries in `version-release-policy.yaml`.

## 3. Validator Convergence Standards

1. **Single Canonical Validator Entrypoint:** `08-bmcp-protocol` MUST converge onto one maintained canonical validator entrypoint dispatching by declared protocol version rather than accumulating parallel per-version validator script forks.
2. **No New Validator Per Historical Version:** Adding a new standalone validator script for any `Deprecated`, `Superseded`, or `Archived` version is prohibited.
3. **Anti-Bloat Admission Gate:** Any PR introducing a new protocol version MUST register its artifact metadata in `version-release-policy.yaml`, record Owner H + A adjudication references for any superseded predecessor via `supersession_records`, and introduce zero orphaned validator scripts.
4. **Fail-Closed Version Dispatch:** Unknown, `Superseded`, or `Archived` protocol versions MUST be rejected fail-closed at ingress (`PROTOCOL_VERSION_UNSUPPORTED` or `PROTOCOL_VERSION_RETIRED`); silent downgrade to an older historical schema is strictly prohibited.

## 4. Falsifiable Governance Acceptance Vectors

| Vector ID | Scenario | Expected Governance / Runtime Result |
|---|---|---|
| `BMCP-GOV-01` | Attempt to mutate a frozen `Phase 1 Baseline`, `Deprecated`, `Superseded`, or `Archived` schema file | Rejected by freeze policy; requires new version allocation if additive/breaking change is needed. |
| `BMCP-GOV-02` | Attempt to mark `1.2.0`–`1.2.16` as `Superseded` without Owner H + A joint adjudication and valid `supersession_records` | Rejected fail-closed per `version-lifecycle-state-machine.md` §4; zero automatic SemVer inference. |
| `BMCP-GOV-03` | Request arrives declaring a `Superseded` or `Archived` historical schema version | Fail-closed rejection with `PROTOCOL_VERSION_RETIRED`; zero silent downgrade. |
| `BMCP-GOV-04` | PR introduces a duplicate standalone validator for a `Deprecated`/`Superseded`/`Archived` historical version | Rejected under Validator Convergence Standard §3.2; must route through canonical version-dispatched validator. |
