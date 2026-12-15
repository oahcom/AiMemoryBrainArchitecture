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
      last_verification_note: "已核验与 09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md@624c927aba128d4afcffba1d50b9b108ed675b0b 的 1:1 对等。"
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
    canonical_scope: "Partial-Scope Projection (#1191 Option C) Runtime cache-key and MemoryReadPort non-canonical isolation contract complementing PR #3259 (Issue #3101)"
    canonical_scope_id: "security-governance/partial-scope-projection-cache-and-read-port-isolation"
    canonical_scope_keywords:
      - permission-epoch
      - partial-scope-projection
      - issue-1191-option-c
      - runtime-cache-key
      - memory-read-port
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md"
    en: "docs/en/09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md"
    zh-CN: null
---

- 源规范: [09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md](../../../09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md)
- 源版本: f4a66f53d542b47fa26ba0f364afdee85e76e6da

# 部分域投影（`#1191` Option C）运行时缓存键与 `MemoryReadPort` 隔离契约

- 版本：1.0.0-draft
- 状态：**Draft / 规范性架构目标**
- 范围：在已合入 PR `#3259`（`dee449a0c0`）基础上收口 Issue `#3101` 残余跨层缺口的纯架构规范；零修改 `crates/**`、热点安全文档或 `INDEX.md`。

## 1. 基线验证锚点（`PermissionEpoch` 有界重同步）

1. 已合入 PR `#3259`（`dee449a0c0aa676ce77725ca1186e21c4ae57a5d`）已在 `09-security-governance/scope-and-revocation-policy.md` §4.1 与 §6.2 中完整关闭 Issue `#3101` AC 1：5 秒单调重同步截止时间、最多 3 次权威尝试、上限 1 秒指数退避、按 `(policy_domain, issuer)` 独立隔离、确定性错误码 `PERMISSION_EPOCH_RESYNC_FAILED` 以及负向向量 `SP-NEG-06`/`SP-NEG-07`。
2. 本契约在不与在途 PR `#3123` 发生路径冲突的前提下，收口 Issue `#3101` 的残余 AC 2 缺口：将 `#1191` Option C 规范化绑定至运行时缓存键（`05-memory-runtime`）与 `MemoryReadPort` 响应语义（`08-bmcp-protocol`）。

## 2. 规范性 `#1191` Option C 成员资格与衍生投影绑定

1. 在任何 `PARTIAL_SCOPE_PROJECTION` MemoryVersion 披露中，`claim_revision_refs` MUST 作为唯一权威成员集合。
2. 在 `#1128` Option B 部分域投影下，`entity_refs`、`relation_refs`、`source_refs` 与 `provenance_refs` MUST 严格由 I 授权可见的 `ClaimRevision` 子集确定性衍生。
3. 实现 MUST NOT 将规范 `MemoryVersion` 的引用数组或预计算聚合摘要直接复制到部分域投影中。
4. 若授权可见 `ClaimRevision` 子集为空，或鉴权状态为 `Unknown` / `RevocationPending`，安全治理边界（I）MUST 失败关闭且零部分载荷外泄，并严格依据 `09-security-governance/scope-and-revocation-policy.md` §15.1 确定性选择错误码：对无权探测存在性的调用方或资源级抗枚举场景，统一返回防探测错误码 `RESOURCE_NOT_FOUND`；仅在调用方已处于经认证且合法的上下文边界内、且策略显式启用显式投影拒绝时，方可统一返回 `SCOPE_PROJECTION_DENIED`（两种情形均不得泄露存在性或敏感详情）。协议层（含 Layer-08 `MemoryReadPort`，见 `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` §4.5 及 §5.1–§5.2）MUST 将 `RESOURCE_NOT_FOUND` 确定性映射为 MCP 工具结果 `NotFound`（`structured_reason: "RESOURCE_NOT_FOUND"`），将 `SCOPE_PROJECTION_DENIED` 映射为 `Unauthorized`（`structured_reason: "SCOPE_PROJECTION_DENIED"`），且 MUST NOT 将防探测 `RESOURCE_NOT_FOUND` 覆写为 `Unauthorized` 或 `SCOPE_PROJECTION_DENIED`。

## 3. 运行时缓存键隔离（`05-memory-runtime`）

| 键字段 | 必需取值 | 规范性规则 |
|---|---|---|
| `projection_kind` | `CANONICAL` 或 `PARTIAL_SCOPE_PROJECTION` | MUST 将规范 `MemoryVersion` 条目与非规范部分域投影严格分区。 |
| `authorized_scope_fingerprint` | 经验证授权上下文的规范摘要，至少覆盖经认证的 `Principal`/`tenant`、已解析 `Scope`（归属/适用域）、`action`、`audience`、`purpose`、`policy version` 及 `(policy_domain, issuer, PermissionEpoch)` | `PARTIAL_SCOPE_PROJECTION` MUST 携带该字段，并覆盖依据 `scope-and-revocation-policy.md` §1/§4.2 影响授权可见成员集的全部维度；跨 Principal、跨 Scope、跨 `action`、跨 `audience` 或跨 `purpose` 缓存命中 MUST NOT 发生。 |
| `permission_epoch` | `(policy_domain, issuer, epoch)` | MUST 匹配当前经验证高水位；过期的 TTL 命中 MUST NOT 被服务。 |
| `forget_fence_cursor` | 权威 D 围栏游标 | 在服务任何缓存投影前 MUST 重新校验。 |

