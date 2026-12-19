---
document_metadata:
  domain: consistency-recovery
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3118：Phase 1 SQLiteDurabilityProfile-V1 Intent/Lease 围栏契约"
        - "Issue #3472 (SR20-05)：已合并收敛至本唯一 Phase 1 Intent/Lease SSOT"
        - "Issue #4245 (SSOT-4)：统一单调时钟 Intent/Lease SSOT、状态机与错误码"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "面向 Issue #3118、#3472 与 #4245 的 Phase 1 统一纯架构 SSOT 契约中文镜像；不主张 Tier 2 运行时崩溃/掉电验证。"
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
    canonical_scope: "Phase 1 SQLiteDurabilityProfile-V1 Intent/Lease 统一 SSOT 中文镜像（#3118、#3472、#4245）"
    canonical_scope_id: "consistency-recovery/sqlite-durability-profile-v1-intent-lease-fencing-contract"
    canonical_scope_keywords:
      - "sqlite"
      - "durability"
      - "intent-lease"
      - "fencing"
      - "storage-consistency"
      - "monotonic-clock"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md"
    en: "docs/en/10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md"
    zh-CN: null
---

- 源规范：[Canonical source](../../../10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md)
- 源版本：e217f9a3cd22a9e9744041f5fb66ba24260ec2ce

# Phase 1 SQLiteDurabilityProfile-V1 Intent/Lease 围栏与权限边界契约（统一 SSOT）

- 状态：**草案拟议契约 / 信息性说明（待 Owner D/E/G 批准）**
- 权威与合并声明：本文档是依据 Issue `#4245`（`SSOT-4`）将 `#3118` 与 `#3472`（`SR20-05`）合并后的**唯一 Phase 1 Intent/Lease 与短事务单一真相源（SSOT）**。配套文档 `10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md`（`SR20-05`）作为非规范对齐垫片指向本文档。§§1–5 中的 RFC 2119 关键词（`MUST`、`MUST NOT`）仅表达**拟议**契约要求，须经 Owner 正式批准后方可生效；本文档不引入超出 `I-01`–`I-24` 的新顶层不变量，且不主张 Tier 2 运行时一致性验证。

## 1. 权限边界、Mode A 范围与 CMS §17 冲突裁决

Owner D（`03-memory-brain`）是 `CanonicalCommitCursor` 与 `ForgetFence` 的唯一逻辑权威。在 **Phase 1（Mode A：单机 `brain.sqlite` 同库主存储，V3 OD-01）**下，`10-storage-consistency` 严格作为物理持久化与原子性适配契约（`SQLiteDurabilityProfile-V1`）运行，MUST NOT 充当独立逻辑权威。依据 `OPEN-STORAGE-01`，Owner G 的物理意图/可见性回执仅记录存储持久化状态，MUST NOT 推进 Owner D（规范/遗忘）、Owner E（编译器）或 Owner I（授权/擦除）语义状态机。`03-memory-brain/canonical-memory-store.md` §17 中将 Forget Fence 权威归属 Owner I 的历史措辞已被 `AID-2026-089` 与 `01-system-architecture/forget-fence-and-completion-contract.md` 取代；严禁双权威语义。本地 `lease_epoch` / `storage_fencing_clock` 令牌仅限于 Phase 1 `brain.sqlite` 内部，MUST NOT 与 Phase 2+ 分布式 `fencing_epoch` 或 `barrier_epoch` 混淆。

## 2. 防脑裂 Intent/Lease 状态机与单调时钟不变量

**单调时钟与有界偏斜窗口（严禁挂钟判过期）：** 租约过期与孤儿回收 MUST 严格基于 SQLite 持久化的**单调逻辑租约截止时间**（`lease_deadline_mono_ms`）加显式有界时钟偏斜宽限窗口（`clock_skew_grace_ms`，与 `five-domain-physical-consistency-and-lock-order.md` §2.4 对齐）。**严禁**使用 UTC 挂钟比较（`now_utc > lease_expires_at_utc`）判定租约过期或触发孤儿清理，以彻底消除 NTP 校时或休眠唤醒跳变导致的活跃写者误杀与孤儿滞留漏洞。审计时间戳（`created_at_utc`、`updated_at_utc`）仅作信息性遥测用途。

