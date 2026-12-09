---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3122"
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3104"
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3100"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "BMCP 协议基线、兼容 Bundle Manifest 与跨层收敛契约中文镜像（#3122、#3104、#3100）。"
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
    source: "08-bmcp-protocol/protocol-baseline-bundle-manifest-and-cross-layer-contract.md"
    en: "docs/en/08-bmcp-protocol/protocol-baseline-bundle-manifest-and-cross-layer-contract.md"
    zh-CN: null
---

# BMCP 协议基线、兼容 Bundle Manifest 与跨层收敛契约

- 源规范：[规范性原文](../../../08-bmcp-protocol/protocol-baseline-bundle-manifest-and-cross-layer-contract.md)
- 源版本：defe85172ef9e95e6fb525b3d023ea0a6f6c3924
- 英文镜像：[BMCP Protocol Baseline, Compatibility Bundle Manifest, and Cross-Layer Convergence Contract](../../en/08-bmcp-protocol/protocol-baseline-bundle-manifest-and-cross-layer-contract.md)

**权威与范围：** 本文件为 `08-bmcp-protocol/` 下的纯架构规范性契约，收敛闭环 Issue `#3122`（L48 门禁下的 6×6 版本生命周期对齐与 `bmcp://` SSOT）、`#3104`（CF-009 协议基线锚定、CF-012 C/H/Storage 统一兼容 Bundle Manifest、CF-011 跨 Owner `AppliedAttestation` 闭环）及 `#3100`（`AppliedAttestation` 1:1 分片复杂度降解、E/G/C/H 四层幂等元组收敛、MCP `2026-07-28` 认证与 `-32020 HeaderMismatch` 判定序）。关联伞单：`#1873`。

## 1. 协议基线锚点与 Phase 1 非声明边界（CF-009、`#3122`、`#3104`）

1. **唯一 Phase 1 基线锚点：** 依据 `08-bmcp-protocol/version-release-policy.yaml` 记录的 `OWNER_RULING_20261202#16`，Phase 1 唯一 `DECIDED` BMCP 协议基线产物为 `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`（`$id`：`https://schemas.aimemorybrainarchitecture.invalid/bmcp.coc-jf10-unified/1.2.17`，线协议 `schema_version`：`1.3.0`，精确文件 SHA-256：`61f5f659f98e6e77d8a3335fb57104e0668f1aec9e19d378b0e12171bf018381`）。`Canonical Current` 仍保持 `NOT_DECLARED`。实现 MUST NOT 将 `Phase 1 Baseline` 提升为未声明的 `Canonical Current` 槽位。
2. **L48 硬门禁保留：** 本契约严格遵守 `08-bmcp-protocol/version-lifecycle-state-machine.md` 的 L48 硬门禁：治理流程 MUST NOT 向 `08-bmcp-protocol/version-release-policy.yaml` 添加未知键，MUST NOT 将六态生命周期标签注入 `allowed_artifact_statuses`（`CANDIDATE`、`DECIDED`、`SUPERSEDED`、`ARCHIVED`），且在本纯架构基线中 MUST NOT 修改 `08-bmcp-protocol/scripts/check_version_release_policy.py`。
3. **`bmcp://` 与 MCP 传输 SSOT 边界：** `08-bmcp-protocol/` 是逻辑 `bmcp://` URI 语法与 MCP Streamable HTTP 传输边界的唯一规范性 SSOT。二进制线帧封装与 BMCP `1.3.0` 基线后扩展明确延后至 Phase 2，MUST NOT 阻塞 Phase 1 冻结。
4. **诚实的 Phase 1 未实现红线：** `version-release-policy.yaml` 当前明确标注 `cryptographic_verification: NOT_IMPLEMENTED` 与 `runtime_implementation_status: NOT_IMPLEMENTED`。在经独立一致性验证的运行时实现与密码学校验套件落地前，文档与清单 MUST NOT 宣称运行时强制执行或密码学验证已实现。

## 2. 6×6 版本生命周期对齐与 `legacy_compat_grant` 契约（`#3122`）

六个权威 BMCP 生命周期状态为：`Candidate`（`S1`）、`Phase 1 Baseline`（`S2`）、`Canonical Current`（`S3`）、`Deprecated`（`S4`）、`Superseded`（`S5`）与 `Archived`（`S6`）。

