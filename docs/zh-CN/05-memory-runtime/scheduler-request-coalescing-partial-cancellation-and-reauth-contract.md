# 运行时调度器授权安全请求合并、部分取消与双重重鉴权契约（SR24-02）

- 源规范：[`05-memory-runtime/scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md`](../../../05-memory-runtime/scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md)
- 源版本：3e29405e1c8e343b541b57b2401d698eb732e9b0

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3738`（`SR24-02`，Owner F 主责；Owner D/G/H/I 会签）。
- **Stage 1 范围**：定义调度器层 8 元组授权安全在途请求合并、引用计数部分等待者取消与 `ForgetFence` 强制抢占、`ON_DEQUEUE`/`PRE_RESPONSE_COMMIT` 双重重鉴权以及指标基数/零侧信道日志卫生的独立规范契约。
- **显式非重叠边界**：缓存层 Singleflight/驱逐归口 `SR19-03 (#3457)`，多租户配额/舱壁归口 `SR20-04 (#3471)`，扇出前预算预留与 12-16 GB VRAM 卸载归口 `SR22-04 (#3527)`。Stage 2 回链更新 `05-memory-runtime/runtime-scheduling.md`。
- **约束不变量**：`I-12`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **校准规则**：所有未校准等待者上限、合并窗口与中止 SLA 均标注 `[TO_VALIDATE]`。

## 2. `coalescing_key_envelope`（8 元组授权安全合并键）
1. **准入条件**：仅允许对 `read_only: true` 且 `idempotent: true` 的召回请求构造合并键（`I-16`）。
2. **强制 8 元组**：`principal_id`、`normalized_scope_digest`（排序去重 SHA-256）、`environment_ref`、`permission_epoch`、`forget_fence_generation`、`query_fingerprint`、`config_digest`、`consistency_fence`，按 RFC 8785 规范化输出 `coalescing_key_digest`。任一缺失/未归一化即 fail-closed 返 `SCHED_COALESCING_KEY_INCOMPLETE`。
3. **上限**：`max_waiters_per_flight [TO_VALIDATE]` 与 `coalescing_join_window_ms [TO_VALIDATE]`。

## 3. `in_flight_flight_record` 与 `waiter_attachment`（引用计数取消与 Forget 抢占）
1. **单等待者分离隔离**：共享槽位持有独立 `flight_root_token` 与原子 `active_waiter_count`；单等待者取消/超时仅触发 `DETACHED_CLIENT_CANCELLED`，只要 `active_waiter_count > 0` 严禁中止共享执行。
2. **末位归零协作中止**：仅当 `active_waiter_count == 0` 时摘键并调用 `flight_root_token.cancel()`；新请求严禁静默覆盖在途 `P0/P1` 交互请求。
3. **Forget / 吊销强制抢占**：命中 `ForgetFence` 推进或权限吊销立即跃迁 `KILLED_BY_FORGET_OVERRIDE`，立刻摘键、抑制全部等待者并锁死 `cache_write_barrier = FORBIDDEN_FORGET_OVERRIDE`（`I-20`）。

## 4. `reauth_checkpoints` 与 `telemetry_hygiene`
1. **双重重鉴权**：检查点 1（`ON_DEQUEUE`）与检查点 2（`PRE_RESPONSE_COMMIT`，逐等待者）复核最新 `permission_epoch` 与 `forget_fence_generation`；Owner I/D 不可达一律 fail-closed（`SCHED_AUTH_AUTHORITY_UNAVAILABLE`）。
2. **基数与零泄露卫生**：Metric 标签白名单仅限有界枚举（`request_class`、`scope_class`、`outcome_code`、`cancel_reason`、`reauth_checkpoint`、`coalesced_role`）；高基数 ID（`request_id`/`principal_id`/`session_id`/`scope_ref`/`coalescing_key_digest`）仅入 Trace；日志/错误体严禁出现原始内容或 `unauthorized_filtered_count`（`I-12`、`I-13`）。

## 5. Fail-Closed 规范错误码
- `SCHED_COALESCING_KEY_INCOMPLETE`（`rejected`）：8 元组任一字段缺失或未归一化。
- `SCHED_COALESCING_CONTEXT_MISMATCH`（`rejected`）：等待者上下文与槽位 8 元组不匹配。
- `SCHED_COALESCING_WAITER_CAP_EXCEEDED`（`overloaded`）：超出 `max_waiters_per_flight [TO_VALIDATE]`。
- `SCHED_WAITER_CANCELLED_DETACHED`（`cancelled`）：单等待者分离，不中断其余活跃等待者。
- `SCHED_FLIGHT_ABORTED_NO_WAITERS`（`cancelled`）：`active_waiter_count == 0` 触发协作中止，禁写缓存。
- `SCHED_REAUTH_DEQUEUE_DRIFT_DENIED`（`rejected`）：出队检查点权限漂移或吊销。
- `SCHED_REAUTH_PRE_RESPONSE_DENIED`（`rejected`）：响应前逐等待者重鉴权失败，零计数泄露。
- `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED`（`cancelled`）：在途/响应前 `ForgetFence` 推进并锁死缓存写栅栏。
- `SCHED_AUTH_AUTHORITY_UNAVAILABLE`（`unavailable`）：Owner I/D 权威不可达，fail-closed 阻断。

## 6. 验证门禁
- `GATE-SR24-02-01`：8 元组跨主体/上下文零共享与 `SCHED_COALESCING_KEY_INCOMPLETE` 测试。
- `GATE-SR24-02-02`：单等待者取消隔离与末位归零中止（`[TO_VALIDATE]` SLA、迟到结果零入缓存）。
- `GATE-SR24-02-03`：在途 `ForgetFence` 强制抢占（`100%` 返 `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED`，缓存写入为 `0`）。
- `GATE-SR24-02-04`：出队与响应前双重重鉴权穿透阻断（排队期吊销、执行期吊销、Owner I 不可达）。
- `GATE-SR24-02-05`：Metric 标签白名单（`otel.metric.overflow == 0`）与零原始内容/零未授权计数扫描。
- `GATE-SR24-02-06`：双语镜像一致与 `[TO_VALIDATE]` 标注合规（守 `I-22`/`I-23`/`I-24`）。
