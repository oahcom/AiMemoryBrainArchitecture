# TECH-REALITY-001-C — Principal Agent 集成研究

**任务：** TECH-REALITY-001-C  
**Owner：** C — Agent Integration  
**评审级别：** R2  
**仓库：** `oahcom/AiMemoryBrainArchitecture`  
**研究包状态：** RESEARCH IN PROGRESS；NOT FROZEN；INDEPENDENT REVIEW PENDING  
**总体结论：** 研究包；尚未达到实现就绪状态；跨 Owner 接受尚未完成。

---

## 1. 目的与范围

本研究包建立 Agent、Agent Runtime、Model、Provider、Tool 与 Memory Brain 之间有证据支持的集成边界。

本包定义 C 自有集成要求，并记录与 Agent 集成有关的外部架构合同、研究证据、未决决策和验证义务。

本包属于研究及规范提案。

本包不是：

- 生产实现。
- 对任何其他 Owner 权威的替代。
- 新的规范 Memory 或生命周期权威。
- 独立批准的跨 Owner Wire Contract。
- Provider 或 Agent Framework 批准。
- 生产安全认证。
- 实现验收记录。
- V3 架构批准或其实现门禁的替代品。

本研究包 MUST 与以下文件保持一致：

`13-engineering-decisions/architecture-freeze-v3-contract.md`

V3 架构合同在其批准范围内具有规范性。V3 获批不会自动批准 C 研究候选，不证明实现完成，也不会通过任何验证门禁。

---

## 2. 当前状态

### 2.1 研究状态

**RESEARCH IN PROGRESS；NOT FROZEN；INDEPENDENT REVIEW PENDING。**

本包包含 C 自有集成要求、历史研究、跨 Owner 合同分析和验证计划。

这些文档的存在或完整性不代表相关要求已经实现、测试、获得其他 Owner 接受或部署。

### 2.2 当前 M12 基线

以下基线值由 M12 操作方提供，并已由其在本地核验：

| 字段 | 值 |
|---|---|
| 仓库 | `oahcom/AiMemoryBrainArchitecture` |
| 基线引用 | `origin/main` |
| 基线 Commit | `40afc35eb83761aa0f64dac893198bb064542a49` |
| 工作分支 | `docs/pure-arch-m12-tech-reality-001c` |
| 工作树 | `D:\code\wt-old-M12` |
| 初始 HEAD | `40afc35eb83761aa0f64dac893198bb064542a49` |
| 初始工作树 | CLEAN |
| 初始未提交变更 | 0 |
| 允许修改范围 | 仅本研究包的 Markdown 文件 |

**证据归属：** 这些本地 Git 值由 M12 操作方提供。本文件作者不声称已经独立检查该本地工作树。

上述初始 HEAD 等于声明的基线 Commit。在提供这些值时，尚未创建任何 M12 Commit。

上述基线是 M12 工作基线，不得与历史研究基线、Owner 分支快照、历史 PR HEAD 或历史 CI Commit 混淆。

M12 最终 HEAD：

`NOT YET MEASURED — 提交完成后从本地 git rev-parse 获取。`

M12 PR 编号：

`NOT YET CREATED — 创建后从实际 GitHub PR 获取。`

最终 changed-path digest：

`NOT YET MEASURED — 根据实际已提交路径清单计算。`

CI Run 标识：

`NOT YET AVAILABLE — 从最终 PR HEAD 对应的真实 GitHub Actions Run 获取。`

Session Evidence：

`NOT YET VERIFIED — 从实际关联的 Session Evidence 记录核验。`

本节任何占位符 MUST NOT 被替换为编造的值。

### 2.3 当前架构定位

C 负责 Agent 集成语义，而不是完整 Memory Brain 权威链。

获批的 V3 架构继续控制：

- 领域与类型所有权。
- 规范生命周期与 Forget。
- 派生记忆生产。
- 检索与激活。
- ContextVersion 和 Applied 决策。
- BMCP Schema、Wire Contract 和 ACK。
- 身份、认证、授权与信任。
- 持久化 Commit 和存储可见性。
- 系统集成和部署。

C MUST 保持这些边界。

---

## 3. V3 架构对齐

### 3.1 控制性合同

