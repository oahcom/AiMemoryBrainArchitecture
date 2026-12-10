---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Owner H (BMCP Protocol) / Owner A (Architecture Governance)"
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
        - "Issue #3399 (PG3-04): 协议退役四证因果状态机、LegacyCompatGrant 防扩散与 Canonical Current 单活槽位隔离路由契约"
        - "08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "纯架构规范契约（PG3-04）中文镜像；运行时一致性与密码学验签尚未实现。"
    usage_status: Active
    modification_status: Unchanged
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
    source: "08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md"
    en: "docs/en/08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md"
    zh-CN: null
---

- Source: [规范源文档](../../../08-bmcp-protocol/protocol-slot-promotion-drain-proof-and-compat-grant-contract.md)
- Source revision: 201f00963e633684d5085e69d2d4a7fdcba46f64

# 协议退役四证因果状态机、`LegacyCompatGrant` 防扩散与 `Canonical Current` 单活槽位隔离路由契约

## 1. 规范范围与权威标准对标

本契约（Issue `#3399` / `PG3-04`）将 `08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md` 中的退役四项前提与 `08-bmcp-protocol/version-release-policy.yaml` 的槽位晋升字段化。由 **Owner H** 主责、**Owner A** 联签，严守 24 条不变量上限（`I-01..I-24`），通过 `verification_envelope_ref` 与 `PG2-03`（`#3366`）验签解耦，并对标 **RFC 9745**（`Deprecation`）、**RFC 8594**（`Sunset`）、**Kubernetes API 弃用与优雅排空**、**Buf / Protobuf 永久 `reserved`** 及 **TUF / Sigstore**（单调 `slot_epoch`、`expires_at_utc`、阈值多签）。

## 2. 退役四证因果状态机

状态迁移必须严格线性推进、严禁跳态：`Active -> Deprecated -> Draining -> Quiescent -> WindowClosed -> Superseded`。

| 证明对象 | 强制字段与因果谓词 |
| --- | --- |
| `AdmissionCloseFence` | `gateway_ack_ratio == 1.0`；`readiness_probe_degraded_at_utc <= enforced_at_utc`。 |
| `ZeroInFlightDrainProof` | 5 项在途水位（短请求、会话、租约、watch、兼容授权调用）在静默窗口（常规 `>= 300s` / 紧急 `>= 60s`）内持续全为 `0`。 |
| `CompatibilityWindowClosureProof` | `closed_at_utc >= sunset_at_utc`；`active_compat_grants_remaining == 0`。 |
| `EquivalenceEvidenceRef` | `compatibility_tier`、`reserved_slot_audit_passed: true`、`storage_decode_preserved: true`、`verification_envelope_ref`；当 `cryptographic_verification == NOT_IMPLEMENTED` 时诚实声明 `unsigned_audit_marker: true`。 |

## 3. `LegacyCompatGrant` 与 `ProtocolSlotRegistry` 硬约束

- **精确白名单与有界不可续期**：`caller_identities`、`tenant_ids`、`allowed_operations` 严禁通配符 `*`；`max_ttl_hours <= 720`（30 天）且 `<= sunset_at_utc`；恒定 `renewable: false`、禁止链式重签；须 `Owner H + Owner A` 2-of-2 审批。
- **单调时钟与吊销 Fail-Closed**：到期按本地单调时钟 Fail-Closed；吊销传播 SLA `<= 60s`，超时同步 Fail-Closed。
- **单活槽位隔离路由**：单调 `slot_epoch` 与 30 天 `expires_at_utc`；`CANONICAL_CURRENT`（`NOT_DECLARED -> DECLARED_SINGLE_ACTIVE`）严格单活且 `validator_authority_id` 与 `PHASE1_BASELINE (1.2.17)` 严格不相交；强制 `single_authority_dispatch: true`、`cross_slot_fallback_allowed: false`、`implicit_version_negotiation_allowed: false`；离线退役仅关在线准入并保留 `HISTORICAL_STORAGE_DECODE`。

## 4. 可证伪验收门禁（`GATE-BMCP-LIFE-01..06`）

- `GATE-BMCP-LIFE-01`：四证齐全、严格时间偏序与 `gateway_ack_ratio == 1.0` 校验。
- `GATE-BMCP-LIFE-02`：5 项在途水位全 0 与完整静默窗口时长（`>= 300s` / `>= 60s`）校验。
- `GATE-BMCP-LIFE-03`：`sunset` 截止、0 剩余授权、`reserved` 审计与历史解码保留校验。
- `GATE-BMCP-LIFE-04`：`LegacyCompatGrant` 禁通配符、`<= 720h` TTL、不可续期与 60s 吊销 Fail-Closed 校验。
- `GATE-BMCP-LIFE-05`：单调 `slot_epoch`、单活不相交校验器与禁跨槽回退校验。
- `GATE-BMCP-LIFE-06`：未实现验签期诚实声明 `unsigned_audit_marker: true`、双语同步、严守 24 条不变量上限且零 PR 碰撞。