**跨重启单调时钟域（`boot_id` / `clock_epoch`）、重启围栏与重新定基（Fail-Closed）：** 由于单调时钟在进程、容器、虚拟机或宿主机重启后会重置，裸 `lease_deadline_mono_ms` 与 `permission_attestation.expires_at_mono_ms` 仅在**同一 `(boot_id, clock_epoch)` 时钟域内**（且对授权证明而言仅在单一 `lease_epoch` 内）有效；**严禁**跨重启比较持久化 `lease_deadline_mono_ms` 或 `expires_at_mono_ms` 与新时钟域下的实时单调时钟值（违者返回 `ERR_CLOCK_DOMAIN_MISMATCH`）。每次启动/恢复时，协调器 MUST 在短 `BEGIN IMMEDIATE` 事务内原子写入新的 `(current_boot_id, current_clock_epoch = prior.clock_epoch + 1)` 至 `storage_clock_domain`。凡非终态意图（`PENDING`、`LEASED` 或 `EXPIRED`）满足 `persisted.boot_id != current_boot_id` 或 `persisted.clock_epoch != current_clock_epoch`，MUST **立即视为已过期/可抢占（Fail-Closed）**，不得做跨重启裸单调期限比较：(1) 旧时钟域下的 `LEASED` 意图 MUST 立即迁移为 `LEASED -> EXPIRED` 并严格推进 `storage_fencing_clock.highest_fencing_token`（`T' > T`），确保任何残余僵尸写者均收到 `LEASE_EPOCH_STALE`；(2) 旧时钟域下的 `PENDING` 意图 MUST 立即进入孤儿崩溃恢复边界（不可恢复则 `PENDING -> ABORTED`，可回收则 `PENDING -> EXPIRED`）；(3) 显式重租（`EXPIRED -> LEASED`）或任何续租 MUST 将 `(boot_id, clock_epoch)` 重新定基为 `(current_boot_id, current_clock_epoch)`，递增 `lease_epoch`，严格基于新时钟域计算全新 `lease_deadline_mono_ms`，并**使所有旧版 Owner I `permission_attestation` 失效**；(4) Txn 2 在校验 `now_mono_ms <= expires_at_mono_ms` 之前 MUST 校验精确相等 `(permission_attestation.boot_id, permission_attestation.clock_epoch, permission_attestation.lease_epoch) == (storage_clock_domain.current_boot_id, storage_clock_domain.clock_epoch, current_intent.lease_epoch)`，并在每次重启或续租后强制在 Rank 0 重新授权。

**逻辑存储表：**
- `storage_clock_domain(domain_key PK, current_boot_id, clock_epoch)` — 持久化单调时钟域标识与每次重启严格单调递增的化身计数器。
- `storage_fencing_clock(scope_key PK, highest_fencing_token)` — 按作用域严格单调递增的本地围栏计数器（`I-13`、`I-16`）。
- `storage_write_intents(intent_id PK, idempotency_key UNIQUE, operation_type, target_scope_ref, lease_owner, lease_epoch, boot_id, clock_epoch, lease_deadline_mono_ms, clock_skew_grace_ms, state ∈ {PENDING, LEASED, COMMITTED, ABORTED, EXPIRED}, owner_domain_ref, created_at_utc, updated_at_utc)`。

**跨记录原子 1:1 身份与租约绑定（`storage_write_intents` ↔ `compile_outbox`）：** 当 `storage_write_intents` 行支撑编译发件箱发布（`03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md`）时，`compile_outbox` MUST 持有在 Txn 1 内原子持久化且不可变的 1:1 外键身份列 `compile_intent_id NOT NULL UNIQUE REFERENCES storage_write_intents(intent_id)`（配合 `PRAGMA foreign_keys=ON`），且 `storage_write_intents.lease_epoch` 与 `compile_outbox.lease_fence_token` MUST 在同一 `brain.sqlite` `BEGIN IMMEDIATE` 事务内保持**原子 1:1 绑定**：Txn 1 租约获取（`PENDING -> LEASED`）、过期重租（`EXPIRED -> LEASED`）、抢占及任何 `lease_epoch + 1` 续租均 MUST 原子绑定 `current_outbox.compile_intent_id == current_intent.intent_id` 并将 `current_outbox.lease_fence_token == current_intent.lease_epoch` 设为完全相同的严格单调值。在 Txn 2（`AtomicWriteUnitOfWork`）中，严禁跨 Intent 错配（且因 `lease_epoch` 未声明跨不同 Intent 全局唯一，仅凭租约数值相等不足以证明无错配）：Txn 2 MUST 显式同时校验全部三项：(a) 端到端跨记录身份相等（`incoming.compile_intent_id == current_outbox.compile_intent_id == current_intent.intent_id == permission_attestation.valid_at_intent_id`、`current_intent.state == LEASED` 且 `current_outbox.state == IN_FLIGHT`）；(b) 不可变发件箱主键与载荷摘要绑定（`incoming.outbox_id == current_outbox.outbox_id` 且 `incoming.payload_digest == current_outbox.payload_digest`）；以及 (c) 租约纪元相等（`permission_attestation.lease_epoch == current_intent.lease_epoch == current_outbox.lease_fence_token == incoming.lease_fence_token`）；任何 `incoming` 跨 Intent 错配、`outbox_id`/载荷摘要不匹配、状态不符、数值偏离或陈旧令牌 MUST 立即 fail-closed 拒绝并返回 `LEASE_EPOCH_STALE`。