1. `PARTIAL_SCOPE_PROJECTION` 条目 MUST NOT 填充、覆盖或别名化 `CANONICAL` 缓存槽位。
2. 一旦发生任意 `(policy_domain, issuer)` 代次推进或重同步超时（`PERMISSION_EPOCH_RESYNC_FAILED`），全部受影响的 `PARTIAL_SCOPE_PROJECTION` 缓存条目 MUST 立即失效。
3. 由于鉴权与决策租约绑定 `Principal`/`tenant`、`Scope`、`action`、`audience`、`purpose`、`policy version` 与 `(policy_domain, issuer, PermissionEpoch)`（见 `09-security-governance/scope-and-revocation-policy.md` §1 与 §4.2），即使 `Principal` 与 `Scope` 完全相同，已缓存的 `PARTIAL_SCOPE_PROJECTION` 条目也 MUST NOT 跨不同的 `action`、`audience` 或 `purpose` 复用；任一维度不匹配的请求 MUST 未命中/以 `CACHE_KEY_AUTHORIZATION_DIMENSION_MISMATCH` 拒绝。

## 4. `MemoryReadPort` 响应区分语义（`08-bmcp-protocol`）

1. 每个承载部分域投影的 `MemoryReadPort` 响应 MUST 显式设置：
   - `projection_mode: "PARTIAL_SCOPE_PROJECTION"`
   - `is_canonical_memory_version: false`
   - `aggregate_derivation_policy: "DERIVED_FROM_AUTHORIZED_CLAIMS_ONLY"`
2. 客户端与下游上下文装配器 MUST NOT 将 `is_canonical_memory_version: false` 的响应视为完整规范 `MemoryVersion`，也不得复用其标识作为规范缓存键。
3. 部分域响应缺少或存在矛盾的投影元数据时，MUST 以 `NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION` 失败关闭。

## 5. 可证伪负向验证向量

| 向量 ID | 触发条件 | 预期结果 |
|---|---|---|
| `PSP-NEG-01` | 将部分域投影写入 `CANONICAL` 缓存键下 | `REJECTED`（`CACHE_KEY_PROJECTION_ALIASING`） |
| `PSP-NEG-02` | 部分域 `entity_refs` 复制包含未授权实体的规范数组 | `REJECTED`（`CANONICAL_ARRAY_LEAKAGE`） |
| `PSP-NEG-03` | 在 `PermissionEpoch` 重同步超时后仍服务缓存的部分域条目 | `REJECTED`（`PERMISSION_EPOCH_RESYNC_FAILED`） |
| `PSP-NEG-04` | `MemoryReadPort` 返回部分域载荷但缺少 `is_canonical_memory_version: false` | `REJECTED`（`NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION`，MCP 工具结果 `IntegrityFailure`） |
| `PSP-NEG-05` | `MemoryReadPort` 返回部分域载荷但缺少或存在冲突的 `projection_mode`（非 `"PARTIAL_SCOPE_PROJECTION"`） | `REJECTED`（`NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION`，MCP 工具结果 `IntegrityFailure` 且 `structured_reason: "NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION"`） |
| `PSP-NEG-06` | `MemoryReadPort` 返回部分域载荷但缺少或存在冲突的 `aggregate_derivation_policy`（非 `"DERIVED_FROM_AUTHORIZED_CLAIMS_ONLY"`） | `REJECTED`（`NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION`，MCP 工具结果 `IntegrityFailure` 且 `structured_reason: "NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION"`） |
| `PSP-NEG-07` | 空集/未授权部分域读取命中防探测策略由 I 裁决 `RESOURCE_NOT_FOUND`，或协议层试图将其覆写为 `SCOPE_PROJECTION_DENIED` / `Unauthorized` | `REJECTED`（`RESOURCE_NOT_FOUND`，MCP 工具结果 `NotFound` 且 `structured_reason: "RESOURCE_NOT_FOUND"`，零部分载荷且严禁按存在性切换错误码） |
| `PSP-NEG-08` | 在相同 `Principal`/`Scope` 下以不同的 `action`、`audience` 或 `purpose` 查找已缓存的 `PARTIAL_SCOPE_PROJECTION` 条目 | `REJECTED`（`CACHE_KEY_AUTHORIZATION_DIMENSION_MISMATCH`，严禁发生跨 `action`/`audience`/`purpose` 缓存命中） |
