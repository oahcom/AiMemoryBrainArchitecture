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
    canonical_scope: "Index Healing Authority Refresh and Bounded Cutover Contract"
    canonical_scope_id: "memory-runtime/index-healing-authority-refresh-and-bounded-cutover-contract"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/index-healing-authority-refresh-and-bounded-cutover-contract.md"
---

- Source: [Canonical specification](../../../05-memory-runtime/index-healing-authority-refresh-and-bounded-cutover-contract.md)
- Source revision: d8ec987d9f88446b7517282a51b925d007c11cdb

# Index Healing 权威刷新与有界切换契约

## 1. 文档身份、状态与范围

- 领域：Memory Runtime（05-memory-runtime），Owner F。
- 契约类别：规范性 Runtime 架构规范；设计审查待完成。
- Issue：Layer-05 #3249，IndexHealingController 旧权威隔离活锁。
- 替代裁决（SSOT 仲裁）：本文为 `#3249` 的唯一 Canonical 五状态 SSOT（`Healthy`、`Quarantined`、`CatchingUp`、`ShadowRebuilding`、`Verifying`），正式替代不完整的三状态摘要 `05-memory-runtime/index-healing-authority-refresh-and-cutover-contract.md`（`RT-IH-CUTOVER-001`），并在五状态模型中完整保留 `IH-INV-01`/`IH-INV-02`/`CUTOVER_BUDGET_EXHAUSTED` 失败关闭语义。
- 基准提交：3bb398e6f0df16377dda100061e5544ecfb274d5。
- 实现立场：本文件记录已核实的实现偏差并定义目标契约。本变更修改零个 crates/** 文件。Runtime 实现与回归测试由后续独立授权推进。
- 边界：F 拥有索引修复、投影追平、影子验证与切换。D/I/G 权威不会转移给 F。
- 状态：Under-Review。实现符合性和运行测量仍未验证。

本文件是新规范，不表示当前 Rust 实现已经符合。设计要求、文档门禁通过和实现验收结果属于不同证据类别。

### 1.1 适用范围与非目标

本契约适用于所有在修复后可能具备检索资格的 F 所有索引命名空间和分区。漂移检测、启动对账、显式修复以及切换失败恢复均适用。

本契约不授权：修复期间从陈旧索引提供服务；从本地水位重建上游权威；弱化 D 所有的 Forget 抑制或 I 所有的权限检查；将验证失败当作可重试读取；或为 Controller 创建独立 crate。

### 1.2 规范用语

- MUST / MUST NOT 表示强制不变量。
- SHOULD / SHOULD NOT 表示默认要求，例外必须记录并审查。
- MAY 表示不破坏任何不变量的实现选择。
- 未知或不可用的权威不等同于空权威或未变化权威。

## 2. 已核实源码证据与实现偏差

以下观察固定于上述基准提交，描述已检出实现，不代表对该实现的规范性认可。

### 2.1 五状态定义

源码：crates/memory-runtime/src/index_healing.rs:6-12。

Controller 定义五种状态：Healthy、Quarantined、CatchingUp、ShadowRebuilding 和 Verifying。符合规范的状态模型必须包含全部五种。仅有三种状态的摘要并不完整，不能定义转移关系。

### 2.2 漂移检测提前返回

源码：crates/memory-runtime/src/index_healing.rs:129-145。

方法先验证副本，再检查 Controller 是否已经处于 Healthy。对于非 Healthy Controller，它在将新观测到的权威赋给 self.authority 之前返回 NotQuarantined。

因此，已经 Quarantined 的 Controller 即使观察到按更新权威验证通过的副本，仍可能保留旧权威快照。验证成功并不会刷新已存储权威，因为非 Healthy 提前返回发生在赋值之前。

### 2.3 隔离语义分裂

源码：crates/memory-runtime/src/index_healing.rs:147-156。

quarantine() 改变状态并清除追平/影子载荷，但不接收或刷新权威。quarantine_with_authority(authority) 更新权威后再隔离。这两个入口将一个逻辑转移编码为两个语义不同的操作。调用方可能在未将状态绑定到触发权威时进入隔离。

### 2.4 原子切换失败路径

源码：crates/memory-runtime/src/index_healing.rs:288-333。

atomic_switch 接收 latest_authority。第 315 行在最终副本水位检查失败时调用 self.quarantine()，而不是使用 latest_authority 刷新。

它与 129-145 行提前返回共同形成旧权威活锁：
1. 最终验证观察到权威/水位不匹配。
2. Controller 重新隔离，但保留旧权威。
3. 后续漂移检查观察到副本按新权威验证通过。
4. 非 Healthy 提前返回阻止保存新权威。
5. 后续重试继续使用陈旧 Controller 权威，无法推进。

当重试期间始终保留相同旧权威时，这是一条确定性活锁路径。本 PR 定义状态/权威契约，不声称修复 Rust 实现。

### 2.5 证据边界

源码不能证明生产发生频率、耗时、吞吐量或精确外部触发序列。本规范不推断数值重试预算、延迟阈值或 backlog 上限。这些值必须通过工作负载测量，并由明确的运行责任方确定。

### 2.6 分区可比性实现偏差

源码：`crates/memory-runtime/src/index_healing.rs:364-373`（固定基线）。

当前副本检查使用 `replica.applied_through.value()` 与 `authority.commit_cursor.value()` 比较，并使用 `replica.applied_fence_cursor.value()` 与 `authority.forget_fence_cursor.value()` 比较。这些都是标量 `.value()` 比较。虽然相邻检查会验证分区成员关系并比较 `permission_epoch`，但游标比较本身没有携带并比较完整身份元组 `(authority, epoch, tenant, shard/partition)`。这是只读实现偏差事实，并非声称源码完全没有范围检查。IH-12 要求在对任一游标排序前验证完整身份可比性。

## 3. 单一权威与所有权矩阵

F 消费上游权威，只拥有自己的投影状态。

| 关注事项 | 权威所有者 | F 的职责 | 禁止 F 执行 |
|---|---|---|---|
| 规范提交顺序与游标 | D | 消费有范围且当前的提交位置 | 签发、推进或修复规范游标 |
| Forget Fence 游标/代际 | D | 强制当前性并抑制 fenced lineage | 签发、推断或认证 Fence |
| 权限代际与授权 | I | 重新验证提供的权限上下文 | 签发代际或从缓存推断权限 |
| 源/索引投影与 IndexWatermark | F | 构建、验证、发布并报告进度 | 将投影进度当作源事实 |
| ContextVersion 与 Context 修改 | G | 消费获准的只读引用 | 修改 Context 或宣称拥有版本权威 |
| AggregateRevision / LifecycleEventCursor | 声明的所有者 | 保留类型和范围 | 折叠为通用整数 |

### 3.1 权威元组与单调性

每个权威观测都必须携带足够范围。最低比较身份为 (authority, epoch, tenant, shard/partition)。源契约定义的其他 namespace、schema、stream 或 generation 维度也必须参与。

对于相同范围元组，新接受的权威快照必须遵循源所有者定义的单调规则。较旧或不可比较的观测不得替换较新快照。单调性违规必须保留隔离并报告类型化冲突。不得选择看似更大的标量，也不得使用墙上时钟打破平局。

### 3.2 单一权威槽位

一个 Controller 对其活动范围只有一份有效权威快照。快照身份、epoch 和分区范围属于同一个值，不得拆为可独立变更的影子副本。新范围需要显式受栅栏保护的迁移；不得静默复用旧 Controller。

## 4. 代数状态-载荷模型

实现应当将状态与阶段载荷表示为一个代数值或等价的类型安全标记表示。不得允许状态、shadow、caught-up 和 authority 等独立字段任意组合。

### 4.1 状态不变量

| 状态 | 必需载荷 | 禁止载荷 | 读服务 |
|---|---|---|---|
| Healthy | 已验证权威、已发布索引身份、已提交代际 | 进行中的 shadow、陈旧追平标记 | 允许，仍须 D/I 检查 |
| Quarantined | 最新已接受权威观测、原因与范围 | 可发布 shadow、caught-up=true | 拒绝 |
| CatchingUp | 权威快照、基础水位、有界增量游标、预算 | 已发布为当前的声明 | 拒绝 |
| ShadowRebuilding | 权威快照、基础水位、隔离 shadow 身份 | 对检索可见的 shadow | 拒绝 |
| Verifying | 权威快照、shadow 身份、基础与尾部水位、验证证据 | 未验证的可变发布内容 | 拒绝 |

### 4.2 派生标志与代际

caught_up 必须从追平载荷及水位派生，不是独立事实源。追平载荷缺失或陈旧时，不能同时存在 caught_up=true。

shadow 只存在于 ShadowRebuilding 或 Verifying。在 Healthy、Quarantined 和 CatchingUp 中必须不存在，除非明确将不可发布诊断工件建模为独立的非权威存储。

generation 是已提交发布代际，只在成功线性化时改变。失败尝试、隔离、重建重启和验证重试均不得递增。

### 4.3 单一隔离操作

必须只有一个语义化隔离转移，接收触发权威观测、原因和范围。漂移检测失败与原子切换失败使用同一个操作。

每次因权威观测进入或重入 Quarantined，必须：
1. 验证范围和权威可比较性。
2. 单调接受最新有效权威观测。
3. 仅在新观测较旧或不可比较时保留之前权威，并记录冲突。
4. 使旧 shadow 载荷失效并清除。
5. 清除追平进度及任何 caught_up 表示。
6. 记录类型化原因和受影响范围。
7. 返回前拒绝读服务。

调用方不得通过选择 quarantine() 或 quarantine_with_authority() 决定是否刷新权威。隔离只有一个转移和一份契约。

## 5. 完整五状态转移关系

| 起始状态 | 事件/守卫 | 目标状态 | 必需动作 |
|---|---|---|---|
| Healthy | 漂移、副本无效、权威不确定 | Quarantined | 捕获观测；撤销派生资格 |
| Healthy | 权威与副本有效且未变化 | Healthy | 无操作；保留代际 |
| Quarantined | 接受同范围可比较的新权威 | CatchingUp | 启动范围化快照/追平 |
| Quarantined | 显式有界重试（当前权威重新核验通过） | CatchingUp | 重新核验 D/I 权威、完整范围元组与游标可比性；建立独立新预算；严禁复用旧 shadow 或旧追平载荷 |
| Quarantined | 权威不可用、陈旧或不可比较 | Quarantined | 保持隔离；记录类型化失败 |
| CatchingUp | 基础快照建立 | ShadowRebuilding | 创建绑定快照的隔离 shadow |
| CatchingUp | 预算耗尽或权威推进 | Quarantined | 有效时刷新；丢弃进度 |
| ShadowRebuilding | 权威未变且构建完成 | Verifying | 冻结候选证据与水位 |
| ShadowRebuilding | 构建失败、Fence/权限/范围漂移 | Quarantined | 使 shadow 失效并从权威重启 |
| Verifying | 同一权威下所有最终检查通过 | Healthy | 原子发布；递增代际 |
| Verifying | 权威推进或任一检查失败 | Quarantined | 使用最新有效权威重入；不发布 |
| 任意非 Healthy | 读请求 | 保持原状态 | 拒绝；不回退旧索引 |
| 任意状态 | 进程重启 | 恢复状态或 Quarantined | 服务前重新验证持久权威 |

### 5.1 转移完备性与重试

每个事件都有一个显式转移或显式拒绝。未列出的转移必须拒绝并保持不可读。默认分支绝不能将未知状态强制转换为 Healthy。

重试是推进尝试，不是复用陈旧权威的许可。每次尝试绑定一个权威快照和一个范围。权威变化后，尝试即失效且不得发布。

显式有界重试与第 6.3 节同范围相等权威的幂等刷新存在明确边界：相等权威观测仅原地幂等刷新并保持 Quarantined（不会自动解除隔离），而显式有界重试必须重新核验当前已接受的 D/I 权威、完整范围元组 `(authority, epoch, tenant, shard/partition)` 与游标可比性后，方可携带独立新预算进入 CatchingUp，且严禁复用任何旧 shadow 或旧追平载荷。

## 6. 隔离权威刷新协议

刷新操作是观测驱动隔离的唯一入口。

### 6.1 输入验证

操作接收类型化权威快照、权威身份和 epoch、tenant 与 partition 范围、观测原因以及可选源水位证据。修改状态前必须验证全部必需字段。

权威缺失、范围缺失、分区身份格式错误和 epoch 不可比较均为 Fail-Closed 结果。

### 6.2 顺序与原子性

刷新权威时不得暴露旧 shadow 仍具服务资格的状态。先撤销读取/发布资格，再接受单调权威更新，清除阶段载荷，最后记录 Quarantined。

外部可观察结果必须原子：要么旧 Healthy 状态仍有效（因为未接受漂移），要么 Controller 已隔离且没有陈旧 shadow 可服务。

### 6.3 更新、相等、旧值与不可比较

| 观测 | 必需结果 |
|---|---|
| 同范围且更新 | 接受为最新权威；清除陈旧尝试载荷 |
| 同范围且相等 | 幂等刷新；保持隔离并清除不安全载荷（不自动解除隔离；恢复须经更新权威或第 5 节显式有界重试） |
| 同范围但更旧 | 拒绝回退；保持隔离 |
| tenant/partition 不同 | 拒绝范围替换；保持隔离 |
| authority 或 epoch 不同 | 要求所有者定义迁移；不得按同一流比较 |
| 缺失或未知 | 保持隔离；返回类型化不可用/未知结果 |

## 7. 有界增量追平

修复采用基础快照和有界增量尾部。每次重试不要求无界全量重建。

### 7.1 快照基础水位

快照基础水位标识隔离投影所表示的精确源位置，且属于相同 authority、epoch、tenant 和 partition。

基础水位是快照输入边界证据，不证明尾部已追平、Forget Fence 已满足或权限仍有效。

### 7.2 有界增量尾部

基础快照之后，Controller 消费有界源变更尾部。尾部游标必须按其声明契约连续。缺口、内容冲突的重复事件、无法排序事件或范围变化都会使尝试失效。

### 7.3 强制有界写静默与切流准入栅栏

分区级 **Bounded Write-Quiescence / Cutover Admission Barrier（有界写静默/切流准入栅栏）是强制机制（MUST）**，不是可选预算项，部署策略不得禁用。

Controller 在写入持续进行时执行有界增量追平。当满足以下任一条件时，必须申请分区栅栏：(a) `delta_lag <= L_quiesce`，其中 `L_quiesce` 是可配置静默阈值；或 (b) 有界增量追平达到最大轮次 `K_max`。达到 `K_max` 会强制申请栅栏，不得无限重试，也不得带着无界尾部发布。

栅栏是分区级的，并使用单调递增票据的 FIFO 准入队列。`BarrierRequested` 是入队事件，并获得该分区的下一个票据。这就是 `fair barrier admission`：票据严格按入队顺序授予，不得优先级绕过或超越排队请求。栅栏请求入队后，此后到达的该分区所有写操作以及 D 所有的 `ForgetFence` 推进请求都必须排在该栅栏票据之后；两者均不得插队（禁止写入优先导致的饥饿）。只有在 `BarrierRequested` 之前已经在飞的写操作和 ForgetFence 更新可以先完成；栅栏必须等待所有这些先序操作排空后才能授予。D 仍是 ForgetFence 唯一所有者和签发方；F 可以请求和消费栅栏，但不得签发、在所有者定义队列之外延迟、改写或抑制 D 权威。栅栏不得弱化 I 授权或任何当前性检查。

准入和持有由两个独立时钟约束。`T_admit_max` 从 `BarrierRequested` 入队时开始，仅在所有先序在飞操作完成排空且分区独占准入栅栏获授（`BarrierGranted`）时结束。`T_barrier_max` 从 `BarrierGranted` 开始，在权威复核与最终排空完成、原子切流发布（或中止）已作出决定且独占栅栏释放（`BarrierReleased`）时结束。准入等待时间绝不计入 `T_barrier_max`；已授予栅栏的持有时间绝不计入 `T_admit_max`。

栅栏授予后，Controller 必须刷新最新 D/I 权威证据，排空最后有界连续增量尾部，验证完整 `(authority, epoch, tenant, shard/partition)` 身份，重新检查 ForgetFence 和 PermissionEpoch，并在 `T_barrier_max` 到期前原子执行 `Verifying -> Healthy`。原子发布将已验证 shadow、最新已接受权威和严格递增的下一 `generation` 绑定。栅栏之后排序的写入和权威变更在切流后处理；在提供任何读取前仍须经过正常 D/I preflight 和 Forget 抑制。

### 7.4 单调增量基线与有界耗尽

已验证并持久化的 Snapshot Base 投影必须保持单调，并在普通并发写入期间持久保留。常规写入只推进有界增量尾部，不得无条件丢弃或重建已验证 Snapshot Base。仅当其权威/范围不再有效时才可使基础投影失效，包括影响该投影的 D 所有 `ForgetFence` 或 I 所有 `PermissionEpoch` 推进。

发生此类推进时，Controller 必须 Fail-Closed：失效或隔离受影响谱系及无效 Shadow；从其所有者单调刷新权威；建立新的有界增量尾部；并最迟在 `K_max` 轮内请求强制栅栏。在公平栅栏准入下，即使写入和 Forget 流量持续到达，也能获得有限切流窗口：栅栏授予前排序的更新全部纳入，之后排序的更新位于切流边界之后，并在服务受影响读取前重新检查。

若 `T_admit_max` 或 `T_barrier_max` 任一到期，Controller 必须取消排队请求或释放已持有栅栏，不得发布，必须保持旧权威索引指针不变，丢弃/隔离无效 Shadow，进入 `Quarantined(latest_authority)` 并持续拒绝读取，同时报告类型化 `CutoverBudgetExhausted`，包含分区、lag、轮次、到期的计时器及耗时预算。绝不得将旧投影或部分验证投影作为成功切流回退。假设每个先序在飞操作均有界执行时间且强制执行票据式 FIFO 准入，则排队的切流请求会在 `T_admit_max` 内获授，并在随后至多 `T_barrier_max` 内成功发布或 Fail-Closed 隔离；因此必然在 `T_admit_max + T_barrier_max` 内收敛。启用 healing 前，部署必须发布 `L_quiesce`、`K_max`、`T_admit_max` 和 `T_barrier_max` 的实测值、单位、责任人及回滚行为。

## 8. 双水位验证与线性化切换

### 8.1 独立水位

切换验证快照基础水位（shadow 快照表示的源边界）和增量尾部水位（shadow 已纳入的最后连续变更）。最终检查在相同范围内将尾部与最新源权威比较。两者不得互相替代。

### 8.2 验证前置条件

发布前必须确认 authority identity、epoch、tenant 和 partition 未变化；基础快照有效；增量尾部连续且充分；所有必需分区存在；未违反或复活 D 所有 Forget Fence；I 所有 PermissionEpoch 对读取范围仍当前；候选 shadow 已通过结构/内容验证；切换代际是预期前一代。

### 8.3 线性化点

Verifying -> Healthy 只有一个线性化点：原子发布将已验证 shadow 身份、最新已接受权威和下一代代际绑定到可见索引指针。

成功发布时 generation 严格递增。验证失败、发布中止、隔离或重试时不递增。

读取方只能观察完整上一已发布代际（且仅在 Healthy、权威当前时）或完整新代际。不得观察部分切换指针或未验证 shadow。

### 8.4 切换期间权威推进

若权威在栅栏授予前推进，候选即陈旧：必须 Fail-Closed、不发布、从所有者刷新最新观测，并在有界轮次策略内重试。栅栏授予后，所有者定义的准入顺序固定切流边界；在栅栏内排空最后有界尾部并重新执行全部 D/I 检查。若授予前 `T_admit_max` 到期，则取消排队请求；若授予后 `T_barrier_max` 到期，则释放已持有栅栏。任一超时均保持旧权威指针不变、进入 `Quarantined(latest_authority)`、报告 `CutoverBudgetExhausted` 并拒绝读取。不存在尽力发布近似当前索引的路径。

## 9. Fail-Closed 决策矩阵

| 条件 | 状态/结果 | 读取行为 | 恢复 |
|---|---|---|---|
| 权威不可用 | Quarantined | 拒绝 | 有界重试获取权威 |
| 权威早于已接受值 | Quarantined | 拒绝 | 等待可比较的当前权威 |
| 范围不匹配 | Quarantined | 拒绝 | 显式范围迁移 |
| 分区缺失 | 受影响范围隔离 | 拒绝 | 修复源清单并重启 |
| 水位缺口 | 受影响范围隔离 | 拒绝 | 重建快照或修复连续尾部 |
| Fence currentness 未知 | Quarantined | 拒绝 | 获取 D 权威当前性 |
| Fence 违规/复活 | Quarantined | 拒绝 | 删除 fenced lineage 并重建 |
| 权限代际未知/陈旧 | 受影响授权范围隔离 | 拒绝 | 获取 I 权威权限状态 |
| Shadow 验证失败 | Quarantined | 拒绝 | 丢弃 shadow；有界重启 |
| 预算耗尽 | Quarantined | 拒绝 | 运维策略/后续有界重试 |
| 切换竞态 | Quarantined(latest) | 拒绝 | 刷新并重启 |
| 持久状态不可验证 | Quarantined | 拒绝 | 从权威来源重新对账 |

仅影响一个分区的失败不得在没有显式隔离策略时扩大到无关分区。一个分区通过也不能证明更大范围健康。

## 10. 恢复、持久化与可观测性

持久化状态是恢复提示，不是权威。重启时，接受持久化 Healthy、CatchingUp、ShadowRebuilding 或 Verifying 前，必须向当前所有者来源重新验证存储的权威。

只有当 shadow 的 authority identity、epoch、范围、基础水位、schema identity 和源 lineage 仍有效时才可复用。否则必须丢弃或仅保留为诊断数据。

必需结构化遥测：Controller identity 和分区范围；前后状态；类型化转移原因；非秘密 authority identity 和 epoch；基础/尾部水位；预算名称、配置上限和使用量；shadow identity 与验证结果；前后 generation；发布线性化结果；失败类别和重试资格。

遥测不得输出凭据、令牌、原始私有内容或敏感载荷。日志是诊断证据，不能成为替代权威来源。

## 11. 复杂度降解约束

仅当设计减少可独立变更事实数量时才接受：
1. 一个标记状态拥有阶段载荷。
2. 每次尝试只有一份权威快照。
3. 所有调用方使用一个隔离转移。
4. 每次尝试只有一个 shadow identity。
5. 两个类型化水位描述基础和尾部。
6. 单调 Snapshot Base、有界增量尾部和强制有界切流栅栏共同约束收敛。
7. 一次原子发布推进 generation。
8. 不得使用布尔值重复表达状态不变量。
9. 隔离后不得保留可发布的陈旧 shadow。
10. 重试不得静默复用过期权威。

并行 Controller、第二权威缓存、无界重试循环或独立可变 ready 标志均不满足净复杂度要求。

## 12. 七问工程门禁

| 问题 | 必需证据 |
|---|---|
| Q1：是否只有一个事实源？ | D/I/E/F/G 矩阵和类型化权威元组 |
| Q2：状态空间是否闭合？ | 五状态转移表；拒绝未知转移 |
| Q3：是否 Fail-Closed？ | 完整失败矩阵；只有 Healthy 可服务 |
| Q4：是否有界收敛？ | 单调快照基础 + 有界增量尾部 + 票据式 FIFO 防饥饿栅栏准入（`T_admit_max`）+ 有界独占持有/释放（`T_barrier_max`） |
| Q5：线性化是否明确？ | 单一原子发布点和单调 generation |
| Q6：复杂度是否降低？ | 无重复标志、隔离函数或权威缓存 |
| Q7：是否可验证？ | 覆盖全部转移/失败类别的回归测试与遥测 |

审查者必须用源码或测试证据回答全部七问。“实现会处理”不是证据。

## 13. 验收与回归测试矩阵

以下测试是后续独立授权实现要求。本次仅文档变更不声称这些测试已经运行。

| ID | 场景 | 必需断言 |
|---|---|---|
| IH-01 | Healthy 检测到无效副本 | 立即隔离；拒绝读取；shadow 失效 |
| IH-02 | Quarantined 观察到更新有效权威 | 接受刷新；清除旧 shadow 和追平载荷 |
| IH-03 | Quarantined 观察到较旧权威 | 拒绝回退；保持隔离 |
| IH-04 | 原子切换检测到更新权威 | 不发布；使用最新权威隔离 |
| IH-05 | 刷新后重新追平 | 新尝试使用刷新权威和新基础水位 |
| IH-06 | 增量尾部有缺口或超过预算 | 不发布；有界尝试失效 |
| IH-07 | 重建期间 Fence 推进 | 排除 fenced lineage；丢弃 shadow；拒绝读取 |
| IH-08 | 切换前 PermissionEpoch 推进 | 最终授权 Fail-Closed；不发布 |
| IH-09 | 所有最终检查通过 | 单次原子发布；generation 恰好递增一次 |
| IH-10 | 从持久化中间状态重启 | 重新验证权威；绝不服务未验证状态 |
| IH-11 | 持续写入、ForgetFence 持续推进及准入竞争负载 | 票据式 FIFO 防饥饿准入阻止后续写入/ForgetFence 请求超越已入队栅栏；所有入队前在飞操作均排空；`BarrierGranted` 在 `T_admit_max` 内发生；最终复核/发布成功且 `BarrierReleased` 在 `T_barrier_max` 内完成；`generation` 严格递增且无已遗忘谱系复活。分别强制任一计时器到期，并断言请求取消/栅栏释放、旧权威指针不变、不发布且 Fail-Closed 进入 `Quarantined(latest_authority)`。 |
| IH-12 | 分区可比性使用完整身份 | 仅当 `(authority, epoch, tenant, shard/partition)` 完全匹配时才允许游标排序；单独标量 `.value()` 相等/排序不足以证明可比 |
| IH-13 | 当前有效权威未变时的显式有界重试 | 重新核验 D/I 权威、完整范围元组与游标可比性；分配独立新预算；丢弃任何旧 shadow 或旧追平载荷；在重复重试下可正常进入 CatchingUp 并收敛，遇权限或 Fence 漂移时 Fail-Closed 退回 Quarantined，遇再次预算超时时 Fail-Closed 退回 `Quarantined(latest_authority)` 且零陈旧发布 |

### 13.1 测试质量

每项测试记录精确范围元组、初始状态、触发观测、预期下一状态、载荷失效、发布结果和 generation 结果。

测试必须断言负向行为和成功转移。仅检查错误返回、不检查保留权威与 shadow 资格的测试并不充分。

属性/模型测试应探索事件重排、重复观测、权威回退和重启边界，并保留转移表中的类型与范围规则。

## 14. 实现移交与非目标

后续负责人必须在编辑前阅读本契约及上游 D/I/E 契约；在现有 memory-runtime 边界内实现代数状态/载荷关系；添加 §13 回归覆盖；保留 Fence 和权限检查；报告准确文件、命令、退出码和测试数量；确保每个生产源码文件低于 1,000 行。

本规范不授权源码修改、创建 crate、新建 Runtime 服务或削弱 CI。

既有 Layer-05 规范入口的导航与交叉引用集成（`05-memory-runtime/runtime-overview.md` 及其镜像、`05-memory-runtime/working-set-and-cache.md` 及其镜像，以及 `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` 及其镜像）明确延后为后续 Owner F 协调事项，原因在于上述路径当前分别被并发 OPEN PR `#3046`、`#3246` 与 `#3245` 占用；PR `#3252` 严格保持零路径重叠，且不宣称已修改上述既有入口文件。

## 15. 符合性检查清单

- [ ] 表示全部五种状态和每个转移。
- [ ] 只有 Healthy 可以提供读取服务。
- [ ] 每次隔离都接收并评估触发权威。
- [ ] 权威刷新单调且绑定范围。
- [ ] 隔离使 shadow 与追平资格失效。
- [ ] 追平保留单调且已验证的 Snapshot Base，并消费有界连续尾部。
- [ ] 强制分区票据式 FIFO 写静默/准入栅栏使用 `L_quiesce`、`K_max`、`T_admit_max` 和 `T_barrier_max`，在 `T_admit_max` 到期时取消排队请求、在 `T_barrier_max` 到期时释放已持有栅栏，并为两类超时分别提供可执行测试证据。
- [ ] 栅栏排空时重新验证 D ForgetFence 与 I PermissionEpoch 后再原子切流。
- [ ] 验证 D Fence 与 I 权限当前性。
- [ ] 切换只有一个原子线性化点。
- [ ] 仅成功发布后推进 generation。
- [ ] 切换期间权威推进会触发 Fail-Closed 隔离。
- [ ] IH-01 至 IH-13 均有可执行证据。
- [ ] 本文档没有声称修改源码。

## 16. 变更控制

状态名称、权威所有权、游标可比较性、隔离语义、水位含义、切换线性化或读取资格的变更均属规范性变更，须经 Owner F 和受影响的 D/I/E/G Owner 审查，并保持双语语义一致。

运行预算只有在单位、测量依据、回滚行为和责任人均记录时，才可在不改变状态模型的前提下调整。预算变更不得弱化 Fail-Closed 条件。

## 17. 证据引用

- 基准：3bb398e6f0df16377dda100061e5544ecfb274d5。
- 状态定义：crates/memory-runtime/src/index_healing.rs:6-12。
- 漂移检测：crates/memory-runtime/src/index_healing.rs:129-145。
- 隔离语义：crates/memory-runtime/src/index_healing.rs:147-156。
- 显式重试入口：crates/memory-runtime/src/index_healing.rs:158-170。
- 基线/目标差异——`quarantine_with_authority()`（第 153-156 行）当前直接覆盖 `self.authority`。权威单调接受及拒绝回退/逆转属于本契约规定的目标验收要求，留待后续实现阶段补齐。
- 基线/目标差异——`begin_catching_up()`（第 158-170 行）当前仅检查状态为 `Quarantined` 且 `authority` 存在，随后将状态切换为 `CatchingUp` 并清除 `caught_up`。完整的 D/I 权威重验证、scope 可比性校验、独立重试预算，以及旧 Shadow/catch-up payload 的校验与清理，均属于本契约规定的目标验收要求，留待后续实现阶段补齐。
- 原子切换：crates/memory-runtime/src/index_healing.rs:288-333。
- 上游游标与 Fence 契约仍由各自规范文件所有者负责。