### 2.1 完整 6×6 `source_state × target_state` 状态迁移矩阵

每个单元格定义从 `source_state`（行）到 `target_state`（列）的直接治理状态迁移是否允许（`ALLOW`）或禁止（`DENY`）。任何未标记为 `ALLOW` 的迁移 MUST 以 `VERSION_TRANSITION_DENIED` 故障闭环拒绝。

| `source_state \ target_state` | `Candidate` | `Phase 1 Baseline` | `Canonical Current` | `Deprecated` | `Superseded` | `Archived` |
|---|---|---|---|---|---|---|
| `Candidate` | `DENY` | `ALLOW`（双签 O-16 门禁） | `ALLOW`（双签晋升） | `DENY` | `DENY` | `ALLOW`（撤回） |
| `Phase 1 Baseline` | `DENY` | `DENY` | `ALLOW`（显式晋升） | `ALLOW`（日落公告） | `ALLOW`（替代已声明） | `DENY` |
| `Canonical Current` | `DENY` | `DENY` | `DENY` | `ALLOW`（日落公告） | `ALLOW`（后继生效） | `DENY` |
| `Deprecated` | `DENY` | `DENY` | `DENY` | `DENY` | `ALLOW`（替代生效） | `ALLOW`（TTL 到期） |
| `Superseded` | `DENY` | `DENY` | `DENY` | `DENY` | `DENY` | `ALLOW`（留存冻结） |
| `Archived` | `DENY` | `DENY` | `DENY` | `DENY` | `DENY` | `DENY` |

### 2.2 信息性（Informative）6 态到 4 态 YAML 投影表

**仅作信息性说明（Informative only）**（不改动 `version-release-policy.yaml` schema 或校验脚本）：

| 6 态生命周期标签 | YAML `allowed_artifact_statuses` | `version-release-policy.yaml` 槽位消歧字段 |
|---|---|---|
| `Candidate` | `CANDIDATE` | 已注册产物，且未位于 `phase1_baseline_declaration` 或 `canonical_current_declaration` |
| `Phase 1 Baseline` | `DECIDED` | 被 `phase1_baseline_declaration.artifact` 引用 |
| `Canonical Current` | `DECIDED` | 被 `canonical_current_declaration.artifact` 引用（当前为 `NOT_DECLARED`） |
| `Deprecated` | `DECIDED` | 在替代前经生命周期治理公告标记为弃用 |
| `Superseded` | `SUPERSEDED` | 记录于 `supersession_records` |
| `Archived` | `ARCHIVED` | 已退场历史产物；只读审计留存 |

### 2.3 请求处置与 `legacy_compat_grant` 故障闭环规则

1. **非活跃态默认拒绝：** 指向 `Candidate`、`Superseded`、`Archived` 或 `Unknown` 协议版本的请求 MUST 忽略任何附带兼容授权，且 MUST 以 `VERSION_DENIED` 故障闭环拒绝。
2. **活跃态：** 指向 `Phase 1 Baseline` 或 `Canonical Current` 的请求无需兼容授权，直接进入 Bundle 与传输校验。
3. **`Deprecated` 授权契约：** 指向 `Deprecated` 版本的请求 MUST 出示经签名的 `legacy_compat_grant`，并包含全部六个必填字段：
   - `grant_id`：全局唯一不透明授权标识；
   - `target_version`：与所请求弃用产物精确匹配的语义版本号；
   - `scope_ref`：限定授权调用方/租户的规范 `ScopeRef`；
   - `expires_at`：受策略最大 TTL 严格约束的 UTC RFC 3339 时间戳；
   - `revocation_epoch`：相对权威吊销列表校验的单调吊销纪元；
   - `approver_signature_ref`：绑定至活跃已注册信任根的密码学签名引用。
4. **故障闭环校验：** 任何字段缺失、`expires_at` 过期、版本或作用域不匹配或签名校验失败 MUST 以 `GRANT_INVALID` 故障闭环拒绝。任何吊销列表不可达、过期、状态不确定或签名密钥未知 MUST 以 `GRANT_REVOCATION_UNAVAILABLE` 故障闭环拒绝。

