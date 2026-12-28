---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-011：`aimba-decision-gate` 决策门控薄契约壳与双实现 `DecisionBackend` 规范

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#4875`（`WI-DG-01`）、`#4871`（父 Umbrella）；按 `2026-12-27` `#4871` 终裁取代 `#4875` 最初的纯词法/正则 `zev-rs` 打分内核范围
- **双语对应文档**：[ADR-TEC-011.en.md](./ADR-TEC-011.en.md)（Shape-3 同目录 1:1 双语配对；`document_metadata.bilingual_counterpart` 遵循 `GOV-DOC-002 DM-12` 保持 `null` 直至设立 `docs/{en,zh-CN}/` 镜像）

## Context

`#4875`（`WI-DG-01`）最初规划移植 `bhubbard/zev-rs` v0.3.11 的词法/正则启发式打分内核作为本地决策门控基础。经 `2026-12-27` `#4871` 源码审计、第三方盲测榜单交叉比对与现场验证，上述方案被正式证伪并废弃：

1. **性能与并发实现不符预期**：`zev-rs` v0.3.11 源码实证为 `0` SIMD（伪 SIMD），内部使用非无锁的 `RwLock<HashMap>`，无法满足高并发低抖动门控基线。
2. **语义与多语言能力不足**：`zev-rs` 在纯英文场景仅达 `56.28%–64.07%`；中文词法否定判别在 CNeSp 上的上限仅 `33.8%–36.3% F1`，无法承担中英否定、双重否定、伪否定与转折等关键语义保护。
3. **拓扑与不变量红线**：决策门控属于本地/受控辅助裁决能力，必须严格遵守 `I-01`–`I-24`，不得在 `ADR-TEC-009` 既有七大六边形端口之外新增第 8 个六边形端口，也不得污染 `MemoryCompiler/ModelProvider`（`I-03`）。

因此需要一套极简、可审计、零供应链膨胀的纯 Rust 薄契约壳，以及统一但严格收敛的后端适配契约。

## Decision

建立独立 crate `aimba-decision-gate` 作为**纯 Rust 薄契约壳**（目标代码量 `~500–800 LOC [TO_VALIDATE]`），彻底放弃重写 `zev-rs` 词法/正则/伪 SIMD 打分内核。外层统一封装 `ADR-TEC-009` 5 类封闭错误映射、`ExecutionBudget` 单调超时与取消传播、Hard Floor 语义保护、单候选独立温度校准、`0.0%` 选项顺序翻转确定性排序、`SSOT-5 #4246` 16 元组缓存硬锁与并发背压；内层通过单一 `DecisionBackend` trait 仅提供 **2 个具体实现**。

### 1. 六边形边界与 `I-01`–`I-24` 兼容性

- **无第 8 端口**：`aimba-decision-gate` 仅作为现有端口内部（检索精筛、Compiler Tier 0 预分类、I-12 安全前哨）的嵌入式库壳或受控驱动辅助模块，**不**在 `ADR-TEC-009` 七大端口之外注册新六边形端口。
- **不污染 `ModelProvider`（`I-03`）**：门控判别契约（候选独立校准分值、Hard Floor 标记、封闭错误枚举）与通用生成式模型编译端口物理隔离，严禁将门控逻辑耦合进 `MemoryCompiler/ModelProvider` 的 Prompt/生成接口。
- **单向依赖原则**：外层业务模块依赖契约类型与 `DecisionGate` 入口；核心契约模块严禁直接引入网络客户端、Web 框架或重型 ML 训练运行时。

### 2. 统一 `DecisionBackend` 双实现契约与反膨胀规则

为避免锁死单一部署形态同时防止适配器数量失控，`DecisionBackend` **严格限定为以下 2 个具体实现**（反膨胀规则：严禁为 `llama.cpp`、Ollama、vLLM、`9router`、OpenRouter、TypeSafe Jev 或 Perplexity 各自新增独立 backend trait 或独立适配器 struct；全部 HTTP 变体必须统一收口至 `HttpSystemOneBackend` 配置）：

