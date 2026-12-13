---
source_blob_sha: "4c903c07489e650e40e1bc1c6c655b320d8495d3"
source_commit_sha: "a0caa3659f36e63ff57f4aa2b87c13b21763da32"
document_metadata:
  steward: "Owner A — Principal Integration / Architecture Governance"
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3396"
        - "Issue #1873"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate pure-architecture governance contract for PG3-01 (#3396); pinned to Root blob 6fe496b5b4b157e7861e569b08d43f02fa232e6a; runtime CI rollout staged."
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
    canonical_scope: "Architecture: bilingual semantic parity and GOV-DOC-001 v1.2 adoption"
    canonical_scope_id: "architecture/bilingual-semantic-parity-v1-2-adoption"
    canonical_scope_keywords:
      - "governance"
      - "bilingual-parity"
      - "gov-doc-001"
      - "migration-debt"
      - "bcp-14"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "00-governance/bilingual-semantic-parity-and-v1.2-adoption-contract.md"
    zh-CN: "docs/zh-CN/00-governance/bilingual-semantic-parity-and-v1.2-adoption-contract.md"
---
- Source: [Normative source specification](../../../00-governance/bilingual-semantic-parity-and-v1.2-adoption-contract.md)
- Source revision: 4c903c07489e650e40e1bc1c6c655b320d8495d3
# Bilingual Semantic Parity and `GOV-DOC-001` v1.2 Adoption Contract
- Contract ID: GOV-BILINGUAL-PARITY-001
- Version: 1.2.0
- Status: Under-Review / Candidate (Pure-Arch specification for `#3396` / PG3-01; pending Owner A ratification)
- Owner: Owner A (Principal Integration / Architecture Governance)
- Linked Invariants: `I-23`, `I-24` (strictly preserves the 24 canonical invariants `I-01`–`I-24`; zero new invariants beyond `I-24` are introduced)
## 1. Purpose, Scope, and Zero-Collision Boundaries
This specification defines the deterministic four-dimensional bilingual semantic parity contract, the `GOV-DOC-001` v1.1-to-v1.2 four-phase cutover state machine, the `MIGRATION_DEBT` non-proliferation ratchet, and falsifiable acceptance gates `GATE-GOV-BIL-01..06` requested in Issue `#3396` (`PG3-01`).
1. **Governance Authority**: Anchored to `I-23` (traceable governance) and `I-24` (fail-closed semantic parity across canonical specifications and bilingual mirrors), this document defines enforceable parity rules without introducing a 25th invariant.
2. **Zero-Collision Companion Scope**: Existing governance and CI files (`00-governance/architecture-invariants.md`, `13-engineering-decisions/decision-register.md`, and `scripts/**`) are not modified in this change.
3. **Normative Boundary**: This document is a pure-architecture governance contract; runtime enforcement activation follows the four-phase cutover schedule in Section 3.
## 2. Deterministic Four-Dimensional Bilingual Semantic Parity Contract
Every canonical specification $D_{\text{canonical}}$ and its bilingual mirror $D_{\text{mirror}}$ (`docs/en/` and `docs/zh-CN/`) MUST satisfy all four parity dimensions simultaneously.
### 2.1 Dimension 1: Stable ID Set Equality
The extracted identifier set MUST satisfy $\text{IDSet}(D_{\text{canonical}}) = \text{IDSet}(D_{\text{mirror}})$ across:
1. Normative and governance identifiers matching `I-\d{2}`, `GOV-DOC-\d{3}`, `ADR-*`, and `GATE-*`.
2. Backticked protocol, schema, and error identifiers, preserved verbatim using W3C ITS 2.0 `translate="no"` and `id-value` semantics.
### 2.2 Dimension 2: Ordered Key-Status Positional Binding
Every governed decision or status table MUST preserve an ordered list of pairs `[(key, status_token)]` across the controlled five-token set (`DECIDED`, `CANDIDATE`, `OPEN`, `BLOCKED`, `TO_VALIDATE`). Keys, positional order, and status tokens MUST match 1:1 between $D_{\text{canonical}}$ and $D_{\text{mirror}}$.
### 2.3 Dimension 3: Clause-Level BCP 14 Normative Strength Vector Conservation
For every numbered clause or section, the BCP 14 (`RFC 2119` / `RFC 8174`) normative strength vector `(MUST, MUST_NOT, SHOULD, SHOULD_NOT, MAY)` MUST be conserved 1:1. Chinese mirrors MUST use dual-marked tokens (`必须（MUST）`, `严禁（MUST NOT）`, `应当（SHOULD）`, `不应当（SHOULD NOT）`, `可以（MAY）`) so automated parsers count identical strength vectors across languages.
### 2.4 Dimension 4: Dual-Anchor Frontmatter (`STALE_MIRROR_DRIFT`)
Mirror frontmatter MUST conform to JSON Schema Draft 2020-12 with `additionalProperties: false` and enforce two cryptographic anchors:

| Anchor Field | Verification Predicate | Failure Disposition |
| :--- | :--- | :--- |
| `source_blob_sha` | Equals `git hash-object <canonical_path>` | Reject with `STALE_MIRROR_DRIFT` |
| `source_commit_sha` | Reachable ancestor commit of current `HEAD` | Reject with `STALE_MIRROR_DRIFT` |

## 3. `GOV-DOC-001` v1.1 to v1.2 Four-Phase Cutover State Machine
Migration from `GOV-DOC-001` v1.1 to v1.2 MUST proceed sequentially through four states:

| Phase | State Name | Enforcement Behavior |
| :--- | :--- | :--- |
| `Phase 0` | `v1.1 ACTIVE` | Existing v1.1 structural checks active; v1.2 parity rules inactive |
| `Phase 1` | `v1.2-SHADOW` | v1.2 checks run in shadow telemetry mode; findings logged without blocking merges |
| `Phase 2` | `v1.2-ENFORCED` | New and touched files MUST pass v1.2 parity; untouched legacy files remain non-retroactive |
| `Phase 3` | `v1.2-FULL` | Full repository enforcement with zero exemptions |

**Single-Active-State Guard**: At any commit, at most one phase MUST be active. Any dual-active configuration or phase-skipping transition MUST fail closed.
## 4. `MIGRATION_DEBT` Non-Proliferation Ratchet (Four Iron Laws)
Legacy parity discrepancies tracked during `Phase 2` MUST obey four non-negotiable ratchet laws:
1. **Law 1 (Monotonic Decreasing Ceiling)**: The permitted `MIGRATION_DEBT` count MUST satisfy $\text{ceiling}_{t+1} \le \text{ceiling}_t$ across consecutive commits.
2. **Law 2 (Zero New-File Exemptions)**: Newly added files MUST NOT claim `MIGRATION_DEBT` exemptions under any circumstance.
3. **Law 3 (Touch-to-Pay)**: Any pull request that modifies an existing legacy-debt file MUST retire that file's `MIGRATION_DEBT` entry in the same pull request.
4. **Law 4 (Mandatory Debt Provenance)**: Every legacy debt entry MUST bind `debt_id`, `baseline_blob_sha`, `owner`, and `target_retirement_train`.
## 5. Falsifiable Acceptance Gates (`GATE-GOV-BIL-01..06`)

| Gate ID | Dimension / Scope | Falsifiable Pass / Fail Predicate |
| :--- | :--- | :--- |
| `GATE-GOV-BIL-01` | Stable ID Set Equality | $\text{IDSet}(D_{\text{canonical}}) = \text{IDSet}(D_{\text{mirror}})$ holds with zero missing or extra IDs |
| `GATE-GOV-BIL-02` | Ordered Key-Status Binding | `[(key, status_token)]` matches 1:1 across the 5-token controlled set |
| `GATE-GOV-BIL-03` | BCP 14 Vector Conservation | `(MUST, MUST_NOT, SHOULD, SHOULD_NOT, MAY)` counts match 1:1 per clause |
| `GATE-GOV-BIL-04` | Dual-Anchor Frontmatter | `source_blob_sha` and `source_commit_sha` verify without `STALE_MIRROR_DRIFT` |
| `GATE-GOV-BIL-05` | `MIGRATION_DEBT` Ratchet | All 4 Iron Laws hold (`ceiling` non-increasing, 0 new exemptions, Touch-to-Pay mandatory retirement, full provenance) |
| `GATE-GOV-BIL-06` | Cutover State & Boundary Guard | Single active `GOV-DOC-001` phase in `Phase 0..3` (no phase skipping or dual-active state), symmetric bilingual paths, zero `crates/**`, and zero invariants beyond `I-01`–`I-24` |
