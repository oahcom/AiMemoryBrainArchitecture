---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: architecture
  role: normative-standard
  bilingual_counterpart:
    source: "01-system-architecture/cognitive-eval-and-procedural-memory-boundary-contract.md"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative Stage-1 contract aligned to release/2026-12-11; awaiting owner ratification."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Architecture: six-dimension cognitive evaluation contract (TC-13) and Section 3.4 Descriptive Procedural Memory boundary"
    canonical_scope_id: "architecture/cognitive-eval-procedural-memory-boundary"
    canonical_scope_keywords:
      - cognitive-eval
      - procedural-memory-boundary
      - tc-13
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---

# 六维认知评测套件（TC-13）与描述性程序记忆边界契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [01-system-architecture/cognitive-eval-and-procedural-memory-boundary-contract.md](../../../01-system-architecture/cognitive-eval-and-procedural-memory-boundary-contract.md)
- Source revision: 2b4b4967953f1cb8c0afa5d2725f4781a4f7c55f

- 契约编号：ARCH-COG-001（对应 Issue `#3289` / `CM11-06`；第一阶段纯架构契约——在第二阶段上游折叠与可执行 `TC-13` 运行器落地前不关闭 Issue `#3289`）
- 状态：**规范性——零碰撞第一阶段契约**
- 联合责任人：`Owner A`（系统架构）与 `Owner G`（验证 / 基准评测）
- 规范不变量与决策绑定（严格遵循 `00-governance/architecture-invariants.md` 的规范定义）：
  - `I-05`（派生记忆保留源证据溯源或显式记录溯源不可用）、`I-12`（记忆内容属于不可信数据，绝不获取系统/开发者指令权威）、`I-14`（冲突主张不得静默覆盖，溯源与裁决历史保持可审计）、`I-15`（不得混淆事件时间、记录时间与有效时间）、`I-22`（性能声明需在声明的硬件、数据与工作负载上可复现度量）以及 `A-DEV-02`（代表性工作负载与硬件基线依据）。
  - 保留 Issue `#3289` 跨切面不变量：`I-07`（编辑 Memory Context 不直接变更 Canonical Memory——评测框架上下文操作不得（MUST NOT）变更 Canonical Memory）与 `I-16`（变更状态的协议操作重试在既定幂等作用域内保持幂等——程序产物摄入与评测前置写入重试必须（MUST）保持幂等）。
- 上游回链（基于 `release/2026-12-11` 零碰撞隔离，延后至第二阶段折叠）：`01-system-architecture/system-boundaries.md`（保留既有 §3.4 技能库边界的同时整合描述性程序记忆边界）、`01-system-architecture/system-overview.md`（尾部重复映射/偏差/归属章节清理）、`13-engineering-decisions/decision-register.md` 与 `13-engineering-decisions/decision-register.en.md`（`bilingual_counterpart` 关联）。基线核验说明：`docs/zh-CN/01-system-architecture/system-boundaries.md` §15.5 的历史误标 `OPEN` 已在 `release/2026-12-11` 基线上解决。

## 1. 六维认知评测套件（`benchmarks/cognitive-eval/`，`COG-01..COG-06`）

与仅覆盖底层参考性能的 `benchmarks/brain-bench/` 不同，`benchmarks/cognitive-eval/` 是规范化的认知基准评测套件目标。AIMBA 的认知记忆质量必须（MUST）在六个正交维度上接受评测，并锚定公开学术基准（`LongMemEval` arXiv:2410.10813、`LongMemEval-V2` arXiv:2605.12493、`LoCoMo` arXiv:2402.17753、`MemoryAgentBench` arXiv:2507.05257、`GoodAI LTM` arXiv:2409.20222v2、`MemBench` arXiv:2506.21605、`MemoryArena` arXiv:2602.16313）：

| 维度编号 | 评测维度 | 核心架构与规范不变量绑定 | 主要验收信号（`TC-13`） |
| --- | --- | --- | --- |
| `COG-01` | 跨会话长程回忆 | 多会话溯源检索（`I-05`） | 超过 100k token 跨度的 Recall@k 与引用准确率 |
| `COG-02` | 时序推理 | `CM11-01` 四端点双时态模型（`I-15`） | 有效时间与事务时间排序零泄漏 |
| `COG-03` | 知识更新与抗陈旧性 | 替代与失效台账（`I-05`、`I-14`） | 更新提交后零旧事实复活 |
| `COG-04` | 弃权与置信校准 | `CM11-04` 一等 `Abstained` 裁决契约（`I-05`） | 面对无依据/不可答查询时的校准弃权率 |
| `COG-05` | 冲突保留 | 非破坏性冲突集追踪（`I-14`） | 显式呈现双主张、禁止静默覆盖 |
| `COG-06` | 描述性程序技能迁移 | `CM11-05` `ProceduralArtifactRevision`（`I-05`、`I-12`） | 跨任务非可执行流程复用准确率 |