控制性参考文件：

`13-engineering-decisions/architecture-freeze-v3-contract.md`

与 C 直接相关的 V3 决策包括：

| V3 依据 | 对 C 的相关要求 |
|---|---|
| §1.2 — 权威与依赖原则 | 保留单一权威、Evidence 来源和批准的依赖边界 |
| §1.3 — 适用阶段 | 保持 Phase 1 与 Phase 2 能力分离 |
| §1.4 — 冻结与验收区别 | 架构批准不等于实现或测试验收 |
| §2.5 — OD-04 | Phase 1 最小时间语义和只读 BMCP |
| §3.1 — #2180 | Workspace 依赖 DAG 和 Agent 集成边界 |
| §3.2 — #2181 | D Authority、防伪 Evidence 和 Watermark 收敛 |
| §3.4 — #2183 | Semantic Regions、Provider Wire Adapter、ToolCall/ToolResult 配对及 CacheBreakpoint |
| §3.6 — #2185 | 时间语义、Revision、CAS/Lease 和提交时重新验证 |
| §3.7 — #2186 | BMCP 调用方认证、连续 Taint 和 Tool Catalog 一致性 |
| 附录 A BR-02 | 防伪 Evidence |
| 附录 A BR-05 | 零信任调用方认证 |
| 附录 A BR-05b | Verified Read 不建立 Content Trust |
| 附录 B NT-03 | 结构化 CacheBreakpoint 元数据 |
| 附录 B NT-07 / NT-08 | 单一事实来源 Tool Catalog 和 Runtime 一致性 |

### 3.2 对齐规则

本研究包 MUST：

1. 在 V3 已批准范围内将 V3 视为控制性架构合同。
2. 保留 C 的集成职责，不接管外部 Owner 权威。
3. 使 Agent 集成保持在批准的 Workspace 依赖边界内。
4. 保留 Model Output、Evidence、授权、信任、规范 Commit 和 Applied 之间的区别。
5. 保留 Phase 1 BMCP 只读限制。
6. 保留 Phase 1 中 Event Time、Recorded Time 和 Logical Commit Order 的区别。
7. 将完整双时态查询语义和 BMCP 写能力推迟至 Phase 2。
8. 将 Provider 语义要求与 Provider 特定 Wire 表示分开。
9. 在适用时保留 ToolCall/ToolResult 配对和结构化 CacheBreakpoint 元数据。
10. 遵守可信调用方认证及连续 Taint 传播。
11. 在候选接口被视为联合接受合同之前，要求外部 Owner 接受。
12. 将实现、测试、验证和生产声明绑定到真实证据。

### 3.3 C 权威边界

C 负责：

- Agent 集成要求。
- Inference Request 和 Attempt 语义。
- Provider Handoff 证据要求。
- Tool 集成证据要求。
- C 自有执行编排和失败语义。
- 遥测关联要求。

C 不拥有 §2.2 所列外部决策。

C 规范要求记录在：

`agent-integration-canonical-contract.md`

其状态保持：

**C 自有语义要求提案；尚未冻结为跨 Owner Wire Contract。**

---

## 4. 交付物

本研究包恰好包含 17 份 Markdown 文件。

| # | 文件 | 职责 |
|---:|---|---|
| 1 | `README.md` | 研究包范围、状态、架构对齐、Gate 和证据策略 |
| 2 | `existing-integration-baseline.md` | 现有集成基线、历史来源 Pin 和仓库证据 |
| 3 | `agent-integration-boundary.md` | Agent、Brain、Provider 和 Tool 职责边界 |
| 4 | `inference-boundary-and-trust-model.md` | 推理阶段、信任维度、验证和 Memory 边界 |
| 5 | `provider-integration-research.md` | Provider 和 Agent Framework 研究、能力及 Adapter 评估 |
| 6 | `provider-outcome-and-execution-evidence.md` | Request、Attempt、Provider Outcome 和执行证据语义 |
| 7 | `tool-execution-boundary.md` | Tool 身份、授权边界、副作用和重试要求 |
| 8 | `agent-integration-telemetry.md` | Trace、标识符、Metrics、Logs、隐私和审计边界 |
| 9 | `agent-integration-failure-semantics.md` | 失败分类、不确定性、恢复和竞争语义 |
| 10 | `agent-integration-cross-owner-contract-matrix.md` | C 与外部 Owner 合同职责及接受状态 |
| 11 | `agent-integration-conflict-register.md` | 未解决的架构及跨 Owner 冲突 |
| 12 | `agent-integration-technology-assessment.md` | 架构选项、Provider Adapter、Framework 适配性和技术评估 |
| 13 | `agent-integration-validation-plan.md` | 验证场景、基准计划和验收条件 |
| 14 | `agent-integration-decision-record.md` | C 自有决策、候选、未决决策和决策来源 |
| 15 | `agent-integration-canonical-contract.md` | C 自有规范 Agent 集成要求 |
| 16 | `evidence/README.md` | 官方来源、仓库证据和证据限制 |
| 17 | `validation/README.md` | 验证资产、执行状态和待补证据 |

