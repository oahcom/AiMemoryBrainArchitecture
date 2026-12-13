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
        - "Issue #3472 (SR20-05)：Phase-1 SQLite 意图租约、短事务与 PREPARED_HIDDEN 可见性契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3472（SR20-05）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "Phase-1 SQLite BEGIN IMMEDIATE 短事务上限、storage_fencing_clock 意图租约、两阶段 PREPARED_HIDDEN 可见性翻转与 OPEN-STORAGE-01 边界"
    canonical_scope_id: "consistency-recovery/phase1-sqlite-intent-lease-short-txn-prepared-hidden"
    canonical_scope_keywords:
      - "sqlite-short-txn"
      - "intent-lease-fencing"
      - "prepared-hidden"
      - "open-storage-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md"
    en: "docs/en/10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md"
    zh-CN: null
  steward: "Owner G（主责：存储与一致性）、Owner D（记忆脑）、Owner E（记忆编译器）、Owner I（安全与治理）"
---

# Phase-1 SQLite 意图租约、短事务与 `PREPARED_HIDDEN` 可见性契约（`SR20-05`）

- 源规范：[根级完整规范文档](../../../10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md)
- 源文件版本：1aec025aea8604f5e694a566d7725ecdf5e3109c
- 英文对应：[Phase-1 SQLite Intent Lease, Short-Transaction, and `PREPARED_HIDDEN` Visibility Contract](../../en/10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3472` / `SR20-05` 的 Stage-1 Pure-Arch 规范契约；绑定既有 `I-13`、`I-16`、`I-20`、`I-22` 与 `GOV-DOC-001`/`002`，严禁新增超越 `I-24` 的顶层不变量）。

## 1. 短事务纪律与逻辑存储表

- Phase-1 SQLite 写事务必须使用 `BEGIN IMMEDIATE` + 统一 `PRAGMA busy_timeout` + `max_write_txn_ms`（默认 `50 ms`）；持写锁期间严禁发起外部 RPC、跨服务协调、LLM 推理或审批等待（违例返回 `ERR_LOCK_HOLD_VIOLATION`）。
- 逻辑表：`storage_fencing_clock(scope_key PK, highest_fencing_token)` 与 `storage_write_intents(intent_id PK, idempotency_key UNIQUE, operation_type, target_scope_ref, lease_owner, lease_fencing_token, lease_expires_at_utc, state ∈ {PREPARED_HIDDEN, COMMIT_PENDING, VISIBLE_COMMITTED, ABORTED_CLEANED}, owner_domain_ref, created_at_utc, updated_at_utc)`。

## 2. 两阶段可见性翻转、孤儿围栏与 `OPEN-STORAGE-01` 边界

- 事务 1 分配 `T` 并写入 `PREPARED_HIDDEN` -> 无锁外部协调 -> 事务 2 执行 CAS `state IN ('PREPARED_HIDDEN','COMMIT_PENDING') AND lease_fencing_token = :T` -> 翻转 `VISIBLE_COMMITTED`（否则返回 `ERR_STALE_FENCING_TOKEN`）。
- 普通读查询强制过滤 `visibility_state = 'VISIBLE_COMMITTED'`（`v_visible_*`，零暴露隐藏/中止态）；后台对账器递增 `T' > T` 将过期孤儿置为 `ABORTED_CLEANED`。
- 严守 `OPEN-STORAGE-01` 边界：Owner G 物理回执绝不推进 Owner D/E/I 语义状态机。

## 3. 可证伪验收门禁（`GATE-SR20-05-01`..`06`）

- `GATE-SR20-05-01..06` 验证：`BEGIN IMMEDIATE`/`50 ms` 上限与 `ERR_LOCK_HOLD_VIOLATION`、`v_visible_*` 读写隔离、孤儿 `T' > T` 围栏（`ERR_STALE_FENCING_TOKEN`）、`idempotency_key` 幂等与 `scope_key` 隔离、`OPEN-STORAGE-01` 边界，以及 `GOV-DOC-001`/`002` 双语镜像一致。
