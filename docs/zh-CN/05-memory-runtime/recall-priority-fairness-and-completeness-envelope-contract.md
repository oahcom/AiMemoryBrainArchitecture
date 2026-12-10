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
      last_verification_note: null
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
    source: "05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md"
    en: "docs/en/05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md"
    zh-CN: null
---

- 源规范：[05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md](../../../05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md)
- 源版本：9b33229c8d75248c674fd35cf02a3dd47ad5ac1d

# Recall 优先级分级（P0..P3）、公平队列赤字配额、早停边际收益与真实完整性/遗漏信封契约（Wave SR24-03）

## 1. 范围、责任方、权威边界、不变量与无重叠委托

- **范围**：收口 `#3739`（`Wave SR24-03`），冻结 Memory Runtime 在 Brain 独占 Recall 优先级分级（`P0..P3`）、赤字轮询（DRR）公平队列与 5 阶过载降载、确定性早停边际收益终止条件，以及真实 `CompletenessAndOmissionEnvelope` 上的字段级规范。所有未校准数值阈值均显式标注 `[TO_VALIDATE]`（守 `I-22`）。
- **责任方与会签方**：
  - 主责方：`Owner F`（Memory Runtime）。
  - 会签方：`Owner D`（Canonical Store 及唯一逻辑 `ForgetFenceGeneration`/`ForgetFenceCursor` 签发方）、`Owner G`（`CompletenessAndOmissionEnvelope` 消费方 Context Engine）、`Owner H`（BMCP 线协议/HTTP 状态码与 `Retry-After` 映射方）及 `Owner I`（身份、Scope、`PermissionEpoch`、`p0_eligibility_grant` 与 `P3` 预热授权方）。
- **强类型权威边界**：
  - `Owner D` 是 `CanonicalCommitCursor`、`ForgetFenceGeneration` 与 `ForgetFenceCursor` 的唯一权威。
  - `Owner I` 是已认证主体解析、Scope 解析、`PermissionEpoch`、撤销、`p0_eligibility_grant` 与 `p3_warmup_authorization_grant` 的唯一权威。
  - `Owner F` 仅消费 D/I 权威并维护运行时本地 `IndexWatermark` 与 `runtime-local invalidation generation`；`Owner G` 独占 `ContextVersion`。
  - 严禁跨类型或跨权威执行比较、转换、自增或替代（MUST NOT）。
- **零重叠委托边界**：
  - `SR16-06 (#3378)`：负责早停/查询改写沙箱执行与循环护栏；本契约负责运行时调度器的边际收益早停准则与真实完整性上报。
  - `SR19-04 (#3458)`：负责多通道扇出、图遍历预算与 RRF 融合；本契约消费融合归一化评分及各通道预算耗尽信号并记入 `budget_exhausted_dimensions[]`。
  - `SR20-04 (#3471)`：负责多租户配额与舱壁隔离；本契约在准入 Recall 容量内执行按 `(authenticated_principal, scope_partition_hash)` 维度的 DRR 公平调度。
  - `SR22-05 (#3528)`：负责 Ingress 与 Recall 的物理队列隔离；本契约定义 Recall 调度器内部的逻辑 `P0..P3` 准入分级与公平队列，并强制声明 `durability_semantics: NON_DURABLE_READ_ADMISSION`。
- **跨契约字段统一（`SR24-06`）**：本契约与 `SR24-06` 必须（MUST）共用完全一致的 6 态封闭 `completeness_verdict` 枚举以及双维滞后字段 `cursor_lag_commits` 与 `estimated_lag_ms`（守 `I-15`）。
- **关联不变量**：`I-06`、`I-12`、`I-13`、`I-15`、`I-20`、`I-22`、`I-23`、`I-24`。
- **Stage 2 最小回链（延后）**：向 `05-memory-runtime/runtime-scheduling.md`（§5、§8、§9、§16、§21）与 `05-memory-runtime/runtime-overview.md`（`L129`、`L146`、`L316`、`L321`）补充最小索引反链延后至 Stage 2 执行，以避免与同目录并发 `05-memory-runtime/` PR 产生合并冲突。

## 2. 外部一手权威标准与工程对标

