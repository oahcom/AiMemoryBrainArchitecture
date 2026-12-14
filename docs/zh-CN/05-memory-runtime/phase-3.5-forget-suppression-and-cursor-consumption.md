---
document_metadata:
  domain: "memory-runtime"
  role: "design-specification"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: "2026-12-09"
      last_verification_note: "Design contract only; implementation conformance and acceptance tests remain unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Phase 3.5 — Forget Suppression and Typed Cursor Consumption Contract"
    canonical_scope_id: "memory-runtime/phase-3-5-forget-suppression-and-cursor-consumption"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md"
---

- Source: [Canonical specification](../../../05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md)
- Source revision: 41cb3df80545bd2c113541d17614bafc8f863c3b

# Phase 3.5 — Forget 抑制与强类型游标消费契约

## 1. 文档身份、溯源与状态

- 领域：Memory Runtime（05-memory-runtime），Owner F。
- 契约类别：规范性消费端架构规范；设计审查待完成。
- Issue：Layer-05 #3095 及缺失的 Phase 3.5 Runtime 消费契约。
- 基准：3bb398e6f0df16377dda100061e5544ecfb274d5。
- 状态：Owner F 基于当前可用权威契约全新编写，提交审查。实现符合性、可调用 Schema 和跨模块集成仍未验证。

### 1.1 GAP-01 溯源与非恢复声明

`docs/governance/documentation-gaps.md` 现已将 GAP-01 记为 `RESOLVED (Re-authored Normative Specification)`：本 PR 同步发布本全新编写的规范性 Canonical 契约及其英文/中文镜像。该核销不声称找回或重建不可得的历史原文。

本文件是 Owner F 基于当前可用权威契约全新编写的规范。它不是恢复的历史 Phase 3.5 文档，不声称与历史文本连续，也不声称重建不可得的历史要求。

依据文件：
- 03-memory-brain/commit-cursor-semantics.md；
- 05-memory-runtime/runtime-overview.md；
- 05-memory-runtime/working-set-and-cache.md；
- 06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md；
- docs/governance/documentation-gaps.md。

本 PR 同时更新 `docs/governance/documentation-gaps.md`，以本全新编写的真实规范核销 GAP-01。`05-memory-runtime/runtime-overview.md` 及其英文/中文镜像因 OPEN PR #3046 和 #3246 正占用这些路径而保持不变；本 PR 维持零重叠。

### 1.2 范围与非目标

本契约定义 F 如何消费权威游标、Forget Fence 和权限状态；抑制不合格检索候选；验证 Working Set/缓存使用；发布缓存填充；以及向 Layer-06 Context 移交安全证据。

本契约不使 F 成为 Forget Fence 或 CanonicalCommitCursor 签发方；不定义 D 的规范游标或 Forget Fence wire schema；不将 IndexWatermark 变成 Forget 完成信号；不授权 F 修改 Canonical Memory 或 Context；不允许陈旧缓存条目变成 Cache Miss 后陈旧回退；也不声称通知、超时、取消或本地水位证明当前性。

## 2. 单一权威与强类型数据模型

所有类似游标的值都是不同类型。名称、所有者、范围和语义不可互换。

| 类型 | 权威 | 含义 | 消费规则 |
|---|---|---|---|
| CanonicalCommitCursor | D | 规范提交顺序中的位置 | 仅使用 D 定义的范围和比较 |
| ForgetFenceCursor | D | Forget Fence 流中的位置 | 仅用于 Fence 当前性和排序 |
| ForgetFenceGeneration | D | 命名空间的 Fence 代际/版本 | 验证精确命名空间和代际 |
| PermissionEpoch | I | 权限/授权代际 | 受保护使用/发布前重新验证 |
| IndexWatermark | F | 派生索引投影进度 | 仅用于投影完整性 |
| ContextVersion | G | Context 状态版本 | 遵循 G 的版本和修改规则 |
| AggregateRevision | 声明的聚合所有者 | 聚合级修订 | 保留聚合身份和语义 |
| LifecycleEventCursor | 声明的生命周期所有者 | 生命周期事件流位置 | 保留流身份和排序 |

