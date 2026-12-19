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
        - "Issue #3628 (PG6-01): English mirror of BMCP version publication, unique CANONICAL_CURRENT declaration, and 1.2.17 validator parity contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3628 (PG6-01); runtime conformance and canonical-current activation remain OPEN/Unverified."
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
    source: "08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md"
  steward: "Architecture Governance"
---
# BMCP Version Publication, `CANONICAL_CURRENT` Declaration, and `1.2.17` Validator Parity Contract (`PG6-01`)
- Source: [Normative source specification](../../../08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md); Source revision: ceda97bc9d01db1f1d761298047dea1d5e291e1c; Chinese counterpart: [BMCP 版本发布、CANONICAL_CURRENT 唯一宣告与 1.2.17 校验器对齐契约](../../zh-CN/08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md); Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3628` / `PG6-01`; Primary Owner `Owner H`, cross-layer co-signers `Owner A, C, D, G, I`; binds to `I-16`, `I-22`, `I-23`, `I-24`; touches **zero** files under `crates/**`).
## 1. Authority, Version Axes, and Non-Overlapping Boundaries
- **Baseline Provenance & Truthful Current State**: Per `14-ai-development/adr/OWNER-RULING-architecture-baseline-2026-12-01.md` (`OWNER_RULING_20261202#16` / `C-DEC-008`), `08-bmcp-protocol/protocol-index.md` (`BMCP-1.2.17-BASELINE-STATUS-01`), and `08-bmcp-protocol/version-release-policy.yaml`:; `phase1_baseline_declaration` is `bmcp.coc-jf10-unified-1.2.17` (`DECIDED`, sole Phase-1 protocol baseline).; `canonical_current_declaration.status` currently remains `NOT_DECLARED` (`artifact: null`, `decision_reference: null`).; This contract specifies the normative publication, unique `CANONICAL_CURRENT` declaration gate, supersession chain, Phase-2 leakage guard, and `100%` validator parity requirements. It does **not** unilaterally promote `Phase 1 Baseline` into an already-enacted `CANONICAL_CURRENT` declaration before the dual-signed activation gates in Section 3 are satisfied.; **Explicit Version-Axis Separation**: Following `protocol-index.md` (`BMCP-1.2.17-BASELINE-STATUS-01` / Conflict `C-b`), specifications and validators MUST distinguish:; `schema_artifact_revision` (`"1.2.17"`): individual BMCP schema artifact revision governed by this contract.; `schema_version` (`"1.3.0"`): protocol-family wire identifier in the unified schema envelope, which is distinct from **Phase-2 (`1.3.0+`) reserved feature fields** whose leakage into Phase-1 `1.2.17` schemas is blocked by `phase_leakage_guard_hash`.; **Closed Registry Compatibility**: `08-bmcp-protocol/version-release-policy.yaml` uses a closed top-level key set and closed `allowed_artifact_statuses` (`CANDIDATE`, `DECIDED`, `SUPERSEDED`, `ARCHIVED`) validated by `08-bmcp-protocol/scripts/check_version_release_policy.py`. This Stage-1 contract MUST NOT inject unknown keys or enum literals into `version-release-policy.yaml`; any future machine-persisted expansion requires a separately approved schema and checker upgrade.; **Non-Overlapping Delegation Boundaries**:; Layer-12 ADR closure is delegated to `PG4-05`.; BMCP transport security is delegated to `PG5-01`.; Owner Snapshot and key registry are delegated to `PG5-06`.; Stage-2 minimal back-links to `08-bmcp-protocol/protocol-index.md`, `08-bmcp-protocol/schema-nonempty-audit.md`, and `13-engineering-decisions/decision-register.md` are deferred until overlapping PRs merge (zero file collision in Stage-1).
## 2. `BmcpVersionPublicationAndSupersessionContractV1`
### 2.1 Field-Level Contract
| Field | Type / Value Constraint | Normative Requirement |
|---|---|---|
| `protocol_version` | Strict SemVer string (`MAJOR.MINOR.PATCH`) | Axis-qualified on `schema_artifact_revision`; sole Phase-1 baseline artifact revision is `"1.2.17"` (aligned with `C-DEC-008` / `OWNER_RULING_20261202#16`); lexicographic ordering is forbidden. |
| `lifecycle_state` | Closed enum (`6` publication-governance states) | Publication-governance view (`DRAFT_UNBOUND`, `CANDIDATE_FROZEN`, `CANONICAL_CURRENT`, `SUPERSEDED`, `OBSOLETE`, `RESCINDED`); MUST NOT merge or override the six distinct runtime lifecycle states in `version-lifecycle-state-machine.md` §2 (`Candidate`, `Phase 1 Baseline`, `Canonical Current`, `Deprecated`, `Superseded`, `Archived`). |
| `supersedes_version` | `SemVer \| null` | Linear predecessor pointer; MUST form a single acyclic chain with zero branching or multi-head supersession. |
| `superseded_by_version` | `SemVer \| null` | Linear successor pointer; MUST be reciprocal with the successor's `supersedes_version` once transitioned to `SUPERSEDED`. |
| `compatibility_mode` | `BACKWARD_TRANSITIVE \| FULL_TRANSITIVE` | Only transitive compatibility modes are permitted; `NONE` is explicitly forbidden (fail-closed). |
| `grace_window_days` | Positive integer | `90 [TO_VALIDATE]` (`I-22`); governs the bounded compatibility window while the version holds runtime `Deprecated` state before transitioning to runtime `Superseded`. |
| `phase_leakage_guard_hash` | Lowercase SHA-256 hex (`64` chars) | Deterministic SHA-256 digest over a UTF-8 **RFC 8785 (JCS)** canonical JSON payload `{"phase1_schema_pointers":[...],"phase2_reserved_field_denylist":[...]}` (sorted unique POSIX relative paths with blob SHA-256 and sorted Phase-2 `1.3.0+` reserved JSON Pointer/field tokens); blocks any Phase-2 reserved field from leaking into Phase-1 `1.2.17` specs or schemas. |
### 2.2 State-Machine Rules and Projection onto Runtime Lifecycle
- **Strict Separation from Runtime Lifecycle**: The 6-state `PG6-01` publication-contract enum is a publication-governance projection only; it MUST NOT conflate distinct runtime states in `version-lifecycle-state-machine.md` §2–§4 (`Candidate` vs `Phase 1 Baseline`, `Deprecated` vs `Superseded`, `Superseded` vs `Archived`) and preserves the legality of `Phase 1 Baseline = 1.2.17` coexisting with `Canonical Current = NOT_DECLARED`.; **Mandatory Transition Preconditions (`version-lifecycle-state-machine.md` §3, 8 Allowed / 28 Forbidden, Default-Deny)**:; **Normal Supersession (`Canonical Current -> Deprecated -> Superseded`)**: Normal supersession MUST NOT bypass runtime `Deprecated`. Entering `Deprecated` requires a dual-signed `Owner H + Owner A` deprecation notice with compatibility-window cutoff (`grace_window_days`). Entering `Superseded` from `Deprecated` requires: (1) active **Admission Close Fence**, (2) formal closure of the compatibility window, (3) **post-fence zero-in-flight proof** while the fence remains continuously active, and (4) complete `Owner H + Owner A` `supersession_records[]`.; **Emergency Direct Supersession (`Canonical Current -> Superseded`)**: Permitted ONLY under emergency supersession when ALL THREE proofs are simultaneously valid at commit time alongside formal `Owner H + Owner A` `supersession_records[]`: (1) active **Admission Close Fence** on the prior version, (2) **post-fence zero-in-flight proof** while the fence stays continuously active, and (3) **compatibility-window close proof** (written ruling that no window was opened and it is closed, or closure resolution with effective timestamp if previously opened). If any in-flight request exists, the version MUST enter `Deprecated` to drain first.; **Fail-Closed Disallowed Transitions**: Self-loops, backward transitions, implicit promotion by SemVer ordering, bypassing `Deprecated` on normal supersession, re-activating `Archived`, and forked supersession chains MUST fail closed with `ERR_BMCP_VER_SUPERSESSION_CHAIN_BROKEN`.; **Non-Collapsing Mapping onto `version-lifecycle-state-machine.md` & `version-release-policy.yaml`**:
| Publication Contract State (`PG6-01`) | Distinct Runtime Lifecycle State(s) (`version-lifecycle-state-machine.md` §2) | Existing Registry Slot/Status (`version-release-policy.yaml`) & Boundary |
|---|---|---|
| `DRAFT_UNBOUND` | `Candidate` (unfrozen draft) | `CANDIDATE` (not yet frozen; cannot serve production traffic) |
| `CANDIDATE_FROZEN` | Distinct runtime states: frozen `Candidate` **OR** `Phase 1 Baseline` (never conflated; `Phase 1 Baseline` is NOT `Canonical Current`) | `CANDIDATE` (frozen candidate) or `phase1_baseline_declaration = DECIDED` with `canonical_current_declaration = NOT_DECLARED` |
| `CANONICAL_CURRENT` | `Canonical Current` (globally unique active recommendation; `NOT_DECLARED` remains valid prior to activation) | `canonical_current_declaration` (requires formal `Owner H + Owner A` dual-signed activation) |
| `SUPERSEDED` | `Superseded` **only** (during `grace_window_days` the runtime state remains distinct `Deprecated`; normal path MUST traverse `Deprecated -> Superseded`, emergency direct path requires all 3 proofs above) | `SUPERSEDED` (requires explicit `supersession_records[]` entry; never inferred from SemVer) |
| `OBSOLETE` | `Archived` (read-only historical audit/replay terminal state; entered only from `Superseded`) | `ARCHIVED` (audit/offline integrity checks ready; non-reactivatable) |
| `RESCINDED` | `Archived` with revoked terminal disposition (entered only after `Superseded` / emergency fence & rescission ruling; blocked for new execution) | `ARCHIVED` with explicit `Owner H + Owner A` rescission evidence reference |
## 3. `CanonicalCurrentVersionDeclarationGateV1`
### 3.1 Field-Level Contract
| Field | Type / Value Constraint | Normative Requirement |
|---|---|---|
| `version_axis` | Fixed literal `"schema_artifact_revision"` | Explicitly binds the canonical-current declaration to the `schema_artifact_revision` axis per `protocol-index.md` (`C-b`), preserving wire-family `schema_version = "1.3.0"` as a separate axis; unqualified declarations fail closed with `ERR_BMCP_VER_CANONICAL_NOT_DECLARED`. |
| `canonical_current_version` | Axis-qualified SemVer string (`schema_artifact_revision`) | Globally, **exactly one (`== 1`)** `schema_artifact_revision` MAY hold `lifecycle_state == CANONICAL_CURRENT` once formally declared (sole Phase-1 eligible baseline: `"1.2.17"`, while repository status remains `NOT_DECLARED` until dual-signed activation). Zero declared on an enforced canonical-current gate triggers `ERR_BMCP_VER_CANONICAL_NOT_DECLARED`; `>= 2` triggers `ERR_BMCP_VER_DUAL_CANONICAL_CONFLICT`. |
| `dual_signoff` | Structured signature tuple | Mandatory distinct `Owner H + Owner A` dual sign-off, accompanied by a cross-layer co-sign summary from `Owner C, D, G, I`. |
| `validator_parity_ref` | Immutable digest (`sha256`) + evidence URI | Points to an immutable Stage-2 coverage manifest recording `denominator_rule_count`, `verified_rule_count`, per-rule IDs, negative fixture bindings, and reproducible `validator_coverage_ratio == 1.0`. |
| `zero_open_divergence_certified` | Boolean (`true` required) | MUST be `true`; any unresolved `PROSE_VERSION_DRIFT` or `CONDITIONAL_FIELD_NAME_SPLIT` blocks publication with `ERR_BMCP_VER_SCHEMA_DIVERGENCE_OPEN`. |
| `bilingual_mirror_sync_certified` | Boolean (`true` required) | MUST be `true`; `docs/en/` and `docs/zh-CN/` mirrors MUST match the canonical root specification section-by-section, field-by-field, error-code-by-error-code, and gate-by-gate (`I-23` / `I-24`). |
### 3.2 Idempotency and Concurrency Discipline (`I-16`)
- Publication and `CANONICAL_CURRENT` declaration updates MUST be serialized under a single governance adjudication lock.; Retrying an identical declaration request (same `version_axis`, `protocol_version`, `dual_signoff` digests, and `phase_leakage_guard_hash`) MUST be idempotent (`I-16`); re-submitting conflicting payloads for the same version or concurrently declaring two versions MUST fail closed with `ERR_BMCP_VER_DUAL_CANONICAL_CONFLICT`.
## 4. `SchemaValidatorParityAndDivergenceAdjudicationV1`
### 4.1 Field-Level Contract
| Field | Type / Value Constraint | Normative Requirement |
|---|---|---|
| `validator_coverage_ratio` | Float (`== 1.0`) | Strictly `verified_rule_count / denominator_rule_count == 1.0`, measured against an immutable Stage-2 coverage manifest enumerating all `1.2.17` normative schema pointers, `schema-nonempty-audit.md` non-empty constraints (`325` measured baseline constraints), and mandatory negative regression fixtures (e.g., `neg_i_snapshot_legacy_inventory_alias.json`). Any gap triggers `ERR_BMCP_VER_VALIDATOR_PARITY_GAP`. |
| `legacy_validator_fallback_policy` | `"FORBID_FAIL_CLOSED"` | Explicitly forbids silent downgrade or fallback to `1.2.15` (or any prior) validator when `1.2.17` rules are absent or indeterminate. |
| `divergence_categories` | Closed set of categories | MUST track and adjudicate `PROSE_VERSION_DRIFT` (e.g., `1.2.15` vs `1.2.17` prose mismatch) and `CONDITIONAL_FIELD_NAME_SPLIT` (`I`-branch conditional field naming split). |
| `ci_index_consistency_mode` | `"REQUIRED_BLOCKING"` | Protocol index consistency (`08-bmcp-protocol/scripts/check_protocol_index.py`, `check_version_release_policy.py`, and Stage-2 contract-manifest path/version parity) MUST run as a blocking CI gate. |
| `max_adjudication_sla_hours` | Positive integer | `48 [TO_VALIDATE]` (`I-22`); any divergence remaining open beyond SLA automatically holds `zero_open_divergence_certified = false` and blocks `CANONICAL_CURRENT` promotion. |
### 4.2 Grounded Baseline Divergence Accounting
- **`PROSE_VERSION_DRIFT` (Recorded, OPEN)**:; `bmcp.applied-delivery-evidence-1.0.0.schema.json:5` references Unified `1.2.15` Gateway C Provider Outcome messages (`protocol-index.md` Divergence 3).; Copied top-level `description` text across `1.2.13..1.2.17` (`protocol-index.md` Divergence 2).; `schema-nonempty-audit.md:5765-5773` still records pre-`#1999` `inventory_epoch_ref` prose.; **`CONDITIONAL_FIELD_NAME_SPLIT` (Artifact-Level CLOSED; Implementation-Side OPEN)**:; The `1.2.17` schema artifact-level mismatch between `inventory_epoch_ref` and `producer_domain_inventory_epoch_ref` was closed by `#1999` (`7eba3c63e`, merged at `21e71a403d`).; Regression fixture `neg_i_snapshot_legacy_inventory_alias.json` remains the mandatory negative anchor; implementation-side Rust validator nested-field enforcement remains OPEN under the CRATES/BMCP lane and blocks `validator_coverage_ratio == 1.0` certification until closed.
## 5. Standard Fail-Closed Error Codes
| Error Code | Trigger Condition | Blocking Scope & Fail-Closed Disposition |
|---|---|---|
| `ERR_BMCP_VER_CANONICAL_NOT_DECLARED` | `0` versions hold `lifecycle_state == CANONICAL_CURRENT` (or `version_axis` is omitted) when canonical-current activation/resolution is required | Block canonical publication/dispatch; never alias `Phase 1 Baseline` as `CANONICAL_CURRENT`. |
| `ERR_BMCP_VER_DUAL_CANONICAL_CONFLICT` | `>= 2` versions hold `lifecycle_state == CANONICAL_CURRENT` or conflicting concurrent declarations occur | Reject mutation atomically; retain prior verified registry state. |
| `ERR_BMCP_VER_SUPERSESSION_CHAIN_BROKEN` | Forked/multi-head supersession, missing reciprocal `supersedes_version`/`superseded_by_version`, backward transition, or `compatibility_mode == NONE` | Reject publication and lifecycle transition fail-closed. |
| `ERR_BMCP_VER_PHASE_LEAKAGE_DETECTED` | `phase_leakage_guard_hash` mismatch or any Phase-2 (`1.3.0+`) reserved field injected into Phase-1 `1.2.17` spec/schema | Block merge/publication until Phase-2 field is stripped or isolated to Phase-2 candidate lane. |
| `ERR_BMCP_VER_VALIDATOR_PARITY_GAP` | `validator_coverage_ratio < 1.0`, missing `1.2.17` validation rule, or attempted fallback to `1.2.15` validator | Fail closed (`FORBID_FAIL_CLOSED`); block `CANONICAL_CURRENT` certification. |
| `ERR_BMCP_VER_SCHEMA_DIVERGENCE_OPEN` | Any unclosed `PROSE_VERSION_DRIFT` or `CONDITIONAL_FIELD_NAME_SPLIT`, or adjudication exceeding `max_adjudication_sla_hours` | Hold `zero_open_divergence_certified = false`; block publication. |
| `ERR_BMCP_VER_INDEX_CI_UNVERIFIED` | Path/version mismatch between `08-bmcp-protocol/protocol-index.md`, `version-release-policy.yaml`, and contract manifest, or non-blocking CI mode | Fail CI (`REQUIRED_BLOCKING`); block release readiness. |
| `ERR_BMCP_VER_BILINGUAL_MIRROR_DRIFT` | Drift in sections, field tables, error codes, gate IDs, or `Source revision` blob pointers between canonical root and `docs/{en,zh-CN}/` (`I-23`/`I-24`) | Fail bilingual CI gate; block release readiness. |
## 6. Falsifiable Acceptance Gates (`GATE-PG6-01-01` .. `GATE-PG6-01-06`)
| Gate ID | Falsifiable Verification Procedure | Required Fail-Closed Error Code(s) |
|---|---|---|
| `GATE-PG6-01-01` | Scan protocol version registry with `0` or `>= 2` entries marked `CANONICAL_CURRENT` (or omit `version_axis = "schema_artifact_revision"`). | `ERR_BMCP_VER_CANONICAL_NOT_DECLARED` / `ERR_BMCP_VER_DUAL_CANONICAL_CONFLICT` |
| `GATE-PG6-01-02` | Inject a forked supersession chain (or `compatibility_mode: NONE`) or insert a Phase-2 `1.3.0` reserved field into the `1.2.17` schema. | `ERR_BMCP_VER_SUPERSESSION_CHAIN_BROKEN` / `ERR_BMCP_VER_PHASE_LEAKAGE_DETECTED` |
| `GATE-PG6-01-03` | Remove any `1.2.17` validator rule (or accept `neg_i_snapshot_legacy_inventory_alias.json`) or simulate fallback to the `1.2.15` validator. | `ERR_BMCP_VER_VALIDATOR_PARITY_GAP` |
| `GATE-PG6-01-04` | Retain any unclosed `PROSE_VERSION_DRIFT` or `CONDITIONAL_FIELD_NAME_SPLIT` entry (or exceed `48 [TO_VALIDATE]` hours SLA). | `ERR_BMCP_VER_SCHEMA_DIVERGENCE_OPEN` |
| `GATE-PG6-01-05` | Introduce any path or version mismatch between `08-bmcp-protocol/protocol-index.md` and the contract/schema manifest (schema-index checks run today; `PG6-01` contract-pointer machine verification activates in Stage-2 alongside deferred back-links). | `ERR_BMCP_VER_INDEX_CI_UNVERIFIED` |
| `GATE-PG6-01-06` | Introduce any section, field, error-code, or gate-ID drift between `docs/en/` and `docs/zh-CN/` mirrors (`I-23`/`I-24`). | `ERR_BMCP_VER_BILINGUAL_MIRROR_DRIFT` |
## 7. Stage-2 Deferred Back-Links and Explicit Non-Claims
- **SSOT-5 Disposition Plan (`#4246`)**: (1) **Validator Parity Gap (`19` of `22` registered `message_type`s missing dedicated semantic validators; `7` missing conformance tests)**: `CANONICAL_CURRENT` promotion remains strictly blocked with `ERR_BMCP_VER_VALIDATOR_PARITY_GAP` until the CRATES/BMCP implementation lane closes all `22/22` message types with `>= 1` positive and `>= 3` negative vectors each; (2) **Frozen `bmcp.recovery-cutoff-1.0.5.schema.json` (1,271 lines, PascalCase vs `snake_case` unsatisfiable branch)**: MUST NOT be mutated in place; formally classified as frozen/non-equivalent/`SUPERSEDED_BY_UNIFIED` (`1.2.17`) per `PG7-03` and scheduled for formal Owner H+A `supersession_records` retirement; (3) **`protocol-index.md` `canonical_current: NOT_DECLARED`**: Confirmed intentional honest Phase 1 state alongside `Phase 1 Baseline = 1.2.17`.
- **Stage-2 Deferred Back-Links** (minimal pointer additions and contract-pointer CI binding after overlapping PRs merge):; `08-bmcp-protocol/protocol-index.md` (link to `PG6-01` contract alongside `BMCP-1.2.17-BASELINE-STATUS-01` and conflict register `C-a..C-c`, enabling Stage-2 machine verification for `GATE-PG6-01-05`).; `08-bmcp-protocol/schema-nonempty-audit.md` (reconcile L5765-5773 stale `inventory_epoch_ref` prose with `#1999` closure and `PG6-01` divergence adjudication).; `13-engineering-decisions/decision-register.md` (register `PG6-01` publication and validator parity contract reference).; **Explicit Non-Claims**: This Stage-1 normative contract does **not** claim runtime Rust validator conformance, does **not** claim Stage-2 contract-pointer CI enforcement is already wired into `check_protocol_index.py`, does **not** mutate `crates/**` or `version-release-policy.yaml`, and does **not** convert `canonical_current_declaration = NOT_DECLARED` into an active declaration without formal `Owner H + Owner A` dual sign-off.
## 8. Primary External Standards References
- [RFC 2026 — The Internet Standards Process](https://www.rfc-editor.org/rfc/rfc2026.html); [W3C Process Document](https://www.w3.org/policies/process/); [JSON Schema 2020-12 Core](https://json-schema.org/draft/2020-12/json-schema-core); [Buf Breaking Change Rules](https://buf.build/docs/breaking/rules/); [Confluent Schema Evolution & Compatibility](https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html); [OpenAPI Specification v3.2.1](https://spec.openapis.org/oas/v3.2.1.html)
