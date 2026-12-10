---
document_metadata:
  domain: "protocol"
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
        - "Issue #3631 (PG6-04)：H-RJ-HW-01 StorageJoinProof 映射、生产级 CSubmitOutcome 账本解析与崩溃安全预留协议中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3631（PG6-04）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "严格 1.0.2 RecoveryJoin->StorageJoinProof 映射、禁内存解析器的 5 步 DSSE+Merkle+WAL CSubmitOutcome 校验链与 6 态崩溃安全预留"
    canonical_scope_id: "protocol/h-rj-hw-01-storage-joinproof-csubmitoutcome-ledger"
    canonical_scope_keywords:
      - "h-rj-hw-01"
      - "storage-joinproof"
      - "csubmitoutcome-ledger"
      - "pg6-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md"
    en: "docs/en/08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md"
    zh-CN: null
  steward: "Owner H（主责：BMCP 协议）、Owner A、Owner C、Owner D、Owner G、Owner I"
---

# `H-RJ-HW-01` `StorageJoinProof` 映射、生产级 `CSubmitOutcome` 账本解析与崩溃安全预留协议（`PG6-04`）

- 源规范：[根级完整规范文档](../../../08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md)
- 源文件版本：b9fab3e46de462dc46a104b830b9ab6777810fd8
- 英文对应：[H-RJ-HW-01 StorageJoinProof Crosswalk, Production CSubmitOutcome Ledger Resolver, and Crash-Safe Reservation Contract](../../en/08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3631` / `PG6-04` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-10`、`I-16`、`I-18`、`I-20`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. `StorageJoinProof` 映射与生产级账本解析链

- 锁定 `crosswalk_version: "1.0.2"`、`crosswalk_manifest_sha256`、`u64` 严格单调 `applied_forget_fence_gen`、`MONOTONIC_EPOCH_SEQ_U64` 与 RFC 9162 Merkle 包含证明。
- 生产态明令禁用 `InMemoryInjectedCSubmitOutcomeResolver`，强制 5 步校验链（DSSE PAE + Merkle 包含/一致性 + WAL-fsync 防重放账本 + `I-10`/`I-18` 禁 `TRANSPORT_ACKED -> FULL_APPLIED`）。

## 2. 崩溃安全预留状态机、错误码与门禁（`GATE-PG6-04-01`..`06`）

- 6 态事务性 Outbox/WAL 预留（`EXPIRED_ABORTED` 写持久 tombstone 防脑裂重投，超时 `[TO_VALIDATE]`）、10 项 `ERR_RJ_LEDGER_*` 错误码及 `GATE-PG6-04-01..06`。
