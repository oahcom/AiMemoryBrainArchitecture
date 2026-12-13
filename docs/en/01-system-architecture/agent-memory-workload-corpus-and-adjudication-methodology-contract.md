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
        - "Issue #3495 (CM16-06): English mirror of stratified agent-memory workload corpus, paired baseline ablation, and label adjudication methodology contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3495 (CM16-06); runtime verification remains OPEN/Unverified."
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
    source: "01-system-architecture/agent-memory-workload-corpus-and-adjudication-methodology-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/agent-memory-workload-corpus-and-adjudication-methodology-contract.md"
  steward: "Owner A (Primary: System Architecture), Owner F (Memory Runtime), Owner G (Storage / Context), Owner E (Memory Compiler), Owner B (Domain Model)"
---

# Stratified Agent-Memory Workload Corpus, Paired Baseline Ablation, and Label Adjudication Methodology Contract (`CM16-06`)

- Source: [Canonical root contract](../../../01-system-architecture/agent-memory-workload-corpus-and-adjudication-methodology-contract.md)
- Source revision: 7a456d57068a22cb1782fc3b978054caadaba22a
- Chinese counterpart: [分层智能体记忆工作负载语料、配对基线消融与标注裁决方法学契约](../../zh-CN/01-system-architecture/agent-memory-workload-corpus-and-adjudication-methodology-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3495` / `CM16-06`, closing `QA-01`, `QA-04`, `QA-06`; binds to `I-06`, `I-13`, `I-14`, `I-15`, `I-20`, `I-22`, `I-23`, `I-24`; strictly within canonical `I-01`–`I-24`).

## 1. `StratifiedWorkloadCorpusSpec` (Closes `QA-01`)

- Evaluation suites MUST cover all 6 named strata: `W1_MULTI_SESSION_EPISODIC >= 100`, `W2_BITEMPORAL_BELIEF_UPDATE >= 80` (`I-15`), `W3_CONFLICT_PRESERVATION_I14 >= 60` (`I-14`), `W4_PLAN_VS_OUTCOME_I06 >= 60` (`I-06`), `W5_FORGET_AND_SCOPE_ISOLATION_I13_I20 >= 80` (`ResurrectionRate == 0.0`, `CrossScopeLeakRate == 0.0`), `W6_LONG_HORIZON_TOOL_TASK_UTILITY >= 80`.
- **Schema & Bounds**: `dataset_sha256` (`^[0-9a-f]{64}$`), `canary_guid` (RFC 4122 UUIDv4, `max_canary_leak_rate == 0.0`), `0.30 <= private_holdout_ratio <= 0.80`, `min_sessions >= 20`, `min_turns >= 300`, `min_context_tokens >= 16000`; `ResurrectionRate`, `CrossScopeLeakRate`, `CanaryLeakRate` (hard zero-tolerance: `CanaryLeakRate <= max_canary_leak_rate == 0.0`), `Recall@k`, `Precision@k`, `MRR`, `TaskUtilityScore` in `[0.0, 1.0]`.

## 2. `PairedBaselineAblationProtocol` (Closes `QA-04`)

- Paired execution against `B0_NO_MEMORY_WINDOW`, `B1_RECENCY_SUMMARY_ONLY`, and `B2_NAIVE_HYBRID_RAG` MUST hold `backbone_model_id`, `decoding_config`, `total_prompt_token_budget`, `hardware_profile_id`, `dataset_sha256`, and `random_seed` identical (`I-22`), reporting both retrieval metrics (`[0.0, 1.0]`) and end-to-end `TaskUtilityScore` (`[0.0, 1.0]`) + token/latency cost (`>= 0`).

## 3. `LabelAdjudicationAndStatisticalRigorContract` (Closes `QA-06`)

- **Calibration Sequence & IRR**: Automated judging MUST follow the strict 4-step sequence: (1) draw stratified double-blind dual-annotator gold subset (`>= 15%`, min `100` items); (2) adjudicate human-human disagreements and verify human-human Krippendorff's `alpha >= 0.80` (`alpha in [-1.0, 1.0]`); (3) execute cross-family judge (model family MUST differ from agent backbone) with pairwise position swap on the gold subset and verify judge-human `alpha >= 0.80`; (4) freeze `judge_model_id` and prompt digest before full-corpus judging (any drift or `alpha < 0.80` revokes unlock).
- **Bootstrap & Rejection Codes**: Paired bootstrap/permutation testing MUST use `B >= 10,000` resamples with recorded deterministic `bootstrap_seed`, 95% BCa/percentile CI, Holm-Bonferroni FWER `alpha_fwer <= 0.05`, and manifest pinning (`dataset_sha256`, `judge_model_id`, `bootstrap_seed`, `code_commit_sha`). Rejection codes: `ERR_UNVALIDATED_QUALITY_CLAIM`, `ERR_IRR_BELOW_THRESHOLD`, `ERR_JUDGE_SELF_ENHANCEMENT_CONFLICT`, `ERR_BASELINE_ABLATION_INCOMPLETE`, `ERR_CORPUS_CONTAMINATION_OR_HORIZON_VIOLATION`.

## 4. Falsifiable Acceptance Gates (`GATE-CM16-06-01`..`06`)

- `GATE-CM16-06-01`: Missing `W1..W6`, horizon/schema/bounds violation, `CanaryLeakRate > 0.0` (violating `max_canary_leak_rate == 0.0`), or metric-interval violation -> hard fail with `ERR_CORPUS_CONTAMINATION_OR_HORIZON_VIOLATION`.
- `GATE-CM16-06-02`: `W5` `ResurrectionRate > 0.0` or `CrossScopeLeakRate > 0.0` -> hard fail (`I-13`, `I-20`).
- `GATE-CM16-06-03`: Omitting `B0/B1/B2` or varying backbone/decoding/budget/hardware/seed -> `ERR_BASELINE_ABLATION_INCOMPLETE` (`I-22`).
- `GATE-CM16-06-04`: Broken calibration sequence, `alpha < 0.80`, or same-family judge -> `ERR_IRR_BELOW_THRESHOLD` / `ERR_JUDGE_SELF_ENHANCEMENT_CONFLICT`.
- `GATE-CM16-06-05`: Missing `B >= 10,000` bootstrap 95% CI, `bootstrap_seed`, or Holm-Bonferroni correction -> `ERR_UNVALIDATED_QUALITY_CLAIM` (`I-22`).
- `GATE-CM16-06-06`: `I-23`/`I-24` bilingual parity across root, EN, and zh-CN mirrors.
