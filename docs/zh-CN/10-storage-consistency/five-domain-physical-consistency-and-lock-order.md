---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3132"
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3336"
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3375"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "五域物理一致性、D4->D1 两阶段接管、D5 孤儿 GC 安全窗、Rank 0 锁外 RPC、Rank 2 D1.a->D1.b 子锁序与单 UoW 载荷上限规范中文镜像（#3132、#3336、#3375）。"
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
    source: "10-storage-consistency/five-domain-physical-consistency-and-lock-order.md"
    en: "docs/en/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md"
    zh-CN: null
---
# 五域物理一致性、崩溃恢复边界与跨库全局锁序规范

- 源规范：[规范性原文](../../../10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)
- 源版本：395ef7576043161f3a82d4f9b02a0631a8295fa1
- 英文镜像：[Five-Domain Physical Consistency, Crash-Recovery Boundaries, and Global Lock Order](../../en/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)

**权威与范围：** 本规范位于 `10-storage-consistency/`，追踪 Issue #3132、#3336（SR15-02 五域锁序与单 UoW 载荷上限）与 #3375（SR16-03 两阶段接管、D5 孤儿 GC 安全窗与 Rank 2 内部子锁序）（关联 #1867、#3102）。作为 `storage-physical-consistency-contract.md` 与 `unified-forget-restore-fenced-witness-contract.md` 的配套规范（不修改 `storage-physical-consistency-contract.md`），严格遵守 V3 OD-01 Phase 1 共置主存储与统一事务工作单元冻结基线，严守既有 24 条架构不变量（`I-01`–`I-24`；严格限定于既有 24 条不变量）。

## 1. 五存储域与 Phase 1 / Phase 2+ 物理布局

依据 **V3 OD-01**，**Phase 1（Local-First）** 将 D1、D2 与 D4 共置单一 Phase 1 共置主存储并通过统一事务工作单元原子提交（单写前日志）。D1 与 D4 跨库物理拆分仅适用于 **Phase 2+**。所有阶段仅 D1 与 D4 拥有持久化写前权威；D2、D3、D5 均为派生或外部载体，MUST NOT 覆盖规范真相或复活已遗忘状态。

| 域 ID | 存储域 | Phase 1（V3 OD-01） | Phase 2+ | 持久性与一致性角色 |
|---|---|---|---|---|
| **D1** | 主规范库 *（逻辑子表面：**D1.a** 主规范表与元数据、**D1.b** `context_version_store`）* | Phase 1 共置主存储（统一事务工作单元） | 独立主数据库 | 权威规范记忆、`commit_watermark`、D 签发 ForgetFence 持久化/执行（禁止签发或推进）、D1.b 上下文版本/头与 outbox 状态（Phase 1：ACID、写前日志持久性、全同步落盘与引用完整性；Phase 2+：后端等价 ACID、持久提交与引用完整性） |
| **D2** | 词法索引（D2） | 共置 Phase 1 主存储 | 共置或独立词法引擎 | 受 `commit_watermark` 与适用 D 签发 ForgetFence 门控的派生词法投影；可由 D1 重建 |
| **D3** | 向量分片索引 | 独立本地向量分片 | 分布式向量分片 | 受适用 D 签发 ForgetFence 门控的异步派生投影；MUST 过滤/丢弃陈旧或已遗忘条目 |
| **D4** | 事件存储 | 共置 Phase 1 共置主存储（统一事务工作单元） | 独立事件存储库 | 权威源事件入口托管与幂等台账（Phase 1：`BEGIN IMMEDIATE` + ACID；Phase 2+：后端等价 ACID、持久提交与强制幂等约束） |
| **D5** | 外部产物/载体 | 外部文件/备份载体 | 外部对象/备份载体 | 内容寻址不可变引用；载体存在绝不覆盖 D1 Forget 墓碑 |

## 2. 持久性、围栏与崩溃恢复边界

