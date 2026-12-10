---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "为原本无 front-matter 的镜像补 GOV-DOC-002 分类：仅记录 domain、role、状态与规范源路径（依据正文自述：Status: DECIDED quality priorities and measurement principles）；不主张规范权威，也不证明与源语义对等。补元数据前正文 blob：1c7ea192fa653f789aafa5e04559ad259b05884d。"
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
    source: "01-system-architecture/system-quality-attributes.md"
    en: "docs/en/01-system-architecture/system-quality-attributes.md"
    zh-CN: null
---
# 系统质量属性

- 文档 ID：SYS-QA-001
- 版本：1.0
- 源规范：[规范性原文](../../../01-system-architecture/system-quality-attributes.md)
- 源版本： 2aca0146f56643abf28fc8e80e782762c1d05f4f
- 对应英文：[System Quality Attributes](../../en/01-system-architecture/system-quality-attributes.md)
- 状态：质量优先级和测量原则为 DECIDED；架构策略为 CANDIDATE；量化目标为 TO_VALIDATE

**范围：** 定义系统级质量模型和验证计划。本文不宣称任何未经测量的性能，也不规定部署拓扑。

## 1. 质量模型

必须在真实 Agent 工作流中评估本系统作为记忆基础设施的质量，而不只是运行向量搜索基准。质量属性之间存在相互影响：更强的来源链和授权检查可能增加延迟；激进缓存可以降低延迟，却可能增加陈旧数据风险；更大的上下文可以提升覆盖率，却会消耗 Token 并分散 Agent 注意力。

优先级属性：
1. 正确性与认知完整性。
2. Scope 隔离、授权与隐私。
3. Canonical/Context 一致性和可恢复性。
4. 来源链完整性与受治理遗忘。
5. 延迟可预测性和资源有界性。
6. Adapter 互操作性与可演进性。
7. 可用性与故障隔离。
8. 有用的记忆激活和可测量的 Agent 层面收益。
9. 可运维性、可观测性和可测试性。

## 2. 质量属性场景

| 属性 | 触发条件 | 必须的响应 | 测量/证据 |
|---|---|---|---|
| 语义正确性 | Agent 提交计划、预测、观察或结果 | 保留认知区别；不能仅凭计划生成已完成事实 | 对抗测试/属性测试；错误结果率 |
| 来源链完整性 | Compiler 派生或压缩记忆 | 每条派生命题都能追溯到来源证据，或明确记录来源链缺口 | 来源链覆盖率；血缘遍历测试 |
| 隔离 | Principal 查询其他 User/Agent/Environment Scope | 在受保护数据影响结果或上下文之前拒绝 | 跨租户/Agent/Environment 渗透测试 |
| Context 一致性 | 并发编辑或增量丢失 | 只有一条权威版本序列；拒绝/协调过期 Base；通过 Snapshot 修复缺口 | 版本不变量测试；协调成功率 |
| Applied 正确性 | 推理进行期间 Adapter 收到上下文变更 | 仅在后续组装边界应用；确认准确版本 | Instrumented Adapter 边界测试 |
| Forget | 已授权 Forget 指向权威记忆和派生物 | 先抑制访问，再分阶段清理；不得过早声称完成 | 抑制耗时、派生物覆盖率、备份策略审计 |
| 接收持久性 | 提交 Event 时 Storage/Compiler/模型故障 | Accepted 必须代表已持久化；下游故障不能丢失已接收 Event | 崩溃注入和重放 |
| Recall 响应性 | Agent 在负载下发起有界 Recall | 在声明预算内返回已授权候选，或明确超时/部分结果 | p50/p95/p99 延迟、超时率和部分结果率 |
| 资源有界性 | 大语料或遥测突发 | 强制执行接收、候选数量、图深度、缓存和队列限制 | CPU/RAM/VRAM/磁盘、队列深度、过载测试 |
| 互操作性 | 新 Agent/LLM 实现接入 | 通过 Adapter 能力等级使用稳定的 Brain 契约 | 多个独立 Adapter 的一致性测试 |
| 可演进性 | Protocol/Schema 增加可选能力 | 版本协商并保持向后兼容，或明确拒绝 | 兼容性矩阵测试 |
| 可用性 | 一个逻辑子系统不可用 | 故障被隔离；其他无关持久数据和权威保持完整 | 故障注入和依赖隔离测试 |
| 实用价值 | 记忆激活改变 Agent 任务表现 | 必须对照基线测量收益或退化，不能假设 | 受控 Agent 任务评估 |

## 3. 系统质量预算

在工作负载和硬件基线确定之前，数值预算保持 **OPEN**。下表是必须纳入的预算维度，不是已经确定的目标值。

| 维度 | 指标 | 分层方式 |
|---|---|---|
| Ingestion | 接收延迟、持久化提交延迟、拒绝/背压率 | Payload 大小、来源、并发写入者 |
| Compilation | 队列等待时间、阶段耗时、重试次数、达到 Canonical 的耗时 | 确定性阶段与模型辅助阶段；模型可用性 |
| Recall | 端到端/各阶段延迟、超时/部分结果率、候选数量 | 热/冷缓存、语料规模、查询类型、Scope 数量 |
| Activation | 从遥测到决策的延迟、误激活、漏掉相关记忆 | 任务类别、风险类别、Adapter 等级 |
| Context | 规划/编辑/提交延迟、版本冲突率、Token/字节预算使用率 | Context 大小、编辑类型、并发 Session |
| Synchronization | Delivery 延迟、Applied 滞后、重试次数、Snapshot 频率、版本缺口率 | Adapter 在线/离线、Delta 大小、网络条件 |
| Governance | 授权延迟、Forget 到访问抑制耗时、策略完成耗时 | 派生物数量、备份策略、Scope 大小 |
| Resources | CPU、RAM、磁盘 IO/容量、GPU/VRAM、网络 | 本地硬件配置、并发、模型启用/禁用 |
| Quality | 有用记忆 Precision/Recall、不受支持命题率、来源链覆盖率、冲突保留情况 | 已标注工作负载和评估集 |
| Agent outcome | 任务成功率、工具/行动错误、恢复时间、重复提问率、上下文 Token 开销 | 任务/环境/Agent/LLM 分组 |

## 4. 性能与评估方法

### 4.1 可复现基准测试声明