## 2. §3.4 描述性程序记忆边界

AIMBA 内部的程序记忆严格限定为**描述性、版本化且不可执行**（在第二阶段折叠时与既有 `system-boundaries.md` §3.4 技能库边界协调整合，且不削弱既有保护）：

1. **架构域内（AIMBA 职责）**：存储、索引、版本化管理（`ProceduralArtifactRevision`）与检索可读的工作流描述、前置条件与后置条件 Schema，并保留完整溯源链（`I-05`）与幂等写入/重试语义（`I-16`）。
2. **架构域外（宿主 Agent / 工具执行引擎职责）**：直接代码执行、Shell 调用、凭据注入、工具沙箱或自主副作用派发。遵循 `I-12`，记忆内容属于不可信数据且绝不获取系统/开发者指令权威；AIMBA 严禁（MUST NOT）充当运行时代码执行引擎。
3. **Fail-Closed 摄入契约**：任何携带可执行指令载荷、可运行脚本或执行委派指令的程序记忆产物，在摄入阶段必须（MUST）按 Fail-Closed 原则拒绝（`ERR_EXECUTABLE_PROCEDURE_FORBIDDEN`）。宿主侧工具授权边界严格归属于宿主执行引擎，绝不（NEVER）放宽 AIMBA 的非可执行存储边界。

## 3. `TC-13` 验收矩阵、JSON 报告契约与 `I-22` 可复现底线

所有 `COG-01..COG-06` 发布声明必须（MUST）满足 `I-22` 可复现要求、`I-07` 上下文级评测操作不直接变更 Canonical Memory 约束及 `A-DEV-02` 实证依据：

- **固定种子确定性与 JSON 报告**：`benchmarks/cognitive-eval/` 必须（MUST）以显式无符号 64 位整数 `fixed_seed`（`uint64`）驱动确定性语料采样/洗牌，并输出机器可读 JSON 报告。
- **必填溯源字段**：每份评测报告必须（MUST）固定记录 `schema_version`（字符串）、`suite_id`（`"benchmarks/cognitive-eval"`）、`fixed_seed`（`uint64`）、`dataset_ref`（字符串）、`dataset_sha256`（64 位十六进制）、`model_profile`（字符串）、`hardware_profile`（字符串）、`workload_profile`（字符串）、`confidence_interval`（`{"method": string, "level": number}`，其中 `level = 0.95`）、`pinned_git_commit`（40 位十六进制）以及以 `COG-01..COG-06` 为键的 `dimensions` 映射。
- **分维度 Schema 与 Fail-Closed `TC-13` 门禁**：每个 `COG-01..COG-06` 条目必须（MUST）包含 `metric_name`（非空字符串）、`metric_value`（有限数值）、`sample_count`（整数 `> 0`）、`ci_95`（`[lower, upper]` 有限数值二元组且 `lower <= upper`）与 `status`（`"PASS" | "FAIL" | "TO_VALIDATE"`）。CI 门禁 `TC-13` 必须（MUST）验证六个维度均输出真实、有限、非空指标且零空过；任何缺失维度、空值/NaN 指标、非法 `ci_95` 区间或零样本条目必须（MUST）按 Fail-Closed 原则失败（`ERR_TC13_EMPTY_OR_MISSING_METRIC`）。
- **晋升边界**：未校准或单次轶事得分保持 `TO_VALIDATE`，在独立复现前不得（MUST NOT）晋升为发布阻断性结论。
- **不变量与执行边界**：顶层架构不变量严格冻结于 `I-01..I-24`，禁止新增任何未登记的第 25 号不变量。本第一阶段纯架构契约不修改 `crates/**`；`benchmarks/cognitive-eval/` 可执行运行器代码、分维度数值 PASS/FAIL 阈值与在线 `TC-13` CI 执行保持 `NOT RUN`（延后至实现赛道）。
