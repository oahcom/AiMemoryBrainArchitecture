你是一个 Rust/SQLite 存储层实现者。任务：给已存在的单写事务协调器加**提交边界复验**，产出可直接落盘的最小实现。只输出代码，不要复述任务。

## 背景
仓库：AiMemoryBrainArchitecture（Rust workspace）。crate `memory-storage-sqlite` 已有 `SqliteUnitOfWork` + `ActiveWriteTx<'a>`：`begin` 用有界重试开唯一一条 `BEGIN IMMEDIATE`，`commit(self)` 只执行 `COMMIT`，`Drop` 对未提交事务执行 `ROLLBACK`。
问题（已用测试证明）：事务打开后，PermissionEpoch / ForgetFence 水位或聚合 Revision 可能已经前进，但 `commit` 仍然无条件提交，于是带着过期授权提交了写入。

## 目标（#2185 契约第 4 条）
在 `commit(self)` 真正 COMMIT 之前，**在同一个事务内**重新读取并比对三个维度：
1. `PermissionEpoch`（I 授权 epoch 水位）
2. `ForgetFence`（D fence generation 水位）
3. `Revision`（调用方声明的 CAS 期望 revision，对某个 memory 的版本链）
任一不匹配 → **不 COMMIT、显式 `ROLLBACK`、返回该维度专属错误变体**。三个维度必须各自独立 return，禁止合并成一个大 `if` 或共用一个泛型变体。文档注释要写明「在提交边界复验，失败即整体回滚」。

## 可用 schema 事实（已存在，不得改表结构）
- `canonical_authority_watermarks(singleton INTEGER PRIMARY KEY CHECK(singleton=1), max_d_fence_generation INTEGER NOT NULL, max_i_permission_epoch INTEGER NOT NULL)`，单行，初始化 0/0。该表由 `SqliteMemoryStorage::init_authoritative_fence_schema(&Connection)` 创建，**不是每个连接都有**（`SqliteMemoryStorage::initialize` 不建它）。
- `versions(version_id TEXT PRIMARY KEY, memory_id TEXT NOT NULL, version_number INTEGER NOT NULL, parent_version_id TEXT, scope_json TEXT, version_json TEXT, commit_sequence INTEGER NOT NULL UNIQUE)`；某 memory 的聚合 revision 用 `SELECT COALESCE(MAX(version_number),0) FROM versions WHERE memory_id=?1`。
- `memories(memory_id TEXT PRIMARY KEY, scope_json, current_version_id, memory_json)`。
- 错误：`memory_storage::StorageError`（外部 crate，本 PR 不允许改它）。所以三个新变体必须定义在 `memory-storage-sqlite` 内部的新错误类型里。

## 硬约束
- 只改 `crates/memory-storage-sqlite/src/uow.rs`（可选 `crates/memory-storage-sqlite/src/lib.rs` 的一行 `mod` 声明）。不改 Cargo.toml、不改 `memory-domain` / `memory-authorization` / `memory-storage`。
- 不改变 `begin` / `begin_with_config` 的既有行为与返回值类型；**不要在 begin 时读取水印表**（会打破没有建 fence schema 的既有调用方）。
- `commit` 的签名会变（返回新错误类型），但要提供 `impl From<UowCommitError> for StorageError`，让既有 `tx.commit()?`（函数返回 `Result<_, StorageError>`）与 `.expect()` 调用点无需改动。语义映射：三个边界变体映射到 `StorageError::StaleVersion`，底层 COMMIT/读取失败原样映射。
- 复验必须用 `self.connection`（同一个已开启的事务连接），不得开第二连接、不得嵌套事务。
- 复验读取失败（表缺失/查询失败）必须 fail-closed：不提交、回滚、返回错误（可复用 `StorageError::InvalidSchema` / `TransactionUnavailable`，包在新错误类型的存储变体里）。
- 边界失败时显式执行 `ROLLBACK`，并把 `committed` 标记置位避免 `Drop` 重复回滚。
- 复验只在调用方声明了期望值时生效：`commit()` 无期望值时保持原有语义（否则 8 处尚未接线的生产调用点会全部改变行为，接线在下一个 PR）。
- 不得引入 clippy `-D warnings` 违规；不得 `unwrap`/`panic`（测试代码除外）。

