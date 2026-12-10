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
- 源版本：0ca0bb06854dfcf756292745e18bd590faf1a294
- 英文镜像：[BMCP Protocol Baseline, Compatibility Bundle Manifest, and Cross-Layer Convergence Contract](../../en/08-bmcp-protocol/protocol-baseline-bundle-manifest-and-cross-layer-contract.md)

**权威与范围：** 本文件为 `08-bmcp-protocol/` 下的纯架构规范性契约，收敛闭环 Issue `#3122`（L48 门禁对齐、`Informative` 6→4 投影、`legacy_compat_grant` 机检 Schema 加固与 `bmcp://` SSOT）、`#3104`（CF-009 协议基线锚定、CF-012 C/H/Storage 统一兼容 Bundle Manifest、CF-011 跨 Owner `AppliedAttestation` 闭环）及 `#3100`（`AppliedAttestation` 1:1 分片元数据降解、E/G/C/H 四层幂等元组投影、MCP `2026-07-28` 认证与 `-32020 HeaderMismatch` 判定序）。关联伞单：`#1873`。

## 1. 协议基线锚点与 Phase 1 非声明边界（CF-009、`#3122`、`#3104`）

1. **唯一 Phase 1 基线锚点：** 依据 `08-bmcp-protocol/version-release-policy.yaml` 记录的 `OWNER_RULING_20261202#16`，Phase 1 唯一 `DECIDED` BMCP 协议基线产物为 `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`（`$id`：`https://schemas.aimemorybrainarchitecture.invalid/bmcp.coc-jf10-unified/1.2.17`，线协议 `schema_version`：`1.3.0`，精确文件 SHA-256：`61f5f659f98e6e77d8a3335fb57104e0668f1aec9e19d378b0e12171bf018381`）。`Canonical Current` 仍保持 `NOT_DECLARED`。实现 MUST NOT 将 `Phase 1 Baseline` 提升为未声明的 `Canonical Current` 槽位。
2. **L48 硬门禁与校验边界保留：** 本契约严格遵守 `08-bmcp-protocol/version-lifecycle-state-machine.md` 的 L48 硬门禁：治理流程 MUST NOT 向 `08-bmcp-protocol/version-release-policy.yaml` 添加未知键，MUST NOT 将六态生命周期标签注入 `allowed_artifact_statuses`（`CANDIDATE`、`DECIDED`、`SUPERSEDED`、`ARCHIVED`），且在本纯架构基线中 MUST NOT 修改 `08-bmcp-protocol/scripts/check_version_release_policy.py`。此外，文档 MUST NOT 宣称 `check_version_release_policy.py` 已机器验证全部六态生命周期迁移规则。
3. **`bmcp://` 与 MCP 传输 SSOT 边界：** `08-bmcp-protocol/` 是逻辑 `bmcp://` URI 语法与 MCP Streamable HTTP 传输边界的唯一规范性 SSOT。二进制线帧封装与 BMCP `1.3.0` 基线后扩展明确延后至 Phase 2，MUST NOT 阻塞 Phase 1 冻结。
4. **诚实的 Phase 1 未实现红线：** `version-release-policy.yaml` 当前明确标注 `cryptographic_verification: NOT_IMPLEMENTED` 与 `runtime_implementation_status: NOT_IMPLEMENTED`。在经独立一致性验证的运行时实现与密码学校验套件落地前，文档与清单 MUST NOT 宣称运行时强制执行或密码学验证已实现。

## 2. 生命周期 SSOT 委托、信息性 6→4 投影与 `legacy_compat_grant`（`#3122`）

### 2.1 6×6 状态迁移矩阵的唯一规范 SSOT

`08-bmcp-protocol/version-lifecycle-state-machine.md`（§2–§5）与 `08-bmcp-protocol/version-release-policy.yaml` 仍共同构成六态 BMCP 生命周期（`Candidate`、`Phase 1 Baseline`、`Canonical Current`、`Deprecated`、`Superseded`、`Archived`）及其 36 格 `source_state × target_state` 状态迁移矩阵的**唯一规范性 SSOT**。本契约**不引入任何并行迁移矩阵**，逐字继承 `version-lifecycle-state-machine.md` §3 的全部 8 条允许迁移与 28 个禁止格：

- 所有被 §3 禁止的直达捷径——包括 `Candidate -> Archived`、`Phase 1 Baseline -> Superseded`、`Deprecated -> Archived`、任意自环以及任何从 `Archived` 回退——MUST 以 `VERSION_TRANSITION_DENIED` 故障闭环拒绝。
- 每次允许迁入 `Superseded` 的操作 MUST 满足 §3 的全部前置条件（生效中的 `Admission Close Fence`、栅栏持续生效时的零在途证明、兼容窗口关闭证明及双签 `supersession_records`）。

### 2.2 信息性（Informative）6 态到 4 态 YAML 投影表

**仅作信息性说明（Informative only）**（不改动 `version-release-policy.yaml` schema 或校验脚本）：

