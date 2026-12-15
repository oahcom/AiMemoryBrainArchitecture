---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "consistency-recovery normative contract: local-monolith-lifecycle-graceful-drain-and-upgrade-contract"
    canonical_scope_id: "consistency-recovery/local-monolith-lifecycle-graceful-drain-and-upgrade-contract"
    canonical_scope_keywords:
      - "consistency-recovery"
      - "local-monolith-lifecycle-graceful-drain-and-upgrade-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/local-monolith-lifecycle-graceful-drain-and-upgrade-contract.md"
---

# Local-First 模块化单体进程锁、6 阶段启动门禁、优雅排空与 A/B 原子升级回滚契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [10-storage-consistency/local-monolith-lifecycle-graceful-drain-and-upgrade-contract.md](../../../10-storage-consistency/local-monolith-lifecycle-graceful-drain-and-upgrade-contract.md)
- Source revision: 933ebe9f7071f3075fdba3e0e54ab7210c5cb25e

## 1. 范围与零重叠权威

本规范契约用于闭环 `Wave SR23-06`（`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`；收口 `ADR-TEC-009` / `TEC-016` 与 `runtime-overview.md` §18. Open Questions），专攻单实例排他锁与网络文件系统拒入、阻断冷启动 `I-20` 旁路的 6 阶段启动门禁、4 阶段优雅排空与 OS 休眠唤醒时钟跳变校验，以及具备持久化防回滚 epoch 约束的 TUF 风格 A/B 槽位原子升级与自动回滚。本地 IPC 认证与密钥/明文内存清零委托 `SEC19-05 (#3585)`，SQL DDL 与 D5 Blob GC 委托 `SR23-01 (#3600)`。计划 Stage-2 锚点：`13-engineering-decisions/decision-register.md` 与 `05-memory-runtime/runtime-overview.md`。

## 2. `LocalMonolithStartupAndInstanceLockContractV1`（`I-13`、`I-20`）

1. 专用排他锁 `runtime/instance.lock` 采用 OS 原生非阻塞排他文件锁与 close-on-exec 语义；锁竞争 MUST fail-closed 返回 `ERR_MONO_LIFE_LOCK_HELD`。MUST 显式拒绝 NFS/SMB/CIFS 等网络文件系统或无法验证为本地盘的挂载路径（`ERR_MONO_LIFE_UNSUPPORTED_FS`），存储句柄 MUST NOT 经子进程派生继承。
2. 6 阶段严格串行启动门禁：`LOCK_ACQUIRE -> WAL_RECOVER -> SCHEMA_COMPAT -> WITNESS_FENCE_VERIFY -> WATERMARK_CATCHUP -> READY`。各阶段异常 MUST 分别 fail-closed 返回 `ERR_MONO_LIFE_WAL_CORRUPT`、`ERR_MONO_LIFE_SCHEMA_INCOMPATIBLE`、`ERR_MONO_LIFE_FENCE_VERIFY_FAILED` 或 `ERR_MONO_LIFE_WATERMARK_TIMEOUT`。
3. 进入 `READY` 前一切业务读写 MUST 返回 `503 + ERR_MONO_LIFE_NOT_READY`（阻断冷启动 `I-20`/`I-13` 旁路）；仅允许本地存活/就绪探针查询 `NOT_READY` 与当前启动阶段。

## 3. `GracefulDrainAndSleepWakeContractV1`

1. 4 阶段优雅排空（`total_budget_ms: 25000 [TO_VALIDATE]`）：`MARK_DRAINING_AND_STOP_INGRESS -> DRAIN_INFLIGHT_AND_RECLAIM_LEASES -> STOP_OPTIONAL_INFERENCE_WORKER -> WAL_CHECKPOINT_AND_LOCK_RELEASE`。进入 `MARK_DRAINING_AND_STOP_INGRESS` 后新业务请求 MUST 立即返回 `ERR_MONO_LIFE_DRAINING`。
2. 释放锁前运行时 MUST 执行完整持久化日志截断检查点并持久化写入 `clean_shutdown_marker`。若排空或检查点超时超出 `total_budget_ms`，运行时 MUST 返回 `ERR_MONO_LIFE_DRAIN_TIMEOUT`、不写入 `clean_shutdown_marker`（强制下次启动执行完整 `WAL_RECOVER`）并以非零状态码退出。
3. 捕获 OS 休眠/唤醒时钟跳变（单调时钟与挂钟偏差或挂钟跳变超过阈值 `[TO_VALIDATE]`）后，运行时 MUST 暂停依赖租约的准入并强制重校验全量活跃租约、离线 Witness 租约与 `ForgetFence`，立即失效过期租约（`I-13`、`I-20`）。

## 4. `AtomicUpgradeAndRollbackGuardContractV1`（`I-16`、`I-22`）