## 3. 统一 C / H / Storage 兼容 Bundle Manifest（CF-012、`#3104`）

为消除 C Provider Outcome 规范、H 线协议 Schema 与 Storage 恢复契约之间的漂移，每个跨 Owner 发布或校验边界 MUST 解析同一不可变 `CompatibilityBundleManifest`：

| 字段 | 属主 | 规范性约束 |
|---|---|---|
| `bundle_id` | H / Arch | 兼容 Bundle 的唯一不可变标识 |
| `bundle_version` | H / Arch | 数值 SemVer 元组（`major.minor.patch`）；禁止字典序比较 |
| `c_provider_outcome_profile` | C | 绑定 `SideEffectStatus` 证明规则的精确 C Provider Outcome 规范 ID |
| `h_wire_schema_id` | H | `version-release-policy.yaml` 中精确注册的 `$id` |
| `h_artifact_revision` | H | 精确产物修订号（Phase 1 基线：`1.2.17`）与线协议 `schema_version`（`1.3.0`） |
| `h_artifact_sha256` | H | 对精确 Schema 产物字节计算的小写 64 位十六进制 SHA-256 |
| `storage_recovery_contract_ref` | Storage | 指向 `10-storage-consistency/storage-physical-consistency-contract.md`（AID-2026-098）的精确路径与修订锚点 |
| `effective_lifecycle_state` | H | 第 2 节定义的六态之一；Phase 1 基线绑定 `Phase 1 Baseline` |
| `signature_verification_gate` | I / H | 必须记录信任根校验状态；`NOT_IMPLEMENTED` 在生产晋升时故障闭环拒绝 |

1. **原子绑定：** 消费方在接收任何 C Provider Outcome 或 Storage 恢复交接前，MUST 校验 `h_wire_schema_id`、`h_artifact_revision` 与 `h_artifact_sha256` 与锁定产物字节一致。任何不匹配或缺失字段 MUST 以 `BUNDLE_MANIFEST_INVALID` 故障闭环拒绝。
2. **签名门禁：** 只要 `signature_verification_gate` 为 `NOT_IMPLEMENTED`、未验证、已过期或不确定，生产准入 MUST 以 `BUNDLE_SIGNATURE_UNVERIFIED` 故障闭环拒绝。

## 4. 跨 Owner `AppliedAttestation` 闭环与连续区间索引降解（CF-011、`#3104`、`#3100`）

### 4.1 六属主 `AppliedAttestation` 字段与职责映射

G 侧投递确认（`DeliveryId` / `AttemptId` / `ACK`）仅证明传输投递回执，MUST NOT 与 Adapter 推理边界的 `Applied` 应用证明混为一谈。

| 属主 | 绑定于 `AppliedAttestation` 的权威字段 | 边界与持久化规则 |
|---|---|---|
| **G（`06-memory-context`）** | `context_id`、`context_version_id`、`context_version`（u64 序号）、`snapshot_digest` | 拥有已提交快照身份；仅 `ACK` 永不推进 `Applied` |
| **C（`07-agent-integration`）** | `final_request_digest`、`c_submit_outcome_ref`、`side_effect_status`、`coverage` | 拥有推理请求装配、`CSubmitOutcome` 联结与 `COMPLETE` 谓词 |
| **H（`08-bmcp-protocol`）** | `applied_attestation_id`、`delivery_id`、`attempt_id`、`adapter_capability_epoch`、`algorithm_profile` | 拥有线协议信封、重放账本回执与能力纪元关联 |
| **I（`09-security-governance`）** | `authenticated_principal_ref`、`permission_epoch`、`issuer_ref`、`attestation_signature_ref` | 拥有身份绑定、授权纪元与签名信任链 |
| **D（`03-memory-brain`）** | `forget_fence_currentness_proof_ref`、`forget_fence_currentness_proof_digest`、`forget_fence_namespace_ref`、`forget_fence_generation_high_water` | 拥有 ForgetFence 新鲜度；过期或缺失证明 MUST 故障闭环拒绝 |
| **Storage（`10-storage-consistency`）** | `canonical_commit_sequence`、`durable_receipt_ref`、`recovery_cutoff_ref` | 依据 AID-2026-098 拥有原子持久化提交与崩溃恢复 |

