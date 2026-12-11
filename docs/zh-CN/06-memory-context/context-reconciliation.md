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
    source: "06-memory-context/context-reconciliation.md"
    en: "docs/en/06-memory-context/context-reconciliation.md"
    zh-CN: null
---

# 上下文协调（Context Reconciliation）

- 源规范： [06-memory-context/context-reconciliation.md](../../../06-memory-context/context-reconciliation.md)
- 源版本： 3228579549fea2dfeb3517ce08ba2d89be9bd52b

**Status:** DECIDED 安全顺序；CANDIDATE 工作流实现
**Owner:** Session G
**Related:** INT-P0-02, INT-P0-03, INT-P1-06

需求标识 `CR-01` 是本文档中 1 处 MUST 条款的稳定引用标签，仅作标签用途，不改变规范正文。其他文档 SHOULD 引用 `CR-nn` 而非易漂移的章节号。

## 1. 目标与权威来源

协调（Reconciliation）将期望的 Context 与当前的规范记忆、权限、时效、检索新鲜度及 Adapter 投递现实进行比对，检测漂移并生成新的合法 ContextVersion 或阻断使用。它不修改 Canonical Memory，也不裁决声明真值。

| 信号 | 权威方 | G 侧行为 |
|---|---|---|
| 记忆身份/版本/生命周期 | D 规范权威 | 重新解析精确引用与合格后继 |
| 修订/撤回/Forget | E 事件流 + D/I 状态 | 立即写入墓碑；不等待索引 |
| Entity/Relation 变更 | D | 重新校验受影响引用与路径 |
| 权限/策略撤销 | I | 对逐条记录与投递重新鉴权 |
| 检索完整性/索引水位线 | F | 标记不完整/过期；索引遗漏不等于不存在 |
| Applied/投递证据 | G 记录的 H Adapter 证明 | 比对逐次投递目标与逐会话已应用状态 |

过期索引只是投影问题而非规范权威。若 F 的水位线落后于相关规范事件，标记 `Stale`/`ReconcileRequired`；直接向 D 校验或保守阻断受影响条目。

## 2. 触发类别

规范修订/替代；撤回/Forget；Entity 合并/拆分；Relation 修订/撤回；证据/溯源修订或源不可用；Scope/策略变更；权限撤销；条目过期；Context TTL 或环境/会话关闭；索引滞后或检索截断；投递缺口/拒绝；Adapter 重启/能力变更；超时/迟到 Applied ACK；周期性审计。

## 3. 状态区分

- **Stale**：已知源、索引、策略或投递水位线偏离上次协调基线。
- **ReconcileRequired**：存在具体事件/引用/权限/投递缺口需要运行协调；不安全的受影响条目在结果落定前阻断。
- **Reconciled**：针对声明的水位线/作用域完成一次运行，受影响引用均已有效、替换、移除或显式标记未解决/阻断。该状态为单次运行结果，不是永久 Context 生命周期状态。
- **Blocked**：无法确立授权、Forget、Scope、完整性或规范合格性。
- **Closed**：Context 生命周期终态；协调仅可执行受治理的清理/审计，不得重新激活。

成功运行后 Context 生命周期可为 `Active`。`Reconciled` 运行记录须独立保存，不得加入 Delivery 或 Entry 生命周期。

## 4. 协调算法

