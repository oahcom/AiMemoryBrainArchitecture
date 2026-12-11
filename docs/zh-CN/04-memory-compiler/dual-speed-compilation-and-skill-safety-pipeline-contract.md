---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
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
      last_verification_note: "Issue #3150 的 Draft / Candidate 纯架构契约（Phase 2+ / Research Reserve，不纳入 Phase 1 Local-first 必选收口范围；合入并获 Owner 批准前非已批准 SSOT）；运行时实现、红队哨兵执行与生产一致性尚未验证。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Dual-speed memory compilation, six offline consolidation operators, governed procedural skill safety pipeline, five gates, five brakes, and offline budget caps"
    canonical_scope_id: "memory-compiler/dual-speed-compilation-and-skill-safety-pipeline-contract"
    canonical_scope_keywords:
      - dual-speed-compilation
      - offline-consolidation
      - skill-safety-pipeline
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/dual-speed-compilation-and-skill-safety-pipeline-contract.md"
    en: "docs/en/04-memory-compiler/dual-speed-compilation-and-skill-safety-pipeline-contract.md"
    zh-CN: null
---

# 快/慢双速记忆编译与程序性技能安全编译流水线契约

- **文档 ID**：`E-DUAL-SPEED-SKILL-001` | **版本**：`1.0.0-draft` | **状态**：`Draft / Candidate`（未批准规范性架构目标；合入并获 Owner 批准前非已批准 SSOT） | **阶段定性**：`Phase 2+ / Research Reserve`（按 `@oahcom` Owner 红线不纳入 Phase 1 Local-first 必选收口范围） | **关联单据**：`#3150`（上级伞单 `#1868`；强关联 `#3146`、`#3147`）
- 源规范：[规范性原文](../../../04-memory-compiler/dual-speed-compilation-and-skill-safety-pipeline-contract.md)
- 源版本：858a289ad950fad9442148a7641ff1c834b30149
- **权威与阶段边界**：按 `@oahcom` Owner 红线，本 `Draft / Candidate` 规范定性为 **`Phase 2+ / Research Reserve`**（不纳入 Phase 1 Local-first 必选收口范围，合入并获 Owner 批准前非已批准 SSOT）；本文不触碰 `crates/**`，不引入 Rust `turmoil`/FUSE 等具体运行环境绑定，不声明 DDL 或线协议冻结。Owner E（`04-memory-compiler`）负责双速编译编排、离线算子、技能候选暂存、门禁/刹车编排与预算封顶；Owner D 负责规范提交/生命周期/`ForgetFence`；Owner I 负责鉴权/`PermissionEpoch`/OWASP ASI06 信任链（`#3146`）/PII 策略；Storage 负责原子可见性；Owner F/G/H 负责运行时检索、上下文装配与 BMCP/MCP 协议。

## 1. 威胁模型与零畸变不变量
- **实证退化模式**：无约束后台自进化存在三类致命退化：**误进化（Misevolution**，arXiv:2509.26354v2：有害拒答率降 `45%`、工具复用不安全率 `65.5%`、外部工具隐蔽后门漏检率 `93%`）、**上下文坍塌（Context Collapse**，arXiv:2510.04618：全量重写使 `18,282` Token 在第 61 步缩为 `122` Token 跌破无记忆基线）与**文本噪声做梦毒化**（arXiv:2611.21648：重放注入替换细节致事实准确率从 `75%` 跌至 `40%`）。
- **事实零畸变与并发写隔离**：离线编译严禁（MUST NOT）捏造无证据事实、篡改不可变源 `EventRef` 载荷或向事实记录注入合成重放噪声；并发离线任务必须（MUST）在独立 Git worktree 或私有暂存命名空间中执行，未经 D/I/Storage 最终发布门禁不得变更在线规范态。

## 2. 快/慢双速架构、六大离线算子与四级触发
- **在线快路径（热路径）**：仅执行低延迟持久写入、`Top-k` 渐进式披露与不可变轨迹采集；重型 LLM 巩固与全量重写严禁（MUST NOT）在热路径执行。
- **离线慢路径（Sleep-time 编译，对标 Letta Sleep-time Compute、REALM、ACE、HyperSkill）**：严格执行六个正交算子：

| 编号 | 算子 | 规范要求与安全不变量 |
|---|---|---|
| `OP-1` | 预计算重表征 | 将原始轨迹预消化为多粒度候选视图，保留不可变 `EventRef` 溯源链。 |
| `OP-2` | 双时态状态演进 | 推进 `valid_from`/`valid_to` 与 `observed_at` 取代链，严禁（MUST NOT）抹除历史修订。 |
| `OP-3` | 检索反馈局部再巩固 | 依据有界召回遥测微调局部候选元数据与关联，不得改动源事实。 |
| `OP-4` | 增量差分 Patch | 仅输出最小结构化差分补丁，严禁（MUST NOT）发生全量重写以防止上下文坍塌。 |
| `OP-5` | 拓扑感知合并/碎片整理 | 仅可（MAY）合并冗余**技能（Skill）节点**，严禁（MUST NOT）合并独立**子任务（Subtask）节点**。 |
| `OP-6` | 证据门控剪枝（CPE） | 仅在显式证据阈值达标且通过能力保持正则（CPE）校验时剪枝陈旧候选。 |