1. **持久化与崩溃恢复线性化：** H 协议回执与重放元数据驻留于 H 持久化账本；业务变更与崩溃恢复驻留于 Storage（`AID-2026-098`）。H 准入回执 MUST NOT 被解释为 Storage 业务提交或 G `Applied` 状态。崩溃后，任何缺少持久化 Storage 恢复锚点或已验证 `CSubmitOutcome` 联结的证明 MUST 保持 `UNKNOWN`，且 MUST NOT 提升为 `COMPLETE`。

### 4.2 连续字节区间 / 块级索引规范（`#3100` 复杂度降解）

为在不改动已冻结 `v1`（`agent-integration/managed-region/v1+sha-256`）的前提下消除 `AE-02-01B/D` 的 $O(N)$ 逐条目物理分片元数据膨胀，本契约定义显式版本化候选规范 `agent-integration/managed-region/v2+range-index`：

1. **单区域信封 + 紧凑偏移表：** 权威请求装配器不再逐条目输出完整物理分片记录，而是输出单个 `RegionSpanManifest`（`region_registry_id: "agent-integration/context-region-registry"`、`region_registry_version: 1`、`region_id: "brain-managed-memory"`、`region_instance_id`、`region_start_byte`、`region_end_byte`、`entry_count`）与单个有序紧凑元组表 `EntryOffsetTable`（`(entry_index, entry_id, entry_start_byte, entry_end_byte)`）。
2. **单调连续性不变量：** `0..entry_count-1` 内的每一行 `i` MUST 满足 `entry_index == i`、`region_start_byte <= entry_start_byte <= entry_end_byte <= region_end_byte <= len(R)`，且对 `i > 0` 满足 `entry_start_byte[i] >= entry_end_byte[i-1]`（单一连续受管区域内的非重叠单调序；受保护区域仍排除在外）。
3. **摘要保持与零静默降级：** 受管区域 SHA-256 摘要 MUST 仍基于精确的 `AE-02-01A` 规范字节帧（`context_id`、`context_version_id`、`context_version`、`region_id`、`entry_count` 及有序条目）计算。校验器 MUST 按字节精确匹配 `algorithm_profile`，对未知、缺失或不匹配的规范 MUST 以 `UNKNOWN_PROFILE` 故障闭环拒绝；禁止在 `v1` 与 `v2+range-index` 间静默回退。

## 5. 四层 `E / G / C / H` 幂等命名空间元组映射（`#3100`）

为消除 `04`、`06`、`07`、`08` 四层幂等元组分裂，每次跨层透传 MUST 无损保持以下规范维度映射：

| 规范维度 | E 层（`04`，7 元组） | G 层（`06`，4 元组） | C/G 投递层（`07`，5 元组） | H 层（`08`，6 元组） |
|---|---|---|---|---|
| 协议域 | 隐式（`compiler`） | 隐式（`context-mvcc`） | 隐式（`delivery`） | `protocol_domain` |
| 权威 / 签发者 | `issuer_ref` + `producer_identity_ref` | 已认证调用权威 | `authority` | `authority_ref` |
| 调用主体 | `authenticated_principal_ref` | `principal` | 绑定请求认证属性 | 绑定请求认证属性 |
| 隔离域 / 作用域 | `security_domain_ref` + `validated_scope_binding` | `context_id`（作用域授权下） | `tenant/scope` | `tenant_or_scope_ref` |
| 操作类型区分符 | `operation_family` | `operation_family` | `operation_kind` | `operation_kind` |
| 键编码规范 | 版本化规范配置 | 版本化规范配置 | `key_profile` | `key_profile` |
| 调用方不透明键 | `caller_idempotency_key` | `caller_key` | `key` | `idempotency_key` |

1. **防碰撞编码：** 所有元组维度 MUST 采用无歧义、版本化、长度前缀帧编码；禁止原始分隔符拼接。
2. **排除易变属性：** `attempt_id`、`correlation_id`、可变 `session_id` 与重试时间戳 MUST NOT 注入任何层的幂等唯一性元组。
3. **确定性处置：** 规范元组相同且规范语义请求摘要相同 MUST 返回 `DUPLICATE`（原回执，零重复副作用）。规范元组相同但规范语义请求摘要不同 MUST 以 `IDEMPOTENCY_CONFLICT` 故障闭环拒绝，并保留双方声明证据。

