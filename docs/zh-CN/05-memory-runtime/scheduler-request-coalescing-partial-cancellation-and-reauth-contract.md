---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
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
      last_verification_note: "Issue #3738 的 Draft/Candidate 阶段 1 中文镜像规范；Owner 验收与可执行验证仍待完成。"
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
    canonical_scope: "Normative design contract for scheduler authorization-safe coalescing, reference-counted partial cancellation, and dual re-authorization (Issue #3738 / Wave SR24-02)"
    canonical_scope_id: "memory-runtime/scheduler-coalescing-partial-cancel-reauth"
    canonical_scope_keywords:
      - runtime-scheduler
      - request-coalescing
      - partial-cancellation
      - re-authorization
      - telemetry-hygiene
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md"
    en: "docs/en/05-memory-runtime/scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md"
    zh-CN: null
---

# 运行时调度器授权安全在途请求合并、引用计数部分取消与重鉴权契约

- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（拟议规范性架构契约；合入并通过 Owner F、D、G、H、I 验收前非最终 SSOT）
- 源规范：[规范性原文](../../../05-memory-runtime/scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md)
- 源版本: 69f061d0d3ea4868dc55fcb49078392dc05f31b9
- 追踪 Issue：`#3738`（`Wave SR24-02`，Owner F；会签 D / G / H / I）
- 阶段 1 零碰撞边界：仅新增本独立契约及其 EN/ZH-CN 双语镜像；阶段 2 对 `05-memory-runtime/runtime-scheduling.md` 的最小交叉引用更新滞后至后续小 PR 完成。与 `SR19-03`（`#3457`）、`SR20-04`（`#3471`）、`SR22-04`（`#3527`）正交无重叠。严禁修改 `crates/**`、`scripts/**`、`00-governance/**` 或 `14-ai-development/work-items/INDEX.md`。

## 1. 目标、不变量与所有权边界

本规范收口 `05-memory-runtime/runtime-scheduling.md`（§10 `L104-105`、§12 `L110-111`、§14 `L116-117`、§17 `L125-126`、§22 `L141-142`）的字段级契约空白，冻结以下三大机制：（a）8 元组 `coalescing_key_envelope`；（b）带 `ForgetFence` 抢占的引用计数 `in_flight_flight_record` 与 `waiter_attachment`；（c）`ON_DEQUEUE` / `PRE_RESPONSE_COMMIT` 双重重鉴权检查点及指标基数/日志卫生契约。

- **强制执行的不变量：**
  - `I-12`：调用方提示与合并键 MUST NOT 绕过已鉴权主体/策略评估。
  - `I-13`：日志、指标与错误体 MUST NOT 泄露原始 Memory/Evidence 载荷或未授权过滤计数。
  - `I-16`：仅 `read_only: true` 且 `idempotent: true` 的召回请求 MAY 参与合并。
  - `I-20`：在途 `ForgetFence` 推进或权限吊销 MUST 抢占抑制结果并锁死 `cache_write_barrier`。

## 2. `coalescing_key_envelope`（8 元组授权安全合并键）

1. 调度器 MUST 仅在 `read_only: true` 且 `idempotent: true` 时构造合并键。
2. 合并键 MUST 经规范 JSON（RFC 8785 语义）绑定全部 8 个强制字段（`principal_id`、`normalized_scope_digest`、`environment_ref`、`permission_epoch`、`forget_fence_generation`、`query_fingerprint`、`config_digest`、`consistency_fence`）输出 `coalescing_key_digest`；任一字段缺失或未归一化 MUST fail-closed 返回 `SCHED_COALESCING_KEY_INCOMPLETE`。
3. 共享槽位 MUST NOT 混合不同授权上下文（`SCHED_COALESCING_CONTEXT_MISMATCH`）。
4. `max_waiters_per_flight [TO_VALIDATE]` 与 `coalescing_join_window_ms [TO_VALIDATE]` 约束槽位扇入上限（`SCHED_COALESCING_WAITER_CAP_EXCEEDED`）。

## 3. `in_flight_flight_record` 与 `waiter_attachment`（引用计数部分取消与 Forget 抢占）

