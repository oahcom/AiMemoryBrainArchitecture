---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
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
      last_verification_note: "规范性架构目标；实现与崩溃注入一致性验证仍待后续完成。"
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
    canonical_scope: "Owner-D logical authority, ConflictSet lifecycle, Intent/Lease, and complete Forget T1 propagation"
    canonical_scope_id: "memory-brain/conflict-set-forget-propagation"
    canonical_scope_keywords:
      - conflict-set
      - forget-propagation
      - canonical-commit-cursor
      - intent-lease
      - typed-supersedes
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/conflict-set-forget-propagation-contract.md"
    en: "docs/en/03-memory-brain/conflict-set-forget-propagation-contract.md"
    zh-CN: null
---

# ConflictSet 与 Forget 传播契约

- 版本：1.0.0-draft
- 状态：**Draft / 规范性架构目标**
- 源规范：[规范性原文](../../../03-memory-brain/conflict-set-forget-propagation-contract.md)
- 源版本：50679c4d3d8391931b26ac66424eb4784bd325bf
- 范围：逻辑权威、ConflictSet 语义、Intent/Lease 与 Forget T1 传播；不声称实现已符合。
- Issue：#3248 与 #3118 的逻辑权威部分。

## 1. 目的与权威边界

本契约收敛 #3248 与 #3118 跟踪的逻辑缺口。Owner D 是 `CanonicalCommitCursor`、`ForgetFence`、`ConflictSet` 状态及转换、逻辑 `Intent/Lease` 的唯一权威。Owner I 仍是授权、`PermissionEpoch`、全局政策及 Global Forget Completion 的权威；MUST NOT 发行或拥有 Forget 围栏、规范提交游标、ConflictSet 决策或逻辑租约结果。存储适配器仅持久化并执行 D 发行的值，严禁自行铸造、重解释、降低或独立推进这些值。存储回执只证明本地持久性。

ForgetFence 权威边界已由 AID-2026-089（PR #1232，合并提交 d914e8a1f8a1ba24c21c41a9249489d544388185）确立：D 是 ForgetOperation 身份／状态及 ForgetFence Generation／Cursor 的唯一逻辑签发方；Storage 本地 Fence 行是源自 D、可重建的投影；I 负责授权、全局政策与 Global Forget Completion。canonical-memory-store.md §17 中历史性的 Owner-I Fence 归属表述已在本 PR 基线之前被取代；当前 §17 不赋予 I Fence 签发权。本 PR 不修改 canonical-memory-store.md 或 memory-lifecycle-manager.md；这两个文件均保持不变。memory-lifecycle-manager.md 中现存的失效相对链接明确延期，因为修复必须同步协调 scripts/ci 基线变更，超出本 PR 范围。

`CanonicalCommitCursor` 由 D 发行，在声明的流/分区范围内严格单调，并标识规范提交顺序。时间戳、存储引擎行标识、本地序列、租约 epoch 或存储回执均 MUST NOT 替代它。`ForgetFence` 由 D 发行，并在其精确目标/范围键内单调；不同范围不可比较。

## 2. 逻辑 Intent/Lease 状态机

Owner D 仅定义并裁决由 D 所拥有的规范提交/发布 Intent 与 Lease 状态机。Owner E 继续拥有编译器工作状态，包括 compiler work items、attempts、执行租约、重试、DLQ 与 replay 状态；`AttemptId`、`LeaseId` 和 `DerivationRunId` 仍是 E 所有的执行身份。对于适用的规范 Intent/Lease 转换，E MUST 仅适配 D 授权的转换，且 MUST NOT 复制、分叉或独立裁决 D 的规范状态机。下文的 `lease_epoch` 仅属于一个不可变的 D 所有规范 `intent_id`，首次租约前从 0 开始，每次成功获取 D 所有的租约严格递增 1。