| 实现名称 | 部署角色与默认状态 | 运行形态与绑定模型 | 网络与出口边界 |
| :--- | :--- | :--- | :--- |
| `LocalOnnxBackend` | **默认零 GPU 生产主线**（也是 I-12 安全前哨默认唯一绑定） | 进程内加载 INT8 ONNX Runtime；绑定 `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli`（MIT，XNLI 中文 `81.16%`）、按需叠加 `BAAI/bge-reranker-v2-m3`（MIT），以及独立物理隔离的 `Horizon-Labs/prompt-injection-guard-small`（141M，Apache-2.0，ONNX INT8 `~303 MB`，用于 `#4879`） | **零网络、零外部依赖**；无出站 HTTP 权限与依赖编译 |
| `HttpSystemOneBackend` | **统一 HTTP 适配**（可选本地 GPU 升档、Shadow 对照或自定义端点） | 单一实现，统一配置：`base_url` + 可选 `api_key`（仅允许 env / secret ref 注入，日志与错误回显强制脱敏）+ `model` + `wire_mode`（`systemone` 对应 `/v1/systemone`；`chat_json` 对应 `/v1/chat/completions` JSON 透传）+ 可选自定义 headers。覆盖：（a）本机/局域网 GPU 服务（`llama.cpp` / Ollama / vLLM 运行 `perplexity-ai/pplx-decider-flash-v1.3` 4B，Q8 `~4.5 GB` / Q4 `~2.8 GB`，适配 AMD RX 6600 8 GB / RX 6800 XT 16 GB）；（b）`9router` 网关（`oc/jev-1.13-free`，**仅限 Shadow / 离线标定**，严禁进生产热路径）；（c）自定义第三方 / 自建 API | 访问 **loopback / 内网以外**的外部 URL 时，**MUST** 显式设置 `allow_external_egress = true` 并受 `ExecutionBudget` 硬超时约束；未显式放行一律 fail-closed 拒绝 |

**安全与物理隔离红线**：
- **密钥隔离（`SecretRef` 四层硬边界）**：`api_key` 严禁硬编码或明文落盘，仅允许通过 `AIMBA_DG_HTTP_API_KEY_SECRET_REF` 注入；配置持久化 DTO（`SecretRef { scheme, target }`）仅放行白名单 scheme（`env://` 限前缀白名单、`file://` 限绝对路径/`0600`/禁 symlink 穿越），自定义 `Deserialize` 拒绝裸密钥字面量与未知前缀；运行期解析态（`ResolvedSecret`）与配置态物理分离，**禁止**实现 `serde::Serialize` 且 `Debug`/`Display` 恒输出 `"[REDACTED]"`（单向脱敏不可回读），任何 `tracing` 日志、指标标签、审计记录与错误消息零明文泄露。
- **I-12 安全前哨物理隔离（`#4879`）**：鉴于通用决策器在伪造政策前缀对抗注入下召回率可由 `82.90%` 骤降至 `3.88%`，I-12 安全前哨 **MUST** 使用独立的 `Horizon-Labs/prompt-injection-guard-small`，默认强制绑定 `LocalOnnxBackend`，严禁与通用路由/决策模型合用，且严禁将未脱敏安全载荷静默外发至 `HttpSystemOneBackend`。
- **Shadow 通道隔离**：`oc/jev-1.13-free`（CF WARP 实测暖连接下限 `750–900 ms`、冷连接 p50 `1,459 ms`、共享出口存在 `429` 限流风险）仅允许在非热路径离线/Shadow 对照标定中使用。

### 3. 锁定淘汰清单（不重复评估）

以下模型与内核经 `2026-12-27` `#4871` 终裁明确淘汰并锁定，不得在本仓重复引入或立项评估：
- `zev-rs` v0.3.11 词法/正则/伪 SIMD 打分内核；
- `Vela-2.0-0.3B`（Issue `#4668` 实证 `8.5x` CPU 退化与精度倒退）；
- `Laya`、`Von`、`Kev 0.6B/4B`；
- `jina-decision-v1`（`CC-BY-NC-4.0` 禁止商用）；
- `Nemotron 3.5 Decision 8B`（缺少 ECE 校准）；
- `Liquid AI d1-2B`（LFM 许可限制及后续版本闭源）；
- `Strands Decider 2B`、`zhihz/openjev`、`qev-0.8b`；
- `pplx-decider-v1.3` 27B（INT4 显存需求 `17.6–18.8 GB`，超出 RX 6800 XT 16 GB 显存上限）。

