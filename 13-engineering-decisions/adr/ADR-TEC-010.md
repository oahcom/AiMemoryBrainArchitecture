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

# ADR-TEC-010：策略引擎、备份加密、防回滚与密钥管理

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`；登记表 §6

## Context

安全治理需在端侧与云端统一细粒度授权、可验证签名规范化、可审计加密擦除与防全机快照回滚。

## Decision

采用 Cedar（CNCF/Rust）策略引擎、RFC 8785 JCS/Ed25519、NIST SP 800-88 Rev.2 DEK Crypto-shredding，以及本地校验 + 独立故障域外部 Witness 的双层防回滚；不假设 Windows/Apple 提供通用应用级 NV Counter API。

## Considered Options

- **否决**：假设 Windows/macOS 普遍可用应用级 TPM NV Counter（现实不可落地）；仅依赖逻辑删除或应用层覆写宣称满足物理擦除。

## Consequences

D/I 权威分离与恢复门禁遵循 `10-storage-consistency/storage-physical-consistency-contract.md` §§6.1–6.3 及 Bug-07 closure；加密粉碎仅在密钥托管与销毁获独立实证后生效，本地 HMAC 不得替代外部 Witness。

## Assumptions

密钥托管优先接入受审 OS Key Store 或独立 KMS；策略评估与撤销检查保持 Fail-Closed。详细的备份/恢复操作规程及恢复验收标准仍是 Owner 负责的开放事项，冻结前 MUST 完成裁定。
