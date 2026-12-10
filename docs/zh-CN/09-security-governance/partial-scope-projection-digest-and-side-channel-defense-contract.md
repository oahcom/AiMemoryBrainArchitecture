---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（候选纯架构增补契约；待 Owner 裁决；不声称运行时实现）"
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
        - "AID-2027-163；候选纯架构增补契约，不声称已获 Owner 规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "已核验与 09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md@8199b75773398ab033010252bb645d8a62307aad 的 1:1 对等。"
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
    canonical_scope: "SEC14-04 Partial-Scope 投影域分离 JCS 摘要、预过滤满页不变量、无状态 AEAD 游标与存在性/时序/MIA 侧信道防御契约"
    canonical_scope_id: "security-governance/partial-scope-projection-digest-and-side-channel-defense-contract"
    canonical_scope_keywords:
      - "partial-scope-projection"
      - "jcs-digest"
      - "aead-cursor"
      - "side-channel"
      - "sec14-04"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md"
---

# Partial-Scope 投影域分离摘要、无状态 AEAD 游标与侧信道防御契约（SEC14-04）

- 源规范：[规范性原文](../../../09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md)
- 源版本：8199b75773398ab033010252bb645d8a62307aad

> **候选纯架构增补契约**：待 Owner 裁决。严格维持 `I-01`–`I-24` 不变量（零 `I-25`、零 `crates/**`）。

## 1. 范围、基线锚点与零碰撞边界

本纯架构增补契约收口 Issue `#3407`（父 Umbrella `#1872`，关联不变量 `I-13`、`I-23`、`I-24`）所追踪的 `SEC14-04` Partial-Scope 投影域分离摘要、防短页泄露无状态 AEAD 游标与抗存在性/时序/预算侧信道缺口。本契约严格维持 24 条既有架构不变量（`I-01`–`I-24`），不新增任何不变量编号，亦不修改 `crates/**`。

- **锚定上游基线**：`09-security-governance/partial-scope-projection-addendum.md`（L51–85）与 `09-security-governance/scope-and-revocation-policy.md`（L92–110）。
- **零碰撞边界**：上游热点文件的机械合入推迟至并发开放 PR 落地后执行；本独立增补契约与所有开放 PR 保持 100% 零文件碰撞。
- **主责 Owner**：Owner I（主责）+ Owner F（运行时检索分页）+ Owner B（投影信封模型）+ Owner G（上下文投影）。

## 2. 威胁模型与侧信道攻击面（OWASP API1 / API3）

1. **规范摘要泄露跨区变更**：若投影复用规范记录的 `memory_version_id` 或全量 `content_digest`，低权限调用方可凭摘要变化推断不可见字段或作用域的存在性与修改。
2. **短页与总数计数泄露（Post-filtering Leak）**：先分页再过滤会产生 `len(items) < page_size` 短页或暴露 `total_count`/`filtered_count`，直接泄露被过滤机密记录的精确条数。
3. **游标篡改与跨主体重放**：明文或可预测分页游标可被篡改以探测越权边界或跨主体重放。
4. **存在性、时序与预算截断侧信道**：`403` 与 `404` 响应差异（CWE-204）、未授权路径与不存在路径的耗时差（CWE-208）以及基于上下文预算截断的成员推断攻击（BudgetLeak MIA）。

## 3. 字段级规范契约

### 3.1 `ScopedProjectionEnvelope` 与有效作用域交集

- **有效作用域法则（`I-13`）**：`effective_scope = AuthoritativePrincipalScopes ∩ RequestedScopeSelector`。客户端选择器仅能 (MUST) 收缩、严禁放大权威主体作用域。
- **强制字段**：
  - `is_canonical`：恒为 `false`（禁止冒充规范全量视图）。
  - `projection_id`：不透明的投影实例标识。
  - `projection_digest`：域分离 RFC 8785 JCS 摘要（见 §3.2）。
  - `items[]`：仅包含已授权的投影条目。
  - `next_cursor`：可选的无状态定长 AEAD 游标（见 §3.3）。