| 6 态生命周期标签 | YAML `allowed_artifact_statuses` | `version-release-policy.yaml` 槽位消歧字段 |
|---|---|---|
| `Candidate` | `CANDIDATE` | 已注册产物，且未位于 `phase1_baseline_declaration` 或 `canonical_current_declaration` |
| `Phase 1 Baseline` | `DECIDED` | 被 `phase1_baseline_declaration.artifact` 引用 |
| `Canonical Current` | `DECIDED` | 被 `canonical_current_declaration.artifact` 引用（当前为 `NOT_DECLARED`） |
| `Deprecated` | `DECIDED` | 在替代前经 Owner H+A 日落公告标记为弃用 |
| `Superseded` | `SUPERSEDED` | 记录于 `supersession_records` |
| `Archived` | `ARCHIVED` | 已退场历史产物；只读审计留存 |

### 2.3 请求处置与机器可判定 `legacy_compat_grant` 契约

1. **非活跃态默认拒绝：** 指向 `Candidate`、`Superseded`、`Archived` 或 `Unknown` 协议版本的请求 MUST 忽略任何附带兼容授权，且 MUST 以 `VERSION_DENIED` 故障闭环拒绝。
2. **活跃态：** 指向 `Phase 1 Baseline` 或 `Canonical Current` 的请求无需兼容授权，直接进入 Bundle 与传输校验。
3. **当前运行态 `Deprecated` 门禁：** 依据 `version-lifecycle-state-machine.md` §5.1，在独立 `legacy_compat_grant` schema、validator 与 runtime enforcement 均获正式批准并启用前，所有指向 `Deprecated` 版本的新请求无论是否附带授权 MUST 一律以 `VERSION_DENIED` 故障闭环拒绝。
4. **机器可判定 `legacy_compat_grant` Schema（未来启用契约）：** 经正式批准并启用后，每份 `legacy_compat_grant` MUST 为不可变记录，字段名与 Issue `#3122` 验收契约严格对齐，包含全部必填类型字段：
   - `grant_id`（`string`，非空 ASCII UUIDv4，全局唯一）；
   - `target_version`（`string`，与所请求弃用产物精确匹配的数值 SemVer `major.minor.patch`；禁止通配符）；
   - `scope_ref`（`object`，规范解析后的 `ScopeRef` + 获准调用方/操作集合；仅允许精确匹配）；
   - `issued_at`（`string`，带 `Z` 后缀的 RFC 3339 UTC 时间戳；签发起始边界，须满足 `issued_at < expires_at`、`expires_at - issued_at <= policy_max_ttl` 且 `policy_max_ttl <= 2592000` 秒 / 30 天，以及 `issued_at <= now_utc < expires_at`）；
   - `expires_at`（`string`，带 `Z` 后缀的 RFC 3339 UTC 时间戳；配合签发起始边界满足 `issued_at < expires_at`、`expires_at - issued_at <= policy_max_ttl` 且 `policy_max_ttl <= 2592000` 秒 / 30 天，仅当 `issued_at <= now_utc < expires_at` 时有效）；
   - `revocation_epoch`（`u64` 单调整数，须与权威 `current_epoch` 精确相等 `grant.revocation_epoch == current_epoch`，并显式校验 `grant_id` 不在权威撤销列表中；`grant.revocation_epoch < current_epoch` 视为已撤销，`grant.revocation_epoch > current_epoch` 视为非法/不匹配的未来纪元）；
   - `approver_signature_ref`（`object`，独立 Owner H 与 Owner A 双方批准证明，引用活跃已注册信任根密钥 ID 与白名单签名算法、禁止降级且覆盖全部授权字段）；
   - `audit_warning_code`（`string`，固定常量 `BMCP_DEPRECATED_LEGACY_COMPAT_ADMITTED`）。
5. **故障闭环校验：**
   - **授权无效（`GRANT_INVALID`）：** 任何缺失/未知字段、类型错误、未来签发时间（`issued_at > now_utc`）、`expires_at` 过期或越界、三项时间不等式（`issued_at < expires_at`、`expires_at - issued_at <= policy_max_ttl`、`issued_at <= now_utc < expires_at`）任一不成立、TTL 超出 `policy_max_ttl`、`target_version` 或 `scope_ref` 不匹配、`revocation_epoch < current_epoch`（已撤销）、`revocation_epoch > current_epoch` 或任意纪元非法/不匹配、已撤销的 `grant_id` 或 `approver_signature_ref` 签名校验失败 MUST 以 `GRANT_INVALID` 故障闭环拒绝。
   - **撤销权威不可用（`GRANT_REVOCATION_UNAVAILABLE`）：** 当撤销纪元数据源不可达或权威撤销视图不可用/不确定（或签名密钥信任根状态无法解析）时，MUST 以 `GRANT_REVOCATION_UNAVAILABLE` 故障闭环拒绝。

## 3. 统一 C / H / Storage 兼容 Bundle Manifest（CF-012、`#3104`）

为消除 C Provider Outcome 规范、H 线协议 Schema 与 Storage 恢复契约之间的漂移，每个跨 Owner 发布或校验边界 MUST 解析同一不可变 `CompatibilityBundleManifest`，按版本与 SHA-256 摘要同时锁定三方属主：