- Shreedhar & Varghese, *Efficient Fair Queuing Using Deficit Round-Robin (DRR)*（SIGCOMM 1995 / IEEE/ACM ToN 1996）：跨异构请求代价的 $O(1)$ 赤字公平队列调度。
- IETF RFC 8289, *Controlled Delay Active Queue Management (CoDel)*：基于队列驻留时延区分良性突发与持续积压。
- IETF RFC 9110, *HTTP Semantics*（§10.2.3 `Retry-After`、§15.6.4 `503 Service Unavailable`）与 IETF RFC 6585（§4 `429 Too Many Requests`）。
- Google SRE Book Ch. 21, *Handling Overload*：按关键性分级降载与客户端自适应节流。
- AWS Builders' Library：*Using Load Shedding to Avoid Overload*、*Fairness in Multi-Tenant Systems* 与 *Avoiding Insurmountable Queue Backlogs*。

## 3. `recall_admission_classification`（Brain 独占 `P0..P3` 分级与不可信紧急度降级）

### 3.1 优先级分类表

| 分级 | 规范职责 | 授权前提 | 过载保护层级 |
| --- | --- | --- | --- |
| `P0` | 安全关键或决策关键显式 Recall | 持有经当前 `PermissionEpoch` 核验的有效、未过期且绑定 Scope 的 Owner I `p0_eligibility_grant` | 受 `p0_reserved_capacity_ratio [TO_VALIDATE]` 预留容量保护；仅在灾难性故障下拒绝 |
| `P1` | 交互式有界 Recall | 已认证主体 + 合法 Scope/Permission（`I-13`） | 通过 DRR 公平共享；Step 4 优先限流噪声邻域，随后才触发全局 Step 5 降载 |
| `P2` | 后台或主动刷新 | 已认证主体 + 合法 Scope/Permission（`I-13`） | 在 Step 2（`STEP_2_SHED_P2_BACKGROUND`）优先降载 |
| `P3` | 维护类缓存预热 | 显式独立的 Owner I `p3_warmup_authorization_grant` | 在 Step 1（`STEP_1_SHED_P3_WARMUP`）最先降载 |

### 3.2 准入分级 Schema 与确定性降级规则

```yaml
recall_admission_classification:
  request_id: "uuid-v7"
  authenticated_principal: "opaque-owner-i-principal-id"
  scope_partition_hash: "sha256-normalized-scope-partition"
  caller_urgency_hint: "NONE | LOW | NORMAL | HIGH | CRITICAL"   # 不可信提示（I-12）
  p0_eligibility_grant: "optional-signed-owner-i-grant"
  p3_warmup_authorization_grant: "optional-signed-owner-i-grant"
  effective_class: "P0 | P1 | P2 | P3"
  downgrade_reason: "NONE | UNTRUSTED_URGENCY_CLAMPED | P0_GRANT_EXPIRED_OR_INVALID | P0_GRANT_SCOPE_MISMATCH"
  security_relaxation_permitted: false                            # 硬不变量（I-13, I-20）
  permission_epoch: "owner-i-permission-epoch"
  forget_fence_generation: "owner-d-forget-fence-generation"
  forget_fence_cursor: "owner-d-forget-fence-cursor"
```

- **不可信紧急度钳制（`I-12`）**：`caller_urgency_hint` 必须（MUST）严格视为不可信提示；记忆文本或调用方标签严禁（MUST NEVER）获得调度或策略控制权。
- **确定性 `P0` 降级**：任何声明 `P0` 或 `caller_urgency_hint = CRITICAL` 但未携带有效且匹配 Scope 的 Owner I `p0_eligibility_grant` 的请求，必须（MUST）被确定性降级至 `effective_class <= P1`，并记录 `downgrade_reason = UNTRUSTED_URGENCY_CLAMPED`（当携带的凭证校验失败时对应记录 `P0_GRANT_EXPIRED_OR_INVALID` 或 `P0_GRANT_SCOPE_MISMATCH`）。
- **独立 `P3` 预热门禁**：缺少有效 Owner I `p3_warmup_authorization_grant` 的 `P3` 缓存预热请求必须（MUST）被硬拒绝并返回 `ERR_RT_P3_WARMUP_UNAUTHORIZED`（`403`），且严禁泄露缓存命中率或键存在性。
- **鉴权故障 Fail-Closed**：当 Owner I 鉴权、`PermissionEpoch` 或凭证校验不可达时，准入必须（MUST）fail-closed 返回 `ERR_RT_ADMISSION_AUTH_UNAVAILABLE`（`503`）。
- **零安全降级（`I-13`、`I-20`）**：`security_relaxation_permitted` 必须始终（MUST ALWAYS）为 `false`。提升至 `P0` 严禁（MUST NEVER）绕过或削弱 Scope-before-Candidate、`PermissionEpoch` 校验、`ForgetFenceGeneration`/`ForgetFenceCursor` 抑制或证据/一致性门限；高影响 `P0` 分类可以（MAY）收紧证据或一致性要求，但绝不可放宽。