全部 17 份文件均位于：

`13-engineering-decisions/technology-research/TECH-REALITY-001-C/`

本次研究包修订不要求任何额外目录或交付物。

---

## 5. Gate 状态

以下 Gate 状态予以保留。文档重组 MUST NOT 将其升级。

| Gate | 状态 | 解释 |
|---|---|---|
| C0 — Baseline | **PARTIAL** | 已有基线证据，但尚未证明完成全部当前 PR/Issue 和来源审计 |
| C1 — Boundary | **DEFINED AS CANDIDATE** | C 边界已记录，但未普遍证明已获得所需 Owner 确认 |
| C2 — Inference | **DEFINED AS CANDIDATE** | 已有推理边界；跨 Owner 对账仍未完成 |
| C3 — Provider Outcome | **EXISTING C CONTRACT FOUND; CURRENT JOINT BINDING OPEN** | 存在历史 C Outcome 语义，但尚未证明当前联合接受 |
| C4 — Telemetry / Failure | **RESEARCHED; IMPLEMENTATION AND PRIVACY RETENTION APPROVAL OPEN** | 已完成研究；实现和适用隐私批准仍未完成 |
| C5 — Cross-Owner | **BLOCKED-PARTIAL** | 已检查相关合同，但未证明联合采纳及全部必要 Owner 决策 |
| C6 — Validation | **PLAN READY-NOT RUN** | 验证计划已存在；尚未建立所需执行证据 |
| C7 — GitHub Delivery | **M12 DELIVERY IN PROGRESS** | M12 工作分支由操作方提供；最终 PR 编号和 CI 证据尚不可用 |
| C8 — Independent Review | **INDEPENDENT_REVIEW_PENDING** | 独立审查及处置仍未完成 |

### 5.1 Gate 不变量

以下规则为强制要求：

- C0 MUST NOT 仅因已记录已知历史来源 Pin 而升级。
- C1 MUST NOT 仅因 C 边界已写入文档而升级为跨 Owner 接受。
- C2 MUST NOT 因推理术语已统一而升级。
- C3 MUST NOT 因历史 Provider Outcome 测试通过而升级。
- C4 MUST NOT 因存在遥测研究或语义约定参考而升级。
- C5 MUST NOT 因矩阵包含每个 Owner 的行而升级。
- C6 MUST NOT 因存在验证计划或测试场景清单而升级。
- C7 MUST NOT 因文件已准备好本地交付而升级。
- C8 MUST NOT 在没有真实独立审查证据时升级。

C0 保持 PARTIAL。

C5 保持 BLOCKED-PARTIAL。

C6 保持 PLAN READY-NOT RUN。

这些状态是当前 M12 文档收敛工作的明确研究包不变量。

---

## 6. 非声明

本研究包不声明：