## 现有源码：crates/memory-storage-sqlite/src/uow.rs（逐字，325 行）
```rust
﻿//! Single SQLite write coordinator (`#2180` `BR-01` / `NT-06`).
//!
//! One successful `SqliteUnitOfWork::begin` creates exactly one
//! `BEGIN IMMEDIATE` transaction on the caller's connection.
//!
//! Lock contention is handled using bounded application-level retries.
//! Only SQLITE_BUSY and SQLITE_LOCKED are retryable. Other SQLite errors
//! fail immediately.
//!
//! The connection's original busy timeout is restored before returning,
//! whether transaction acquisition succeeds or fails.
//!
//! Adapters receive `&mut ActiveWriteTx` and must never start a nested
//! transaction, open a second connection, or commit on their own:
//! only the owner of the `ActiveWriteTx` may commit.

use crate::SqliteMemoryStorage;
use memory_storage::StorageError;
use rusqlite::{Connection, Error as SqliteError, ErrorCode};
use std::thread;
use std::time::Duration;

/// Default maximum number of BEGIN IMMEDIATE attempts.
///
/// [寰呭疄娴嬫牎鍑哴
pub const DEFAULT_UOW_MAX_ATTEMPTS: u32 = 3;

/// Default SQLite busy timeout for each individual attempt.
///
/// This is deliberately smaller than SqliteMemoryStorage's normal
/// five-second connection timeout.
///
/// [寰呭疄娴嬫牎鍑哴
pub const DEFAULT_UOW_BUSY_TIMEOUT: Duration = Duration::from_millis(10);

/// Default delay between retryable attempts.
///
/// [寰呭疄娴嬫牎鍑哴
pub const DEFAULT_UOW_RETRY_BACKOFF: Duration = Duration::from_millis(10);

/// Bounded retry policy for acquiring a SQLite write transaction.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct UowRetryConfig {
    /// Maximum total attempts, including the first attempt.
    pub max_attempts: u32,

    /// SQLite's busy-handler timeout for each individual attempt.
    pub per_attempt_busy_timeout: Duration,

    /// Delay between retryable attempts.
    pub retry_backoff: Duration,
}

impl Default for UowRetryConfig {
    fn default() -> Self {
        Self {
            max_attempts: DEFAULT_UOW_MAX_ATTEMPTS,
            per_attempt_busy_timeout: DEFAULT_UOW_BUSY_TIMEOUT,
            retry_backoff: DEFAULT_UOW_RETRY_BACKOFF,
        }
    }
}

impl UowRetryConfig {
    /// Calculates the maximum configured lock-wait budget.
    ///
    /// The budget includes each attempt's SQLite busy timeout and the
    /// backoff intervals between attempts.
    fn timeout_ms(self, attempts: u32) -> u64 {
        let attempt_wait = self.per_attempt_busy_timeout.saturating_mul(attempts);

        let backoff_wait = self
            .retry_backoff
            .saturating_mul(attempts.saturating_sub(1));

        attempt_wait
            .saturating_add(backoff_wait)
            .as_millis()
            .min(u128::from(u64::MAX)) as u64
    }
}

/// Namespace for opening the single write transaction of a unit of work.
pub struct SqliteUnitOfWork;