| 字段 | 属主 | 规范性约束 |
|---|---|---|
| `bundle_id` | H / Arch | 兼容 Bundle 的唯一不可变标识 |
| `bundle_version` | H / Arch | 数值 SemVer 元组（`major.minor.patch`）；禁止字典序比较 |
| `c_provider_outcome_profile_id` | C | 绑定 `SideEffectStatus` 证明规则的精确 C Provider Outcome 规范标识 |
| `c_provider_outcome_profile_version` | C | C Provider Outcome 规范的精确不可变 SemVer 修订号 |
| `c_provider_outcome_profile_sha256` | C | 对规范 C 配置文件/Schema 字节计算的小写 64 位十六进制 SHA-256 |
| `h_wire_schema_id` | H | `version-release-policy.yaml` 中精确注册的 `$id` |
| `h_artifact_revision` | H | 精确产物修订号（`1.2.17`），配对线协议 `h_wire_schema_version`（`1.3.0`） |
| `h_artifact_sha256` | H | 对精确 Schema 产物字节计算的小写 64 位十六进制 SHA-256（`61f5f659f98e6e77d8a3335fb57104e0668f1aec9e19d378b0e12171bf018381`） |
| `storage_recovery_contract_ref` | Storage | 精确路径与工作项锚点 `10-storage-consistency/storage-physical-consistency-contract.md`（`AID-2026-098`） |
| `storage_recovery_contract_version` | Storage | Storage 恢复契约声明的精确不可变 SemVer 2.0.0 版本字符串（当前为 `0.1.0-draft`，允许 prerelease 标识）；必须精确相等比较，禁止通配符与字典序比较 |
| `storage_recovery_contract_sha256` | Storage | 对精确 Storage 契约字节计算的小写 64 位十六进制 SHA-256（`1afdff9baab01a29b5f36e4c670ad0e765e42d41d728c6d950c11f7333dba5f0`） |
| `effective_lifecycle_state` | H | `version-lifecycle-state-machine.md` 定义的六态之一；Phase 1 基线绑定 `Phase 1 Baseline` |
| `signature_verification_gate` | I / H | 记录信任根校验状态；`NOT_IMPLEMENTED` 在生产晋升时故障闭环拒绝 |

1. **三方属主原子绑定：** 消费方在接收任何跨属主交接前，MUST 校验全部三方属主的不可变标识、版本与 SHA-256 摘要（`c_provider_outcome_profile_*`、`h_wire_schema_id`/`h_artifact_revision`/`h_artifact_sha256` 以及 `storage_recovery_contract_ref`/`storage_recovery_contract_version`/`storage_recovery_contract_sha256`）与锁定产物一致；三字段 MUST 全部存在、类型正确且共同指向同一不可变 Storage 契约版本。版本必须为符合 SemVer 2.0.0 的精确版本字符串（含 prerelease 标识），摘要必须为对应原始字节的小写 64 位十六进制 SHA-256。任何缺失、未知、格式非法、版本/摘要不匹配或跨 Owner 冲突 MUST 以 `BUNDLE_MANIFEST_INVALID` 故障闭环拒绝。
2. **签名门禁：** 只要 `signature_verification_gate` 为 `NOT_IMPLEMENTED`、未验证、已过期或不确定，生产准入 MUST 以 `BUNDLE_SIGNATURE_UNVERIFIED` 故障闭环拒绝。

## 4. 跨 Owner `AppliedAttestation` 闭环与连续区间索引降解（CF-011、`#3104`、`#3100`）

### 4.1 六属主 `AppliedAttestation` 字段与权责分离

G 侧投递确认（`DeliveryId` / `AttemptId` / `ACK`）仅证明传输投递回执，MUST NOT 与 Adapter 推理边界的 `Applied` 应用证明混为一谈。进一步地，**C 仅产候选覆盖证明，G 是校验多方证据并投影最终 `Applied` 状态的唯一权威**。