1. 持久化触发 ID、源水位线、受影响引用、Scope 提示、时间戳与关联键。
2. 仅按规范 ID 与环境/任务/Agent Scope 精确解析 Context；严禁宽泛名称匹配。
3. 在高开销工作之前，对 Forget、撤回、撤销或非法环境身份立即安装持久化 deny/tombstone。
4. 加载 Context head、不可变快照、待执行 ChangeSet/投递与 Adapter/会话证明。
5. 在当前策略纪元下重新鉴权主体、Context、每条 Memory/证据/渲染引用及目标 Adapter。
6. 经 D 解析规范 Memory ID/版本、生命周期、后继/替代/撤回状态、Claim/Entity/Relation 与溯源。
7. 比对 E 事件与 F 索引水位线；检测延迟/截断。索引缺失结果不等于删除。
8. 对逐条目分类：`Valid`、`StaleRevision`、`Retracted`、`Forgotten`、`PermissionRevoked`、`Expired`、`ScopeMismatch`、`SourceUnavailable`、`Superseded`、`ConflictChanged` 或 `Unknown`。
9. 规划补偿：更新至已校验后继、替换、移除/过期、压缩、延后或阻断。严禁以首选声明静默替换争议声明。
10. 基于当前 Base Version 原子提交 ChangeSet；CAS 失败时重载并重算。
11. 取消/替代待投递任务，发送最新 Snapshot/Delta，必要时请求 Adapter 清理，收集逐目标结果。
12. 记录水位线、授权纪元、已检引用、操作、未解决缺口与投递证据；仅针对声明的 scope/watermark 标记运行 `Reconciled`。

## 5. Forget 与撤销协议

### 立即逻辑失效

收到 Forget 时，G 必须：
- 按规范记忆身份/版本族与受影响 Scope 持久化 deny tombstone；
- 立即使匹配条目在读取/规划/投递中失效，即使历史不可变快照仍包含该引用；
- 取消/替代包含目标的待执行 ChangeSet 与投递；
- 按 Scope + 记忆引用 + 策略/Forget 纪元失效 Snapshot/Delta 物化与缓存；
- 阻断包含目标的投递产生新的 Applied 确认；
- 为每个可能已接收目标的 Adapter/会话创建清理/隔离请求。

在投递前与 Adapter 应用边界处必须执行墓碑检查。历史快照仅用于审计，严禁作为当前状态提供服务。

### Adapter 状态与离线行为

按目标 Adapter/会话跟踪：**pending**、**confirmed**、**failed**、**unknown**。
- `pending`：已请求/需要清理但尚未获证明。
- `confirmed`：Adapter 在声明能力范围内证明已从托管区与本地托管缓存移除/隔离目标。
- `failed`：Adapter 无法清理或校验失败；保持阻断并重试/升级。
- `unknown`：离线、超时、ACK 丢失或可见性不足。

离线 Adapter 保持 `unknown`/`pending`。重连时先鉴权、重新解析 Scope、获取最新 Forget/撤销纪元、丢弃过期缓存 Snapshot/Delta、应用安全替换 Snapshot/清理集，然后提交证明；协调完成前严禁复用缓存 Context。

### 完成边界

仅当无活跃/待执行 Brain Context/Delivery 可暴露目标且每个已知 Adapter/会话确认清理/不可访问时，G 方可报告 Context 侧传播完成。`unknown` 或 `failed` 目标须保持显式异常；不得宣称全局完成。历史留存由 I 治理。G 不能宣称外部模型/供应商物理擦除，也不能擦除已被先前推理处理的 token。I 拥有规范 Forget 完成与外部边界声明权。

## 6. 部分失败与索引不完整

协调是可恢复 Saga，结果按 Context 与 Adapter 会话独立记录。重试使用触发 ID + Scope + 目标水位线 + 载荷哈希。失败阶段保留墓碑；任何重试不得复活已阻断条目。

F 提供水位线、完整性、截断与不确定性。若不完整/未知，保留覆盖缺口、不推断不存在、直接向 D 校验既有条目、在水位线追平后调度重检，并在可能缺失必需覆盖时标记充分性不完整。

## 7. 审计与决策

审计触发器/来源/水位线、Context ID、允许范围内的规范引用、策略纪元、受影响 Adapter 会话、墓碑纪元、分类结果、操作、ChangeSet/版本 ID、Delivery ID、确认回执与未解决失败。严禁仅为证明清理而记录记忆明文。

- **DECIDED**：D 保持规范权威；索引为投影；Forget/撤销墓碑立即胜出；协调期间及投递/应用前重新鉴权。
- **CANDIDATE**：事件驱动失效加周期性水位线扫描。
- **TO_VALIDATE**：扇出、传播延迟与重连收敛。
- **OPEN**：规范 Forget 证明（I）；事件/水位线 Schema（E）；完整性（F）；Adapter 清理证明（H）。