1. 任何 Provider 已获生产批准。
2. 任何 Agent Framework 已获生产批准。
3. 生产 Agent Runtime 已实现。
4. 生产 Brain Runtime 集成已完成。
5. 生产 Provider Egress 边界已经部署。
6. 已建立生产密码密钥注册表。
7. 生产身份或授权安全已通过独立认证。
8. Provider 签名可以证明现实世界真实性。
9. Model Output 天然可信。
10. Verified Read 能建立 Content Trust。
11. Tool 注册能够建立授权。
12. Tool 成功能够证明规范 Memory 成功。
13. Provider 接受能够证明推理完成。
14. Brain Candidate 提交能够证明 Canonical Commit。
15. Canonical Commit 能够证明 G Applied。
16. C 可以独立决定 G Applied。
17. 历史 Schema 候选是当前已接受的跨 Owner Wire Contract。
18. 分支级 CI 能证明生产服务集成。
19. Mock Callback 或注入式 Replay 能证明已部署权威或持久化 Replay。
20. 测试计划能证明测试执行。
21. 测试执行自动构成独立验证。
22. 本地测试通过能证明 GitHub Required Context 通过。
23. 较早 Commit 上的 Required Context 通过能证明较新 Commit 成功。
24. 已记录的 Forget 工作流能证明端到端生产 Forget。
25. 未测量的阈值、性能目标或安全保证已经得到实证验证。

本研究包中的任何陈述均不得解释为覆盖上述非声明。

---

## 7. 历史证据与快照策略

### 7.1 保留历史证据

历史 SHA、PR 引用、分支快照、Blob 标识符和 CI Run ID 均作为来源和审计依据保留。

除非在相关时间和引用上重新独立观察，否则 MUST NOT 将它们描述为当前仓库状态。

所有历史 Commit 和分支 Pin 均具有以下状态：

**HISTORICAL_ONLY**

历史证据 MUST 保留其原始值。

MUST NOT 静默地使用更新的 SHA 替换它。

新的观察是独立记录，不是抹除旧观察的修正。

### 7.2 历史快照必需字段

每个历史快照 SHOULD 记录：

| 字段 | 含义 |
|---|---|
| Snapshot type | HISTORICAL |
| Observed at | 实际观察时间；可用时包含时区 |
| Repository | 仓库身份 |
| Ref | 原始分支、标签、PR 或其他引用 |
| Commit SHA | 原始观察到的 Commit |
| Blob SHA | 原始观察到的文件内容身份 |
| PR / Issue | 适用时的原始 GitHub 对象编号 |
| CI Run ID | 原始执行标识 |
| Evidence source | 原始 URL 或记录的命令结果 |
| Currentness | HISTORICAL_ONLY |

当原始来源没有提供时间戳时，记录 MUST 写明：

`as-of: NOT RECORDED IN SOURCE`

MUST NOT 编造日期或时间戳。

部分 SHA MUST 明确保留为部分值，MUST NOT 被描述为已验证的完整 40 位 Commit SHA。

### 7.3 历史研究基线

原始研究包记录：

- 原始研究基线：`b3c666e67982cb3d3374e759cfb6552c7765aacb`
- 2026-11-18 的 Main 观察：`e52594f181d2edb77448adcfed64a0fbdffaf3aa`
- 研究分支：`research/tech-reality-001-c`

这些值均为 **HISTORICAL_ONLY**。

`e52594f181d2edb77448adcfed64a0fbdffaf3aa` 保留来源记录的 2026-11-18 日期。

原始研究分支不是 M12 工作分支。

### 7.4 历史 PR #69 快照

现有研究记录包含以下历史引用：

| 证据 | 历史值 | as-of |
|---|---|---|
| PR #69 初始审查 HEAD | `1a1d6f26a793fc285a1806edf21b696f748a8fed` | NOT RECORDED IN SOURCE |
| PR #69 最后记录的 HEAD | `a69007a016aea4fcd60a05dfebf5a66ccf7f2538` | NOT RECORDED IN SOURCE |
| PR #69 中间 Commit | `274f5ec...` | NOT RECORDED IN SOURCE |
| PR #69 原始 Merge-base 快照 | `b3c666e67982cb3d3374e759cfb6552c7765aacb` | NOT RECORDED IN SOURCE |
| 记录的 Main 比较值 | `e52594f181d2edb77448adcfed64a0fbdffaf3aa` | 2026-11-18 |

所有行均为 **HISTORICAL_ONLY**。

原记录中的领先 7 个 Commit、落后 2 个 Commit 的比较是历史比较，MUST NOT 被解释为当前比较。

### 7.5 历史 H 快照

现有研究记录包含：

