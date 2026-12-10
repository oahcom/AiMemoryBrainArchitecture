# Context 协调可恢复 Saga、11 类漂移矩阵、G-CON-01..07 与 CVI-01..08 契约（CM19-05）

- 源规范：[`06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md`](../../../06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md)
- 源版本：8287fd4a84ef53cd553b434f277f328f31a9feaf

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3765`（`CM19-05`，Owner G 主责；Owner D/F/H/I 会签）。
- **Stage 1 范围**：形式化 11 类条目漂移补偿决策矩阵、可恢复 CAS-Rebase 协调 Saga 与 `G-CON-01..07` 竞态线性化，以及 `CVI-01..08` 声明式不可变一致性测试向量。
- **显式非重叠边界**：不重复 `CM16-04`（`#3493`）、`CM17-05`（`#3541`）、`CM17-06`（`#3542`）或 `CM18-05`（`#3660`）。Stage 2 回链更新 `06-memory-context/context-reconciliation.md` 与 `06-memory-context/context-version-immutability-decision.md`。
- **约束不变量**：`I-07`、`I-08`、`I-10`、`I-14`、`I-16`、`I-17`、`I-20`、`I-22`、`I-23`、`I-24`。
- **校准规则**：`max_cas_rebase_attempts`、退避策略、扇出与重连收敛参数均标注 `[TO_VALIDATE]`（`I-22`）。

## 2. `EntryDriftClassificationAndCompensationTable`
1. **严格全序优先级表（最小 `priority_rank` 胜出）**：
   - `Forgotten`(1) > `PermissionRevoked`(2) > `ScopeMismatch`(3) > `Retracted`(4) > `Unknown`(5) > `Expired`(6) > `ConflictChanged`(7) > `SourceUnavailable`(8) > `Superseded`(9) > `StaleRevision`(10) > `Valid`(11)。
2. **强制补偿语义**：
   - `Forgotten`、`PermissionRevoked`、`ScopeMismatch`、`Retracted` 强制立即写入持久化 `deny_tombstone`。
   - `ConflictChanged` 强制 `DEFER_AND_PRESERVE_DISPUTE`，完整保留 `competing_claim_refs[]` 与溯源（严禁单方静默替换，`I-14`）。
   - `Unknown` 强制 `BLOCK_FAIL_CLOSED`；Context `REMOVE` 严禁触发 Canonical Forget（`I-07`/`I-08`）。

## 3. `ResumableReconciliationSagaAndRaceLinearizationContract`
1. **检查点信封与不可逆枢轴**：
   - 绑定复合幂等键 `(trigger_id, scope_ref, target_watermark_vector, payload_hash)`，各权威游标类型分离，严禁折叠为单一整数。
   - `STAGE_3_TOMBSTONE_INSTALLED` 为不可逆前向收敛枢轴：Step 4..10 崩溃恢复必须重载持久化墓碑及最新 `D ForgetFenceCursor`/`I PermissionEpoch`，严禁复活已墓碑化条目。
   - 重试受 `max_cas_rebase_attempts [TO_VALIDATE]` 与 `cas_backoff_policy [TO_VALIDATE]` 约束，耗尽后转 `BLOCKED_CAS_BUDGET_EXHAUSTED`。
2. **`G-CON-01..07` 竞态线性化**：
   - 为全部 7 类竞态（`G-CON-01..07`）绑定精确线性化点与胜出谓词；Forget（`G-CON-05`）与 Permission Revocation（`G-CON-06`）在可见性跃迁或最终提交前恒胜，CAS 失败后的 rebase 必须重过 D 围栏与 I 权限门禁（`I-17`/`I-20`）。

## 4. `CVI01To08ImmutabilityConformanceMatrix`
- 为 `CV-IMM-01`（`CVI-01..08`）提供正/负向声明式一致性向量，彻底将不可变 `ContextVersion` 内核与外部可变运行态（`current_head_pointer`、投递尝试、`Applied` 证明、健康态、索引/缓存）隔离。
- 任何原地修改已提交 `ContextVersion` 或内嵌可变投递/`Applied` 态的尝试 100% 触发 `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` / `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED`。

## 5. Fail-Closed 错误码与可证伪验收门禁
- **核心错误码**：`ERR_CM19_FORGET_RESURRECTION_ATTEMPT`、`ERR_CM19_DISPUTED_CLAIM_SILENT_OVERWRITE`、`ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN`、`ERR_CM19_IDEMPOTENCY_KEY_REUSE`、`ERR_CM19_STALE_DELIVERY_TARGET`、`ERR_CM19_AUTH_EPOCH_STALE`、`ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION`、`ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED`。
- **验收门禁**：
  - `GATE-CM19-05-01`：11 类漂移单信号与多信号叠加测试 100% 按优先级表确定性分类，`ConflictChanged` 零静默单方替换，`Unknown` 100% Fail-Closed。
  - `GATE-CM19-05-02`：Step 3 写墓碑后在 Step 4..10 任意点注入崩溃重试，零已墓碑化条目复活。
  - `GATE-CM19-05-03`：并发竞争 Head CAS 时未重过 D 围栏/I 权限的 rebase 100% 拒绝；超 `max_cas_rebase_attempts` 转 `BLOCKED_CAS_BUDGET_EXHAUSTED`。
  - `GATE-CM19-05-04`：`G-CON-01..07` 全部 7 类竞态注入向量 100% 满足规定线性化胜出谓词与拒绝错误码。
  - `GATE-CM19-05-05`：`CVI-01..08` 正/负向向量 100% 通过，任何原地修改已提交版本或内嵌投递/`Applied` 态 100% 失败。
  - `GATE-CM19-05-06`：双语 `docs/{en,zh-CN}/` 镜像满足 `I-23`/`I-24`，扇出/重试/重连收敛参数均标 `[TO_VALIDATE]`（`I-22`）。
