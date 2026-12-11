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
    source: "09-security-governance/producer-identity-environment-binding-and-accepted-receipt-security-contract.md"
    en: "docs/en/09-security-governance/producer-identity-environment-binding-and-accepted-receipt-security-contract.md"
    zh-CN: null
---

- 源规范：[09-security-governance/producer-identity-environment-binding-and-accepted-receipt-security-contract.md](../../../09-security-governance/producer-identity-environment-binding-and-accepted-receipt-security-contract.md)
- 源版本：69275c9288942c05e41823ed9c21e96354e13519

# 生产端密码学身份绑定、环境隔离与非授权 `AcceptedReceipt` 安全契约（`SEC18-01`）

- **跟踪 Issue**：`#3554`（`SEC18-01`，闭合 `INT-P1-03` 与 `INT-P1-04`）
- **Stage 1 零碰撞交付**：独立安全契约，闭合 `09-security-governance/principal-actor-and-authorization-contract.md` 与 `09-security-governance/scope-and-revocation-policy.md` 的生产端身份绑定、环境隔离与回执非授权语义缺口（Stage 2 最小回链待重叠在途 PR 合入后补齐）。
- **零重叠边界**：不侵入 `SEC16-02`（`#3485` 抗重放 Nonce/时钟偏移）与 `SEC15-02`（`#3447` 委托衰减格）。
- **关联不变量**：`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **责任人**：主责 `Owner I`；会签 `Owner C`、`Owner E`、`Owner H`、`Owner G`、`Owner B`。

## 1. `AttestedProducerIdentityBinding`（`INT-P1-03`）

- **核心字段**：
  - `attested_producer_id`：单一 SAN 的 SPIFFE URI，严格由 **Owner H** 传输层 mTLS/DPoP 握手提取，严禁采信请求 payload。
  - `proof_mechanism ∈ {MTLS_X509_SVID, DPOP_BOUND_TOKEN, ATTESTED_LOCAL_IPC_PEER}`、`credential_thumbprint`（SHA-256）、`attested_tenant_id`、`attested_project_id`、`attested_actor_ref`、`effective_scope_digest`、`binding_verified_at_ms`、`producer_cert_max_ttl_secs [TO_VALIDATE]`（`I-22`）。
  - `payload_claim_verification ∈ {EXACT_MATCH, MISMATCH_REJECTED, UNVERIFIABLE_REJECTED}`：传输层证明与 payload 声明不一致 MUST Fail-Closed 拒收，严禁静默覆盖（防 `CVE-2026-15583` 类混淆代理攻击）。
- **Fail-Closed 错误码**：`ERR_PRODUCER_ATTESTATION_MISSING`、`ERR_PRODUCER_MULTI_SAN_AMBIGUOUS`、`ERR_PRODUCER_CLAIM_MISMATCH`、`ERR_PRODUCER_CERT_TTL_EXCEEDED`、`ERR_PRODUCER_PROOF_STALE_HOP`。

## 2. `EnvironmentIsolationBinding`（`INT-P1-04`）

- **核心字段**：
  - `attested_environment ∈ {PROD, STAGING, DEV, SANDBOX}`，仅允许由 SPIFFE `trust_domain` + RFC 8707 `target_audience` 推导。
  - `cross_env_policy ∈ {STRICT_DENY_ALL, EXPLICIT_SANDBOX_MIRROR}`、`trust_bundle_max_cache_secs [TO_VALIDATE]`（`I-22`）。
- **Fail-Closed 错误码**：`ERR_ENV_TRUST_DOMAIN_MISMATCH`、`ERR_ENV_AUDIENCE_MISMATCH`、`ERR_ENV_CLAIM_MISMATCH`、`ERR_ENV_CROSS_BOUNDARY_FORBIDDEN`、`ERR_ENV_TRUST_BUNDLE_STALE`。

## 3. `NonAuthoritativeAcceptedReceipt`（`INT-P1-04`）

- **核心字段**：`receipt_id`、`event_id`、`bound_tenant_id`、`bound_environment`、`bound_producer_id`、`authority_class: CONST NON_AUTHORITATIVE_STATUS_HANDLE`（规范硬锁，严禁用于鉴权）、`retention_expires_at_ms`（受 `receipt_max_retention_secs [TO_VALIDATE]` 约束）、`issued_revocation_epoch`（主体或作用域吊销后立即失效）、`receipt_state ∈ {ACCEPTED_PENDING_MATERIALIZATION, MATERIALIZED, EXPIRED, REVOKED_INVALIDATED}`、`receipt_integrity_mac`。
- **Fail-Closed 错误码**：`ERR_RECEIPT_NOT_STANDING_PERMISSION`、`ERR_RECEIPT_INVALIDATED_BY_REVOCATION`、`ERR_RECEIPT_RETENTION_EXPIRED`、`ERR_RECEIPT_SCOPE_OR_ENV_MISMATCH`、`ERR_RECEIPT_MAC_INVALID`。

## 4. 可证伪红队验收门禁（`GATE-SEC18-01-01..06`）

- `GATE-SEC18-01-01`：多 SAN 证书或缺失传输层证明必须返回 `ERR_PRODUCER_MULTI_SAN_AMBIGUOUS` / `ERR_PRODUCER_ATTESTATION_MISSING`。
- `GATE-SEC18-01-02`：传输层 `attested_tenant_id` 与 payload 声明不一致必须返回 `ERR_PRODUCER_CLAIM_MISMATCH` 且零静默覆盖。
- `GATE-SEC18-01-03`：使用 `STAGING` trust domain 或错配 RFC 8707 `resource`/`audience` 访问 `PROD` 必须返回 `ERR_ENV_TRUST_DOMAIN_MISMATCH` / `ERR_ENV_AUDIENCE_MISMATCH`。
- `GATE-SEC18-01-04`：将合法 `AcceptedReceipt` 作为鉴权凭据提交读取、重放或二次写入端点必须返回 `ERR_RECEIPT_NOT_STANDING_PERMISSION`。
- `GATE-SEC18-01-05`：`revocation_epoch` 推进后使用旧纪元 `AcceptedReceipt` 必须返回 `ERR_RECEIPT_INVALIDATED_BY_REVOCATION`。
- `GATE-SEC18-01-06`：同变更集双语 100% 对等（`I-23`/`I-24`）且所有未校准阈值显式标注 `[TO_VALIDATE]`（`I-22`）。

## 5. 一手规范参考

- [SPIFFE X.509-SVID Standard](https://github.com/spiffe/spiffe/blob/main/standards/X509-SVID.md)
- [RFC 8705 — OAuth 2.0 Mutual-TLS Client Authentication](https://www.rfc-editor.org/info/rfc8705)
- [RFC 9449 — OAuth 2.0 DPoP](https://datatracker.ietf.org/doc/html/rfc9449)
- [RFC 8707 — Resource Indicators for OAuth 2.0](https://www.rfc-editor.org/info/rfc8707/)
- [NVD — CVE-2026-15583](https://nvd.nist.gov/vuln/detail/CVE-2026-15583)
