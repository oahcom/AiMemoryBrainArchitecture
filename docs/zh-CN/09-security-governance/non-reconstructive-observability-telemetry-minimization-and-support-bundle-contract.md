---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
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
    source: "09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md"
    en: "docs/en/09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md"
    zh-CN: null
---
- 源规范：[`09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md`](../../../09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md)
- 源版本：d045828fcb0b16978d7589f530912e630d4a6584

# 非可重构可观测性遥测最小化、支持包门禁与 5 通道完成标记契约（`SEC18-04`）

- **跟踪 Issue**：`#3557`（`SEC18-04`）| **不变量**：`I-13`、`I-20`、`I-22`、`I-23`、`I-24` | **责任人**：主责 `Owner I`；会签 `Owner A`、`Owner D`、`Owner E`、`Owner F`、`Owner G`、`Owner H`
- **第一阶段零碰撞交付**：独立安全契约，收口 `09-security-governance/forget-retention-backup-and-erasure-policy.md` 与 `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` 中的 `audit minimization completion marker` 与可观测性重构缺口（第二阶段回链延后至重叠开放 PR 合入后执行）；与 `SEC17-02`（`#3497`）及 `SEC16-06`（`#3489`）正交。

## 1. `TelemetryMinimizationPolicyV1` 与 `TelemetryPipelineGuardV1`

- **4 类数据分类**：
  - `CLASS_0_FORBIDDEN`：严格禁止采集（`gen_ai.{input,output}.messages`、`system_instructions`、原始记忆片段、提示词/工具载荷、原始堆/内存转储）。`CRASH_DUMPS` MAY 仅在剥离全部原始内存/堆内容后采集符号化栈帧元数据；任何扫描或脱敏失败 MUST 失败封闭（`ERR_OBS_FORBIDDEN_FIELD_DETECTED`）。
  - `CLASS_1_BLINDED_ID`：仅允许以 KMS 可加密粉碎轮换盐密钥化的 `HMAC-SHA256(epoch_salt, val)[0..16]` 形式采集。
  - `CLASS_2_COARSE_NETWORK`：仅限粗粒度 CIDR/区域（禁止精确客户端 IP 或原始 `Host` 头）。
  - `CLASS_3_SAFE_OPERATIONAL`：错误码、延迟分桶、状态枚举。
- **管道控制**：
  - **默认拒绝遥测白名单**：与支持包（`unclassified_file_count == 0`）对称，`STRUCTURED_LOGS`、`OTEL_TRACES` 与 `PROMETHEUS_METRICS` MUST 强制执行显式 Schema 白名单（`unclassified_attribute_count == 0`）；任何未识别 OTel 属性或未分类遥测字段 MUST 失败封闭拒绝（`ERR_OBS_UNCLASSIFIED_TELEMETRY_FIELD`，零导出）。
  - `otel_baggage_allowlist`：严格白名单阻断未授权 `baggage` 注入/路由（缓解 `CVE-2026-25528`）。
  - `otlp_tls_verify_mode: STRICT_MTLS_OR_PINNED_CA`：空证书/CA 配置 MUST 在启动时失败封闭（缓解 `CVE-2026-112006`）。
  - 未标定边界（均标注 `[TO_VALIDATE]`，`I-22`）：单标签基数上限 `5000`、`epoch_salt_rotation_window_hours: 24`、`observability_max_retention_days: 14`。

## 2. `SupportBundleSanitizationGateV1`

- `tenant_scope: SINGLE_TENANT_ONLY`（禁止跨租户打包）；白名单优先采集，要求 `unclassified_file_count == 0`。
- 双重出口扫描：正则密钥模式 + Shannon 熵阈值（`>= 4.5 [TO_VALIDATE]`，缓解 `CVE-2026-77564`）。
- 强制接收方公钥加密与 Owner I 门禁（`I-13`）：`plaintext_export_allowed: false`、`support_bundle_max_ttl_days: 7 [TO_VALIDATE]`。导出 MUST 在请求与最终披露边界校验 Owner I 授权（`permission_epoch`）与接收方密钥有效性；未授权/吊销/不确定（`UNKNOWN`）状态或扫描/脱敏失败 MUST 失败封闭（`ERR_OBS_UNAUTHORIZED_EXPORT` / `ERR_OBS_UNVERIFIED_SUPPORT_BUNDLE`），披露 `0` 字节。