## 4. `scheduler_fairness_and_overload_contract`（DRR 公平队列与 5 阶降载阶梯）

### 4.1 DRR 流赤字记账与 CoDel 驻留参数

```yaml
scheduler_fairness_and_overload_contract:
  flow_key: "(authenticated_principal, scope_partition_hash)"
  quantum_cost_units: "[TO_VALIDATE]"
  max_deficit_cap_units: "[TO_VALIDATE]"
  reset_deficit_on_empty: true
  codel_target_sojourn_ms: "[TO_VALIDATE]"
  codel_interval_ms: "[TO_VALIDATE]"
  p0_reserved_capacity_ratio: "[TO_VALIDATE]"
  max_queue_depth_per_class: "[TO_VALIDATE]"
  retry_after_ms: "[TO_VALIDATE]"              # 必须带抖动；零跨租户元数据
  silent_drop_permitted: false                 # 签发 SchedulerLease 后的硬不变量
  durability_semantics: "NON_DURABLE_READ_ADMISSION"   # 硬不变量（I-06）
```

- **DRR 赤字记账**：Recall 调度器必须（MUST）按 `(authenticated_principal, scope_partition_hash)` 维护 DRR 赤字队列。每轮调度为活跃流补充 `quantum_cost_units [TO_VALIDATE]`，且赤字上限受 `max_deficit_cap_units [TO_VALIDATE]` 约束。
- **防信用囤积归零**：当某流队列排空时，其累计赤字计数器必须（MUST）立即归零（`reset_deficit_on_empty: true`），防止空闲期囤积信用并在突发时饿死同侪主体。
- **CoDel 持续积压识别**：过载状态跃迁必须（MUST）基于队列驻留时延（在 `codel_interval_ms [TO_VALIDATE]` 窗口内评估 `codel_target_sojourn_ms [TO_VALIDATE]`），而非仅凭瞬时队列深度，从而区分良性短突发与持续过载。

### 4.2 严格 5 阶过载降载阶梯

持续承压时，调度器必须（MUST）严格按以下顺序状态机执行降载：

1. `STEP_1_SHED_P3_WARMUP`：优先拒绝或延后全部 `P3` 缓存预热请求，返回 `ERR_RT_OVERLOADED_SHED`（`503`）。
2. `STEP_2_SHED_P2_BACKGROUND`：拒绝或延后 `P2` 后台/主动刷新请求，返回 `ERR_RT_OVERLOADED_SHED`（`503`）。
3. `STEP_3_COALESCE_KEY_SAFE_REFRESH`：仅当全部 9 项键要素完全一致时方可合并同构在途刷新：`(authenticated_principal, normalized_scope_set, environment, permission_epoch, forget_fence_generation, forget_fence_cursor, query_fingerprint, retrieval_config_version, required_canonical_fence)`。合并执行严禁（MUST NOT）混用授权上下文；单个等待方取消严禁（MUST NOT）取消其他已授权等待方仍需的共享任务；披露前仍必须（MUST）逐等待方复核授权与围栏（`I-13`、`I-20`）。
4. `STEP_4_FAIR_SHARE_P1_NOISY_NEIGHBOR_THROTTLE`：对超出 DRR 公平份额的单个 `P1` 噪声流返回 `ERR_RT_FAIR_SHARE_THROTTLED`（`429`），同时保障守规 `P1` 流与 `p0_reserved_capacity_ratio [TO_VALIDATE]` 预留容量。
5. `STEP_5_TYPED_OVERLOAD_WITH_METADATA_FREE_RETRY_AFTER`：当交互总容量仍饱和时，拒绝超额请求并返回 `ERR_RT_OVERLOADED_SHED`（`503`）及带抖动的 `retry_after_ms [TO_VALIDATE]`。