| 证据 | 历史值 | as-of |
|---|---|---|
| H 测试 Commit | `0d36324457e39bd50ad56ae902d477c4ea765b61` | NOT RECORDED IN SOURCE |
| 分支完整性事故 HEAD | `0277a8b9ee63be850acc0b8b1b08625524aaa33b` | NOT RECORDED IN SOURCE |
| 恢复后的 H Owner 分支 | `4e65a2ee0c6ac1c52a36f5d830ec7685dc4967e6` | NOT RECORDED IN SOURCE |
| 记录的 H Owner 分支 HEAD | `6608cde89d959257db612d8ff8080f631333f3f3` | NOT RECORDED IN SOURCE |
| H Applied Delivery Evidence Schema Blob | `2ce8776...` | NOT RECORDED IN SOURCE |
| H Validator Blob | `2f6de24...` | NOT RECORDED IN SOURCE |
| H Test Blob | `bb2bb6c...` | NOT RECORDED IN SOURCE |
| H Candidate Decision Blob | `36dff0b...` | NOT RECORDED IN SOURCE |

现有历史记录报告，在历史测试 Commit 上执行了 91 个 Provider Outcome 测试和 288 个 Recovery Cutoff 测试，其中 22 个跳过。

历史记录还报告 H Applied Delivery Evidence 1.0.0 候选 CI：

- Run ID：`44130722532`
- 记录结果：11 个测试，0 个失败。

所有这些引用和结果均为 **HISTORICAL_ONLY**。

它们不能证明当前 H 分支状态、生产部署、C/H 联合接受或当前 CI 成功。

### 7.6 历史 B 快照

现有研究记录包含：

| 证据 | 历史值 | as-of |
|---|---|---|
| B PR #55 记录的 HEAD | `8ba14b99f1c303d9a368eb65178b0d79d507f2ff` | NOT RECORDED IN SOURCE |

该引用为 **HISTORICAL_ONLY**。

### 7.7 历史 G 快照

现有研究记录包含：

| 证据 | 历史值 | as-of |
|---|---|---|
| G 分支 HEAD | `763b3d31e910db8fd29c6e4dbaff9273b7fb66b8` | NOT RECORDED IN SOURCE |
| G Applied Persistence Contract Blob | `bd297873bc1e593280484a43cb44b56058d9c4ff` | NOT RECORDED IN SOURCE |

这些引用均为 **HISTORICAL_ONLY**。

它们不能证明当前 G 分支状态或当前 Applied 接受状态。

### 7.8 历史 C Owner 分支快照

现有研究记录包含：

| 证据 | 历史值 | as-of |
|---|---|---|
| C Owner 分支 HEAD | `88992da30331121b81cf2773acab11d921daf281` | NOT RECORDED IN SOURCE |

原始记录标识的分支为：

`session-c-agent-integration-2026-11-16`

历史记录报告：

- 136 个 Blob。
- C Provider Outcome CI Run `44129914790`。
- 19 个测试，0 个失败。

这些均为 **HISTORICAL_ONLY**。

它们不能证明当前 C Owner 分支状态或当前 M12 交付状态。

### 7.9 历史 PR 和 Issue 引用

现有研究记录引用以下 PR：

- #66
- #67
- #68
- #69
- #71
- #73
- #92
- #94

这些属于历史研究引用，不是对其当前状态的声明。

PR #94 曾被记录为与 C Workflow Trigger 变更有关的 Draft PR。其历史状态不能证明 M12 当前交付状态。

历史仓库范围内的 PR/Issue 数量不是当前库存。

所有未来的当前状态声明 MUST 基于新观察到的 GitHub 结果，并标明观察时间和相关 Commit 或对象。

---

## 8. 证据分类

本研究包中的证据 MUST 按照其实际能够证明的内容分类。

| 证据类别 | 能够证明 | 不能自动证明 |
|---|---|---|
| 官方文档 | 已发布的产品或协议行为 | 与本仓库架构的兼容性 |
| 源码检查 | 被检查源代码版本中的行为 | 生产部署或运行 |
| 仓库合同 | 已记录的架构或语义要求 | 实现完成 |
| Owner 决策 | 明确批准决策的范围 | 实现成功 |
| 分支级测试 | 被测试版本及环境的结果 | 跨 Owner 集成或生产信任 |
| CI 执行 | 特定 Workflow、Commit 和 Run 的结果 | 不同 Commit 上的成功 |
| Mock 或注入测试 | 模拟条件下的行为 | 真实外部权威或持久化 Replay |
| 独立审查 | 实际审查范围内的发现 | 未审查实现或生产属性 |
| 生产证据 | 证据直接证明的属性 | 超出验证范围的属性 |