### 2.1 禁止标量折叠

这些类型不得折叠成通用整数、时间戳、“最新序列”或抹去所有权和比较域的统一游标抽象。

除非所有者契约明确为完全相同类型和范围定义操作，否则不同游标类型之间不允许算术、排序、相等、最大/最小或减法。

传输封装可以同时携带多个类型化值，但必须分别保留类型、所有者、范围和版本。打包不等于转换。

### 2.2 比较范围

只有当操作数具有相同身份元组时，游标比较才有效：

(authority, epoch, tenant, shard/partition)

所有者定义的其他 namespace、stream、schema 或 generation 维度也必须参与。跨 tenant、shard、partition、authority 或 epoch 的值不可比较，除非所有者发布显式映射。

不可比较不表示落后、领先或相等。它表示关系未知，因此在需要当前性或顺序的场景必须 Fail-Closed。

### 2.3 IndexWatermark 不是 Forget 证明

IndexWatermark 仅证明 F 所有索引表示的投影位置。它不能证明 Forget 已提交、D Forget Fence 当前有效、所有 fenced 后代均已抑制、缓存或 Working Set 已清除、I 权限仍有效，或 Context 已接受安全移交。

F 不得从索引水位、成功重建、空结果集或缓存没有匹配项推断 Forget 已完成。

### 2.4 F 的权威禁令

F 不得签发或推进 ForgetFenceCursor/ForgetFenceGeneration；不得创建、修复或推进 CanonicalCommitCursor；不得用本地时间戳或索引进度判断 D Fence 当前性；不得签发或推断 PermissionEpoch；不得写入或推进 ContextVersion；不得将 AggregateRevision/LifecycleEventCursor 重新解释为规范提交顺序。

F 可以持久化自己的投影水位和派生索引代际，但必须明确标记为 F 所有状态。

## 3. 所有权与跨层移交矩阵

| 层/所有者 | 所有内容 | 提供给 F | F 禁止执行 |
|---|---|---|---|
| D — Memory Brain / 规范生命周期 | 规范提交游标；Forget Fence 游标和代际 | 类型化、范围明确的当前性证据 | 重建 D 状态或宣称其权威 |
| I — 安全/授权 | 权限策略和 PermissionEpoch | 当前授权证据 | 从先前成功或缓存推断权限 |
| E — 索引/源集成 | 源集成与声明的投影输入 | 源数据和集成保证 | 将传输成功当作规范提交 |
| F — Memory Runtime | IndexWatermark、Runtime 抑制、可丢弃缓存/Working Set | 安全候选与投影证据 | 修改上游权威 |
| G — Memory Context | ContextVersion 与 Context 修改 | Context 接受/版本规则 | 根据激活建议修改 Context |

移交必须携带证据且方向明确。每个所有者继续负责自己的状态和证明。

## 4. 全链路 Forget 抑制流程

候选返回、激活、缓存或移交 Context 之前必须执行抑制。后续阶段不能只检查本地状态来弥补前序绕过。

### 4.1 阶段 0 — 范围解析

解析 tenant、namespace、shard/partition、principal 和请求对象 lineage。读取 Working Set、缓存或索引前拒绝范围含糊或缺失的请求。

整个操作期间范围必须稳定。任一维度变化，都必须丢弃进行中的结果，并在新的显式范围下重启。

### 4.2 阶段 1 — Retrieval Preflight

查询索引或生成候选前，F 必须取得请求范围所需的 D 权威 Forget Fence 当前性证据，以及 principal 和操作所需的 I 权威权限证据。

Preflight 验证 Fence 权威身份和 namespace；Fence 游标/代际及当前性证明；tenant 和 partition 范围；权限决策和 PermissionEpoch；以及所有者契约下的游标可比较性/新鲜度。

若 D 或 I 不可用、证明缺失、游标不可比较或当前性未知，F 必须返回类型化 Fail-Closed 结果，不得生成候选。