| 属主 | 绑定于 `AppliedAttestation` 的权威字段 | 边界与持久化规则 |
|---|---|---|
| **G（`06-memory-context`）** | `context_id`、`context_session_id`、`context_version_id`、`context_version_sequence`（`u64` 序号，别名 `context_version`）、`snapshot_digest`（`algorithm_profile`、`value`）、`verification`（`result`、`verifier_id`、`verified_at`） | 拥有已提交快照身份，且是校验 C/H/I/D/Storage 证据并投影最终 `Applied` 状态的**唯一权威**；仅 `ACK` 永不推进 `Applied` |
| **C（`07-agent-integration`）** | `agent_instance_id`、`adapter_id`、`adapter_instance_id`、`inference_boundary_id`、`inference_request_id`、`applied_at`、`region_registry_id`、`region_registry_version`、`region_inventory`（或 `v2+range-index` `RegionSpanManifest` + `EntryOffsetTable`）、`managed_region_id`、`managed_region_digest`（`algorithm_profile`、`value`）、`final_request_digest`、`c_submit_outcome_ref`、`side_effect_status`、`candidate_coverage_claim`（`coverage`） | 产推理请求装配证据、`CSubmitOutcome` 联结证据与候选 `coverage` 声明；MUST NOT 单方面投影或推进 G `Applied` |
| **H（`08-bmcp-protocol`）** | `evidence_schema`、`attestation_id`（别名 `applied_attestation_id`）、`delivery_id`、`delivery_attempt_id`（别名 `attempt_id`）、`adapter_capability_epoch`、`algorithm_profile` | 拥有线协议信封、重放账本回执与能力纪元关联 |
| **I（`09-security-governance`）** | `authenticated_principal_ref`、`permission_epoch`、`issuer`（`principal_id`、`key_id`、`signature`；别名 `issuer_ref`、`attestation_signature_ref`） | 拥有身份绑定、授权纪元与签名信任链 |
| **D（`03-memory-brain`）** | `canonical_commit_sequence`、`forget_fence_currentness_proof_ref`、`forget_fence_currentness_proof_digest`、`forget_fence_namespace_ref`、`forget_fence_generation_high_water` | 拥有规范提交序列的生成/分配权及 ForgetFence 新鲜度；过期或缺失证明 MUST 故障闭环拒绝 |
| **Storage（`10-storage-consistency`）** | `durable_receipt_ref`、`recovery_cutoff_ref` | 依据 `AID-2026-098` 仅拥有物理持久化与恢复锚点；MUST NOT 生成或重新分配归 D 权威所有的 `canonical_commit_sequence` |

1. **持久化与崩溃恢复线性化：** D 是生成并分配 `canonical_commit_sequence` 的唯一权威；Storage 依据 `AID-2026-098` 持久化已由 D 排序的业务变更，并且仅提供物理持久化/恢复锚点（`durable_receipt_ref`、`recovery_cutoff_ref`），MUST NOT 生成或重新分配该序列。H 协议回执与重放元数据驻留于 H 持久化账本；崩溃恢复驻留于 Storage。H 准入回执 MUST NOT 被解释为 Storage 业务提交或 G `Applied` 状态。崩溃后，任何缺少持久化 Storage 恢复锚点或已验证 `CSubmitOutcome` 联结的证明 MUST 保持 `UNKNOWN`，且 MUST NOT 提升为 `Applied` / `COMPLETE`。
2. **必选字段闭环（`APPLIED-EVIDENCE-01`）：** 每份 `AppliedAttestation` MUST 绑定上述 G、C、H、I、D 与 Storage 六方全部必选字段（包含 `context_session_id`、`agent_instance_id`、`adapter_id`、`adapter_instance_id`、`inference_boundary_id`、`inference_request_id`、`applied_at`、`managed_region_id`、`managed_region_digest` 及 `region_inventory` / `v2+range-index` 清单）；缺省或失配任一必选字段均 MUST fail closed 为 `INCOMPLETE` / `UNKNOWN`，严禁推进 G `Applied`。

### 4.2 连续字节区间 / 块级索引规范（`#3100` 常数级元数据降解）

为在不改动已冻结 `v1`（`agent-integration/managed-region/v1+sha-256`）的前提下消除 `AE-02-01B/D` 的逐条目冗余物理分片信封，本契约定义显式版本化候选规范 `agent-integration/managed-region/v2+range-index`。逐条目偏移索引在条目数上仍为线性 $O(N)$ 以确保精确字节切片可机检，但消除了 $N$ 份重复的物理分片封装（`fragment_id`、重复的 `region_registry_id`、`region_registry_version` 与 `region_instance_id`）：

**规范状态与当前校验器边界（规范性）：** `agent-integration/managed-region/v2+range-index` 是前瞻性的 v2 wire/index 规范，并非对当前规范性 v1 证据契约的修订。当前 `07-agent-integration/applied-evidence-contract.md`（`AE-02-01A`–`AE-02-01D`）仅支持 v1：其规范标识校验只接受精确的 `agent-integration/managed-region/v1+sha-256`，其覆盖契约要求每个条目各有一个物理分片封装，并在每个分片中重复携带 `fragment_id` 与注册表身份字段。因此，`v2+range-index` **不得依据当前仅支持 v1 的契约产出 `COMPLETE`**。任何仅支持 v1 的校验器遇到 `v2+range-index` 时 MUST 按 `AE-02-01C` 故障闭环为 `UnknownProfile`；在 `07-agent-integration/applied-evidence-contract.md` 中明确批准 v2 规范修订之前，所有 `COMPLETE` 证明 MUST 使用 v1 规范，并满足现有 v1 `AE-02-01A`–`AE-02-01D` 契约，包括其物理分片要求。

**拟议的 v2 专属 `APPLIED-EVIDENCE-01` 激活与校验契约（启用前必须批准）：** 以下 `AE-02-01A-v2` 至 `AE-02-01D-v2` 要求定义了必须在 `07-agent-integration/applied-evidence-contract.md` 中明确批准的完整规范修订；仅凭本文档不得激活 v2：