1. **提交持久性底线与单 UoW 载荷上限：** Phase 1 MUST 以写前日志持久性、全同步落盘与强制引用完整性运行共置主存储（仅稳定存储日志刷盘返回 `OK` 后持久）。Phase 2+ 拆分部署下 D1/D4 MUST 提供后端无关等价 ACID、稳定存储持久提交与引用完整性（MUST NOT 跨异构后端要求引擎专属配置指令）。每次写事务 MUST 强制校验 `max_single_uow_payload_bytes`（默认 **`16 MiB`**，硬上限 **`< 100 MiB`**）：超过上限的候选工作单元 MUST 在获取写事务前 fail closed 拒绝（超大二进制载荷 MUST 溢写至内容寻址的 D5 外部载体并仅在库内记录摘要，防止撑爆写前日志段与进程内存）。 2. **Checkpoint 安全：** 日志截断检查点 MUST NOT 截断仍被活跃读快照或恢复校验钉住的活跃写前日志段；checkpoint 争用 MUST NOT 回滚已提交事务。
3. **单签发者 ForgetFence 与投影追赶：** 若 D1 提交 `commit_watermark = W` 后、独立 D2/D3 追赶前崩溃，启动恢复 MUST 以 D1 为准重放至 `W`。Owner D 是唯一 ForgetFence 与 `object_generation` 签发者（源自同一 D 定义命名空间与序列）；D1 仅持久化/执行 D 签发值，MUST NOT 自行铸造、递增、重建、替代或重编号。各消费方 MUST 按精确 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 解析最新适用围栏，仅在同一 D 命名空间内比较 `object_generation`（分区级高水位仅用于传播/溯源校验，MUST NOT 误拒无关目标；重建对象须具严格更大的 D 签发 `object_generation`）。消费方 MUST NOT 将独立对象局部 revision 与 ForgetFence 代次比较，亦 MUST NOT 以分片本地计数器、存储本地序列、`commit_watermark`、时间戳或到达顺序替代 D 签发代次。缺失、畸形、不可验证或范围/命名空间歧义的围栏/代次 MUST fail closed；派生域 MUST NOT 服务高于 `W` 或被适用围栏拒绝的条目。
4. **外部载体（D5）孤儿 GC 安全保护窗、无竞争预留围栏与恢复围栏启动：** D1/D4 提交前写入的孤立 D5 产物保持不可见；D1 落盘 Forget 墓碑后 D5 引用立即不可读（fail-closed），无需等待异步清理。恢复或崩溃重启时，任一域水位/围栏与 D1 或外部 Witness 高水位不一致 MUST 保持 `RESTORE_FENCED`（fail-closed）直至对账完成。孤儿或未引用 D5 对象 MUST 严格遵循四阶段有序垃圾回收生命周期：
   - `QUARANTINED -> SWEEP_RESERVED -> SWEEP_ELIGIBLE -> SWEPT`    - 提交前上传或因终态中止/补偿/遗忘抑制变为未引用的 D5 对象进入 `QUARANTINED`（对所有读取与导出不可见）。    - **权威 `max_upload_ttl` 上界与离线租约对账（统一秒级归一化）：** `max_upload_ttl_s`（`max_upload_ttl`）为由存储/协调器策略配置拥有的有限正数秒级权威上界（默认 **`<= 300s`**，硬上限 **`<= 900s`**）；所有 D5 上传票据 MUST 在单调时钟达到 `max_upload_ttl_s` 前过期。离线模式绝不授予无界上传生命周期：离线 D5 上传仍受 `max_upload_ttl_s` 约束，且启用离线同步模式时（`max_offline_witness_sync_lease_ms`，见 `unified-forget-restore-fenced-witness-contract.md` §7.2），所有项 MUST 经向上取整换算 `ceil(max_offline_witness_sync_lease_ms / 1000)` 显式归一化为秒后再求值：      `min_grace_window_s >= max(2 * lease_ttl_s + 2 * clock_skew_s + max_upload_ttl_s, ceil(max_offline_witness_sync_lease_ms / 1000) + 2 * clock_skew_s)`      （未启用离线模式时为 `min_grace_window_s >= 2 * lease_ttl_s + 2 * clock_skew_s + max_upload_ttl_s`，严格基于单调时钟计量，严禁挂钟相减）。若 `max_upload_ttl_s`、`lease_ttl_s`、`clock_skew_s` 或已启用的 `max_offline_witness_sync_lease_ms` 缺失、为零、非有限、畸形或未确立，对象 MUST fail closed 保持 `QUARANTINED`。    - **崩溃安全有序 GC 预留协议（`SWEEP_RESERVED`，零跨库原子假设）：** 离开 `QUARANTINED` 前 MUST 满足 `min_grace_window_s` 已逝去。**Phase 1**（共置 Phase 1 主存储）在单一 `SqliteUnitOfWork` 事务内原子核验零活跃/在途引用并在 D4 与 D1 落盘 `SWEEP_RESERVED`。**Phase 2+**（独立 D4 与 D1 数据库，严守 `storage-physical-consistency-contract.md` §2.3，不假设跨库原子事务）中，GC 协调器 MUST 按升序锁秩（`D4 -> D1`）执行崩溃安全两步有序预留，以 **D4 作为单一权威准入围栏线性化点**：      1. **步骤 1（D4 本地权威围栏 + 单调纪元围栏）：** 在 D4 本地事务内**仅核验 D4 本地状态**（零已提交/活跃 D4 源事件、幂等记录及 D4 侧 `PENDING_D1` 引用，严禁跨独立数据库断言 D1 侧在途 `PENDING_D4`）后，于 D4 持久化落盘 `SWEEP_RESERVED` 与严格单调纪元围栏（`sweep_fence_epoch` / `fencing_epoch`）。一旦 D4 落盘，任何后续 D4 准入路径 MUST 拒绝该摘要（命中预留或 D4 不可达一律 fail closed）；D1 侧准入路径 MUST 在开启 D1 写事务前以**锁外（Rank 0）**方式核验 D4 持久化 `SWEEP_RESERVED` 与单调纪元围栏（拒收已被冻结的摘要/引用，D4 不可达一律 fail closed，要求使用新摘要/代次令牌重新上传；已 `SWEEP_RESERVED` 摘要严禁转回活跃态），并在自身 D1 本地 Rank 2 事务内原子校验 D1 本地 `SWEEP_RESERVED` 围栏（严禁持锁跨库 RPC）。      2. **步骤 2（可崩溃恢复的 D1 本地围栏传播与绑定权威终态中止授权的 `PENDING_D4` 闭合）：** 仅当 D4 持久化读回确认 `SWEEP_RESERVED` 后，协调器再在 D1 本地 Rank 2 事务内原子核验零活跃/已发布 D1 引用、阻断并发 D1 准入并持久化落盘 `SWEEP_RESERVED`。若步骤 2 在 D1 发现因 D4 已落盘 `SWEEP_RESERVED` 围栏而无法在 D4 提交的未发布在途 `PENDING_D4` 引用，恢复流程 MUST NOT 无限重试 D4 或阻塞步骤 2 造成活锁，且非特权 GC 清理工作器 MUST NOT 单方面中止在途发布：仅持有经验证 `ACTIVE` 任期（按 §2.5 `ALLOCATED -> ADOPTING_D4 -> ADOPTING_D1 -> ACTIVE` 在 D4 与 D1 双侧均满足 `presented_fencing_epoch == store_accepted_epoch`）的单主活跃发布/恢复协调器，**且必须持有持久化、经鉴权的权威终态中止决策**（符合 `storage-physical-consistency-contract.md` §2.4：Owner D 持久化非准入证明、Owner I 权威拒绝/撤销/缺席终态决策记录、或 Coordinator 持久化 `ABORT` 决策），方可依次满足以下条件执行终态中止收敛：（a）在单调时钟上确认 `min_grace_window_s`（覆盖 `max_upload_ttl_s` 与已启用的离线租约边界）已严格逝去；（b）在 D4 本地 Rank 1 事务内原子校验 `presented_fencing_epoch == store_accepted_epoch`，仅就 D4 本地确认针对 `(PublicationOperationId, RequestDigest)` 不存在任何已提交 D4 源事件或幂等记录且 `SWEEP_RESERVED` 已持久化后，方可在 D4 落盘 `TERMINAL_ABORT_FENCE`（不在 D4 事务内跨库断言 D1 状态）；（c）仅当 D4 持久化读回确认 `TERMINAL_ABORT_FENCE` **且**已核验上述持久化、经鉴权的权威终态中止决策后，再在 D1 本地 Rank 2 事务内原子校验 `presented_fencing_epoch == store_accepted_epoch`、核验 D1 记录仍处于严格未发布的 `PENDING_D4`（绝非对外可见或 `BOTH_COMMITTED`）并原子防止并发 D1 准入，随后追加幂等前向墓碑 `COMPENSATED_ABORT`（释放 D1 引用且不回滚 D1）并落盘 D1 `SWEEP_RESERVED`。严禁仅凭本地行缺失、超时、租约过期、重试预算耗尽或部分成功推断 `ABORT` 或授权 `COMPENSATED_ABORT`/清理：若缺少或无法核验持久化权威终态中止决策、`min_grace_window_s` 未逝去、任期/纪元校验失败、发现已提交 D4 源事件（MUST 前向收敛并保留 D5 产物，严禁中止），或步骤 2 遇到已对外可见的 `BOTH_COMMITTED` D1 引用，操作与产物 MUST fail closed 保持 `UNKNOWN`/`QUARANTINED`（对任何已提交 D4 或 `BOTH_COMMITTED` 冲突上报 `INTEGRITY_FAILURE`），严禁中止发布或清理活跃对象。因 D1 对 D4 围栏的前置核验在锁外（Rank 0）执行，若存在并发 D1 准入在步骤 1 落盘 `SWEEP_RESERVED` 前读取了围栏并在步骤 2 获取 D1 本地 Rank 2 事务前完成提交，故步骤 2 MUST 在 D1 本地原子核验零活跃/已发布 D1 引用并落盘 D1 本地 `SWEEP_RESERVED` + 单调纪元围栏，且在 D4 持久化 `SWEEP_RESERVED` 与单调纪元围栏之后、D5 物理删除之前，协调器 MUST 执行一次强制的**锁外（Rank 0）D1 引用/epoch 复验**——无论在步骤 2 还是锁外复验中检测到并发新 D1 准入到达，协调器均 MUST 立即中止本次 sweep（fail-closed 保留 D5 产物，或对未发布 `PENDING_D4` 严格按上述权威终态中止授权规则收敛）。若协调器在步骤 1 与步骤 2 之间崩溃或切换，恢复流程依据 D4 持久化 `SWEEP_RESERVED` 与纪元围栏意图幂等重放步骤 2 及锁外 D1 复验，确保绝无未经复验的并发准入存活至物理删除阶段。
   - **锁外物理清理（`SWEEP_ELIGIBLE -> SWEPT`）：** 仅当持久化读回确认 D4 与 D1 **均**已落盘 `SWEEP_RESERVED`（含单调纪元围栏）且零活跃/在途引用、释放**全部存储锁与事务（Rank 0）**、且完成最终**锁外（Rank 0）D1 引用/epoch 复验**确认在 D4 落盘 `SWEEP_RESERVED` 后无并发新 D1 准入到达（若检测到并发引用则立即中止本次 sweep）后，对象方可进入 `SWEEP_ELIGIBLE` 并在 D5 执行物理删除（`SWEPT`）。时钟连续性不可证、TTL 边界缺失或 D1/D4 不可达时对象保持 `QUARANTINED`（fail-closed）。