### 4.3 阶段 2 — 候选过滤

每个候选都必须根据适用 Forget Fence 和权限证据检查。被 Fence 的对象及后代必须在排序、评分、激活建议、缓存插入或响应序列化前抑制。

候选 lineage 必须足以评估 Fence。lineage 缺失不表示对象位于被 Fence 集合之外。

### 4.4 阶段 3 — Working Set 与缓存命中

缓存命中是数据读取，不是授权或当前性证明。返回 Working Set/缓存条目前，F 必须验证 tenant、namespace、对象 lineage、源身份、权限代际和 Forget Fence 代际/当前性。

无法验证的条目不得返回。陈旧或被 Fence 的条目必须失效或隔离，请求 Fail-Closed。不得将其重新归类为无害 Cache Miss，再通过陈旧回退提供服务。

### 4.5 阶段 4 — 缓存填充与发布

缓存填充属于发布操作。必须在发布边界针对最新权威重新验证，而不能只在源查询开始时验证。

绑定候选/源身份及 lineage；tenant 和 namespace；D Fence 游标/代际及当前性证明；I PermissionEpoch 和授权决策；F 投影水位和索引代际；缓存键和预期可见范围。

仅当所有绑定证据在线性化点仍当前时，才能提交填充。否则不得发布，候选必须丢弃或重新计算。

### 4.6 阶段 5 — ActivationRecommendation

ActivationRecommendation 是基于已具备资格证据的只读建议。它不得修改 Context、写入 Canonical Memory、推进游标或覆盖 D/I 权威。

建议必须携带下游验证所需溯源。Context 修改仍由 G 所有，并须经过 G 自己的接受和版本检查。

### 4.7 阶段 6 — 索引重建与 Shadow 发布

索引重建必须从源快照和每个增量中排除 fenced lineage。在相关源边界查询 D 所有 Fence 状态，并在发布前重新验证。

Shadow index 不是绕过检索抑制的通道。所有源、Fence、权限和投影检查通过前始终隔离。重建成功不代表 Forget 已完成。

## 5. 缓存发布与 TOCTOU 消除

### 5.1 禁止检查后直接发布

以下顺序不安全：
1. 检查 Fence 和 PermissionEpoch。
2. 执行可能耗时的源查询或缓存构建。
3. 不重新检查权威就发布。

D 可能在步骤 1 和 3 之间推进 Forget Fence，I 也可能推进 PermissionEpoch。竞态前的检查不能授权竞态后的发布。

### 5.2 必需的原子重验

条目变为可见前，发布方必须验证完整绑定权威元组，并针对精确观察版本进行条件发布。

验证与可见性转移必须共享一个线性化边界，或采用等价 compare-and-swap/事务协议。无法保证原子性时不得发布。

### 5.3 并发失效

Fence 或权限更新与填充竞态时：检测版本变化；使旧填充失败；不暴露部分条目；重试时获取新 D/I 证据；限制重试并绑定范围；不得在旧 epoch 下静默发布。

### 5.4 缓存读取重新验证

缓存读取必须独立重新验证当前性。原子填充成功不授权无限期复用。每次读取都必须针对当前 D/I 证据重新检查，或遵循独立获批的租约协议；其过期、撤销和线性化语义必须由所有者明确规定。

本契约不隐含任何租约。

## 6. 区分撤权、过期与陈旧条目

| 条件 | 含义 | 必需行为 | 禁止回退 |
|---|---|---|---|
| Permission revocation（权限撤销） | I 不再允许该操作 | 拒绝；按要求失效受影响条目/会话 | 复用之前 allow |
| Cache expiration（缓存过期） | 条目超过新鲜度/保留期限 | 视为不存在；仅通过新授权读取获取 | 未验证就延长过期 |
| Stale Entry（陈旧条目） | 与更新源、Fence、权限或范围证据冲突 | 失效/隔离并 Fail-Closed；记录原因 | 降级为 Cache Miss 后返回旧内容 |
| Fence advancement（Fence 推进） | D 现在抑制对象/lineage | 返回前抑制；失效派生状态 | 信任索引/缓存水位 |
| Unknown currentness（当前性未知） | 无法建立权威证明 | 拒绝；保留诊断证据 | 假设未变化 |