impl SqliteUnitOfWork {
    /// Opens the one and only BEGIN IMMEDIATE using the default bounded
    /// retry policy.
    pub fn begin(connection: &mut Connection) -> Result<ActiveWriteTx<'_>, StorageError> {
        Self::begin_with_config(connection, UowRetryConfig::default())
    }

    /// Opens the one and only BEGIN IMMEDIATE using an explicit retry policy.
    ///
    /// Only SQLITE_BUSY and SQLITE_LOCKED trigger another attempt.
    ///
    /// The connection's existing busy timeout is restored before returning.
    pub fn begin_with_config(
        connection: &mut Connection,
        config: UowRetryConfig,
    ) -> Result<ActiveWriteTx<'_>, StorageError> {
        let max_attempts = config.max_attempts.max(1);

        // rusqlite does not implement FromSql for u64.
        let original_busy_timeout_ms: u64 = connection
            .query_row("PRAGMA busy_timeout", [], |row| row.get::<_, i64>(0))
            .ok()
            .and_then(|ms| u64::try_from(ms).ok())
            .ok_or(StorageError::TransactionUnavailable)?;

        // Temporarily install the smaller per-attempt timeout.
        if connection
            .busy_timeout(config.per_attempt_busy_timeout)
            .is_err()
        {
            let _ = restore_busy_timeout(connection, original_busy_timeout_ms);
            return Err(StorageError::TransactionUnavailable);
        }

        for attempt in 1..=max_attempts {
            // execute_batch returns Result<(), SqliteError>, so no
            // Transaction<'_> borrow survives across the loop iteration.
            match connection.execute_batch("BEGIN IMMEDIATE") {
                Ok(()) => {
                    // Restore the caller's timeout while the transaction
                    // is active. busy_timeout is connection-scoped.
                    if connection
                        .busy_timeout(Duration::from_millis(original_busy_timeout_ms))
                        .is_err()
                    {
                        // No guard has been returned yet; explicitly roll
                        // back before returning the error.
                        let _ = connection.execute_batch("ROLLBACK");
                        let _ = restore_busy_timeout(connection, original_busy_timeout_ms);

                        return Err(StorageError::TransactionUnavailable);
                    }

                    return Ok(ActiveWriteTx {
                        connection,
                        committed: false,
                    });
                }

                Err(error) if is_retryable_lock_error(&error) => {
                    if attempt == max_attempts {
                        restore_busy_timeout(connection, original_busy_timeout_ms)?;

                        return Err(StorageError::WriteLockBusy {
                            attempts: attempt,
                            timeout_ms: config.timeout_ms(max_attempts),
                        });
                    }

                    thread::sleep(config.retry_backoff);
                }

                Err(_) => {
                    restore_busy_timeout(connection, original_busy_timeout_ms)?;

                    return Err(StorageError::WriteTransactionFailed { attempts: attempt });
                }
            }
        }

        unreachable!("max_attempts is normalized to at least one")
    }
}

/// Returns whether an SQLite error represents retryable lock contention.
fn is_retryable_lock_error(error: &SqliteError) -> bool {
    matches!(
        error,
        SqliteError::SqliteFailure(code, _)
            if matches!(
                code.code,
                ErrorCode::DatabaseBusy | ErrorCode::DatabaseLocked
            )
    )
}

/// Restores the connection's original busy timeout.
fn restore_busy_timeout(connection: &Connection, timeout_ms: u64) -> Result<(), StorageError> {
    connection
        .busy_timeout(Duration::from_millis(timeout_ms))
        .map_err(|_| StorageError::TransactionUnavailable)
}

impl SqliteMemoryStorage {
    /// Opens the single write transaction for this storage handle.
    pub fn begin_write(&mut self) -> Result<ActiveWriteTx<'_>, StorageError> {
        SqliteUnitOfWork::begin(&mut self.connection)
    }
}

/// Exclusive write handle produced by the single BEGIN IMMEDIATE.
///
/// The guard owns no SQLite connection. It borrows the connection whose
/// transaction it manages. Dropping an uncommitted guard rolls back.
///
/// The connection accessor is crate-private: external consumers cannot reach
/// the underlying connection through this guard.
///
/// ```compile_fail,E0624
/// use memory_storage_sqlite::uow::ActiveWriteTx;
///
/// fn external_access_is_rejected(tx: &ActiveWriteTx<'_>) {
///     let _ = tx.connection();
/// }
/// ```
pub struct ActiveWriteTx<'conn> {
    connection: &'conn Connection,
    committed: bool,
}

impl ActiveWriteTx<'_> {
    /// The connection bound to this transaction. Statements executed here
    /// run inside it; there is no second connection to reach.
    ///
    /// Crate-private on purpose: a `&Connection` still admits
    /// `unchecked_transaction()` and `execute_batch("BEGIN ...")`, so handing
    /// it to another crate would let callers bypass the single coordinator.
    pub(crate) fn connection(&self) -> &Connection {
        self.connection
    }

    /// The single commit point of the unit of work.
    pub fn commit(mut self) -> Result<(), StorageError> {
        self.connection
            .execute_batch("COMMIT")
            .map_err(|_| StorageError::TransactionUnavailable)?;

        self.committed = true;
        Ok(())
    }
}