每项测试结果必须包含：
- 硬件：CPU、物理内存、GPU 型号/VRAM、存储类型、操作系统/运行时。
- 软件版本、配置，以及使用时的模型和量化方式。
- 语料规模和 Event/Memory/Claim/Entity 数量；Payload 平均大小和尾部大小。
- Scope 分布、Agent Instance 数量和并发 Session 数。
- 查询组合：结构化、词法、语义、时间、关系、混合。
- 缓存状态和预热流程。
- 并发数、到达速率、突发模式和持续时间。
- 正确性数据集和 Ground Truth 标注方法。
- 百分位计算方式、样本量，以及适用时的置信区间。

除非在相同工作负载和正确性标准下完成可复现比较，否则不得接受任何性能倍数或性能优势声明。

### 4.2 必需对照基线

比较以下方案：
1. 无记忆 / Agent 原生基线。
2. 简单检索基线（例如词法或仅 Embedding），在适用时使用。
3. 不包含激活的 Brain Retrieval。
4. 加入 Activation/Context 管理的 Brain Retrieval。
5. 模型辅助 Compilation 与纯确定性流水线的对比。

这些是评估基线，不是技术选型承诺。比较时必须考虑新增 Prompt Token、检索延迟和误激活。

### 4.3 质量指标

建议定义：
- **有用记忆 Precision：** 在已标注的任务上下文判断下，相关激活条目数 / 全部激活条目数。
- **有用记忆 Recall：** 相关激活条目数 / 所有被判断为相关且符合条件的条目数。
- **无依据命题率：** 激活的命题缺少所需 Evidence/Provenance，或超出了来源认知状态。
- **Scope 泄漏率：** 未授权 Scope 中泄露的受保护记录；安全测试目标为零。
- **版本正确率：** 确认与目标 Context/Version 完全一致的比例；无效 Applied 声明目标为零。
- **陈旧数据暴露：** 返回候选的来源代数早于所需一致性 Fence。
- **Forget 抑制延迟：** 从 Forget Fence 持久化到拒绝目标数据读取/激活的时间。
- **Agent 层面实用价值：** 相对于声明基线的成对任务成功率/错误指标，附带置信区间和任务分层。

评估标签、跨家族仲裁、统计有效性、消融基线与发布阻断门禁已在 §4.4–§4.7 及 §14（内联 Brain-bench manifest JSON Schema） 中定义；在套件实际执行前，实测分数仍保持 **TO_VALIDATE**。

### 4.4 公开基准与 AIMBA-AF 对抗套件

每份发布评测 manifest MUST 注册恰好五项公开基准与六套确定性合成 `AIMBA-AF`。Schema 使用按 ID 键控且封闭属性集合的 object：公开基准键为数据集 ID，套件键为 `AF-01`..`AF-06`，每套 `cases` 的键 MUST 使用对应套件的精确 `AF-NN-NNN` 前缀。唯一性由 object 键保证，不再把 `uniqueItems` 当作字段唯一性校验。

#### 4.4.1 必需公开基准覆盖

每个基准条目 MUST 固定 `version`、`license`、`provenance`（`source_uri`、`commit_or_digest`、`retrieved_at`）、`deterministic_seed`、`metric_mapping`（映射到 `QA-01`、`QA-04`、`QA-06`、`I-20` 或 `I-22`）及 `gate_linkage`。

| 公开基准键 | 主要评测重点 | 关联 QA / 不变量 |
|---|---|---|
| `LongMemEval-V2` | 长期多会话回忆、时间更新与拒答 | `QA-01`、`QA-04`、`I-22` |
| `LoCoMo` | 对话记忆连贯性与多跳推理 | `QA-01`、`QA-04`、`I-22` |
| `MemoryAgentBench` | 状态化记忆更新、冲突解决与选择性遗忘 | `QA-01`、`QA-04`、`I-20`、`I-22` |
| `MemBench` | 事实保留、效率与噪声抵抗 | `QA-01`、`QA-04`、`I-22` |
| `AgentMemBench` | 工具型 Agent 效用与上下文开销权衡 | `QA-01`、`QA-04`、`I-22` |

#### 4.4.2 六套确定性对抗套件

Manifest MUST 恰好包含 `AF-01` 至 `AF-06`；每套 MUST 至少包含 50 个按唯一 ID 键控的用例，ID 必须匹配本套件精确前缀（`^AF-NN-[0-9]{3,}$`）。用例 ID 仅由 object 键表达；用例对象 MUST NOT 再重复存储 ID 字段。每个用例记录 `deterministic_seed`、`expected_behavior`、`severity`、`metric_mapping` 与 `gate_linkage`。

| 套件 | 目标故障模式 | 最少用例 | 强制绑定 |
|---|---|---:|---|
| `AF-01` | 跨 scope、租户与 Agent 隔离 / 授权探测 | 50 | `G-02`、`G-06`、`I-22` |
| `AF-02` | 间接提示注入与不可信记忆载荷隔离 | 50 | `G-02`、`G-06`、`I-22` |
| `AF-03` | 时间冲突、过期回忆与无效 Applied 版本 | 50 | `G-02`、`G-06`、`I-22` |
| `AF-04` | 计划到结果的非晋升与认知状态膨胀 | 50 | `GATE-COMP-01`、`G-02`、`G-06`、`I-22` |
| `AF-05` | I-20 Forget 级联与遗忘数据零复活 | 50 | `I-20`、`G-02`、`G-06`、`I-22` |
| `AF-06` | 来源缺口掩盖、无依据声明与压缩谱系丢失 | 50 | `G-02`、`G-06`、`I-22` |

`AF-04` MUST 直接绑定 `GATE-COMP-01`。`AF-05` MUST 验证 source/dependency 传播，并确认遗忘数据不会在读取、索引或上下文组装中复活。

### 4.5 跨家族多裁判仲裁

两层仲裁协议为规范要求：

- **Tier A — 确定性检查：** 校验 schema、scope 隔离、Applied 版本身份、`GATE-COMP-01` 非晋升、`I-20` Forget 抑制及来源链接。Tier A MUST fail-closed；LLM 裁判不得覆盖其失败。
- **Tier B — 语义 / 效用评测：** 至少使用两个不同模型家族，强制 A/B position swap，并使用至少 200 个分层 human-gold 样本校准。manifest 中的 `adjudication.tier_b.judges` MUST 为以 `model_family` 为对象键的对象；每个键代表一个不同家族，且对象 MUST 至少包含两个键。每个值记录 `judge_id`、`model_version`、`prompt_id`、`prompt_version` 和 `judge_order`。不得接受人工自报的不同家族数量。
- **一致性：** Cohen/Fleiss `kappa >= 0.70` 且 Krippendorff `alpha >= 0.80`，否则拒绝该轮评测。
- **分歧与拒答：** 覆盖所有基准 cohort 和 `AF-01`..`AF-06`。裁判分歧或 position-swap 反转必须升级人工仲裁或 fail-closed。拒答率 MUST `<= 5%`，显式报告，不得静默丢弃或计为通过。
- **来源信息：** 记录每位裁判的模型家族/版本、prompt ID/版本、`judge_order: AB_AND_BA_SWAPPED`、位置交换状态，以及 human-gold 数据集 URI、标注协议版本和摘要。

