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
      last_verified_date: "2026-12-15"
      last_verification_note: "English mirror of historical schema retirement and validator convergence governance contract (#3132, #3366, #3323); the canonical validator path is scoped as a planned target pending PR #3982; verified against root blob 67d7662f9acc99a3353209d7eb27c4058cb5f4bd."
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
- Source revision: 67d7662f9acc99a3353209d7eb27c4058cb5f4bd
- Chinese counterpart: [历史 Schema 退场与校验器收敛治理契约](../../zh-CN/08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md)

**Authority & Scope:** Protocol directory governance contract under `08-bmcp-protocol/` tracking Issue #3132 (related: #1873, #3104, #3122). This document **introduces zero parallel lifecycle states**; it projects schema freeze, retirement, and validator convergence strictly onto the authoritative **6-state BMCP lifecycle** in `08-bmcp-protocol/version-lifecycle-state-machine.md` and the machine-checked registry `08-bmcp-protocol/version-release-policy.yaml`.

## 1. Authoritative Slot Freeze & Registry Boundaries

1. **Slot Separation:** Per `version-lifecycle-state-machine.md` (§2, §4), `Phase 1 Baseline` (currently `bmcp.coc-jf10-unified-1.2.17`) and `Canonical Current` (currently `NOT_DECLARED`, at most one globally) are distinct slots in `version-release-policy.yaml`. Implementations MUST NOT alias or infer `Phase 1 Baseline` as `Canonical Current`.
2. **Closed Registry Enum:** Governance MUST NOT add unknown YAML keys or inject lifecycle state names into `version-release-policy.yaml`'s closed `allowed_artifact_statuses` (`CANDIDATE`, `DECIDED`, `SUPERSEDED`, `ARCHIVED`).
3. **Post-Freeze Immutability:** Once frozen in `Phase 1 Baseline` or `Canonical Current`, normative JSON Schemas, wire error codes, and conformance vectors are immutable in place with SHA-256 digests pinned in `version-release-policy.yaml`; any additive or breaking schema change MUST allocate a new protocol version.

## 2. Historical Schema Retirement (Projected onto the 6-State Lifecycle)

Every historical version (including `1.2.0`–`1.2.16`) is governed solely by the authoritative 6-state lifecycle below. Historical versions MUST NOT be auto-classified as `Deprecated`, `Superseded`, or `Archived` by SemVer order, timestamps, or directory listing (fail-closed per `version-lifecycle-state-machine.md` §4):

| Authoritative State | Schema Mutability | Validator & Ingress Rule | Mandatory Transition Prerequisite (Owner H + Owner A) |
|---|---|---|---|
| `Candidate` | Draft / review | No production ingress; canonical validator harness only (no standalone fork) | Joint signature to enter `Phase 1 Baseline` or `Canonical Current` only (direct `Candidate -> Deprecated`, `Candidate -> Superseded`, and `Candidate -> Archived` transitions are PROHIBITED by the authoritative 6x6 matrix in `version-lifecycle-state-machine.md` §3) |
| `Phase 1 Baseline` | Frozen (immutable) | Full conformance, schema, and negative-vector gates | Joint deprecation notice + compatibility window to enter `Deprecated` |
| `Canonical Current` | Frozen (immutable) | Full conformance, schema, and negative-vector gates | Joint deprecation notice (or emergency supersession with Admission Close Fence + zero in-flight proof + compatibility-window closure proof [written ruling that window was never opened and is closed, or closure decision with effective time if previously opened] + complete `supersession_records`) |
| `Deprecated` | Frozen (read-only) | Regression-only compatibility via canonical validator; because no approved `legacy_compat_grant` schema or independent validator currently exists, all `Deprecated` new requests MUST unconditionally fail closed today; future grant-based admission within the compatibility window is permitted only after `version-lifecycle-state-machine.md` §5.1's independent grant schema, independent validator, and runtime enforcement are all formally approved and enabled (and the grant passes all §5.1 checks) | Active Admission Close Fence + closed compatibility window + zero in-flight proof + complete `supersession_records` (with `equivalence_evidence_refs` for protected families) to enter `Superseded` |
| `Superseded` | Frozen (read-only) | Runtime ingress rejected fail-closed (`PROTOCOL_VERSION_RETIRED`); retains supersession pointer and audit mapping | Audit read-only mapping + offline archive integrity check to enter `Archived` |
| `Archived` | Frozen terminal | Offline provenance check only; zero runtime dispatch; irreversible | Terminal (no outgoing transitions) |