- **`AE-02-01A-v2` — 规范标识与摘要：** 声明支持 v2 的校验器 MUST 明确识别精确规范标识 `agent-integration/managed-region/v2+range-index` 及其 v2 规范摘要帧。该识别仅适用于 v2，不得改变 v1 标识、摘要帧或接受规则。未声明并实现 v2 支持的校验器 MUST 将此标识拒绝为 `UnknownProfile`。
- **`AE-02-01B-v2` — 连续受保护区域表示：** 仅对支持 v2 的校验器，以一个连续且获授权的受保护区域字节跨度、一个权威 `RegionSpanManifest` 和一个有序 `EntryOffsetTable` 替代 v1 逐条目物理分片封装表示。v2 校验器 MUST 证明完整区域精确覆盖、字节区间连续且不重叠、渲染字节完全相等，并排除所有受保护/越界区域；v1 物理分片要求保持不变。
- **`AE-02-01C-v2` — 显式规范兼容性：** 经认证的证明 MUST 将精确 v2 规范标识及其摘要绑定到同一交付尝试和权威快照。只有明确声明支持 v2 且实现 `AE-02-01A-v2`–`AE-02-01D-v2` 的校验器才可接受此规范。未知、缺失、不匹配、未认证或不受支持的规范/摘要组合 MUST 故障闭环；禁止猜测规范、降级或回退到 v1。

**v2 规范摘要的确定性序列化（规范性）：** 所有摘要字段 MUST 恰为表示 SHA-256 的 64 个小写十六进制字符；将摘要纳入另一摘要帧时，`raw_32bytes(digest)` 表示将这 64 个十六进制字符解码为恰好 32 个原始字节。所有长度/计数/偏移整数 MUST 使用无符号大端编码（`uint32_be` 或 `uint64_be`），不得使用其他宽度。以下每个域前缀均为所示的精确 UTF-8 字节序列，并包含末尾 NUL 字节（`\0`）；`||` 表示字节串连接，`sha256(...)` 返回 64 字符的小写十六进制摘要。`protected_region_bytes` 是获授权区域的精确连续字节跨度。`utf8(entry_id_i)` 是条目 ID 未经规范化的精确 UTF-8 编码，其长度按编码后的字节数计算。共享注册表身份 MUST 按以下固定字段顺序序列化：`region_registry_id`、`region_registry_version`、`region_id`、`region_instance_id`；每个值均编码为 UTF-8，并按 `uint32_be(len(utf8(value))) || utf8(value)` 加长度前缀。`region_registry_version` MUST 使用规范的十进制整数字符串（不得有符号或前导零，`0` 除外）。三个摘要字段精确定义如下：

1. `RegionSpanManifest.protected_region_digest`：`sha256("aimba.applied_evidence.v2.region\0" || uint64_be(len(protected_region_bytes)) || protected_region_bytes)`。
2. `RegionSpanManifest.entry_offset_table_digest`：`sha256("aimba.applied_evidence.v2.offsets\0" || uint32_be(N) || concat_{i=0..N-1}(uint32_be(len(entry_id_i)) || utf8(entry_id_i) || uint64_be(byte_start_i) || uint64_be(byte_end_i)))`，覆盖 `EntryOffsetTable` 中全部 `N` 个有序条目。
3. `RegionSpanManifest.canonical_v2_digest`：`sha256("aimba.applied_evidence.v2.envelope\0" || uint32_be(len("v2+range-index")) || utf8("v2+range-index") || canonical_registry_identity_bytes || raw_32bytes(protected_region_digest) || raw_32bytes(entry_offset_table_digest))`。

`AE-02-01D-v2` MUST 针对观测到的 `RegionSpanManifest`、完整有序的 `EntryOffsetTable` 以及精确连续的受保护区域字节，确定性地重新计算并验证上述全部三个摘要；任何缺失、格式错误、非规范或不匹配的值均 MUST 故障闭环。上述 v2 帧规则 MUST NOT 改变冻结的 v1 契约或其摘要帧。

- **`AE-02-01D-v2` — 证据等价性与闭环：** `RegionSpanManifest` MUST 为整个区域一次性携带共享注册表身份字段（`region_registry_id`、`region_registry_version`、`region_id`、`region_instance_id`）、区域摘要及受保护区域隔离证明。`EntryOffsetTable` MUST 对每个权威快照条目恰有一条有序记录；对每个索引 `i`，`EntryOffsetTable[i].entry_id == authoritative_snapshot.entries[i].entry_id`，条目 ID MUST 唯一，且字节区间 MUST 在边界内、连续、不重叠并精确覆盖获授权区域。这种单清单加偏移表证明是 v1 重复逐分片注册身份与分片覆盖校验的 v2 等价机制；MUST NOT 将其视为已经按原样满足 v1 `AE-02-01D`。

