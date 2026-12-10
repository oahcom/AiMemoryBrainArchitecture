# 召回优先级分类、DRR 公平队列与真实完备性/遗漏信封契约（SR24-03）

- 源规范：[`05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md`](../../../05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md)
- 源版本：1e53eaef33627b093d89a91bec3415ae22de8e92

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3739`（`SR24-03`，Owner F 主责；Owner D/G/H/I 会签）。
- **Stage 1 范围**：定义 Brain 独占 `P0..P3` 准入分类、赤字轮询（DRR）公平队列与 5 阶过载降载阶梯、准入后零静默丢弃以及真实 `CompletenessAndOmissionEnvelope` 的独立规范契约。
- **显式非重叠边界与跨契约统一**：早停/查询改写沙箱归口 `SR16-06 (#3378)`，扇出/图预算/RRF 归口 `SR19-04 (#3458)`，多租户配额/舱壁归口 `SR20-04 (#3471)`，Ingress/Recall 物理队列隔离归口 `SR22-05 (#3528)`；与 `SR24-06 (#3742)` 统一 6 态 `completeness_verdict` 与双维滞后字段（`cursor_lag_commits`、`estimated_lag_ms`）。Stage 2 回链更新 `runtime-scheduling.md` 与 `runtime-overview.md`。
- **约束不变量**：`I-06`、`I-12`、`I-13`、`I-20`、`I-22`、`I-23`、`I-24`。
- **校准规则**：所有未校准 DRR 配额、CoDel 驻留目标、预留容量比例与 `retry_after_ms` 均标注 `[TO_VALIDATE]`。

## 2. `recall_admission_classification`（Brain 独占 `P0..P3`）
1. **不可信紧急度降级**：`caller_urgency_hint` 为不可信提示（`I-12`）；`P0` 必须持有 Owner I 签发的有效 `p0_eligibility_grant`，否则强制降级为 `effective_class <= P1` 并记录 `downgrade_reason = UNTRUSTED_URGENCY_CLAMPED`。
2. **禁止放松安全**：`security_relaxation_permitted: false`，任何高优先级严禁削弱 Scope（`I-13`）、`ForgetFence`（`I-20`）或证据/一致性门限。

## 3. `scheduler_fairness_and_overload_contract`（DRR 与 5 阶降载）
1. **DRR 公平队列**：按 `(authenticated_principal, scope_partition_hash)` 维护，`quantum_cost_units`、`max_deficit_cap_units`、`codel_target_sojourn_ms`、`p0_reserved_capacity_ratio` 均标 `[TO_VALIDATE]`；队列排空时赤字归零。
2. **严格 5 阶降载**：`STEP_1_SHED_P3_WARMUP -> STEP_2_SHED_P2_BACKGROUND -> STEP_3_COALESCE_KEY_SAFE_REFRESH -> STEP_4_FAIR_SHARE_P1_NOISY_NEIGHBOR_THROTTLE -> STEP_5_TYPED_OVERLOAD_WITH_METADATA_FREE_RETRY_AFTER`。
3. **零泄露退避与非持久准入**：过载响应携带带抖动 `retry_after_ms [TO_VALIDATE]`，严禁泄露跨租户 Principal/Scope/全局队列深度；签发 `SchedulerLease` 后 `silent_drop_permitted: false`，并声明 `durability_semantics: NON_DURABLE_READ_ADMISSION`（`I-06`）。

## 4. `completeness_and_omission_envelope`（与 `SR24-06` 统一）
1. **6 态封闭枚举**：`completeness_verdict ∈ {COMPLETE, PARTIAL_BUDGET, PARTIAL_DEADLINE, PARTIAL_CHANNEL_FAILURE, PARTIAL_STALE_WATERMARK, DEGRADED_NON_GPU}`；fail-closed 安全/权威故障以强类型错误信封返回，严禁伪装为 `PARTIAL_*`。
2. **反虚假完整**：`top_k_filled_is_not_complete_enforced: true`；只要 `omitted_channels[]`、`budget_exhausted_dimensions[]`、`stale_channel_lags[]`（`required_canonical_fence`、`observed_index_watermark`、`cursor_lag_commits`、`estimated_lag_ms`）任一非空或 `early_stop_reason` 非自然完结，严禁输出 `COMPLETE`。

## 5. Fail-Closed 规范错误码
- `ERR_RT_ADMISSION_AUTH_UNAVAILABLE`（`503`）：Owner I 鉴权/纪元不可达，有界重试且禁泄策略。
- `ERR_RT_P3_WARMUP_UNAUTHORIZED`（`403`）：无授权请求 `P3` 缓存预热，禁泄命中率。
- `ERR_RT_OVERLOADED_SHED`（`503`）：Step 1/2/5 降载，强制 `retry_after_ms [TO_VALIDATE]`，零跨租户元数据。
- `ERR_RT_FAIR_SHARE_THROTTLED`（`429`）：Step 4 单 Principal 超 DRR 份额，强制 `retry_after_ms [TO_VALIDATE]`。
- `ERR_RT_POST_ADMISSION_ABORTED`（`503`）：签发租约后不可恢复异常，显式终态错误、零静默丢弃。
- `ERR_RT_FENCE_UNVERIFIABLE`（`503`）：序列化前无法复核 D/I 围栏，fail-closed 阻断。
- `ERR_RT_STRICT_WATERMARK_TIMEOUT`（`504`/`503`）：`STRICT` 请求截止前未追平水位，fail-closed 拒绝。
- `ERR_RT_ENVELOPE_INVARIANT_VIOLATION`（`500`）：存在遗漏或滞后通道时企图签发 `COMPLETE`。

## 6. 验证门禁
- `GATE-SR24-03-01`：伪造 `P0` 100% 降级与合法 `P0` 零饿死测试。
- `GATE-SR24-03-02`：DRR 跨 Principal 公平性（10x 噪声邻域优先限流，排空赤字归零）。
- `GATE-SR24-03-03`：5 阶过载降载顺序与黑盒零元数据泄露探测。
- `GATE-SR24-03-04`：准入后零静默丢弃混沌测试（100% 签发租约请求到达显式终态）。
- `GATE-SR24-03-05`：`top-k full != COMPLETE` 与 `SR24-06` 统一信封枚举校验。
- `GATE-SR24-03-06`：高优先级/合并刷新下的权限与 `ForgetFence` 不变量及双语一致（守 `I-20`/`I-22`/`I-23`/`I-24`）。