1. TUF 风格 `UpgradeBundleManifestV1`（`monotonic_bundle_epoch`、`expires_at_utc`、Ed25519 签名）驱动 A/B 槽位（`slot_a`/`slot_b`）与原子 `active_slot.json` 切换：`PRE_UPGRADE_QUIESCE -> SNAPSHOT_AND_MIGRATE -> ATOMIC_SLOT_SWITCH -> TRIAL_BOOT (max_attempts: 2, soak_seconds: 30 [TO_VALIDATE]) -> COMMITTED | ROLLBACK_EXEC`。
2. **权威防回滚与防冻结保护**：`active_slot.json` 为 `committed_bundle_epoch` 与 `rejected_bundle_epochs` 的唯一持久化权威来源（仅通过临时文件写入 + 持久化落盘 + 原子重命名 + 父目录落盘更新）。进入 `PRE_UPGRADE_QUIESCE` 前，升级器 MUST 校验 Ed25519 签名、强制严格单调递增（`manifest.monotonic_bundle_epoch > committed_bundle_epoch`）、拒绝任何位于 `rejected_bundle_epochs` 中的 epoch，并强制新鲜度校验（`now_utc < manifest.expires_at_utc`）。任何签名错误、旧/同代 epoch、过期清单或 epoch 状态读写失败 MUST fail-closed 返回 `ERR_MONO_LIFE_UPGRADE_VERIFY_FAILED` 且不得修改活跃槽位。
3. **崩溃与回滚下的 Epoch 单调性**：`committed_bundle_epoch` MUST 仅在 `TRIAL_BOOT` 完成 `soak_seconds` 并持久化进入 `COMMITTED` 时推进。当 `TRIAL_BOOT` 失败（`ERR_MONO_LIFE_UPGRADE_TRIAL_FAILED`）、试运行崩溃或执行 `ROLLBACK_EXEC` 时，MUST 幂等恢复上一健康槽位与升级前快照，同时 `committed_bundle_epoch` MUST NOT 回退至既有已提交下界之下（并将失败的试运行 epoch 记入 `rejected_bundle_epochs`）。若升级前快照缺失或不可验证，`ROLLBACK_EXEC` MUST fail-closed 返回 `ERR_MONO_LIFE_ROLLBACK_SNAPSHOT_MISSING`。
4. 显式错误码：`ERR_MONO_LIFE_LOCK_HELD`、`ERR_MONO_LIFE_UNSUPPORTED_FS`、`ERR_MONO_LIFE_NOT_READY`、`ERR_MONO_LIFE_WAL_CORRUPT`、`ERR_MONO_LIFE_SCHEMA_INCOMPATIBLE`、`ERR_MONO_LIFE_FENCE_VERIFY_FAILED`、`ERR_MONO_LIFE_WATERMARK_TIMEOUT`、`ERR_MONO_LIFE_DRAINING`、`ERR_MONO_LIFE_DRAIN_TIMEOUT`、`ERR_MONO_LIFE_UPGRADE_VERIFY_FAILED`、`ERR_MONO_LIFE_UPGRADE_TRIAL_FAILED`、`ERR_MONO_LIFE_ROLLBACK_SNAPSHOT_MISSING`。

## 5. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR23-06-01` | 并发双实例启动与 NFS/SMB 路径注入分别返回 `ERR_MONO_LIFE_LOCK_HELD` 与 `ERR_MONO_LIFE_UNSUPPORTED_FS`。 |
| `GATE-SR23-06-02` | 在 `WITNESS_FENCE_VERIFY` 完成前注入读写请求 100% 返回 `503 + ERR_MONO_LIFE_NOT_READY`（零冷启动遗忘泄漏）。 |
| `GATE-SR23-06-03` | `SIGTERM` 优雅排空拒绝新入站请求（`ERR_MONO_LIFE_DRAINING`），完成在途排空、持久化日志截断检查点与 `clean_shutdown_marker` 落盘。 |
| `GATE-SR23-06-04` | 模拟 OS 休眠唤醒时钟跳变强制重校验活跃租约与 `ForgetFence` 并即时失效过期租约。 |
| `GATE-SR23-06-05` | `TRIAL_BOOT` 连续失败 2 次自动幂等切回上一健康槽位并恢复升级前快照且不回退 `committed_bundle_epoch`（`I-16`）；合法签名的旧代（`monotonic_bundle_epoch <= committed_bundle_epoch`）、过期（`now_utc >= expires_at_utc`）或 epoch 不可读升级均 fail-closed 返回 `ERR_MONO_LIFE_UPGRADE_VERIFY_FAILED`。 |
| `GATE-SR23-06-06` | `I-23`/`I-24` 双语镜像完整对等校验通过。 |