### 4. 供应链硬门禁（`cargo deny` 与 `cargo tree`）

CI 必须对 `aimba-decision-gate` 执行 `cargo deny check` 与 `cargo tree -p aimba-decision-gate -e features` 硬门禁：
- **核心契约 crate 全局禁用清单**：`serde-pickle`、`axum`、`apfel-rs`、`candle-*`、`mlx-*`、`tokio` 的 `full` feature、`xxhash-rust`。
- **`ureq` 隔离与禁手写协议栈规则**：核心契约模块与 `LocalOnnxBackend` 默认 feature 集 **MUST** 禁止引入 `ureq`（以及任何出站 HTTP 客户端），确保默认构建零网络栈；显式可选 feature `http-systemone`（`HttpSystemOneBackend`）**MUST** 复用成熟轻量同步 HTTP/1.1 客户端（首选 `ureq` v3 裁剪 feature 集 `default-features = false, features = ["json"]`；`vm-43-ubuntu` `rustc 1.100.0` 独立 S4 实测：无 TLS 增量仅 **`+305 KB` stripped / `20` 行依赖树 / release 冷编译 `20.32s`**），**严禁**手写裸 `std::net::TcpStream` HTTP/1.1 编解码、chunked 或 keep-alive 状态机；HTTPS 场景按需启用 `rustls`/`ring` 或 `native-tls` 并显式禁用 3xx 自动重定向（防 SSRF 与凭据泄露）。

### 5. 概念 Rust 接口与 `ADR-TEC-009` 五类封闭错误映射

#### 5.1 核心概念类型（无外部网络耦合）

```rust
pub struct ExecutionBudget {
    pub remaining_budget_ms: u64,
    pub cancel_token: CancelToken,
    pub max_candidates: usize,
    pub cancel_check_stride: usize, // 默认 16
}

/// SR18-05 容量与可用性降级轴（严禁放宽 SafetyPathMode 或降级 TaintLevel）
pub enum DegradeLevel {
    L0Normal,
    L1Degraded,
    L2UncertainCapped,
    L3SecurityOnly,
}

/// 安全路径强制模式轴（SecurityFailClosed 永久禁缓存且遇异常必 Fail-Closed）
pub enum SafetyPathMode {
    Standard,
    SecurityFailClosed,
}

/// SEC13-06 Biba/Denning 完整性/污点晶格轴（T0 最高可信 .. T4 不可信，单调上确界）
pub enum TaintLevel {
    T0,
    T1,
    T2,
    T3,
    T4,
}

pub enum VecChannelStatus {
    Available,
    DegradedFallback,
    Disabled,
}

pub struct GateRequest<'a> {
    pub scope_id: &'a str,
    pub tenant_id: &'a str,
    pub policy_version: &'a str,
    pub degrade_level: DegradeLevel,
    pub safety_path_mode: SafetyPathMode,
    pub taint_level: TaintLevel,
    pub auth_ctx_digest: [u8; 32], // RFC 8785 JCS + HMAC-SHA256
    pub vec_channel_status: VecChannelStatus,
    pub query: &'a str,
    pub candidates: &'a [GateCandidate<'a>],
    pub hard_floor_tags: &'a [HardFloorTag],
    pub budget: ExecutionBudget,
}

pub trait DecisionBackend: Send + Sync {
    fn backend_kind(&self) -> BackendKind; // LocalOnnx | HttpSystemOne
    fn score_independent(
        &self,
        req: &GateRequest<'_>,
        candidate_idx: usize,
    ) -> Result<RawBackendScore, GateError>;
}

pub trait DecisionGate: Send + Sync {
    fn evaluate(&self, req: &GateRequest<'_>) -> Result<GateResponse, GateError>;
}
```