## 6. MCP `2026-07-28` 传输认证与 `-32020 HeaderMismatch` 严格判定序（`#3100`）

为防止未认证调用者通过错误层级差异（`Unauthenticated` 与 `-32020 HeaderMismatch`）探测受保护工具或资源名称，所有 MCP `2026-07-28` Streamable HTTP `POST` 处理程序 MUST 按以下严格故障闭环顺序执行校验：

1. **阶段 1 — 传输认证边界：** 在检查任何 JSON-RPC 参数或 `Mcp-Name` 之前，仅依据受信任传输安全上下文建立已认证 `principal` 与 `tenant`。任何未认证请求 MUST 立即以 `UNAUTHENTICATED`（`isError: true` / 传输认证拒绝）故障闭环拒绝，且 MUST NOT 返回 `-32020 HeaderMismatch` 或 `NOT_FOUND`。
2. **阶段 2 — HTTP 帧与内容协商：** 校验 `Content-Type: application/json` 及同时包含 `application/json` 与 `text/event-stream` 的 `Accept`。
3. **阶段 3 — JSON-RPC 信封解析：** 解析 JSON-RPC 对象并区分 Request Object 与 Notification Object。Notification Object MUST NOT 以 `-32020 HeaderMismatch` 拒绝。
4. **阶段 4 — MCP `2026-07-28` 请求头/请求体一致性（`-32020 HeaderMismatch`）：** 仅对已认证 Request Object，先解码 Base64 sentinel 再将 `MCP-Protocol-Version`、`Mcp-Method` 及适用 `Mcp-Name` 与请求体对应字段逐一核对。任何缺失、格式错误或不匹配的必需请求头 MUST 返回 HTTP `400 Bad Request` 及 JSON-RPC `-32020 HeaderMismatch`。
5. **阶段 5 — 授权与方法分派：** 对已认证 `principal` 执行作用域/资源授权校验，再分派至 `MemoryReadPort` 或目标工具。

## 7. 可证伪故障闭环负向测试向量

| 向量 ID | 触发场景 | 必需故障闭环结果 |
|---|---|---|
| `V-BMCP-01` | 请求指向 `Candidate`、`Superseded`、`Archived` 或 `Unknown` 版本（无论是否附带授权） | 以 `VERSION_DENIED` 拒绝 |
| `V-BMCP-02` | 直接执行 `Archived -> Candidate` 或 `Superseded -> Canonical Current` 迁移 | 以 `VERSION_TRANSITION_DENIED` 拒绝 |
| `V-BMCP-03` | `Deprecated` 版本请求携带过期 `expires_at` 或不匹配 `scope_ref` | 以 `GRANT_INVALID` 拒绝 |
| `V-BMCP-04` | `Deprecated` 版本请求执行时吊销列表不可达或已过期 | 以 `GRANT_REVOCATION_UNAVAILABLE` 拒绝 |
| `V-BMCP-05` | `CompatibilityBundleManifest` 中 `h_artifact_sha256` 与产物字节不匹配 | 以 `BUNDLE_MANIFEST_INVALID` 拒绝 |
| `V-BMCP-06` | `signature_verification_gate` 仍为 `NOT_IMPLEMENTED` 时发起生产 Bundle 晋升 | 以 `BUNDLE_SIGNATURE_UNVERIFIED` 拒绝 |
| `V-BMCP-07` | `AppliedAttestation` 使用 `v2+range-index` 且出现重叠区间 `entry_start_byte < prev_end` | 判定 `INCOMPLETE`（禁止 Full Applied） |
| `V-BMCP-08` | `AppliedAttestation` 缺失或携带未识别 `algorithm_profile` | 以 `UNKNOWN_PROFILE` 拒绝 |
| `V-BMCP-09` | 跨层重放使用相同幂等元组但篡改语义载荷摘要 | 以 `IDEMPOTENCY_CONFLICT` 拒绝 |
| `V-BMCP-10` | 未认证 MCP `2026-07-28` `tools/call` 携带不匹配的 `Mcp-Name` 请求头 | 阶段 1 直接以 `UNAUTHENTICATED` 拒绝（永不返回 `-32020`） |