impl Drop for ActiveWriteTx<'_> {
    fn drop(&mut self) {
        if !self.committed {
            let _ = self.connection.execute_batch("ROLLBACK");
        }
    }
}

#[cfg(test)]
mod tests {
    use super::SqliteUnitOfWork;
    use rusqlite::Connection;

    #[test]
    fn dropping_uncommitted_write_tx_rolls_back_insert() {
        let mut connection = Connection::open_in_memory().unwrap();

        connection
            .execute_batch(
                "CREATE TABLE uow_rollback_test (
                    id INTEGER PRIMARY KEY
                )",
            )
            .unwrap();

        {
            let tx = SqliteUnitOfWork::begin(&mut connection).unwrap();

            tx.connection()
                .execute("INSERT INTO uow_rollback_test (id) VALUES (1)", [])
                .unwrap();

            let count_inside: i64 = tx
                .connection()
                .query_row("SELECT COUNT(*) FROM uow_rollback_test", [], |row| {
                    row.get(0)
                })
                .unwrap();

            assert_eq!(
                count_inside, 1,
                "the uncommitted insert must be visible inside its transaction"
            );
        }

        let count_after_drop: i64 = connection
            .query_row("SELECT COUNT(*) FROM uow_rollback_test", [], |row| {
                row.get(0)
            })
            .unwrap();

        assert_eq!(
            count_after_drop, 0,
            "dropping an uncommitted ActiveWriteTx must roll back its insert"
        );
    }

    #[test]
    fn begin_with_config_restores_original_busy_timeout_while_transaction_is_active() {
        use super::UowRetryConfig;
        use std::time::Duration;

        let mut connection = Connection::open_in_memory().unwrap();
        let original_timeout = Duration::from_secs(5);

        connection.busy_timeout(original_timeout).unwrap();

        let config = UowRetryConfig {
            max_attempts: 3,
            per_attempt_busy_timeout: Duration::from_millis(10),
            retry_backoff: Duration::from_millis(100),
        };

        let tx = SqliteUnitOfWork::begin_with_config(&mut connection, config).unwrap();

        let actual_timeout_ms: i64 = tx
            .connection()
            .query_row("PRAGMA busy_timeout", [], |row| row.get(0))
            .unwrap();

        assert_eq!(
            actual_timeout_ms, 5_000,
            "successful begin must restore the caller's original busy timeout while the transaction is active"
        );

        tx.commit().unwrap();
    }
}

```

## 已写好的复现测试：crates/memory-storage-sqlite/src/commit_boundary_tests.rs（逐字）
它目前在未实现复验的代码上 3 个用例全红（`commit` 静默成功）。你要让它转绿，并把断言从 `result.is_err()` 升级为**精确错误变体断言**（禁止 `is_err()`），再加一条正向用例（三项都匹配 → 提交成功且数据可见，断言具体值）。
```rust
﻿//! `#2185`: the commit boundary re-verifies the three authority dimensions
//! inside the caller's write transaction, and a refused commit rolls the whole
//! unit of work back.
//!
//! These tests are deliberately in-crate: only the crate itself may run SQL on
//! an `ActiveWriteTx` connection, and the proof needs that same connection to
//! move the watermarks while the transaction is open.

use crate::uow::ActiveWriteTx;
use crate::SqliteMemoryStorage;
use rusqlite::{params, Connection};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

fn temp_db(label: &str) -> PathBuf {
    static NEXT_ID: AtomicU64 = AtomicU64::new(0);

    let unique = NEXT_ID.fetch_add(1, Ordering::Relaxed);
    std::env::temp_dir().join(format!(
        "commit-boundary-{label}-{}-{unique}.sqlite",
        std::process::id()
    ))
}

fn storage(label: &str) -> (PathBuf, SqliteMemoryStorage) {
    let path = temp_db(label);
    let store = SqliteMemoryStorage::open(&path).expect("open file-backed storage");
    (path, store)
}

fn authority_schema(tx: &ActiveWriteTx<'_>) {
    SqliteMemoryStorage::init_authoritative_fence_schema(tx.connection())
        .expect("initialize D authority schema");
}

