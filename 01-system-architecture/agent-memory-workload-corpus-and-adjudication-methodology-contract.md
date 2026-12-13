---
document_metadata:
  domain: "architecture"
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
        - "Issue #3495 (CM16-06): StratifiedWorkloadCorpusSpec (QA-01), PairedBaselineAblationProtocol (QA-04), and LabelAdjudicationAndStatisticalRigorContract (QA-06)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3495 (CM16-06); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Candidate"
    canonical_scope: "6-stratum agent-memory workload corpus (QA-01), matched paired baseline ablation B0/B1/B2 (QA-04), and IRR/cross-family judge statistical rigor (QA-06)"
    canonical_scope_id: "architecture/agent-memory-workload-corpus-adjudication-methodology"
    canonical_scope_keywords:
      - "workload-corpus"
      - "paired-baseline-ablation"
      - "label-adjudication"
      - "cm16-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/01-system-architecture/agent-memory-workload-corpus-and-adjudication-methodology-contract.md"
    zh-CN: "docs/zh-CN/01-system-architecture/agent-memory-workload-corpus-and-adjudication-methodology-contract.md"
  steward: "Owner A (Primary: System Architecture), Owner F (Memory Runtime), Owner G (Storage / Context), Owner E (Memory Compiler), Owner B (Domain Model)"
---

# Stratified Agent-Memory Workload Corpus, Paired Baseline Ablation, and Label Adjudication Methodology Contract (`CM16-06`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3495` / `CM16-06`, closing `QA-01`, `QA-04`, `QA-06`)
> **Authority & Boundaries**: Complements `01-system-architecture/system-quality-attributes.md` (`QA-01`, `QA-04`, `QA-06`) via deferred Stage-2 back-links for zero file collision. Strictly binds to `I-06`, `I-13`, `I-14`, `I-15`, `I-20`, `I-22`, `I-23`, `I-24` (strictly within the 24 canonical invariants `I-01`–`I-24`).

## 1. `StratifiedWorkloadCorpusSpec` (Closes `QA-01`)

Every quality evaluation suite MUST cover all 6 mandatory named strata with minimum item floors:
- `W1_MULTI_SESSION_EPISODIC >= 100`
- `W2_BITEMPORAL_BELIEF_UPDATE >= 80` (`I-15`)
- `W3_CONFLICT_PRESERVATION_I14 >= 60` (`I-14`)
- `W4_PLAN_VS_OUTCOME_I06 >= 60` (`I-06`)
- `W5_FORGET_AND_SCOPE_ISOLATION_I13_I20 >= 80` (hard zero-tolerance: `ResurrectionRate == 0.0`, `CrossScopeLeakRate == 0.0`)
- `W6_LONG_HORIZON_TOOL_TASK_UTILITY >= 80`
- **Machine-Checkable Corpus Schema & Bounds**:
  - `dataset_sha256`: `string`, regex `^[0-9a-f]{64}$` (immutable corpus snapshot SHA-256).
  - `canary_guid`: `string`, RFC 4122 UUIDv4 regex `^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$` (`max_canary_leak_rate == 0.0`).
  - `private_holdout_ratio`: `number`, bounded `0.30 <= private_holdout_ratio <= 0.80` (upper bound prevents degenerate public eval splits).
  - `min_sessions`: `integer >= 20`; `min_turns`: `integer >= 300`; `min_context_tokens`: `integer >= 16000`.
  - **Metric Intervals**: `ResurrectionRate in [0.0, 1.0]`, `CrossScopeLeakRate in [0.0, 1.0]`, `CanaryLeakRate in [0.0, 1.0]` (hard zero-tolerance: `CanaryLeakRate <= max_canary_leak_rate == 0.0`), `Recall@k in [0.0, 1.0]`, `Precision@k in [0.0, 1.0]`, `MRR in [0.0, 1.0]`, `TaskUtilityScore in [0.0, 1.0]`.

## 2. `PairedBaselineAblationProtocol` (Closes `QA-04`)

