---
document_metadata:
  domain: "agent-integration"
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
        - "Issue #3629 (PG6-02)：Phase-1 只读操作白名单、C->H 身份映射与 MCP 2026-07-28 协商契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3629（PG6-02）的规范契约中文镜像；运行时验证与性能基准仍为 OPEN/Unverified（[TO_VALIDATE]）。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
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
    canonical_scope: "Phase-1 只读白名单（CH-OP-001..006）、C->H 不可混用身份映射及锚定 BMCP 1.2.17 的 MCP 2026-07-28/2025-11-25 协商契约"
    canonical_scope_id: "agent-integration/c-h-operation-registry-crosswalk-mcp-binding"
    canonical_scope_keywords:
      - "phase1-readonly-allowlist"
      - "c-h-identity-crosswalk"
      - "mcp-2026-07-28"
      - "pg6-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md"
    en: "docs/en/07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md"
    zh-CN: null
  steward: "Architecture Governance"
---
# Phase-1 只读操作白名单、`C -> H` 身份映射与 MCP `2026-07-28` 协商契约（`PG6-02`）
- 源规范：[根级完整规范文档](../../../07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md)；源文件版本：a63d2aa3e3b99c26088c98606f1d12b456aac3e5；英文对应：[Phase-1 Read-Only Operation Allowlist, C -> H Identity Crosswalk, and MCP 2026-07-28 Negotiation Contract](../../en/07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md)；状态：`Under-Review` / `Unverified`（面向 Issue `#3629` / `PG6-02` 的 Stage-1 纯架构规范契约；运行时一致性为 `[TO_VALIDATE]`）。
## 1. 目标、权威边界与非重叠委托
本中文镜像与 Issue `#3629`（`PG6-02`）根级规范保持 1:1 对齐，主责为 **Owner C**（Agent 集成），联合会签为 **Owner A、E、F、G、H、I**。本规范通过延后至 Stage-2 的最小反链补齐 `agent-integration-guide.md`（L60/L79/L99/L110/L142-144）、`agent-integration-overview.md`（L62/L184-185/L281/L286-287）及 `agent-integration-architecture-completion.md`（L327-338，`RT-05`/`RT-06`/`RT-07`/`RT-16`）中的规范缺口。
- **非重叠边界**：规范 6 元组 `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`（`#3324` / `#4244` SSOT）委托 `PG4-02`；OTel 遥测与配额委托 `PG4-04`；MCP TLS/stdio 传输安全与密钥信任根委托 `PG5-01`。；**关联不变量**：严格绑定 `I-06`、`I-10`、`I-12`、`I-13`、`I-16`、`I-22`（不作未实测性能宣称，未来基准须基于声明硬件、数据与工作负载可复现测量）、`I-23`、`I-24`，严禁引入超出 `I-01..I-24` 的新不变量或触碰 `crates/**`。
## 2. `Phase1ReadOnlyOperationRegistryAndMcpBindingV1`
在 `C -> H` 边界实施 fail-closed 白名单，仅允许以下 6 个 Phase-1 只读操作；任何未登记操作必须以 `ERR_CH_MAP_UNREGISTERED_OPERATION`（`-32011`）硬拒绝：
| 操作 ID | MCP 工具/资源面 | RFC 8785 JCS 签名档 | 语义与权威委托 |
| --- | --- | --- | --- |
| `CH-OP-001` | `aimba_protocol_probe` | `JCS_NEGOTIATION_V1` | 能力与协议版本探测（由 H 拥有协商语义），无状态变更。 |
| `CH-OP-002` | `aimba_memory_recall` | `JCS_RO_QUERY_V1` | 经由 F 拥有查询 API 与 I/D 鉴权的只读召回（严禁虚构 BMCP Search 家族）。 |
| `CH-OP-003` | `aimba://context/v1/{session_scope}/{snapshot_id}` | `JCS_RO_RESOURCE_V1` | 只读访问 G 拥有的不可变 `ContextVersion` 快照，绑定已校验 `session_scope`。 |
| `CH-OP-004` | `aimba://memory/v1/{namespace}/{memory_id}` | `JCS_RO_RESOURCE_V1` | 只读访问 D 拥有的记忆实体，返回载荷始终视为不可信数据（`I-12`）。 |
| `CH-OP-005` | `aimba_memory_explain_read` | `JCS_RO_QUERY_V1` | 只读血缘与解释查询，无写入或缓存变更副作用。 |
| `CH-OP-006` | `aimba://audit/v1/receipts/{correlation_id}` | `JCS_RO_RESOURCE_V1` | 受调用主体作用域约束的只读回执查询；回执可见不等同于 `Applied`（`I-06`、`I-10`）。 |
- `trust_mcp_readonly_hint_as_authz: false`：MCP `readOnlyHint` 仅为提示性元数据，严禁作为授权凭证。；`forbidden_phase2_write_patterns`：`["bmcp.memory.write.*", "bmcp.memory.mutate.*", "bmcp.governance.forget.*", "bmcp.compiler.commit.*"]`，命中即以 `ERR_CH_MAP_PHASE1_WRITE_FORBIDDEN`（`-32010`）硬拒绝（即便携带 `readOnlyHint: true`）。；**RFC 8785 JCS 签名档定义**：`JCS_NEGOTIATION_V1`（`op_id`、`mcp_profile`、`bmcp_artifact_version`、`principal_id`、`correlation_id`、`message_id`、`issued_at_utc`、`nonce`）、`JCS_RO_QUERY_V1`（加 `tool_name`、`scope`、`params_sha256`）与 `JCS_RO_RESOURCE_V1`（加 `resource_uri`、`scope`）采用 `Ed25519`（64B 原始签名）或 `ECDSA-P256-SHA256`（IEEE P1363 64B `r||s`）封装于独立 `jcs_sig_v1`（`{profile, alg, kid, signature_b64u}`，无填充 `base64url`；缺失可选字段省略而非序列化为 `null`，必填字段禁 `null`），`kid` 绑定 `principal_id`/`env_principal_id`（Owner I/`PG5-01`）并实施一次性 `nonce` 与受限时钟偏移防重放；违规触发 `-32016`。
## 3. `AgentToBmcpIdentityCrosswalkContractV1`
- `AgentRequestId <-> correlation_id`：用于跨调用逻辑关联。；`AgentAttemptId` 与 `message_id` 为本地 `1:0..N` 诊断关联（与 `PG2-01` §3.1 对齐：单个 `AgentAttemptId` 在传输重发或对账探测中可关联 `0..N` 条物理 `message_id`，非强制 1:1 线缆映射），**严禁**充当 `idempotency_key` 或传输层重试计数（违规触发 `-32012` `ERR_CH_MAP_ATTEMPT_ID_MISUSE`，`I-16`）。；强制满足 `causation_id == sent.message_id` 以支持 `RT-06` 因果链审计（违规触发 `-32014` `ERR_CH_MAP_IDENTITY_CONFLATION`）。；`forbid_c_fabricate_core_request_id: true`：Owner C 严禁伪造或覆写核心 `request_id`（违规触发 `-32013` `ERR_CH_MAP_CORE_REQUEST_ID_FABRICATED`）。；W3C `traceparent` / `baggage` 仅作只读遥测投影，严禁作为安全/鉴权或幂等键输入（违规触发 `-32014`）。；未获显式 Adapter ACK 即宣称 `Applied` 触发 `-32015`（`ERR_CH_MAP_ACK_FIDELITY_VIOLATION`，`I-06`/`I-10`）；作用域缺失或跨租户歧义触发 `-32018`（`ERR_CH_MAP_SCOPE_AMBIGUITY`，`I-13`）。
## 4. `ProtocolVersionNegotiationAndEnvIngressContractV1`
- `min_supported_bmcp_version: "1.2.17"`（与 `C-DEC-008` 及 `PG6-01` 对齐的 Phase-1 DECIDED BMCP 构件版本基线，独立于 MCP 线协议版本，不改变 `08-bmcp-protocol/protocol-index.md` 声明）。；同时支持 MCP `2026-07-28`（无状态 `params._meta["io.modelcontextprotocol/protocolVersion"]` 且与 `MCP-Protocol-Version` HTTP 头一致、线协议 `-32022` `UnsupportedProtocolVersionError`）与 MCP `2025-11-25`（`initialize` 握手返回服务端支持版本或线协议 `-32602` Invalid Params，不在 `2025-11-25` 线协议返回 `-32022`）。；`silent_downgrade_allowed: false`（`RT-16`）：BMCP `< "1.2.17"` 或企图静默降级须在 C→H 内部适配器边界显式失败（`-32022` / `-32023`，其中 `-32023` 严格为 C→H 内部错误码，非 MCP 规范保留线码）。；`environment_adapter_ingress_mode` 默认 `RELAY_VIA_AGENT_ADAPTER`；仅在同时满足 4 项前提时允许 `DIRECT_ATTESTED_READ_ONLY`：（1）独立 `env_principal_id` 鉴权，（2）Phase-1 只读白名单校验，（3）独立 RFC 8785 JCS 签名凭据，（4）单路径防重投递门禁（与 `RELAY` 互斥）。缺失前提或双路径重复投递立即以 `-32017`（`ERR_CH_MAP_ENV_INGRESS_UNATTESTED`）阻断。
## 5. 应用定义的 JSON-RPC 2.0 错误码映射
JSON-RPC 2.0 将 `-32000..-32099` 定义为实现自定义的 server-error 范围；MCP `2026-07-28` 在北向 MCP 线协议中额外保留 `-32020..-32099`（其中 `-32022` 为 `UnsupportedProtocolVersionError`）。下表明确 11 项映射及层级边界：
| 错误码 | JSON-RPC 码 | 层级 / 线协议范围 | 可重试 | 规范触发条件 | 绑定不变量 / RT |
| --- | --- | --- | --- | --- | --- |
| `ERR_CH_MAP_PHASE1_WRITE_FORBIDDEN` | `-32010` | C→H 应用错误 | 否 | 命中 `forbidden_phase2_write_patterns`（即便含 `readOnlyHint: true`）。 | `I-13` |
| `ERR_CH_MAP_UNREGISTERED_OPERATION` | `-32011` | C→H 应用错误 | 否 | 操作不在 `CH-OP-001`..`CH-OP-006` 白名单内。 | `I-13`, `RT-17` |
| `ERR_CH_MAP_ATTEMPT_ID_MISUSE` | `-32012` | C→H 应用错误 | 否 | `AgentAttemptId` 被用作 `idempotency_key` 或传输重试计数。 | `I-16` |
| `ERR_CH_MAP_CORE_REQUEST_ID_FABRICATED` | `-32013` | C→H 应用错误 | 否 | Owner C 伪造或覆写核心 `request_id`。 | `I-16`, `RT-05` |
| `ERR_CH_MAP_IDENTITY_CONFLATION` | `-32014` | C→H 应用错误 | 否 | 破坏 `causation_id == sent.message_id`、混用身份或将 `traceparent`/`baggage` 用于鉴权/幂等。 | `I-13`, `I-16`, `RT-06` |
| `ERR_CH_MAP_ACK_FIDELITY_VIOLATION` | `-32015` | C→H 应用错误 | 否 | 未获显式 Adapter ACK 即宣称 `Applied`。 | `I-06`, `I-10`, `RT-20` |
| `ERR_CH_MAP_JCS_SIGNATURE_INVALID` | `-32016` | C→H 应用错误 | 否 | RFC 8785 JCS 签名档不匹配、验签失败或重放违规。 | `I-12`, `I-13` |
| `ERR_CH_MAP_ENV_INGRESS_UNATTESTED` | `-32017` | C→H 应用错误 | 否 | 直连入口缺失 4 项前提或同时触发 `RELAY`+`DIRECT` 双路径投递。 | `I-13`, `I-16` |
| `ERR_CH_MAP_SCOPE_AMBIGUITY` | `-32018` | C→H 应用错误 | 否 | `session_scope` / `namespace` 缺失、歧义或跨租户越界。 | `I-13`, `RT-18` |
| `ERR_CH_MAP_UNSUPPORTED_PROTOCOL_VERSION` | `-32022` | MCP `2026-07-28` 线协议 & C→H 内部 BMCP `< 1.2.17` | 否 | 不支持的 MCP `2026-07-28` 版本或 BMCP `< "1.2.17"`（MCP `2025-11-25` 线协议采用 `initialize` / `-32602`）。 | `I-13`, `RT-16` |
| `ERR_CH_MAP_DOWNGRADE_FORBIDDEN` | `-32023` | C→H 内部适配器错误（非 MCP 线码） | 否 | 企图跨 MCP 或 BMCP 版本静默降级（`RT-16`）。 | `I-13`, `RT-16` |
## 6. 可证伪验收门禁（`GATE-PG6-02-01`..`06`）
- **`GATE-PG6-02-01` `[TO_VALIDATE]`**：提交未登记操作或 `bmcp.memory.write.*` / `bmcp.governance.forget.*`（即便携带 `readOnlyHint: true`），必须分别以 `-32011` / `-32010` 拒绝。；**`GATE-PG6-02-02` `[TO_VALIDATE]`**：注入 `AgentAttemptId == idempotency_key`、伪造核心 `request_id` 或破坏 `causation_id == sent.message_id`，必须触发 `-32012` / `-32013` / `-32014`。；**`GATE-PG6-02-03` `[TO_VALIDATE]`**：注入低于 `"1.2.17"` 的 BMCP 版本或不兼容 MCP 版本，必须显式失败（C→H 内部与 MCP `2026-07-28` 返回 `-32022`/`-32023`；MCP `2025-11-25` 走 `initialize` 协商/`-32602`），严禁静默降级（`RT-16`）。；**`GATE-PG6-02-04` `[TO_VALIDATE]`**：缺少独立 `env_principal_id` 或同时触发 `RELAY` 与 `DIRECT` 双路径投递时，必须以 `-32017` 阻断。；**`GATE-PG6-02-05` `[TO_VALIDATE]`**：JCS 签名档不匹配或未获显式 Adapter ACK 即宣称 `Applied`，必须触发 `-32016` / `-32015`（`I-10`）。；**`GATE-PG6-02-06`**：自动化 CI 校验 `docs/en/` 与 `docs/zh-CN/` 镜像版本指针一致（`I-23`/`I-24`），且 `min_supported_bmcp_version` 与 `PG6-01` / `C-DEC-008` 严格同为 `"1.2.17"`。
## 7. 一手外部标准参考
- [MCP Specification 2026-07-28 — Versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)；[MCP Specification 2025-11-25 — Lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)；[A2A Protocol Specification (Latest)](https://a2a-protocol.org/latest/specification/)；[JSON-RPC 2.0 Specification](https://www.jsonrpc.org/specification)；[W3C Trace Context Level 2](https://www.w3.org/TR/trace-context-2/)；[RFC 8785 — JSON Canonicalization Scheme (JCS)](https://datatracker.ietf.org/doc/html/rfc8785)；[gRPC Status Codes](https://grpc.io/docs/guides/status-codes/)