## 8. Phase 3.5 ForgetFence、类型化清册与目标证据对齐

### 8.1 权威与游标分离

G 消费但不创建或重定义以下外部权威游标与标识：
- D：`ForgetOperationId`、`ForgetFenceCursor`/`Generation`、`CanonicalCommitCursor`、`ProducerRegistryVersion`、`ProducerRegistrationSequence`/`HighWater`、依赖清册与 D 屏障回执；
- I：`PermissionEpoch`、`ProducerDomainInventoryEpoch`、`TargetInventorySeal`、`TargetId`、必需动作、目标状态、`PolicyException` 与 Global Forget Completion；
- F：逐索引/逐分区 `IndexWatermark` 及完整性/截断证据；
- H：`CapabilityEpoch` 与动作级 Adapter ACK 证据；
- G：`ContextVersion`、`ChangeSet`、`DeliveryId` 与尝试标识。

以上均为独立权威的类型化不透明引用，严禁跨权威取最大值、数值比较、算术运算或类型折叠。

### 8.2 G 派生生产者注册与屏障参与

G 是 Context 成员/物化、ChangeSet、快照、增量与投递意图的已注册派生生产者。在排队、租约、执行或解引用受保护规范内容前，G 向 D 注册生产者类别与稳定 `ProducerWorkItemId`。所有派生 Context 制品在可见前向 D 注册完整依赖，并遵循 `RegisterDerivedDependency` 与 `PublishDerivedIfFenceCurrent` 语义契约；若 D/Storage 无法提供原子/可恢复门禁，G 保持制品私有且不创建可发送投递。

### 8.3 Forget 立即抑制与 Context 失效

当 D 安装覆盖记忆身份或祖先血缘的 `ForgetFence` 时，G 在高开销协调前立即安装 deny tombstone：阻断活跃读取/规划与新纳入；失效受影响暂存 ChangeSet 与私有/待处理物化；取消/替代 Prepared/Delivered 投递并阻断迟到 Applied 晋升；按 Scope + 血缘 + D 围栏 + I 纪元失效快照/增量/压缩制品/缓存；仅经完整 D 依赖注册与最终发布门禁提交安全替换版本；为 I 封装清册输出 G 目标证据并请求 H 独立清理；旧不可变版本仅按 I 留存规则作非服务审计历史。

### 8.4 来自 G 的 I 目标证据

I 拥有 `TargetId` 与 `TargetInventorySeal`。G 仅报告自身受控动作，不得用 G 投递取消宣称 H 缓存清除或用 G 快照失效宣称 F 索引清理/外部擦除/全局完成。I 独立裁定目标状态（`Pending`/`Confirmed`/`Failed`/`Unknown`/`PolicyException`）。

### 8.5 Adapter ACK 与离线重连

H ACK 类别严格区分：`SUPPRESSED`、`LOCAL_BUFFER_CLEARED`、`LOCAL_CACHE_PURGED`、`QUEUED_DELIVERY_CANCELLED`、`FAILED`、`UNKNOWN`、`UNSUPPORTED`，拒绝泛化“已清理/已删除”回报。离线 Adapter 保持 `Pending`/`Unknown`，重连后须先完成鉴权、刷新 I `PermissionEpoch` 与 D `ForgetFence`、抑制清理本地过期状态并上报动作级证据，再向 G 查询权威状态并拒绝旧 Snapshot/Delta。

### 8.6 协调完成边界

G 仅在无活跃/待执行 G 制品/投递可暴露目标且全部已知 G 目标切片具备合格证据时报告 Context 侧传播完成，不宣称全局 Forget 完成。

### 8.7 类型化协调输入

协调运行记录观测到的精确类型化向量（D/I/F/G/H 独立游标），严禁折叠为单一新鲜度整数；任一必需权威未知、过期或有缺口时，受影响引用保持 `Blocked`/`Unknown`。

## 9. Phase 3.5 — 重连契约、并发与一致性

### 9.1 规范重连契约（H 执行线协议/Adapter 顺序；G 提供权威 Context 状态）