每次提交 MUST 原子执行 CAS 校验 `incoming.intent_id == current.intent_id`（对于编译发件箱支撑的提交，同时校验 `incoming.compile_intent_id == current_outbox.compile_intent_id == current_intent.intent_id`、`incoming.outbox_id == current_outbox.outbox_id` 与 `incoming.payload_digest == current_outbox.payload_digest`）以及 `incoming.lease_epoch == current.lease_epoch`（严格单调），且 `commit_watermark` MUST 在单写者 `BEGIN IMMEDIATE` 提交点内无空洞原子分配（`ABORTED` 与 `EXPIRED` 意图 MUST NOT 消耗或阻塞水位线）。

**常规读隔离（`v_visible_*`）：** 所有常规读查询 MUST 过滤 `state = 'COMMITTED'`（经由 `v_visible_*` 视图/谓词）。处于 `PENDING`、`LEASED`、`EXPIRED` 或 `ABORTED` 状态的意图与暂存载荷 MUST 对常规读者零可见（`I-13`、`I-20`）。

| 当前状态 | 触发事件 | 下一状态 | 规范性不变量与统一错误码 |
|---|---|---|---|
| `PENDING` | 获取有效租约（`lease_epoch + 1`） | `LEASED` | 单活跃写者持有严格单调 `lease_epoch`；记录对 `v_visible_*` 保持隐藏。 |
| `PENDING` | 孤儿崩溃恢复超时（同域单调截止时间 + 宽限过期，或跨重启 `boot_id`/`clock_epoch` 变更；可回收） | `EXPIRED` | 未获租孤儿转入可回收隐藏态；MUST NOT 消耗或阻塞 `commit_watermark`。 |
| `PENDING` | 孤儿崩溃恢复（不可恢复孤儿中止）或显式取消/校验拒绝 | `ABORTED` | 终态隐藏；零可见副作用；MUST NOT 消耗或阻塞 `commit_watermark`。 |
| `LEASED` | 有效 CAS(`lease_epoch`) 可见性翻转提交 | `COMMITTED` | 原子分配无空洞 `commit_watermark`；载荷转为 `v_visible_*` 可见快照。 |
| `LEASED` | 写者中止或 fail-closed 错误 | `ABORTED` | 终态隐藏；读者仅可见此前 `COMMITTED` 快照。 |
| `LEASED` | 同域超过 `lease_deadline_mono_ms + clock_skew_grace_ms` 或跨重启 `boot_id`/`clock_epoch` 变更 | `EXPIRED` | 协调器立即推进 `storage_fencing_clock`（`T' > T`）且禁止跨重启比较裸单调值；陈旧写者失去围栏权并收到 `LEASE_EPOCH_STALE`。 |
| `EXPIRED` | 重租约恢复（`lease_epoch + 1` 并重新定基至 `(current_boot_id, current_clock_epoch)`） | `LEASED` | 新写者递增 `lease_epoch`、重新定基时钟域元组与 `lease_deadline_mono_ms`，并强制在 Rank 0 获取绑定到新 `(boot_id, clock_epoch, lease_epoch)` 的全新 `permission_attestation`；旧持有者与旧证明均保持被围栏拦截（`LEASE_EPOCH_STALE` / `ERR_CLOCK_DOMAIN_MISMATCH`）。 |
| `EXPIRED` | 恢复中止 / 隐藏行回收 | `ABORTED` | 终态隐藏；回收隐藏载荷行；不影响水位线。 |
| `COMMITTED` | 同一 `(intent_id, idempotency_key)` 幂等崩溃重入 | `COMMITTED` | MUST 返回 `ALREADY_COMMITTED` 以支持确定性回执重建（`I-16`）。 |

