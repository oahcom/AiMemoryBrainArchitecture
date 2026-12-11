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
        - "Issue #3514 (SR21-01)：权威序列分区键、租户间隔离定序与同事务 Outbox 原子派发契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3514（SR21-01）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "消除队头阻塞与跨租户序列侧信道的 CanonicalSequencePartitionContract 及联动遗忘抑制的同事务 TransactionalOutboxAtomicityContract"
    canonical_scope_id: "memory-brain/canonical-sequence-partitioning-transactional-outbox"
    canonical_scope_keywords:
      - "sequence-partitioning"
      - "transactional-outbox"
      - "forget-suppression"
      - "sr21-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/canonical-sequence-partitioning-and-transactional-outbox-contract.md"
    en: "docs/en/03-memory-brain/canonical-sequence-partitioning-and-transactional-outbox-contract.md"
    zh-CN: null
  steward: "Owner D（主责：记忆脑与遗忘围栏）、Owner G（存储与上下文）、Owner E（记忆编译器）、Owner I（安全与隔离）"
---

# 权威序列分区键、租户间隔离定序与同事务 Outbox 原子派发契约（`SR21-01`）

- 源规范：[根级完整规范文档](../../../03-memory-brain/canonical-sequence-partitioning-and-transactional-outbox-contract.md)
- 源文件版本：3d82962efc1f6bd6bb3b3f25406cd6a4382dc677
- 英文对应：[Canonical Sequence Partitioning and Transactional Outbox Atomicity Contract](../../en/03-memory-brain/canonical-sequence-partitioning-and-transactional-outbox-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3514` / `SR21-01` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`，严禁在 `I-24` 之外新增不变量）。

## 1. 序列分区契约与同事务 Outbox 原子性

- 按 `sequence_partition_key = (policy_domain_id, scope_partition_id)` 分区并派生 SHA-256 `partition_routing_hash`，分片内 `commit_seq: uint64` 严格单调无空洞（`sequence_epoch = 1` 为 Phase-1 单库排他写事务，`>= 2` 为分片分区日志），显式不提供跨租户全局全序以消除队头阻塞与序列空洞侧信道（`I-13`）。
- `OutboxEventEnvelope`（11 项强制字段与 6 态 `dispatch_state`）与状态变更 MUST 同事务原子提交或中止（零双写）；同 `idempotency_key` 出现 `payload_digest_sha256` 失配时 MUST Fail-Closed 返回 `SECURITY_INTEGRITY_VIOLATION`（`I-16`）。
- 并发 `Forget` MUST 在同事务同步清除未派发 Outbox 行（`payload_bytes = NULL` 与 `SUPPRESSED_FORGET_TOMBSTONE`），中继 MUST 二次核验 `forget_fence_generation`（`I-20`）；所有留存/批大小/CDC 槽上限标注 `TO_VALIDATE`（`I-22`）。

## 2. 可证伪验收门禁（`GATE-SR21-01-01`..`06`）

- `GATE-SR21-01-01..06` 验证 `I-13` 分区隔离零侧信道、同事务提交/回滚原子性、`I-16` 重放幂等与 `SECURITY_INTEGRITY_VIOLATION`、`I-20` 遗忘擦除零泄露、`I-22` `TO_VALIDATE` 诚实性及 `I-23`/`I-24` 双语对等。
