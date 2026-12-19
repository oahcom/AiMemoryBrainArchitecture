---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "AID-2027-150；仅记录 SEC13-02 (#3382) 与 SEC13-06 (#3385) 的零碰撞增补规范，不声明规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "仅记录 Pure-Arch 候选增补契约；尚未证明实现、远程 CI 或 Owner 批准。"
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "闭合 DG-OPEN-03 (#3382) 的独立 Phase-2 外部联邦与自动化 KMS 密钥轮换增补契约。"
    canonical_scope_id: "security-governance/phase2-federation-and-kms-rotation-contract"
    canonical_scope_keywords:
      - federation
      - kms
      - key-rotation
      - dg-open-03
      - phase-2
      - non-transitive-trust
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase2-federation-and-kms-rotation-contract.md"
---
# Phase-2 外部身份联邦与自动化 KMS 密钥轮换状态机契约

- 源规范：[规范性原文](../../../09-security-governance/phase2-federation-and-kms-rotation-contract.md)
- 源版本: 3585283076a5547cc9e681dda1294f551c896108

> **范围与隔离声明**：本文为闭合 `DG-OPEN-03`（`09-security-governance/README.md`）及 Issue `#3382`（SEC13-02）的独立 **Phase-2 扩展（零 Phase-1 反流）**增补规范。本文与 `#3333`（SEC12-05）及 `#3243` 严格正交，零 `crates/**` 与 CI 修改，严格保持 24 条规范不变量（`I-01`–`I-24`），不新增第 25 条不变量。

## 1. 权威基线与缺口闭合

- **基线锚点**：`09-security-governance/security-and-identity-overview.md`、`09-security-governance/principal-actor-and-authorization-contract.md` 与 `09-security-governance/README.md`（`DG-OPEN-03`：External federation and key rotation，Phase-2 Candidate）。
- **外部一手权威对标**：
  - 跨域工作负载联邦与令牌交换：SPIFFE Federation Spec、RFC 8693（OAuth 2.0 Token Exchange）、IETF `draft-mw-spice-actor-chain`。
  - OIDC 防碰撞与防混淆代理人：OpenID Connect Core 1.0、RFC 9700、Google Cloud Workload Identity Federation Best Practices。
  - 密钥生命周期与自动化轮换：NIST SP 800-57 Part 1 Rev. 5、AWS KMS Automatic Rotation、HashiCorp Vault Transit API。

## 2. Phase-2 外部联邦信任锚与非传递映射契约（`P2-FED-01..06`）

1. **`P2-FED-01`（零 Phase-1 反流与默认关闭）**：当 `federation_enabled = false`（Phase-1 默认态）时，运行时 MUST 无条件拒绝所有外部 `iss` 凭证，且保持零外网依赖。
2. **`P2-FED-02`（钉扎信任锚注册表）**：启用联邦后，外部签发者 MUST 仅通过 `FederatedTrustAnchorRegistry` 解析，严格钉扎 `trust_domain_id`、`canonical_iss`、`bundle_endpoint_uri`、`allowed_algorithms`、`max_bundle_staleness_sec <= 3600` 与 `tenant_scope_binding`。
3. **`P2-FED-03`（防碰撞复合主标识）**：联邦身份 MUST 映射为 `fed::<trust_domain_id>::<sha256(canonical_iss)>::<sub_opaque>`，与 Phase-1 `local::...` 命名空间严格互斥；MUST NOT 直接映射裸 `sub` 或 `email` 声明。
4. **`P2-FED-04`（受众钉扎）**：每个入站联邦令牌 MUST 通过目标服务标识符的精确 `aud` 钉扎校验；禁止通配符或跨租户 `aud` 接收。
5. **`P2-FED-05`（非传递信任与边界 STS 重签发）**：联邦信任具有非传递性（默认 `max_federation_hops = 1`）。边界 STS MUST 将外部凭证交换为短生命周期内部令牌（`ttl <= 900s`），且 MUST NOT 盲信外部嵌套 `act` 委托链。
6. **`P2-FED-06`（单域故障隔离）**：单个 Trust Anchor 束过期、失联或吊销 MUST 仅对该 `trust_domain_id` 触发 Fail-Closed，MUST NOT 降级或阻塞 Phase-1 `local::...` 本地主体。

## 3. 自动化 KMS 密钥轮换状态机（`P2-KMS-01..06`）

| 状态 | 允许操作 | 允许转换 |
|---|---|---|
| `Pre-Active` | 已预置，禁止签名与加密 | `Active`、`Emergency-Revoked` |
| `Active` | 签名、加密、验签、解密 | `Decrypt-Only Grace`、`Emergency-Revoked` |
| `Decrypt-Only Grace` | 仅限对既有密文验签与解密 | `Retired`、`Emergency-Revoked` |
| `Retired` | 已停用；保留元数据用于审计血缘 | 无（终态） |
| `Emergency-Revoked` | 立即阻断全部签名/加密/验签/解密 | 无（终态） |

1. **`P2-KMS-01`（单活密钥不变量）**：同一 `key_family` 在任意时刻至多 MAY 有 1 个版本处于 `Active` 状态。
2. **`P2-KMS-02`（单调切流）**：新密钥版本切换至 `Active` 时 MUST 原子推进 `min_sign_or_encrypt_version`，消除双活签发窗口与降级重放。
3. **`P2-KMS-03`（宽限期禁写）**：处于 `Decrypt-Only Grace` 的密钥 MUST NOT 签发新签名或加密新载荷。
4. **`P2-KMS-04`（紧急撤销越权覆盖）**：`Emergency-Revoked` MUST 绕过剩余 TTL 与宽限期，并原子递增单调 `revocation_epoch`。
5. **`P2-KMS-05`（分区失联 Fail-Closed）**：任意节点与控制面撤销状态同步失联超过 `max_revocation_staleness_sec <= 30` 时，MUST 对受影响密钥族执行 Fail-Closed。
6. **`P2-KMS-06`（可审计性）**：每次状态转换 MUST 产生不可变治理审计记录，绑定 `key_family`、`key_version`、`revocation_epoch` 与 `actor_principal`。

## 4. 可证伪红队安全验收门禁（`RT-SEC13-01..08`）

| 门禁 ID | 验证目标 | 预期 Fail-Closed 结果 |
|---|---|---|
| `RT-SEC13-01` | Phase-1 零污染隔离（`federation_enabled = false`） | 100% 拒绝外部 `iss`；0 次外网调用 |
| `RT-SEC13-02` | 混淆代理人 / `aud` 漂移 | `aud` 不匹配令牌在 STS 交换前被拒绝 |
| `RT-SEC13-03` | 跨 IdP `sub` 碰撞 | 生成互异 `fed::...` 标识；与 `local::...` 零碰撞 |
| `RT-SEC13-04` | 多跳传递 `act` 放大 | `max_federation_hops = 1` 拒绝外部嵌套 `act` 链 |
| `RT-SEC13-05` | 轮换窗口旧密钥写入 | `Decrypt-Only Grace` 发起的写入/签名被拒绝 |
| `RT-SEC13-06` | 超宽限期解密尝试 | `Retired` 密钥解密被阻断 |
| `RT-SEC13-07` | 紧急撤销网络分区（`> 30s`） | 违反 `max_revocation_staleness_sec` 的分区节点 Fail-Closed |
| `RT-SEC13-08` | 单 Trust Bundle 过期（`> 3600s`） | 受影响 `trust_domain_id` Fail-Closed；Phase-1 本地认证零波及 |
