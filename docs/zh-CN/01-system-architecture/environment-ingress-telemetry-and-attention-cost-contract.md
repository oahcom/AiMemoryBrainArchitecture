---
document_metadata:
  domain: architecture
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - 'Issue #3395 (CM14-06)；基线修订 release/2026-12-11 @ 88ec0983d2d39b085fe346dda07566c610d26a84；候选零碰撞契约，不声明已获规范批准'
    evidence_verification:
      verification_status: Unverified
      last_verification_note: 对齐 release/2026-12-11 的纯架构候选契约；Owner 批准与 crate 实现核验尚待完成。
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: environment-ingress-telemetry-and-attention-cost-contract
    canonical_scope_id: architecture/environment-ingress-telemetry-and-attention-cost-contract
    canonical_scope_keywords:
      - sb-05
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: 01-system-architecture/environment-ingress-telemetry-and-attention-cost-contract.md
---
# 环境只读事件接入、有界遥测背压与注意力成本账本契约（`CM14-06`）
- 源规范：[01-system-architecture/environment-ingress-telemetry-and-attention-cost-contract.md](../../../01-system-architecture/environment-ingress-telemetry-and-attention-cost-contract.md)
- 源版本：2c8d6ba96bde89387b89bbd611687de835308d5a
> **追踪 Issue：** `#3395`（`CM14-06`，收口 `SB-05`、`SB-03` 与 `ATTENTION-COST-001` AC8） > **基线修订：** `release/2026-12-11` @ `88ec0983d2d39b085fe346dda07566c610d26a84` > **不变量锚点：** `I-12`、`I-22`、`I-23`、`I-24`（严格保留 24 条冻结不变量；不新增任何不变量）
## 1. 目的、Owner 边界与零碰撞后置说明
本规范收口与 BMCP 解耦的 `SB-05` 只读环境事件接入配置、`SB-03` Push-First + 有界拉取遥测背压契约，以及 `ATTENTION-COST-001` AC8 的 `ContextSwitchCostLedger` 账本 Schema。
- **Owner A（System Architecture）：** 主责 `SB-03`/`SB-05`/`SB-06` 系统边界与 AC8 成本账本 Schema。 ; **Owner I（Security Governance）：** 强制执行外部污点标记与零指令权威（`I-12`）。
- **Owner H（BMCP Protocol）：** 负责与 BMCP 双向控制面的显式协议隔离。 ; **Owner C（Agent Integration）：** 在白名单投影范围内提供 Agent 侧有界遥测采集（`C-DEC-006`）。
- **零碰撞后置说明：** `01-system-architecture/system-boundaries.md`（及其 `docs/en/` 与 `docs/zh-CN/` 镜像）的最小非规范交叉引用已随本 PR 落盘；仅 `01-system-architecture/ATTENTION-COST-001.en.md` 与 `01-system-architecture/ATTENTION-COST-001.zh-CN.md` 因受 `approved-without-provenance.txt` 保护而延后处理；本 PR 绝不触碰 `system-overview.md`、`system-architecture-specification.md`、`system-quality-attributes.md`、`TYPE_OWNERSHIP.md`、`decision-register.md`、`architecture-invariants.md`、`README.md` 及 `crates/**`。
## 2. `EnvironmentEventIngressProfile`（`SB-05`、`SB-06`、`I-12`）
环境适配器必须（MUST）仅通过与 BMCP 双向控制面显式解耦的 CloudEvents 1.0.2 只读子集信封接入外部观测：
- **严格信封白名单：** 每个接入信封必须（MUST）仅包含 CloudEvents 1.0.2 必需属性（`specversion = "1.0"`、`id`、`source`、`type`、`time`、`datacontenttype`、`data`）及下方三条强制 AMBA 边界属性；任何未识别的控制面、RPC 或执行扩展属性必须（MUST）失败关闭拒绝。 ; **禁止执行通道（`SB-06`）：** 每个接入配置必须（MUST）静态声明 `actuation_capability = FORBIDDEN`；严禁（MUST NOT）通过该通道建立 Brain 至 Environment 的直接执行链路。
- **强制污点与零权威（`I-12`）：** 所有接入载荷必须（MUST）携带 `taint_source = EXTERNAL_ENVIRONMENT` 与 `authority_level = ZERO_INSTRUCTION_AUTHORITY`。外部观测绝不（MUST NOT）在未经 Owner I 策略校验前晋升为可执行指令。
## 3. `SB-03` AC8 背压与注意力成本健康摘要子配置（服从 `CM19-06` SSOT，Issue `#4246`）
按 Issue `#4246` 仲裁，`01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md`（`CM19-06` §3.1，19 字段 `allowed_pull_fields[]` + 5 字段 `forbidden_introspection_fields[]` + 3 用途 `pull_purpose`）为 `SB-03` Adapter/Environment `bounded_pull_and_heartbeat` 通道的**唯一规范 SSOT**。本节定义一个**独立隔离的内部 AC8 背压与注意力成本健康摘要端点（`ac8_health_summary_pull`）**，专用于背压/AC8 账本健康探测：严禁路由至 `CM19-06` §3.1 的 `bounded_pull_and_heartbeat` 通道（该通道会对下列 7 字段以 `ERR_CM19_06_INTROSPECTION_FORBIDDEN` 失败封闭），且本端点同样 MUST 强制执行 `CM19-06` 的 5 字段 `forbidden_introspection_fields[]` 黑名单：
- **速率与窗口上限：** 拉取查询严禁（MUST NOT）超过每主体/会话 `max_pull_rate = 1 / 10s`，且必须（MUST）强制执行固定时间窗口上限（`max_pull_window_s = 60s [TO_VALIDATE]`）。 ; **7 字段白名单投影：** 拉取响应必须（MUST）仅返回固定的 7 字段白名单投影（`session_id`、`sequence_high_water`、`backpressure_level`、`dropped_sampling_count`、`audit_queue_depth`、`ac8_ledger_seq`、`window_end_ns`）。任意即席查询或内部记忆拓扑内省必须（MUST）被拒绝。
- **四级背压降级阶梯（`L0..L3`）：** 过载时遥测按非审计队列利用率（`L0 < 60%`、`L1 60%..79%`、`L2 80%..94%`、`L3 >= 95%` `[TO_VALIDATE]`）单调降级：`L0`（正常）→ `L1`（降采样调试追踪）→ `L2`（丢弃非关键诊断采样）→ `L3`（紧急卸载全部非审计采样）。审计事件与 AC8 `ContextSwitchCostLedger` 事件在 `L0..L3` 任意级别均严禁（MUST NOT）被静默丢弃。
## 4. `ATTENTION-COST-001` AC8 `ContextSwitchCostLedger`（`I-22`）
为满足可复现 AC8 度量（`I-22`）并与 `01-system-architecture/ATTENTION-COST-001.en.md` §2.1–§2.5 保持完整无损兼容，每条原始活动与裁决事件必须（MUST）以保留溯源信息的规范元组 `(sequence, event_id, actor_id, work_item_id, issue_id, event_type, timestamp_ns, artifact_path, acceptance_criterion, decision_id, decision, prior_decision_id, round_index, source_ref)` 写入 `ContextSwitchCostLedger`（其中 `event_type` 保留 §2.1 定义的原始活动类型 `read`、`write`、`decision` 或其他已声明活动类型，而非与派生代价类别混淆；`artifact_path` 承载仓库相对文档路径；`issue_id`、`acceptance_criterion`、`decision_id` 与 `decision` 在 `event_type = decision` 记录中为必填、在非裁决记录中可为空；`prior_decision_id` 在 `round_index = 0` 的首次裁决中为 `NULL`，在每条 `round_index >= 1` 的后续裁决中为必填）：
- **事件标识与确定性分项计数（`ATTENTION-COST-001` §2.1–§2.5）：** 每条账本记录必须（MUST）携带稳定的 `event_id`、原始 `event_type`（`read`、`write`、`decision` 或已声明活动类型）与可审计的 `source_ref`（提交、PR、评论或回执引用）。评估器必须（MUST）从有序原始账本中确定性派生三类成本（`WORK_ITEM_SWITCH`、`DOC_REREAD`、`ADJUDICATION_ROUND`），并必须（MUST）始终按主体、工作项与来源引用分组，依以下精确规则输出独立的整数计数 `(N_switch, N_reread, N_adjudication)`： ; `N_switch`（§2.2）：按 `actor_id` 对合格活动记录分区并按 `sequence` 排序，统计相邻两条有序记录均存在 `work_item_id` 且 `current.work_item_id != previous.work_item_id` 的切换次数；单条记录、同一工作项内重复活动或缺失工作项标识严禁（MUST NOT）计入 `N_switch`。
- `N_reread`（§2.3）：按 `actor_id` 对显式 `event_type = read` 记录分区并按 `sequence` 排序，从首次 `read` 记录起填充该主体的已读 `artifact_path` 集合，并统计每次目标 `artifact_path` 已存在于该集合中的后续 `read`；无显式 `read` 记录的文件存在或检索命中严禁（MUST NOT）计入 `N_reread`。 ; `N_adjudication`（§2.4）：按 `(issue_id, acceptance_criterion)` 对 `event_type = decision` 记录分组（保留 `work_item_id` 用于归因）并按 `sequence` 排序，严格以不可变 `decision_id` 识别不同的可归因裁决（`decision` 记录该 `decision_id` 的处置值而非身份；同一既有 `decision_id` 下的冲突 `decision` 变更必须（MUST）失败关闭拒绝且严禁（MUST NOT）计入 `N_adjudication`）。每个非空 `(issue_id, acceptance_criterion)` 分组必须（MUST）构成仅含唯一初始裁决（`round_index = 0` 且 `prior_decision_id = NULL`）的单条严格线性链，且每条后续不同裁决必须（MUST）通过 `prior_decision_id` 引用紧邻前驱裁决并满足 `round_index = prior.round_index + 1`（禁止重复根节点、分叉、跳号或重复 `round_index`）。按 `N_adjudication = max(0, distinct_decision_ids - 1)` 计算，使首次裁决作为起点（`0` 次附加轮次）；不产生新 `decision_id` 的评论或措辞修改严禁（MUST NOT）计入 `N_adjudication`。
- **显式权重策略与完整窗口 `C_total`（`I-22`）：** 综合成本 `C_total`（以无量纲注意力成本单位 `ACU` 计量）必须（MUST）仅在完整遥测窗口且声明了显式版本化 `weight_policy_id` 时，按确定性公式 `C_total = w_switch * N_switch + w_reread * N_reread + w_adjudication * N_adjudication` 计算。候选基线策略 `AC8-WEIGHT-V1 [TO_VALIDATE]` 设定 `(w_switch = 3.0, w_reread = 1.0, w_adjudication = 2.0)` ACU。每份完整窗口报告必须（MUST）按 `I-22` 声明度量环境（硬件配置、数据集/窗口 `[seq_start..seq_end]`、负载/主体范围及 `weight_policy_id`）。若未提供显式 `weight_policy_id`，分项计数必须（MUST）保持独立，且 `C_total` 必须（MUST）为 `NULL`。 ; **反伪造零成本铁律：** 若检测到任何 `sequence` 断层、重复初始裁决（`round_index = 0`）、不连续或重复的 `round_index`、断裂或分叉的 `prior_decision_id` 谱系、同一 `decision_id` 的冲突处置变更，或必填字段（`sequence`、`event_id`、`actor_id`、`work_item_id`、`event_type`、`timestamp_ns`、`artifact_path`、`round_index`、`source_ref`，以及 `event_type = decision` 记录上的 `issue_id`、`acceptance_criterion`、`decision_id`、`decision` 与 `round_index >= 1` 时的非空 `prior_decision_id`）缺失，账本评估器必须（MUST）将该窗口标记为 `INCOMPLETE_TELEMETRY` 并必须（MUST）置 `C_total = NULL`。缺数绝不（MUST NOT）以 `0` 或 `0.0` 填充（`I-22`）。
## 5. 可证伪验收门禁（`GATE-SYS-ENV-01..06`）
- 门禁编号=`GATE-SYS-ENV-01` | 对应需求=`SB-05` / `SB-06` | 可证伪验收标准=`EnvironmentEventIngressProfile` 必须（MUST）独立于 BMCP 双向控制面、仅允许列举的 CloudEvents 1.0.2 子集属性、对未知控制面属性失败关闭拒绝，并静态声明 `actuation_capability = FORBIDDEN`。 ; 门禁编号=`GATE-SYS-ENV-02` | 对应需求=`I-12` | 可证伪验收标准=所有环境接入载荷必须（MUST）携带 `taint_source = EXTERNAL_ENVIRONMENT` 与 `authority_level = ZERO_INSTRUCTION_AUTHORITY`。 ; 门禁编号=`GATE-SYS-ENV-03` | 对应需求=`SB-03` | 可证伪验收标准=拉取遥测必须（MUST）强制执行 `max_pull_rate = 1 / 10s`、`max_pull_window_s = 60s [TO_VALIDATE]` 与 7 字段白名单投影，拒绝任何非白名单字段查询。 ; 门禁编号=`GATE-SYS-ENV-04` | 对应需求=`SB-03`（`L0..L3`） | 可证伪验收标准=背压阶梯 `L0..L3` 必须（MUST）优先丢弃低优诊断采样，且严禁（MUST NOT）静默丢弃审计或 AC8 账本事件。 ; 门禁编号=`GATE-SYS-ENV-05` | 对应需求=AC8（`I-22`） | 可证伪验收标准=对具备 `event_id`/`source_ref` 溯源的完整窗口，评估器必须（MUST）通过两记录 `N_switch` 切换、显式重读 `N_reread` 以及 `(issue_id, acceptance_criterion)` 严格线性链不同 `decision_id` 裁决轮次 `N_adjudication = max(0, distinct_decision_ids - 1)` 的正反例校验（拒绝同一 `decision_id` 的处置变更且不递增计数，并对重复初始 `round_index = 0` 裁决、跳号/重复 `round_index` 或缺失/断裂/分叉的 `prior_decision_id` 谱系失败关闭拒绝），并必须（MUST）在已声明的 `weight_policy_id` 与 `I-22` 环境元数据下复现 `C_total = w_switch * N_switch + w_reread * N_reread + w_adjudication * N_adjudication` ACU；任何序列断层、必填字段缺失（含裁决 `issue_id`/AC/决策/`prior_decision_id` 字段）、非法裁决链/轮次编号或缺失 `weight_policy_id` 均必须（MUST）输出 `C_total = NULL`（断层/缺字段/非法谱系时标记 `INCOMPLETE_TELEMETRY`；填零伪造必须（MUST）失败关闭）。 ; 门禁编号=`GATE-SYS-ENV-06` | 对应需求=`I-23`/`I-24` 对齐 | 可证伪验收标准=Owner A/C/H/I 边界与全局架构一致，保持 EN/ZH 1:1 对齐，零 `crates/**` 改动，不新增任何不变量。
