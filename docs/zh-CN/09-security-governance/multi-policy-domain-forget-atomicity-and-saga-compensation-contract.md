---
document_metadata:
  domain: "security-governance"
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
        - "Issue #3581 (SEC19-01)：多 PolicyDomain 遗忘信任根签名与前滚无复活 Saga 补偿安全契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3581（SEC19-01）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "跨域密码学信任根围栏信封、fence_epoch_vector 支配性校验、共享描述符跨边清除（CVE-2026-35172）与 8 态不可逆前滚 Saga 补偿"
    canonical_scope_id: "security-governance/multi-policy-domain-forget-atomicity-saga"
    canonical_scope_keywords:
      - "multi-domain-forget"
      - "trust-root-signature"
      - "forward-only-saga"
      - "cve-2026-35172"
      - "sec19-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md"
    en: "docs/en/09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md"
    zh-CN: null
  steward: "Owner I（主责：安全与授权）、Owner D、Owner E、Owner F、Owner G、Owner H、Owner A"
---

# 多 PolicyDomain 遗忘信任根签名与前滚无复活 Saga 补偿安全契约（`SEC19-01`）

- 源规范：[根级完整规范文档](../../../09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md)
- 源文件版本：cf5927896e573721ed9ebeb9d45a59705c22d9a7
- 英文对应：[Multi-PolicyDomain Forget Trust-Root Signatures and Forward-Only Saga Compensation Contract](../../en/09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3581` / `SEC19-01` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`）。

## 1. 信任根围栏信封与 8 态不可逆前滚状态机

- `MultiDomainForgetBarrierEnvelope` 绑定 `participant_domains[]`（`SOURCE | DERIVED_SINK | SHARED_INDEX`）、`cross_domain_edge_digests[]`（防御 `CVE-2026-35172` 复活）、`fence_epoch_vector`、`barrier_fencing_token`、`coordinator_epoch`、`[TO_VALIDATE]` 阈值与 Owner I `signature_bundle`。
- `CrossDomainPrepareAndQuarantineState` 严禁从 `QUARANTINED_PREPARED` 回滚至可读态（仅之前允许 `ABORTED_PRE_QUARANTINE`）；协调者崩溃时，任意持有已签名信封的观察者可以（MAY）驱动可验证前滚隔离；跨域派生发布必须（MUST）满足向量支配校验 `V_pub[d] >= V_barrier[d] && token_pub > barrier_fencing_token_sealed`。

## 2. Saga 收据、8 项错误码与门禁（`GATE-SEC19-01-01`..`06`）

- `MultiDomainSagaCompensationReceipt`（`resurrection_detected: false`、`audit_hash_chain_prev`）及 8 项 `ERR_MPD_*` 错误码（`ENVELOPE_SIG_INVALID`、`PARTICIPANT_SET_INCOMPLETE`、`QUORUM_PREPARE_TIMEOUT`、`COORDINATOR_EPOCH_STALE`、`PARTITION_FAIL_CLOSED`、`STALE_LINEAGE_VECTOR`、`RESURRECTION_ATTEMPT_BLOCKED`、`RECEIPT_PROOF_MISMATCH`）。
- `GATE-SEC19-01-01..06` 验证签名/参与域、崩溃前滚、`CVE-2026-35172` 零复活、向量支配、旧协调者拦截及 `I-23`/`I-24`。