**CR-01** — 重连 MUST 被视为全新的授权与协调边界，而非上次本地会话的延续。

1. H 认证传输并绑定 Adapter/Agent/Runtime 实例与会话、签发者、受众与类型化 `ScopeRef`。
2. H 协商协议/Schema 与能力集，建立最新 `CapabilityEpoch`。
3. H 获取权威最新 I `PermissionEpoch` 与精确受众/Scope/Context 的动作级授权。
4. H 获取权威最新 D `ForgetFence`（G 永不以缓存围栏充当权威）。
5. H 持久化抑制标记并清理托管区/缓冲/缓存/本地排队投递；G 独立写墓碑并取消/替代待执行投递。
6. H 上报动作级 ACK 证据；G 关联存储；仅 I 裁定是否满足清册目标。
7. H 向 G 查询权威 Context head、精确目标与投递账本。
8. G/H 拒绝任何旧于当前目标版本的 Snapshot、含墓碑/围栏/未授权血缘的 Snapshot，以及 BaseVersion 失配或 TargetVersion 已替代的 Delta。
9. 连续性/版本链/围栏/权限纪元未知或有缺口时，H 仅在完成抑制与授权门禁后请求全量最新 Snapshot，不重放旧队列载荷。
10. 应用前及最终推理提交时，H 再次复核 `PermissionEpoch`、`ForgetFence`、ContextVersion/投递状态、过期/替代与 `CapabilityEpoch`。
11. H 仅应用最新授权托管区并分别输出 Delivered、物化与最终请求 Applied 证据；G 仅在校验 `context-versioning.md` §14.3 映射后标记 `Full Applied`。
12. 任一权威状态不可用、不可比较、过期或有缺口时，受保护记忆保持阻断且结果为 `Unknown`/`Pending`。

### 9.2 旧 Snapshot/Delta 防复活

Snapshot 与 Delta 均须校验精确版本、摘要、Scope、当前 `PermissionEpoch` 与 D 围栏；同 `DeliveryId + AttemptId + digest` 幂等返回，同标识异摘要冲突拒绝；被 Forget/撤销/变更/替代/过期作废的尝试永不可重放；墓碑按来源血缘/Scope 持久化并跨重启与重建存活。

### 9.3 并发与故障矩阵（`G-CON-01..14`）