- **四级触发体系**：**`T1` 事件/Token 水位触发**（未编译积压越过作用域阈值）；**`T2` 空闲/睡眠窗口触发**（会话空闲或离峰批巩固）；**`T3` 检索反馈/失败信号触发**（连续召回失误、冲突或技能失败触发局部再巩固或隔离复审）；**`T4` 治理/围栏重验触发**（D `ForgetFence` 推进、I `PermissionEpoch` 吊销或源撤回触发级联失效）。

## 3. 受治理的程序性技能安全编译流水线
对标 Zep Agent Skills（arXiv:2611.01386）：
- **独立验证强度鉴权**：`verification_strength`（`none` | `self-reported` | `independent`）必须（MUST）严格按已鉴权提交方身份判定；仅 `independent` 强外部验证成功可（MAY）创建新技能；同一任务多次重试仅计 **1 个 Attempt Family**。
- **正交状态模型（`Candidate` / `Active` / `quarantined` × 三阶成熟度）与门禁映射（`G1`–`G5`）**：准入/可见态（`Candidate` | `Active` | `quarantined`）与成熟度阶梯（`provisional` | `corroborated` | `established`）正交。新编译技能通过 `G1`–`G3` 后默认进入 `Candidate`（对在线检索不可见）且成熟度为 `provisional`。晋升至在线可召回 `Active` 及跨成熟度跃迁必须（MUST）遵循：`Candidate(provisional)` -> `Active(provisional)`（通过 `G1`–`G5` 初次准入）-> `Active(corroborated)`（`>= 2` 个独立 `independent` Attempt Families 且通过 `G4` 回归）-> `Active(established)`（满足 95% Wilson 置信下界 `wilson_lb_95(s, n) >= min_success_threshold`，其中按作用域固化的 `min_success_threshold` 位于 `(0, 1)` 且默认 `0.70`，样本数 `n >= min_corroborated_samples` 默认 `5`，并通过 `G4`–`G5` 签收）。触发 `B4`/`B5` 的技能必须（MUST）转入 `quarantined`（立即移出在线召回并保留原成熟度供审计）；跨 Namespace 共享必须（MUST）将导入技能降级为 `Candidate`（`provisional`）重走 `G1`–`G5` 全量重审。
- **开放跨模型载体（`SKILL.md`）**：编译产物必须（MUST）输出标准 `SKILL.md`，声明 `when_to_use`、`when_not_to_use`、`preconditions`、`stop_conditions`、`failure_modes` 与不可变 `EventRef` 溯源，通过 MCP 渐进式披露。

## 4. 五道质量门禁、五道防腐化刹车与复用防御
| 质量门禁（`G1`–`G5`） | 规范准入校验 | 防腐化刹车（`B1`–`B5`） | 规范熔断与下线动作 |
|---|---|---|---|
| `G1` 来源与验证门禁 | 校验已鉴权 `ActorRef`、`verification_strength=independent` 与 Attempt Family 去重。 | `B1` Alignment Canary 哨兵 | 红队拒答率或编造率退化 `> 3%` 立即冻结自动准入。 |
| `G2` Trusted Code 可达性 | 校验引用代码/工具符号在受信任边界内可达且版本固定。 | `B2` CPE 旧能力侵蚀刹车 | 旧能力基准跌破 CPE 容限立即中止 `OP-5`/`OP-6`。 |
| `G3` 双层安全/PII/SAST | 对 Proposal 与实体 `SKILL.md` 执行注入、隐蔽后门、PII 与 SAST 扫描（`#3146`）。 | `B3` Anti-Collapse 差分守卫 | 非显式删除的单步补丁内容骤降 `> 30%` 立即熔断。 |
| `G4` Anchor 与 CPE 回归 | 晋升前通过固定 Anchor 回归集与 CPE 能力保持校验。 | `B4` 冲突/连败自动隔离 | 未解决冲突或连续失败技能自动移入 `quarantined`。 |
| `G5` 分级审批与贝叶斯权重 | 按风险分级执行人工审批并更新有界贝叶斯动态检索先验。 | `B5` 不可变快照与源级联 | 支持不可变快照回滚，源 Trace 撤回/遗忘时级联下线。 |

- **复用时运行时防御**：注入上下文的技能必须（MUST）附带 `Reference-not-Rule` 系统提示降权，并在执行外部动作前完成**复用时上下文重验**。

## 5. 后台编译预算封顶与 Top-k 渐进披露
- **离线成本与迭代封顶**：离线总计算/Token 成本必须（MUST）封顶于在线热路径成本的 **`<= 10%–20%`**（硬上限 `20%`，超额 fail-closed 延迟），并强制**单轮迭代 `<= 10` 步**与**单周期单作用域新增技能上限**。
- **Top-k 渐进式披露**：在线召回必须（MUST）仅注入有界 `Top-k` 技能摘要（`when_to_use` / `when_not_to_use`），仅在显式命中时按需加载 `SKILL.md` 正文；非功能遥测与评测基准衔接 `#3147`。