### 8.1 证据来源

每项重要的实现或验证声明 SHOULD 标识：

- Repository。
- Commit 或不可变来源引用。
- 文件、测试或 Workflow。
- 实际执行或观察时间。
- 实际结果。
- 已知限制。

### 8.2 证据限制

当来源无法证明相关事实时，C MUST 保留不确定性。

记录缺失 MUST NOT 被解释为成功。

外部 Owner 决策不可获得 MUST NOT 被解释为批准。

未执行的验证 MUST 保持 NOT RUN。

历史结果 MUST 保持 HISTORICAL_ONLY。

---

## 9. 双语清单

**BILINGUAL-MANIFEST: COMPLETE**

本研究包使用单文件双语结构：

1. 英文规范正文。
2. `## 完整中文版本`。
3. 中文规范对应正文。

COMPLETE 表示语义等价，而不仅仅是中文标题存在。

该声明只在全部 17 份文件均满足以下要求后成立。

### 9.1 结构等价

每个英文规范章节、要求、例外、表格、列表和状态声明 MUST 存在可识别的中文对应内容。

### 9.2 规范等价

以下区别 MUST 保留：

| 英文 | 中文 |
|---|---|
| MUST | 必须 |
| MUST NOT | 禁止 / 不得 |
| SHOULD | 应当 |
| SHOULD NOT | 不应 |
| MAY | 可以 |
| PROPOSED | 提案 |
| OPEN | 未决 |
| BLOCKED | 阻塞 |
| NOT VERIFIED | 未核验 |
| NOT RUN | 未执行 |
| HISTORICAL_ONLY | 仅历史用途 |
| OWNER ACCEPTED | Owner 已接受 |
| FROZEN | 已冻结 |

中文内容 MUST NOT 比英文内容更宽松。

英文内容 MUST NOT 比中文内容更宽松。

### 9.3 事实等价

两种语言章节 MUST 保持以下内容一致：

- 文件路径。
- 标识符。
- SHA 值。
- PR 和 Issue 引用。
- 日期和时间戳。
- Run ID。
- 数值阈值。
- 版本号。
- 状态值。
- 所有权分配。
- Phase 边界。
- 明确禁止事项。

### 9.4 语义审查

每一项 MUST、MUST NOT、SHOULD、Owner 边界、Phase 限制、例外和 Gate 条件 MUST 能够在两种语言中独立理解。

任何漏掉禁止事项、弱化义务、扩大例外或升级状态的翻译 MUST 被视为失败。

### 9.5 完成规则

只有全部 17 份文件均满足结构及语义等价要求时，本研究包才能保留：

`BILINGUAL-MANIFEST: COMPLETE`

任何规范性陈述发生变化，都必须同步审查其中文对应内容。

仅检查标题不能证明完成。

---

## 10. M12 交付证据

### 10.1 允许修改范围

M12 工作严格限定为：

`13-engineering-decisions/technology-research/TECH-REALITY-001-C/**/*.md`

M12 MUST NOT 修改：

- `crates/**`
- `benchmarks/**`
- `Cargo.toml`
- `Cargo.lock`
- `00-governance/**`
- `14-ai-development/**`
- `scripts/**`
- `.github/**`
- `docs/en/00-governance/**`
- `docs/zh-CN/00-governance/**`
- `docs/en/14-ai-development/**`
- `docs/zh-CN/14-ai-development/**`
- `docs/governance/**`
- 根级 `01-system-architecture/**` 至 `10-storage-consistency/**`
- `13-engineering-decisions/rt-evidence-ledger*`
- `13-engineering-decisions/architecture-freeze-v3-contract*`
- 所有其他活跃 M01–M19 和 M21 赛道路径。

### 10.2 M12 完成证据

最终交付记录 MUST 基于实际观察。

所需值包括：