| ID | 竞态/故障 | 线性化 / 胜出规则 | 必需结果 | 证据 |
|---|---|---|---|---|
| G-CON-01 | 重复 ChangeSet | Principal+Context+family+idempotency key；payload hash 裁决 | 同哈希返回原结果；异哈希拒绝 | 键、主体、Context、规范哈希、原结果 |
| G-CON-02 | 重复 ACK | Adapter+Delivery+Attempt+ACK 身份；摘要裁决 | 同摘要幂等；异摘要冲突；无二次晋升 | ACK 身份/摘要、原结果、Adapter/会话 |
| G-CON-03 | 乱序 ACK | 逐尝试状态 + 可信事件序号与失效顺序 | 旧 ACK 仅作历史；严禁覆盖新尝试/当前 head | 尝试 ID、序号、观测时间、目标版本 |
| G-CON-04 | Context 更新 vs 投递 | 投递绑定不可变 TargetVersion；commit/head CAS 串行化 | 更新先胜则旧投递替代；投递先准备则最终门禁复检并中止过期目标 | 基线/目标版本、CAS 结果、投递状态、门禁回执 |
| G-CON-05 | Forget vs 投递 | D 围栏 + 最终 D 发布门禁为权威；墓碑立即拒绝 | 围栏先于可见/应用则制品保持私有且投递取消；已提交则保留历史并失效当前使用 | ForgetFence、生产者/依赖回执、可见决议、投递/尝试、最终边界 |
| G-CON-06 | 权限撤销 vs Applied | 最终提交边界的 I PermissionEpoch/授权裁决 | 撤销先于边界则无 Full Applied；有效提交先于撤销则保留历史并失效当前使用 | 新旧 PermissionEpoch、决议引用、边界 ID/时间、证明 |
| G-CON-07 | 重连 vs 旧投递重放 | 重放前执行 H 新鲜鉴权/围栏/能力 + G 权威 head 查询 | 抑制与取消优先；拒绝过期尝试；仅允许最新目标应用 | 会话/CapabilityEpoch、PermissionEpoch、ForgetFence、当前版本、拒绝记录 |
| G-CON-08 | 本地应用后 ACK 前崩溃 | 无 ACK 不作任何方向证明 | 保持 Unknown 直至精确请求/会话证据协调完毕 | 本地持久化尝试记录、请求 ID、防重放身份、恢复查询 |
| G-CON-09 | 写墓碑后重建前崩溃 | 高开销工作前墓碑已持久化 | 受影响条目保持阻断；重试基于当前安全引用重建新版本 | 墓碑回执、新旧版本、触发与工作 ID |
| G-CON-10 | D 围栏/权限权威不可用 | 不接受任何缓存权威作为当前值 | Fail-Closed；禁止受影响血缘的新发布/投递/应用 | 权威查询失败、过期令牌标记、阻断动作 |
| G-CON-11 | F 水位线滞后/截断 | F 完整性为独立输入；遗漏不等于删除 | 标记 Stale/ReconcileRequired；直接 D/I 校验或阻断；不压缩未知覆盖 | 逐索引/分区水位线、完整性/截断标志 |
| G-CON-12 | 投递期间 CapabilityEpoch 变更 | 动作边界的 H 能力/会话绑定 | 旧尝试不可继承新能力；替代/重协商并建新尝试 | 新旧能力纪元、尝试 ID、协商集 |
| G-CON-13 | Scope 变更与投递竞态 | 最终门禁的 I 当前授权与精确 B ScopeRef 绑定 | 旧作用域投递阻断；新作用域须重新解析并生成新版本/投递 | 新旧 ScopeRef、PermissionEpoch、作用域指纹、门禁结果 |
| G-CON-14 | 围栏后迟到派生制品 | D 注册屏障/依赖账本与最终发布门禁 | 关闭屏障后禁止可见；未知注册/原子性保持 OPEN 并阻断发布 | ProducerWorkItemId、注册序号、围栏、依赖回执、终态处置 |

重要实现限制：在 D 与 Storage/Consistency 定义并证明原子注册/围栏/可见性边界前，G 仅规定胜出规则，不宣称可执行；仅 G 本地检查后独立写 head 不足。

### 9.4 一致性矩阵（规范用例；NOT RUN）

