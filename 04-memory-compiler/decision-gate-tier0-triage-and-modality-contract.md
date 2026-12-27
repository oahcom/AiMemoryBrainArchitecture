---
document_metadata:
  domain: "memory-compiler"
  role: "design-specification"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #4877 (WI-DG-03), Parent Umbrella #4871; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch specification aligned with 2026-12-27 #4871 DecisionBackend architecture; runtime implementation and fault-injection verification remain Unverified."
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Domain 3 Memory Compiler Tier 0 TriageBucket routing, modality pre-classification, zero silent drop, and dual-point ForgetFence/PermissionEpoch re-check (#4877)."
    canonical_scope_id: "memory-compiler/decision-gate-tier0-triage-and-modality"
    canonical_scope_keywords:
      - "memory-compiler"
      - "decision-gate"
      - "triage-bucket"
      - "cm15-03"
      - "sec13-06"
      - "modality-receipt"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Memory Compiler Tier 0 分诊路由与多模态预分类契约（`WI-DG-03` / `#4877`）

## 1. 目标与架构绑定

本规范定义 AIMBA Issue `#4877`（`WI-DG-03`，Owner E，父级总括 `#4871`）在 Domain 3 Memory Compiler 中的纯架构设计契约，与 `2026-12-27` 对齐的 `#4871` `DecisionBackend` 架构及 `#4875` `ADR-TEC-011` 保持一致。

- **嵌入定位**：将 `#4875` `aimba-decision-gate` 嵌入为 Memory Compiler 写入分诊与多模态预分类的 `CM15-03` Tier 0 确定性/System-1 加固层。
- **架构红线**：生产写路径不得依赖外部公网模型服务；所有未实证数值均显式标记 `[TO_VALIDATE]`。

| 运行档位 | 后端实现 | 模型与量化规格 | 网络与隔离边界 | 目标硬件与适用场景 |
| :--- | :--- | :--- | :--- | :--- |
| 默认零 GPU 生产档 | `LocalOnnxBackend` | `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli`（MIT），ONNX INT8 | 零网络、进程内本地推理 | 无 GPU 节点，生产默认主路径 |
| 可选本地 AMD GPU 升级档 | `HttpSystemOneBackend` | `perplexity-ai/pplx-decider-flash-v1.3`（4B），Q8 约 `4.5 GB [TO_VALIDATE]` / Q4 约 `2.8 GB [TO_VALIDATE]`，`llama.cpp`/Ollama | 仅限 loopback/LAN | RX 6600（8 GB）或 RX 6800 XT（16 GB） |
| Shadow / 离线评测档 | `oc/jev-1.13-free` | 经由 `9router` + CF WARP 路由 | 严禁进入在线生产主路径 | 仅限离线回放与阈值校准 |

## 2. `Accepted` 前后边界与 `discard_transient` 物理禁令

- **Pre-`Accepted`**：队列饱和或依赖不可用时拒绝接纳并透传背压，返回 `DEPENDENCY_UNAVAILABLE (RETRYABLE_DEPENDENCY_UNAVAILABLE)` 与 `retry_after_ms [TO_VALIDATE]`（建议初始探测区间 `250–2000 ms [TO_VALIDATE]`），并记录拒绝指标（`queue_id`、`policy_version`、`retry_after_ms`）。
- **Post-`Accepted`（`CM15-03 §2`）**：**严格禁止静默丢弃（silent drop）**。`CRITICAL_OUTCOME` 与 `INTERACTIVE_EVENT`（及任何非遥测 Post-`Accepted` 事件）**严禁**降级至 `REPLACEABLE_TELEMETRY` 或与遥测合并；过载、超时或显存余量不足时**仅允许**转入 Stage Journal `DEFERRED` 并持久化落盘（`durable non-drop`）。
- 每次 Post-`Accepted` 处置**必须**产出可审计的 `triage_disposition` 回执：`event_id`、`bucket`、`queue_id`、`fsm_state`、`disposition_reason`、`policy_version`、`timestamp_utc`。
- **`discard_transient` 物理禁令**：任何配置、环境变量或下游调用传入 `discard_transient`，**必须**立即 Fail-Closed 并发出审计事件 `DISCARD_TRANSIENT_FORBIDDEN`（严禁静默忽略）。

## 3. 四档 `TriageBucket` ↔ `CM15-03` 隔离队列与七态 Stage Journal FSM

| `TriageBucket` 枚举 | 对应 `CM15-03` 隔离队列 | 配额与借用上限 | 典型负载与行为约束 |
| :--- | :--- | :--- | :--- |
| `CriticalPreferenceOrGovernance` | `CRITICAL_OUTCOME` | 保障 `>= 40%` | 撤销、Forget、事实纠错、用户硬约束、关键决策；支持 `P0_DIRECT_WRITE`；禁止降级或与遥测合并 |
| `FactExtractionCandidate` | `INTERACTIVE_EVENT` | 保障 `>= 35%` | 交互事件与事实抽取；由 Tier 0 `det_confidence` 驱动路由 |
| `RawArchiveOnly` | `BULK_IMPORT` | `<= 15%`，空闲借用上限 `<= 30%` | 批量归档导入；不得抢占保障配额 |
| `EphemeralTelemetryCandidate` | `REPLACEABLE_TELEMETRY` | `<= 10%`，空闲借用上限 `<= 15%` | 临时遥测；**唯一合法可合并（coalesce）队列**（`I-05` 守卫：仅当 `lane == REPLACEABLE_TELEMETRY && coalesceable == true && coalesce_key != null` 时允许同键合并，且必须完整保留全部 `superseded_event_ids[]`） |

注：上述配额比例与触发水位尚待压测验证 `[TO_VALIDATE]`。

**七态 Stage Journal FSM**（严格对齐 `CM15-03` 与 `#4459`）：**5 个非终态**（`QUEUED`、`IN_PROGRESS`、`DEFERRED`、`RETRY_QUEUED`、`DLQ_PARKED`）与 **2 个终态**（`STAGE_COMMITTED`、`SUPPRESSED_QUARANTINED`）。
- 合法状态转换（严格对齐 `CM15-03 §4`，**严禁**绕过 `IN_PROGRESS` 直接跨态跃迁）：
  - `QUEUED` → `IN_PROGRESS`
  - `IN_PROGRESS` → `STAGE_COMMITTED` | `DEFERRED` | `RETRY_QUEUED` | `DLQ_PARKED` | `SUPPRESSED_QUARANTINED`
  - `DEFERRED` → `QUEUED`（重入后须分配新 `AttemptId`/`LeaseId` 并同步复检 `ForgetFence` + `PermissionEpoch`）
  - `RETRY_QUEUED` → `IN_PROGRESS`（重入前须同步复检 `ForgetFence` + `PermissionEpoch`）
  - `DLQ_PARKED` → `RETRY_QUEUED`（授权重放；经 `RETRY_QUEUED` → `IN_PROGRESS` 双点复检后，若命中活跃 `ForgetFence` 或 `STALE_PERMISSION_EPOCH` 则收口至 `SUPPRESSED_QUARANTINED`）
- 终态**不可逆**；关闭 Owner D Forget 屏障前，`SUPPRESSED_QUARANTINED` 必须提交持久无未来发布证明并取得 Owner D `CompleteProducerWork` / `ProducerWorkTerminalReceipt` 终态确认（本地日志状态不可单独关闭 D 屏障）。非法跃迁必须 Fail-Closed 并返回 `ERR_STAGE_JOURNAL_ILLEGAL_TRANSITION`。

## 4. Tier 0 分类、逐级升级与本地显存保护

输入载荷先完成 `DATA_ONLY` 净化，Tier 0 输出 `det_confidence in [0.0, 1.0]`：

| 层级 | 触发条件 | 目标模型 | 最低显存余量 | 资源不足时 Post-`Accepted` 行为 |
| :--- | :--- | :--- | :--- | :--- |
| Tier 0 | 默认入口 | `LocalOnnxBackend` / `HttpSystemOneBackend` | CPU 零显存 / GPU `[TO_VALIDATE]` | Pre-`Accepted` 背压；Post-`Accepted` `DEFERRED` |
| Tier 1a | `< tau_det`（`0.85 [TO_VALIDATE]`） | 本地 3B/4B | `>= 2.0 GiB [TO_VALIDATE]` | 禁止强行加载；`DEFERRED` / `RETRY_QUEUED` |
| Tier 1b | `tier1a_confidence < tau_1a`（`0.78 [TO_VALIDATE]`）或 `schema_validation_failed` 或 `ambiguous_entity_conflict` | 本地 8B | `>= 2.5 GiB [TO_VALIDATE]` | 禁止强行加载；`DEFERRED` / `RETRY_QUEUED` |

在 `8 GB`（`RX 6600`）或 `12–16 GB`（`RX 6800 XT`）宿主机上，升级前必须实时采样可用 VRAM 余量；余量不足时**绝不得触发 OOM kill**，Post-`Accepted` 事件平滑转入 `DEFERRED` / `RETRY_QUEUED` 并产出 `triage_disposition` 回执。

## 5. `P0_DIRECT_WRITE`、`SEC13-06` 多模态回执与双点同步复核

- **`P0_DIRECT_WRITE`**：撤销、Forget、事实纠错、用户硬约束绕过普通 Triage 直入 `CRITICAL_OUTCOME`，禁止降级或与 `REPLACEABLE_TELEMETRY` 合并。
- **`SEC13-06` `modality_sanitizer_receipt`**：非文本模态进入前必须验签（1）可信签名、（2）有效期窗口（`[TO_VALIDATE]`）、（3）字节流摘要完全一致。缺失/过期/篡改触发 **100% Fail-Closed**（Pre-`Accepted` 拒收，Post-`Accepted` 转 `SUPPRESSED_QUARANTINED`）。
- **双点同步复核**（**Pre-Tier-1** 与 **Pre-Commit**）：实时校验 `ForgetFence` + `PermissionEpoch`，优先级严格固定：
  1. `FORGET_FENCE_BLOCKED`
  2. `STALE_PERMISSION_EPOCH`
  3. `AUTHORITY_UNAVAILABLE_FAIL_CLOSED`（严禁 Fail-Open）

## 6. 环境变量配置表、验收门禁与残余盲点

### 6.1 `#4877` 环境变量配置表
类型非法、越界或出现 `discard_transient` 均触发 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`。

| 环境变量名 | 合法值 / 类型 | 默认参考值 | Fail-Closed 触发条件 |
| :--- | :--- | :--- | :--- |
| `AIMBA_DG_BACKEND_KIND` | `local_onnx` \| `http_systemone`（对齐待合入 PR `#4904` `ADR-TEC-011` 二元枚举） | `local_onnx` | 未知枚举（禁止第 3 变体）或生产档误设 `oc/jev-1.13-free` |
| `AIMBA_DG_LOCAL_ONNX_MODEL_PATH` | 本地只读路径 | 随包分发路径 `[TO_VALIDATE]` | 不存在、摘要不符或尝试联网 |
| `AIMBA_DG_W3_ENABLED` | 布尔值 `bool` | `false` | 非布尔值或域 3 开关非法 |
| `AIMBA_DG_HTTP_BASE_URL` | 仅限 loopback/LAN HTTP(S) | `http://127.0.0.1:8080` `[TO_VALIDATE]` | 非 loopback/LAN 或公网出口 URL（生产写路径严禁外部公网出口） |
| `AIMBA_DG_TIER0_TAU_DET`（alias: `AIMBA_DG_TAU_DET`） | 浮点数 `[0.70, 0.95]` | `0.85 [TO_VALIDATE]` | 缺失、`NaN`、越界或非数值 |
| `AIMBA_DG_TIER1A_TAU_1A`（alias: `AIMBA_DG_TAU_1A`） | 浮点数 `[0.65, 0.90]` | `0.78 [TO_VALIDATE]` | 缺失、`NaN`、越界或 `> TAU_DET` |
| `AIMBA_DG_QUEUE_PCT_CRITICAL_MIN` / `AIMBA_DG_QUEUE_PCT_INTERACTIVE_MIN` | 整数 `>= 40` / `>= 35` | `40` / `35` | 低于 `CM15-03` 保底下限 |
| `AIMBA_DG_QUEUE_PCT_BULK_MAX` / `AIMBA_DG_QUEUE_PCT_TELEMETRY_MAX` | 整数 `<= 15` / `<= 10` | `15` / `10` | 超出 `CM15-03` 饱和上限 |
| `AIMBA_DG_VRAM_HEADROOM_TIER1A_GIB` | 浮点数 `>= 2.0` | `2.0 [TO_VALIDATE]` | 低于 `2.0 GiB` 下限或 `NaN` |
| `AIMBA_DG_VRAM_HEADROOM_TIER1B_GIB` | 浮点数 `>= 2.5` | `2.5 [TO_VALIDATE]` | 低于 `2.5 GiB` 下限或 `< Tier 1a` |
| `AIMBA_DG_PRE_ACCEPT_RETRY_AFTER_MS`（alias: `AIMBA_DG_RETRY_AFTER_MS`） | 正整数 `u64 > 0`（毫秒） | `250 [TO_VALIDATE]` | `<= 0` 或非整数 |
| `AIMBA_DG_DEFERRED_MAX_TTL_MS` / `AIMBA_DG_RETRY_MAX_ATTEMPTS` | `u64 > 0` / `u32 ∈ [1, 5]` | `[TO_VALIDATE]` / `3` | `<= 0` 或越界 |
| `AIMBA_DG_FORBID_DISCARD_TRANSIENT`（遗留字符串别名: `AIMBA_DG_DISCARD_POLICY`） | 布尔值恒 `true`（别名仅允 `defer`，禁止 `discard_transient`） | `true` | 设为 `false` 或传入 `discard_transient` → `DISCARD_TRANSIENT_FORBIDDEN` |
| `AIMBA_DG_REQUIRE_MODALITY_RECEIPT`（alias: `AIMBA_DG_MODALITY_RECEIPT_REQUIRED`） | 布尔值恒 `true` | `true` | 设为 `false` 直接拒启 |
| `AIMBA_DG_MODALITY_RECEIPT_MAX_AGE_S` | 正整数（秒） | `300 [TO_VALIDATE]` | `<= 0` 或超出策略上限 |
| `AIMBA_DG_AUTHORITY_TIMEOUT_MS` | 正整数（毫秒） | `200 [TO_VALIDATE]` | `<= 0` |
| `AIMBA_DG_POLICY_VERSION` | 非空字符串 | `dg-tier0-v1 [TO_VALIDATE]` | 为空 |


#### `ADR-TEC-009` 五类封闭错误映射

| 本域错误 / 事件 | `ADR-TEC-009` 封闭顶层类 | 协调与处置 |
| :--- | :--- | :--- |
| `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` | `INVARIANT_FATAL` | 与 `CM15-03` `ERR_COMPILER_CONFIG_INVALID_FAIL_CLOSED` 同属配置非法 Fail-Closed 子原因 |
| `ERR_STAGE_JOURNAL_ILLEGAL_TRANSITION` | `INVARIANT_FATAL` | 阻断非法 FSM 跃迁并保持原状态 |
| `DISCARD_TRANSIENT_FORBIDDEN` | `INVARIANT_FATAL` | 拦截禁用丢弃策略 |
| `FORGET_FENCE_BLOCKED` | `AUTHZ_DENIED` | 最高优先级阻断并转 `SUPPRESSED_QUARANTINED` |
| `STALE_PERMISSION_EPOCH` | `AUTHZ_DENIED` | Pre-`Accepted` 拒收；Post-`Accepted` 按 `CM15-03 §4` 与 `I-13` 转入终态 `SUPPRESSED_QUARANTINED`（隔离暂存产物并禁用后续发布，待 Owner D 终态回执关闭屏障） |
| `AUTHORITY_UNAVAILABLE_FAIL_CLOSED` | `DEPENDENCY_UNAVAILABLE` | 阻断提交（严禁 Fail-Open） |
| `modality_sanitizer_receipt` 缺失/过期/篡改 | `VALIDATION_INVALID` / `AUTHZ_DENIED` | Pre-`Accepted` 拒收；Post-`Accepted` 转 `SUPPRESSED_QUARANTINED` |

### 6.2 验收门禁

| 门禁编号 | 验收目标 | 核心判定准则 | 当前状态 |
| :--- | :--- | :--- | :--- |
| `GATE-DG-06` | `CM15-03` 零丢弃、`discard_transient` 禁令与隔离 | Post-`Accepted` 静默丢弃率 `= 0%`；完整 `triage_disposition` 回执；100% 拦截 `discard_transient` 并记 `DISCARD_TRANSIENT_FORBIDDEN`；`P0_DIRECT_WRITE` 零降级/零合并 | `Unverified` |
| `GATE-DG-10` | `SEC13-06` 回执、双点复核与 VRAM 防 OOM | 非法 `modality_sanitizer_receipt` 100% 拒收或隔离；严格遵守 `FORGET_FENCE_BLOCKED > STALE_PERMISSION_EPOCH > AUTHORITY_UNAVAILABLE_FAIL_CLOSED`；RX 6600 / RX 6800 XT OOM kill `= 0` | `Unverified` |

### 6.3 残余盲点
1. `tau_det`（`0.85 [TO_VALIDATE]`）与 `tau_1a`（`0.78 [TO_VALIDATE]`）尚缺中英混合语料 Shadow 校准。
2. 显存余量门槛（`2.0`/`2.5 GiB [TO_VALIDATE]`）尚未覆盖 ROCm/Vulkan 桌面并发与碎片化尖峰。
3. 多节点 `modality_sanitizer_receipt` 过期校验时钟偏移容差尚未实测 `[TO_VALIDATE]`。
4. 权威源长期不可用导致的 `DEFERRED`/`RETRY_QUEUED` 积压需联动存储配额告警 `[TO_VALIDATE]`。
5. 上游多模态净化器故障将导致非文本模态 100% 拒收或隔离，需独立恢复演练评估。
