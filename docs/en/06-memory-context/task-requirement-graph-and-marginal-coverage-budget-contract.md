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
      supersedes:
        - "docs/en/06-memory-context/requirement-graph-optimizer-and-compaction-fidelity-contract.md"
      supersession_reason: "Adjudicates MG-OPEN-01 (#4461): CM17-05 + context-budget-and-sufficiency.md supersede CM14-04 dual-optimizer, static-multiplier, quota-split, and 6-stage overflow clauses."
      effective_date: "2026-12-21"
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
- Source revision: 40bc97b4de8680162e18a8ce49696278e56ce29b

# Task Requirement Graph, Hard-Filtered Dependency-Gated Marginal Coverage & Cross-Tokenizer Budget Contract (`CM17-05`)

- **Tracking Issue**: `#3541` (`CM17-05`, resolves `MG-OPEN-01`)
- **Stage 2 Bidirectional Back-Link Alignment**: Bidirectionally aligned with `06-memory-context/context-budget-and-sufficiency.md` (§8 & §10.1), `07-agent-integration/inference-boundary-model.md`, and `08-bmcp-protocol/protocol-index.md` to close the pure-architecture specification gaps for `MG-OPEN-01` and `#1199` (executable Resolution 7 cross-owner conformance tests are tracked for downstream implementation-phase delivery under §4).
- **Explicit Zero-Overlap Boundary**: L3 surgical evidence compaction internals are strictly delegated to `CM16-04 (#3493)`.
- **Invariants**: `I-07`, `I-13`, `I-14`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner G`; Co-signers `Owner F`, `Owner C`, `Owner H`, `Owner D`, `Owner I`.

## 1. `TaskRequirementGraphSchemaContract` (`Owner F` / `Owner C` <-> `Owner G`)

- **DAG Schema**: `RequirementNode` fields: `requirement_id`, `requirement_kind` (`MANDATORY_SAFETY_CONSTRAINT | ACTIVE_GOAL_FACET | CONFLICT_DISCLOSURE | TEMPORAL_ANCHOR | EVIDENCE_PROVENANCE | BACKGROUND_SUPPORT`), `priority_tier` (`P0_MANDATORY | P1_CORE_GOAL | P2_EVIDENCE_ANCHOR | P3_BACKGROUND`), `min_coverage_floor [TO_VALIDATE]`, `requirement_weight [TO_VALIDATE]`, `dependency_edges[]`, `uncertainty_disclosure_required`.
- **Acyclic Validation**: Dependency cycles MUST be rejected prior to optimization; `P0_MANDATORY` and `CONFLICT_DISCLOSURE` nodes carry non-suppressible floor semantics.

## 2. `HardFilteredDependencyGatedCoverageOptimizerContract`

- **Stage A — Non-Bypassable Hard Filter & Cost Guard**: MUST reject candidates failing `AUTHZ_DENIED_I13`, `FORGOTTEN_I20`, `STALE_TEMPORAL`, `ENV_MISMATCH`, or `INTEGRITY_FAIL`, and MUST fail-closed reject any candidate with `cost(e) <= 0`, `NaN`, `Inf`, or missing byte/token cost (`ERR_INVALID_CANDIDATE_COST`) strictly before Stage B scoring.
- **Stage B — Dependency-Gated Coverage Objective & Deterministic Tie-Breaking**: Define dependency-gated coverage objective $F(S) = \sum_{r \in V} w_r \cdot \text{eff\_cov}_r(S) - \Phi_{\text{pen}}(S)$ with $\text{cov}_r(S) = \min(1, \sum_{e \in S} c(e,r))$, prerequisite-gated dependency floor $\text{eff\_cov}_u(S) = \text{cov}_u(S)$ iff $\forall v \in \text{deps}(u),\; \text{eff\_cov}_v(S) \ge \text{min\_coverage\_floor}_v$ else $0$ (note: prerequisite threshold gating introduces non-submodular complementarity jumps, so Stage B executes a constrained dependency-gated greedy heuristic without claiming submodular $(1-1/e)$ approximation guarantees), and penalty $\Phi_{\text{pen}}(S)$ for redundancy, latency, compaction distortion, and uncertainty hiding (all weights `[TO_VALIDATE]`). Greedy selection maximizes $\Delta F(e \mid S) / \text{cost}(e)$ and MUST break ties deterministically in ascending lexicographic order of `(priority_tier_rank, -p0_conflict_floor_gain, cost(e), canonical_candidate_id)`.
- **Explicit Sufficiency Reporting**: When mandatory or dependency-gated floors cannot fit, MUST emit `SUFFICIENCY_INCOMPLETE` + `unmet_requirements[]` + `OverflowPlan`; silently truncating `I-14` `CONFLICT_DISCLOSURE` nodes is strictly FORBIDDEN.

> **MG-OPEN-01 Optimizer Precedence Notice (`#4461`):** This contract (**`CM17-05`**) together with `06-memory-context/context-budget-and-sufficiency.md` (and `CM16-04` for L3 surgical compaction) is the sole normative authority for `MG-OPEN-01` (constrained dependency-gated greedy Stage B optimizer, dual-track byte-bucket + `T_framing` + `rho_min` budget accounting, `25/45/20/10` quota split, 5-stage `L1–L5` overflow ladder ending in `ERR_MANDATORY_BUDGET_EXHAUSTED`, and 4-tuple tie-breaker) and **supersedes** `06-memory-context/requirement-graph-optimizer-and-compaction-fidelity-contract.md` (`CM14-04`, marked `Superseded`).