5. **Phase 2+ 跨库分裂提交恢复与 `D4 -> D1` 两阶段接管状态机（`fencing_epoch`）：** 独立 D1/D4 仅单侧提交成功时，单主恢复协调器 MUST 持有由多副本共识租约权威（`N = 2f + 1 >= 3`、`rpc <= 5s`、`lease_ttl <= 30s`、`clock_skew <= 2s`；与 `unified-forget-restore-fenced-witness-contract.md` 中的 `CoordinatorEpoch` 共享同一权威代次源，严禁协调器进程自生成）分配的严格单调持久化 `fencing_epoch`。稳定逻辑操作身份（`PublicationOperationId` + `RequestDigest`，参见 `phase-3.6.2-jf10-cross-authority-recovery-protocol.md`）与协调器任期令牌（`fencing_epoch`）严格区分：未知结果恢复 MUST 复用原 `(PublicationOperationId, RequestDigest)`（严禁铸造新 ID；相同 ID 但摘要或安全绑定元组变更 MUST 作为硬冲突 fail closed）。
   - **`D4 -> D1` 两阶段接管状态机：** 新分配纪元 `E` 的任期激活 MUST 严格按升序锁秩推进：      `ALLOCATED -> ADOPTING_D4 -> ADOPTING_D1 -> ACTIVE`      1. `ALLOCATED`：租约权威持久化分配严格单调纪元 `E`；此时禁止任何存储写入。      2. `ADOPTING_D4`：协调器先在 D4（Rank 1）经原子比较推进（`E > store_accepted_epoch`）持久化 `store_accepted_epoch = E`，阻断所有 `<= E-1` 过期协调器。      3. `ADOPTING_D1`：仅在 D4 采纳持久化读回成功后，协调器再在 D1（Rank 2）经原子比较推进持久化 `store_accepted_epoch = E`。      4. `ACTIVE`：仅在 D4 与 D1 均确认持久化采纳 `E` 后，租约权威方可激活任期 `E`；不可用或部分确认一律 fail closed。      5. **崩溃跳过纪元规则：** 若协调器在 `ALLOCATED`、`ADOPTING_D4` 或 `ADOPTING_D1` 期间崩溃、超时或租约失效，恢复流程 MUST NOT 续接或复用半采纳纪元 `E`，而 MUST 强制跳过当前纪元并向租约权威申请严格更高的 `E+1`，重新完成 `ALLOCATED(E+1) -> ADOPTING_D4(E+1) -> ADOPTING_D1(E+1) -> ACTIVE(E+1)` 后方可变更任何状态。    - **原子纪元围栏分裂提交收敛：** 每次 D1/D4 `commit`、`visibility_transition`（晋升为可读/公开）、`compensation`、`abort` 事务 MUST 在同一事务内原子校验 `presented_fencing_epoch == store_accepted_epoch`（过期/缺失/无法原子校验均 fail closed；更高活跃 epoch 可无缝续接同一 `(PublicationOperationId, RequestDigest)`）。无论 D1 成功/D4 失败（`PENDING_D4`）或 D4 成功/D1 失败（`PENDING_D1`），在 D1 与 D4 针对同一 `(PublicationOperationId, RequestDigest)` 持有匹配的持久结果前，任一存储及 D5 均 MUST NOT 转为外部可见；活跃协调器以原 `(PublicationOperationId, RequestDigest)` 与当前 `fencing_epoch` 重试失败侧。超时、本地行缺失、租约过期、重试预算耗尽或部分成功均严禁单独推断 `ABORT` 或授权补偿/清理（遵循 `storage-physical-consistency-contract.md` §2.4）：仅在持有持久化、经鉴权的权威终态中止决策（Owner D 持久化非准入证明、Owner I 权威拒绝/撤销终态记录、或 Coordinator 持久化 `ABORT` 决策）并完成原子 epoch 校验的对端核验/`TERMINAL_ABORT_FENCE` 后，方可追加幂等补偿/墓碑（绝不回滚已成功库），随后未引用 D5 进入 `QUARANTINED` 按安全保护窗进入 GC（§2.4）；缺失权威终态中止决策时 MUST 保持 `UNKNOWN`/`QUARANTINED`（fail-closed）。