- **跨作用域批处理拒绝**：若单次 `GateRequest.candidates` 内混入不同 `scope_id` 或 `tenant_id`，入口必须在进入后端前立即 fail-closed 返回 `AUTHZ_DENIED` / `CrossScopeBatchRejected`。
- **三轴严格正交解耦（`DegradeLevel` / `SafetyPathMode` / `TaintLevel`）**：`SR18-05` 降级态（`L0..L3`）、安全路径强制模式（`Standard` / `SecurityFailClosed`）与 `SEC13-06` 污点等级（`T0..T4`）必须作为三个独立正交字段传递，严禁混叠为单一互斥枚举；`DegradeLevel` 升级严禁放宽 `SafetyPathMode` 或降级 `TaintLevel`。
- **`auth_ctx_digest` 规范化**：授权上下文摘要 **MUST** 使用 `RFC 8785` JCS 规范化序列化后计算 `HMAC-SHA256`，严禁使用非规范化 JSON 或非密码学哈希（禁用 `xxhash-rust`）。
- **配置 fail-closed 校验**：任何缺失、越界、未知枚举、`allow_external_egress` 未放行但指向外部 URL、或将 I-12 安全前哨误绑至非本地后端的配置，启动/热加载阶段立即返回 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`（映射 `INVARIANT_FATAL`）并拒绝服务。

#### 5.2 `ADR-TEC-009` 5 类封闭错误映射

所有内部及后端异常必须归一化至 `ADR-TEC-009` 定义的 5 类封闭枚举，并附带受控 `GateSubReason` 子原因码：

| `ADR-TEC-009` 封闭错误类 | `GateSubReason` 变体 | 语义与处置策略 |
| :--- | :--- | :--- |
| `AUTHZ_DENIED` | `AuthCtxDigestInvalid`、`CrossScopeBatchRejected`、`ExternalEgressBlocked`、`SecurityPayloadEgressDenied`、`SafetyPathViolation`、`TaintDowngradeRejected` | 授权摘要不匹配、跨作用域混批、外部出口未放行、安全载荷禁止外发、安全路径违例或非法降级污点；立即 fail-closed，不可重试 |
| `VALIDATION_INVALID` | `EmptyScopeId`、`SchemaInvalid`、`CandidateLimitExceeded`、`WirePayloadMalformed`、`CacheKeyIncomplete` | 参数/响应结构违例或缓存键维度不完整；不可重试 |
| `CONFLICT_RETRYABLE` | `EpochStale`、`LeasePreempted`、`CalibrationVersionDrift` | 策略/租约/校准版本瞬态竞争；仅在 `remaining_budget_ms > 0` 时由上层 Application UoW 幂等重试 |
| `DEPENDENCY_UNAVAILABLE` | `BudgetExhausted`、`Cancelled`、`BusyFallback`、`BackendTimeout`、`BackendUnreachable`、`HttpRateLimited`、`ReserveMemoryExhausted` | 超时、取消、CPU 池 `try_send` 队列满、远端 `429` 或预留内存不足；按契约退避或显式降级，安全路径 Fail-Closed |
| `INVARIANT_FATAL` | `ConfigInvalidFailClosed`（`ERR_DG_CONFIG_INVALID_FAIL_CLOSED`）、`CacheModeLockViolated`、`ModelChecksumMismatch`、`DeterminismSortViolation`、`IntegrityFloorBypassAttempt`、`PanicContained` | 配置非法、缓存硬锁违例、模型校验失败、确定性排序断言破坏或不可恢复 panic；阻断启动或立即熔断并写入审计 |

### 6. 单候选独立温度校准、Hard Floor 与 `0.0%` 翻转确定性排序

- **单候选独立校准**：每个候选必须独立打分（禁止将多候选拼入同一竞争式列表 Prompt），并通过单候选独立温度校准公式映射至 `[0.0, 1.0]`：
  - `calibrated_i = sigmoid(clamp((raw_i - z0) / T_eff, -20.0, 20.0))`
  - 其中 `z0` 与 `T_eff`（`T_eff > 0`）按模型与任务域版本化配置，`[TO_VALIDATE]` 需经 Shadow 标定集校准冻结。
- **0.0% 选项顺序翻转**：由于每个候选独立评估并校准，改变输入候选切片顺序不得影响任意单候选的 `calibrated_i`；最终输出必须按全序键确定性排序：
  - `(quantized_score_desc, doc_id_asc, chunk_id_asc)`
  - `quantized_score` 由 `calibrated_i` 按固定量化步长（默认 `1e-6 [TO_VALIDATE]`）转为整数键，彻底消除浮点并列不确定性。
- **Hard Floor 语义保护**：命中以下任意语义标签的候选触发 Hard Floor 保护，不得被低置信门控静默淘汰或硬截断，须透传至上层复核或保守保留：
  - `long_policy`（长政策/合规条款）；
  - `multi_hop`（多跳推理依赖）；
  - `temporal_numeric`（时间窗口/数值阈值）；
  - `ambiguous`（高歧义/边界表述）；
  - `negation_conflict`（否定/双重否定/伪否定/转折冲突）。
- **`L2` 置信度上限**：当 `degrade_level == DegradeLevel::L2UncertainCapped` 时，输出校准置信度必须被硬钳制在 `L2` 上限阈值 `[TO_VALIDATE]` 以下，禁止冒充高置信规范结论；`DegradeLevel` 变迁严禁放宽 `SafetyPathMode` 或降级 `TaintLevel`（`T0..T4`）。

### 7. `SSOT-5 #4246` 16 元组缓存硬锁（v1 默认禁用）