## 3. `CrossTokenizerBudgetAccountingContract` (`Owner G` <-> `Owner H`)

- **Dual-Track Reconciliation, Versioned `RenderingProfile` & Fail-Closed Profile Guard**: Tracks `canonical_byte_budget` ($B_{\text{canon}}$), total rendered-request `effective_token_ceiling` ($T_{\text{eff}}$), and payload effective ceiling $T_{\text{payload\_eff}} = \max(0, T_{\text{eff}} - T_{\text{framing}})$ as a hard conjunction $\sum_{e \in S} \text{bytes}(e) \le B_{\text{canon}} \land \sum_{e \in S} \text{tokens}_{\text{mode,payload}}(e) \le T_{\text{payload\_eff}}$ (equivalently $\sum_{e \in S} \text{tokens}_{\text{mode,payload}}(e) + T_{\text{framing}} \le T_{\text{eff}}$, failing closed if $T_{\text{framing}} > T_{\text{eff}}$) parameterized by an immutable versioned `RenderingProfile` (`rendering_profile_id`, `rendering_profile_revision`, `adapter_tokenizer_profile_id`, `renderer_version`, `canonical_serialization_profile_id`, `measurement_status`) and $m_{\text{var}} = \text{tokenizer\_variance\_safety\_margin\_pct} / 100$ (`[TO_VALIDATE]`). Mode formulas: `EXACT_PREFLIGHT_API` uses $T_{\text{eff}} = \lfloor T_{\text{exact}}(1 - m_{\text{var}}) \rfloor$; `LOCAL_BPE_ESTIMATE` uses $T_{\text{eff}} = \lfloor T_{\text{bpe}}(1 - m_{\text{var}}) \rfloor$; `BYTE_RATIO_FALLBACK` uses $T_{\text{eff}} = \lfloor (B_{\text{canon}} / \rho_{\min})(1 - m_{\text{var}}) \rfloor$ where $\rho_{\min}$ has dimension **bytes/token** (`canonical_utf8_bytes / token`, baseline `[TO_VALIDATE]` pending adversarial-corpus calibration) and MUST be registered with `calibration_status: VALIDATED` per `(adapter_tokenizer_profile_id, rendering_profile_revision)`. Aligned with `06-memory-context/context-budget-and-sufficiency.md` (§2 & §10.1), unregistered, `"UNKNOWN"`, null, or omitted `adapter_tokenizer_profile_id` (`tokenizer_profile`) MUST fail closed immediately (`ERR_UNKNOWN_TOKENIZER_PROFILE`), while a registered profile degrades strictly along `EXACT_PREFLIGHT_API -> LOCAL_BPE_ESTIMATE -> BYTE_RATIO_FALLBACK` (with audit emission; no direct opt-in or bypass to `BYTE_RATIO_FALLBACK` while an exact or local tokenizer is available), entering `BYTE_RATIO_FALLBACK` **only** when neither `EXACT_PREFLIGHT_API` nor `LOCAL_BPE_ESTIMATE` is available, using the unified UTF-8 script-bucket byte upper bound `tokens_payload_upper_bound = max(ceil(ascii_bytes / 2.5 + code_bytes / 1.8 + cjk_bytes / 1.5 + other_bytes / 1.0), ceil(canonical_utf8_bytes / rho_min))` and total rendered upper bound `tokens_upper_bound = tokens_payload_upper_bound + T_framing` (admitted iff `tokens_payload_upper_bound <= T_payload_eff`, equivalently `tokens_upper_bound <= T_eff`, ensuring `T_framing` is reconciled symmetrically across both ceiling and measurement boundaries) (`code_bytes` deterministically capturing fenced code, structured JSON/YAML, and ASCII runs with `>= 25%` symbol/punctuation density; `T_framing` authoritatively produced once per `rendering_profile_revision` by `Owner H` without double-counting across re-serialization); unvalidated/`EXPIRED` (missing `calibration_corpus_digest`/`calibration_expires_at` or `now >= calibration_expires_at` against the authoritative UTC runtime clock)/missing/null `rho_min`, `\rho_{\min} <= 0`, non-finite values, unmeasurable `T_framing`, or missing/null/`NaN`/non-finite/`m_var < 0`/`m_var >= 1` MUST fail closed (`ERR_INVALID_BUDGET_PARAMETER`). Each mode MUST count `tokens_mode(e)` exclusively from its active counter, MUST recompute `\sum tokens_mode(e)` and `T_eff` from scratch across `S` on every fallback transition, and preflight unavailability MUST degrade strictly `EXACT_PREFLIGHT_API -> LOCAL_BPE_ESTIMATE -> BYTE_RATIO_FALLBACK` with audit emission. Any profile/renderer/serialization/framing/`rho_min` change MUST bump `rendering_profile_revision`, invalidate cached plans to trigger fresh re-planning and `Owner G <-> Owner H` post-render re-measurement, mark cross-revision summaries `NON_COMPARABLE_PROFILE_REVISION`, and NEVER mutate historical `ContextVersion` records (#1199 Resolution #6). Planning-phase estimates (`PLANNING_ESTIMATE`) MUST be bound to post-render exact measurements (`POST_RENDER_EXACT`) reported by `Owner H` over the final assembled request `R` (`07-agent-integration/inference-boundary-model.md`, `07-agent-integration/applied-evidence-contract.md`; with canonical declaration/receipt JCS serialization governed separately by `08-bmcp-protocol/protocol-index.md` and `08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md`), re-entering `L1–L5` overflow degradation if post-render exact usage exceeds $(B_{\text{canon}}, T_{\text{eff}})$. Per `06-memory-context/context-budget-and-sufficiency.md` §10.1 and Issue `#1152`, `TaskRequirementProfile` payloads MUST undergo deterministic NFC/JCS canonicalization with strict `schema_id` version compatibility (`ERR_UNSUPPORTED_PROFILE_SCHEMA_VERSION`), and ChangeSet commit-time admission—executed at the `06-memory-context/context-versioning.md` §14.6 commit boundary over §14.7.1 canonical snapshot bytes—MUST independently recompute actual committed entry counts and rendered UTF-8 bytes without trusting caller-supplied `budget_summary`, rejecting over-budget ChangeSets fail-closed (consistent with §14.6 `not yet enforced` status, runtime Rust enforcement is not delivered in this `0 crates/**` architecture repo and is a mandatory downstream implementation gate).
- **Fixed L1–L5 Deterministic Degradation Order (aligned with `06-memory-context/context-budget-and-sufficiency.md` §7 P3/P2/P1 Overflow Order)**:
  After **every** L1–L4 mutation to `S`, the runtime MUST recompute from scratch across `S`: canonical UTF-8 bytes, active-mode tokens, $T_{\text{eff}}$, the dual-track hard conjunction, and mandatory/dependency-gated floor satisfiability:
  1. `L1` (`P3`): Drop redundant/low-value `P3_BACKGROUND` items.
  2. `L2` (`P2`): Trim verbose `P2_EVIDENCE_ANCHOR` excerpts while preserving provenance handles and uncertainty.
  3. `L3`: Invoke surgical compaction (delegated to `CM16-04`).
  4. `L4` (`P1`): Atomically update `S` by deferring eligible `P1_CORE_GOAL` facets, write `OverflowPlan`, recompute the dual-track budget, and re-verify `P0_MANDATORY` and `I-14` `CONFLICT_DISCLOSURE` coverage before L5 admission (`Emit != Apply`: emitting `OverflowPlan` or `SUFFICIENCY_INCOMPLETE` never implies `Applied`).
  5. `L5`: Hard fail-closed stop (`ERR_MANDATORY_BUDGET_EXHAUSTED`) triggered ONLY after L1–L4 deterministic degradation order is exhausted AND mandatory `P0_MANDATORY` or `I-14` `CONFLICT_DISCLOSURE` still cannot fit within $(B_{\text{canon}}, T_{\text{eff}})$ under the active counting mode (including `BYTE_RATIO_FALLBACK`) — MUST NOT drop `P0_MANDATORY` or `CONFLICT_DISCLOSURE`.

## 4. Falsifiable Acceptance Gates (`GATE-CM17-05-01`..`06`)

**Delivery boundary:** `GATE-CM17-05-01..05` (including the `#1199` Resolution 7 cross-owner conformance tests covering unknown tokenizer, changed renderer, protocol overhead, Unicode, and profile-version mismatch) are mandatory downstream implementation-phase acceptance gates for the Rust/crate implementation that consumes this contract. They are **not delivered or claimed as executed by this `0 crates/**` pure-architecture specification PR**; only normative contract alignment and bilingual parity (`GATE-CM17-05-06`) are verified here.

1. **`GATE-CM17-05-01`**: `TaskRequirementGraph` rejects cycles and validates canonical `Owner F`/`Owner C` <-> `Owner G` schema boundaries.
2. **`GATE-CM17-05-02`**: Stage A hard filter blocks 100% of `I-13`/`I-20`/stale/env-mismatched candidates before Stage B scoring.
3. **`GATE-CM17-05-03`**: Stage B enforces constrained dependency-gated greedy selection over $F(S)$ (without claiming submodular $(1-1/e)$ approximation guarantees) with prerequisite-gated dependency floors, fail-closed `ERR_INVALID_CANDIDATE_COST` on `cost(e) <= 0`/invalid cost, deterministic 4-key tie-breaking `(priority_tier_rank, -p0_conflict_floor_gain, cost(e), canonical_candidate_id)`, and emits `SUFFICIENCY_INCOMPLETE` + `unmet_requirements[]` + `OverflowPlan` when floors cannot be met.
4. **`GATE-CM17-05-04`**: `CONFLICT_DISCLOSURE` (`I-14`) is never silently truncated across L1–L5 degradation.
5. **`GATE-CM17-05-05`**: Dual-track byte/token budget accounting enforces `adapter_tokenizer_profile_id` (`ERR_UNKNOWN_TOKENIZER_PROFILE`), required per-profile `rho_min` (`ERR_INVALID_BUDGET_PARAMETER`), mode reconciliation formulas, fallback chain, safety margin (`[TO_VALIDATE]`, `I-22`), and `#1199` Resolution 7 cross-owner conformance scenarios (unknown tokenizer, changed renderer, protocol overhead, Unicode, profile-version mismatch) across `G <-> H`.
6. **`GATE-CM17-05-06`**: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) and Stage 1 zero-collision standalone creation pass 100%.