## 3. 跨库全局锁获取顺序与线性化读边界

为消除多域写入的 AB-BA 死锁与持锁阻塞，所有多域写入方 MUST 遵守 **Rank 0**（锁外外部 I/O 铁律）并按严格升序获取存储锁：

- **Rank 0（锁外 I/O 铁律）：** 写入方与协调器严禁（MUST NOT）在持有任何 D1–D5 存储锁或活跃存储写事务期间发起网络或跨进程 RPC（包括 Witness `seal`/`verify`/`resolve_seal`/`read_high_water`、租约续期、远程参与者调用或 D5 外部载体上传/清理 I/O）。; **升序存储锁秩：**
  `Rank 1: D4（事件存储） -> Rank 2: D1（主规范库：D1.a -> D1.b） -> Rank 3: D2（词法索引） -> Rank 4: D3（向量分片） -> Rank 5: D5（外部载体）`

1. **Rank 2 内部子锁序（`D1.a -> D1.b`）与单快照线性化读边界：** 在 Rank 2（`D1`）内部，所有跨表变更 MUST 严格先获取 `D1.a`（主规范表、`commit_watermark`、ForgetFence/屏障元数据），再获取 `D1.b`（`context_version_store`）；严禁逆序获取（`D1.b -> D1.a`），确保与全局锁秩完全无环。`D1.b` 仍为 D1 的逻辑子表面（非第六个 `DomainId` 或独立全局秩）。所有跨 `D1.a` 与 `D1.b` 的受保护读操作 MUST 在同一一致快照内原子校验 `(barrier_state == OPEN, barrier_epoch, 适用 D 签发 ForgetFence, commit_watermark)` 最终可见性边界后方可返回行或上下文头；跨快照拼接读取或陈旧缓存 `OPEN` MUST fail closed。 2. **Phase 1（V3 OD-01）：** D4、D1（`D1.a` + `D1.b`）、D2 共用 Phase 1 共置主存储单次排他写统一事务工作单元（零嵌套存储文件锁，载荷受 `max_single_uow_payload_bytes` 约束）；锁序约束逻辑写入顺序，向独立 D3/D5 的交接严格置于事务释放后（Rank 0）。 3. **Phase 2+ 多存储：** 跨库一致性依托事务性 outbox 交接与单调 `commit_watermark`/`forget_fence_generation` 围栏；任何跨库临界区 MUST 严格遵守升序秩，零逆序加锁、零锁内 RPC。 4. **锁争用 Fail-Closed：** 超过 `busy_timeout`（基线 5 秒）MUST 干净中止并返回 `STORAGE_BUSY_RETRYABLE`，零部分可见性。