| 起始状态 | 目标状态 | 唯一权威与守卫条件 |
|---|---|---|
| `PENDING` | `LEASED(epoch)` | D 授予首次合格租约；持久化 epoch 1 与 D 发行的逻辑租约截止时间。 |
| `PENDING` | `ABORTED` | D 在恢复期间显式中止孤儿意图，或按授权取消请求中止。 |
| `PENDING` | `EXPIRED` | D 恢复流程仅在持久化的待认领截止时间加宽限窗口之后，才可使孤儿意图过期。 |
| `LEASED(epoch)` | `COMMITTED` | D 通过原子 CAS 接受提交；必须匹配 `intent_id`、状态、精确 `lease_epoch`、`request_digest`、绑定的 I 发行授权决策引用及绑定的 `PermissionEpoch`；并且必须在同一提交线性化边界独立重新验证 I 授权对精确 actor/scope/operation 仍然有效且为当前授权，同时确认绑定的 PermissionEpoch 仍为当前值，且 D 逻辑时间仍严格早于租约截止时间。未知、过期、已撤销或无法验证的 I 状态 MUST fail-closed。 |
| `LEASED(epoch)` | `ABORTED` | D 显式中止当前尝试；持有者不得自行宣称该转换。 |
| `LEASED(epoch)` | `EXPIRED` | D 恢复流程仅在租约截止时间加宽限窗口之后，才可标记该尝试过期。 |
| `EXPIRED` | `LEASED(epoch+1)` | D 仅在先前截止时间加宽限之后授予新租约；新 epoch MUST 严格大于已过期 epoch。 |
| `EXPIRED` | `ABORTED` | D 显式终止已过期意图；之后不得重新获取租约。 |
| `COMMITTED` 或 `ABORTED` | — | 终态；不允许任何后续转换。 |

每个规范提交 Intent 都 MUST 绑定一个 I 发行的授权决策引用，以及该授权决策获准时所依据的 PermissionEpoch。在 `LEASED(epoch) → COMMITTED` 线性化边界，D MUST 针对精确的 actor、scope、operation 与 request digest，独立重新验证 I 当前授权决策及 PermissionEpoch；如果先前有效的决策或缓存 epoch 已过期、被撤销、状态未知或无法验证，则 MUST NOT 继续使用。D 租约有效性与 I 授权有效性是彼此独立的强制守卫；其中一个成功绝不代表另一个也成功。

只有精确持久读回确认相同 intent、摘要、提交身份与 epoch 后，重复提交才返回 `ALREADY_COMMITTED`。陈旧 epoch 必须确定性返回 `LEASE_FENCED`；epoch 匹配但已超过截止时间时返回 `LEASE_EXPIRED`；其他所有非法转换返回 `INVALID_INTENT_TRANSITION`。即使调用方重试，`COMMITTED` 与 `ABORTED` 仍为终态。

### 租约时钟权威与有界偏差宽限

D 发行并拥有持久单调逻辑租约时钟。每个 `PENDING` 认领截止时间与 `LEASED` 租约截止时间均以该 D 时钟域中的 `lease_deadline_tick` 持久化，并同时记录时钟域/锚点代次。持久逻辑时钟下界在进程重启或恢复后 MUST 永不回退。当前逻辑 tick 的比较及截止时间裁决由 Owner D 完成并授权；持久化引擎或 Owner E 均不得裁决。本地墙钟、墙钟时间戳、没有 D 持久锚点的进程内单调计数器、存储引擎行标识 或调用方提供的时间 MUST NOT 用于判断过期。

`clock-skew grace window` 固定且有界：在 D 逻辑时钟域中 `G = 5 seconds`；MUST NOT 动态延长或视为无界。该宽限值同时是节点间允许的最大时钟偏差；若观测到或无法证明偏差不超过 `G`，MUST fail-closed，且 MUST NOT 据此触发过期或租约接管。在 `deadline + G` 之前及恰好等于该值时，任何恢复工作者均不得将旧尝试转换为 `EXPIRED`，也不得获取替代租约。只有 `now_D > deadline + G` 才允许重新租赁 `EXPIRED → LEASED(epoch+1)`。但旧持有者在 `deadline` 时刻及之后已不得提交（宽限期只延迟接管，不延长提交权限）。若 D 无法证明其持久单调时钟锚点连续，则必须 fail-closed 暂停过期与重新租赁，直至重新建立锚点。持久化引擎仅持久化 D 发行的截止时间/锚点值并执行 D 的 CAS 决策；MUST NOT 使用本地时钟推导截止时间。

