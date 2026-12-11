---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: 'Owner I (Primary: Security/Isolation), Owner F (Memory Runtime), Owner D (Memory Brain), Owner C (Agent Integration)'
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - 'Issue #3450'
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: 'Pure-Arch Stage-1 normative contract resolving Issue #3450; runtime conformance remains OPEN/Unverified.'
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
    canonical_scope: External inference provider prompt/KV-cache isolation, ZDR admission gating under C-DEC-003, and external forget escalation contract (SEC15-05).
    canonical_scope_id: security-governance/inference-provider-cache-isolation-external-forget
    canonical_scope_keywords:
      - kv-cache-isolation
      - zdr-admission
      - external-forget
      - sec15-05
      - c-dec-003
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: 09-security-governance/inference-provider-cache-isolation-and-external-forget-escalation-contract.md
    en: docs/en/09-security-governance/inference-provider-cache-isolation-and-external-forget-escalation-contract.md
    zh-CN: null
---

- Source: [Normative source specification](../../../09-security-governance/inference-provider-cache-isolation-and-external-forget-escalation-contract.md)
- 源版本：cfaca00b741059d0d4c3451cde6992ba232e878c

# 推理供应商 KV-Cache 分区隔离、ZDR 准入与外部遗忘升级契约（SEC15-05）

## 1. 范围、权威性与零重叠边界
- **闭环目标**：本文件为 Stage 1 零碰撞规范契约，闭环 `SEC15-05`（`#3450`），规范外部推理供应商提示词/KV-Cache 分区隔离、`C-DEC-003` 下的零数据留存（ZDR）出站准入门禁，以及适配器清空后的外部遗忘升级状态机与残余风险披露。
- **延后 Stage 2 反向索引**：合并后反向索引将接入 `09-security-governance/forget-retention-backup-and-erasure-policy.md`（§4、§9）、`09-security-governance/global-forget-target-inventory-and-completion-evidence.md`（§8）及 `13-engineering-decisions/decision-register.md`（§5 `C-DEC-003`）。
- **零重叠边界**：不与 `#3405`、`#3383`、`#3386` 重叠。
- **责任人**：**Owner I**（安全与隔离，主责）；**Owner C**（代理集成）、**Owner H**（协议与出站网关）、**Owner D**（记忆核心）。
- **绑定不变量**：`I-13`、`I-16`、`I-18`、`I-20`、`I-23`、`I-24`。

## 2. 供应商缓存隔离策略（ProviderCacheIsolationPolicy）
- 所有外部推理网关一律强制 `cross_tenant_prefix_sharing = FORBIDDEN`。
- **不透明四元组缓存盐**：所有可缓存请求必须计算 `cache_salt = HMAC-SHA256(gateway_secret, tenant_id || '|' || scope_fingerprint || '|' || permission_epoch || '|' || forget_fence_generation)`，严禁在供应商缓存键中传输明文 `tenant_id` 或原始作用域标识。
- **强制旁路（`cache_control_directive = BYPASS_NO_STORE`）**：命中以下任一条件时必须强制旁路不落盘缓存：
  1. 载荷密级为 `HIGH_SENSITIVITY`；
  2. 处于 `now_utc < last_forget_fence_commit_utc + max_kv_cache_ttl_sec` 遗忘围栏冷却窗内；
  3. 目标供应商不支持调用方传入 `cache_salt` 隔离；
  4. 供应商留存认证等级为 `STANDARD_RETENTION` 或 `UNATTESTED`。

## 3. 供应商留存认证画像与出站前准入门禁
- **认证等级密级上限**：
  - `ZDR_CONTRACTUAL_VERIFIED` -> 最高允许 `HIGH_SENSITIVITY`
  - `ZDR_API_FLAG_ONLY` -> 最高允许 `CONFIDENTIAL`
  - `STANDARD_RETENTION` -> 最高允许 `INTERNAL`
  - `UNATTESTED` -> `NONE`（禁止出站）
- **必备画像字段**：`feature_eligibility_allowlist`（默认禁止 `/v1/files` 及托管容器等有状态端点）、`implicit_caching_disabled_verified`、`abuse_monitoring_exception` 与 `attestation_expires_at_utc`（认证过期自动降级为 `UNATTESTED`）。
- **出站前失败关闭**：任何超出认证密级上限、命中非白名单特性或认证已过期的出站请求必须失败关闭并返回 `C-DEC-003: HANDOFF_REJECTED`。

## 4. 外部遗忘升级状态机与残余风险披露
- **状态机**：`PENDING -> WITHDRAWAL_SENT -> DELIVERY_ACKED -> ERASURE_ATTESTED | UNREACHABLE_RETRYING -> ESCALATED_SLA_BREACH -> POLICY_EXCEPTION_DISCLOSED`。
- **强制 SLA**：
  - ForgetFence 提交后 `<= 15m` 发出首次撤回请求；
  - 指数退避重试序列：`[60s, 300s, 900s, 3600s, 14400s, 43200s]`；
  - 最大重试窗口 `72h`，超时由 `UNREACHABLE_RETRYING` 升级为 `ESCALATED_SLA_BREACH` 并告警 **Owner I**；
  - `DELIVERY_ACKED` 后 `7d` 未收到供应商擦除证明即升级为 `ESCALATED_SLA_BREACH`；
  - 正式主体/控制者披露 `<= 30d`（对齐 GDPR 第 17(2)/19 条）。
- **残余风险披露（ExternalForgetResidualRiskDisclosure）**：除非到达 `ERASURE_ATTESTED`，否则必须输出 `statement_code = ADAPTER_CLEARED_NOT_PROVIDER_ERASED` 且 `provider_physical_erasure_verified = false`。供应商 HTTP 200 响应严禁等同于物理擦除证明。

## 5. 可证伪验证门禁
- `GATE-SEC15-EXT-01`：验证 `cache_salt` 采用四元组 HMAC-SHA256、零明文 `tenant_id` 且阻断跨租户前缀共享。
- `GATE-SEC15-EXT-02`：验证在 `HIGH_SENSITIVITY`、遗忘后 `max_kv_cache_ttl_sec` 窗口内、不支持加盐或 `STANDARD_RETENTION`/`UNATTESTED` 下强制触发 `BYPASS_NO_STORE`。
- `GATE-SEC15-EXT-03`：验证 `attestation_expires_at_utc` 过期自动降级为 `UNATTESTED` 并触发 `C-DEC-003: HANDOFF_REJECTED`。
- `GATE-SEC15-EXT-04`：验证未列入 `feature_eligibility_allowlist` 的有状态端点（`/v1/files`、容器）在出站前被阻断。
- `GATE-SEC15-EXT-05`：验证升级状态机严格执行 `[60s..43200s]` 退避、`72h` 不可达升级、`7d` 确认后无证明升级与 `<= 30d` 披露。
- `GATE-SEC15-EXT-06`：验证未达 `ERASURE_ATTESTED` 时即使收到 HTTP 200 仍保持 `ADAPTER_CLEARED_NOT_PROVIDER_ERASED` 与 `provider_physical_erasure_verified = false`。
