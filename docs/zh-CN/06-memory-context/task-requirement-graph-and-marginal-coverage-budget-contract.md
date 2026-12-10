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
    en: "docs/en/06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md"
    zh-CN: null
---
- 源规范：[`06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md`](../../../06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md)
- 源版本：b400f42a1f2eca48bfef67354f7961ca11ae810c

# 任务需求图、硬过滤次模边际覆盖与跨分词器预算契约（`CM17-05`）

- **跟踪 Issue**：`#3541`（`CM17-05`，收口 `MG-OPEN-01`）
- **Stage 1 零冲突交付**：独立内存上下文契约文件，闭合 `06-memory-context/README.md` 与 `06-memory-context/context-budget-and-sufficiency.md` 中的 `MG-OPEN-01` 缺口（Stage 2 回链待重叠在途 PR 合入后执行）。
- **零重叠边界**：L3 外科手术式证据压缩内部逻辑严格委托给 `CM16-04 (#3493)`。
- **不变量**：`I-07`、`I-13`、`I-14`、`I-20`、`I-22`、`I-23`、`I-24`。
- **Owner 归属**：主责 `Owner G`；会签 `Owner F`、`Owner C`、`Owner H`、`Owner D`、`Owner I`。

## 1. `TaskRequirementGraphSchemaContract`（`Owner F` / `Owner C` <-> `Owner G`）

- **DAG Schema**：`RequirementNode` 包含 `requirement_id`、`requirement_kind`（`MANDATORY_SAFETY_CONSTRAINT | ACTIVE_GOAL_FACET | CONFLICT_DISCLOSURE | TEMPORAL_ANCHOR | EVIDENCE_PROVENANCE | BACKGROUND_SUPPORT`）、`priority_tier`（`P0_MANDATORY | P1_CORE_GOAL | P2_EVIDENCE_ANCHOR | P3_BACKGROUND`）、`min_coverage_floor [TO_VALIDATE]`、`requirement_weight [TO_VALIDATE]`、`dependency_edges[]`、`uncertainty_disclosure_required`。
- **无环校验**：优化前必须拒绝依赖环；`P0_MANDATORY` 与 `CONFLICT_DISCLOSURE` 节点具备不可抑制底线语义。

## 2. `HardFilteredSubmodularCoverageOptimizerContract`

- **阶段 A — 不可绕过硬过滤**：在任何效用打分前，100% 拦截触发 `AUTHZ_DENIED_I13`、`FORGOTTEN_I20`、`STALE_TEMPORAL`、`ENV_MISMATCH` 或 `INTEGRITY_FAIL` 的候选。
- **阶段 B — 预算受限次模边际效用**：贪心最大化 $\Delta F(e \mid S) / \text{cost}(e)$，显式惩罚冗余、延迟、压缩失真与不确定性隐藏（所有权重标 `[TO_VALIDATE]`）并执行确定性平局决胜。
- **显式充分性报告**：当必选底线无法装入时，显式输出 `SUFFICIENCY_INCOMPLETE` + `unmet_requirements[]` + `OverflowPlan`；严禁静默截断 `I-14` `CONFLICT_DISCLOSURE` 节点。

## 3. `CrossTokenizerBudgetAccountingContract`（`Owner G` <-> `Owner H`）

- **双轨核算**：同步追踪 `canonical_byte_budget` 与 `effective_token_ceiling`，由 `adapter_tokenizer_profile_id`、`reconciliation_mode`（`EXACT_PREFLIGHT_API | LOCAL_BPE_ESTIMATE | BYTE_RATIO_FALLBACK`）与 `tokenizer_variance_safety_margin_pct [TO_VALIDATE]` 参数化。
- **固定 L1–L5 确定性降级序**：
  1. `L1`：丢弃冗余 `P3_BACKGROUND` 项。
  2. `L2`：裁剪冗长 `P2_EVIDENCE_ANCHOR` 摘录但保留溯源句柄。
  3. `L3`：调用外科手术式压缩（委托 `CM16-04`）。
  4. `L4`：为可延后 `P1_CORE_GOAL` 面向输出 `OverflowPlan`。
  5. `L5`：硬失败封闭停止——永不丢弃 `P0_MANDATORY` 或 `I-14` `CONFLICT_DISCLOSURE`。

## 4. 可证伪验收门禁（`GATE-CM17-05-01`..`06`）

1. **`GATE-CM17-05-01`**：`TaskRequirementGraph` 拒绝环路并校验规范 `Owner F`/`Owner C` <-> `Owner G` Schema 边界。
2. **`GATE-CM17-05-02`**：阶段 A 硬过滤在阶段 B 打分前 100% 阻断 `I-13`/`I-20`/过期/环境不匹配候选。
3. **`GATE-CM17-05-03`**：阶段 B 贪心次模选择在平局下确定性一致，底线无法满足时输出 `SUFFICIENCY_INCOMPLETE` + `unmet_requirements[]` + `OverflowPlan`。
4. **`GATE-CM17-05-04`**：`CONFLICT_DISCLOSURE`（`I-14`）在 L1–L5 全降级序中永不被静默截断。
5. **`GATE-CM17-05-05`**：跨 `G <-> H` 双轨字节/Token 核算严格遵守 `adapter_tokenizer_profile_id` 与安全余量（`[TO_VALIDATE]`，`I-22`）。
6. **`GATE-CM17-05-06`**：`docs/en/` 与 `docs/zh-CN/` 双语对等（`I-23`/`I-24`）及 Stage 1 零碰撞独立创建 100% 通过。
