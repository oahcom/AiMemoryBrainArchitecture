---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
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
      last_verification_note: "规范性架构目标；SQLite 崩溃、checkpoint 与恢复一致性尚未验证。"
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
    canonical_scope: "SQLite local connection gate, short-transaction durability, Intent/Lease persistence adapter, and WAL checkpoint success criteria"
    canonical_scope_id: "consistency-recovery/sqlite-local-gate-checkpoint"
    canonical_scope_keywords:
      - sqlite
      - gated-connection
      - wal-checkpoint
      - intent-lease
      - restore-fenced
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/sqlite-local-gate-and-checkpoint-contract.md"
    en: "docs/en/10-storage-consistency/sqlite-local-gate-and-checkpoint-contract.md"
    zh-CN: null
---

# SQLite 局部门控与 Checkpoint 契约

- 版本：1.0.0-draft
- 状态：**Draft / 规范性架构目标**
- 源规范：[规范性原文](../../../10-storage-consistency/sqlite-local-gate-and-checkpoint-contract.md)
- 源版本：b80e5a6ef208e89cd5ee126ae6cfa84d0b3a973f
- 范围：SQLite 物理持久性与连接局部门控；不声称运行时已符合。
- Issue：#3118 的物理适配侧，以及 #3226 的局部门控/Checkpoint 闭环。

## 1. 权威与范围

本契约定义 SQLite 物理适配器边界。Owner D 仍是 `CanonicalCommitCursor`、`ForgetFence`、`ConflictSet` 与逻辑 `Intent/Lease` 的唯一逻辑权威。Owner E 仅拥有 SQLite 物理持久性、事务机制、连接局部门控及持久化读回证据。Owner E 严禁成为第二逻辑权威、发行逻辑 epoch、裁决 Forget 或宣告全局恢复激活。

