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
      last_verification_note: "03-memory-brain/event-payload-custody-and-compile-intent-dispatch-contract.md 的中文双语镜像（Issue #3740 / SR24-04）。"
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/event-payload-custody-and-compile-intent-dispatch-contract.md"
    en: "docs/en/03-memory-brain/event-payload-custody-and-compile-intent-dispatch-contract.md"
    zh-CN: null
---
# 事件摄入载荷字节托管、SHA-256 完整性、编译意图租约与启动回填契约（SR24-04）

- 源规范：[`03-memory-brain/event-payload-custody-and-compile-intent-dispatch-contract.md`](../../../03-memory-brain/event-payload-custody-and-compile-intent-dispatch-contract.md)
- 源版本: 78f0c23414c80d9c7146159c7fe8b7724aa2cb97

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3740`（`SR24-04`，Owner D 主责；Owner E/G/H/I 会签）。
- **Stage 1 范围**：定义事件摄入不可变载荷字节托管、派发前独立 `SHA-256` 复算、持久化 `CompileIntent` 多进程围栏租约认领以及带 `ForgetFence` 过滤的崩溃安全启动回填独立规范契约。
- **显式非重叠边界**：单源事件偏序（`DF-01`）归口 `SR19-01 (#3455)`，`ProducerWork` 屏障与 DLQ 归口 `SR20-01 (#3468)`，Ingress/Recall 队列隔离（`DF-02`）归口 `SR22-05 (#3528)`，CAS Blob 原子写归口 `SR23-01 (#3600)`。Stage 2 回链更新 `data-flows.md`、`phase-1-event-store-contract.md`、`memory-brain-overview.md`。
- **约束不变量**：`I-04`、`I-05`、`I-06`、`I-15`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **校准规则**：所有未校准载荷字节上限、租约 TTL、心跳间隔与 `max_attempts` 均标注 `[TO_VALIDATE]`。

## 2. `EventPayloadCustodyEnvelope`（不可变字节托管与复算）
1. **必填字段与入站 Pre-Accepted 校验**：`event_id`、`(producer_actor_ref, idempotency_key)`、`scope_ref`、`custody_mode`（`INLINE_IMMUTABLE_BYTES | EXTERNAL_CAS_REF`）、`payload_ref`、`payload_sha256`（Brain 独立复算冻结）、可选 `declared_payload_sha256`（提供时 MUST 全等）、`payload_byte_len`（上限 `[TO_VALIDATE]`）、`media_type`、可空 `event_time_utc`（MUST NEVER 用 `recorded_at_utc` 静默填充，`I-15`）、`recorded_at_utc`、`custody_state`（`VERIFIED | QUARANTINED_CORRUPT`）。入站摘要与载荷字节长校验（`ERR_SR2404_INGRESS_DIGEST_MISMATCH`、`ERR_SR2404_PAYLOAD_SIZE_MISMATCH`）MUST 在事件落库为 `Accepted` 之前（pre-`Accepted`）同步执行；校验失败时入站边界 MUST 显式拒绝请求，MUST NOT 落盘 `Accepted` 事件记录，MUST NOT 生成 `CompileIntent`，且 MUST NOT 覆写或变更任何既有 `Accepted` 事件记录。
2. **派发前复算与运行期 ForgetFence 重验**：派发给 Compiler 前 MUST 重读托管字节并复算 `SHA-256` 与字节长；任一失配立即转 `QUARANTINED_CORRUPT` / `QUARANTINED`，零派发（`I-04`、`I-05`）。在派发线性化边界，Brain MUST 同步实时重验当前权威 D `ForgetFenceCursor`（不可达时以 `ERR_SR2404_FORGET_FENCE_UNAVAILABLE` fail-closed 中止）；若运行期新栅栏（`G+1`）已覆盖该事件或范围，Brain MUST 立即以 `ERR_SR2404_FORGET_FENCE_SUPPRESSED` fail-closed 终止派发并转入 `SUPPRESSED_FORGOTTEN`（对应 `FENCED_SKIPPED`/中止语义），零派发，且 MUST NOT 依据过期启动快照推进（`I-20`）。

## 3. `CompileIntentLeaseRecord`（多进程围栏调度租约）
1. **原子落盘**：`Event` 与初始 `CompileIntent`（`PENDING`、`attempt_seq=0`、`fence_epoch=0`）在单本地 ACID 事务内原子提交，强制 `UNIQUE(event_id)`。
2. **排他围栏认领**：多进程通过非阻塞排他行认领或立即串行事务 + 条件 CAS 认领 `PENDING` 或过期 `LEASED` 行，原子递增 `attempt_seq` 与 `fence_epoch`，写入 `worker_lease_id` 与 `lease_expires_at_utc [TO_VALIDATE]`（心跳间隔与 `max_attempts` 标 `[TO_VALIDATE]`）。在每次认领线性化边界，认领方 MUST 实时重验当前权威 D `ForgetFenceCursor`；若运行期新栅栏（`G+1`）已覆盖该事件或范围，认领 MUST 以 `ERR_SR2404_FORGET_FENCE_SUPPRESSED` fail-closed 失败并转入 `SUPPRESSED_FORGOTTEN`（对应 `FENCED_SKIPPED`/中止语义），且 MUST NOT 依据过期启动快照签发租约或派发（`I-20`）。
3. **陈旧写者隔离、租约过期提交守卫与终态不可逆**：心跳与完成（`COMPLETED`）提交 MUST 原子校验 `(intent_id, worker_lease_id, fence_epoch)` 及 `now <= lease_expires_at_utc`；旧纪元或不匹配 `worker_lease_id` 以 `ERR_SR2404_STALE_FENCE_EPOCH` fail-closed 拒绝。若僵尸 Worker 在 `lease_expires_at_utc` 之后（即使尚未有新 Worker 抢占推进 `fence_epoch`）尝试提交心跳或 `COMPLETED`，Brain MUST 显式以 `ERR_SR2404_LEASE_EXPIRED` fail-closed 拒绝，且 MUST NOT 写入任何终态。在完成提交线性化边界，Brain MUST 实时重验当前权威 D `ForgetFenceCursor`；若运行期新栅栏（`G+1`）已覆盖该事件或范围，Brain MUST 以 `ERR_SR2404_FORGET_FENCE_SUPPRESSED` fail-closed 拒绝 `COMPLETED` 提交并转入 `SUPPRESSED_FORGOTTEN`（对应 `FENCED_SKIPPED`/中止语义），且 MUST NOT 依据过期启动快照提交（`I-20`）。终态（`COMPLETED`/`QUARANTINED`/`SUPPRESSED_FORGOTTEN`/`EXHAUSTED_HANDOFF`）不可回退（`I-06`、`I-16`）。

## 4. `StartupBackfillLedgerRecord`（崩溃安全启动回填与 `ForgetFence` 过滤）
1. **强制遗忘围栏门控与启动基线**：启动进入常规派发前 MUST 获取 D 权威 `ForgetFenceCursor`，不可达直接 fail-closed 中止（`ERR_SR2404_FORGET_FENCE_UNAVAILABLE`，`I-20`）。启动阶段获取的 `ForgetFenceCursor` 仅作初始化基线；运行期每次认领（§3.2）、派发（§2.2）与完成提交（§3.3）线性化边界 MUST 实时重验当前权威 `ForgetFenceCursor`，且 MUST NOT 依据过期启动快照推进（`I-20`）。
2. **孤儿事件与过期租约分流对账**：孤儿 `Accepted` 事件与过期 `LEASED` 行 MUST 先经当前权威 `ForgetFence` 过滤（命中置 `SUPPRESSED_FORGOTTEN`）并完成载荷复算（失配置 `QUARANTINED_CORRUPT` / `QUARANTINED`）。对未命中且通过载荷复算的记录，恢复路径 MUST 拆分为两类，且 MUST NOT 对两者混用 `ON CONFLICT (event_id) DO NOTHING`：(a) **孤儿 `Accepted` 事件**（无 `CompileIntent` 行）使用幂等插入（`ON CONFLICT (event_id) DO NOTHING`）补建 `PENDING` 意图；(b) **过期 `LEASED` 行**（已因 `UNIQUE(event_id)` 存在 `CompileIntent` 行且 `now > lease_expires_at_utc`）使用条件带栅栏 CAS 回收（匹配原 `(intent_id, state='LEASED', worker_lease_id, fence_epoch)` 且 `now > lease_expires_at_utc`，单调递增 `fence_epoch` 并签发新 `worker_lease_id` 或重置为可认领 `PENDING` 态），确保过期 `LEASED` 行 MUST NOT 被静默跳过。每次对账均写入不可变回填审计账本。

## 5. Fail-Closed 规范错误码
- `ERR_SR2404_INGRESS_DIGEST_MISMATCH`：上游声明摘要与 Brain 实算 `SHA-256` 不符；MUST 在 pre-`Accepted` 阶段同步显式拒绝，MUST NOT 产生 `Accepted` 记录或 `CompileIntent`，且 MUST NOT 覆写或变更既有 `Accepted` 事件记录。
- `ERR_SR2404_PAYLOAD_SIZE_MISMATCH`：字节长不符或超上限 `[TO_VALIDATE]`；MUST 在 pre-`Accepted` 阶段同步显式拒绝，MUST NOT 产生 `Accepted` 记录或 `CompileIntent`，且 MUST NOT 覆写或变更既有 `Accepted` 事件记录。
- `ERR_SR2404_IDEMPOTENCY_DIGEST_CONFLICT`：同幂等键不同载荷摘要。
- `ERR_SR2404_CUSTODY_HASH_CORRUPTION`：派发前/回填复算哈希失配，置 `QUARANTINED_CORRUPT` 零派发。
- `ERR_SR2404_CUSTODY_BYTES_MISSING`：托管字节缺失不可读，置 `QUARANTINED_CORRUPT`。
- `ERR_SR2404_TIME_CONFLATION_VIOLATION`：以 `recorded_at_utc` 填充缺失 `event_time_utc`（`I-15`）。
- `ERR_SR2404_STALE_FENCE_EPOCH`：过期 `fence_epoch` 或不匹配租约。
- `ERR_SR2404_LEASE_EXPIRED`：心跳或完成（`COMPLETED`）提交超 `lease_expires_at_utc`（含僵尸 Worker 在新 Worker 抢占推进 `fence_epoch` 前尝试提交）；MUST 显式 fail-closed 拒绝，且 MUST NOT 写入任何终态。
- `ERR_SR2404_FORGET_FENCE_SUPPRESSED`：命中生效 D `ForgetFence`，置 `SUPPRESSED_FORGOTTEN`。
- `ERR_SR2404_FORGET_FENCE_UNAVAILABLE`：D `ForgetFence` 权威不可达，阻断派发与回填。
- `ERR_SR2404_TERMINAL_STATE_REGRESSION`：企图回退意图终态。

## 6. 验证门禁
- `GATE-SR24-04-01`：载荷 1-bit 翻转篡改注入（派发前拦截，Compiler 调用为 `0`）。
- `GATE-SR24-04-02`：幂等重放与同键异载冲突（必返 `ERR_SR2404_IDEMPOTENCY_DIGEST_CONFLICT`）。
- `GATE-SR24-04-03`：`N >= 8` 多进程并发争抢排他认领（精确 1 个成功，零重复派发）。
- `GATE-SR24-04-04`：僵尸 Worker 挂起超租约苏醒提交（必返 `ERR_SR2404_STALE_FENCE_EPOCH`）。
- `GATE-SR24-04-05`：孤儿 `Accepted` 事件连续 3 次崩溃回填重入幂等测试（零重复零遗漏）。
- `GATE-SR24-04-06`：启动回填 `ForgetFence` 防复活、权威不可达阻断与双语一致（守 `I-20`/`I-22`/`I-23`/`I-24`）。