转换由 D 权威通过 `(intent_id, state, lease_epoch, request_digest)` 比较并交换保护。陈旧持有者 MUST 收到上述确定性 fencing 错误且 MUST NOT 提交。物理行、索引与恢复标记只是 D 决策的投影。

## 3. ConflictSet 身份与唯一规范状态空间

`ConflictSet` 包含稳定不透明 ID、租户/范围、规范成员 ID、证据摘要、决策溯源及 D 发行的单调修订号。成员为集合：重复成员、未知成员、跨租户成员与悬空引用均拒绝。每项决策绑定精确排序后的成员集合及证据摘要；任一变化都会使决策证明失效。

唯一规范状态如下：

| 规范状态 | 含义 | 确定性持久化编码 | 必需的 `resolution_disposition` / `winning_member_id` |
|---|---|---|---|
| `open` | 证据尚未解决，没有生效的最终裁决。 | `Open` | `NULL` / `NULL` |
| `resolved` | D 接受了实质性受支持的解决方案，或 Forget 后成员数低于法定人数。 | `Closed` | 前者为 `adjudicated_winner` 和胜出成员 ID；后者为 `non_actionable_below_quorum` 和 `NULL` 胜出成员 |
| `accepted_coexistence` | D 对当前精确成员/证据接受共存裁决。 | `Adjudicated` | `NULL` / `NULL` |

持久化的 ConflictSet 记录 MUST 包含 `resolution_disposition` 字段。其唯一非 NULL 值为 `adjudicated_winner` 和 `non_actionable_below_quorum`；`open` 与 `accepted_coexistence` 的该字段必须为 `NULL`。当遗忘后剩余未遗忘合格成员少于两个时，D MUST 确定性地将集合转换为 `resolved`，并设置 `resolution_disposition = non_actionable_below_quorum`、`winning_member_id = NULL`。此终态处置 MUST NOT 解释为实质性裁决或选出了胜出成员。实质性的 `resolved` 裁决则使用 `resolution_disposition = adjudicated_winner` 和非 NULL 的 `winning_member_id`。三态枚举严格限定为 `open`、`resolved`、`accepted_coexistence`，不得增加第四种状态。

编码仅是序列化映射，不是第二套状态机。读取时解码为小写规范值；写入只接受规范值并严格按表编码。未知、混合大小写、仅有旧值或存在歧义的值必须以 `INVALID_CONFLICT_STATE` fail-closed，MUST NOT 猜测或静默规范化。旧持久化词汇 `Open / Adjudicated / Closed` 不再拥有独立语义。

## 4. 成员 Forget 状态转换

任一成员被遗忘时，D 首先围栏该成员并使 ConflictSet 决策证据失效。该成员的身份载荷及所有成员派生证据 MUST 从聚合载荷中擦除。其余成员须按当前规范可见性和租户范围重新验证。若剩余未遗忘合格成员少于两个，D 必须确定性地将集合转换为 `resolved`，并设置 `resolution_disposition = non_actionable_below_quorum`、`winning_member_id = NULL`；该集合不得作为活动冲突返回。此终态处置仅表示低于法定人数、不可操作，不是实质性裁决，也不表示选出了胜出成员。实质性的 `resolved` 裁决则必须设置 `resolution_disposition = adjudicated_winner` 和非 NULL 的 `winning_member_id`。若剩余合格成员不少于两个，任何既有 `resolved` 或 `accepted_coexistence` 决策均失效，集合回到 `open` 等待重新裁决，并将 `resolution_disposition` 与 `winning_member_id` 均设为 `NULL`。原本为 `open` 的集合仍为 `open`，但必须更新修订号与证据摘要。成员集合变化后 MUST NOT 继承旧裁决。

聚合载荷 MUST 不保留已遗忘明文、身份元数据、嵌入、片段或可逆证据。审计记录仅可保留证明该转换所需的最少非身份化证据，并绑定 D 围栏且禁止普通检索。

## 5. Forget T1 同步传播

