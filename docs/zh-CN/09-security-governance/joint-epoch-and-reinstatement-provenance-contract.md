---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（Owner I 主责，联合 Owner D/G 审签；Draft / Candidate 拟议规范目标，合入并获 Owner 批准前非最终 SSOT）"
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
        - "Issue #3381；闭合 DG-OPEN-01 与 DG-OPEN-02 的 Draft / Candidate 拟议增补；不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为 Draft / Candidate 拟议规范目标；尚未建立运行时实现或合规测试证据。"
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
    canonical_scope: "闭合 DG-OPEN-01（守 CA-01 的 JointEpochVector）与 DG-OPEN-02（每次复权强制新建不可变溯源）的 Draft / Candidate 零碰撞增补规范"
    canonical_scope_id: "security-governance/joint-epoch-and-reinstatement-provenance-contract"
    canonical_scope_keywords:
      - joint-epoch-vector
      - ca-01
      - toctou
      - reinstatement-provenance
      - revocation-tombstone
      - dg-open-01
      - dg-open-02
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/joint-epoch-and-reinstatement-provenance-contract.md"
    en: "docs/en/09-security-governance/joint-epoch-and-reinstatement-provenance-contract.md"
    zh-CN: null
---

# 联合单调 Epoch 校验向量与复权不可变溯源契约

- **状态**：`Draft / Candidate`（Issue #3381 拟议规范目标；在合入并经 Owner I 联合 Owner D/G 批准前非最终 SSOT）。
- 源规范：[规范性原文](../../../09-security-governance/joint-epoch-and-reinstatement-provenance-contract.md)
- 源版本：4fc345cc184e510a4c5478556bd96c79240f5fa0
- **缺口闭合与正交边界**：闭合 `09-security-governance/README.md` 与 `09-security-governance/security-and-identity-overview.md` 登记的 `DG-OPEN-01` 与 `DG-OPEN-02`，同时严格遵守 `06-memory-context/context-architecture.md` 的 `CA-01`。与 `#3332`（部分作用域投影/租户派生）及 `#3259`（PermissionEpoch 重同步超时）严格正交；不新增超出 `I-01` 至 `I-24` 的新不变量，零修改 `crates/**` 或 `INDEX.md`。
- **外部权威对标**：Google Zanzibar（USENIX ATC '19，zookie 新鲜度/防 new enemy）、IETF RFC 9700、RFC 7009、`draft-watts-oauth-agent-revocation-closure-01`、NIST SP 800-207 ZTA、OpenID CAEP 1.0、Eclipse Biscuit 及 Google Macaroons（NDSS '14）。

## 1. 联合单调 Epoch 校验向量（闭合 `DG-OPEN-01`，严守 `CA-01`）

1. **具名向量结构**：每次授权评估与强制边界 MUST 携带显式 `JointEpochVector`，至少包含四个强类型、不透明命名空间分量：`permission_epoch`、`forget_fence_generation`、`scope_projection_epoch` 与 `grant_lineage_generation`。
2. **严格 `CA-01` 命名空间隔离**：评估器、缓存及下游消费方 MUST NOT 对任意两个不同 Epoch 命名空间分量执行数值比较、类型强转、求和、取 `max`、自增或折叠压平为标量水位线。
3. **逐分量偏序判定**：
   - 新鲜度下界型分量（`permission_epoch`、`forget_fence_generation`、`scope_projection_epoch`）MUST 满足 `req >= local_floor`。当 `req > local_floor` 时，评估器 MUST 在放行前刷新本地权威视图；若刷新无法完成，评估器 MUST Fail-Closed 拒绝。
   - 谱系分量（`grant_lineage_generation`）MUST 满足精确相等 `req == authoritative_grant_lineage_generation`。
   - 若任一分量缺失、格式非法或源自处于 `UNKNOWN`、`PARTIAL` 或 `UNSYNCED` 状态的视图，评估器 MUST 立即 Fail-Closed 并返回 `DENY_EPOCH_VECTOR_INCOMPLETE_OR_UNSYNCED`。
