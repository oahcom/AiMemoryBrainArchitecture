---
document_metadata:
  domain: "security-governance"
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
        - "Issue #3407 (SEC14-04)：Partial-Scope 投影域分离摘要、防短页泄露无状态 AEAD 游标与抗存在性/时序侧信道契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3407（SEC14-04）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "Partial-Scope 投影域分离摘要、无状态定长 AEAD 游标、预过滤满页不变量与抗存在性/时序/BudgetLeak MIA 侧信道防御"
    canonical_scope_id: "security-governance/partial-scope-projection-digest-side-channel-defense"
    canonical_scope_keywords:
      - "security-governance"
      - "partial-scope-projection"
      - "aead-cursor"
      - "side-channel-defense"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md"
    en: "docs/en/09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md"
    zh-CN: null
  steward: "Owner I（安全治理主责）、Owner F（运行时检索分页）、Owner B（投影信封模型）、Owner G（上下文投影）"
---

# Partial-Scope 投影域分离摘要、防短页泄露无状态 AEAD 游标与抗存在性/时序侧信道契约（`SEC14-04`）

- 源规范：[根级完整规范文档](../../../09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md)
- 源文件版本：3c0c9d9438ab44322223f2e19cdb75a19b1798f3
- 英文对应：[Partial-Scope Projection Domain-Separated Digest, Stateless AEAD Cursor, and Side-Channel Defense Contract](../../en/09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3407` / `SEC14-04` 的 Pure-Arch 规范契约；严格绑定既有 `I-13` 与 `GOV-DOC-001`/`GOV-DOC-002`，严禁新增 `I-25`）。

## 1. `ScopedProjectionEnvelope` 与域分离投影摘要

- **有效作用域交集（`I-13`）**：强制计算 `effective_scope = AuthoritativePrincipalScopes ∩ RequestedScopeSelector`，严禁客户端请求放大权限。
- **必选与禁出字段**：必须输出 `is_canonical: false`（恒假）、不透明 `projection_id`、`projection_digest`、`items[]` 与可选 `next_cursor`；明文严禁出现 `memory_version_id`、规范全量 `content_digest`、`total_count`、`filtered_count`、`redacted_count` 与 `hidden_ref_count`。
- **域分离摘要公式（RFC 8785 JCS）**：`projection_digest = "sha256:" || hex(SHA256("aimba:scoped-proj:v1\n" || JCS(authorized_subset)))`。进入 JCS 序列化前，必须将 `entity_refs`、`relation_refs`、`source_refs` 与 `provenance_refs` 严格裁剪为仅可见授权子集并按字典序确定性排序。

## 2. 预过滤满页不变量、无状态 AEAD 游标与量化侧信道边界

- **预过滤满页不变量**：权限过滤必须下推至分页发射前；只要授权结果集仍有剩余条目，所有非尾页必须严格满足 `len(items) == page_size`，杜绝短页计数泄露。
- **无状态定长 AEAD 游标**：`next_cursor` 采用无状态定长填充 AEAD 密文，AAD 强制绑定 `(tenant_id, principal_id, effective_scope_hash, query_fingerprint, key_epoch)`；跨主体、跨作用域或篡改 1 bit 的游标一律以无差异错误形态拒绝。
- **量化侧信道防线**：未授权单对象查询与不存在对象返回完全一致的 `404`（列表查询返回空集 `[]`，消除 RFC 9110 / CWE-204 响应差异）；时序侧信道满足 Welch's `|t| < 4.5`（CWE-208 / DudeCT）；预算成员推断（BudgetLeak MIA）红队 ROC AUC 满足 `<= 0.52`。

## 3. 可证伪红队与 CI 验收门禁（`GATE-SEC-PROJ-01`..`06`）

- `GATE-SEC-PROJ-01`：响应出现任一禁出字段或 `is_canonical != false` 立即失败。
- `GATE-SEC-PROJ-02`：修改不可见作用域字段或不可见 `provenance_refs` 后，低权限主体的 `projection_digest` 保持比特级不变。
- `GATE-SEC-PROJ-03`：在含 90% 不可见记录的数据集上分页，所有非尾页严格满足 `len(items) == page_size` 且无计数泄露。
- `GATE-SEC-PROJ-04`：跨主体重放或篡改 1 bit `next_cursor` 时 100% 拒绝且错误形态一致。
- `GATE-SEC-PROJ-05`：验证 `404`/空集形状一致、Welch's `|t| < 4.5` 与 BudgetLeak MIA ROC AUC `<= 0.52`。
- `GATE-SEC-PROJ-06`：验证 `docs/en` 与 `docs/zh-CN` 摘要公式、AAD 绑定字段与统计阈值 100% 一致（`GOV-DOC-001`/`GOV-DOC-002`）。