1. **单区域信封 + 紧凑偏移表：** 权威请求装配器输出单个 `RegionSpanManifest`（`region_registry_id: "agent-integration/context-region-registry"`、`region_registry_version: 1`、`region_id: "brain-managed-memory"`、`region_instance_id`、`region_start_byte`、`region_end_byte`、`entry_count`）与单个有序紧凑四元组表 `EntryOffsetTable`（`(entry_index, entry_id, entry_start_byte, entry_end_byte)`）。
2. **严格零间隙字节覆盖与空区域不变量：**
   - 对空快照（`entry_count == 0`），清单 MUST 满足 `region_start_byte == region_end_byte <= len(R)` 且 `len(EntryOffsetTable) == 0`；权威快照也 MUST 恰有零个条目。
   - 对非空快照（`entry_count > 0`），偏移表 MUST 满足 `len(EntryOffsetTable) == entry_count == len(authoritative_snapshot.entries)`、`entry_start_byte[0] == region_start_byte`、`entry_end_byte[entry_count - 1] == region_end_byte`，且对 `0..entry_count - 1` 内每个 `i` 满足：`entry_index == i`、`EntryOffsetTable[i].entry_id == authoritative_snapshot.entries[i].entry_id`、`region_start_byte <= entry_start_byte[i] <= entry_end_byte[i] <= region_end_byte <= len(R)`、`entry_end_byte[i] - entry_start_byte[i] == rendered_bytes[i]`、精确字节相等 `R[entry_start_byte[i]:entry_end_byte[i]] == UTF8(rendered_content[i])`，以及对 `i > 0` 满足 `entry_start_byte[i] == entry_end_byte[i - 1]`。`EntryOffsetTable` 与 `authoritative_snapshot.entries` MUST 构成唯一、有序、1:1 双射：两个集合中的每个 entry ID 均 MUST 唯一，且上述逐索引相等必须全部成立；任何未校验间隙、重叠、重复 ID、重排/缺失/额外条目或边界遗漏均以 `INCOMPLETE` 故障闭环拒绝。
3. **清单身份与受保护区域隔离：** 校验器 MUST 对照权威注册表与快照验证完整 `RegionSpanManifest` 身份（`region_registry_id`、`region_registry_version`、`region_id`、`region_instance_id`），并证明声明的字节跨度完全位于获准的 `brain-managed-memory` 区域内，且不与任何受保护/越界区域重叠、跨越或泄露。任何身份不匹配、注册绑定歧义或与受保护区域相交均 MUST 故障闭环为 `INCOMPLETE` / `UNKNOWN`；禁止推断身份或扩大区域边界。
4. **摘要保持、证据闭环与零静默降级：** 在当前已批准的仅支持 v1 的 `07-agent-integration/applied-evidence-contract.md` 下，`COMPLETE` MUST 仅基于 v1 规范及现有全部 v1 `AE-02-01A`–`AE-02-01D` 校验，包括每条目一个物理分片及逐分片重复身份字段要求。MUST NOT 依据这些 v1 校验将 `v2+range-index` 声明为 `COMPLETE`。只有在 `07-agent-integration/applied-evidence-contract.md` 中明确批准并启用 v2 修订、校验器明确声明支持 v2，且上述全部 `AE-02-01A-v2` 至 `AE-02-01D-v2` 校验均通过后，`v2+range-index` 才 MAY 声明为 `COMPLETE`；否则 MUST 故障闭环为 `INCOMPLETE` / `UNKNOWN`（仅支持 v1 或不支持该规范的校验器应返回 `UnknownProfile`）。校验器 MUST 按字节精确匹配所选规范标识及摘要；未知、缺失、不匹配或不受支持的规范 MUST 故障闭环，禁止静默回退或降级。

## 5. 四层 `E / G / C / H` 幂等命名空间元组投影（`#3100`）

为消除 `04`、`06`、`07`、`08` 四层幂等元组分裂，每次跨层透传 MUST 无损保持以下精确确定性维度投影：

| 规范维度 | E 层（`04`，7 元组） | G 层（`06`，4 元组） | C/G 投递层（`07`，5 元组） | H 层（`08`，8 元组持久 / 6 元组线协议） |
|---|---|---|---|---|
| 协议域 | 隐式（`compiler`） | 隐式（`context-mvcc`） | 隐式（`delivery`） | `protocol_domain` |
| 权威 / 签发者 | `issuer_ref` + `producer_identity_ref` | 已认证调用权威 | `authority` | `authority_ref` |
| 调用主体 | `authenticated_principal_ref` | `principal` | 绑定请求认证属性 | `authenticated_principal_ref`（`principal_ref`，必选持久 H 维度） |
| 隔离域 / 作用域 | `security_domain_ref` + `validated_scope_binding` | `context_id`（作用域授权下） | `tenant/scope` | `tenant_or_scope_ref`（`tenant_ref`） |
| 工具 / 目标 | 绑定操作上下文 | 绑定操作上下文 | 绑定目标上下文 | `tool_ref`（必选持久 H 维度） |
| 操作类型区分符 | `operation_family` | `operation_family` | `operation_kind` | `operation_kind` |
| 键编码规范 | 版本化规范配置 | 版本化规范配置 | `key_profile` | `key_profile` |
| 调用方不透明键 | `caller_idempotency_key` | `caller_key` | `key` | `idempotency_key` |