### 4.3 零元数据泄露与准入后零静默丢弃不变量

- **零受保护元数据泄露的 `Retry-After`**：每条 `429` 或 `503` 过载响应必须（MUST）携带带界抖动的 `retry_after_ms [TO_VALIDATE]`，且严禁（MUST NOT）泄露其他 Principal ID、精确全局队列深度、受保护 Scope 名称或未授权候选计数。
- **准入后严禁静默丢弃**：一旦调度器签发 `SchedulerLease` 并报告请求已准入，`silent_drop_permitted` 必须（MUST）为 `false`。每条持租请求必须（MUST）到达显式终态（`COMPLETE`、`PARTIAL_*`、`DEGRADED_NON_GPU`、`CANCELLED` 或强类型终态错误如 `ERR_RT_POST_ADMISSION_ABORTED`）。
- **非持久化读准入语义（`I-06`）**：`durability_semantics` 必须（MUST）显式固定为 `NON_DURABLE_READ_ADMISSION`。Recall 准入仅为瞬态执行调度，严禁（MUST NOT）与持久化 Event 接收或 Compiler/Canonical 提交验收混淆。

## 5. `early_stop_marginal_gain_contract`（确定性早停边际收益与取消传播）

```yaml
early_stop_marginal_gain_contract:
  early_stop_reason: "NONE_NATURAL_COMPLETION | DEADLINE_EXPIRED | BUDGET_EXHAUSTED | MARGINAL_GAIN_BELOW_THRESHOLD | SUFFICIENCY_CRITERIA_MET | CALLER_CANCELLED | FENCE_OR_REVOCATION_PREEMPTED"
  score_normalization_domain: "SR19_04_FUSED_NORMALIZED_0_1"
  min_evaluated_candidates: "[TO_VALIDATE]"
  marginal_gain_window_candidates: "[TO_VALIDATE]"
  min_marginal_gain_threshold: "[TO_VALIDATE]"
  mandatory_channels_completed: "boolean"
  late_result_cache_write_permitted: false
```

- **跨通道归一化与效用计算**：边际收益必须（MUST）严格在由 `SR19-04 (#3458)` 定义的统一 `[0.0, 1.0]` 融合相关性评分域（`score_normalization_domain: SR19_04_FUSED_NORMALIZED_0_1`）内，仅针对已去重、已授权且通过围栏复核的候选计算；严禁（MUST NOT）跨通道直接比较未归一化的原始单通道分数（如 BM25 与余弦相似度）。对融合流中新准入的第 $i$ 条候选，记 $u_i \in [0.0, 1.0]$ 为其归一化去重效用贡献（重复项或已覆盖等价证据取 $u_i = 0.0$），累计效用 $U(k) = \sum_{i=1}^{k} u_i$。在滑动窗口 $W =$ `marginal_gain_window_candidates [TO_VALIDATE]` 上，第 $k \ge W$ 步的归一化边际收益定义为 $\Delta G(k) = \frac{U(k) - U(k - W)}{W} \in [0.0, 1.0]$。
- **确定性评估与终止规则**：仅当以下三项条件同时成立时，才允许（MAY）触发 `MARGINAL_GAIN_BELOW_THRESHOLD` 以终止可选/次级候选扩展：（1）`mandatory_channels_completed == true`，（2）已评估候选总数 $k \ge \max(\text{min\_evaluated\_candidates}, W)$（`[TO_VALIDATE]`），且（3）严格不等式 $\Delta G(k) < \text{min\_marginal\_gain\_threshold}$（`[TO_VALIDATE]`）成立。
- **确定性边界与决胜优先级**：
  - **边界规则**：当 $\Delta G(k) == \text{min\_marginal\_gain\_threshold}$ 时，严禁（MUST NOT）触发早停（仅严格 `<` 不等式生效）。
  - **同分候选决胜**：窗口评估前，归一化得分相同的候选必须（MUST）按 `(normalized_score DESC, canonical_commit_cursor DESC, memory_id ASC)` 确定性排序。
  - **原因优先级**：同一检查点同时满足多项停止条件时，`early_stop_reason` 必须（MUST）按严格优先级确定性裁决：`FENCE_OR_REVOCATION_PREEMPTED > CALLER_CANCELLED > DEADLINE_EXPIRED > BUDGET_EXHAUSTED > MARGINAL_GAIN_BELOW_THRESHOLD > SUFFICIENCY_CRITERIA_MET > NONE_NATURAL_COMPLETION`。