Phase 1 只有一个原子耐久边界：MUST 在主持久化存储中通过单个原子事务工作单元（`single-UoW`），按逻辑排序 `D4 → D1 → D2`，依次执行 D4 源事件托管/幂等记录、D1 对 D 发行的 ForgetFence 的持久化以及 D1 抑制、载荷/聚合擦除和规范 `TypedSupersedes` 失效，最后执行 D2 FTS5 清除；所有这些效果必须共同提交，否则整个工作单元 MUST 中止，因此 Phase 1 不得独立提交 Fence 或部分 T1 投影。D4 MUST NOT 安装、持久化、铸造或推进 ForgetFence。Phase 1 工作单元中止后，其任何 T1 变更均不得暴露；操作保持未完成状态并且 MUST 整体重试，以确保 fail-closed 可见性，因为没有部分状态被提交或提供读取。分离 D3 清理债务 MUST 与 D1 事务一同持久记录；分离 D3 物理删除及 D5 载体/清理移交只能在提交后、围栏保护下异步执行。只有 D1 与 D4 独立提交的 Phase 2+ 部署才保留独立的耐久托管/Fence 边界及后续可回滚投影边界，并使用 §2.5 的 fencing-epoch 恢复机制；在较早事务中已提交的 Fence MUST 在后续投影事务中止时继续保持持久有效。强制效果顺序如下：

