---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/forget-legal-hold-retention-conflict-and-exception-lifecycle-contract.md"
    en: "docs/en/09-security-governance/forget-legal-hold-retention-conflict-and-exception-lifecycle-contract.md"
    zh-CN: null
---

- Source: [规范源文档](../../../09-security-governance/forget-legal-hold-retention-conflict-and-exception-lifecycle-contract.md)
- Source revision: 5ad05abe2dc06b6c2398166357c11a6c948fb0a3

# 遗忘与法律保留双轨分态隔离、反僵尸排空与零 PII 披露契约（SEC15-06）

## 1. 范围、归属与零重叠边界
- **收口目标**：Stage 1 零碰撞独立契约，补齐 `09-security-governance/forget-retention-backup-and-erasure-policy.md`（L81、L161、L173、L217–L223）与 `09-security-governance/global-forget-target-inventory-and-completion-evidence.md`（L192）在遗忘与法律保留/法定留存冲突下的规范空白。
- **零重叠委托**：按 `apr_ref` 消费 `SEC13-05`（`#3384`）`APR-2026-*` DSSE 签批，在线 Tier-3 DEK 粉碎委托 `SEC15-01`（`#3446`），解除保留后的物理清理交棒 `SEC14-02`（`#3405`）。
- **责任归属**：**Owner I**（主责）、**Owner D**（ForgetFence）、**Owner G**（Track 2 WORM 保管库）、**Owner F**（Track 1 在线清除）、**Owner A**（系统治理）。
- **锚定不变量**：`I-01`、`I-13`、`I-16`、`I-20`、`I-23`、`I-24`。

## 2. 双轨分态优先铁律
- **Track 1 — 在线业务无条件即时抑制（`I-20`、`I-13`）**：无论法律保留是否获批，必须立即安装 `ForgetFence`，清除在线 Runtime、Cache、向量/倒排索引与 Context 暴露，并粉碎在线 Tier-3 DEK（`SEC15-01`），保证活跃 Agent/检索可见性严格为 `0`。
- **Track 2 — 法律保留隔离保管库（条件激活）**：仅当命中有效 `SEC13-05` `APR-2026-*` 签批的 `LegalHoldRecord` 时，将最小必要证据切片封存至独立 WORM/Object-Lock 保管库（`HOLD_QUARANTINED`），使用独立 `kms-legal-hold-isolated` 密钥域（与在线 Runtime/Storage KMS 零共享），仅限双人授权角色 `legal_discovery_read` 读取；缺失有效签批时停留在 `Pending/Unknown` 并在 `<= 72h` 内升级，严禁转入 `PolicyException`。

## 3. `LegalHoldRecord` 契约、反通配符与反僵尸生命周期
- **审批与法律依据**：必填 `exception_id`、`apr_ref`、`approver_roles`（`SEALED_NON_DISCLOSURE` 或 `> 365d` 强制 `LEGAL_COUNSEL + DPO_PRIVACY_OFFICER` 双签）、`legal_basis ∈ { STATUTORY_RETENTION, LITIGATION_HOLD_FRCP37E, REGULATORY_INVESTIGATION, COURT_ORDER_SEALED, FINANCIAL_WORM_17A4 }`、`confidentiality_tier ∈ { STANDARD, SEALED_NON_DISCLOSURE }`。
- **反通配符定位**：`target_scope: { tenant_id（单租户，禁 '*'）, subject_commitment（加盐哈希，零明文 PII）, memory_object_ids[], lineage_root_hash, time_window, wildcard_prohibited: true }`。
- **反僵尸有界 TTL**：`effective_at`、`review_due_at (<= 180d)`、`max_hold_ttl (<= 365d，续签须法院令 ref)` 及 `anti_zombie_auto_drain: { review_warning_lead: "P14D", expiry_grace_period: "P7D", on_unrenewed_expiry: "AUTO_RELEASE_AND_DRAIN" }`。
- **解除保留自动排空（`I-16`）**：显式释放或过期未续签自动触发 `HOLD_QUARANTINED -> HOLD_RELEASED -> AUTO_REOPEN_PHYSICAL_ERASURE`（销毁 `kms-legal-hold-isolated` 密钥并交棒 `#3405` 物理清除）`-> PhysicalErasureComplete`，全程无需用户重新发起 Forget。

## 4. 零 PII 与防通风报信主体披露
- 面向主体的 `ApprovedRetentionException` 回执仅允许包含 `{ request_id, operational_suppression_complete: true, deferral_category: "STATUTORY_OR_LEGAL_OBLIGATION", review_window, zero_pii_attestation_digest }`。
- 严禁泄露任何明文 PII、案号、机构名，或任何可区分 `COURT_ORDER_SEALED` 与 `STATUTORY_RETENTION` 的 Schema、状态码或时延差异。

## 5. 可证伪红队验收门禁
| 门禁编号 | 可证伪验收条件 |
| :--- | :--- |
| `GATE-SEC15-LH-01` | 处于 `ApprovedRetentionException` 的记忆在在线 Agent/Retrieval/Cache/Index 召回命中率必须为 `0`（`I-20`、`I-13`）。 |
| `GATE-SEC15-LH-02` | 缺失有效 `APR-2026-*` 或保密保留缺双签时禁止进入 `PolicyException`，保持 `Pending/Unknown` 并强制激活 Track 1 抑制。 |
| `GATE-SEC15-LH-03` | `max_hold_ttl: null`、缺失 `review_due_at` 或 `tenant_id: "*"` 被 `100%` 故障闭锁拒收。 |
| `GATE-SEC15-LH-04` | 时钟推进越过 `review_due_at + expiry_grace_period` 且无续签时，无需用户二次请求即自动完成 `HOLD_RELEASED -> AUTO_REOPEN_PHYSICAL_ERASURE -> PhysicalErasureComplete`（`I-16`）。 |
| `GATE-SEC15-LH-05` | 对比 `STATUTORY_RETENTION` 与 `COURT_ORDER_SEALED` 主体回执，金丝雀 PII 泄漏为 `0` 且 Schema/状态/时延完全不可区分。 |
| `GATE-SEC15-LH-06` | 在线 Runtime/Storage KMS 凭据解密 `kms-legal-hold-isolated` 切片 `100%` 拒绝；与 `#3384`/`#3405` 零重叠且 EN/zh-CN 1:1 对等（`I-23`、`I-24`）。 |
