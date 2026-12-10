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
      last_verification_note: null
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
    source: "09-security-governance/subject-export-third-party-redaction-and-audit-bundle-privacy-contract.md"
    en: "docs/en/09-security-governance/subject-export-third-party-redaction-and-audit-bundle-privacy-contract.md"
    zh-CN: null
---

- Source: [Normative source specification](../../../09-security-governance/subject-export-third-party-redaction-and-audit-bundle-privacy-contract.md)
- Source revision: 9fa4fb327030cf41781f00f0bb20620c835933f3

# 主体导出、多方第三方 PII 脱敏与零明文 DSSE 审计包契约（SEC16-06）

## 1. 范围、权威性与零重叠边界
- **闭环目标**：本文件为 Stage 1 零碰撞规范契约，闭环 `SEC16-06`（`#3489`），规范 GDPR 第 15/20 条主体导出授权、多方第三方 PII 脱敏流水线、非规范导出投影摘要及零明文 DSSE 审计回执（同步闭环 `external-recipient proof OPEN` 与 `INT-P0-03 OPEN`）。
- **延后 Stage 2 反向索引**：合并后反向索引将接入 `09-security-governance/partial-scope-projection-addendum.md`（§1 投影规则）与 `09-security-governance/global-forget-target-inventory-and-completion-evidence.md`（§1 目标清单与 §4 完成证据）。
- **零重叠边界**：不与 `PG4-05`（`#3427`）、`SEC14-04`（`#3407`）或 `SEC15-06`（`#3451`）重叠。
- **责任人**：**Owner I**（安全与隔离，主责）；**Owner D**（记忆核心）、**Owner B**（模式与核心契约）、**Owner H**（协议与导出交付）。
- **绑定不变量**：`I-05`、`I-13`、`I-20`、`I-23`、`I-24`。

## 2. 主体导出授权信封与发布前 N9 复核
- 每次导出执行必须（MUST）持有已签名 `SubjectExportAuthorizationEnvelope`：`(export_request_id, subject_principal_id, requester_principal_id, delegation_proof_ref, export_kind, legal_basis_filter, snapshot_cursor, i_permission_epoch, authoritative_forget_fence_generation, expires_at_utc <= 24h)`。
- `export_kind` 封闭枚举为 `{DSAR_ART15_ACCESS, PORTABILITY_ART20_EXPORT, COMPLIANCE_AUDIT_BUNDLE}`。
- **强制发布前 `pre_release_n9_recheck`**：在字节释放前的最终一刻，运行时必须（MUST）重新校验 `i_permission_epoch` 与 `authoritative_forget_fence_generation`；任一漂移立即失败关闭返回 `DENY_EPOCH_DRIFT` 或 `DENY_FENCE_ADVANCE`，释放字节数为 `0`。

## 3. 多方脱敏流水线契约（4 个确定性阶段）
1. **阶段 1 — ForgetFence 与作用域过滤**：剔除受 `authoritative_forget_fence_generation` 或作用域边界排除的记录；对于 `PORTABILITY_ART20_EXPORT`，仅保留 `{CONSENT, CONTRACT}` 下的提供/观测数据，丢弃全部 `INFERRED_OR_DERIVED` 记录。
2. **阶段 2 — 第三方 PII 与共有声明投影**：对非主体第三方 PII 及共有声明片段确定性替换为 `[REDACTED_THIRD_PARTY]`。
3. **阶段 3 — 图边/计数/摘要重投影与 Option B 摘要**：过滤被排除的图边引用，仅基于存活记录重算聚合计数，丢弃脱敏前缓存摘要，剥离规范 `content_digest`，并使用临时密钥 `K_export_ephemeral` 铸造非规范 `export_projection_id` 与 `projection_content_digest`。
4. **阶段 4 — 确定性溯源替代**：将缺失溯源链接替换为 `provenance_unavailable_reason`（枚举 `{"redacted_by_third_party_privacy", "redacted_by_forget_fence"}`，同时命中时优先 `"redacted_by_third_party_privacy"`），且严禁输出被删除边 ID 或精确脱敏计数。

## 4. 零明文导出审计回执（ZeroPlaintextExportAuditReceipt / DSSE）
- 以 DSSE 信封输出，`payloadType: "application/vnd.aimba.export-audit-receipt.v1+json"`。
- **必备字段**：周期性轮换 HMAC 主体/请求方假名、`n9_pre_release_recheck_digest`、`non_canonical_export_bundle_sha256`、`external_recipient_proof_ref`（Art. 20 直接控制者间传输必填，闭环 `external-recipient proof OPEN` 与 `INT-P0-03 OPEN`）以及严格限制在 `{"0", "1..4_SUPPRESSED", "5..24", "25..99", "100+"}` 内的 `k >= 5` 分桶计数。
- **零明文保证**：回执必须（MUST）不包含原始记忆明文、摘要文本或规范 `content_digest`。

## 5. 可证伪验证门禁
- `GATE-SEC16-06-01`：验证 `expires_at_utc > 24h` 被拒，且 `pre_release_n9_recheck` 在纪元或围栏漂移时返回 `DENY_EPOCH_DRIFT` / `DENY_FENCE_ADVANCE` 并释放 `0` 字节。
- `GATE-SEC16-06-02`：验证 `PORTABILITY_ART20_EXPORT` 仅保留 `{CONSENT, CONTRACT}` 提供/观测数据并剔除全部 `INFERRED_OR_DERIVED`。
- `GATE-SEC16-06-03`：验证第三方 PII 与共有片段投影为 `[REDACTED_THIRD_PARTY]`，缓存摘要被丢弃且计数重算。
- `GATE-SEC16-06-04`：验证规范 `content_digest` 被剥离且通过 `K_export_ephemeral` 铸造 Option B `export_projection_id` / `projection_content_digest`。
- `GATE-SEC16-06-05`：验证阶段 4 优先输出 `"redacted_by_third_party_privacy"` 且输出零条已删除边 ID。
- `GATE-SEC16-06-06`：验证 DSSE 回执采用 `application/vnd.aimba.export-audit-receipt.v1+json`、强制 `k >= 5` 分桶、Art. 20 传输必填 `external_recipient_proof_ref` 且零明文/零规范 `content_digest`。
