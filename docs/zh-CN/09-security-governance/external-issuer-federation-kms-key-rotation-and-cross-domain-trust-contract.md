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
    source: "09-security-governance/external-issuer-federation-kms-key-rotation-and-cross-domain-trust-contract.md"
    en: "docs/en/09-security-governance/external-issuer-federation-kms-key-rotation-and-cross-domain-trust-contract.md"
    zh-CN: null
---

- 源规范：[09-security-governance/external-issuer-federation-kms-key-rotation-and-cross-domain-trust-contract.md](../../../09-security-governance/external-issuer-federation-kms-key-rotation-and-cross-domain-trust-contract.md)
- 源版本：8ce5bbb5237658e9d37ece9f3780270a5e2e5e18

# Phase-2 外部签发者联邦、跨域非传递信任与 KMS 密钥轮换契约（`SEC18-02`）

- **跟踪 Issue**：`#3555`（`SEC18-02`，闭合 `DG-OPEN-03`）
- **Stage 1 零碰撞交付**：独立安全契约，闭合 `09-security-governance/README.md`、`09-security-governance/principal-actor-and-authorization-contract.md` 与 `09-security-governance/security-and-identity-overview.md` 中 Phase-2 外部签发者联邦与密钥轮换 `CANDIDATE` 缺口（Stage 2 最小回链待重叠在途 PR 合入后补齐）。
- **零重叠边界**：不侵入 PR `#3483`（Phase-1 静态签名密钥注册表）与 `SEC15-01`（`#3446` 数据面三层 DEK 加密擦除）。
- **关联不变量**：`I-13`、`I-22`、`I-23`、`I-24`。
- **责任人**：主责 `Owner I`；会签 `Owner H`、`Owner B`、`Owner A`、`Owner D`。

## 1. `ExternalIssuerFederationAdmissionContract`

- **租户-签发者强绑定**：强制绑定三元组 `(tenant_id, canonical_issuer_uri, expected_audiences)`，开启 `require_explicit_typ_header: true` 与显式租户声明匹配（防 `CVE-2023-6236` 类多租户缓存混淆）。
- **算法与头字段白名单**：`allowed_algorithms` 仅允许 `EDDSA_ED25519 | ES256 | ES384 | PS256`，硬禁 `none`、`HS*` 及一切内联 `jwk`/`jku`/`x5u`/`x5c` 头字段（防 `CVE-2026-48526` 与 `CVE-2018-0114`）。
- **端点安全策略**：`allow_http_redirects: false`、`deny_private_and_link_local_cidrs: true`、`fetch_timeout_ms [TO_VALIDATE]`、`max_response_bytes [TO_VALIDATE]`、`max_token_ttl_s [TO_VALIDATE]`、`max_clock_skew_s [TO_VALIDATE]`。
- **Fail-Closed 错误码**：`ERR_FED_ISSUER_UNREGISTERED`、`ERR_FED_TENANT_CLAIM_MISMATCH`、`ERR_FED_DISALLOWED_ALG_OR_HEADER`、`ERR_FED_ENDPOINT_SSRF_OR_REDIRECT`、`ERR_FED_PHASE2_DISABLED`。

## 2. `CrossDomainTrustAnchorContract`

- **非传递硬锁**：`transitivity_mode: CONST STRICT_NON_TRANSITIVE`、`max_federation_hops: CONST 1`（严禁 `A -> B -> C` 传递联邦）。
- **约束字段**：`subject_namespace_constraints`、`bound_tenant_ids`、`review_expiry_utc`（受 `max_review_period_days [TO_VALIDATE]` 约束，超期自动隔离拒收）。
- **Fail-Closed 错误码**：`ERR_XDOM_TRANSITIVE_TRUST_FORBIDDEN`、`ERR_XDOM_NAMESPACE_VIOLATION`、`ERR_XDOM_TENANT_NOT_BOUND`、`ERR_XDOM_ANCHOR_EXPIRED_OR_QUARANTINED`。

## 3. `TrustBundleKeyRotationAndEmergencyRevocationContract`

- **单调纪元**：严格单调递增 `bundle_epoch`（严禁回退）。
- **密钥生命周期**：`PRE_ACTIVE_STAGED | ACTIVE_SIGNING | VERIFY_ONLY_OVERLAP | RETIRED_REJECT | COMPROMISED_REVOKED`（区分 NIST SP 800-57 签发期与验签期）。
- **缓存与防放大**：`min_refresh_interval_s [TO_VALIDATE]`、`unknown_kid_negative_cache_ttl_s [TO_VALIDATE]`（防 `CVE-2026-101917` JWKS 放大）、`max_stale_grace_s [TO_VALIDATE]`、`rotation_overlap_min_s [TO_VALIDATE]`。
- **`IssuerRevocationTombstone`**：签名墓碑记录，立即覆盖本地 JWKS/Trust Bundle 缓存 TTL（`propagation_sla_s [TO_VALIDATE]`）。
- **Fail-Closed 错误码**：`ERR_KEY_UNKNOWN_OR_MISSING_KID`、`ERR_KEY_LIFECYCLE_REJECTED`、`ERR_BUNDLE_EPOCH_ROLLBACK_DETECTED`、`ERR_BUNDLE_STALE_GRACE_EXCEEDED`、`ERR_ISSUER_TOMBSTONE_ACTIVE`。

## 4. 可证伪红队验收门禁（`GATE-SEC18-02-01..06`）

- `GATE-SEC18-02-01`：含 `alg: none`、`alg: HS256` 或内联 `jwk`/`jku`/`x5u` 头的 JWT 必须返回 `ERR_FED_DISALLOWED_ALG_OR_HEADER`。
- `GATE-SEC18-02-02`：租户 A 令牌在未绑定租户 B 验证或跨跳传递联邦必须返回 `ERR_FED_TENANT_CLAIM_MISMATCH` / `ERR_XDOM_TRANSITIVE_TRUST_FORBIDDEN`。
- `GATE-SEC18-02-03`：JWKS 端点 302 重定向至内网/IMDS 地址必须返回 `ERR_FED_ENDPOINT_SSRF_OR_REDIRECT`。
- `GATE-SEC18-02-04`：洪泛随机未知 `kid` 必须命中 `unknown_kid_negative_cache_ttl_s` 并返回 `ERR_KEY_UNKNOWN_OR_MISSING_KID`，无上游 JWKS 放大。
- `GATE-SEC18-02-05`：较低 `bundle_epoch` 或已发布墓碑的密钥签名分别返回 `ERR_BUNDLE_EPOCH_ROLLBACK_DETECTED` 与 `ERR_ISSUER_TOMBSTONE_ACTIVE`。
- `GATE-SEC18-02-06`：同变更集双语 100% 对等（`I-23`/`I-24`）且未校准参数均标注 `[TO_VALIDATE]`（`I-22`）。

## 5. 一手规范参考

- [RFC 8725 — JSON Web Token Best Current Practices](https://www.rfc-editor.org/info/rfc8725/)
- [RFC 7517 — JSON Web Key (JWK)](https://www.rfc-editor.org/info/rfc7517/)
- [NIST SP 800-57 Part 1 Rev. 5 — Key Management](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final)
- [OpenID Federation 1.0](https://openid.net/specs/openid-federation-1_0.html)
- [SPIFFE Federation Standard](https://github.com/spiffe/spiffe/blob/main/standards/SPIFFE_Federation.md)
- [NVD — CVE-2026-101917](https://nvd.nist.gov/vuln/detail/CVE-2026-101917)