Stale Entry 与过期条目语义不同。过期是保留/新鲜度条件；陈旧是与当前权威或源证据冲突。

Cache Miss 只能在新 preflight 后触发新源读取。不得将陈旧条目作为回退、复活先前响应或复制陈旧内容到新缓存键。

## 7. 强类型游标消费规则

### 7.1 CanonicalCommitCursor

F 仅在精确规范流和范围内消费 D 签发游标，使用 D 的比较与连续性规则。不得从事件到达时间、索引行 ID 或数值转换推断提交顺序。

### 7.2 ForgetFenceCursor 与 ForgetFenceGeneration

F 将二者视为 D 所有 Fence 值。必须验证 namespace、generation、游标范围和当前性证明。不得合成缺失代际，也不得因游标数值较大就假定其当前。

### 7.3 PermissionEpoch

F 将 I 签发代际绑定到 principal、资源范围和操作。代际变化会使进行中的授权假设失效，并要求返回或发布前重新验证。

### 7.4 IndexWatermark

F 拥有投影水位，描述派生索引反映声明源流的进度。仅在自身投影身份和源范围内可比较，绝不替代 D 或 I 证明。

### 7.5 ContextVersion

F 将 ContextVersion 视为 G 所有。激活建议可以携带观察到的版本，但 G 决定 Context 修改是否可接受。ContextVersion 陈旧时由 G 拒绝或重新评估；F 不得推进它。

### 7.6 AggregateRevision 与 LifecycleEventCursor

这些值保留各自聚合或生命周期流的所有权。不得从 CanonicalCommitCursor 或彼此推断顺序。消费者使用所有者明确规定的关系和范围。

## 8. Layer-05 到 Layer-06 移交

F 只移交已通过 Runtime 抑制和授权检查的候选，并携带类型化溯源以及相关已观察 ContextVersion。

移交内容包括候选身份/lineage；tenant 和 namespace；证据溯源；带所有者和范围的类型化游标；D Fence 当前性证据引用；I 权限证据引用；F IndexWatermark 和索引代际；使用时观察到的 G ContextVersion；以及仅在所有者定义时提供的验证时间或租约元数据。

G 仍是 Context 修改和 ContextVersion 推进的唯一权威。F 不得将建议转换为 Context 写入，也不得假设移交成功就代表 Context 已接受。

移交失败或接受状态未知时，F 不得盲目重放修改。它必须依据定义的幂等/版本契约查询 G 所有结果，或返回类型化未决结果。

## 9. Fail-Closed 当前性矩阵

| 条件 | Retrieval | Cache hit | Cache fill | Activation | Context handoff |
|---|---|---|---|---|---|
| D Fence 权威不可用 | 拒绝 | 拒绝 | 不发布 | 不生成建议 | 不移交 |
| Fence 当前性未知 | 拒绝 | 拒绝 | 不发布 | 不生成建议 | 不移交 |
| Fence 游标不可比较 | 拒绝 | 拒绝 | 不发布 | 不生成建议 | 不移交 |
| Fence generation 推进 | 重新过滤 | 失效受影响条目 | 重新验证；中止陈旧填充 | 重新计算资格 | 仅移交重新验证证据 |
| I 权限不可用 | 拒绝 | 拒绝 | 不发布 | 不生成建议 | 不移交 |
| PermissionEpoch 变化 | 重新授权 | 失效/重新检查 | 中止并重新授权 | 重新计算 | G 重新检查自身策略 |
| 候选 lineage 缺失 | 抑制 | 不返回 | 不发布 | 不生成建议 | 不移交 |
| IndexWatermark 落后 | 应用充分性策略；不足则拒绝 | 不宣称当前 | 不宣称当前性 | 不充分时不建议 | 不移交 |
| ContextVersion 陈旧 | 其他检查通过时才允许检索 | 不修改 Context | 不修改 Context | 建议仍只读 | G 拒绝/重新评估 |
| 发现 Stale Entry | 拒绝陈旧结果 | 失效/隔离 | 绝不复制陈旧值 | 抑制 | 不移交陈旧证据 |
| 权威冲突 | 拒绝 | 拒绝 | 不发布 | 不生成建议 | 不移交 |