**发布门禁可见性投影标签（`PREPARED_HIDDEN` / `COMMITTED_VISIBLE` / `ABORTED_HIDDEN`）与退役 `#3472` 完整无歧义映射（唯一全函数）：** `03-memory-brain/forget-fence-operation-and-publication-gate.md`（§7.1 `PublicationGateCommitProof.intent_state`、Phase 3.6 §3.2 与 Phase 1 解耦裁决）中的 `PREPARED_HIDDEN`、`COMMITTED_VISIBLE`、`ABORTED_HIDDEN` 属于**派生的发布门禁可见性投影标签**——既不是独立于存储层的第二套状态机，也不是可混用的自由别名。物理持久化与 CAS 转换 MUST 严格且唯一地运行在 5 态枚举 `storage_write_intents.state ∈ {PENDING, LEASED, COMMITTED, ABORTED, EXPIRED}` 上，`PublicationGateCommitProof.intent_state` 由以下确定性全函数唯一投影得出：
- `PREPARED_HIDDEN` ← 物理非终态隐藏集合 `{PENDING, LEASED, EXPIRED}` 的唯一投影（对 `v_visible_*` 零可见；歧义/超时意图保持 `PREPARED_HIDDEN` 并维持重叠 Forget 屏障开启直至对账完成）。旧版 `#3472`（`SR20-05`）向物理态迁移时：未获租 `PREPARED_HIDDEN` -> `PENDING`，已持租 `PREPARED_HIDDEN` -> `LEASED`，`COMMIT_PENDING` -> `LEASED`。
- `COMMITTED_VISIBLE` ← 物理终态 `COMMITTED` 的唯一 1:1 投影（同时取代旧版 `#3472` `VISIBLE_COMMITTED`；带无空洞 `commit_watermark` 原子进入 `v_visible_*` 可见）。
- `ABORTED_HIDDEN` ← 物理终态 `ABORTED` 的唯一 1:1 投影（同时取代旧版 `#3472` `ABORTED_CLEANED`；永久隐藏、零可见、不影响水位线）。
- **唯一投影转换规则：** 可见性投影仅允许 `PREPARED_HIDDEN -> COMMITTED_VISIBLE`（唯一由有效 CAS(`lease_epoch`) 下的物理 `LEASED -> COMMITTED` 触发）与 `PREPARED_HIDDEN -> ABORTED_HIDDEN`（唯一由物理 `{PENDING, LEASED, EXPIRED} -> ABORTED` 触发）；`COMMITTED_VISIBLE` 与 `ABORTED_HIDDEN` 均为不可逆终态投影。旧版错误码 `ERR_STALE_FENCING_TOKEN` 已由统一错误码 `LEASE_EPOCH_STALE` 取代。

**孤儿崩溃恢复边界（`PENDING -> ABORTED | EXPIRED`）：** 针对未获租 `PENDING` 意图的崩溃恢复，当意图不可恢复（如载荷损坏、作用域失效、策略禁止重试）时，恢复协调器 MUST 直接转入 `ABORTED`；仅当意图结构有效且超过单调孤儿恢复超时加宽限窗口、具备显式重租（`EXPIRED -> LEASED`）或延迟清理（`EXPIRED -> ABORTED`）资格时，才转入 `EXPIRED`。两种路径均严格遵守 fail-closed 水位线不变量：`ABORTED` 与 `EXPIRED` MUST NOT 分配、消耗、推进或阻塞 `commit_watermark`。

## 3. 短 `BEGIN IMMEDIATE` 不变量、Rank 0 锁外 I/O 与持久化基线

