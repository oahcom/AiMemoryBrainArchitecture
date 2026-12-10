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

- 源规范：[09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md](../../../09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md)
- 源版本：c67fe51efc1ee26b58712564b6cb13b9ade8e2d9

# 非可重构可观测性遥测最小化、支持包脱敏放行门禁与五通道完备证明契约（`SEC18-04`）

- **跟踪 Issue**：`#3557`（`SEC18-04`）
- **Stage 1 零碰撞交付**：独立安全契约，闭合 `09-security-governance/forget-retention-backup-and-erasure-policy.md` 与 `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` 的 `audit minimization completion marker` 与遥测重构风险缺口（Stage 2 最小回链待重叠在途 PR 合入后补齐）。
- **零重叠边界**：不侵入 `SEC17-02`（`#3497` 签名安全审计账本）与 `SEC16-06`（`#3489` GDPR Art. 15/20 数据主体导出）。
- **关联不变量**：`I-13`、`I-20`、`I-22`、`I-23`、`I-24`。
- **责任人**：主责 `Owner I`；会签 `Owner A`、`Owner D`、`Owner E`、`Owner F`、`Owner G`、`Owner H`。

## 1. `TelemetryMinimizationPolicyV1` 与 `TelemetryPipelineGuardV1`

- **四级数据分类**：
  - `CLASS_0_FORBIDDEN`：硬禁采集（含 `gen_ai.{input,output}.messages`、`system_instructions`、原始记忆片段、Prompt/Tool 载荷、内存堆转储）。
  - `CLASS_1_BLINDED_ID`：仅允许经 KMS 可加密擦除轮换盐值生成的 `HMAC-SHA256(epoch_salt, val)[0..16]`。
  - `CLASS_2_COARSE_NETWORK`：粗粒度网段/区域，禁止精确客户端 IP 与原始 `Host` 头部。
  - `CLASS_3_SAFE_OPERATIONAL`：错误码、延迟分桶、状态枚举。
- **管线安全控制**：
  - `otel_baggage_allowlist`：严格白名单，阻断非授权 `baggage` 注入与路由劫持（防 `CVE-2026-25528`）。
  - `otlp_tls_verify_mode: STRICT_MTLS_OR_PINNED_CA`：空证书/空 CA 配置必须 Fail-Closed 启动失败（防 `CVE-2026-112006`）。
  - 未校准参数（均 `[TO_VALIDATE]`，`I-22`）：单标签基数上限 `5000`、`epoch_salt_rotation_window_hours: 24`、`observability_max_retention_days: 14`。

## 2. `SupportBundleSanitizationGateV1`

- `tenant_scope: SINGLE_TENANT_ONLY`（禁止跨租户打包）。
- 白名单优先收集且要求 `unclassified_file_count == 0`。
- 双重出站扫描：正则敏感模式 + Shannon 熵值检测（`>= 4.5 [TO_VALIDATE]`，防 `CVE-2026-77564`）。
- 强制接收方公钥加密导出：`plaintext_export_allowed: false`、`support_bundle_max_ttl_days: 7 [TO_VALIDATE]`。

## 3. 五通道签名 `audit_minimization_completion_marker`（`I-20`）

- 必须覆盖 5 个强制通道：`STRUCTURED_LOGS | OTEL_TRACES | PROMETHEUS_METRICS | CRASH_DUMPS | SUPPORT_BUNDLES`。
- 每通道须绑定策略版本摘要、`epoch_salt` 销毁/轮换证明及扫描零命中签名。
- **Fail-Closed 错误码**：`ERR_OBS_FORBIDDEN_FIELD_DETECTED`、`ERR_OBS_SALT_SHRED_UNVERIFIED`、`ERR_OBS_HIGH_CARDINALITY_PII_LABEL`、`ERR_OBS_UNVERIFIED_SUPPORT_BUNDLE`、`ERR_OBS_PIPELINE_TLS_OR_BAGGAGE_VIOLATION`、`ERR_OBS_CHANNEL_ATTESTATION_MISSING`。

## 4. 可证伪红队验收门禁（`GATE-SEC18-04-01..06`）

- `GATE-SEC18-04-01`：向日志或 OTel Span 注入 `gen_ai.input.messages` 或原始记忆正文必须返回 `ERR_OBS_FORBIDDEN_FIELD_DETECTED`。
- `GATE-SEC18-04-02`：恶意 `baggage` 路由头或空 CA 配置启动 OTLP 管线必须 Fail-Closed 返回 `ERR_OBS_PIPELINE_TLS_OR_BAGGAGE_VIOLATION`。
- `GATE-SEC18-04-03`：向 Prometheus 注入未盲化 ID 或超基数标签必须返回 `ERR_OBS_HIGH_CARDINALITY_PII_LABEL`。
- `GATE-SEC18-04-04`：含未分类文件、高熵密钥或明文导出的支持包必须返回 `ERR_OBS_UNVERIFIED_SUPPORT_BUNDLE`。
- `GATE-SEC18-04-05`：缺失 5 通道任一证明或未验证 `epoch_salt` 销毁即签发 `audit_minimization_completion_marker` 必须返回 `ERR_OBS_CHANNEL_ATTESTATION_MISSING` / `ERR_OBS_SALT_SHRED_UNVERIFIED`。
- `GATE-SEC18-04-06`：同变更集双语 100% 对等（`I-23`/`I-24`）且未校准参数均标注 `[TO_VALIDATE]`（`I-22`）。

## 5. 一手规范参考

- [OpenTelemetry — Handling Sensitive Data](https://opentelemetry.io/docs/security/handling-sensitive-data/)
- [OpenTelemetry Collector Redaction Processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/redactionprocessor/README.md)
- [Prometheus Metric and Label Naming Best Practices](https://prometheus.io/docs/practices/naming/)
- [NIST SP 800-92 — Guide to Computer Security Log Management](https://csrc.nist.gov/pubs/sp/800/92/final)
- [GHSA-v34v-rq6j-cj6p / CVE-2026-25528](https://github.com/advisories/GHSA-v34v-rq6j-cj6p)