- **明文禁出字段清单**：严禁输出 `memory_version_id`、规范全量 `content_digest`、`total_count`、`filtered_count`、`redacted_count`、`hidden_ref_count`。投影载荷中出现任一禁出字段即构成硬性违约。

### 3.2 域分离投影摘要（RFC 8785 JCS）

```text
projection_digest = "sha256:" || hex(SHA256("aimba:scoped-proj:v1
" || JCS(authorized_subset)))
```

- **前序规范化裁剪**：在进入 RFC 8785 JCS 规范化序列化前，必须 (MUST) 将 `entity_refs`、`relation_refs`、`source_refs`、`provenance_refs` 严格裁剪为**仅授权可见子集**并按字典序确定性排序。对不可见作用域或不可见引用的任何修改，必须 (MUST) 保证低权限主体的 `projection_digest` 比特级不变。

### 3.3 预过滤满页不变量与无状态定长 AEAD 游标

- **满页不变量**：权限过滤必须 (MUST) 下推至发射/分页之前。只要授权结果集尚有剩余条目，所有非尾页必须 (MUST) 严格满足 `len(items) == page_size`（严禁输出因过滤导致的短页）。
- **无状态定长 AEAD 游标**：`next_cursor` 必须 (MUST) 采用定长填充的 AEAD 密文，其关联认证数据（AAD）强制绑定 5 维上下文：
  `(tenant_id, principal_id, effective_scope_hash, query_fingerprint, key_epoch)`。
  任何篡改、过期纪元、跨作用域或跨主体游标均须 (MUST) 统一拒绝，且不得返回差异化预言机错误。

### 3.4 统一响应形状与量化侧信道边界

| 防御维度 | 规范要求 |
| --- | --- |
| 存在性预言机（CWE-204） | 未授权单对象查询与不存在对象查询必须 (MUST) 返回完全一致的 `404`；列表查询返回空集 `[]`。 |
| 时序侧信道（CWE-208） | 恒定形状校验路径；DudeCT 统计检验 Welch's `\|t\| < 4.5`。 |
| BudgetLeak MIA | 红队成员推断攻击 ROC AUC 必须 (MUST) 保持 `<= 0.52`（接近随机猜测）。 |

## 4. 可证伪红队验收门禁（`GATE-SEC-PROJ-01..06`）

| 门禁编号 | 验证场景 | 通过标准 |
| --- | --- | --- |
| `GATE-SEC-PROJ-01` | 投影响应静态/动态禁出字段扫描 | 零出现 `memory_version_id`、`content_digest`、`total_count`、`filtered_count`、`redacted_count`、`hidden_ref_count`；`is_canonical == false` |
| `GATE-SEC-PROJ-02` | 修改不可见作用域字段或不可见 `provenance_refs` | 低权限主体 `projection_digest` 比特级不变 |
| `GATE-SEC-PROJ-03` | 在包含 90% 不可见记录的数据集上分页查询 | 所有非尾页严格满足 `len(items) == page_size`，零计数泄露 |
| `GATE-SEC-PROJ-04` | 将主体 A 的 `next_cursor` 交由主体 B 或翻转 1 bit 重放 | 100% 统一拒绝且无差异化错误预言机 |
| `GATE-SEC-PROJ-05` | 存在性、时序与 BudgetLeak MIA 统计套件测试 | `404`/空集形状一致、Welch's `\|t\| < 4.5`、MIA ROC AUC `<= 0.52` |
| `GATE-SEC-PROJ-06` | 根规范、`docs/en` 与 `docs/zh-CN` 双语对等审计 | 摘要公式、5 维 AAD 绑定字段与统计阈值 100% 一致（`I-23`/`I-24`） |

## 5. 权威参考依据

- OWASP API1:2023（对象级授权失效）与 API3:2023（对象属性级授权失效）
- RFC 8785（JSON 规范化方案 — JCS）
- CWE-204（可观测响应差异）与 CWE-208（可观测时序差异）