- v1 版本强制锁定 `AIMBA_DECISION_CACHE_MODE="disabled"`；传入任何非 `"disabled"` 值启动即返回 `INVARIANT_FATAL / CacheModeLockViolated`。
- 后续版本若申请开启决策缓存，必须完整覆盖 `SSOT-5 #4246` 16 元组键空间（含 `scope_id`、`tenant_id`、`policy_version`、`auth_ctx_digest`、`(taint_level, degrade_level)` 复合完整性与降级维度、`backend_kind`、`model_id`、`model_checksum`、`wire_mode`、`calibration_version`、`z0_t_eff_digest`、`hard_floor_mask`、`query_digest`、`candidate_id`、`candidate_rev`、`vec_channel_status`），并通过独立评审与失活证明。
- **安全路径永久禁缓存**：`safety_path_mode == SafetyPathMode::SecurityFailClosed` 与 I-12 安全前哨路径永久禁止任何结果缓存，不受 `AIMBA_DECISION_CACHE_MODE` 变更影响。

### 8. 并发、背压、取消步长与 `SR18-05` 安全预留

- **执行模式与零异步阻塞**：支持 `inline`（仅限极小同步测试/轻量调用）与有界 CPU 工作池模式；严禁在 Tokio async worker 线程上直接执行阻塞式 ONNX 推理。工作池采用非阻塞 `try_send`，队列已满时立即返回 `DEPENDENCY_UNAVAILABLE / BusyFallback`。
- **16 候选取消/截止步长**：批处理循环每评估 `cancel_check_stride` 个候选（默认 `16 [TO_VALIDATE]`）检查一次 `cancel_token` 与 `remaining_budget_ms`；一旦触发取消或预算耗尽，立即中止后续评估并释放资源。
- **`SR18-05` 安全预留内存**：通过全仓唯一规范环境变量 `AIMBA_DG_SECURITY_GATE_RESERVED_MB`（映射内部字段 `security_gate_reserved_mb`，建议梯度 `16/32/64 MB [TO_VALIDATE]`）为 I-12 安全前哨保留独立内存配额；`DegradeLevel::L3SecurityOnly` 压力下优先卸载非安全建议路径（如域 4b），确保常规检索精筛或 Compiler 预分类背压不得挤占或饥饿安全门控。

### 9. 环境变量配置表