Fail-Closed 限定于受影响 tenant、namespace、principal 和 partition。系统可以继续服务独立证明安全的范围，但不得把局部证明扩大为全局当前性声明。

## 10. 可观测性与证据

结构化证据包括操作/请求身份；tenant、namespace、shard/partition 和 principal 范围（使用非秘密标识）；权威所有者与类型化游标种类；游标范围和比较结果；Fence 当前性与代际；权限决策和 PermissionEpoch；F IndexWatermark 和索引代际；不含私有载荷的缓存键身份；陈旧/过期/撤权/冲突分类；发布线性化结果；Layer-06 移交结果与 G 所有结果引用。

指标和日志仅用于诊断，不能替代 D/I/G 权威或成为隐式授权缓存。禁止记录秘密、令牌、Cookie、原始私有内容和敏感载荷。

## 11. 复杂度与边界约束

本契约通过每个事实只有一个所有者、每个边界只有一套验证规则来减少歧义：
1. 每个游标保持强类型。
2. 每个游标保留所有者和范围。
3. 不创建通用游标或全局序列。
4. 使用统一 preflight 契约判断检索资格。
5. 在每个发布边界重新验证。
6. 缓存过期与撤权、陈旧保持区分。
7. ActivationRecommendation 保持只读。
8. Context 修改留在 G 内。
9. Forget Fence 签发/当前性留在 D 内。
10. 权限策略/代际留在 I 内。
11. IndexWatermark 留在 F 内。
12. 不添加并行 Forget ledger 或影子权威。
13. 不把未知结果转换成成功。
14. 不得为提高可用性弱化当前性检查。

## 12. 七问工程门禁

| 问题 | 必需证据 |
|---|---|
| Q1：每个事实由谁拥有？ | D/I/E/F/G 矩阵；F 不签发上游权威 |
| Q2：类型是否保留？ | 强类型游标定义和同范围可比较性测试 |
| Q3：抑制是否端到端？ | Preflight、候选、缓存、激活、重建和移交检查 |
| Q4：发布是否防竞态？ | 缓存填充原子重验和切换测试 |
| Q5：失败类别是否区分？ | 撤权、过期、陈旧条目、当前性未知矩阵 |
| Q6：边界是否最小？ | 无重复 ledger、通用游标或 F 到 G 修改路径 |
| Q7：行为是否可验证？ | 包含负向和竞态断言的验收矩阵 |

全部七问都必须由可执行测试或权威契约引用支持。图示或文字声明本身不是符合性证据。

## 13. 验收与回归测试矩阵

以下是后续实现/集成要求。本次仅文档变更不声称这些测试已经运行。

| ID | 场景 | 必需断言 |
|---|---|---|
| FS-01 | Preflight 时 D Fence 不可用 | 检索和候选生成 Fail-Closed |
| FS-02 | Fence 当前性未知/不可比较 | 不产生候选、缓存返回或移交 |
| FS-03 | 候选 lineage 缺失 | 抑制候选；缺失不代表未被 Fence |
| FS-04 | 检索期间 Fence 推进 | 返回前重新验证或丢弃 |
| FS-05 | 检索期间 PermissionEpoch 推进 | 拒绝旧授权；必须重新 I 检查 |
| FS-06 | Cache hit 含 fenced lineage | 失效/隔离；绝不返回陈旧内容 |
| FS-07 | Cache fill 与 Fence 推进竞态 | 原子重验中止发布 |
| FS-08 | Cache fill 与权限撤销竞态 | 旧 PermissionEpoch 下不可见条目 |
| FS-09 | 发现 Stale Entry | 不得降级为 Cache Miss 并陈旧回退 |
| FS-10 | 生成 ActivationRecommendation | 只读；不修改 Context |
| FS-11 | 重建遇到 fenced lineage | 从快照和尾部排除 fenced 对象/后代 |
| FS-12 | IndexWatermark 超前但缺少 Fence 证明 | 不推断 Forget 完成；Fail-Closed |
| FS-13 | 移交前 ContextVersion 变化 | G 拒绝/重新评估；F 不修改 Context |
| FS-14 | AggregateRevision 与 LifecycleEventCursor 不同 | 不跨类型比较或标量折叠 |
| FS-15 | 重复/延迟通知到达 | 重新读取/验证权威；通知不是证明 |
| FS-16 | 移交确认未知 | 不盲目重放非幂等 Context 修改 |

