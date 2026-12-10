---
document_metadata:
  domain: consistency-recovery
  role: design-specification
  steward: "Owner D (co-sign Owner E)"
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
      last_verified_date: "2026-12-10"
      last_verification_note: "Pure-architecture Phase 1 contract for Issue #3118; does not claim Tier 2 runtime crash/power-loss verification."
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
    canonical_status: Non-Canonical
    canonical_scope: "Phase 1 SQLiteDurabilityProfile-V1 Intent/Lease fencing, authority boundary, and CMS §17 conflict resolution for Issue #3118"
    canonical_scope_id: "consistency-recovery/sqlite-durability-profile-v1-intent-lease-fencing-contract"
    canonical_scope_keywords:
      - "sqlite"
      - "durability"
      - "intent-lease"
      - "fencing"
      - "storage-consistency"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md"
---

# Phase 1 SQLiteDurabilityProfile-V1 Intent/Lease 围栏与权威边界契约

- 源规范：[10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md](../../../10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md)
- 源版本：2b5891ad172a5adf6b5c6e4f7a6fde7a175ee205
- English mirror：[EN](../../en/10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md)
- 状态：**Draft Proposed Contract / Informative（拟议草案契约 / 待 Owner D/E 批准）**
- 权威说明：本文为待 Owner D/E 批准的**拟议草案契约**（`normative_status: Informative`）。正文第 1–4 节中的 RFC 2119 关键词（`MUST`、`MUST NOT`）仅表达**拟议**契约要求，仅在获得正式 Owner 批准并升格为 `Normative` 后生效；本文不宣称现行规范效力或 Tier 2 运行时符合性。


## 1. 权威边界与 CMS §17 冲突消解

Owner D（`03-memory-brain`）是 `CanonicalCommitCursor` 与 `ForgetFence` 的唯一逻辑权威。在 Phase 1 中，`10-storage-consistency` 严格作为物理持久性与原子性适配契约（`SQLiteDurabilityProfile-V1`），MUST NOT 作为独立逻辑权威运行。`03-memory-brain/canonical-memory-store.md` §17 中将 Forget Fence 归属 Owner I 的历史表述已被 `AID-2026-089` 与 `01-system-architecture/forget-fence-and-completion-contract.md` 权威替代，不允许任何双重权威语义。

## 2. 防脑裂 Intent/Lease 状态机

租约过期由 SQLite 持久化的单调逻辑租约截止时间及显式有界时钟偏移宽限窗口共同治理。每次提交 MUST 原子 CAS 校验严格单调的 `lease_epoch`，且 `commit_watermark` MUST 在单写者 `BEGIN IMMEDIATE` 提交点内无空洞地原子分配（`ABORTED` 与 `EXPIRED` 意图 MUST NOT 消耗或阻塞水位线）。

| 当前状态 | 触发事件 | 下一状态 | 规范不变量与错误码 |
|---|---|---|---|
| `PENDING` | 获取有效租约（`epoch + 1`） | `LEASED` | 单一活跃写者持有严格单调 `lease_epoch`。 |
| `PENDING` | 孤儿崩溃恢复超时（可回收 TTL 过期） | `EXPIRED` | 未获租约的孤儿意图超时转为可回收状态；MUST NOT 消耗或阻塞 `commit_watermark`。 |
| `PENDING` | 孤儿崩溃恢复（不可恢复/未获租约孤儿中止） | `ABORTED` | 终态隐藏；未获租约即 Fail-Closed 中止的孤儿意图 MUST NOT 消耗或阻塞 `commit_watermark`。 |
| `PENDING` | 显式取消或校验拒绝 | `ABORTED` | 终态隐藏；零可见副作用；MUST NOT 消耗或阻塞 `commit_watermark`。 |
| `LEASED` | 有效 CAS（`lease_epoch`）提交 | `COMMITTED` | 原子分配无空洞 `commit_watermark`；快照对外可见。 |
| `LEASED` | 写者中止或 Fail-Closed 错误 | `ABORTED` | 终态隐藏；读端仅观测既有 `COMMITTED` 快照。 |
| `LEASED` | 超出逻辑租约截止时间与宽限窗口 | `EXPIRED` | 过期写者丧失围栏权；后续提交返回 `LEASE_EPOCH_STALE`。 |
| `EXPIRED` | 重新租约恢复（`epoch + 1`） | `LEASED` | 新写者递增 `lease_epoch`；旧持有者保持受围栏阻断。 |
| `EXPIRED` | 恢复中止 | `ABORTED` | 终态隐藏；水位线不受影响。 |
| `COMMITTED` | 同一意图的幂等崩溃重入 | `COMMITTED` | MUST 返回 `ALREADY_COMMITTED` 以支持确定性回执重建。 |

**孤儿崩溃恢复边界（`PENDING -> ABORTED | EXPIRED`）**：对未获租约的 `PENDING` 意图执行崩溃恢复时，若该意图不可恢复（如载荷不完整/损坏、作用域失效或策略禁止重试），恢复协调器 MUST 将其直接跃迁至 `ABORTED`；仅当意图结构有效但超过有界孤儿恢复超时且允许后续显式重新租约（`EXPIRED -> LEASED`）或延迟清理（`EXPIRED -> ABORTED`）时，才跃迁至 `EXPIRED`。无论进入 `ABORTED` 还是 `EXPIRED`，均须严格满足 Fail-Closed 水位线不变量：被中止或过期的意图 MUST NOT 分配、消耗、推进或阻塞 `commit_watermark`。


## 3. 短 `BEGIN IMMEDIATE` 事务不变量与持久性基线

在打开的 `BEGIN IMMEDIATE` 事务内部，实现 MUST 仅执行有界本地元数据与意图写入，且 MUST NOT 执行网络 I/O、外部回调、LLM 或推理调用或无界扫描。基线持久性要求 SQLite WAL 模式、同步持久刷盘语义与单写者串行化。发生锁竞争时，`SQLITE_BUSY` MUST 返回可重试的 `STORAGE_BUSY_RETRYABLE`，且 MUST NOT 静默降级持久性。

## 4. F8 两层门禁分离与 Fail-Closed 向量

| 门禁层级 | 范围 | 验证边界 |
|---|---|---|
| Tier 1（拟议规范契约——待批准） | Phase 1 权威边界、Intent/Lease 状态机、短 `BEGIN IMMEDIATE` 不变量 | `10-storage-consistency` 中待 Owner D/E 批准的拟议纯架构契约；零 `crates/**` 修改。 |
| Tier 2（运行时证据） | 崩溃、掉电与 `SQLITE_BUSY` 故障注入测试 | 下游运行时验证证据；本 Phase 1 设计契约不宣称已交付。 |

负向 Fail-Closed 向量：（1）过期 `lease_epoch` 提交 MUST 返回 `LEASE_EPOCH_STALE`；（2）对 `COMMITTED` 意图的重复提交 MUST 返回 `ALREADY_COMMITTED`；（3）锁竞争 MUST 返回 `STORAGE_BUSY_RETRYABLE`；（4）任何禁止的事务内 I/O 或外部等待 MUST Fail-Closed 拒绝，零部分写入或幽灵状态。