fn insert_memory(tx: &ActiveWriteTx<'_>, memory_id: &str) {
    tx.connection()
        .execute(
            "INSERT INTO memories (memory_id, scope_json, current_version_id, memory_json)
             VALUES (?1, '[]', NULL, '{}')",
            params![memory_id],
        )
        .expect("insert memory inside the unit of work");
}

fn insert_version(tx: &ActiveWriteTx<'_>, memory_id: &str, version_number: u64) {
    tx.connection()
        .execute(
            "INSERT INTO versions (
                version_id, memory_id, version_number, parent_version_id,
                scope_json, version_json, commit_sequence
             ) VALUES (?1, ?2, ?3, NULL, '[]', '{}', ?3)",
            params![
                format!("{memory_id}-v{version_number}"),
                memory_id,
                version_number as i64
            ],
        )
        .expect("insert version inside the unit of work");
}

fn memory_count(path: &Path, memory_id: &str) -> i64 {
    Connection::open(path)
        .expect("open verification connection")
        .query_row(
            "SELECT COUNT(*) FROM memories WHERE memory_id = ?1",
            params![memory_id],
            |row| row.get(0),
        )
        .expect("count memories")
}

fn max_version_number(path: &Path, memory_id: &str) -> i64 {
    Connection::open(path)
        .expect("open verification connection")
        .query_row(
            "SELECT COALESCE(MAX(version_number), 0) FROM versions WHERE memory_id = ?1",
            params![memory_id],
            |row| row.get(0),
        )
        .expect("read aggregate revision")
}

#[test]
fn permission_epoch_advance_inside_the_transaction_refuses_commit() {
    let (path, mut store) = storage("epoch");

    let mut tx = store.begin_write().expect("begin unit of work");
    authority_schema(&tx);
    insert_memory(&tx, "m-epoch");

    tx.connection()
        .execute(
            "UPDATE canonical_authority_watermarks SET max_i_permission_epoch = 2 WHERE singleton = 1",
            [],
        )
        .expect("advance the I permission epoch inside the open transaction");

    let result = tx.commit();
    assert!(
        result.is_err(),
        "commit must be refused once PermissionEpoch advanced inside the transaction"
    );

    assert_eq!(
        memory_count(&path, "m-epoch"),
        0,
        "a commit refused at the boundary must roll the unit of work back"
    );
}

#[test]
fn forget_fence_advance_inside_the_transaction_refuses_commit() {
    let (path, mut store) = storage("fence");

    let mut tx = store.begin_write().expect("begin unit of work");
    authority_schema(&tx);
    insert_memory(&tx, "m-fence");

    tx.connection()
        .execute(
            "UPDATE canonical_authority_watermarks SET max_d_fence_generation = 7 WHERE singleton = 1",
            [],
        )
        .expect("advance the D forget fence inside the open transaction");

    let result = tx.commit();
    assert!(
        result.is_err(),
        "commit must be refused once the ForgetFence watermark advanced inside the transaction"
    );

    assert_eq!(
        memory_count(&path, "m-fence"),
        0,
        "a commit refused at the boundary must roll the unit of work back"
    );
}

#[test]
fn revision_mismatch_inside_the_transaction_refuses_commit() {
    let (path, mut store) = storage("revision");

    let mut tx = store.begin_write().expect("begin unit of work");
    authority_schema(&tx);
    insert_memory(&tx, "m-rev");
    insert_version(&tx, "m-rev", 1);

    // The caller guarded the aggregate at revision 1; the unit of work then
    // appended revision 2 on its own.
    insert_version(&tx, "m-rev", 2);

    let result = tx.commit();
    assert!(
        result.is_err(),
        "commit must be refused when the CAS revision moved away from the expected revision"
    );

    assert_eq!(
        max_version_number(&path, "m-rev"),
        1,
        "a CAS conflict must roll the appended revision back"
    );
}

```

## 输出格式（严格遵守）
只输出三个 fenced 代码块，顺序如下，不要任何解释文字：
1. ```rust  —— `uow.rs` 的**完整最终内容**（整文件，可直接覆盖；保留原有全部文档注释与既有测试模块）。
2. ```rust  —— `commit_boundary_tests.rs` 的**完整最终内容**（4 个用例：epoch / fence / revision / 正向；断言精确变体与具体值）。
3. ```text  —— 需要改动 `lib.rs` 的行（若无需改动写 `none`）。