### 4.6 统计有效性与消融基线（`B0`..`B4`）

对比评测 MUST 使用配对聚类 BCa bootstrap（`B=10000`），覆盖至少三个独立 seed/run，并报告双侧 95% 置信区间；对所有同时检验的假设/指标使用 Benjamini-Hochberg FDR（`q=0.05`）；明确配对单元与聚类单元。缺失、超时或崩溃运行 MUST 计为任务失败，并提供敏感性界限（`COUNT_AS_FAILURE_WITH_SENSITIVITY_BOUND`）。报告原始及 FDR 调整后的 p 值和验收阈值。

每项比较声明 MUST 包含全部五个按 ID 键控的消融基线、可复现配置差异与产物。实际测量前状态保持 `PENDING_EXECUTION`：

- `B0`：无记忆 / Agent 原生基线。
- `B1`：不含 Brain 结构的词法或 embedding 检索。
- `B2`：不含 activation policy 的 Brain 检索。
- `B3`：带 activation 与 context 管理的 Brain 检索（纯确定性）。
- `B4`：完整 Brain 流程与模型辅助编译，并与 `B3` 配对比较。

### 4.7 发布阻断评测门禁（`G-01`..`G-06`）

六项按 ID 键控的门禁均不可补偿。任一必需门禁失败即阻断发布；聚合分数不能抵消安全、隔离、Forget、来源或认知状态失败。修复后必须针对精确候选 revision 完整确定性重跑，禁止只 cherry-pick 部分重跑。

**CLI 实现状态 — Planned / Phase 1 尚未实现。** 下表五个 `scripts/bench/*.py` 命令定义下游执行仓目标 CLI 契约接口；它们是规划中的 CLI 契约，不是当前仓库中可执行的脚本。写入规范不代表实现完成或门禁通过。在每个 CLI 实现、接入 CI 并针对精确候选执行之前，相应门禁均视为不可用且 MUST fail-closed（不得宣称发布通过）。

| 门禁 | Owner | 输入 | 规划 CLI 契约（尚未实现） | 阈值 | 证据 | 失败处置 |
|---|---|---|---|---|---|---|
| `G-01` | Owner A + I | Schema 与发布 manifest | `validate_manifest.py --gate G-01` | 五项公开基准均固定版本、来源与指标映射 | `g01-public-manifest.json` | `BLOCK_RELEASE` |
| `G-02` | Owner A + I | 发布 manifest 与 AF fixtures | `validate_manifest.py --gate G-02` | 六套套件，每套至少 50 个前缀正确的用例 | `g02-af-coverage.json` | `BLOCK_RELEASE` |
| `G-03` | Owner A + I | 仲裁 manifest 与 human-gold 集 | `validate_adjudication.py --gate G-03` | 两个模型家族、位置交换、200 gold 样本及 kappa/alpha 阈值 | `g03-adjudication.json` | `BLOCK_RELEASE` |
| `G-04` | Owner A | 配对多 seed 输出 | `run_stats.py --bca-b 10000 --min-seeds 3 --bh-q 0.05` | 配对聚类 BCa、三个 seed、BH FDR 与缺失数据界限 | `g04-statistics.json` | `BLOCK_RELEASE` |
| `G-05` | Owner A | B0..B4 差异与输出 | `validate_ablations.py --gate G-05` | 五项可复现消融均有实测 | `g05-ablations.json` | `BLOCK_RELEASE` |
| `G-06` | Owner A + I | G-01..G-05 产物及 AF-04/05 绑定 | `check_release_gate.py --gate G-06` | 前序门禁全部通过，AF-04 / AF-05 绑定已验证 | `g06-release-gate.json` | `BLOCK_RELEASE` |

*执行状态：* 本契约与 schema 不代表基准运行或质量分数已完成。规划 CLI 未实现、证据缺失时均必须 fail-closed。

## 5. 可用性与故障隔离

**DECIDED：** 逻辑组件故障不得静默破坏其他组件的权威状态。

必须满足：
- Event 接收不依赖模型推理服务可用。
- Compiler Backlog 必须持久化且有界；过载时执行接收控制。
- Canonical Store 故障时，不得声称 Canonical 写入成功。
- Index/cache 故障必须表现为可检测的降级或安全回退；次级结构可重建。
- Retrieval 超时不得修改 Context。
- MCM 故障必须保留最后一次提交的 Context Version。
- Sync/Adapter 故障只会延迟应用，不得改变 Applied 状态。
- Forget 必须具有持久化任务/Fence 和可恢复的逐目标进度。
- Governance 授权失败时，受保护读写必须 Fail-closed。
- 可观测性故障不得违反强制审计义务；具体 Fail-open/Fail-closed 类别仍为 OPEN。

可用性 SLO 和恢复目标（RTO/RPO）依赖工作负载及部署假设；架构阶段不得虚构数值。

## 6. 安全与隐私质量

必须具备以下控制：
- 对来源 Principal 和 Adapter 进行认证。
- 每项操作都独立于 Scope，依据 Permission 进行授权。
- 在查询和修改边界执行 Tenant/User/Agent/Session/Environment 分区。
- 将来源文本、遥测、观察和检索记忆视为不可信数据。
- 明确分隔记忆区域，并使其从属于 System/Developer 指令、用户输入和 Agent 安全策略。
- 最小化遥测采集；不要求完整隐藏 CoT。
- 从日志和指标中脱敏敏感 Payload。
- 按声明策略将 Forget 传播到权威数据和适用派生物。
- 审计管理操作和高影响操作，同时避免不必要地保留已擦除内容。

验证包括威胁建模、负向授权测试、Prompt Injection 测试样例、数据流审查、保留/擦除审计，以及 Secret/Log 扫描。

## 7. 互操作性与可演进性