| 环境变量 | 默认值 | 允许取值 / 说明 |
| :--- | :--- | :--- |
| `AIMBA_DG_BACKEND_KIND` | `local_onnx` | `local_onnx` \| `http_systemone`；非法值触发 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` |
| `AIMBA_DG_LOCAL_ONNX_MODEL_PATH` | 空（启用 `local_onnx` 时必填） | 本地 INT8 ONNX 模型路径，须通过 SHA-256 校验 |
| `AIMBA_DG_HTTP_BASE_URL` | 空 | `HttpSystemOneBackend` **服务根地址（不含尾部 `/v1`）**；启动校验连续剥离尾部 `/`（`trim_end_matches('/')`），若以 `/v1` 结尾则拒绝并触发 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`；请求路径按 `wire_mode` 固定拼接 `{base}/v1/systemone` 或 `{base}/v1/chat/completions` |
| `AIMBA_DG_HTTP_MODEL` | 空 | 远端或本地 HTTP 模型标识符 |
| `AIMBA_DG_HTTP_WIRE_MODE` | `systemone` | `systemone`（`/v1/systemone`）\| `chat_json`（`/v1/chat/completions` JSON 透传） |
| `AIMBA_DG_HTTP_API_KEY_SECRET_REF` | 空 | 可选 `SecretRef`（仅放行 `env://` 前缀白名单或 `file://` 绝对路径/`0600`/禁 symlink 穿越）；拒绝明文密钥与无前缀裸 env 键名，日志强制脱敏 |
| `AIMBA_DG_HTTP_CUSTOM_HEADERS_JSON` | `{}` | 可选自定义 HTTP 请求头 JSON 对象（敏感头强制脱敏） |
| `AIMBA_DG_HTTP_ALLOW_EXTERNAL_EGRESS` | `false` | 仅当设为 `true` 时允许 `HttpSystemOneBackend` 访问非 loopback/内网 URL |
| `AIMBA_DECISION_CACHE_MODE` | `disabled` | v1 硬锁为 `disabled`；安全路径永久禁缓存 |
| `AIMBA_DG_EXEC_MODE` | `cpu_pool` | `inline` \| `cpu_pool` |
| `AIMBA_DG_CPU_POOL_WORKERS` | `2 [TO_VALIDATE]` | 有界 CPU 推理工作线程数 |
| `AIMBA_DG_CPU_POOL_QUEUE_CAP` | `64 [TO_VALIDATE]` | `try_send` 有界队列容量，满队列返回 `BusyFallback` |
| `AIMBA_DG_CANCEL_CHECK_STRIDE` | `16 [TO_VALIDATE]` | 批处理取消与预算检查步长（候选数） |
| `AIMBA_DG_MAX_CANDIDATES` | `128 [TO_VALIDATE]` | 单请求最大候选数上限 |
| `AIMBA_DG_DEFAULT_BUDGET_MS` | `250 [TO_VALIDATE]` | 单次门控默认硬超时预算（毫秒） |
| `AIMBA_DG_CALIB_Z0` | `0.0 [TO_VALIDATE]` | 温度校准偏移参数 `z0` |
| `AIMBA_DG_CALIB_T_EFF` | `1.0 [TO_VALIDATE]` | 温度校准有效温度 `T_eff`（必须 `> 0`） |
| `AIMBA_DG_L2_CONF_CAP` | `0.75 [TO_VALIDATE]` | `DegradeLevel::L2UncertainCapped` 降级态置信度上限 |
| `AIMBA_DG_SECURITY_GATE_RESERVED_MB` | `32 [TO_VALIDATE]` | `SR18-05` `L3` 安全前哨预留内存（`16/32/64 MB [TO_VALIDATE]`）；全仓跨域唯一规范变量名（禁各域另设别名，缺失或非法触发 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`） |

### 10. 验收门禁（Acceptance Gates）

| 门禁编号 | 验证范围与硬判据 |
| :--- | :--- |
| `GATE-DG-01` | **契约与供应链门禁（`LocalOnnxBackend` 分 M1/M2 验收）**：`cargo deny check` 与 `cargo tree -p aimba-decision-gate -e features` 零命中禁用清单；默认 feature 构建零 `ureq`/HTTP 栈，可选 `http-systemone` feature 复用成熟轻量同步 HTTP 库（禁手写裸 TCP HTTP/1.1 状态机）；`DecisionBackend` 严格仅含 `LocalOnnxBackend` 与 `HttpSystemOneBackend` 2 个具体实现；无第 8 六边形端口、未修改 `ModelProvider`（`I-03`）。**M1** 仅验收薄契约壳；**M2** 须加载真实 INT8 `.onnx` + SHA-256 并落盘实测 P50/P99 与 RSS 后方可摘除 `stub / unverified` 标记。 |
| `GATE-DG-02` | **正确性、确定性与隔离门禁**：`ADR-TEC-009` 5 类封闭错误全覆盖；跨作用域混批 100% 返回 `AUTHZ_DENIED / CrossScopeBatchRejected`；配置非法 100% 返回 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`；外部 URL 未开启 `allow_external_egress` 100% 拒绝且密钥日志零泄漏；`0.0%` 选项顺序翻转与全序排序 `(quantized_score_desc, doc_id_asc, chunk_id_asc)` 断言通过；Hard Floor 与 `L2` 置信度上限生效。 |
| `GATE-DG-09` | **并发、背压、降级与缓存硬锁门禁（全仓唯一规范定义）**：Tokio async worker 零阻塞；队列满时 100% 返回 `BusyFallback`；每 16 候选取消/超时步长生效；在途撤权/Forget 放行 `= 0%`；`L2 <= 5s` 释放神经模型；`SR18-05` `L3` 压力下优先卸载非安全建议路径（如域 4b）且 `AIMBA_DG_SECURITY_GATE_RESERVED_MB` 零挤占；`AIMBA_DECISION_CACHE_MODE` 在 v1 锁定 `disabled` 且 `SafetyPathMode::SecurityFailClosed` 路径永久不命中缓存。 |

