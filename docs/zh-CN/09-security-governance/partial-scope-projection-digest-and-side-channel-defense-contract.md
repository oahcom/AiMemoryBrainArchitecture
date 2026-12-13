---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Security Governance) with Owner B, Owner F, and Owner G"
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
        - "14-ai-development/work-items/AID-2027-158/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 pure-architecture specification; runtime implementation and red-team gates are not yet verified."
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
    canonical_status: Candidate
    canonical_scope: "SEC14-04 Partial-Scope 投影域分离摘要、无状态 AEAD 游标与抗存在性/时序侧信道契约中文规范镜像"
    canonical_scope_id: "security-governance/partial-scope-projection-digest-and-side-channel-defense-contract"
    canonical_scope_keywords:
      - partial-scope
      - projection-digest
      - jcs-domain-separation
      - aead-cursor
      - side-channel-defense
      - budgetleak-mia
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md"
    en: "docs/en/09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md"
---

# Partial-Scope 投影域分离摘要、无状态 AEAD 游标与抗侧信道防御契约（SEC14-04）

- 源规范：[规范性原文](../../../09-security-governance/partial-scope-projection-digest-and-side-channel-defense-contract.md)
- 源版本: bebeb43990f3dec3abce515551d3fafb61f8a274

## 1. 范围、锚定基线与非目标

本 Stage 1 纯架构规范用于收口 `09-security-governance/partial-scope-projection-addendum.md`（L51-85）与 `09-security-governance/scope-and-revocation-policy.md`（L92-110）遗留的四类可实测侧信道与对象属性越权缺口，严格守护不变量 `I-13`（显式 Scope 与权限隔离）及 `I-23`/`I-24`（双语语义对等）。本规范不修改 `crates/**`、运行时源码或 CI 脚本，亦不在规范性线协议与验收契约之外冻结特定语言的内部数据布局。

## 2. `ScopedProjectionEnvelope` 与有效作用域交集

每次 Partial-Scope 读取必须（MUST）严格按 `effective_scope = AuthoritativePrincipalScopes ∩ RequestedScopeSelector` 计算有效作用域；客户端传入的选择器可以（MAY）缩小可见范围，严禁（MUST NOT）突破 Owner I 权威授权集放大权限。每个返回的 `ScopedProjectionEnvelope` 必须（MUST）包含恒为 `false` 的 `is_canonical`、不透明 `projection_id`、`projection_digest`、`items[]` 以及可选的 `next_cursor`。

Partial-Scope 投影信封在任意嵌套层级均严禁（MUST NOT）暴露 `memory_version_id`、规范全量 `content_digest`、`total_count`、`filtered_count`、`redacted_count` 或 `hidden_ref_count`。任何包含禁出字段或 `is_canonical != false` 的响应均违反 `I-13`，必须（MUST）在序列化前按 Fail-Closed 原则拒绝。

## 3. 域分离投影摘要（RFC 8785 JCS）

投影摘要必须（MUST）仅基于已授权可见子集并通过域分离公式计算：

```text
projection_digest = "sha256:" || hex(SHA256("aimba:scoped-proj:v1\n" || JCS(authorized_subset)))
```

在进入 RFC 8785 JSON 规范化方案（JCS）序列化之前，生成方必须（MUST）将 `entity_refs`、`relation_refs`、`source_refs` 与 `provenance_refs` 严格裁剪为独立授权的可见引用子集，并必须（MUST）对各引用数组按字典序确定性排序。修改不可见作用域字段或无权访问的溯源引用严禁（MUST NOT）导致 `projection_digest` 发生变化。

## 4. 预过滤满页不变量与无状态定长 AEAD 游标

权限过滤必须（MUST）下推至分页与候选发射之前执行，严禁（MUST NOT）采用先分页切片再事后过滤的模式。只要当前页之后仍有剩余已授权条目，所有非尾页必须（MUST）严格满足 `len(items) == page_size`，杜绝隐藏记录引发短页基数泄露。

分页续传必须（MUST）在 `next_cursor` 中使用无状态、定长填充的 AEAD 密文，具备单次加密唯一 nonce、载荷解码前认证标签校验、显式 `expires_at` TTL 与有界宽限期 `key_epoch` 轮换（过期即 Fail-Closed），其关联数据（AAD）必须（MUST）强制绑定 `(tenant_id, principal_id, effective_scope_hash, query_fingerprint, key_epoch)`。在有效 `key_epoch` 与 TTL 内，无状态同主体幂等分页复用可以（MAY）发生；需要严格一次性游标消费的部署必须（MUST）维护有界服务端消费状态。任何遭篡改、过期、密钥纪元过期、跨作用域或跨主体提交的 `next_cursor` 必须（MUST）以单一统一错误码 Fail-Closed 拒绝，严禁（MUST NOT）输出差异化神谕错误细节。

