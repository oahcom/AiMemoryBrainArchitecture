---
document_metadata:
  domain: "protocol"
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
        - "Issue #3630 (PG6-03)：Canonical Declaration JCS/I-JSON 规范化、128-bit 幂等键熵值与 Ed25519 域分离回执契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3630（PG6-03）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "RFC 7493 I-JSON / RFC 8785 JCS 规范化、128-bit CSPRNG 幂等键熵下限、Ed25519 域分离回执与 C/H 单路径重放裁决"
    canonical_scope_id: "protocol/canonical-declaration-jcs-receipt-crypto-profile"
    canonical_scope_keywords:
      - "jcs-canonicalization"
      - "idempotency-entropy"
      - "ed25519-receipt"
      - "pg6-03"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
    en: "docs/en/08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
    zh-CN: null
  steward: "Owner H（主责：BMCP 协议）、Owner A、Owner C、Owner D、Owner G、Owner I"
---

# Canonical Declaration JCS/I-JSON 规范化、128-bit 幂等键熵值与 Ed25519 域分离回执契约（`PG6-03`）

- 源规范：[根级完整规范文档](../../../08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md)
- 源文件版本：ff415358dd213a45e71d7772f816df5244ab0cad
- 英文对应：[Canonical Declaration JCS/I-JSON Profile, 128-Bit Idempotency Entropy, and Ed25519 Domain-Separated Receipt Contract](../../en/08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3630` / `PG6-03` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-10`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. JCS/I-JSON 规范化、128-bit 幂等键熵与 Ed25519 域分离回执

- 强制 RFC 7493 I-JSON + RFC 8785 JCS（拒重复键、非 NFC、孤立代理项、`-0.0` 及超 `±(2^53 - 1)` 数值），排除 6 个传输/审计字段，计算 `SHA-256("AIMBA:CANON_DECL:V1\x00" || JCS_BYTES)`。
- 强制 `min_csprng_entropy_bits: 128`（拒原始 UUIDv4/UUIDv7）与 Ed25519 域分离签名上下文（`<= 255 bytes`）。

## 2. 单路径重放裁决与门禁（`GATE-PG6-03-01`..`06`）

- C 与 H 共享唯一权威 `NEW | DUPLICATE | CONFLICT` 管线（`forbid_h_side_bypass_branch: true`、`idempotency_key != message_id`），定义 9 项 `ERR_CANON_REPLAY_*` 错误码及 `GATE-PG6-03-01..06`。
