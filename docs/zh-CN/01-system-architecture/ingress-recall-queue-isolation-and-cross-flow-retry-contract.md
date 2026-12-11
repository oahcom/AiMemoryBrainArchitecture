---
document_metadata:
  domain: "architecture"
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
        - "Issue #3528 (SR22-05)：写入/召回队列隔离（DF-02）与跨流有界重试/元数据信封契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3528（SR22-05）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "四级舱壁队列隔离（DF-02）、10 字段 W3C CrossFlowMetadataEnvelope 与单层 Full-Jitter 截止时间钳制有界重试契约"
    canonical_scope_id: "architecture/ingress-recall-queue-isolation-cross-flow-retry"
    canonical_scope_keywords:
      - "queue-isolation"
      - "df-02"
      - "cross-flow-metadata"
      - "bounded-retry"
      - "sr22-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md"
    en: "docs/en/01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md"
    zh-CN: null
  steward: "Owner A（主责：系统架构）、Owner D、Owner E、Owner F、Owner G、Owner H、Owner I"
---

# 写入/召回队列隔离（`DF-02`）与跨流有界重试/元数据信封契约（`SR22-05`）

- 源规范：[根级完整规范文档](../../../01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md)
- 源文件版本：e99d291e3a43ba1f8b6b374877da93213ea3736b
- 英文对应：[Ingress/Recall Queue Isolation (DF-02) and Cross-Flow Bounded Retry / Metadata Envelope Contract](../../en/01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3528` / `SR22-05`、闭合 `DF-02` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`，严禁在 `I-24` 之外新增不变量）。

## 1. 队列隔离与跨流元数据信封

- 严格四级优先级：`CONTROL_SAFETY_FORGET` > `INTERACTIVE_RECALL` > `INGRESS_WRITE` > `BACKGROUND_COMPILE`；强制 `PHASE_1_LOGICAL` 逻辑舱壁与 `CONTROL_SAFETY_FORGET` 不可借用最低配额（`I-20`），`PHASE_2_PHYSICAL` 物理拆分仅支持人工降级（阈值 `TO_VALIDATE` `I-22`）。
- 每次跨跳请求 MUST 透传 10 项必填 `CrossFlowMetadataEnvelope`（`traceparent`、`request_id`、`idempotency_key`、`tenant_id`、`scope_id`、`flow_class`、`deadline_utc`、`attempt_number`、`origin_owner`、`forget_fence_floor`）；缺失任一必填字段 MUST 立即 Fail-Closed。

## 2. 有界重试防线与可证伪验收门禁（`GATE-SR22-05-01`..`06`）

- Full-Jitter 指数退避强制 `retry_delay + min_hop_rtt < remaining_deadline`（任何违反该不等式的重试 MUST 立即中止）；单层重试所有权（禁上下游叠加）；按 `(service, flow_class)` 独立熔断；`4xx`/`ACL_DENIED`/`FORGET_FENCED`/`IDEMPOTENCY_CONFLICT` 严禁重试（次数 `= 0`）。
- `GATE-SR22-05-01..06` 验证安全配额零抢占、10 字段缺失拒收、截止时间钳制、禁用错误零重试、单层归属与 `TO_VALIDATE`，以及 `I-23`/`I-24` 双语对等。