### 13.1 测试断言

每项测试记录输入类型、所有者、范围元组、当前性证据、预期抑制、缓存可见性和移交行为。

测试必须断言被禁止数据没有出现在输出和副作用中，而不只是返回错误码。

并发测试应控制 Fence 推进、PermissionEpoch 变化、源查询完成、缓存发布和移交确认的顺序。必须证明陈旧观测不能授权后续发布。

## 14. 消费端符合性与移交义务

符合规范的 F 实现必须从声明的权威接口获取 D/I 证据；使用前验证类型、范围和可比较性；排序/激活前抑制 fenced lineage；返回前重新验证 Working Set/缓存；可见前原子重验缓存填充；从重建快照/尾部排除 fenced lineage；只发出只读建议；不修改 Context 地向 G 移交证据；并如实报告未知结果。

符合规范的 G 消费方必须依据 G 契约独立验证接收证据。F 验证是必要条件，但不会转移 G 权威，也不能替代 G 最终修改检查。

## 15. 实现移交与非目标

后续实现必须在改变行为前阅读 D、I、E、F 和 G 契约。保留现有 memory-runtime crate 边界，不创建独立 lifecycle、activation 或 retrieval crate。

实现报告列出准确变更文件、测试命令、退出码、测试数量和未解决集成依赖。每个生产源码文件仍须低于 1,000 行。

本文件不重建历史 *-v1 原文，且不修改任何 runtime-overview 文件、源码、CI 策略或 Work Item 索引。GAP-01 由本 PR 全新编写的规范及同步更新的治理记录核销。

## 16. 符合性检查清单

- [ ] 明确 GAP-01 溯源；不声称恢复历史原文。
- [ ] D 拥有 CanonicalCommitCursor 和 Forget Fence 值。
- [ ] I 拥有 PermissionEpoch 和授权。
- [ ] F 只拥有 IndexWatermark 和 Runtime 投影行为。
- [ ] G 拥有 ContextVersion 和 Context 修改。
- [ ] AggregateRevision 与 LifecycleEventCursor 保持不同类型。
- [ ] 拒绝跨范围和跨类型比较。
- [ ] 绝不将 IndexWatermark 作为 Forget 完成证明。
- [ ] Retrieval preflight Fail-Closed。
- [ ] Working Set/缓存命中重新验证。
- [ ] 缓存填充在发布时原子重验。
- [ ] Stale Entry 不降级为 Cache Miss 并陈旧回退。
- [ ] ActivationRecommendation 只读。
- [ ] 重建快照和尾部均排除 fenced lineage。
- [ ] Layer-05 到 Layer-06 移交保留证据和 G 所有权。
- [ ] FS-01 至 FS-16 均有可执行证据。

## 17. 证据引用

- 基准：3bb398e6f0df16377dda100061e5544ecfb274d5。
- GAP-01 溯源：docs/governance/documentation-gaps.md。
- 规范游标语义：03-memory-brain/commit-cursor-semantics.md。
- Runtime 集成：05-memory-runtime/runtime-overview.md。
- Working Set/缓存：05-memory-runtime/working-set-and-cache.md。
- Context Fence 当前性消费契约：06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md。