- **强制非完结联动**：只要 `early_stop_reason != NONE_NATURAL_COMPLETION`，响应严禁（MUST NOT）输出 `completeness_verdict = COMPLETE`。
- **协作式取消与围栏抢占**：取消必须（MUST）协作传播至所有子通道、图遍历、证据展开与重排任务。截止或取消后到达的迟到结果必须（MUST）丢弃，且严禁（MUST NOT）写入 Working Set 或缓存（`late_result_cache_write_permitted: false`），除非在策略允许下完成独立权威复核。在途 `ForgetFence` 或 `PermissionEpoch` 推进（`FENCE_OR_REVOCATION_PREEMPTED`）必须（MUST）覆写常规取消流程并立即抑制未复核结果（`I-13`、`I-20`）。

## 6. `completeness_and_omission_envelope`（真实完整性与遗漏信封，与 `SR24-06` 统一 Schema）

```yaml
completeness_and_omission_envelope:
  completeness_verdict: "COMPLETE | PARTIAL_BUDGET | PARTIAL_DEADLINE | PARTIAL_CHANNEL_FAILURE | PARTIAL_STALE_WATERMARK | DEGRADED_NON_GPU"
  top_k_filled_is_not_complete_enforced: true
  early_stop_reason: "NONE_NATURAL_COMPLETION | DEADLINE_EXPIRED | BUDGET_EXHAUSTED | MARGINAL_GAIN_BELOW_THRESHOLD | SUFFICIENCY_CRITERIA_MET | CALLER_CANCELLED | FENCE_OR_REVOCATION_PREEMPTED"
  required_channels: ["channel_id"]
  executed_channels: ["channel_id"]
  omitted_channels:
    - channel_id: "string"
      omission_reason: "BUDGET_EXHAUSTED | DEADLINE_EXPIRED | CHANNEL_FAILURE | STALE_WATERMARK | GPU_UNAVAILABLE | EARLY_STOP"
  budget_exhausted_dimensions: ["MAX_PARALLEL_CHANNELS | MAX_CANDIDATES | MAX_GRAPH_FANOUT | MAX_CANONICAL_REVALIDATIONS | MAX_EVIDENCE_BYTES | CPU_QUOTA | RAM_QUOTA | WALL_CLOCK"]
  stale_channel_lags:
    - channel_id: "string"
      partition_id: "opaque-partition-id"
      required_canonical_fence: "owner-d-canonical-commit-cursor"
      observed_index_watermark: "owner-f-index-watermark"
      cursor_lag_commits: 0
      estimated_lag_ms: 0
```