**No Automatic Inference & Historical `1.2.0`–`1.2.16` Governance Boundary (Issue #3366):** Per the authoritative 6x6 matrix and global invariants in `version-lifecycle-state-machine.md` (§3–§4, lines 67, 85, 93), direct `Candidate -> Archived` transitions are **PROHIBITED** and historical versions `1.2.0`–`1.2.16` MUST NOT be auto-classified as `Deprecated`, `Superseded`, or `Archived`. Their retirement scope, per-artifact disposition, and effective date require formal Owner H + Owner A joint adjudication recorded in `version-release-policy.yaml` without fabricating `supersession_records` or altering the closed 4-value `allowed_artifact_statuses` enum (`CANDIDATE`, `DECIDED`, `SUPERSEDED`, `ARCHIVED`). Any future proposal under Issue `#3366` to introduce an explicit `archival_records` path or per-artifact `sha256` pinning in `version-release-policy.yaml` remains non-active until a coordinated post-`#3184` PR jointly amends `version-lifecycle-state-machine.md` under Owner H + Owner A sign-off and upgrades `08-bmcp-protocol/scripts/check_version_release_policy.py`; until then, `version-release-policy.yaml` retains its validated schema and only the 8 transitions allowed by `version-lifecycle-state-machine.md` §3 apply. Transitioning any active baseline artifact to `Deprecated` or `Superseded` continues to require explicit Owner H + Owner A joint adjudication, active Admission Close Fence, zero in-flight proof, compatibility-window closure proof, and valid `supersession_records`.

## 3. Validator Convergence & Fail-Closed Ingress

1. **Single Canonical Validator (Zero Historical Forks; Planned Target Entrypoint):** `08-bmcp-protocol` MUST converge onto one version-dispatched canonical validator entrypoint. That entrypoint is a **planned target only**: the target path `08-bmcp-protocol/validators/canonical_validator.py` is tracked by Issue `#3323` and is pending the merge of the prerequisite implementation PR `#3982`. This document therefore makes **no existence claim** for that path on the current branch, deliberately renders it as plain code span rather than a link target, and it MUST NOT be read as an already available artifact or gate input until the implementation PR lands. Adding a standalone validator script for any `Deprecated`, `Superseded`, or `Archived` version is prohibited.
2. **Anti-Bloat Admission, `1.2.17 -> 1.3.0` Promotion Gate & Fail-Closed Dispatch:** Any PR adding a protocol version MUST register its metadata (and measured `sha256` once the post-`#3184` validator/registry schema upgrade is activated) in `version-release-policy.yaml`, record valid `supersession_records` for any superseded predecessor strictly in accordance with `version-lifecycle-state-machine.md` §3–§4, enforce `JSON Schema Draft 2020-12` with `unevaluatedProperties: false` while distinguishing `#3184`'s three version axes (`schema_artifact_revision`, `schema_version`, `protocol_version`), and introduce zero orphaned validator scripts. Unknown, `Superseded`, or `Archived` versions MUST fail closed at ingress (`PROTOCOL_VERSION_UNSUPPORTED` or `PROTOCOL_VERSION_RETIRED`) with zero silent downgrade.

## 4. Falsifiable Governance Acceptance Vectors

| Vector ID | Scenario | Expected Result | Status |
|---|---|---|---|
| `BMCP-GOV-01` | Mutate a frozen `Phase 1 Baseline`, `Deprecated`, `Superseded`, or `Archived` schema (§1.3) | Rejected fail-closed; requires new version allocation | `NOT RUN` |
| `BMCP-GOV-02` | Mark `1.2.0`–`1.2.16` `Superseded` without Owner H + A adjudication and `supersession_records` (§2) | Rejected fail-closed; zero SemVer auto-inference | `NOT RUN` |
| `BMCP-GOV-03` | Ingress request declares a `Superseded` or `Archived` version (§3.2) | Fail-closed `PROTOCOL_VERSION_RETIRED`; zero silent downgrade | `NOT RUN` |
| `BMCP-GOV-04` | PR adds a standalone validator for a `Deprecated`/`Superseded`/`Archived` version (§3.1) | Rejected; must route via canonical version-dispatched validator | `NOT RUN` |