| ID | 初始状态 | 输入 | 状态转换 | 预期结果 | 禁止结果 | 必需证据 |
|---|---|---|---|---|---|---|
| G-CF-01 | v7 活跃；条目 M@r1 有效；投递为 Prepared | D 围栏覆盖 M 血缘 | 条目→Forgotten/阻断；v7 停止服务；尝试→Superseded | 经门禁校验重建后的新安全版本排除 M | v7 或旧 delta 仍可发送 | 围栏、血缘匹配、墓碑、版本与投递 ID |
| G-CF-02 | v7 已应用至会话 S1 | I 撤销权限纪元 P1→P2 | 条目阻断；已应用引用→AuthorizationStale | 后续请求不再使用 P1；重建前重新鉴权 | 因 TTL 尚未到期而仍将 P1 视为当前有效 | 纪元、决议、会话、失效记录 |
| G-CF-03 | v7 包含 M@r1 | D 报告规范后继 M@r2 | 条目→StaleRevision/Superseded；协调仅在校验通过后创建 v8 | 若符合资格，通过新 ChangeSet 加入精确 r2 | 将 r1 隐式浮动至最新版本 | D 解析结果、新旧引用、ChangeSet 与版本 |
| G-CF-04 | v7 作用域指纹为 A；投递为 Prepared | 作用域绑定变更为 B | 条目/投递保持阻断，等待 I/B 解析 | 仅在通过新作用域鉴权后生成新版本/投递 | 在 B 中复用绑定于 A 的投递 | 作用域引用、指纹、PermissionEpoch、门禁记录 |
| G-CF-05 | v7；F 索引水位线滞后于所需规范位点 | 检索返回不完整/截断结果 | Context→Stale/ReconcileRequired | 直接校验既有引用；记录覆盖缺口 | 推断缺失候选意味着已删除或不存在 | 逐分区水位线与完整性标志 |
| G-CF-06 | 投递 D1 为 Delivered；无最终请求证据 | 仅收到传输回执 | Delivered 保持为 Delivered/Unknown | 不更新 Applied 指针 | 将 Delivered 晋升为 Applied | H 传输 ACK 及缺少 C 最终边界证据的记录 |
| G-CF-07 | D1 已被 D2 替代；D1 ACK 迟到 | 收到有效的旧 Applied ACK | D1 仅作为历史证据；当前指针保持为 D2/空 | 不发生回滚；D2 状态不变 | D1 成为当前 Applied | ACK 身份、目标版本、失效顺序 |
| G-CF-08 | Adapter 离线且持有旧 Snapshot S7 | 围栏与权限纪元推进后重新连接 | Offline→Unknown；重连门禁→清理/抑制→查询当前 head→获取新 Snapshot | 仅允许当前已授权的新快照应用 | 在新鲜权威校验前重放 S7 | 会话、纪元、围栏、当前 G head、过期拒绝记录 |
| G-CF-09 | 同一 ChangeSet 键/哈希已提交 | 收到重复的相同载荷 | 返回原始已提交结果/版本 | 仅发生一次 head 推进 | 生成第二个版本或重复副作用 | 幂等键/哈希、原始结果 |
| G-CF-10 | 同一 ChangeSet 键但载荷已变更 | 重复键携带不同规范化哈希 | 拒绝并返回 IDEMPOTENCY_KEY_REUSE | head 保持不变 | 将变更后的载荷当作重试接受 | 主体、Context、键、新旧哈希 |
| G-CF-11 | ACK 身份已记录 | 收到重复的相同 ACK 摘要 | 返回既有结果 | 不产生重复的 Applied 记录 | 重复计入证据 | ACK ID/摘要、既有结果 |
| G-CF-12 | ACK 身份已记录 | 相同身份但摘要不同 | 冲突/隔离（quarantine） | 不进行状态晋升 | 按最后写入胜出（last-write-wins）覆盖 | ACK ID、两份摘要、安全事件 |
| G-CF-13 | 投递为 Prepared；发送前 Context head 已推进 | 并发 Context ChangeSet 提交 | 旧投递→Superseded；准备新目标 | 不发送过期数据；新目标获得新投递 | 仅凭先前准备结果发送旧快照 | CAS、head 版本、投递状态 |
| G-CF-14 | 投递为 Prepared；可见性门禁前 D 围栏已安装 | Forget 与发布发生竞态 | 暂存制品保持私有；不推进 head 且不发送 | 中止/隔离并执行协调 | 依据围栏前本地检查执行发布 | D 围栏、注册/依赖回执、最终门禁结果 |
| G-CF-15 | 最终推理尚未提交；I 撤销权限 | 权限撤销与 Applied 发生竞态 | 不产生 Full Applied；尝试处于阻断/Unknown/Rejected | 重新鉴权或省略受管区域 | 应用过期 ALLOW 或晋升后续 ACK | PermissionEpoch、决议、边界证据 |
| G-CF-16 | 最终请求已以有效 P1 提交；随后发生 P2 撤销 | 历史 Applied ACK 到达 | 保留历史 Applied；当前使用引用标记失效 | 后续不再在 P1 下复用 | 擦除历史记录或宣称当前仍具授权 | 提交时间、P1/P2、最终边界、失效记录 |
| G-CF-17 | Adapter 持有当前会话但 CapabilityEpoch 变更 | 旧尝试的 ACK 到达 | 旧尝试保持历史/Unknown；新能力需创建新尝试 | 不继承 Full 覆盖 | 使用新能力升级旧尝试 | 新旧纪元、会话、尝试 ID |
| G-CF-18 | 重连期间 D/I 权威不可用 | Adapter 请求当前状态 | 重连保持阻断/Unknown | 不应用 Snapshot/Delta | 信任最后一次缓存的围栏/权限 | 权威故障记录、过期令牌标记、阻断动作 |
| G-CF-19 | Remove 操作已在 G 提交 | 旧 Snapshot/Delta 重放包含已移除条目 | 重放被拒绝/替代；墓碑继续保留 | 新版本保持权威 | 将 Remove 解释为 Canonical Forget 或复活成员关系 | ChangeSet op=Remove、版本、重放 ID 与拒绝记录 |
| G-CF-20 | G 为 I 封存清单输出目标证据 | I 评估全局 Forget | G 证据仅覆盖已声明的 G 目标切片 | I 独立评估全部目标类别 | G 宣称 H/F/外部/备份已完成 | I 提供的 TargetId/封存印记、动作、Context/投递证据、缺口 |

