---
document_metadata:
  domain: "protocol"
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
        - "Issue #3727 (PG7-04): errata_record_schema, InhabitabilityWitnessManifest, and description_divergence_record"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3727 (PG7-04); runtime conformance remains OPEN/Unverified."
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
    canonical_scope: "Digest-preserving frozen schema immutability (CONTIGUOUS_PATCH_BUMP default, SemVer Rule 10), branch inhabitability witness manifest, and description divergence closure"
    canonical_scope_id: "protocol/schema-errata-inhabitability-revision-immutability"
    canonical_scope_keywords:
      - "schema-errata"
      - "inhabitability-witness"
      - "revision-immutability"
      - "pg7-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md"
  steward: "Owner H (Primary: BMCP Protocol), Owner A, Owner I"
---

# BMCP Schema Errata Governance, Non-Empty Inhabitability Witness Gate, and Digest-Preserving Revision Immutability Contract (`PG7-04`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3727` / `PG7-04`)
> **Authority & Boundaries**: Complements `08-bmcp-protocol/version-release-policy.yaml`, `08-bmcp-protocol/protocol-index.md`, and `08-bmcp-protocol/schema-nonempty-audit.md` via deferred Stage-2 back-links. Zero-overlap delegation: `PG3 #3399` (`1.2.0–1.2.16` retirement & `LegacyCompatGrant`), `PG6 #3628` (`CANONICAL_CURRENT`), `PG7-03 #3726` (`recovery-cutoff 1.0.5 <-> 1.2.17` equivalence). Strictly binds to `I-05`, `I-14`, `I-16`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `errata_record_schema` (Frozen Artifact Immutability & SemVer Rule 10)

- **Strict Immutability**: Mutating bytes of any `DECIDED`/`CANONICAL` frozen schema triggers `ERR_BMCP_FROZEN_ARTIFACT_MUTATION`.
- **Revision Paths**:
  - **Path 1 (Sole Default)**: `CONTIGUOUS_PATCH_BUMP` (e.g., `1.2.18`), preserving `exact-artifact-file-bytes` SHA-256 and `require_contiguous_patch_series: true`.
  - **Path 2 (Controlled Exception)**: `-errata.<N>` filename suffix paired with integer `errata_revision` in the ledger (NEVER relying on SemVer `+errata.N` build metadata for precedence, honoring SemVer Rule 10), permitted only with Phase-1 freeze ruling and dual SHA-256 chain (`supersedes_sha256`, `replacement_sha256`).
- **One-Time Grandfathering**: Grants `LEGACY_IN_PLACE_ERRATUM_GRANDFATHERED` solely to historical `1.2.17-errata-01`; any reuse triggers `ERR_BMCP_LEGACY_ERRATUM_REUSE_FORBIDDEN`.

## 2. `InhabitabilityWitnessManifest` & `description_divergence_record`

- **Branch Inhabitability Witness**: Every new revision or erratum MUST supply for every `oneOf`, `anyOf`, `if-then`, and `propertyNames` intersection: `>= 1` valid positive witness (uniquely matching ONLY its target `oneOf` branch) and `>= 1` targeted negative witness. Records `bmcp.recovery-cutoff-1.0.3..1.0.5` `secondary_high_waters` as regression counterexample (cross-linked with `PG7-03`).
- **Description Divergence Closure**: Structural JSON Pointer constraints strictly override `/description` prose; forbids blind cross-version `/description` copy-paste; enforces `OPEN -> ADJUDICATED -> RESOLVED_IN_NEXT_REVISION` with Owner H sign-off for Divergence 2 & 3.
- **7 Fail-Closed Error Codes**: `ERR_BMCP_FROZEN_ARTIFACT_MUTATION`, `ERR_BMCP_DIGEST_CHAIN_BROKEN`, `ERR_BMCP_LEGACY_ERRATUM_REUSE_FORBIDDEN`, `ERR_BMCP_BRANCH_UNINHABITABLE`, `ERR_BMCP_WITNESS_AMBIGUOUS_MATCH`, `ERR_BMCP_DESCRIPTION_COPY_DRIFT`, `ERR_BMCP_UNADJUDICATED_DIVERGENCE_OPEN`.

## 3. Falsifiable Acceptance Gates (`GATE-PG7-04-01`..`06`)

- `GATE-PG7-04-01`: In-place mutation of any frozen schema triggers `ERR_BMCP_FROZEN_ARTIFACT_MUTATION`.
- `GATE-PG7-04-02`: Enforces `CONTIGUOUS_PATCH_BUMP` default, bans `+errata.N` precedence, and blocks `LEGACY_IN_PLACE_ERRATUM_GRANDFATHERED` reuse.
- `GATE-PG7-04-03`: Complete `InhabitabilityWitnessManifest` across all `oneOf`/`anyOf`/`if-then`/`propertyNames` branches (including `recovery-cutoff` counterexample).
- `GATE-PG7-04-04`: Ambiguous `oneOf` positive witness matching >=2 branches triggers `ERR_BMCP_WITNESS_AMBIGUOUS_MATCH`.
- `GATE-PG7-04-05`: `/description` vs JSON Pointer drift and open `DIVERGENT` records block frozen release.
- `GATE-PG7-04-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) and `schema-nonempty-audit.md` freshness pass.