- **6 态封闭判定枚举（与 `SR24-06` 统一）**：`completeness_verdict` 必须（MUST）严格取值于 `{COMPLETE, PARTIAL_BUDGET, PARTIAL_DEADLINE, PARTIAL_CHANNEL_FAILURE, PARTIAL_STALE_WATERMARK, DEGRADED_NON_GPU}`。任何 fail-closed 安全、鉴权或规范围栏故障必须（MUST）以强类型错误信封返回，严禁（MUST NOT）伪装为 `PARTIAL_*` 或 `DEGRADED_NON_GPU`。
- **top-k 填满不等于完备**：`top_k_filled_is_not_complete_enforced` 必须（MUST）为 `true`；返回满额 `top_k` 候选严禁（MUST NOT）单独作为签发 `COMPLETE` 的依据。
- **严格非完结断言**：只要 `omitted_channels[]`、`budget_exhausted_dimensions[]`、`stale_channel_lags[]` 任一非空，或 `early_stop_reason != NONE_NATURAL_COMPLETION`，签发 `completeness_verdict = COMPLETE` 属于严格禁止行为（FORBIDDEN）；任何企图违反均必须（MUST）在内部以 `ERR_RT_ENVELOPE_INVARIANT_VIOLATION`（`500`）阻断。
- **双维滞后字段（`I-15`，与 `SR24-06` 统一）**：每条滞后通道记录必须（MUST）同时报告逻辑提交滞后（`cursor_lag_commits`）与挂钟估算滞后（`estimated_lag_ms`），并附带强类型 `required_canonical_fence` 与 `observed_index_watermark`。挂钟 `estimated_lag_ms` 严禁（MUST NEVER）与逻辑提交序混淆或替代逻辑围栏比较。
- **`STRICT` 水位 Fail-Closed**：对要求 `STRICT` 一致性的请求，若截止前观测索引水位无法追平 `required_canonical_fence`，运行时必须（MUST）fail-closed 返回 `ERR_RT_STRICT_WATERMARK_TIMEOUT`（`504`/`503`），严禁静默降级为 `PARTIAL_STALE_WATERMARK`。
- **序列化前权威复核检查点**：在最终序列化及向 `Owner G` 移交前，`Owner F` 必须（MUST）复核当前 `Owner I` `PermissionEpoch` 与 `Owner D` `ForgetFenceGeneration`/`ForgetFenceCursor`；任一权威不可核验时必须（MUST）fail-closed 返回 `ERR_RT_FENCE_UNVERIFIABLE`（`503`）。

## 7. Fail-Closed 错误码规范表

精确线协议/HTTP 状态码归属 `Owner H` 权威；下表定义规范 `Owner F` 错误码标识、建议 `Owner H` 映射与强制零泄露处置：

| 错误码（`Owner F` 规范名） | 建议 `Owner H` 映射 | 触发条件与零泄露处置 |
| --- | --- | --- |
| `ERR_RT_ADMISSION_AUTH_UNAVAILABLE` | `503` | `Owner I` 鉴权或 `PermissionEpoch` 不可达 -> fail-closed 有界重试，禁泄策略细节 |
| `ERR_RT_P3_WARMUP_UNAUTHORIZED` | `403` | 无授权请求 `P3` 缓存预热 -> 硬拒绝，禁泄缓存命中率或键存在性 |
| `ERR_RT_OVERLOADED_SHED` | `503` | 触发过载降载阶梯 Step 1、Step 2 或 Step 5 -> 强制携带抖动 `retry_after_ms [TO_VALIDATE]`，零跨租户元数据 |
| `ERR_RT_FAIR_SHARE_THROTTLED` | `429` | 触发阶梯 Step 4 单一 Principal 超 DRR 公平份额 -> 强制携带抖动 `retry_after_ms [TO_VALIDATE]`，零同侪元数据 |
| `ERR_RT_POST_ADMISSION_ABORTED` | `503` | 签发 `SchedulerLease` 后发生不可恢复内部异常 -> 显式终态错误，零静默丢弃 |
| `ERR_RT_FENCE_UNVERIFIABLE` | `503` | 序列化前无法复核 `Owner D` `ForgetFence` 或 `Owner I` `PermissionEpoch` -> fail-closed 阻断 |
| `ERR_RT_STRICT_WATERMARK_TIMEOUT` | `504`/`503` | `STRICT` 请求截止前水位未追平 `required_canonical_fence` -> fail-closed 拒绝 |
| `ERR_RT_ENVELOPE_INVARIANT_VIOLATION` | `500` | 企图在存在遗漏、预算耗尽、滞后通道或非自然早停时签发 `COMPLETE` -> 内部断言阻断 |

## 8. 可证伪 CI / 混沌验收门禁

