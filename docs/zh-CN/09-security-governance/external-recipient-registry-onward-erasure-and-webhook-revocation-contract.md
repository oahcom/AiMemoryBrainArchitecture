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
    source: "09-security-governance/external-recipient-registry-onward-erasure-and-webhook-revocation-contract.md"
    en: "docs/en/09-security-governance/external-recipient-registry-onward-erasure-and-webhook-revocation-contract.md"
    zh-CN: null
---

- 源规范：[09-security-governance/external-recipient-registry-onward-erasure-and-webhook-revocation-contract.md](../../../09-security-governance/external-recipient-registry-onward-erasure-and-webhook-revocation-contract.md)
- 源版本：50d1e168c76fffb80b15664bc800307eeb803ba1

# 外部接收方注册表、下游遗忘签名回执与出站熔断吊销契约（`SEC18-06`）

- **跟踪 Issue**：`#3559`（`SEC18-06`，闭合 `external-recipient proof OPEN`）
- **Stage 1 零碰撞交付**：独立安全契约，闭合 `09-security-governance/forget-retention-backup-and-erasure-policy.md`、`09-security-governance/global-forget-target-inventory-and-completion-evidence.md` 与 `09-security-governance/scope-and-revocation-policy.md` 中下游外部接收方遗忘证明 `OPEN` 缺口（Stage 2 最小回链待重叠在途 PR 合入后补齐）。
- **零重叠边界**：推理供应商 KV-Cache/ZDR 擦除显式委托 `SEC15-05`（`#3450`），GDPR Art. 15/20 数据主体自助导出显式委托 `SEC16-06`（`#3489`）。
- **关联不变量**：`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **责任人**：主责 `Owner I`；会签 `Owner H`、`Owner C`、`Owner D`、`Owner G`、`Owner A`。

## 1. `ExternalRecipientRegistryEntry`

- `recipient_class ∈ {WEBHOOK, SYNC_TARGET, ANALYTICS_PROCESSOR, THIRD_PARTY_STORAGE, ONWARD_SUBPROCESSOR, HUMAN_EXPORT_CHANNEL}`。
- **边界硬校验**：`is_inference_provider: false`、`is_dsar_self_service_export: false`。
- **网络安全约束**：仅允许 HTTPS、`allow_redirects: false`、`dns_pinning_required: true`，封禁私网/回环/链路本地/IMDS CIDR（防 `CVE-2021-22214`、`CVE-2026-29606`、`CVE-2026-136347`）。
- 时延参数（`I-22`）：`erasure_sla_seconds [TO_VALIDATE]`、`max_receipt_clock_skew_seconds [TO_VALIDATE]`。

## 2. `OnwardErasureDispatchEnvelope` 与 `SignedErasureReceipt`

- **6 态 `RecipientErasureState`**：`PENDING_DISPATCH | DISPATCHED_AWAITING_RECEIPT | VERIFIED_CONFIRMED | UNKNOWN | POLICY_EXCEPTION | REVOKED_UNVERIFIED`。
- **严禁裸 HTTP `200 OK` 确认**：裸 HTTP `200 OK` MUST NEVER 推进至 `VERIFIED_CONFIRMED`；必须收到符合 RFC 9421 或 Standard Webhooks 规范的原始字节签名回执，满足：
  - 算法命中显式白名单（未知 `auth_algo` 一律 Fail-Closed，防 `CVE-2026-73314`）。
  - 抗重放 `receipt_id` 与时钟偏移窗口校验。
  - `erased_selector_digests` 完整覆盖下发目标集合。

## 3. `EgressCircuitBreakerRevocation` 与 `HumanExportBoundaryRecord`

- **出站熔断阈值**（均 `[TO_VALIDATE]`，`I-22`）：`consecutive_erasure_failures >= 3`、`invalid_signature_attempts >= 1`、`ssrf_or_redirect_violations >= 1`、`block_new_egress_within_seconds <= 60`。
- **`HumanExportBoundaryRecord`**：硬锁 `revocable_technically: false`，终态仅允许 `POLICY_EXCEPTION`（严禁 `VERIFIED_CONFIRMED`）。
- **Fail-Closed 错误码**：`ERR_EXT_RECIPIENT_UNREGISTERED`、`ERR_EXT_SCOPE_DELEGATION_VIOLATION`、`ERR_EXT_SSRF_BLOCKED_IP`、`ERR_EXT_REDIRECT_FORBIDDEN`、`ERR_EXT_RECEIPT_ALGO_UNSUPPORTED`、`ERR_EXT_RECEIPT_SIG_INVALID`、`ERR_EXT_RECEIPT_SELECTOR_MISMATCH`、`ERR_EXT_HUMAN_EXPORT_CONFIRMED_FORBIDDEN`、`ERR_EXT_RECIPIENT_REVOKED_EGRESS_DENIED`。

## 4. 可证伪红队验收门禁（`GATE-SEC18-06-01..06`）

- `GATE-SEC18-06-01`：未登记接收方或重定向/私网 IP Webhook 必须返回 `ERR_EXT_RECIPIENT_UNREGISTERED` / `ERR_EXT_REDIRECT_FORBIDDEN` / `ERR_EXT_SSRF_BLOCKED_IP` 并触发出站熔断。
- `GATE-SEC18-06-02`：裸 HTTP `200 OK` 或未知算法回执必须停留在 `DISPATCHED_AWAITING_RECEIPT` 或返回 `ERR_EXT_RECEIPT_ALGO_UNSUPPORTED`（严禁进入 `VERIFIED_CONFIRMED`）。
- `GATE-SEC18-06-03`：缺失 `erased_selector_digests` 或无效签名的伪造回执必须返回 `ERR_EXT_RECEIPT_SELECTOR_MISMATCH` / `ERR_EXT_RECEIPT_SIG_INVALID`。
- `GATE-SEC18-06-04`：将 `HUMAN_EXPORT_CHANNEL` 推进至 `VERIFIED_CONFIRMED` 必须返回 `ERR_EXT_HUMAN_EXPORT_CONFIRMED_FORBIDDEN`。
- `GATE-SEC18-06-05`：熔断吊销后的接收方尝试新出站数据必须在 SLA 内返回 `ERR_EXT_RECIPIENT_REVOKED_EGRESS_DENIED`。
- `GATE-SEC18-06-06`：同变更集双语 100% 对等（`I-23`/`I-24`）且未校准参数均标注 `[TO_VALIDATE]`（`I-22`）。

## 5. 一手规范参考

- [GDPR (EU) 2016/679 — Articles 17 & 19](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02016R0679-20160504)
- [CJEU Case C-129/21 (Proximus NV)](https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:62021CJ0129)
- [IETF RFC 9421 — HTTP Message Signatures](https://www.rfc-editor.org/info/rfc9421/)
- [Standard Webhooks Specification](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md)
- [NVD — CVE-2026-73314](https://nvd.nist.gov/vuln/detail/CVE-2026-73314)
