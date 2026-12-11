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
        - "Issue #3495 (CM16-06)：分层智能体记忆工作负载语料、配对基线消融与标注裁决方法学契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3495（CM16-06）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "六分层智能体记忆工作负载语料（QA-01）、同配置配对基线消融 B0/B1/B2（QA-04）与 IRR/跨家族裁判统计严谨性（QA-06）"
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
    en: "docs/en/01-system-architecture/agent-memory-workload-corpus-and-adjudication-methodology-contract.md"
    zh-CN: null
  steward: "Owner A（主责：系统架构）、Owner F（记忆运行时）、Owner G（存储与上下文）、Owner E（记忆编译器）、Owner B（领域模型）"
---

# 分层智能体记忆工作负载语料、配对基线消融与标注裁决方法学契约（`CM16-06`）

- 源规范：[根级完整规范文档](../../../01-system-architecture/agent-memory-workload-corpus-and-adjudication-methodology-contract.md)
- 源文件版本：7a456d57068a22cb1782fc3b978054caadaba22a
- 英文对应：[Stratified Agent-Memory Workload Corpus, Paired Baseline Ablation, and Label Adjudication Methodology Contract](../../en/01-system-architecture/agent-memory-workload-corpus-and-adjudication-methodology-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3495` / `CM16-06`、闭合 `QA-01`、`QA-04`、`QA-06` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-06`、`I-13`、`I-14`、`I-15`、`I-20`、`I-22`、`I-23`、`I-24`，严格限于 24 条规范不变量 `I-01`–`I-24`）。

## 1. 分层工作负载语料规范（`StratifiedWorkloadCorpusSpec`，闭合 `QA-01`）

- 评测套件 MUST 覆盖全部 6 个具名分层：`W1_MULTI_SESSION_EPISODIC >= 100`、`W2_BITEMPORAL_BELIEF_UPDATE >= 80`（`I-15`）、`W3_CONFLICT_PRESERVATION_I14 >= 60`（`I-14`）、`W4_PLAN_VS_OUTCOME_I06 >= 60`（`I-06`）、`W5_FORGET_AND_SCOPE_ISOLATION_I13_I20 >= 80`（`ResurrectionRate == 0.0`、`CrossScopeLeakRate == 0.0`）、`W6_LONG_HORIZON_TOOL_TASK_UTILITY >= 80`。
- **可机检 Schema 与上下界**：`dataset_sha256`（`^[0-9a-f]{64}$`）、`canary_guid`（RFC 4122 UUIDv4，`max_canary_leak_rate == 0.0`）、`0.30 <= private_holdout_ratio <= 0.80`、`min_sessions >= 20`、`min_turns >= 300`、`min_context_tokens >= 16000`；`ResurrectionRate`、`CrossScopeLeakRate`、`CanaryLeakRate`（零容忍硬上限：`CanaryLeakRate <= max_canary_leak_rate == 0.0`）、`Recall@k`、`Precision@k`、`MRR`、`TaskUtilityScore` 均位于 `[0.0, 1.0]`。

## 2. 配对基线消融协议（`PairedBaselineAblationProtocol`，闭合 `QA-04`）

- MUST 在严格相同的 `backbone_model_id`、`decoding_config`、`total_prompt_token_budget`、`hardware_profile_id`、`dataset_sha256` 与 `random_seed` 下与 `B0_NO_MEMORY_WINDOW`、`B1_RECENCY_SUMMARY_ONLY`、`B2_NAIVE_HYBRID_RAG` 配对执行（`I-22`），同时报告检索指标（`[0.0, 1.0]`）与端到端 `TaskUtilityScore`（`[0.0, 1.0]`）及 token/延迟成本（`>= 0`）。

## 3. 标注裁决与统计严谨性契约（`LabelAdjudicationAndStatisticalRigorContract`，闭合 `QA-06`）

- **裁判校准序列与 IRR**：自动裁决 MUST 遵循严格 4 步序列：（1）抽取分层双盲双标注黄金集（`>= 15%` 且 `>= 100` 条）；（2）裁决人-人标注分歧并验证人-人 Krippendorff `alpha >= 0.80`（`alpha in [-1.0, 1.0]`）；（3）在黄金集上运行跨家族裁判（模型家族 MUST 异于被测智能体基座）+ 成对位置交换并验证裁判-人 `alpha >= 0.80`；（4）冻结 `judge_model_id` 与提示摘要后方可解锁全量自动裁决（任何漂移或 `alpha < 0.80` 立即撤销解锁）。
- **自助法/置换重采样与拒收码**：配对自助法/置换检验（bootstrap/permutation testing）MUST 采用 `B >= 10,000` 次重采样、记录确定性 `bootstrap_seed`、95% BCa/百分位置信区间（95% BCa/percentile CI）、Holm-Bonferroni FWER `alpha_fwer <= 0.05`，并在清单中固定 `dataset_sha256`、`judge_model_id`、`bootstrap_seed`、`code_commit_sha`。拒收码：`ERR_UNVALIDATED_QUALITY_CLAIM`、`ERR_IRR_BELOW_THRESHOLD`、`ERR_JUDGE_SELF_ENHANCEMENT_CONFLICT`、`ERR_BASELINE_ABLATION_INCOMPLETE`、`ERR_CORPUS_CONTAMINATION_OR_HORIZON_VIOLATION`。

## 4. 可证伪验收门禁（`GATE-CM16-06-01`..`06`）

- `GATE-CM16-06-01`：缺失 `W1..W6`、违反长程/Schema/上下界约束、实测 `CanaryLeakRate > 0.0`（违反 `max_canary_leak_rate == 0.0`）或违反指标区间约束 -> 硬失败并返回 `ERR_CORPUS_CONTAMINATION_OR_HORIZON_VIOLATION`。
- `GATE-CM16-06-02`：`W5` 出现 `ResurrectionRate > 0.0` 或 `CrossScopeLeakRate > 0.0` -> 硬失败（`I-13`、`I-20`）。
- `GATE-CM16-06-03`：缺失 `B0/B1/B2` 或基座/解码/预算/硬件/种子不一致 -> `ERR_BASELINE_ABLATION_INCOMPLETE`（`I-22`）。
- `GATE-CM16-06-04`：违反 4 步校准序列、`alpha < 0.80` 或同家族裁判 -> `ERR_IRR_BELOW_THRESHOLD` / `ERR_JUDGE_SELF_ENHANCEMENT_CONFLICT`。
- `GATE-CM16-06-05`：缺失 `B >= 10,000` 自助法 95% CI、`bootstrap_seed` 或 Holm-Bonferroni 校正 -> `ERR_UNVALIDATED_QUALITY_CLAIM`（`I-22`）。
- `GATE-CM16-06-06`：`I-23`/`I-24` 验证根规范、EN 与 zh-CN 镜像 1:1 对等。