| 门禁 ID | 验证目标与可证伪断言 | 关联不变量 |
| --- | --- | --- |
| `GATE-SR24-03-01` | **不可信 `P0` 伪造降级与防饿死**：注入 95% 无有效 Owner I 授权的伪造 `CRITICAL` 紧急度提示并与合法授权 `P0` 并发；必须（MUST）将 100% 伪造请求钳制至 `effective_class <= P1`（`UNTRUSTED_URGENCY_CLAMPED`），且合法 `P0` 零饿死。 | `I-12`, `I-13` |
| `GATE-SR24-03-02` | **DRR 跨 Principal 赤字公平性**：以 10x 噪声邻域主体与守规主体并发；噪声邻域必须（MUST）优先触发 `ERR_RT_FAIR_SHARE_THROTTLED`，守规方必须（MUST）获得公平保障，且流队列排空后赤字必须（MUST）立即归零。 | `I-13`, `I-22` |
| `GATE-SR24-03-03` | **5 阶过载降载顺序与黑盒防泄露探测**：跨 `P0..P3` 施加持续 CoDel 驻留压力；降载必须（MUST）严格按 Step 1 -> Step 2 -> Step 3 -> Step 4 -> Step 5 执行，黑盒探测必须（MUST）证实 `429`/`503` 响应中零跨租户 Principal ID、受保护 Scope 名、全局队列深度与未授权计数泄露。 | `I-13`, `I-22` |
| `GATE-SR24-03-04` | **准入后零静默丢弃混沌**：在签发 `SchedulerLease` 后注入下游通道崩溃与工作协程中止；100% 持租请求必须（MUST）到达显式终态（`ERR_RT_POST_ADMISSION_ABORTED` 或强类型部分/取消结果），静默丢弃率 0%，且显式携带 `NON_DURABLE_READ_ADMISSION`。 | `I-06` |
| `GATE-SR24-03-05` | **确定性边际收益早停、`top-k full` != `COMPLETE` 与 `SR24-06` 统一信封校验**：（a）在 `SR19_04_FUSED_NORMALIZED_0_1` 确定性归一化候选流上，必须（MUST）验证当 `mandatory_channels_completed == false` 或精确相等 $\Delta G(k) == \text{min\_marginal\_gain\_threshold}$ 时绝不早停，在 $k \ge \max(\text{min\_evaluated\_candidates}, W)$ 且严格满足 $\Delta G(k) < \text{min\_marginal\_gain\_threshold}$ 时确定性触发早停，并按精确优先级裁决并发停止条件；（b）在填满 `top_k` 的同时注入遗漏通道、耗尽预算维度、水位滞后（`cursor_lag_commits > 0`）或边际收益早停；运行时严禁（MUST NEVER）输出 `COMPLETE`（否则必须（MUST）通过 `ERR_RT_ENVELOPE_INVARIANT_VIOLATION` 阻断），且 Schema 校验必须（MUST）完全匹配与 `SR24-06` 共用的 6 态 `completeness_verdict` 枚举与双维滞后字段。 | `I-15`, `I-22` |
| `GATE-SR24-03-06` | **高优先级/合并刷新围栏不变量与双语一致**：在 `P0` 执行与 `STEP_3_COALESCE_KEY_SAFE_REFRESH` 期间推进 `PermissionEpoch` 或 `ForgetFenceGeneration`；运行时必须（MUST）立即抑制受限条目或 fail-closed（`ERR_RT_FENCE_UNVERIFIABLE`），且 CI 必须（MUST）验证 EN/zh-CN 语义、标识符、RFC 2119 词元与 `Source revision` 100% 一致。 | `I-13`, `I-20`, `I-22`, `I-23`, `I-24` |

## 9. 可观测性与隐私边界

- 指标必须（MUST）仅按粗粒度优先级/原因分类记录队列深度、CoDel 驻留时延、降级计数（`UNTRUSTED_URGENCY_CLAMPED`）、DRR 限流计数、降载阶梯激活、早停原因与 `completeness_verdict` 分布。
- Principal ID、`request_id` 与 `scope_partition_hash` 仅允许（MAY）出现在受控链路追踪中，严禁（MUST NOT）作为高基数指标标签。
- 日志、指标、追踪与错误信封必须（MUST）排除原始 Memory 文本、原始 Evidence 载荷、受保护 Scope 名称及未授权候选计数。
