---
document_metadata:
  domain: "protocol"
  role: "design-specification"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Owner ruling #3324 normative addendum; implementation and conformance remain unverified."
    usage_status: "Active"
    modification_status: "Modified"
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
    canonical_scope: "Phase 3.8 H-RJ-HW-01 Fence 状态版本与签发者绑定增补规范（Owner 裁决 #3324）"
    canonical_scope_id: "protocol/phase-3-8-h-rj-hw-01-fence-state-version-issuer-binding-addendum"
    canonical_scope_keywords:
      - "bmcp"
      - "fence-state-version"
      - "issuer-binding"
      - "h-rj-hw-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/phase-3.8-h-rj-hw-01-fence-state-version-issuer-binding-addendum.md"
    en: "docs/en/08-bmcp-protocol/phase-3.8-h-rj-hw-01-fence-state-version-issuer-binding-addendum.md"
    zh-CN: null
---

# Phase 3.8 H-RJ-HW-01 — Fence 状态版本与签发者绑定增补规范（Owner 裁决 #3324）

- 源规范：[08-bmcp-protocol/phase-3.8-h-rj-hw-01-fence-state-version-issuer-binding-addendum.md](../../../08-bmcp-protocol/phase-3.8-h-rj-hw-01-fence-state-version-issuer-binding-addendum.md)
- Source revision: 69e3b26c97b02cb4aeecf6f00548f8ae3bda6fe1
- **文档编号：** `PHASE-3.8-H-RJ-HW-01-FENCE-STATE-VERSION-ISSUER-BINDING-ADDENDUM`
- **状态：** `NORMATIVE ADDENDUM`
- **关联议题：** `#3324`

## 13. 规范 Fence 状态版本与签发者绑定（Owner 裁决 #3324）

每个 forgetFenceCurrentnessProof 必须携带三个强制且独立校验的字段：fence_state_version（匹配 ^(0|[1-9][0-9]*)$ 的规范非负十进制字符串）、issuer_authority_id（D 授权的稳定 Authority 标识）和 issuer_key_id（实际签名 Key 标识）。这三个字段为 H-RJ-HW-01 的目标规范契约字段；其在 `bmcp.recovery-join-1.0.2.schema.json` 中的 JSON Schema 升级将与 `bmcp.h-idempotency-receipt-1.0.0.schema.json`（`H_IDEMPOTENCY_RECEIPT`）一并延后至 Rust `bmcp-protocol` 实施阶段同步落盘，以避免与当前 22/22 Schema 实态矛盾。签发 Authority 与 Key 是独立身份；ledger ID 或 key ID 均不得替代 Authority ID。

每当 Fence 状态变更影响 proof 有效性时，D 必须单调推进 fence_state_version。H 每次使用 proof 时，必须在一次权威 D 状态读取中比较 proof 版本、撤销/替换状态及签发者授权。状态版本不同于 forget_fence_generation 及其 high-water；二者不得互相替代或跨 namespace 比较。版本不匹配，或 generation 较低/被新 Fence 替换且未明确撤销，判定为 STALE；字段缺失或格式非法、明确绑定冲突、Fence 明确撤销、Authority/Key 授权撤销，判定为 INVALID；权威状态不可用或矛盾，判定为 UNKNOWN。禁止将 STALE 折叠为 INVALID；STALE/UNKNOWN proof 均不得授权披露。

只要 Fence 状态版本仍 current 且旧 Key 未被追溯撤销，正常 Key 轮换不得使历史 proof 失效。Authority 级撤销会独立于 Key 状态使所有依赖该 Authority 的 proof 失效。Key 级与 Authority 级撤销必须分别求值。这些字段仅提供结构性身份/版本绑定；Schema 校验不认证 D 签名，也不建立 currentness。
