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
- Source revision: a93013d35a4e1c31f08cf6509d588e931f0822ef
- Chinese counterpart: [历史 Schema 退场与校验器收敛治理契约](../../zh-CN/08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md)

**Authority & Scope:** Protocol lifecycle governance contract under `08-bmcp-protocol/` tracking Issue #3132 (related: #1873, #3104, #3122). Complements #3122's 6x6 version lifecycle alignment by establishing canonical freeze rules, non-canonical historical schema retirement windows, and validator convergence standards to stop unbounded directory bloat in `08-bmcp-protocol/`.

## 1. Canonical Version Freeze Rules

1. **Single Active Canonical Baseline:** At any release baseline, `08-bmcp-protocol/version-release-policy.yaml` designates the sole active canonical protocol version.
2. **Post-Freeze Immutability:** Once a protocol version reaches `Active-Canonical`, its normative JSON Schemas, wire error codes, and conformance vectors are immutable in place. Any breaking or additive schema change MUST allocate a new protocol version rather than mutating a frozen schema file.
3. **Mandatory Checksum Pinning:** Every canonical schema artifact MUST be recorded in the release policy manifest with its exact content SHA-256 digest and owning validator entrypoint.

## 2. Non-Canonical Historical Schema Lifecycle and Retirement Policy

To prevent `08-bmcp-protocol/` from growing without bound across historical minor/patch schemas (e.g., `1.2.0` through `1.2.16`), every non-canonical version MUST progress through four deterministic lifecycle states:

| Stage | Mutability | CI Validation Scope | Retention / Exit Rule |
|---|---|---|---|
| `Active-Canonical` | Frozen (immutable) | Full conformance + schema + negative-vector gates | Sole target for new adapters and new test development. |
| `Deprecated-ReadOnly` | Frozen (read-only; zero new features) | Regression-only compatibility verification | Entered upon promotion of a successor canonical version; retained for at most 2 minor release cycles. |
| `Archived-Frozen` | Frozen (read-only archive snapshot) | Checksum integrity check only (excluded from active validator expansion) | Moved out of active development surface after deprecation window expires; zero new validator forks permitted. |
| `Retired` | Removed from active runtime dispatch (metadata tombstoned in policy registry) | Reject at ingress with `PROTOCOL_VERSION_RETIRED` | Executed once zero active compatibility obligations remain and release policy records retirement commit SHA. |

## 3. Validator Convergence Standards

1. **Single Canonical Validator Entrypoint:** `08-bmcp-protocol` MUST converge onto one maintained canonical validator entrypoint dispatching by declared protocol version rather than accumulating parallel per-version validator script forks.
2. **No New Validator Per Historical Version:** Adding a new standalone validator script for any `Deprecated-ReadOnly` or `Archived-Frozen` schema version is prohibited.
3. **Anti-Bloat Admission Gate:** Any PR introducing a new protocol version MUST simultaneously declare the deprecation or retirement target for the superseded version in `version-release-policy.yaml` and verify zero orphaned validator files.
4. **Fail-Closed Version Dispatch:** Unknown, retired, or unpinned protocol versions MUST be rejected fail-closed at ingress (`PROTOCOL_VERSION_UNSUPPORTED` or `PROTOCOL_VERSION_RETIRED`); silent fallback to an older historical schema is strictly prohibited.

## 4. Falsifiable Governance Acceptance Vectors

| Vector ID | Scenario | Expected Governance / Runtime Result |
|---|---|---|
| `BMCP-GOV-01` | Attempt to mutate a frozen `Deprecated-ReadOnly` or `Archived-Frozen` schema file | Rejected by freeze policy; requires new version allocation if additive/breaking change is needed. |
| `BMCP-GOV-02` | Request arrives declaring a `Retired` historical schema version | Fail-closed rejection with `PROTOCOL_VERSION_RETIRED`; zero silent downgrade. |
| `BMCP-GOV-03` | PR introduces a duplicate standalone validator for an existing historical version | Rejected under Validator Convergence Standard §3.2; must route through canonical version-dispatched validator. |