1. **确定性跨层投影规则：**
   - **Principal 作用域 H 重复身份与查账前 I 授权校验：** 在执行任何 H 幂等账本查询、`DUPLICATE` / `IDEMPOTENCY_CONFLICT` 处置或向 E（7 元组）/G（4 元组）转发请求前，H MUST 通过 I 获取并验证当前请求调用方的 `authenticated_principal_ref` 及其当前授权；任何缺失、未认证或未授权的调用主体均 MUST 以 `IDEMPOTENCY_IDENTITY_INVALID` 故障闭环拒绝。与 `h-idempotency-namespace-and-replay-boundary-contract.md` §3.1（该节已规范性取代旧版 6 维线协议元组）保持一致，H 的持久化重复身份 MUST 为 8 维 principal 与 tool 作用域元组 `(protocol_domain, authority_ref, tenant_or_scope_ref, authenticated_principal_ref, tool_ref, operation_kind, key_profile, idempotency_key)`。H MUST NOT 静默退回旧版 6 元组。因此，两个不同的调用主体——即使双方均已获 I 授权访问同一 `(authority_ref, tenant_or_scope_ref, tool_ref, operation_kind)`——也 MUST 解析为彼此不相交的 H 重复身份；H MUST NOT 向另一调用主体返回原调用主体的 `DUPLICATE` 回执，MUST NOT 触发跨调用主体 `IDEMPOTENCY_CONFLICT` 或泄露另一调用主体键/回执的存在性，且 MUST NOT 跨调用主体重放或转发操作。
   - `H -> C/G-Delivery`：`authority = authority_ref`、`tenant/scope = tenant_or_scope_ref`、`operation_kind = operation_kind`、`key_profile = key_profile`、`key = idempotency_key`，同时将 `protocol_domain` 与 `authenticated_principal_ref` 作为绑定请求上下文透传。
   - `C/G-Delivery -> G`：`principal = authenticated_principal_ref`、`context_id = resolved_context_id(tenant/scope)`、`operation_family = map_op_family(operation_kind)`、`caller_key = length_prefixed(key_profile, key)`。
   - `H -> E`：`issuer_ref` 仅由 I 信任链验证的签发者凭据/证明之 issuer 解析；`authenticated_principal_ref` 仅由 I 对受信任传输认证结果解析；`producer_identity_ref` 仅由 I 的 ProducerIdentity 注册表按已认证 workload/producer 身份解析。三者各自独立解析并与 H 绑定请求上下文逐项比对，MUST NOT 从 `authority_ref`、彼此或 payload 声明互相推导/兜底。任一缺失、未认证/未验证、格式非法或与跨层绑定冲突，均 MUST 拒绝 `IDEMPOTENCY_IDENTITY_INVALID`；不得静默降级或默认回退。
   - `security_domain_ref` 仅由 I 当前授权决策解析；`validated_scope_binding` 仅由 I 对经 B 类型校验的 `tenant_or_scope_ref` 授权并按绑定的规范化配置编码。`resolved_context_id(tenant, scope)` 的输入必须是已认证 tenant 与 B 类型、已验证且规范化的 ScopeRef；按 G 权威 Context 注册表中精确复合键 `(tenant, canonical_scope_ref)` 唯一解析 `context_id`。缺失注册、无唯一结果、规范化配置未绑定或越界输入 MUST 拒绝 `CONTEXT_MAPPING_INVALID`，不得按 tenant-only、默认 Context 或字符串前缀回退。
   - `map_op_family(operation_kind)` 仅接受规范化后的非空 `operation_kind`，按与该请求绑定且版本固定的 G operation-family 映射注册表执行精确键查找；结果必须且只能是该注册表当前封闭、有限的 `operation_family` 枚举成员。未知/未注册键、重复或歧义映射、未注册枚举值、配置缺失/版本不符或越界输入 MUST 拒绝 `OPERATION_FAMILY_INVALID`；禁止猜测映射、通配匹配或默认 family。
   - `operation_family = map_op_family(operation_kind)`；`caller_idempotency_key = length_prefixed(key_profile, idempotency_key)`。