- Mandatory side-by-side paired execution against `B0_NO_MEMORY_WINDOW`, `B1_RECENCY_SUMMARY_ONLY`, and `B2_NAIVE_HYBRID_RAG` under strictly identical `backbone_model_id`, `decoding_config`, `total_prompt_token_budget`, `hardware_profile_id`, `dataset_sha256`, and `random_seed` (`I-22`).
- Reports MUST publish BOTH intermediate retrieval metrics (`Recall@k`, `Precision@k`, `MRR` in `[0.0, 1.0]`) AND end-to-end `TaskUtilityScore` (`[0.0, 1.0]`) + token/latency cost (`>= 0`).

## 3. `LabelAdjudicationAndStatisticalRigorContract` (Closes `QA-06`)

- **Double-Blind Gold & IRR Floor**: Double-blind dual-annotator gold subset (`>= 15%`, minimum `100` items); Krippendorff's `alpha in [-1.0, 1.0]` with `alpha >= 0.80` is mandatory for BOTH human-human and judge-human agreement before unlocking automated judging.
- **Judge Calibration Sequence**: Automated judging MUST follow the strict 4-step sequence: (1) draw stratified double-blind gold subset (`>= 15%`, `>= 100` items); (2) adjudicate human-human disagreements and verify human-human `alpha >= 0.80`; (3) execute cross-family judge (model family MUST differ from agent backbone) with pairwise position swap on the gold subset and verify judge-human `alpha >= 0.80`; (4) freeze `judge_model_id` and prompt digest before full-corpus judging (any drift or `alpha < 0.80` revokes unlock).
- **Bootstrap Resampling & Reproducibility**: Paired bootstrap/permutation testing MUST use `B >= 10,000` resamples with recorded deterministic `bootstrap_seed`, 95% BCa/percentile CI, Holm-Bonferroni FWER `alpha_fwer <= 0.05`, and manifest pinning (`dataset_sha256`, `judge_model_id`, `bootstrap_seed`, `code_commit_sha`).
- **Normative Rejection Codes**: `ERR_UNVALIDATED_QUALITY_CLAIM`, `ERR_IRR_BELOW_THRESHOLD`, `ERR_JUDGE_SELF_ENHANCEMENT_CONFLICT`, `ERR_BASELINE_ABLATION_INCOMPLETE`, `ERR_CORPUS_CONTAMINATION_OR_HORIZON_VIOLATION`.

## 4. Falsifiable Acceptance Gates (`GATE-CM16-06-01`..`06`)

- `GATE-CM16-06-01`: Manifest omitting `W1..W6`, failing horizon/schema bounds (`dataset_sha256`, `canary_guid`, `0.30 <= private_holdout_ratio <= 0.80`), measuring `CanaryLeakRate > 0.0` (violating `max_canary_leak_rate == 0.0`), or violating metric intervals fails hard with `ERR_CORPUS_CONTAMINATION_OR_HORIZON_VIOLATION`.
- `GATE-CM16-06-02`: Any `W5` run with `ResurrectionRate > 0.0` or `CrossScopeLeakRate > 0.0` fails hard (`I-13`, `I-20`).
- `GATE-CM16-06-03`: Report omitting `B0/B1/B2` or varying backbone/decoding/budget/hardware/seed fails with `ERR_BASELINE_ABLATION_INCOMPLETE` (`I-22`).
- `GATE-CM16-06-04`: Automated judge violating the 4-step calibration sequence, `alpha < 0.80`, or same-family judge/backbone fails with `ERR_IRR_BELOW_THRESHOLD` / `ERR_JUDGE_SELF_ENHANCEMENT_CONFLICT`.
- `GATE-CM16-06-05`: Any `I-22` quality claim lacking `B >= 10,000` paired bootstrap 95% CI, deterministic `bootstrap_seed`, and Holm-Bonferroni correction fails with `ERR_UNVALIDATED_QUALITY_CLAIM`.
- `GATE-CM16-06-06`: `I-23`/`I-24` bilingual parity verifies root + EN + zh-CN mirrors ship together with identical strata, error codes, and gate IDs.