| 字段 | 所需证据 |
|---|---|
| Base SHA | 精确的本地 Git 基线 Commit |
| Initial HEAD | 精确的初始 Commit |
| Final HEAD | 精确的已提交 HEAD |
| Branch | 实际分支名称 |
| Changed paths | 实际已提交路径清单 |
| Changed-path digest | 本地计算的 SHA-256 |
| Scope check | 实际命令及退出码 |
| Bilingual check | 实际结构和语义审查结果 |
| Required Contexts | 实际六项 Context 结果 |
| CI Run IDs | 实际 GitHub Actions 标识符 |
| Session Evidence | 实际关联会话证据 |
| PR | 实际 PR 编号及 HEAD |

未测量的值 MUST 保持明确的未测量状态。

### 10.3 必选 CI Context

从以下文件提供的 Required Context：

`scripts/ci/config/main-required-contexts.json`

包括：

1. `BMCP conformance suite (hard gate)`
2. `GOV-DOC-001 structural checks`
3. `Test reachability`
4. `crate-layering`
5. `rt-gates`
6. `rust-workspace-test`

配置值为：

- `strict=false`
- `expected_app_id=15368`

另外一项必需证据为：

- `Session Evidence`

这些配置值不构成 CI 通过结果。

每项 Required Context MUST 针对实际最终 PR HEAD 进行评估。

### 10.4 AIMBA_REVIEW_EVIDENCE

最终 PR Conversation 证据记录使用以下 11 字段 Schema：

`AIMBA_REVIEW_EVIDENCE/1`

1. `schema`
2. `target`
3. `base_sha`
4. `head_sha`
5. `changed_paths_sha256`
6. `scope_check`
7. `bilingual_manifest`
8. `required_contexts`
9. `ci_runs`
10. `local_validation`
11. `session_evidence`

记录 MUST 包含全部 11 个字段。

以下值 MUST 来源于实际测量或执行结果：

- Base SHA。
- 最终 HEAD SHA。
- Changed-path digest。
- Scope Check 退出码。
- Required Context 结论。
- CI Run ID 和结论。
- 本地验证命令及退出码。
- 关联 Session Evidence 标识和结果。

占位符、猜测的标识符或从早期 Commit 复制的结果 MUST NOT 被描述为当前证据。

该证据记录不授予修改 CI 配置或 M12 允许范围以外文件的权限。

---

## 11. 变更控制与维护

### 11.1 研究维护

Provider 能力、Framework 版本、API 行为、许可证和安全公告可能发生变化。

有关当前外部产品的声明 MUST 标明来源和观察时间。

历史观察 MUST 与当前研究保持可区分。

### 11.2 架构维护

任何影响 V3 架构合同的变更 MUST 通过其授权治理流程处理。

C 文档 MUST NOT 静默修改 V3。

任何影响外部 Owner 合同的变更 MUST 由该 Owner 明确审查。

### 11.3 状态维护

文档重写、术语修正、双语同步或证据索引清理，均不能独立升级架构或实现 Gate。

Gate 状态变化必须具有独立且可验证的证据。

### 11.4 范围维护

M12 交付必须保持在本研究包现有 Markdown 路径内。

本 README 不授权增加目录、实现文件、测试文件、脚本或 Workflow。

---

## 12. 最终研究包定位

TECH-REALITY-001-C 仍然是 C 自有的 Agent Integration 研究及规范提案。

本研究包：

- 定义 C 自有集成职责。
- 保留外部 Owner 权威。
- 将要求与已批准的 V3 架构合同对齐。
- 将历史证据保留为历史证据。
- 区分候选与已接受合同。
- 区分计划与实际执行的测试。
- 区分执行证据与规范 Commit、Applied 决策。
- 保留明确的未决跨 Owner 义务。
- 保持原有 17 文件研究包边界。

本研究包尚未独立冻结为跨 Owner 实现合同。

以下 Gate 状态保持不变：

- **C0：PARTIAL**
- **C5：BLOCKED-PARTIAL**
- **C6：PLAN READY-NOT RUN**

文档收敛 MUST NOT 升级这些状态。

独立审查、必要 Owner 决策、实现证据和实际验证仍然是彼此独立的义务。
