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
        - "Issue #3628 (PG6-01): BmcpVersionPublicationAndSupersessionContractV1, CanonicalCurrentVersionDeclarationGateV1, and SchemaValidatorParityAndDivergenceAdjudicationV1"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3628 (PG6-01); runtime conformance remains OPEN/Unverified."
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
    canonical_scope: "Unique CANONICAL_CURRENT BMCP 1.2.17 declaration, supersession chain, Phase-2 leakage guard, and 100% fail-closed validator parity"
    canonical_scope_id: "protocol/bmcp-version-publication-canonical-current-validator-parity"
    canonical_scope_keywords:
      - "bmcp-versioning"
      - "canonical-current"
      - "validator-parity"
      - "pg6-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md"
  steward: "Owner H (Primary: BMCP Protocol), Owner A, Owner C, Owner D, Owner G, Owner I"
---

# BMCP Version Publication, `CANONICAL_CURRENT` Declaration, and `1.2.17` Validator Parity Contract (`PG6-01`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3628` / `PG6-01`)
> **Authority & Boundaries**: Complements `08-bmcp-protocol/protocol-index.md`, `08-bmcp-protocol/schema-nonempty-audit.md`, and `13-engineering-decisions/decision-register.md` via deferred Stage-2 back-links for zero file collision. Non-overlapping delegation: Layer-12 ADR closure (`PG4-05`), BMCP transport security (`PG5-01`), Owner Snapshot & key registry (`PG5-06`). Strictly binds to `I-16`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `BmcpVersionPublicationAndSupersessionContractV1`

- `protocol_version`: Strict SemVer string; sole Phase-1 baseline is `"1.2.17"` (aligned with `C-DEC-008`).
- `lifecycle_state`: Strict state machine `DRAFT_UNBOUND -> CANDIDATE_FROZEN -> CANONICAL_CURRENT -> SUPERSEDED -> OBSOLETE | RESCINDED`.
- `supersedes_version` / `superseded_by_version`: Linear single-chain pointers; branching or multi-head supersession is forbidden.
- `compatibility_mode`: `BACKWARD_TRANSITIVE | FULL_TRANSITIVE` only (`NONE` explicitly forbidden); `grace_window_days: 90 [TO_VALIDATE]` (`I-22`).
- `phase_leakage_guard_hash`: SHA-256 digest blocking any Phase-2 (`1.3.0+`) reserved fields from leaking into Phase-1 `1.2.17` specs or schemas.

## 2. `CanonicalCurrentVersionDeclarationGateV1` & `SchemaValidatorParityAndDivergenceAdjudicationV1`

- **Unique Declaration**: Globally, exactly ONE version (`"1.2.17"`) may hold `lifecycle_state == CANONICAL_CURRENT`. Requires `dual_signoff` (`Owner H + Owner A`) plus cross-layer co-sign summary (`Owner C, D, G, I`), `validator_parity_ref`, `zero_open_divergence_certified: true`, and `bilingual_mirror_sync_certified: true`.
- **Validator Parity**: `validator_coverage_ratio == 1.0`, `legacy_validator_fallback_policy: "FORBID_FAIL_CLOSED"` (forbids fallback to `1.2.15` validator), `ci_index_consistency_mode: "REQUIRED_BLOCKING"`, `max_adjudication_sla_hours: 48 [TO_VALIDATE]`.
- **Divergence Categories**: Tracks and blocks unresolved `PROSE_VERSION_DRIFT` (`1.2.15` vs `1.2.17`) and `CONDITIONAL_FIELD_NAME_SPLIT` (`I`-branch conditional field naming).
- **8 Fail-Closed Error Codes**: `ERR_BMCP_VER_CANONICAL_NOT_DECLARED`, `ERR_BMCP_VER_DUAL_CANONICAL_CONFLICT`, `ERR_BMCP_VER_SUPERSESSION_CHAIN_BROKEN`, `ERR_BMCP_VER_PHASE_LEAKAGE_DETECTED`, `ERR_BMCP_VER_VALIDATOR_PARITY_GAP`, `ERR_BMCP_VER_SCHEMA_DIVERGENCE_OPEN`, `ERR_BMCP_VER_INDEX_CI_UNVERIFIED`, `ERR_BMCP_VER_BILINGUAL_MIRROR_DRIFT`.

## 3. Falsifiable Acceptance Gates (`GATE-PG6-01-01`..`06`)

- `GATE-PG6-01-01`: 0 or >=2 `CANONICAL_CURRENT` versions block with `ERR_BMCP_VER_CANONICAL_NOT_DECLARED` / `ERR_BMCP_VER_DUAL_CANONICAL_CONFLICT`.
- `GATE-PG6-01-02`: Forked supersession chain or `1.3.0` field in `1.2.17` schema triggers `ERR_BMCP_VER_SUPERSESSION_CHAIN_BROKEN` / `ERR_BMCP_VER_PHASE_LEAKAGE_DETECTED`.
- `GATE-PG6-01-03`: Missing `1.2.17` validator rule or fallback to `1.2.15` fails closed with `ERR_BMCP_VER_VALIDATOR_PARITY_GAP`.
- `GATE-PG6-01-04`: Open `PROSE_VERSION_DRIFT` or `CONDITIONAL_FIELD_NAME_SPLIT` blocks with `ERR_BMCP_VER_SCHEMA_DIVERGENCE_OPEN`.
- `GATE-PG6-01-05`: Path/version mismatch between `protocol-index.md` and manifest triggers `ERR_BMCP_VER_INDEX_CI_UNVERIFIED`.
- `GATE-PG6-01-06`: Bilingual `docs/en/` & `docs/zh-CN/` drift triggers `ERR_BMCP_VER_BILINGUAL_MIRROR_DRIFT` (`I-23`/`I-24`).