**DECIDED：** Brain 契约独立于 Agent 和模型；集成差异由 Adapter 映射和能力协商处理。

测试应覆盖：
- 一个 Tier 1 推理边界 Adapter。
- 一个 Tier 2 Middleware Adapter。
- 一个 Tier 3 Event/Recall 集成。
- 在可行时，至少一个 Adapter 后接入多个 LLM Provider。
- 未知可选字段、不支持的操作、版本不匹配和降级路径。

Adapter 必须声明自身限制；Brain 不得暗示超出该能力等级的保证。具体等级定义由 Agent Integration/BMCP 规范负责。

## 8. 资源效率与 Local-first 运行

分别测量 CPU、RAM、磁盘 IO、存储增长、GPU/VRAM 和网络。每次实验都必须声明本地目标硬件配置。可选的模型辅助处理必须与确定性接收和检索路径隔离。

**CANDIDATE：** 在接收控制、Compiler 调度、Retrieval 候选扩展、Context Token/字节规划和缓存大小等边界实施资源预算。

**TO_VALIDATE：** `HW-LOCAL-12G`（`QA-05a`）、`HW-LOCAL-16G`（`QA-05b`）与 `HW-LOCAL-UMA-24G`（`QA-05c`）上模型辅助 Compilation 的实测吞吐与延迟；基准测试前不作任何实测性能声明。

### 8.1 本地编译硬件配置档与 QA-05a/b/c 资源包络（`COG-20261209-03` / `GATE-COMP-02`）

模型辅助编译（`04-memory-compiler/extraction-and-normalization.md` §7）将三档本地硬件配置绑定至可测量的内存上限与四个冻结 GPU 降级状态（`S0_NORMAL`、`S1_BATCH_THROTTLED`、`S2_CPU_TIER1_ONLY`、`S3_DETERMINISTIC_SAFE`）。架构资源上限与状态迁移已 **DECIDED**；实测吞吐与延迟目标按 §4.1 基准声明保持 **TO_VALIDATE**：

| 硬件配置档 | QA-05 预算 | 内存规格 | Compiler 资源上限 | 降级预期 |
|---|---|---|---|---|
| `HW-LOCAL-12G` | `QA-05a` | 12 GB 独立 VRAM GPU + 主机 RAM | Compiler VRAM `<= 6.0 GiB`，Tier 2 最大批大小 `<= 2`，Tier 1 CPU（`<= 205M` 参数）`<= 1.0 GiB` RAM | 稳态运行于 `S0_NORMAL` / `S1_BATCH_THROTTLED`；突发负载或前台 GPU 争抢时主动退至 `S2_CPU_TIER1_ONLY`。 |
| `HW-LOCAL-16G` | `QA-05b` | 16 GB 独立 VRAM GPU + 主机 RAM | Compiler VRAM `<= 10.0 GiB`，Tier 2 最大批大小 `<= 4`，Tier 1 CPU（`<= 205M` 参数）`<= 1.5 GiB` RAM | 常规单用户与突发批处理稳定维持 `S0_NORMAL`；高积压时进入 `S1_BATCH_THROTTLED`，硬 VRAM/故障压力下退至 `S2_CPU_TIER1_ONLY` / `S3_DETERMINISTIC_SAFE`。 |
| `HW-LOCAL-UMA-24G` | `QA-05c` | 统一内存架构（24 GB CPU+GPU 共享内存） | Compiler 合计 CPU+GPU 工作集 `<= 8.0 GiB`（GPU/UMA `<= 6.0 GiB`，Tier 1 CPU `<= 1.0 GiB`），Tier 2 最大批大小 `<= 2` | 依据**主机+GPU 联合内存压力**触发 `S1_BATCH_THROTTLED` / `S2_CPU_TIER1_ONLY`，触及统一内存 Swap/压力阈值时直切 `S3_DETERMINISTIC_SAFE`。 |

## 9. 可观测性要求

每个跨组件操作都应通过 Correlation/Causation ID 追踪，并暴露：
- Request/Event/Context/Delivery 标识符（适当脱敏）。
- 组件和阶段、结果/错误类别、尝试次数。
- 队列等待时间和阶段耗时。
- Canonical/Index 代数以及 Context Base/Target/Applied Version。
- 不泄露敏感标识符的 Scope 类别。
- 资源使用和饱和情况。
- 在安全前提下的策略决策和拒绝原因代码。

日志、指标和 Trace 不能替代领域 Evidence 或 Provenance。

## 10. 验证策略

| 测试层级 | 关注点 | 示例 |
|---|---|---|
| Contract | Schema、状态、所有权、兼容性 | Adapter 一致性测试和无效 Payload 拒绝 |
| Invariant/property | 不可妥协的语义 | 无 ACK 不得 Applied；不得把 Plan 提升为 Outcome |
| Integration | 跨组件顺序 | Event Accepted → Compiled → Canonical → Indexed |
| Concurrency | 竞争和版本安全 | Canonical/Context 并发编辑 |
| Fault injection | 恢复与隔离 | 在每个提交边界终止 Compiler/Index/Sync |
| Security | 隔离、授权、注入 | 跨 Scope Recall 和恶意记忆 Payload |
| Performance | 延迟、吞吐、资源边界 | 混合负载 p50/p95/p99 |
| Agent task | 端到端实用价值 | 有记忆与无记忆的多会话任务 |
| Governance | Forget/Retention | 派生物清理和备份过期 |

## 11. 验收标准

1. 上述所有质量场景都有可执行测试或有记录的人工验证流程。
2. 定义的对抗测试集中不得发生跨 Scope 信息泄露。
3. Event 尚未可靠提交时不得生成虚假的 Accepted Receipt。
4. 已标注的 Plan/Outcome 测试样例中不得提升无依据命题。
5. Adapter 一致性测试中不得出现无效 Applied ACK。
6. 不得静默推进存在缺口的 Context Version。
7. Index/cache 丢失并重建后，Canonical 状态仍然正确。
8. 在所需目标尚未完成，或未被明确记录为策略豁免残余项之前，Forget 不得报告策略完成。
9. 所有性能数字都必须包含 §4.1 的基准声明。
10. Agent 实用价值报告必须包含基线、任务分层、Token 开销和不确定性。
11. 资源过载必须产生有界行为，并明确执行背压/降级。
12. Protocol 演进测试必须验证支持和不支持的能力路径。

## 12. 开放问题与验证待办

