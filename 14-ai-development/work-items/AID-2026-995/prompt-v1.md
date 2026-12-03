---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: null
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-995 ChatGPT brief: judge the T2 wal_checkpoint busy status

# 任务：给 T2 的 `wal_checkpoint(TRUNCATE)` 出最小修复（RT-13 可判定半边）

你是实现决策方。请直接给出**完整可粘贴的 Rust 代码**，不要讨论流程、不要给选择题。仓库 `D:\code\wt-rt13`（Rust workspace，包 `memory-storage-sqlite`）。

## 事实（实测）

`crates/memory-storage-sqlite/src/forget.rs` 的 `forget_t2` 末尾：

```rust
self.connection
    .query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| {
        Ok((
            row.get::<_, i64>(0)?,
            row.get::<_, i64>(1)?,
            row.get::<_, i64>(2)?,
        ))
    })
    .map_err(|_| StorageError::TransactionUnavailable)?;
```

返回三元组被直接丢弃。`crates/memory-storage-sqlite/src/fts5.rs` 的 `erase_and_reindex` 里同样有两处同样的丢弃（第 173-181、187-195 行），也被 `forget_t2` 调用。

复现测试（`crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs`，已写好）：另开一条 `rusqlite::Connection`，`BEGIN` + `SELECT COUNT(*) FROM memories` 持有 WAL 读快照，然后 `forget_t1` + `forget_t2`。实测结果（真红）：

```
rt13_blocked_t2_outcome=Ok(ForgetT2Outcome { erased_documents: 0, canary_hits: 3 })
T2 must report the blocked wal_checkpoint instead of reporting success: Ok(ForgetT2Outcome { erased_documents: 0, canary_hits: 3 })
```

即：WAL 没被 truncate（canary 还在盘上 `canary_hits: 3`），但 `forget_t2` 报成功，`forget_cleanup_tasks.state` 被置 `done`。

`StorageError`（`crates/memory-storage/src/lib.rs`）当前末尾两个变体：

```rust
    WriteLockBusy {
        attempts: u32,
        timeout_ms: u64,
    },
    WriteTransactionFailed {
        attempts: u32,
    },
```

## 硬约束

1. 允许在 `crates/memory-storage/src/lib.rs` 的 `StorageError` **追加**一个变体（只在末尾追加，提供 `busy` 计数）。
2. **禁止**修改 `crates/memory-storage-sqlite/src/uow.rs`、`crates/memory-storage-sqlite/src/lib.rs`、`crates/memory-event-store-sqlite/src/forget_fence.rs`（另一条 lane 正在改）。`forget.rs` 与 `fts5.rs` 可以改。
3. 不做 durable worker / 后台线程 / 调度。
4. `busy != 0` 必须返回该维专属错误变体并携带 busy 计数，**不得静默成功**；`forget_cleanup_tasks` 不得被置 `done`。
5. 成功路径要把 checkpoint 计数带出来，让测试能断言具体值。
6. 保持 `forget_t2` 返回类型仍是 `Result<ForgetT2Outcome, StorageError>`（`ForgetT2Outcome` 可以加字段；仓库内只有 `forget.rs` 构造它）。

## 请输出（按此顺序）

1. `StorageError` 新增变体的完整代码（含文档注释）。
2. `forget.rs`：新增的判读函数（读三元组 → busy 非零返回错误）完整代码；`ForgetT2Outcome` 的新定义；`forget_t2` 中替换后的完整代码块。
3. `fts5.rs`：`erase_and_reindex` 里两处 checkpoint 应该怎么处理（最小改动；给出替换后的完整函数）。
4. 三条测试的断言内容（① 长读者阻塞 → 专属变体 + busy > 0；② 无阻塞 → 成功且 checkpointed 值有具体断言；③ 阻塞解除后重跑 → 成功）。说明②里 `checkpointed` 用什么具体值断言才不 flaky。