每个 Phase 1 SQLite 写事务 MUST 以 `BEGIN IMMEDIATE` 开启，执行统一 `PRAGMA busy_timeout`（基线 5s），并遵守 `max_write_txn_ms`（默认 `50 ms`，`I-22`）。多步或需外部协调的写入 MUST 拆分为两段短 `BEGIN IMMEDIATE` 事务（Txn 1：持久化 `PENDING`/`LEASED` 隐藏意图并立即提交；Rank 0 锁外外部协调/鉴权；Txn 2：原子 CAS(`lease_epoch`) 翻转至 `COMMITTED`）。在开启的 `BEGIN IMMEDIATE` 事务内，实现 MUST 仅执行有界本地元数据与意图写入，MUST NOT 执行网络 I/O、外部回调、Owner I 远程 RPC、LLM/推理调用或无界扫描（Rank 0 锁外 I/O 铁律）；任何在写锁内发起禁止外部 I/O 的行为 MUST 快速失败并返回 `ERR_LOCK_HOLD_VIOLATION`。持久化基线要求 SQLite WAL 模式、`PRAGMA synchronous=FULL`、`PRAGMA foreign_keys=ON` 与单写者串行化。发生锁竞争时，`SQLITE_BUSY` MUST 返回可重试的 `STORAGE_BUSY_RETRYABLE`，MUST NOT 静默降级持久化级别。

## 4. 统一规范错误码表

| 统一规范错误码 | 取代的旧码 | 触发条件与 Fail-Closed 处置 |
|---|---|---|
| `LEASE_EPOCH_STALE` | `ERR_STALE_FENCING_TOKEN`（`#3472`） | CAS 提交时 `lease_epoch` / `storage_fencing_clock` 陈旧、不匹配或已被围栏拦截；fail-closed 中止且零可见性。 |
| `ALREADY_COMMITTED` | — | 对已 `COMMITTED` 意图的幂等重放/崩溃重入；返回持久化回执且零重复可见性翻转（`I-16`）。 |
| `STORAGE_BUSY_RETRYABLE` | — | SQLite `SQLITE_BUSY` / 5s 锁获取超时；干净中止，零部分写入且不降级持久化。 |
| `ERR_LOCK_HOLD_VIOLATION` | — | 在活跃 `BEGIN IMMEDIATE` 写锁内尝试发起外部 RPC、外部鉴权等待或网络 I/O（违反 Rank 0）；快速失败。 |
| `ERR_CLOCK_DOMAIN_MISMATCH` | — | 在线期限评估时持久化 `(boot_id, clock_epoch)` 与当前 `storage_clock_domain` 不一致；fail-closed，严禁跨重启比较裸单调值，强制触发重启围栏恢复（`-> EXPIRED` 并推进 `storage_fencing_clock`）。 |

## 5. F8 两级门禁分离与 Fail-Closed 负向向量

| 门禁层级 | 范围 | 验证边界 |
|---|---|---|
| Tier 1（拟议规范契约——待批准） | 统一 Phase 1 权限边界、单调时钟 Intent/Lease 5 态机、短 `BEGIN IMMEDIATE` + Rank 0 锁外 I/O 不变量 | `10-storage-consistency` 中的拟议纯架构 SSOT 契约，待 Owner D/E/G 批准；零 `crates/**` 修改。 |
| Tier 2（运行时实证） | 崩溃、掉电、NTP 挂钟跳变免疫与 `SQLITE_BUSY` 故障注入测试 | 下游运行时验证实证（`NOT RUN`）；本 Phase 1 设计契约不主张已达成。 |

Fail-Closed 负向向量：(1) 陈旧 `lease_epoch` 提交 MUST 以 `LEASE_EPOCH_STALE` 失败；(2) 对 `COMMITTED` 意图的重复提交 MUST 返回 `ALREADY_COMMITTED`；(3) 锁竞争 MUST 返回 `STORAGE_BUSY_RETRYABLE`；(4) 任何禁止的事务内 I/O 或外部等待 MUST 以 `ERR_LOCK_HOLD_VIOLATION` 快速失败且零部分写入；(5) NTP 挂钟向前或向后跳变 MUST NOT 触发过早租约过期或阻塞单调孤儿回收；(6) 进程/宿主机重启后（`boot_id` 或 `clock_epoch` 变更），旧时钟域下任何非终态意图 MUST 立即转为 `EXPIRED`/可抢占并推进 `storage_fencing_clock`（绝不允许通过跨重启裸 `lease_deadline_mono_ms` 比较继续存活），且重租 MUST 重新定基 `(boot_id, clock_epoch)` 后再计算新期限。
<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