1. 每个共享槽位 MUST 持有独立 `flight_root_token` 与原子 `active_waiter_count`。
2. 单个等待者取消或超时 MUST 执行 `Waiter Detach`（`DETACHED_CLIENT_CANCELLED`、`SCHED_WAITER_CANCELLED_DETACHED`）；只要 `active_waiter_count > 0`，调度器 MUST NOT 中止共享下游执行。
3. 仅当 `active_waiter_count == 0` 时，调度器 MUST 摘除合并键并调用 `flight_root_token.cancel()`（`SCHED_FLIGHT_ABORTED_NO_WAITERS`），阻止迟到结果写入缓存。
4. 新请求 MUST NOT 静默覆盖正在执行的显式交互请求（`P0`/`P1`）。
5. **Forget / 吊销抢占**：命中 `ForgetFence` 推进或权限吊销时，槽位 MUST 立即跃迁至 `KILLED_BY_FORGET_OVERRIDE`、摘键、覆盖优雅排空、向全部等待者返回 `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED`，并锁死 `cache_write_barrier = FORBIDDEN_FORGET_OVERRIDE`。

## 4. `reauth_checkpoints` 与 `telemetry_hygiene`

1. **检查点 1（`ON_DEQUEUE`）**与**检查点 2（`PRE_RESPONSE_COMMIT` 逐等待者）** MUST 重新核验最新 Owner I `permission_epoch` 与 Owner D `forget_fence_generation`。
2. 若 Owner I 或 Owner D 不可达，调度器 MUST fail-closed（`SCHED_AUTH_AUTHORITY_UNAVAILABLE`），MUST NOT 降级放行或复用过期授权。
3. Metric 标签 MUST 严格限制在低基数枚举白名单（`request_class`、`scope_class`、`outcome_code`、`cancel_reason`、`reauth_checkpoint`、`coalesced_role`）；`request_id`、`principal_id`、`session_id`、`scope_ref` 与 `coalescing_key_digest` MUST NOT 进入 Metric 标签（仅入 Trace Span）。
4. 日志与错误响应 MUST NOT 包含原始 Memory/Evidence 文本或 `unauthorized_filtered_count`。

## 5. Fail-Closed 错误码表

| 错误码 | 类型化结果 | 触发条件与处置 |
| --- | --- | --- |
| `SCHED_COALESCING_KEY_INCOMPLETE` | `rejected` | 8 元组任一字段缺失或未归一化 -> 禁止合并 |
| `SCHED_COALESCING_CONTEXT_MISMATCH` | `rejected` | 等待者上下文与槽位 8 元组不匹配 -> 阻断共享并告警 |
| `SCHED_COALESCING_WAITER_CAP_EXCEEDED` | `overloaded` | 超出 `max_waiters_per_flight [TO_VALIDATE]` -> 有界退避 |
| `SCHED_WAITER_CANCELLED_DETACHED` | `cancelled` | 单等待者分离，不中断其余活跃等待者 |
| `SCHED_FLIGHT_ABORTED_NO_WAITERS` | `cancelled` | `active_waiter_count == 0` -> 中止共享执行树，禁写缓存 |
| `SCHED_REAUTH_DEQUEUE_DRIFT_DENIED` | `rejected` | 出队检查点权限漂移/吊销 -> 拒绝执行 |
| `SCHED_REAUTH_PRE_RESPONSE_DENIED` | `rejected` | 响应前逐等待者重鉴权失败 -> 抑制结果，零计数泄露 |
| `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED` | `cancelled` | 在途 `ForgetFence` 推进 -> 强制抢占并锁死缓存写栅栏 |
| `SCHED_AUTH_AUTHORITY_UNAVAILABLE` | `unavailable` | Owner I/D 不可达 -> fail-closed 阻断 |

## 6. 可证伪验收门禁（`GATE-SR24-02-01..06`）

- `GATE-SR24-02-01`：8 元组跨主体/跨上下文零共享门禁（任一字段不同必须隔离槽位，缺字段返回 `SCHED_COALESCING_KEY_INCOMPLETE`）。
- `GATE-SR24-02-02`：单等待者取消隔离与末位归零中止门禁（W1 取消不波及 W2/W3；全归零在 `[TO_VALIDATE]` SLA 内中止且迟到结果零入缓存）。
- `GATE-SR24-02-03`：在途 `ForgetFence` 抢占与零缓存污染门禁（100% 返回 `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED`，缓存写入为 `0`）。
- `GATE-SR24-02-04`：出队与响应前双重重鉴权穿透阻断门禁（覆盖排队期吊销、执行期吊销与 Owner I 不可达）。
- `GATE-SR24-02-05`：Metric 基数白名单与日志零原始内容/零未授权计数扫描门禁（`otel.metric.overflow == 0`）。
- `GATE-SR24-02-06`：双语镜像一致与 `[TO_VALIDATE]` 标注合规门禁（守 `I-22`/`I-23`/`I-24`）。
