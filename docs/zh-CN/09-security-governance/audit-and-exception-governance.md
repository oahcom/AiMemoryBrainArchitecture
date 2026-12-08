---
document_metadata:
  steward: "Owner I (Security & Governance)"
  domain: security-governance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Owner I (Security & Governance)"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3146"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "审计与例外治理规范中文镜像（#3146）。"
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
    source: "09-security-governance/audit-and-exception-governance.md"
    en: "docs/en/09-security-governance/audit-and-exception-governance.md"
    zh-CN: null
---
# 审计与例外治理规范

- 源规范：[规范性原文](../../../09-security-governance/audit-and-exception-governance.md)
- 源版本：462fd4960bd1faed181dc68e5655ba1042b81b54
- 对应英文：[Audit and Exception Governance](../../en/09-security-governance/audit-and-exception-governance.md)

**权威与范围：** `09-security-governance/` 下的规范性审计账本与有界例外治理契约，追踪 Issue #3146（父伞单 #1872；关联 #2915、#3064）。补齐 `security-and-identity-overview.md` 签收前置引用的缺失文档，不修改并发 PR 占用的既有 `09-security-governance/` 文件。

## 1. 强制只追加（Append-Only）审计账本契约

所有安全关键决策（规范记忆写入、Forget 围栏签发、恢复激活/隔离、密钥轮换/撤销、权限授予/撤销及例外审批）均必须写入只追加审计记录：

1. **最小必填字段：** `audit_id`、`occurred_at_utc`、`principal_ref`、`actor_ref`、`action`、`resource_ref`、`scope_refs`、`permission_epoch`、`decision`（`ALLOW | DENY | QUARANTINE`）、`reason_code` 与 `policy_version`。
2. **零受保护载荷泄露：** 审计记录严禁包含原始记忆正文、未脱敏密钥、Bearer Token 或私钥；对象引用必须使用不透明 ID 与内容摘要。
3. **Fail-Closed 审计写入语义：** 在放行/变更路径上，强制审计条目落盘失败必须以 `AUDIT_UNAVAILABLE` Fail-closed 中止操作；在拒绝路径上，审计写入失败必须保留原始确定性拒绝错误码，并递增强制告警指标 `security_audit_write_failure_total`。

## 2. 例外治理与防永久豁免规则

安全例外（如临时遗留兼容豁免或离线物理清除残余例外）必须严格有界且可审计：

1. **具名审批人与溯源绑定：** 每条例外必须登记显式具名 `approver_identity`（R3 边界须 Owner I 与所属域 Owner 联签）、`rationale`、`affected_scope`、`mitigating_controls` 及精确到期时间 `expires_at_utc`。严禁永久或无期限例外。
2. **到期自动 Fail-Closed 失效：** 当 `current_time_utc >= expires_at_utc` 或 `revocation_status == REVOKED` 时，例外必须自动失效并 Fail-closed 拒绝（`EXCEPTION_EXPIRED` / `EXCEPTION_REVOKED`）。续期必须追加新审批记录（`DG-OPEN-02`），严禁静默原地延期。
3. **Forget 残余例外约束：** 离线载体残余例外必须绑定具体 `forget_fence_generation`，携带含 `key_id` 的非对称签名证据信封（消除单指纹对称锁定），并在目标重连时强制执行 Fence-out 隔离。

## 3. 可证伪审计与例外验收向量

| 向量 ID | 场景 | 预期 Fail-Closed 结果 |
|---|---|---|
| `AUD-EX-01` | `VALIDATED` 记忆写入或授权期间强制审计通道不可用 | 操作以 `AUDIT_UNAVAILABLE` Fail-closed 中止；零状态变更。 |
| `AUD-EX-02` | 例外记录缺少 `expires_at_utc` 或声明无界到期 | 例外准入以 `EXCEPTION_UNBOUNDED_REJECTED` Fail-closed 拒绝。 |
| `AUD-EX-03` | 请求依赖已过期例外（`now >= expires_at_utc`） | 以 `EXCEPTION_EXPIRED` Fail-closed 拒绝；零静默宽限放行。 |
| `AUD-EX-04` | 审计载荷包含原始密钥或记忆正文 | 脱敏/Schema 门禁在落盘前拦截或剥离受保护内容；零泄露。 |