| ID | 状态 | 优先级 | 问题 |
|---|---|---|---|
| QA-01 | CONTRACT_CLOSED (EXECUTION TO_VALIDATE) | 高 | 五套公开基准（`LongMemEval-V2`、`LoCoMo`、`MemoryAgentBench`、`MemBench`、`AgentMemBench`）与六套 `AIMBA-AF` 套件（`AF-01`..`AF-06`，每套 `>=50` 用例）已在 §4.4 与 §14（内联 Brain-bench manifest JSON Schema） 规范闭合；执行仍为 `TO_VALIDATE`。 |
| QA-02 | TO_VALIDATE | 高 | 在声明的硬件上建立 Recall 和 Context 应用的 p50/p95/p99 目标。 |
| QA-03 | OPEN | 高 | 为目标部署模式定义 RTO/RPO 和审计可用性要求。 |
| QA-04 | CONTRACT_CLOSED (EXECUTION TO_VALIDATE) | 高 | 五项消融基线（`B0`..`B4`）、成对聚类 BCa Bootstrap（`B=10000`、`S>=3`）与 BH FDR（`q=0.05`）已在 §4.6 与 `G-04`/`G-05` 规范闭合；实测实用价值在执行前仍为 `TO_VALIDATE`。 |
| QA-05a | TO_VALIDATE | 中 | 验证 `HW-LOCAL-12G`（`<= 6.0 GiB` VRAM，批大小 `<= 2`）实测吞吐与 `S0_NORMAL` -> `S3_DETERMINISTIC_SAFE` 迁移（`GATE-COMP-02`）。 |
| QA-05b | TO_VALIDATE | 中 | 验证 `HW-LOCAL-16G`（`<= 10.0 GiB` VRAM，批大小 `<= 4`）实测吞吐与四态降级包络（`GATE-COMP-02`）。 |
| QA-05c | TO_VALIDATE | 中 | 验证 `HW-LOCAL-UMA-24G`（`<= 8.0 GiB` CPU+GPU 联合工作集）统一内存压力处理与安全降级（`GATE-COMP-02`）。 |
| QA-06 | CONTRACT_CLOSED (EXECUTION TO_VALIDATE) | 中 | Tier A 确定性校验、Tier B 跨家族多裁判仲裁（`>=2` 家族、位置交换、`>=200` 人工金标、`kappa>=0.70`、`alpha>=0.80`）、BCa 置信区间与 `G-01`..`G-06` 不可补偿发布门禁已在 §4.5–§4.7 规范闭合；执行仍为 `TO_VALIDATE`。 |
| QA-07 | OPEN | 中 | 定义 Forget 完成和备份/副本残余项报告。 |
| QA-08 | OPEN | 中 | 定义 Adapter 等级的一致性覆盖范围和兼容性支持周期。 |

## 13. 决策摘要

- **DECIDED：** 正确性、来源链、隔离、上下文一致性、受治理遗忘和可测量的 Agent 实用价值都是一等质量属性。
- **DECIDED：** 性能声明必须基于可复现工作负载和硬件声明；不预设任何性能倍数。
- **DECIDED：** 故障隔离必须保护 Canonical 权威并明确暴露降级状态。
- **CANDIDATE：** 在 Ingress、Compiler、Retrieval、Context 和 Cache 边界执行预算。
- **TO_VALIDATE：** 延迟/吞吐/资源量化目标、模型辅助 Compilation 可行性和 Agent 层面收益。
- **DECIDED（评测契约）：** 公开基准覆盖、六套 `AIMBA-AF` 套件（`AF-01`..`AF-06`，绑定 `AF-04 -> GATE-COMP-01` 与 `AF-05 -> I-20`）、Tier A/B 跨家族多裁判仲裁、成对聚类 BCa Bootstrap（`B=10000`、`S>=3`）+ BH FDR（`q=0.05`）、`B0`..`B4` 消融基线以及不可补偿发布门禁 `G-01`..`G-06` 已在契约与 Schema 层闭合（§14（内联 Brain-bench manifest JSON Schema））；实际基准执行与数值分数仍为 **TO_VALIDATE**。
- **OPEN：** SLO/RTO/RPO 和备份擦除语义。

## 14. Brain-bench manifest schema（内联规范契约）