4. **Check → Use/Commit 双阶段围栏（防 TOCTOU）**：
   - Check 阶段 MUST 签发绑定已认证 `ActorRef`、`ScopeRef`、`grant_id`、显式 `OperationRef`（操作/动作与 `target_resource` 绑定）、`token_id`、`issued_at`、`expires_at` 与完整 `JointEpochVector` 的 `AuthorizedFenceToken`。
   - 在 Use/Commit 原子边界，执行器 MUST 复核执行中的 `OperationRef` 与 `target_resource` 匹配令牌绑定（不匹配 MUST 中止并返回 `DENY_FENCE_TOKEN_OPERATION_MISMATCH`）、令牌未过期且未消费，且权威向量未相对令牌围栏发生漂移（一旦检出漂移 MUST 立即中止并返回 `DENY_EPOCH_FENCE_DRIFT_TOCTOU`）。

## 2. 每次复权强制新建不可变溯源与旧凭据永久作废（闭合 `DG-OPEN-02`）

1. **单向不可逆生命周期 DAG**：每条授权授予 MUST 遵循严格单向 DAG `ISSUED -> ACTIVE -> REVOKING_PROPAGATING -> REVOKED_TERMINAL`。实现 MUST NOT 允许 `REVOKED_TERMINAL -> ACTIVE` 状态回退或任何形式的静默复权。
2. **全新授予标识与只追加溯源**：每次复权 MUST 签发全新 `new_grant_id`（`new_grant_id != superseded_revoked_grant_id`）并原子追加不可变 `ReinstatementProvenanceRecord`，包含：`record_id`、`new_grant_id`、严格递增的 `new_grant_lineage_generation`、只读审计指针 `superseded_revoked_grant_id`、`revocation_id`（墓碑指针）、`subject_actor_id`、`scope_ref`、`issued_epoch_vector`、`reinstatement_actor_id`、`reinstated_at`、`explicit_approval_proof`、`previous_provenance_digest` 与 `provenance_digest`。
3. **永久墓碑与防重放**：撤销生效时，被撤销 `grant_id` 及其全部派生子凭据的规范化字节 `revocation_id` MUST 写入永久墓碑集合。复权后任何重放旧凭据、派生子凭据或撤销前入队异步作业的行为 MUST 返回 `DENY_REVOKED_CREDENTIAL_REPLAY`，MUST 记录高危安全审计事件，且 MUST NOT 自动映射至 `new_grant_id`。

## 3. 可证伪红队安全验收门禁（`RT-JE-01..08`）

任何宣称闭合 `DG-OPEN-01/02` 的实现 PR 在声明合规前 MUST 全部通过以下八组红队门禁：

| 门禁 ID | 对抗攻击场景 | 要求 Fail-Closed 裁决 |
|---|---|---|
| `RT-JE-01` | 跨命名空间求和、取 `max`、强转或标量折叠绕过（`CA-01`） | 类型/校验边界直接拒绝（`DENY`） |
| `RT-JE-02` | 省略或置空 `JointEpochVector` 分量的降级攻击 | `DENY_EPOCH_VECTOR_INCOMPLETE_OR_UNSYNCED` |
| `RT-JE-03` | Check 与 Use/Commit 之间 Epoch 推进或 `OperationRef`/`target_resource` 不匹配 | 中止提交（`DENY_EPOCH_FENCE_DRIFT_TOCTOU` 或 `DENY_FENCE_TOKEN_OPERATION_MISMATCH`） |
| `RT-JE-04` | 权威视图处于 `UNSYNCED`、`PARTIAL` 或 `UNKNOWN` 状态 | `DENY_EPOCH_VECTOR_INCOMPLETE_OR_UNSYNCED` |
| `RT-JE-05` | 直接修改 `REVOKED_TERMINAL -> ACTIVE` 或静默复权 | 拒绝状态迁移（`DENY`） |
| `RT-JE-06` | 复权后重放已撤销 `grant_id` 或派生子凭据 | `DENY_REVOKED_CREDENTIAL_REPLAY` + 高危审计 |
| `RT-JE-07` | 撤销前入队的异步作业在复权后滞后执行 | `DENY_REVOKED_CREDENTIAL_REPLAY`（禁止映射至 `new_grant_id`） |
| `RT-JE-08` | 复权复用旧 `grant_id` 或缺失任一 `ReinstatementProvenanceRecord` 字段 | 原子拒绝复权（`DENY`） |
