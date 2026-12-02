---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-733 — Prompt snapshot (v1, not rewritten after execution)

本文件保存本次实际投递给实现会话的提示词原文快照；执行后不回写、不重算 pin，
SHA-256 与 Git blob pin 由协调方在 `manifest.yaml` 与 INDEX 行中记录，provenance
记为 `NOT_VERIFIED`。

## 提示词原文

仓库 `oahcom/AiMemoryBrainArchitecture`。只改测试与必要的测试内辅助代码，不动生产行为。

1. 目标：`crates/memory-event-store-sqlite` 中「restore 快照锁期间 forget 写入等待」的两条并发用例目前靠 `assert!(rx.recv_timeout(Duration::from_millis(150)).is_err())` 证「没消息」。这条断言是空的：慢调度能过，`record_forget` 永久返回 `Err` 也能过。
2. 改成三腿：
   - 无锁时先 `record_forget("user:alice", "sha256:before")` 必须成功且返回 `seq=1`，杀掉「永久 Err」与「空操作返回序号」两种假绿。
   - 持锁后用独立连接、`busy_timeout(Duration::ZERO)` 发 `BEGIN IMMEDIATE`，断言错误是 `rusqlite::Error::SqliteFailure` 且 `error.code == rusqlite::ErrorCode::DatabaseBusy`，消息写明 `the snapshot lock must refuse the fence write with SQLITE_BUSY`；同时断言锁内 `SELECT COUNT(*) FROM forget_fence` 恰为 `1`，消息 `only the pre-lock fence may be durable`——即被阻塞的写入没有落行。
   - 放锁后队列写入必须完成，序号恰好推进一次（单元用例为 `2`，集成用例用 `1 + committed` 读出后断言），并校验 `forget_fence` 行的 `fence_seq = 2`、`reason_digest = 'sha256:concurrent'`，`fence_meta.next_seq = 3`。汇报写入但未落行、或推进两次，都在此失败。
3. 两处同名用例都要改：`crates/memory-event-store-sqlite/src/forget_fence.rs` 的 `mod tests` 与 `crates/memory-event-store-sqlite/tests/forget_fence.rs`。
4. 反向验证（必须做并保留原文）：把 `record_forget` 的 `INSERT`/`UPDATE` 注释掉，套件必须红，失败原文为 `only the pre-lock fence may be durable: left 0 right 1`，`FAILED`；恢复后全绿。
5. 验收：`cargo test --test forget_fence` 5 passed / 0 failed；`cargo test --lib forget_fence` 5 passed / 0 failed；`cargo fmt --all -- --check` 与 `cargo clippy --all-targets -- -D warnings` 均 exit 0；`cargo metadata --locked --format-version 1` exit 0。
6. 边界：不改生产逻辑、不加 `#[allow]` / `#[ignore]`、不改 CI、不提交 `Cargo.lock`；分支 `fix/forget-fence-non-vacuous-assertion` 已推；不得声称任何 CI、独立 review 或 Owner 验收已完成。