## 5. 统一响应形状、量化侧信道边界与状态机

未授权单对象读取与不存在对象读取必须（MUST）返回完全一致的 `404` 状态码、错误码、响应体模式与等长错误信封字节长度，未授权或空列表查询必须（MUST）返回等长空 `items: []` 信封，且序列化响应必须（MUST）应用有界响应长度分桶或填充，使信封大小严禁（MUST NOT）泄露隐藏基数或字段长度（消除 CWE-204 响应差异）。未授权路径与不存在路径的执行耗时在 DudeCT 统计检验下必须（MUST）满足 Welch's `|t| < 4.5`（防 CWE-208）。上下文预算截断必须（MUST）仅作用于预过滤后的已授权子集，使 BudgetLeak 成员推断攻击（MIA）红队评测的 ROC AUC `<= 0.52`。

| 状态 | 进入前置条件 | 规范性状态迁移 | Fail-Closed 退出 |
|---|---|---|---|
| `UNVALIDATED` | 原始请求与主体上下文 | 计算 `AuthoritativePrincipalScopes ∩ RequestedScopeSelector` | `REJECTED_UNIFORM_404` |
| `SCOPE_INTERSECTED` | 已验证 `effective_scope` 与游标 AAD | 拒绝遭篡改、过期或跨主体/跨作用域重放游标（启用有界消费状态时亦拒绝同主体重放游标）；否则下推预过滤 | `REJECTED_CURSOR_INVALID` |
| `PRE_FILTERED` | 已授权子集就绪 | 非尾页填满 `page_size`；仅在预过滤后执行预算截断 | `REJECTED_UNIFORM_404` |
| `CANONICALIZED` | 引用已裁剪排序且生成 `JCS(authorized_subset)` | 计算域分离 `projection_digest` | `REJECTED_UNIFORM_404` |
| `ENVELOPE_EMITTED` | 通过禁出字段扫描且 `is_canonical: false` | 发射统一信封或 `items: []` | `REJECTED_UNIFORM_404` |

## 6. 可证伪红队验收门禁（`GATE-SEC-PROJ-01..06`）

| 门禁编号 | 核验目标 | 可证伪通过标准 |
|---|---|---|
| `GATE-SEC-PROJ-01` | 禁出字段静态/动态扫描 | 零出现 `memory_version_id`、`content_digest`、`total_count`、`filtered_count`、`redacted_count`、`hidden_ref_count`；且 `is_canonical === false`。 |
| `GATE-SEC-PROJ-02` | 摘要不可区分性 | 修改不可见作用域字段或不可见 `provenance_refs` 后，低权限主体的 `projection_digest` 保持比特级不变。 |
| `GATE-SEC-PROJ-03` | 满页不变量 | 在含 90% 不可见记录的数据集上分页查询，全部非尾页满足 `len(items) == page_size` 且无计数泄露。 |
| `GATE-SEC-PROJ-04` | AEAD 游标防篡改与跨主体/跨作用域重放防御 | 跨主体/跨作用域重放、过期游标/密钥纪元或翻转 1 bit 密文/AAD 时 100% 拒绝，且返回完全一致的无差异错误（启用有界消费状态时同步验证同主体防重放）。 |
| `GATE-SEC-PROJ-05` | 存在性、时序与 MIA 量化边界 | `404`/空集形状完全一致；DudeCT Welch's `|t| < 4.5`；BudgetLeak MIA ROC AUC `<= 0.52`。 |
| `GATE-SEC-PROJ-06` | 双语规范对等 | `docs/en` 与 `docs/zh-CN` 在摘要公式、AAD 元组、禁出字段与统计阈值上 100% 一致（`I-23`/`I-24`）。 |

## 7. 权威一手参考证据

- OWASP API1:2023（对象级授权失效）与 OWASP API3:2023（对象属性级授权失效）
- RFC 8785（JSON 规范化方案 JCS）、RFC 9380（域分离）与 NIST 域分离术语表
- Zanzibar（USENIX ATC '19）与 OpenFGA Search with Permissions
- RFC 9110（HTTP 语义 403 与 404）、CWE-204、CWE-208、arXiv:2410.20142v1 与 arXiv:2511.12043v1（BudgetLeak MIA）