## Considered Options

- **否决**：移植 `zev-rs` v0.3.11 词法/正则/伪 SIMD 打分内核（源码证伪 `0` SIMD 与非无锁 `RwLock<HashMap>`，中文否定上限低且英文准确率不足）。
- **否决**：为每个 HTTP 服务商或本地引擎各建一个 `DecisionBackend` 实现（违反极简收敛原则，导致配置与错误映射碎片化）。
- **否决**：将 I-12 安全前哨与通用决策模型合并，或允许其静默回退至外部 HTTP 后端（伪造政策前缀对抗下召回率雪崩及安全载荷泄漏风险）。
- **否决**：在 v1 提前启用决策缓存（`SSOT-5 #4246` 16 元组失活证明尚未完成）。

## Consequences

- `aimba-decision-gate` 保持为紧凑、可审计、零网络默认的纯 Rust 薄契约壳，同时通过单一 `HttpSystemOneBackend` 保留本地 AMD GPU 升档、`9router` Shadow 标定与第三方端点演进能力。
- 后续子工单 `#4876`（域 2 精筛/极性守卫）、`#4877`（域 3 Tier 0 预分类）与 `#4879`（域 4 I-12 安全前哨）均复用本契约壳并遵循各自独立的模型与隔离边界。

## Residual Blind Spots

- `~500–800 LOC`、`T_eff`、`z0`、`L2` 置信上限、`16/32/64 MB` 预留内存、工作池并发数与队列容量均为 `[TO_VALIDATE]` 初始基线，须在真实 12100KF/13600KF CPU 与 Shadow 标定集上完成实测冻结。
- `HttpSystemOneBackend` 的 `chat_json` 透传模式依赖上游模型严格输出 JSON 结构；上游异常格式必须触发 `WirePayloadMalformed` fail-closed，而不同网关的流控头与 `429` 重试语义仍需在 `#4876`/`#4877` 联调阶段验证。
- `mDeBERTa-v3-base-mnli-xnli` 与 `bge-reranker-v2-m3` 在领域极短文本、代码混合语料与长法规条文下的实际尾延迟分布 `[TO_VALIDATE]`，须结合 `GATE-DG-09` 压测补齐。
- `vm-43-ubuntu` 实时基线（`2026-12-28` 实测）：4 vCPU `AMD EPYC 7K62`（仅 `AVX2`，无 `AVX-512`/`VNNI`），`3.6 GiB RAM`（可用 `~1.1 GiB`）、无 GPU；双模型 INT8 常驻存在紧内存风险，**S1/S2** 须优先在该档节点实测验证（若超限则仅常驻 `prompt-injection-guard-small`，`mDeBERTa` 按需懒加载或切至 `HttpSystemOneBackend`）。