## 3. 5 通道签名 `audit_minimization_completion_marker`（`I-20`）

- 必须覆盖全部 5 个强制通道：`STRUCTURED_LOGS | OTEL_TRACES | PROMETHEUS_METRICS | CRASH_DUMPS | SUPPORT_BUNDLES`。
- 每个通道证明 MUST 绑定 `ForgetOperationId`、`TargetId`、`scope`、`authoritative_forget_fence_generation`、`inventory_epoch`、水位/时间戳、`retention_disposition`、策略版本摘要、`epoch_salt` 销毁/轮换证明、零命中扫描签名及权威签发者身份/签名。
- 若 5 个通道中任一通道处于 `MISSING`、`PENDING` 或 `UNKNOWN` 状态，MUST NOT 签发 `audit_minimization_completion_marker`，且校验方 MUST 拒绝过期的 `authoritative_forget_fence_generation` 或 `inventory_epoch`。
- **失败封闭错误码**：`ERR_OBS_FORBIDDEN_FIELD_DETECTED`、`ERR_OBS_SALT_SHRED_UNVERIFIED`、`ERR_OBS_HIGH_CARDINALITY_PII_LABEL`、`ERR_OBS_UNVERIFIED_SUPPORT_BUNDLE`、`ERR_OBS_PIPELINE_TLS_OR_BAGGAGE_VIOLATION`、`ERR_OBS_CHANNEL_ATTESTATION_MISSING`、`ERR_OBS_UNAUTHORIZED_EXPORT`、`ERR_OBS_UNCLASSIFIED_TELEMETRY_FIELD`。

## 4. 可证伪红队验证门禁（`GATE-SEC18-04-01`..`06`）

- `GATE-SEC18-04-01`：向日志/跨度注入 `gen_ai.input.messages` 或原始记忆文本返回 `ERR_OBS_FORBIDDEN_FIELD_DETECTED`；未识别 OTel 属性或未分类遥测字段以 `ERR_OBS_UNCLASSIFIED_TELEMETRY_FIELD` 失败封闭。
- `GATE-SEC18-04-02`：恶意 `baggage` 头或空 OTLP CA 配置以 `ERR_OBS_PIPELINE_TLS_OR_BAGGAGE_VIOLATION` 失败封闭。
- `GATE-SEC18-04-03`：未盲化用户/租户 ID 或超基数 Prometheus 标签返回 `ERR_OBS_HIGH_CARDINALITY_PII_LABEL`。
- `GATE-SEC18-04-04`：包含未分类文件、高熵密钥或明文导出的支持包返回 `ERR_OBS_UNVERIFIED_SUPPORT_BUNDLE`。
- `GATE-SEC18-04-05`：缺少全部 5 通道证明、新鲜栅栏/清单纪元或已验证 `epoch_salt` 粉碎即签发 `audit_minimization_completion_marker` 返回 `ERR_OBS_CHANNEL_ATTESTATION_MISSING` / `ERR_OBS_SALT_SHRED_UNVERIFIED`。
- `GATE-SEC18-04-06`：原始堆/内存转储或未脱敏 `CRASH_DUMPS` 失败封闭（`ERR_OBS_FORBIDDEN_FIELD_DETECTED`），未授权/吊销/`UNKNOWN` 导出失败封闭（`ERR_OBS_UNAUTHORIZED_EXPORT`），且 100% EN/zh-CN 一致性（`I-23`/`I-24`）+ `[TO_VALIDATE]`（`I-22`）通过。

## 5. 主要规范参考

- [OpenTelemetry — Handling Sensitive Data](https://opentelemetry.io/docs/security/handling-sensitive-data/) | [OTel Redaction Processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/redactionprocessor/README.md) | [Prometheus Naming](https://prometheus.io/docs/practices/naming/) | [NIST SP 800-92](https://csrc.nist.gov/pubs/sp/800/92/final) | [GHSA-v34v-rq6j-cj6p / CVE-2026-25528](https://github.com/advisories/GHSA-v34v-rq6j-cj6p)