2. **防碰撞规范帧编码：** 每一层 MUST 使用显式域前缀（`idempotency/v1/E`、`idempotency/v1/G`、`idempotency/v1/C` 或 `idempotency/v1/H`）后接各有序维度的 `u32_be(len(dim_k)) || utf8(dim_k)` 序列化其元组（其中 H 层的 `idempotency/v1/H` 规范账本键按固定规范顺序序列化 `HIdempotencyIdentity` 全部 8 维，含经 I 验证的 `authenticated_principal_ref` 与 `tool_ref`）；禁止原始分隔符拼接。
3. **排除易变属性：** `attempt_id`、`correlation_id`、可变 `session_id` 与重试时间戳 MUST NOT 注入任何层的幂等唯一性元组。
4. **确定性处置：** 在同一 principal 作用域规范元组内，规范元组相同且规范语义请求摘要相同 MUST 返回 `DUPLICATE`（原回执，零重复副作用），规范元组相同但规范语义请求摘要不同 MUST 以 `IDEMPOTENCY_CONFLICT` 故障闭环拒绝，并保留双方声明证据。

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
| `V-BMCP-02` | 禁止迁移 `Phase 1 Baseline -> Superseded`、`Candidate -> Archived` 或 `Archived -> Candidate` | 以 `VERSION_TRANSITION_DENIED` 拒绝 |
| `V-BMCP-03` | `Deprecated` 请求存在字段缺失、`approver_signature_ref` 无效、未来签发时间 `issued_at > now_utc`（或 `issued_at <= now_utc < expires_at` 任一不成立）、`expires_at` 过期、TTL 超出 `policy_max_ttl` 或 `target_version`/`scope_ref` 不匹配 | 以 `GRANT_INVALID` 拒绝 |
| `V-BMCP-04` | `Deprecated` 请求执行时撤销纪元数据源不可达、权威撤销视图不可用或签名密钥信任根状态无法解析 | 以 `GRANT_REVOCATION_UNAVAILABLE` 拒绝 |
| `V-BMCP-05` | `CompatibilityBundleManifest` 中 `c_provider_outcome_profile_sha256`、`h_artifact_sha256` 或 `storage_recovery_contract_version` 或 `storage_recovery_contract_sha256` 不匹配 | 以 `BUNDLE_MANIFEST_INVALID` 拒绝 |
| `V-BMCP-06` | `signature_verification_gate` 仍为 `NOT_IMPLEMENTED` 时发起生产 Bundle 晋升 | 以 `BUNDLE_SIGNATURE_UNVERIFIED` 拒绝 |
| `V-BMCP-07` | `AppliedAttestation` 使用 `v2+range-index` 且出现重叠区间 `entry_start_byte[i] < entry_end_byte[i-1]` | 判定 `INCOMPLETE`（禁止 G `Applied`） |
| `V-BMCP-08` | `AppliedAttestation` 缺失或携带未识别 `algorithm_profile` | 以 `UNKNOWN_PROFILE` 拒绝 |
| `V-BMCP-09` | 跨层重放使用相同幂等元组但篡改语义载荷摘要 | 以 `IDEMPOTENCY_CONFLICT` 拒绝 |
| `V-BMCP-10` | 未认证 MCP `2026-07-28` `tools/call` 携带不匹配的 `Mcp-Name` 请求头 | 阶段 1 直接以 `UNAUTHENTICATED` 拒绝（永不返回 `-32020`） |
| `V-BMCP-11` | `AppliedAttestation` 使用 `v2+range-index` 且存在间隙 `entry_start_byte[i] > entry_end_byte[i-1]` 或尾部遗漏 `entry_end_byte[n-1] < region_end_byte` | 判定 `INCOMPLETE`（禁止 G `Applied`） |
| `V-BMCP-12` | H→E 的 `issuer_ref`、`authenticated_principal_ref` 或 `producer_identity_ref` 缺失、未验证、非法或冲突 | 以 `IDEMPOTENCY_IDENTITY_INVALID` 拒绝 |
| `V-BMCP-13` | `(tenant, canonical_scope_ref)` 无注册、非唯一或规范化配置未绑定 | 以 `CONTEXT_MAPPING_INVALID` 拒绝 |
| `V-BMCP-14` | `operation_kind` 未注册、映射歧义或映射结果不属于封闭枚举 | 以 `OPERATION_FAMILY_INVALID` 拒绝 |
| `V-BMCP-15` | `Deprecated` 请求携带 `grant.revocation_epoch < current_epoch`（已撤销）、`grant.revocation_epoch > current_epoch`（非法/不匹配未来纪元）或已撤销 `grant_id` | 以 `GRANT_INVALID` 拒绝（与撤销纪元数据源不可达或权威视图不可用时返回的 `GRANT_REVOCATION_UNAVAILABLE` 严格区分） |
| `V-BMCP-16` | `AppliedAttestation` 缺省或失配任一 `APPLIED-EVIDENCE-01` 必选身份/区域字段（`context_session_id`、`agent_instance_id`、`adapter_id`、`adapter_instance_id`、`inference_boundary_id`、`inference_request_id`、`applied_at`、`managed_region_id`、`managed_region_digest` 或区域清单） | 拒绝为 `INCOMPLETE` / `UNKNOWN`（禁止推进 G `Applied`） |
| `V-BMCP-17` | 两个不同且均经 I 授权的调用主体提交相同线协议元组（`authority_ref`、`tenant_or_scope_ref`、`tool_ref`、`operation_kind`、`key_profile`、`idempotency_key`），或未认证/未授权调用主体提交匹配请求 | 不同已授权调用主体 MUST 解析为彼此不相交的 8 维 principal 作用域 H 重复身份（禁止跨调用主体 `DUPLICATE` 泄露或 `IDEMPOTENCY_CONFLICT`，且禁止退回旧版 6 元组）；未认证/未授权调用方 MUST 在任何账本查询前以 `IDEMPOTENCY_IDENTITY_INVALID` 故障闭环拒绝 |