这些是规范性设计夹具，并非已执行的测试结果。判定 PASS 需要可执行测试 ID、夹具、环境、预期/实际结果、可复现制品与 Owner 签字。

### 9.5 OPEN 事项与归属

| ID | OPEN 事项 | 归属 / 依赖 | 关闭前 G 侧安全行为 |
|---|---|---|---|
| G35-O-01 | D 生产者类别/工作项注册与围栏安装线性化；持久化回执与崩溃/重试语义 | D + E + Storage/Consistency | 保持派生工作私有；若无法证明门禁则禁止公开 head 推进或投递 |
| G35-O-02 | 将 D 依赖注册 + PublishDerivedIfFenceCurrent 与 G Context 可见性耦合的原子/可恢复边界 | D + Storage/Consistency + G | 禁止独立的 G 本地先检查后发布 |
| G35-O-03 | B ActorRef/ScopeRef 精确类型与 I Principal/issuer 映射 | B + I + H | 遇到未解析身份/作用域时 Fail-Closed；将精确类型引用保持不透明 |
| G35-O-04 | C 最终请求证明 schema/profile 与可执行证明层级 | C + H | 仅当所有 C/H 谓词均可验证时才认定 Full Applied；否则为 Partial/Bypassed/Unknown |
| G35-O-05 | H ACK 线缆协议 schema、能力覆盖与完整性 profile | H + I + G | 存储特定动作证据；禁止泛化的“cleared”晋升 |
| G35-O-06 | F 规范抑制、逐索引水位线与当前 head 下的完整性/截断契约 | F + D + G | 禁止由索引遗漏推断不存在；直接校验或阻断 |
| G35-O-07 | I PermissionEpoch 域/连续性与撤销传播保证 | I + 所有消费者 | 未知/存在缺口/离线的纪元阻断受保护操作 |
| G35-O-08 | 存储实现、恢复、故障注入与跨模块可见性门禁证明 | Storage/Consistency + D/G | 仅限规范定义；不宣称实现一致性 |
| G35-O-09 | Snapshot/delta 摘要规范化与留存/不可重构审计策略 | G + H + I | 仅将摘要用于完整性校验；不为证明而留存任何已遗忘明文 |
| G35-O-10 | 混合安全/阻断目标下的逐条目投递与部分覆盖语义 | G + H + C | 默认原子全区域应用或拒绝；Partial 永不等同于 Full Applied |

### 9.6 一致性处置声明

状态：**CONTRACT SPECIFIED / IMPLEMENTATION AND EXECUTION NOT VERIFIED**（契约已规范化 / 实现与执行未验证）。本更新仅定义 G 侧状态与证据预期，不证明 Adapter 行为、D/Storage 原子性、C 最终边界可观测性、F 抑制、I 策略闭环、物理擦除或全局 Forget 完成。

- **CM19-05 规范性配套契约（`#3765`）**：字段级 11 类漂移优先级矩阵、可恢复 CAS-Rebase 协调 Saga 检查点信封、`G-CON-01..07` 线性化谓词与 `GATE-CM19-05-01..06` 详见 [context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md](context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md)。
