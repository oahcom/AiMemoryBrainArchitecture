---
document_metadata:
  domain: "memory-compiler"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3659 (CM18-04)：编译器阶段日志与事件排序契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3659（CM18-04）的纯架构规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "按源流事件排序、五阶段持久化编译器日志与受理至发布线性化边界"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "04-memory-compiler/compiler-stage-journal-and-event-ordering-contract.md"
    en: "docs/en/04-memory-compiler/compiler-stage-journal-and-event-ordering-contract.md"
    zh-CN: null
  steward: "Owner E（主责：记忆编译器）、Owner A、Owner D、Owner F、Owner G、Owner I"
---
# 编译器阶段日志与事件定序契约（CM18-04）
- 源规范：[根级完整规范文档](../../../04-memory-compiler/compiler-stage-journal-and-event-ordering-contract.md)
- 源文件版本：dc7700073ec3994ef861daf817404875727be596
- 英文对应：[Compiler Stage Journal and Event Ordering Contract](../../en/04-memory-compiler/compiler-stage-journal-and-event-ordering-contract.md)
## 1. 范围、零重叠边界与不变量
- **Issue / 权责**：`#3659`（`CM18-04`，关闭 `DF-01`、`E-OPEN-02`、`E-OPEN-07`、`OPEN-REC-01`）；主责 `Owner E`，会签 `Owner A, D, F, G, I`。Stage 1 独立契约，`0 crates/**`，不新增全局不变量。Stage 2 延后回链：`04-memory-compiler/README.md`、`accepted-receipt-and-idempotency-contract.md`、`compiler-overview.md`、`01-system-architecture/data-flows.md`。
- **零重叠与不变量**：重编译子任务/TTL 委托 `CM16-03 (#3492)`，BMCP JCS/Ed25519 密码学委托 `PG6-03 (#3630)`；绑定 `I-05, I-13, I-14, I-15, I-16, I-20, I-22 ([TO_VALIDATE]), I-23/I-24`。
## 2. PerSourceEventOrderingAndLateDataContractV1
关闭 `DF-01`（`I-15`, `I-14`）。严格按 `(tenant_id, source_stream_id)` 保证定序；编译器 MUST NOT 伪造跨源全局全序（跨源因果须经 `causality_parent_refs` 声明）。每条观测 MUST 保留独立的 `event_time_utc` 与 `recorded_at_utc` 并与有效时间区间分离（`I-15`）。强制 `lww_overwrite_prohibited: true`：具有更新 `recorded_at_utc` 的迟到历史事件 MUST NEVER 覆盖更新的 `event_time_utc` 有效状态（`I-14`）。边界：`allowed_lateness_window_ms: 300000 [TO_VALIDATE]`，`max_future_clock_skew_ms: 5000 [TO_VALIDATE]`。四态确定性处置（严禁静默丢弃）：
1. `IN_ORDER_APPLY`：`event_time_utc` 推进或匹配水位（在 `max_future_clock_skew_ms` 内）且 `causality_parent_refs` 已满足。
2. `LATE_WITHIN_WINDOW_RECONCILE`：滞后水位但在 `allowed_lateness_window_ms` 内；路由至非破坏性双时态/冲突协调。
3. `BEYOND_WINDOW_QUARANTINE_AUDIT`：滞后超出 `allowed_lateness_window_ms`；持久化至隔离账本并返回 `ERR_COMP_JRNL_LATE_BEYOND_WINDOW`。
4. `REJECT_FAIL_CLOSED`：超过 `recorded_at_utc + max_future_clock_skew_ms` 或违背定序/`causality_parent_refs` -> `ERR_COMP_JRNL_OUT_OF_ORDER_REJECT`。
## 3. FiveStageDurableJournalCheckpointV1
关闭 `E-OPEN-02`、`E-OPEN-07`（`I-16`, `I-20`, `I-13`）。五阶段：`S1_INGEST_NORMALIZE -> S2_SEGMENT_EXTRACT -> S3_RESOLVE_RECONCILE -> S4_POLICY_FENCE_GATE -> S5_COMMIT_PUBLISH`。`stage_idempotency_key = hash(tenant_id, compile_job_id, stage_id, schema_version)`，并将 `input_digest` 作为绑定校验属性持久化于日志条目中（复用同一 `stage_idempotency_key` 但携带不同 `input_digest`/载荷时 MUST 以 `ERR_COMP_JRNL_IDEMPOTENCY_CONFLICT` 失败封闭）。单调 `writer_lease_epoch`：`writer_lease_epoch < active_lease_epoch` MUST 以 `ERR_COMP_JRNL_STALE_LEASE_EPOCH` 拒绝。内部单阶段检查点子状态（严格限定于本日志内部，不替代也不与 `04-memory-compiler/compiler-state-and-producer-admission.md` 中的规范生产者生命周期状态机竞争）：`PENDING -> IN_PROGRESS -> COMMITTED | FENCE_INVALIDATED | FAILED_TERMINAL`。
- **重放安全守卫（`replay_security_guard`）**：崩溃恢复与 `S5_COMMIT_PUBLISH` 前，MUST 实时重验 `ForgetFence`（Owner D）与 `PermissionEpoch`（Owner I）（严禁复用崩溃前缓存）；推进/吊销/不可达 MUST 转入 `FENCE_INVALIDATED` 并失败封闭中止（`ERR_COMP_JRNL_FENCE_EPOCH_ADVANCE` / `ERR_COMP_JRNL_PERM_EPOCH_REVOKED`）。边界：`max_stage_retry_attempts: 5 [TO_VALIDATE]`，`journal_retention_max_entries: 10000 [TO_VALIDATE]`，`stage_lease_timeout_ms: 30000 [TO_VALIDATE]`。
## 4. AcceptanceToPublicationLinearizationBoundaryV1
关闭 `OPEN-REC-01`（`I-16`, `I-05`）。
- **Stage 1（`AcceptedReceipt`）**：仅在单本地 ACID 事务原子提交 `{accepted_receipt_row, immutable_payload_ref, idempotency_dedup_row, compile_intent_outbox_row}` 后签发；部分/回滚 MUST 触发 `ERR_COMP_JRNL_OUTBOX_ATOMIC_VIOLATION`。仅证明受理与入队意图，MUST NOT 解释为已编译或可召回可见（`outbox_relay_max_lag_ms: 2000 [TO_VALIDATE]`）。
- **Stage 2（`ProducerRegistrationReceipt`）**：绑定 `writer_lease_epoch` 并初始化五阶段日志；仍不可召回可见。
- **Stage 3（`PublicationReceipt`）**：仅在 `S1..S4` 为 `COMMITTED` 且 `S5_COMMIT_PUBLISH` 原子校验实时 `ForgetFence`、`PermissionEpoch`、`writer_lease_epoch` 后签发；输出 `published_snapshot_epoch`。提前宣称可见 MUST 以 `ERR_COMP_JRNL_PREMATURE_VISIBILITY_CLAIM` 失败封闭。
## 5. 规范性失败封闭错误码（`ERR_COMP_JRNL_*`）
| 错误码 | 触发条件 | 必须处置 | 不变量 |
| --- | --- | --- | --- |
| `ERR_COMP_JRNL_OUT_OF_ORDER_REJECT` | 违背单 `(tenant_id, source_stream_id)` 序列、`causality_parent_refs` 或 `max_future_clock_skew_ms` | `REJECT_FAIL_CLOSED` | `I-15` |
| `ERR_COMP_JRNL_LATE_BEYOND_WINDOW` | `event_time_utc` 滞后水位超出 `allowed_lateness_window_ms` | `BEYOND_WINDOW_QUARANTINE_AUDIT` | `I-14`, `I-15` |
| `ERR_COMP_JRNL_OUTBOX_ATOMIC_VIOLATION` | 四表本地 ACID 受理事务不完整/拆分/回滚 | 失败封闭中止签发 | `I-16` |
| `ERR_COMP_JRNL_STALE_LEASE_EPOCH` | 非单调或过期 `writer_lease_epoch` | 失败封闭隔离旧写者 | `I-16` |
| `ERR_COMP_JRNL_IDEMPOTENCY_CONFLICT` | 复用 `stage_idempotency_key` 与不同 `input_digest`/载荷冲突 | 失败封闭拒绝变更 | `I-16`, `I-05` |
| `ERR_COMP_JRNL_FENCE_EPOCH_ADVANCE` | 重放/`S5` 期间实时 `ForgetFence` 推进或守卫不可达 | 置 `FENCE_INVALIDATED` 并中止 | `I-20` |
| `ERR_COMP_JRNL_PERM_EPOCH_REVOKED` | 重放/`S5` 期间实时 `PermissionEpoch` 吊销或守卫不可达 | 置 `FENCE_INVALIDATED` 并中止 | `I-13` |
| `ERR_COMP_JRNL_PREMATURE_VISIBILITY_CLAIM` | `PublicationReceipt`（`published_snapshot_epoch`）持久化前宣称可见 | 失败封闭拒绝可见声明 | `I-05`, `I-16` |
## 6. 可证伪验证门禁（`GATE-CM18-04-01..06`）
- `GATE-CM18-04-01`：双时间线隔离、`lww_overwrite_prohibited: true`、迟到不覆盖新态、超窗入 `BEYOND_WINDOW_QUARANTINE_AUDIT`（`I-15`, `I-14`）。
- `GATE-CM18-04-02`：`AcceptedReceipt` 四表单本地 ACID 原子性；回滚禁止签发（`OPEN-REC-01`, `I-16`）。
- `GATE-CM18-04-03`：五阶段 `stage_idempotency_key` 校验与单调 `writer_lease_epoch` 围栏（`ERR_COMP_JRNL_STALE_LEASE_EPOCH`, `I-16`）。
- `GATE-CM18-04-04`：`replay_security_guard` 重放/`S5` 实时重验 `ForgetFence`/`PermissionEpoch`；异常转 `FENCE_INVALIDATED`（`I-13`, `I-20`）。
- `GATE-CM18-04-05`：`AcceptedReceipt`、`ProducerRegistrationReceipt`、`PublicationReceipt`（`published_snapshot_epoch`）严格解耦，提前可见报 `ERR_COMP_JRNL_PREMATURE_VISIBILITY_CLAIM`，委托 `CM16-03`/`PG6-03`。
- `GATE-CM18-04-06`：零新增全局不变量、`0 crates/**`、未校准数值带 `[TO_VALIDATE]`（`I-22`）、1:1 `docs/{en,zh-CN}/`（`I-23`, `I-24`）。
## 7. 外部权威标准参考
- [Akidau et al. (VLDB 2015) — The Dataflow Model](https://research.google/pubs/the-dataflow-model-a-practical-approach-to-balancing-correctness-latency-and-cost-in-massive-scale-unbounded-out-of-order-data-processing/) | [Apache Beam — Basics](https://beam.apache.org/documentation/basics/) | [Temporal — Event History](https://docs.temporal.io/workflow-execution/event) | [Restate — Durable Execution](https://restate.dev/what-is-durable-execution) | [Transactional Outbox Pattern](https://microservices.io/patterns/data/transactional-outbox.html) | [Kafka Producer Configs](https://kafka.apache.org/44/configuration/producer-configs/)