全局五域 `RestoreCoordinator` 与激活 Witness 仍仅由 `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` 定义。五域锁序严格保持 `D4 → D1 → D2 → D3 → D5`，依据 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`。本文引用这些契约，不复制其全局状态机、参与者注册表或激活协议。

`GatedConnection` 仅是单连接 `RestoreFenced` 局部门控。局部门控开放仅表示该连接的本地恢复围栏不再阻断，绝不表示调用方已获授权。它不能建立全局激活、验证全部五域参与者回执、替代独立激活 Witness，也不能替代 Owner I 的运行时 `PermissionEpoch` 复核。即使本地门控开放，在协调器提供绑定当前恢复身份与 epoch 的有效认证激活证明前，连接仍保持全局围栏。

## 2. SQLite 原子性与短事务边界

一个原子工作单元严格限定为一个 SQLite 数据库文件、一个连接及一个显式 `BEGIN IMMEDIATE` 写事务。禁止跨文件或附加数据库的伪原子 UOW：SQLite 跨多个数据库文件的事务行为不是本架构的全局原子性机制。全局多域协调使用所引用的五域协议与持久参与者回执。

事务内只能执行有界本地 SQL 与确定性序列化。持有写事务期间严禁网络调用、文件系统等待、远程权威请求、用户回调、sleep、无界重试或其他外部等待。尽可能在本地事务前获取/验证 D 发行权威；随后必须在事务内重新验证绑定的代次/epoch，再应用本地投影。任何不匹配均回滚并保持围栏。

UOW 独占 begin/commit/rollback 与连接生命周期。事务结束后不得暴露原始连接，也不得允许嵌套 helper 独立提交。只有所需持久性模式完成且从同一数据库文件读回相关状态后，才接受提交成功。无法确定的提交结果是 `COMMIT_OUTCOME_UNKNOWN`，不是成功；必须按持久幂等身份读回解决，绝不能盲目重放非幂等操作。

## 3. 逻辑 Intent/Lease 的物理持久化

SQLite 按 `intent_id` 与不可变 `request_digest` 存储持久投影。逻辑状态机仅由 Owner D 定义并裁决；Owner E 只能将 D 授权的转换适配为 SQLite CAS，严禁复制或裁决第二套逻辑状态机。物理记录包含当前状态、适用时的持有者身份、`lease_epoch`、尝试身份、D 发行的 `lease_deadline_tick`、时钟域/锚点代次、规范提交引用及完整性元数据，不得形成独立事实源。

D 拥有的完整转换表如下：

| 起始状态 | 目标状态 | 必需的 D 决策 / SQLite 适配行为 |
|---|---|---|
| `PENDING` | `LEASED(epoch)` | 首次租约必须由 D 授权；持久化 epoch 1 与 D 发行的截止时间/锚点。 |
| `PENDING` | `ABORTED` | 持久化 D 授权的孤儿/恢复显式中止。 |
| `PENDING` | `EXPIRED` | 仅在待认领截止时间加宽限之后，持久化 D 恢复流程的过期决策。 |
| `LEASED(epoch)` | `COMMITTED` | 原子 CAS 匹配 intent、状态、精确 epoch 与摘要；D 逻辑时间严格早于截止时间。 |
| `LEASED(epoch)` | `ABORTED` | 持久化 D 授权的显式中止。 |
| `LEASED(epoch)` | `EXPIRED` | 仅在租约截止时间加宽限之后，持久化 D 恢复流程的过期决策。 |
| `EXPIRED` | `LEASED(epoch+1)` | 仅当 `now_D > old_deadline + G` 时持久化 D 授权的新租约；epoch 严格递增。 |
| `EXPIRED` | `ABORTED` | 持久化 D 授权的终态中止。 |
| `COMMITTED` / `ABORTED` | — | 终态；拒绝所有状态转换。 |

适配器对 `(intent_id, expected_state, lease_epoch, request_digest)` 执行单行 CAS，并检查已存 epoch 永不递减。CAS 影响零行表示冲突，不代表可以用陈旧状态重试。只有精确读回 intent、摘要、提交身份与 epoch 后，重复提交才返回 `ALREADY_COMMITTED`。确定性错误为：陈旧 epoch 返回 `LEASE_FENCED`；当前 epoch 在截止时间及之后返回 `LEASE_EXPIRED`；其他所有非法转换返回 `INVALID_INTENT_TRANSITION`。Owner E 不分配 epoch、不裁决过期，也不重解释这些结果。

### 持久逻辑租约时钟与偏差宽限

D 发行持久单调逻辑时钟 tick 与截止时间；SQLite 持久化 `lease_deadline_tick` 及 D 时钟域/锚点代次，严禁以本地时钟替代。D 持久逻辑时钟下界在重启后不得回退。墙钟时间、没有 D 持久锚点的进程内单调时间、SQLite rowid 与调用方时间戳均不是过期权威。只有 Owner D 可以评估截止时间并授权过期/重新租赁。

有界 `clock-skew grace window` 在 D 逻辑时钟域中固定为 `G = 5 seconds`。该宽限值同时是节点间允许的最大时钟偏差；若观测到或无法证明偏差不超过 `G`，必须 fail-closed，严禁据此触发过期或租约接管。在 `deadline + G` 之前及恰好等于该值时，不得将尝试标记为 `EXPIRED`，也不得获取替代租约；`EXPIRED → LEASED(epoch+1)` 要求 `now_D > deadline + G`。现有持有者在 `deadline` 时刻及之后不得提交；宽限期只延迟接管，绝不延长提交权限。若 D 无法证明持久单调时钟锚点连续，则过期与重新租赁必须保持 fail-closed。SQLite 仅持久化 D 发行的截止时间/锚点并执行 D 的 CAS 决策。

提交接受与本地已提交投影必须在一个 `BEGIN IMMEDIATE` 事务内写入，并由当前 D 发行 epoch、截止时间裁决及规范请求摘要保护。只有读回相同 intent、请求摘要、提交身份和 epoch 后，才返回 `ALREADY_COMMITTED`。相同幂等键搭配不同摘要必须返回 `IDEMPOTENCY_CONFLICT`。

## 4. 连接局部门控与全局 RESTORE_FENCED

局部门控是每个 SQLite 连接或其所属数据库句柄上的持久拒绝/允许投影。开始写事务前及最终执行/返回边界均必须检查。敏感读取必须在返回任何数据前立即复核；写入必须在最终执行/提交边界复核。该门控只执行本地 `RestoreFenced` 条件，不是授权决策。

只有全局协调器完成必要五域对账、验证当前 D/I high-water、验证所有必需持久参与者回执并取得独立 Witness 证明后，才可关闭全局 `RESTORE_FENCED`。连接本地 `open` 标志不能覆盖任何全局 pending、unknown、expired、不匹配或失败状态。任何不确定性都必须关闭局部门控并保持全局围栏。

**敏感读取与写入均必须独立复核运行时授权。** Owner I 当前运行时 `PermissionEpoch` 必须在最终执行/返回边界独立复核：敏感读取在返回数据前立即复核；写入在执行/提交前立即复核。`GatedConnection`、其 open 标志、缓存的门控结果、恢复 epoch 或 Witness 证明均不得替代该授权检查，也不得作为 `PermissionEpoch` 仍有效的证据。若无法取得或验证当前 epoch、epoch 已陈旧/过期，或与操作授权上下文不匹配，则必须 fail-closed 拒绝读取或写入。本地恢复门控检查与运行时权限检查是相互独立且必须同时满足的条件。

## 5. `busy_timeout` 三级配置与重试纪律

采用不同且有界的连接配置；以下数值是规范性的初始上限，不是无限等待许可：

| 工作类别 | `busy_timeout` 上限 | 重试规则 |
|---|---:|---|
| 前台读取 | 250 ms | 仅在操作可安全重复时最多进行一次有界重试；否则返回 `BUSY_READ`。 |
| 前台写 UOW | 1,000 ms | 持有事务期间不得重试；先回滚，再由调用方使用同一幂等身份最多重试一次。 |
| 后台恢复/Checkpoint | 5,000 ms | 固定尝试次数/截止时间预算内指数退避；预算耗尽仍保持 `RestoreFenced`。 |

配置必须应用于专用连接类别，不得在其他操作运行时修改共享连接 timeout。有效 timeout 始终有限。`SQLITE_BUSY`、`SQLITE_LOCKED`、超时或重试预算耗尽必须可观测，严禁转换为成功或部分激活。

## 6. WAL Checkpoint 与物理回收成功判据

只有针对目标数据库证明以下全部条件，`PRAGMA wal_checkpoint(TRUNCATE)` 才算成功：

1. SQLite 返回 `busy == 0`。
2. SQLite 返回 `log_frames == checkpointed_frames`。
3. 返回的 checkpoint 元组必须严格为 `busy == 0`、`log == 0`、`checkpointed == 0`。
4. Checkpoint 操作及必要连接协调之后，物理 WAL 满足以下任一条件即为有效的零帧状态：（a）WAL 文件不存在；（b）WAL 文件存在且大小为 0 字节，这是标准 `SQLITE_CHECKPOINT_TRUNCATE` 结果；或（c）WAL 文件存在且仅含 32 字节文件头、完整 WAL 帧数为 0。不得残留任何帧载荷。

实现必须读取并校验返回元组的全部三个值；SQL 调用成功或进程退出码为零本身不足以证明成功。还必须独立读回 `TRUNCATE` 后的 WAL 文件状态，并验证上述三种零帧条件之一。重试同时受尝试次数与耗时截止时间限制。存在忙读者、元组任一值非零、帧数不等、WAL 不可访问、文件状态不确定、I/O 错误或独立读回失败均代表 checkpoint 失败。

Checkpoint 失败必须保持 `RestoreFenced` 关闭、保留清理债务，并返回确定性错误，例如 `CHECKPOINT_BUSY`、`CHECKPOINT_INCOMPLETE` 或 `CHECKPOINT_OUTCOME_UNKNOWN`。不得标记 T2 完成、释放局部门控或宣称已物理回收遗忘字节。后续重试必须重新验证相同围栏代次与清理任务身份。

## 7. #3118 的 F8 物理边界闭环

物理契约在不提升存储层为逻辑权威的前提下，闭合 F8 的 SQLite 侧：

- **Intent 持久化：** 在调用方收到持久接受之前，持久化 intent 行与请求摘要。
- **Lease 持久化：** D 发行的 `lease_epoch` 单调持久化，并在每个状态变更操作中通过 CAS 检查。
- **Commit 持久化：** 本地提交投影与幂等结果原子写入；歧义结果通过读回解决。
- **Watermark 持久化：** 只有连续的 D 确认提交才能推进无缺口水位。
- **恢复：** 每个崩溃点映射到确定状态与错误；不得推断时间戳或 rowid。
- **短事务：** 持有 SQLite 写锁时不得远程等待。

这收敛此前存储物理一致性讨论中处于 Under-Review 的物理适配责任，但不声称关闭任何全局 D/I 逻辑决策或全局五域激活要求。

## 8. 崩溃恢复矩阵

| 崩溃/故障点 | 重启后的持久观察 | 必需恢复行为 |
|---|---|---|
| `BEGIN IMMEDIATE` 之前 | 无本地变更 | 仅按 D 授权的当前状态重试。 |
| begin 之后、行更新之前 | 事务回滚 | 重新读取 D 状态；不得推断租约或提交。 |
| 行更新之后、COMMIT 之前 | 事务回滚 | 同提交前；保留幂等身份。 |
| COMMIT 响应丢失 | 结果未知 | 读回 intent、摘要、epoch、提交身份；仅精确匹配时返回 `ALREADY_COMMITTED`。 |
| commit 后、调用方响应前 | 已提交行持久存在 | 幂等重试读回后返回同一提交结果。 |
| 租约过期期间 | D 中 epoch/过期状态可能已推进 | 拒绝陈旧持有者；新租约必须使用更高 epoch。 |
| Checkpoint 期间 | busy 或部分帧计数 | 保持 `RestoreFenced`；在有界预算内重试。 |
| Checkpoint 后、门控释放前 | WAL 已验证但激活未证明 | 等待全局协调器/Witness 授权，门控继续关闭。 |
| 水位缺失或回退 | 缺口或单调性违规 | Fail-closed；不得合成缺失提交。 |

## 9. 负向测试向量

| 向量 | 条件 | 必须结果 |
|---|---|---|
| S-01 | UOW 附加第二数据库并声称原子提交 | 拒绝该架构路径；不得声称跨文件原子性。 |
| S-02 | 写事务内尝试远程权威调用 | 在获取事务前拒绝/延后，或先释放本地事务；绝不持锁等待。 |
| S-03 | 陈旧 `lease_epoch` 尝试提交 | CAS 以 `LEASE_FENCED` 失败；水位不变。 |
| S-04 | 相同幂等键重复提交但摘要不同 | 返回 `IDEMPOTENCY_CONFLICT`；无变更。 |
| S-05 | N 缺失时 N+1 已提交 | 水位停在 N 之前，缺口保持可见。 |
| S-06 | `wal_checkpoint(TRUNCATE)` 返回 busy 或帧数不等 | `RestoreFenced` 继续关闭；T2 仍待处理。 |
| S-07 | Checkpoint 元组匹配但 WAL 仍有完整帧 | 拒绝 checkpoint 成功。 |
| S-08 | 局部门控开放但全局 Witness 缺失/陈旧 | 拒绝读写激活，保持全局围栏。 |
| S-09 | 连接丢失后提交结果不明 | 通过精确持久读回解决；不得盲目重放非幂等操作。 |

## 10. 七问工程门禁（Q1-Q7）

| 门禁 | 必须回答/提供的证据 |
|---|---|
| Q1 权威 | D 拥有逻辑决策；E 仅负责 SQLite 持久性；全局 RestoreCoordinator 保持唯一。 |
| Q2 状态空间 | 本地行只是 D Intent/Lease 状态投影；没有第二本地状态机或激活状态。 |
| Q3 原子边界 | 单文件、单连接、短 `BEGIN IMMEDIATE`；禁止跨文件伪原子 UOW。 |
| Q4 失败闭合 | Busy、提交未知、WAL 不匹配、陈旧 epoch 或 Witness 缺失均保持 `RestoreFenced`。 |
| Q5 幂等性 | CAS、请求摘要、`ALREADY_COMMITTED` 与精确读回确保重试确定。 |
| Q6 证明 | 崩溃矩阵、Checkpoint 元组与 WAL 帧读回，以及 S-01…S-09 测试。 |
| Q7 复杂度 | 复用全局五域协议，不复制协调器、权威、重试循环或连接策略。 |

## 11. 延后实现与验收

本规范是目标契约，不是已部署行为的证据。实现验收需要在矩阵每个边界进行崩溃注入、验证确定性错误码、证明租约单调性与无缺口水位、有界 checkpoint 重试，并证明局部门控释放从属于全局激活证明。本次纯文档变更不修改 Rust 源码、CI 脚本、全局协调器或任何既有规范。
