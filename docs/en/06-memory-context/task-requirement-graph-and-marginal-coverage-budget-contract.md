---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    source: "06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md"
    en: null
    zh-CN: "docs/zh-CN/06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md"
---
- Source: [`06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md`](../../../06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md)
- Source revision: b400f42a1f2eca48bfef67354f7961ca11ae810c

# Task Requirement Graph, Hard-Filtered Submodular Marginal Coverage & Cross-Tokenizer Budget Contract (`CM17-05`)

- **Tracking Issue**: `#3541` (`CM17-05`, resolves `MG-OPEN-01`)
- **Stage 1 Zero-Collision Delivery**: Standalone memory-context contract resolving `MG-OPEN-01` in `06-memory-context/README.md` and `06-memory-context/context-budget-and-sufficiency.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Explicit Zero-Overlap Boundary**: L3 surgical evidence compaction internals are strictly delegated to `CM16-04 (#3493)`.
- **Invariants**: `I-07`, `I-13`, `I-14`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner G`; Co-signers `Owner F`, `Owner C`, `Owner H`, `Owner D`, `Owner I`.

## 1. `TaskRequirementGraphSchemaContract` (`Owner F` / `Owner C` <-> `Owner G`)

- **DAG Schema**: `RequirementNode` fields: `requirement_id`, `requirement_kind` (`MANDATORY_SAFETY_CONSTRAINT | ACTIVE_GOAL_FACET | CONFLICT_DISCLOSURE | TEMPORAL_ANCHOR | EVIDENCE_PROVENANCE | BACKGROUND_SUPPORT`), `priority_tier` (`P0_MANDATORY | P1_CORE_GOAL | P2_EVIDENCE_ANCHOR | P3_BACKGROUND`), `min_coverage_floor [TO_VALIDATE]`, `requirement_weight [TO_VALIDATE]`, `dependency_edges[]`, `uncertainty_disclosure_required`.
- **Acyclic Validation**: Dependency cycles MUST be rejected prior to optimization; `P0_MANDATORY` and `CONFLICT_DISCLOSURE` nodes carry non-suppressible floor semantics.

## 2. `HardFilteredSubmodularCoverageOptimizerContract`

- **Stage A — Non-Bypassable Hard Filter**: Rejects candidates failing `AUTHZ_DENIED_I13`, `FORGOTTEN_I20`, `STALE_TEMPORAL`, `ENV_MISMATCH`, or `INTEGRITY_FAIL` strictly before any utility scoring.
- **Stage B — Budgeted Submodular Marginal Utility**: Greedy selection maximizing $\Delta F(e \mid S) / \text{cost}(e)$ with explicit penalties for redundancy, latency, compaction distortion, and uncertainty hiding (all weights `[TO_VALIDATE]`) plus deterministic tie-breaking.
- **Explicit Sufficiency Reporting**: When mandatory floors cannot fit, emits `SUFFICIENCY_INCOMPLETE` + `unmet_requirements[]` + `OverflowPlan`; silently truncating `I-14` `CONFLICT_DISCLOSURE` nodes is strictly forbidden.

## 3. `CrossTokenizerBudgetAccountingContract` (`Owner G` <-> `Owner H`)

- **Dual-Track Accounting**: Tracks both `canonical_byte_budget` and `effective_token_ceiling` parameterized by `adapter_tokenizer_profile_id`, `reconciliation_mode` (`EXACT_PREFLIGHT_API | LOCAL_BPE_ESTIMATE | BYTE_RATIO_FALLBACK`), and `tokenizer_variance_safety_margin_pct [TO_VALIDATE]`.
- **Fixed L1–L5 Deterministic Degradation Order**:
  1. `L1`: Drop redundant `P3_BACKGROUND` items.
  2. `L2`: Trim verbose `P2_EVIDENCE_ANCHOR` excerpts while preserving provenance handles.
  3. `L3`: Invoke surgical compaction (delegated to `CM16-04`).
  4. `L4`: Emit `OverflowPlan` for deferrable `P1_CORE_GOAL` facets.
  5. `L5`: Hard fail-closed stop — never drop `P0_MANDATORY` or `I-14` `CONFLICT_DISCLOSURE`.

## 4. Falsifiable Acceptance Gates (`GATE-CM17-05-01`..`06`)

1. **`GATE-CM17-05-01`**: `TaskRequirementGraph` rejects cycles and validates canonical `Owner F`/`Owner C` <-> `Owner G` schema boundaries.
2. **`GATE-CM17-05-02`**: Stage A hard filter blocks 100% of `I-13`/`I-20`/stale/env-mismatched candidates before Stage B scoring.
3. **`GATE-CM17-05-03`**: Stage B greedy submodular selection is deterministic under ties and emits `SUFFICIENCY_INCOMPLETE` + `unmet_requirements[]` + `OverflowPlan` when floors cannot be met.
4. **`GATE-CM17-05-04`**: `CONFLICT_DISCLOSURE` (`I-14`) is never silently truncated across L1–L5 degradation.
5. **`GATE-CM17-05-05`**: Dual-track byte/token budget accounting enforces `adapter_tokenizer_profile_id` and safety margin (`[TO_VALIDATE]`, `I-22`) across `G <-> H`.
6. **`GATE-CM17-05-06`**: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) and Stage 1 zero-collision standalone creation pass 100%.
