---
document_metadata:
  domain: "memory-brain"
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
        - "Issue #3525 (SR22-02)：多 PolicyDomain 遗忘协调与 D36 / JF10-01..13 声明式一致性契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3525（SR22-02）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "多 PolicyDomain 非原子两阶段围栏协调、CrossDomainForgetReceipt、跨域隔离与单域保活，以及 D36 / JF10-01..13 一致性向量矩阵"
    canonical_scope_id: "memory-brain/multi-policy-domain-forget-coordination-jf10"
    canonical_scope_keywords:
      - "multi-policy-domain"
      - "forget-coordination"
      - "jf10"
      - "d36"
      - "sr22-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/multi-policy-domain-forget-coordination-and-jf10-conformance-contract.md"
    en: "docs/en/03-memory-brain/multi-policy-domain-forget-coordination-and-jf10-conformance-contract.md"
    zh-CN: null
  steward: "Architecture Governance"
---

# 多 PolicyDomain 遗忘协调与 `D36` / `JF10-01..13` 声明式一致性契约（`SR22-02`）

- 源规范：[根级完整规范文档](../../../03-memory-brain/multi-policy-domain-forget-coordination-and-jf10-conformance-contract.md)
- 源文件版本：53a41fb1aed62b651413fc5c97869a7848bea0e2
- 英文对应：[Multi-PolicyDomain Forget Coordination and D36 / JF10-01..13 Conformance Contract](../../en/03-memory-brain/multi-policy-domain-forget-coordination-and-jf10-conformance-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3525` / `SR22-02` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`，不变量集合保持不变）。

## 1. 非原子两阶段协调器与 `CrossDomainForgetReceipt`

- 与 `09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md`（`SEC19-01`、`#3581`）及 `03-memory-brain/forget-fence-operation-and-publication-gate.md`（§7.1 与 Phase 3.6.2）对齐，本契约作为 **Phase 1 唯一规范跨 `PolicyDomain` 遗忘协调契约**，强制执行**所有阶段严禁同步跨 `PolicyDomain` XA/2PC（含 `POSTGRES_NATIVE_2PC`）**的硬不变量（`I-13`）；全部多 `PolicyDomain` 遗忘与补偿一律采用异步前向 Saga 补偿加幂等 fencing/outbox 台账（`SEC19-01` 与 `03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md` `SR17-01`），强制 `PHASE_1_ALL_DOMAINS_FENCE_INSTALLED -> PHASE_2_PER_DOMAIN_BARRIER_DRAIN` 与 `CrossDomainForgetReceipt`（含四态 `composite_disposition` 与标 `[TO_VALIDATE]` 的 `bounds_profile`；`SR17-01` 的 Phase 2 跨域法定人数封口扩展仍属 `PHASE2_DEFERRED` / Phase 1 `BLOCKED / NOT ACCEPTED`）。
- 任一域未完成或 `PARTIAL_DOMAIN_FAILED_QUARANTINED` 时，跨域读/Join 必返 `ERR_CROSS_DOMAIN_FORGET_QUARANTINE`，同时保障健康单域本地读可用性（`I-13`）。

## 2. `D36` / `JF10-01..13` 向量矩阵与门禁（`GATE-SR22-02-01`..`06`）

- 声明全部 14 组可证伪故障注入向量（`D36` + `JF10-01..13`），覆盖 Phase 1 失败、幂等重放（`I-16`）、跨域隔离与单域保活、迟到派生、排空证明与恢复。
- `GATE-SR22-02-01..06` 验证诚实条款、Phase 1 失败阻断、跨域隔离/单域保活、14 组向量无空壳、`TO_VALIDATE` 及 `I-23`/`I-24`。