1. 在 D4 中记录/确认 Forget 请求的权威源事件托管与幂等证据；D4 仅承担事件/审计证据职责，MUST NOT 安装、持久化、发行或推进 ForgetFence。
2. 在 Phase 1 中，必须在记录 D4 托管证据的同一个原子 `single-UoW` 内，于 D1 边界记录/持久化由 D 发行的 ForgetFence；只有在该 Fence 已记录于这个尚未提交的工作单元之后，才能将其应用于读取路径、将目标载荷标记为 tombstone、擦除受影响的 ConflictSet 聚合载荷并按 §4 使其决策失效，同时在 D1 中失效源或目标为该 Forget 目标的全部规范 `TypedSupersedes` 边并保留无关边；随后按 `D4 → D1 → D2` 顺序执行 D2 FTS5 清除，期间不得提前独立提交 Fence。对于 Phase 2+ 部署，在启动任何可回滚的 T1 投影之前，必须先在 D1 边界持久提交/读取 D 发行的 ForgetFence；只有该先行提交成功后，才能应用围栏及后续投影效果。在两种情况下，T1 均不得将 Memory 生命周期状态转换为 `Forgotten`（D1）。
3. 清除目标 FTS5 内容并重建受影响词项索引（D2）。
4. 当参与的主数据库中存在同库向量索引行时，使其失效（`invalidate_vector_index`，D3）；当 D3 为独立分离的向量分片时（遵循 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`），严禁构造跨文件伪原子 UOW，也不得将同库缺少 `vector_documents` 表视为 D3 已完成删除的证明——必须在 Phase 1 原子 `single-UoW` 内随 D1 一同持久记录围栏绑定的分离 D3 清理债务，或在 Phase 2+ 中记录于适用的 D1 提交事务内，然后在提交后移交异步物理删除。确认物理删除之前，D3 检索 MUST 持续保持 fail-closed 围栏保护。D2 FTS5 清除 MUST 先于此 D3 失效/债务移交。
5. 将绑定同一围栏代次的持久 T2 清理任务及分离 D3 物理清理债务入队或刷新（D5）。

首次执行与每次幂等重入都 MUST 保持全局逻辑顺序 `D4 → D1 → D2 → D3 → D5`：D4 源事件托管/幂等证据；D1 持久化 D 发行的 ForgetFence，随后执行 D1 抑制、载荷/聚合擦除及规范 `TypedSupersedes` 失效；D2 FTS5 清除；D3 向量索引失效或分离 D3 清理债务移交；最后执行 D5 载体/清理效果。D2 FTS5 清除 MUST 先于任何 D3 向量失效或分离 D3 清理债务移交。重入 MUST NOT 发行新围栏或推进 D 权威，但 MUST 按相同顺序修复缺失效果。Phase 1 中，D4 托管、D1 Fence 及全部 D1 变更、D2 FTS5 清除 MUST 在同一个原子 `single-UoW` 中执行；任何失败都 MUST 中止整个工作单元，不得留下已提交的 Fence 或部分 T1 状态。操作保持未完成状态且 MUST 整体重试；未提交的变更不得变为可见，从而保持 fail-closed 行为。对于 D1 与 D4 独立提交的 Phase 2+ 部署，必须保留独立耐久边界、稳定操作身份与请求摘要，以及规定的 fencing-epoch 恢复机制。若后续投影效果失败，只中止其可回滚投影事务；此前已提交的 D1 Fence MUST 继续保持持久且有效，所有读取/准入路径都 MUST 继续以 fail-closed 方式执行该 Fence。此类失败 MUST NOT 报告 T1 已完成。分离 D3 物理清理及 D5 外部载体/清理必须在持久 Fence 与清理债务保护下异步执行。对于 Phase 2+ 分离提交，必须在不回滚已成功提交存储的前提下重试失败存储，并在 D1 与 D4 持有相匹配的耐久结果之前保持操作未完成且所有受影响可见性均为 fail-closed。不得根据单侧提交推断 D5 已对外可见或清理已完成。

T1 通过 D 发行的围栏、载荷 tombstone、聚合擦除及规范关系边失效建立即时逻辑不可见性；它不会将 Memory 生命周期状态设为 `Forgotten`。只有在 I 提供适用的治理完成标准后，才可发生 `memory-lifecycle-manager.md` §7 所规定的独立、经 I 授权的规范生命周期转换，将状态变为 `Forgotten`。T2 执行有界物理回收（WAL checkpoint、截断、VACUUM 或后端等价操作），并驱动分离 D3 物理删除直至收到分片显式确认并记录可验证完成。T2 与分离 D3 物理清理可以异步；其待完成期间，普通读取、搜索、导出、Context 构建与派生发布均 MUST NOT 暴露受抑制内容。物理回收成功绝不能替代 T1 围栏，同库缺少向量表也 MUST NOT 被报告为分离 D3 清理完成。

## 6. TypedSupersedes 与检索规则

`TypedSupersedes` 是具备明确源、目标、关系类型、范围与溯源的类型化有向关系。接纳时两个端点都必须是可见规范身份。任一端点 Forget 都会使该边及其派生遍历/索引投影失效。悬空边绝不能作为目标仍有效的证据。检索返回节点或遍历关系前 MUST 先按当前 D 围栏和生命周期投影过滤；缓存关系结果必须随围栏代次失效。

## 8. 失败语义与负向测试向量

所有失败 MUST fail-closed 且结果确定。实现至少应测试：

| 向量 | 注入条件 | 必须结果 |
|---|---|---|
| F-01 | 已有 D 围栏但仍残留向量行（同库或分离 D3） | Phase 1：D4 托管、D1 Fence/投影及 D2 清除必须原子提交；工作单元中止时这些效果均不得提交，重入必须整体重试。分离 D3：持久围栏绑定清理债务必须与 D1 提交一同记录；重入必须核验/刷新该债务，不得将缺表当作 D3 清理证明；D3 检索保持 fail-closed 围栏直至确认物理删除。 |
| F-02 | ConflictSet 含已遗忘成员 | 擦除聚合载荷、使决策失效并重新评估剩余成员。 |
| F-03 | 规范 `TypedSupersedes` 边的源或目标匹配 Forget 目标 | Phase 1：D1 必须在同一个原子 D4/D1/D2 `single-UoW` 中使规范关系边失效；失败必须中止整个工作单元，不得留下部分 T1 提交。Phase 2+：D1 在可回滚的投影事务中使该边失效；若该事务中止，此前已提交的 D1 Fence 仍必须保持持久有效。派生遍历/索引投影保持 fail-closed；保留无关规范关系边。 |
| F-04 | 旧 `Adjudicated`/`Closed` 无法无歧义映射 | 返回 `INVALID_CONFLICT_STATE`，不得猜测转换。 |
| F-05 | 租约持有者使用陈旧 `lease_epoch` 提交 | 返回 `LEASE_FENCED`，游标与规范数据不变。 |
| F-06 | T1 执行期间 D1 Fence 或载荷/聚合抑制或清除失败 | Phase 1：中止整个 D4/D1/D2 `single-UoW`；Fence 与部分 T1 效果均不得提交，可见性不得暴露部分 T1 状态，重试 MUST 重新执行整个工作单元。Phase 2+：若 D1 Fence 已在较早的耐久边界提交，只中止后续可回滚投影事务；此前已提交的 D1 Fence 继续保持持久且有效，可见性继续受围栏保护，生命周期状态不得提前变为 `Forgotten`；重试修复失败的投影效果，且不得删除或削弱该 Fence。 |
| F-07 | 完整 T1 后、I 提供治理完成标准前重复相同请求 | 返回相同围栏，不推进权威，全部 T1 效果保持幂等；Memory 生命周期状态不得提前变为 `Forgotten`。 |
| F-08 | 注入跨租户成员或关系 | 变更前拒绝，不泄露跨范围数据。 |

## 9. 七问工程门禁（Q1-Q7）

| 门禁 | 必须回答/提供的证据 |
|---|---|
| Q1 权威 | D 独占游标、围栏、ConflictSet 决策及逻辑 Intent/Lease；I 负责授权、PermissionEpoch、全局政策及 Global Forget Completion。 |
| Q2 状态空间 | 仅有一套规范 ConflictSet 枚举和 Intent/Lease 状态机；存储编码只是投影。 |
| Q3 原子边界 | D4 仅记录源事件托管/幂等证据，MUST NOT 安装、持久化、铸造或推进 ForgetFence。Phase 1 MUST 在主持久化存储的单个原子事务工作单元（`single-UoW`）中，按 `D4 → D1 → D2` 顺序执行 D4 托管、D1 持久化 D 发行的 ForgetFence 及 D1 抑制/载荷/聚合/规范 `TypedSupersedes` 更新，以及 D2 FTS5 清除。所有这些效果共同提交，否则整个工作单元 MUST 中止；回滚 MUST 保证不留下已提交的 Phase 1 Fence 或部分 T1 状态。未提交的效果不得变为可见，T1 保持未完成，重试 MUST 执行整个工作单元，以保持 fail-closed 行为。对于 D1 与 D4 独立提交的 Phase 2+ 部署，保留独立耐久托管/Fence 边界及后续可回滚投影边界、稳定操作身份与请求摘要，以及规定的 `fencing_epoch` 恢复机制；后续投影事务回滚 MUST NOT 删除或削弱在较早事务中提交的 Fence。分离 D3 清理债务 MUST 与适用的 D1 提交一同持久记录；分离 D3 物理清理及 D5 载体移交继续在该 Fence 与债务保护下异步执行。严禁跨文件伪原子。 |
| Q4 失败闭合 | 未知状态、陈旧租约或传播不完整均不得开放可见性。 |
| Q5 幂等性 | 首次执行和重入执行相同必需效果集合；重入不发行新围栏。 |
| Q6 证明 | 状态转换表、读回证据、崩溃矩阵与 F-01…F-08 负向测试。 |
| Q7 复杂度 | 不新增第二权威、第二状态机、并行旧枚举或重复关系清理路径。 |

## 10. 延后实现与验收

本规范定义目标行为，不代表已部署行为。验收须由独立审查的后续实现完成：证明 Phase 1 的 D4 托管、D1 Fence 与全部 D1 投影效果，以及 D2 FTS5 清除均在同一个原子 `single-UoW` 中执行；在每项效果处注入故障，证明整个工作单元回滚、不会留下部分提交的 Fence、可见性保持 fail-closed，且整体重试具备幂等性；证明 Phase 2+ 独立 D1/D4 耐久边界及 `fencing_epoch` 恢复机制不会回滚已成功提交的存储；验证分离 D3 清理债务的持久记录、异步 D3 删除及 D5 移交；测试旧 Schema 转换时不进行歧义猜测；并证明所有检索表面均遵守 D 围栏。本次纯文档交付不修改 Rust 源码或运行时门禁。