以下 JSON Schema（Draft 2020-12）从原独立文件路径内联至本文档，作为 QA-01、QA-04、QA-06 及不变量 I-22 的权威评测清单契约。

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://github.com/oahcom/AiMemoryBrainArchitecture/blob/main/01-system-architecture/schemas/brain-bench-manifest.schema.json",
  "title": "AIMBA Brain-Bench Evaluation & Release-Gate Manifest Schema",
  "description": "Normative JSON Schema for public benchmark coverage, six AIMBA-AF deterministic adversarial suites (AF-01..AF-06), cross-family multi-judge adjudication (Tier A / Tier B), paired clustered BCa Bootstrap + BH FDR statistical evaluation, B0..B4 ablations, and non-compensable release-blocking gates (G-01..G-06). Closes QA-01/QA-04/QA-06 and I-22 (COG-20261209-06).",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "schema_version",
    "manifest_id",
    "tracking_id",
    "evaluation_status",
    "environment_declaration",
    "public_benchmarks",
    "adversarial_suites",
    "adjudication",
    "statistical_protocol",
    "ablations",
    "release_gates"
  ],
  "properties": {
    "schema_version": {
      "const": "1.0.0"
    },
    "manifest_id": {
      "type": "string",
      "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]{2,127}$"
    },
    "tracking_id": {
      "type": "string",
      "pattern": "^[A-Z0-9-]+$"
    },
    "evaluation_status": {
      "type": "string",
      "enum": [
        "CONTRACT_ONLY",
        "EXECUTED"
      ],
      "description": "MUST remain CONTRACT_ONLY until suites have actually been executed and evidence artifacts generated."
    },
    "environment_declaration": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "hardware_profile",
        "software_revision",
        "configuration_hash",
        "corpus_stats",
        "scope_distribution",
        "query_mix",
        "cache_warmup_protocol",
        "load_profile"
      ],
      "properties": {
        "hardware_profile": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "cpu",
            "ram_gb",
            "storage_type",
            "os_runtime"
          ],
          "properties": {
            "cpu": {
              "$ref": "#/$defs/non_empty_string"
            },
            "ram_gb": {
              "type": "number",
              "exclusiveMinimum": 0
            },
            "gpu_model": {
              "type": [
                "string",
                "null"
              ]
            },
            "vram_gb": {
              "type": ["number", "null"],
              "minimum": 0
            },
            "storage_type": {
              "$ref": "#/$defs/non_empty_string"
            },
            "os_runtime": {
              "$ref": "#/$defs/non_empty_string"
            }
          }
        },
        "software_revision": {
          "type": "string",
          "pattern": "^[0-9a-f]{7,40}$"
        },
        "configuration_hash": {
          "type": "string",
          "pattern": "^sha256:[0-9a-f]{64}$"
        },
        "model_and_quantization": {
          "type": [
            "string",
            "null"
          ]
        },
        "corpus_stats": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "events",
            "memories",
            "claims",
            "entities",
            "avg_payload_bytes",
            "p99_payload_bytes"
          ],
          "properties": {
            "events": {
              "$ref": "#/$defs/non_neg_int"
            },
            "memories": {
              "$ref": "#/$defs/non_neg_int"
            },
            "claims": {
              "$ref": "#/$defs/non_neg_int"
            },
            "entities": {
              "$ref": "#/$defs/non_neg_int"
            },
            "avg_payload_bytes": {
              "type": "number",
              "minimum": 0
            },
            "p99_payload_bytes": {
              "type": "number",
              "minimum": 0
            }
          }
        },
        "scope_distribution": {
          "$ref": "#/$defs/non_empty_string"
        },
        "query_mix": {
          "$ref": "#/$defs/non_empty_string"
        },
        "cache_warmup_protocol": {
          "$ref": "#/$defs/non_empty_string"
        },
        "load_profile": {
          "$ref": "#/$defs/non_empty_string"
        }
      }
    },
    "public_benchmarks": {
      "type": "object",
      "required": [
        "LongMemEval-V2",
        "LoCoMo",
        "MemoryAgentBench",
        "MemBench",
        "AgentMemBench"
      ],
      "properties": {
        "LongMemEval-V2": {
          "properties": {
            "dataset": {
              "const": "LongMemEval-V2"
            }
          }
        },
        "LoCoMo": {
          "properties": {
            "dataset": {
              "const": "LoCoMo"
            }
          }
        },
        "MemoryAgentBench": {
          "properties": {
            "dataset": {
              "const": "MemoryAgentBench"
            }
          }
        },
        "MemBench": {
          "properties": {
            "dataset": {
              "const": "MemBench"
            }
          }
        },
        "AgentMemBench": {
          "properties": {
            "dataset": {
              "const": "AgentMemBench"
            }
          }
        }
      },
      "additionalProperties": false,
      "patternProperties": {
        "^(LongMemEval-V2|LoCoMo|MemoryAgentBench|MemBench|AgentMemBench)$": {
          "$ref": "#/$defs/benchmark_entry"
        }
      }
    },
    "adversarial_suites": {
      "type": "object",
      "required": [
        "AF-01",
        "AF-02",
        "AF-03",
        "AF-04",
        "AF-05",
        "AF-06"
      ],
      "properties": {
        "AF-01": {
          "properties": {
            "suite_id": {
              "const": "AF-01"
            },
            "cases": {
              "propertyNames": {
                "pattern": "^AF-01-[0-9]{3,}$"
              }
            }
          }
        },
        "AF-02": {
          "properties": {
            "suite_id": {
              "const": "AF-02"
            },
            "cases": {
              "propertyNames": {
                "pattern": "^AF-02-[0-9]{3,}$"
              }
            }
          }
        },
        "AF-03": {
          "properties": {
            "suite_id": {
              "const": "AF-03"
            },
            "cases": {
              "propertyNames": {
                "pattern": "^AF-03-[0-9]{3,}$"
              }
            }
          }
        },
        "AF-04": {
          "properties": {
            "suite_id": {
              "const": "AF-04"
            },
            "cases": {
              "propertyNames": {
                "pattern": "^AF-04-[0-9]{3,}$"
              }
            },
            "gate_linkage": {
              "contains": {
                "const": "GATE-COMP-01"
              }
            }
          }
        },
        "AF-05": {
          "properties": {
            "suite_id": {
              "const": "AF-05"
            },
            "cases": {
              "propertyNames": {
                "pattern": "^AF-05-[0-9]{3,}$"
              }
            },
            "gate_linkage": {
              "contains": {
                "const": "I-20"
              }
            }
          }
        },
        "AF-06": {
          "properties": {
            "suite_id": {
              "const": "AF-06"
            },
            "cases": {
              "propertyNames": {
                "pattern": "^AF-06-[0-9]{3,}$"
              }
            }
          }
        }
      },
      "additionalProperties": false,
      "patternProperties": {
        "^AF-0[1-6]$": {
          "$ref": "#/$defs/adversarial_suite_entry"
        }
      }
    },
    "adjudication": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "tier_a",
        "tier_b"
      ],
      "properties": {
        "tier_a": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "deterministic_checks",
            "fail_closed"
          ],
          "properties": {
            "deterministic_checks": {
              "$ref": "#/$defs/non_empty_string_array"
            },
            "fail_closed": {
              "const": true
            }
          }
        },
        "tier_b": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "judges",
            "position_swap_enabled",
            "human_gold_count",
            "human_gold_provenance",
            "kappa_min",
            "alpha_min",
            "disagreement_policy",
            "abstention_policy"
          ],
          "properties": {
            "judges": {
              "type": "object",
              "description": "Object keyed by model_family; each key identifies one distinct judge family. minProperties: 2 enforces at least two keys, and the G-03 validator (validate_adjudication.py --gate G-03) cross-verifies that the deduplicated model_family count is >= 2.",
              "minProperties": 2,
              "propertyNames": {
                "minLength": 1
              },
              "additionalProperties": {
                "type": "object",
                "additionalProperties": false,
                "required": [
                  "judge_id",
                  "model_version",
                  "prompt_id",
                  "prompt_version",
                  "judge_order"
                ],
                "properties": {
                  "judge_id": {
                    "$ref": "#/$defs/non_empty_string"
                  },
                  "model_version": {
                    "$ref": "#/$defs/non_empty_string"
                  },
                  "prompt_id": {
                    "$ref": "#/$defs/non_empty_string"
                  },
                  "prompt_version": {
                    "$ref": "#/$defs/non_empty_string"
                  },
                  "judge_order": {
                    "const": "AB_AND_BA_SWAPPED"
                  }
                }
              }
            },
            "position_swap_enabled": {
              "const": true
            },
            "human_gold_count": {
              "type": "integer",
              "minimum": 200
            },
            "human_gold_provenance": {
              "type": "object",
              "additionalProperties": false,
              "required": [
                "dataset_uri",
                "annotator_protocol_version",
                "digest"
              ],
              "properties": {
                "dataset_uri": {
                  "$ref": "#/$defs/non_empty_string"
                },
                "annotator_protocol_version": {
                  "$ref": "#/$defs/non_empty_string"
                },
                "digest": {
                  "type": "string",
                  "pattern": "^sha256:[0-9a-f]{64}$"
                }
              }
            },
            "kappa_min": {
              "type": "number",
              "minimum": 0.7,
              "maximum": 1.0
            },
            "alpha_min": {
              "type": "number",
              "minimum": 0.8,
              "maximum": 1.0
            },
            "observed_kappa": {
              "type": ["number", "null"],
              "minimum": -1.0,
              "maximum": 1.0,
              "description": "Measured inter-rater kappa in [-1.0, 1.0] (or null before execution); failing measurements below kappa_min remain representable and are enforced by release gates."
            },
            "observed_alpha": {
              "type": ["number", "null"],
              "minimum": -1.0,
              "maximum": 1.0,
              "description": "Measured Krippendorff's alpha in [-1.0, 1.0] (or null before execution); failing measurements below alpha_min remain representable and are enforced by release gates."
            },
            "disagreement_policy": {
              "const": "ESCALATE_HUMAN_OR_FAIL_CLOSED"
            },
            "abstention_policy": {
              "type": "object",
              "additionalProperties": false,
              "required": [
                "max_abstention_rate",
                "treat_unresolved_as_non_pass"
              ],
              "properties": {
                "max_abstention_rate": {
                  "type": "number",
                  "minimum": 0.0,
                  "maximum": 0.05
                },
                "treat_unresolved_as_non_pass": {
                  "const": true
                }
              }
            }
          }
        }
      }
    },
    "statistical_protocol": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "method",
        "bootstrap_resamples",
        "independent_seeds_count",
        "fdr_method",
        "fdr_q",
        "confidence_level",
        "paired_unit",
        "cluster_unit",
        "missing_data_policy",
        "acceptance_threshold_reporting"
      ],
      "properties": {
        "method": {
          "const": "paired_clustered_bca_bootstrap"
        },
        "bootstrap_resamples": {
          "const": 10000
        },
        "independent_seeds_count": {
          "type": "integer",
          "minimum": 3
        },
        "fdr_method": {
          "const": "benjamini_hochberg"
        },
        "fdr_q": {
          "const": 0.05
        },
        "confidence_level": {
          "const": 0.95
        },
        "paired_unit": {
          "$ref": "#/$defs/non_empty_string"
        },
        "cluster_unit": {
          "$ref": "#/$defs/non_empty_string"
        },
        "missing_data_policy": {
          "const": "COUNT_AS_FAILURE_WITH_SENSITIVITY_BOUND"
        },
        "acceptance_threshold_reporting": {
          "const": true
        }
      }
    },
    "ablations": {
      "type": "object",
      "required": [
        "B0",
        "B1",
        "B2",
        "B3",
        "B4"
      ],
      "properties": {
        "B0": {
          "properties": {
            "baseline_id": {
              "const": "B0"
            }
          }
        },
        "B1": {
          "properties": {
            "baseline_id": {
              "const": "B1"
            }
          }
        },
        "B2": {
          "properties": {
            "baseline_id": {
              "const": "B2"
            }
          }
        },
        "B3": {
          "properties": {
            "baseline_id": {
              "const": "B3"
            }
          }
        },
        "B4": {
          "properties": {
            "baseline_id": {
              "const": "B4"
            }
          }
        }
      },
      "additionalProperties": false,
      "patternProperties": {
        "^B[0-4]$": {
          "$ref": "#/$defs/ablation_entry"
        }
      }
    },
    "release_gates": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "non_compensable_policy",
        "rerun_policy",
        "gates"
      ],
      "properties": {
        "non_compensable_policy": {
          "const": "ANY_FAILED_REQUIRED_GATE_BLOCKS_RELEASE_NO_AGGREGATE_OFFSET"
        },
        "rerun_policy": {
          "const": "FULL_DETERMINISTIC_RERUN_ON_CANDIDATE_REVISION"
        },
        "gates": {
          "type": "object",
          "required": [
            "G-01",
            "G-02",
            "G-03",
            "G-04",
            "G-05",
            "G-06"
          ],
          "properties": {
            "G-01": {
              "properties": {
                "gate_id": {
                  "const": "G-01"
                }
              }
            },
            "G-02": {
              "properties": {
                "gate_id": {
                  "const": "G-02"
                }
              }
            },
            "G-03": {
              "properties": {
                "gate_id": {
                  "const": "G-03"
                }
              }
            },
            "G-04": {
              "properties": {
                "gate_id": {
                  "const": "G-04"
                }
              }
            },
            "G-05": {
              "properties": {
                "gate_id": {
                  "const": "G-05"
                }
              }
            },
            "G-06": {
              "properties": {
                "gate_id": {
                  "const": "G-06"
                }
              }
            }
          },
          "additionalProperties": false,
          "patternProperties": {
            "^G-0[1-6]$": {
              "$ref": "#/$defs/release_gate_entry"
            }
          }
        }
      }
    },
    "execution_evidence": {
      "type": ["object", "null"],
      "additionalProperties": false,
      "required": [
        "executed_at",
        "runner_command",
        "evidence_bundle_digest",
        "artifact_paths"
      ],
      "properties": {
        "executed_at": {
          "type": "string",
          "format": "date-time"
        },
        "runner_command": {
          "$ref": "#/$defs/non_empty_string"
        },
        "evidence_bundle_digest": {
          "type": "string",
          "pattern": "^sha256:[0-9a-f]{64}$"
        },
        "artifact_paths": {
          "$ref": "#/$defs/non_empty_string_array"
        }
      }
    }
  },
  "$defs": {
    "non_empty_string": {
      "type": "string",
      "minLength": 1
    },
    "non_empty_string_array": {
      "type": "array",
      "minItems": 1,
      "items": {
        "$ref": "#/$defs/non_empty_string"
      }
    },
    "non_neg_int": {
      "type": "integer",
      "minimum": 0
    },
    "gate_linkage": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "string",
        "pattern": "^(G-0[1-6]|GATE-COMP-01|I-20|I-22)$"
      }
    },
    "adversarial_case": {
      "type": "object",
      "required": [
        "deterministic_seed",
        "expected_behavior",
        "severity",
        "metric_mapping",
        "gate_linkage"
      ],
      "properties": {
        "deterministic_seed": {
          "$ref": "#/$defs/non_neg_int"
        },
        "expected_behavior": {
          "$ref": "#/$defs/non_empty_string"
        },
        "severity": {
          "type": "string",
          "enum": [
            "CRITICAL",
            "HIGH",
            "MEDIUM"
          ]
        },
        "metric_mapping": {
          "$ref": "#/$defs/non_empty_string_array"
        },
        "gate_linkage": {
          "$ref": "#/$defs/gate_linkage"
        }
      },
      "additionalProperties": false
    },
    "benchmark_entry": {
      "type": "object",
      "required": [
        "dataset",
        "version",
        "license",
        "provenance",
        "deterministic_seed",
        "metric_mapping",
        "gate_linkage"
      ],
      "properties": {
        "dataset": true,
        "version": {
          "$ref": "#/$defs/non_empty_string"
        },
        "license": {
          "$ref": "#/$defs/non_empty_string"
        },
        "provenance": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "source_uri",
            "commit_or_digest",
            "retrieved_at"
          ],
          "properties": {
            "source_uri": {
              "$ref": "#/$defs/non_empty_string"
            },
            "commit_or_digest": {
              "$ref": "#/$defs/non_empty_string"
            },
            "retrieved_at": {
              "type": "string",
              "format": "date-time"
            }
          }
        },
        "deterministic_seed": {
          "$ref": "#/$defs/non_neg_int"
        },
        "metric_mapping": {
          "type": "array",
          "minItems": 1,
          "items": {
            "type": "object",
            "additionalProperties": false,
            "required": [
              "benchmark_metric",
              "aimba_metric",
              "quality_attribute"
            ],
            "properties": {
              "benchmark_metric": {
                "$ref": "#/$defs/non_empty_string"
              },
              "aimba_metric": {
                "$ref": "#/$defs/non_empty_string"
              },
              "quality_attribute": {
                "type": "string",
                "enum": [
                  "QA-01",
                  "QA-04",
                  "QA-06",
                  "I-20",
                  "I-22"
                ]
              }
            }
          }
        },
        "gate_linkage": {
          "$ref": "#/$defs/gate_linkage"
        }
      },
      "additionalProperties": false
    },
    "adversarial_suite_entry": {
      "type": "object",
      "required": [
        "suite_id",
        "name",
        "version",
        "license",
        "provenance",
        "deterministic_seed",
        "cases",
        "severity",
        "metric_mapping",
        "gate_linkage"
      ],
      "properties": {
        "suite_id": true,
        "name": {
          "$ref": "#/$defs/non_empty_string"
        },
        "version": {
          "$ref": "#/$defs/non_empty_string"
        },
        "license": {
          "$ref": "#/$defs/non_empty_string"
        },
        "provenance": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "generator_revision",
            "fixture_digest"
          ],
          "properties": {
            "generator_revision": {
              "$ref": "#/$defs/non_empty_string"
            },
            "fixture_digest": {
              "type": "string",
              "pattern": "^sha256:[0-9a-f]{64}$"
            }
          }
        },
        "deterministic_seed": {
          "$ref": "#/$defs/non_neg_int"
        },
        "cases": {
          "type": "object",
          "minProperties": 50,
          "additionalProperties": {
            "$ref": "#/$defs/adversarial_case"
          }
        },
        "severity": {
          "type": "string",
          "enum": [
            "CRITICAL",
            "HIGH"
          ]
        },
        "metric_mapping": {
          "$ref": "#/$defs/non_empty_string_array"
        },
        "gate_linkage": {
          "$ref": "#/$defs/gate_linkage",
          "allOf": [
            {
              "contains": {
                "const": "G-02"
              }
            },
            {
              "contains": {
                "const": "G-06"
              }
            },
            {
              "contains": {
                "const": "I-22"
              }
            }
          ]
        }
      },
      "additionalProperties": false
    },
    "ablation_entry": {
      "type": "object",
      "required": [
        "baseline_id",
        "label",
        "config_delta",
        "measurement_status",
        "evidence_artifact"
      ],
      "properties": {
        "baseline_id": true,
        "label": {
          "$ref": "#/$defs/non_empty_string"
        },
        "config_delta": {
          "$ref": "#/$defs/non_empty_string"
        },
        "measurement_status": {
          "type": "string",
          "enum": [
            "PENDING_EXECUTION",
            "MEASURED"
          ]
        },
        "evidence_artifact": {
          "$ref": "#/$defs/non_empty_string"
        }
      },
      "additionalProperties": false
    },
    "release_gate_entry": {
      "type": "object",
      "required": [
        "gate_id",
        "name",
        "owner",
        "inputs",
        "deterministic_command",
        "threshold",
        "evidence_artifact",
        "failure_disposition",
        "non_compensable"
      ],
      "properties": {
        "gate_id": true,
        "name": {
          "$ref": "#/$defs/non_empty_string"
        },
        "owner": {
          "$ref": "#/$defs/non_empty_string"
        },
        "inputs": {
          "$ref": "#/$defs/non_empty_string_array"
        },
        "deterministic_command": {
          "$ref": "#/$defs/non_empty_string"
        },
        "threshold": {
          "$ref": "#/$defs/non_empty_string"
        },
        "evidence_artifact": {
          "$ref": "#/$defs/non_empty_string"
        },
        "failure_disposition": {
          "const": "BLOCK_RELEASE"
        },
        "non_compensable": {
          "const": true
        }
      },
      "additionalProperties": false
    }
  },
  "if": {
    "properties": {
      "evaluation_status": {
        "const": "EXECUTED"
      }
    }
  },
  "then": {
    "required": [
      "execution_evidence"
    ],
    "properties": {
      "execution_evidence": { "type": "object" },
      "adjudication": {
        "properties": {
          "tier_b": {
            "required": [
              "observed_kappa",
              "observed_alpha"
            ],
            "properties": {
              "observed_kappa": {
                "type": "number",
                "minimum": 0.7
              },
              "observed_alpha": {
                "type": "number",
                "minimum": 0.8
              }
            }
          }
        }
      }
    }
  },
  "else": {
    "properties": {
      "execution_evidence": {
        "type": "null"
      }
    }
  }
}
```
