---
document_metadata:
  domain: "consistency-recovery"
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
        - "Issue #3473 (SR20-06)：全局准入屏障 CAS、线性一致性与故障切换契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3473（SR20-06）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "全局准入屏障线性一致延迟预算、遗忘与恢复无锁 CAS 仲裁、5 阶段 barrier_transition_journal 故障重放与 DEGRADED_FENCED 自动退出"
    canonical_scope_id: "consistency-recovery/global-admission-barrier-cas-linearizability-failover"
    canonical_scope_keywords:
      - "global-admission-barrier"
      - "linearizability-budget"
      - "forget-restore-arbitration"
      - "barrier-transition-journal"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "10-storage-consistency/global-admission-barrier-cas-linearizability-and-failover-contract.md"
    en: "docs/en/10-storage-consistency/global-admission-barrier-cas-linearizability-and-failover-contract.md"
    zh-CN: null
  steward: "Owner G（主责：存储与一致性）、Owner D（记忆脑与遗忘围栏）、Owner I（安全与治理）、Owner A（运行时准入）"
---

# 全局准入屏障 CAS、线性一致性与故障切换契约（`SR20-06`）

- 源规范：[根级完整规范文档](../../../10-storage-consistency/global-admission-barrier-cas-linearizability-and-failover-contract.md)
- 源文件版本：c66df8cd756a0c61484fe274d294b8abce6170e9
- 英文对应：[Global Admission Barrier CAS, Linearizability, and Failover Contract](../../en/10-storage-consistency/global-admission-barrier-cas-linearizability-and-failover-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3473` / `SR20-06` 的 Stage-1 Pure-Arch 规范契约；绑定既有 `I-13`、`I-16`、`I-20`、`I-22` 与 `GOV-DOC-001`/`002`，严禁新增超越 `I-24` 的顶层不变量；严格区分 `barrier_epoch` ≠ `fencing_epoch` ≠ `authoritative_forget_fence_generation`）。

## 1. 线性一致延迟预算与遗忘/恢复无锁仲裁

- 授权 `OPEN` MUST 使用线性一致读；本地缓存或弱 `serializable` 读 MUST NOT 授权 `OPEN`。延迟预算（`I-22`）：Phase 1 `SqliteUnitOfWork` 零 RPC（`P99 <= 0.80 ms`），Phase 2+ 默认微批 Raft `ReadIndex`（微批 `<= 0.5 ms`、`P99 <= 4.50 ms`），可选有界时钟 `LeaseRead`（`P99 <= 2.00 ms`，时钟偏差 `> 80% * max_clock_offset` MUST 立即吊销租约并切入 `DEGRADED_FENCED`）。
- Forget 通过 `barrier_epoch + 1` 抢占 `PRE_COMMIT` 阶段 Restore（`PREEMPTED_BY_FORGET`）；已越过 `COMMIT` 的 Restore（`COMMITTED_ROLLING_FORWARD`）MUST NOT 回滚，Forget 写入 `pending_forget_op_id` 与 `barrier_lift_inhibited = true`，Restore 跳过 `OPEN` 抬升并在 `DENY` 下零毫秒幽灵窗口交接。

## 2. 5 阶段 `barrier_transition_journal` 与 `DEGRADED_FENCED` 自动退出

- 阶段流转：`S0: SEALED_READY -> S1: RELEASING_GATES (released_mask) -> S2: ALL_GATES_RELEASED -> S3: BARRIER_LIFT_CAS -> S4: TERMINAL_COMPLETE / HANDOFF_TO_PENDING_FORGET`；故障切换仅重放 `(~released_mask) & 0b11111`。
- 诊断码：`BARRIER_GATE_RELEASE_TRANSIENT_TIMEOUT`、`BARRIER_GATE_RELEASE_STALLED_DOMAIN`、`BARRIER_WITNESS_SEAL_DIGEST_MISMATCH`（永久锁死，须 Owner G+I 联合签署）、`BARRIER_CAS_LIFT_CONFLICT_INHIBITED`。
- 瞬态 `DEGRADED_FENCED` 仅在连续 `K = 3` 次 1s 线性一致探针成功、偏差 `< 50% * max_clock_offset`、`barrier_epoch >= last_known_barrier_epoch` 且 `barrier_state == OPEN` 时自动退出。

## 3. 可证伪验收门禁（`GATE-SR20-06-01`..`06`）

- `GATE-SR20-06-01..06` 验证：线性一致延迟预算与偏差吊销、Forget/Restore 抢占与 0 ms 交接、`(~released_mask) & 0b11111` 故障重放、摘要失配永久锁死、`K = 3` 瞬态自动退出，以及 `GOV-DOC-001`/`002` 双语镜像一致。