## 4. 可证伪一致性与恢复验收向量

| 向量 ID | 故障 / 并发场景 | 预期结果 | 状态 |
|---|---|---|---|
| `SC-5D-01` | D 签发目标围栏 `G+1`、D1 落盘后、D3 清理前崩溃（§2.3），或 D5 孤儿清理与租约暂停期间在途上传并发竞争（§2.4） | D3 按 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 拒绝 `object_generation < G+1` 且不误拒无关目标，收敛后零复活；D5 孤儿保持 `QUARANTINED` 直至满足 `min_grace_window_s >= max(2*lease_ttl_s + 2*clock_skew_s + max_upload_ttl_s, ceil(max_offline_witness_sync_lease_ms / 1000) + 2*clock_skew_s)`（秒级归一化，有限 `max_upload_ttl_s <= 900s`）并经崩溃安全有序 `SWEEP_RESERVED`（`D4` 权威围栏 -> `D1` 传播）在双域持久读回后方可锁外执行 `SWEEP_ELIGIBLE -> SWEPT` | `NOT RUN` |
| `SC-5D-02` | Phase 1 主存储日志截断检查点期间断电且存在活跃读快照（§2.2），或超大 UoW 超过 `max_single_uow_payload_bytes`（§2.1） | 已提交统一事务工作单元经写前日志恢复完整保留，零撕裂页，单快照线性化读边界完好；超过 `max_single_uow_payload_bytes`（默认 `16 MiB`，硬上限 `< 100 MiB`）的载荷在获取写事务前 fail closed 拒绝 | `NOT RUN` |
| `SC-5D-03` | 并发 D4 入口写入、D1（`D1.a -> D1.b`）Forget/上下文更新与外部 RPC（§3） | 严格遵守 Rank 0（零持锁网络/跨进程 RPC）与升序 `D4 -> D1 (D1.a -> D1.b) -> D2 -> D3 -> D5`；单快照线性化读边界强制校验 `barrier_state == OPEN` + 围栏；零 AB-BA 死锁 | `NOT RUN` |
| `SC-5D-04` | Phase 2+ 跨库分裂提交（`PENDING_D4` / `PENDING_D1`）、接管中途崩溃（`ALLOCATED` / `ADOPTING_D4` / `ADOPTING_D1`）、迟到过期协调器、更高 epoch `E+1` 接管或摘要/元组冲突（§2.5） | `D4 -> D1` 两阶段接管（`ALLOCATED -> ADOPTING_D4 -> ADOPTING_D1 -> ACTIVE`）在崩溃恢复时强制跳过半采纳纪元 `E` 至 `E+1`；每次 `commit`/`visibility_transition`/`compensation`/`abort` 原子 epoch 校验阻断陈旧协调器；更高 epoch 继任者复用原 `(PublicationOperationId, RequestDigest)` 续接恢复（同 ID 异摘要或安全绑定元组变更按硬冲突 fail closed）；绝不回滚已成功库，双库持久结果匹配前禁止 D1/D4/D5 外部可见。(a) `PENDING_D4`：D1 结果保持不可读，以原 `(PublicationOperationId, RequestDigest)` 与当前活跃 epoch 重试 D4；超时、本地行缺失、租约过期、重试预算耗尽或部分成功绝不单独推断 `ABORT` 或授权 `COMPENSATED_ABORT`/清理——仅在持久化、经鉴权的权威终态中止决策（Owner D 持久化非准入证明、Owner I 权威拒绝/撤销终态记录、或 Coordinator 持久化 `ABORT` 决策）落盘并完成原子 epoch 校验的 D4 对端核验/`TERMINAL_ABORT_FENCE` 后，方可追加幂等 D1 `COMPENSATED_ABORT`/墓碑，随后未引用 D5 进入 `QUARANTINED` 安全窗 GC（缺失权威终态中止决策时 MUST 保持 `UNKNOWN`/`QUARANTINED` fail-closed）。(b) `PENDING_D1`：持久保留 D4 源事件与幂等记录且不发布 D1/D5，以原 `(PublicationOperationId, RequestDigest)` 与当前活跃 epoch 重试 D1；仅在持久化、经鉴权的权威终态中止决策落盘并完成原子 epoch 校验的 D1 对端核验/`TERMINAL_ABORT_FENCE` 后，方可追加保留原事件的幂等 D4 补偿/中止，随后未引用 D5 进入 `QUARANTINED` 安全窗 GC（缺失权威终态中止决策时 MUST 保持 `UNKNOWN`/`QUARANTINED` fail-closed） | `NOT RUN` |
| `SC-5D-05` | 对抗性 D5 GC 引用创建竞争（新 `PENDING_D1`/`PENDING_D4` 在零引用检查后，或 Phase 2+ 协调器在 D4 与 D1 落盘 `SWEEP_RESERVED` 间隙崩溃期间引用同一摘要）或 `max_upload_ttl_s` 缺失/非有限（§2.4、§3） | D4 本地事务仅核验 D4 本地状态（零已提交 D4 事件/幂等记录与 D4 侧 `PENDING_D1`，绝不跨库断言 D1 侧 `PENDING_D4`）后落盘 D4 `SWEEP_RESERVED` 与单调纪元围栏，D1 准入路径在开启 D1 写事务前锁外（Rank 0）核验 D4 持久化 `SWEEP_RESERVED` 与纪元围栏（强制使用新上传令牌/摘要重新上传，D4 不可达亦 fail closed）并在自身本地 Rank 2 事务内原子校验 D1 本地 `SWEEP_RESERVED` 围栏（零持锁 RPC）；D5 物理删除前协调器执行强制锁外（Rank 0）D1 引用/epoch 复验，若竞争窗口内检测到并发新 D1 准入则立即中止本次 sweep；与 D4 `SWEEP_RESERVED` 竞态的未发布在途 `PENDING_D4` D1 引用仅由持有 `ACTIVE` 任期且持有持久化、经鉴权权威终态中止决策（Owner D 非准入证明、Owner I 拒绝/撤销终态记录或 Coordinator 持久化 `ABORT` 决策）的单主协调器（在 `min_grace_window_s` 逝去并经 D4/D1 各自本地原子 epoch 围栏核验后）经 D4 `TERMINAL_ABORT_FENCE` -> 持久化读回 -> D1 `COMPENSATED_ABORT` 前向墓碑确定性收敛后再落盘 D1 `SWEEP_RESERVED`（严禁仅凭本地行缺失/超时/租约过期/部分成功授权 `COMPENSATED_ABORT`，缺失权威终态中止决策保持 `UNKNOWN`/`QUARANTINED`；零活锁、零越权中止且零误删活跃对象；遇已提交 D4 或 `BOTH_COMMITTED` 冲突一律 fail closed 保持 `QUARANTINED` 并上报 `INTEGRITY_FAILURE`）；步骤 1（D4）与步骤 2（D1）间崩溃后依据 D4 意图幂等重放 D1 传播且绝不复活摘要；D5 物理删除严格在 D4+D1 双域持久读回后且锁外执行（Rank 0）；`max_upload_ttl_s`（或已启用的离线租约边界）缺失、为零或非有限时对象 fail closed 保持 `QUARANTINED` | `NOT RUN` |
## 5. 既有架构不变量映射矩阵（仅限 `I-01`–`I-24`）
本规范严格映射至 `00-governance/architecture-invariants.md` 的既有 24 条不变量（`I-01`–`I-24`），**严禁新增任何新架构不变量**。
- `I-01` | D1（Phase 1 共置主存储/独立主规范库）与 D4 独占写前规范权威；派生 D2/D3 与外部 D5 绝不覆盖规范真相（§1、§2.3） ;; `I-07`、`I-08`、`I-09` | D1.b（`context_version_store`）严格排在 D1.a 之后（`D1.a -> D1.b`），将版本化上下文头绑定至 D1 真相而不直接修改规范记忆，且绝不混淆上下文移除与遗忘（§1、§3.1）; `I-13` | 所有 ForgetFence 与线性化读边界均强制校验精确 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 租户/作用域隔离，遇歧义 fail closed（§2.3、§3.1） ;; `I-16` | 跨 `fencing_epoch` 切换保持稳定 `(PublicationOperationId, RequestDigest)` 操作身份，保障重试与补偿幂等且无重复副作用（§2.5）; `I-17` | 单快照线性化读边界与 `D1.a -> D1.b` 无环子锁序串行化并发上下文版本更新（§3.1） ;; `I-20` | 跨 D1–D5 的单签发者 D ForgetFence 与 `QUARANTINED -> SWEEP_RESERVED -> SWEEP_ELIGIBLE -> SWEPT` D5 孤儿 GC 共同杜绝派生记录与外部载体复活及悬空引用（§2.3、§2.4）; `I-21` | Phase 1 共置（统一事务工作单元）与 Phase 2+ 分库并存，保留逻辑域边界而不强制拆分进程或 crate（§1、§3.2） ;; `I-23`、`I-24` | 中英文镜像（`docs/en/`、`docs/zh-CN/`）保持 1:1 语义等价、稳定标识符一致、元数据一致与精确 Git blob 源版本指针
