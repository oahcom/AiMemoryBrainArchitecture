你是 Rust 代码产出方。任务：把一个旧分支里的两个回归测试移植到当前 main，且语义不得降级。你只需要产出**可直接落盘的测试代码**，不要改生产 API，不要写解释性散文。

## 0. 背景

仓库：oahcom/AiMemoryBrainArchitecture，crate：`crates/memory-event-store-sqlite`。
当前 main sha：`e71f89de11239c79d0e002896a125bc581fbad48`。
旧分支：`fix/c4-event-store-append-only`，tip `eb54f2fba62fba1676f98bf76fe6d4eff6c12b1f`。
两个测试名在 origin/main 上都不存在（`git grep` 退出码 1）。

旧分支里这两个测试是红的→绿的反证对象，语义必须保持：
- 测试 A：已 accepted 的事件与其 payload 的 UPDATE 必须被拒，且表中行内容不变（含 payload digest/bytes 与事件行字段）。
- 测试 B：被拒绝的 accept 不消耗 sequence；cursor 仍是独占上界（read_after(seq) 不含 seq 自身）。

## 1. 我在当前 main 上实测到的关键事实（决定测试 A 能否原样表达）

1. 旧分支的 `initialize()` 里有三条 append-only 触发器：
   `accepted_events_no_update` / `event_payloads_no_update` / `compile_outbox_no_update`（BEFORE UPDATE ... RAISE(ABORT,...)）。
2. **当前 main 完全没有这些触发器**：`git grep 'CREATE TRIGGER' origin/main -- crates/memory-event-store-sqlite` 无命中；`git log -S accepted_events_no_update --all` 只命中旧分支上未合并的两个提交（20f23c5800 / 4f306ae313 "fix(c4): reject in-place updates..."，PR #1972 仍开着）。
3. main 的 `initialize(tx: &ActiveWriteTx<'_>)` 逐条 `tx.execute(...)`；`ActiveWriteTx` 只有 `execute / query_row / query_collect / last_insert_rowid / commit / commit_verified`，**没有 execute_batch**，且 #2457 的提交说明明确写了 "reject transaction-control and multi-statement SQL in ActiveWriteTx"。
4. 我做了实验：把旧分支那三条 `CREATE TRIGGER ... BEGIN ... END` 用 `tx.execute(...)` 塞进 main 的 `initialize()`，`SqliteEventStore::in_memory()` 立即返回 `EventStoreError::TransactionUnavailable`，crate 内 58 个 lib 测试里 24 个全红（accept 路径全挂）。也就是说：**在不动生产/API 的前提下，main 无法安装这三条触发器。**
5. 另外，main 现有测试本来就在裸 SQL 里 UPDATE 这两张表并依赖其成功：`payload.rs` 的 `read_after_fails_closed_on_empty_persisted_scope_list` / `read_after_fails_closed_on_invalid_persisted_scope_ref`（先 `UPDATE accepted_events SET scope_json=...`），`forget_fence.rs` 的 `malformed_scope_refuses_activation_without_partial_change`（`UPDATE accepted_events SET scope_json='not-json'`）。加触发器会连带打断它们，进一步超出"纯测试增量"的范围。

结论（你要正面处理，不许静默降级）：**测试 A 的"UPDATE 被 SQL 层拒绝"在当前 main 上不可表达**，除非改生产代码（新增 ActiveWriteTx 批量 DDL 能力 + 重写 3 个既有测试），那超出本 PR 允许的范围。
main 现在真正成立且可证伪的是：**敌意写入（绕过 API 的裸 SQL UPDATE）篡改了 payload bytes / envelope / scope 之后，读取路径必须 fail-closed 且不得把篡改后的值当成事实返回**（`read_after` 与 `pending_compile_intents` 都做 digest 三方比对：event 行声明的 digest、payload 行 verified_digest、以及重算 digest；envelope.payload_digest 也要一致）。

## 2. 当前 main 的相关源码

### 2.1 `crates/memory-event-store-sqlite/src/lib.rs` — `initialize()`（main，无触发器）
```rust
    fn initialize(tx: &ActiveWriteTx<'_>) -> Result<(), EventStoreError> {
        tx.execute(
            "CREATE TABLE IF NOT EXISTS accepted_events (
                event_row INTEGER PRIMARY KEY AUTOINCREMENT,
                producer_actor_ref TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                scope_json TEXT NOT NULL,
                envelope_json TEXT NOT NULL,
                accepted_at TEXT NOT NULL,
                processing_state_json TEXT NOT NULL,
                UNIQUE(producer_actor_ref, idempotency_key)
            )",
            [],
        )
        .map_err(|_| EventStoreError::TransactionUnavailable)?;

        tx.execute(
            "CREATE TABLE IF NOT EXISTS event_payloads (
                event_row INTEGER PRIMARY KEY REFERENCES accepted_events(event_row) ON DELETE RESTRICT,
                payload_bytes BLOB NOT NULL,
                verified_digest TEXT NOT NULL
            )",
            [],
        )
        .map_err(|_| EventStoreError::TransactionUnavailable)?;

        tx.execute(
            "CREATE TABLE IF NOT EXISTS compile_outbox (
                outbox_row INTEGER PRIMARY KEY AUTOINCREMENT,
                event_row INTEGER NOT NULL UNIQUE REFERENCES accepted_events(event_row) ON DELETE RESTRICT,
                intent_kind TEXT NOT NULL CHECK (intent_kind = 'compile'),
                created_at TEXT NOT NULL
            )",
            [],
        )
        .map_err(|_| EventStoreError::TransactionUnavailable)?;

        tx.execute(
            "INSERT OR IGNORE INTO compile_outbox (event_row, intent_kind, created_at)
             SELECT event_row, 'compile', accepted_at FROM accepted_events",
            [],
        )
        .map_err(|_| EventStoreError::TransactionUnavailable)?;

        Ok(())
    }
```

### 2.2 `lib.rs` — accept 路径与 sequence 的物理来源（main）
```rust
    pub fn accept_event_row_in_transaction(
        tx: &ActiveWriteTx<'_>,
        envelope: EventEnvelope,
        scope: &[ScopeRef],
    ) -> Result<i64, EventStoreError> {
        Self::validate_envelope(&envelope, scope)?;

        let existing = tx
            .query_row(
                "SELECT event_row, payload_digest, scope_json
                 FROM accepted_events
                 WHERE producer_actor_ref = ?1
                   AND idempotency_key = ?2",
                params![
                    envelope.producer_actor_ref.as_str(),
                    envelope.idempotency_key
                ],
                |row| {
                    Ok((
                        row.get::<_, i64>(0)?,
                        row.get::<_, String>(1)?,
                        row.get::<_, String>(2)?,
                    ))
                },
            )
            .optional()
            .map_err(|_| EventStoreError::TransactionUnavailable)?;

        if let Some((row_id, digest, scope_json)) = existing {
            Self::scope_allowed(&scope_json, scope)?;

            if digest != envelope.payload_digest {
                return Err(EventStoreError::IdempotencyConflict);
            }

            return Ok(row_id);
        }

        let accepted_at = Self::now();
        let state_json = Self::encode(&ProcessingState::Pending)?;
        let scope_json = Self::encode(&envelope.scope_refs)?;
        let envelope_json = Self::encode(&envelope)?;

        tx.execute(
            "INSERT INTO accepted_events
             (
                 producer_actor_ref,
                 idempotency_key,
                 payload_digest,
                 scope_json,
                 envelope_json,
                 accepted_at,
                 processing_state_json
             )
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7)",
            params![
                envelope.producer_actor_ref.as_str(),
                envelope.idempotency_key,
                envelope.payload_digest,
                scope_json,
                envelope_json,
                accepted_at,
                state_json
            ],
        )
        .map_err(|_| EventStoreError::TransactionUnavailable)?;

        tx.query_row("SELECT last_insert_rowid()", [], |row| row.get::<_, i64>(0))
            .map_err(|_| EventStoreError::TransactionUnavailable)
    }
```

### 2.3 `lib.rs` — 现有 `#[cfg(test)] mod tests` 头部与 helper（main）
```rust
#[cfg(test)]
mod tests {
    use super::*;
    use memory_domain::ScopeKind;
    use memory_event_store::EventClassification;

    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }
    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: id("scope-1"),
            scope_kind: ScopeKind::User,
            namespace_key: "user:scope-1".into(),
        }
    }
    fn envelope(key: &str, digest: &str) -> EventEnvelope {
        EventEnvelope {
            event_kind: "observation".into(),
            source_type: "test".into(),
            source_id: id("source-1"),
            producer_actor_ref: id("actor-1"),
            scope_refs: vec![scope()],
            event_time: None,
            payload_ref: "payload://source-1".into(),
            payload_digest: digest.into(),
            classification: EventClassification::Observed,
            idempotency_key: key.into(),
            retention_class: "default".into(),
            correlation_id: id("correlation-1"),
        }
    }

    fn envelope_with_payload(key: &str, payload: &[u8]) -> EventEnvelope {
        envelope(key, &super::payload::digest(payload))
    }

    fn path() -> std::path::PathBuf {
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        std::env::temp_dir().join(format!("event-store-{}-{nonce}.sqlite", std::process::id()))
    }
    fn cleanup(path: &Path) {
        let _ = std::fs::remove_file(path);
        let _ = std::fs::remove_file(path.with_extension("sqlite-wal"));
        let _ = std::fs::remove_file(path.with_extension("sqlite-shm"));
    }

```
（该 mod 内已有测试名示例：`pending_compile_intents_returns_accepted_events_in_insertion_order`、`physical_row_identifiers_are_sealed_storage_types`、`pending_compile_intents_fails_closed_when_stored_bytes_are_tampered`、`pending_compile_intents_preserve_acceptance_order_after_clock_rollback`、`same_producer_key_with_different_digest_conflicts`、`status_and_replay_hide_existing_events_from_invisible_scopes`、`empty_scope_and_missing_payload_identity_are_rejected`。注意 `AcceptedEventRow`/`CompileOutboxRow` 是 tuple struct，crate 内测试可以直接 `AcceptedEventRow(x)` 构造并用 `.0` 取内层。）

### 2.4 `crates/memory-event-store-sqlite/src/payload.rs` — trait 与 accept_with_payload / read_after（main）
```rust
pub trait PayloadEventStoreExt {
    fn accept_with_payload(
        &mut self,
        envelope: EventEnvelope,
        payload_bytes: &[u8],
        scope: &[ScopeRef],
    ) -> Result<AcceptedReceipt, EventStoreError>;
    fn read_after(
        &self,
        after_sequence: i64,
        limit: usize,
        scope: &[ScopeRef],
    ) -> Result<Vec<StoredEvent>, EventStoreError>;
}
```
```rust
impl PayloadEventStoreExt for SqliteEventStore {
    fn accept_with_payload(
        &mut self,
        envelope: EventEnvelope,
        payload_bytes: &[u8],
        scope: &[ScopeRef],
    ) -> Result<AcceptedReceipt, EventStoreError> {
        validate_envelope(&envelope, scope)?;
        let actual_digest = digest(payload_bytes);
        if envelope.payload_digest != actual_digest {
            return Err(EventStoreError::PayloadIntegrityMismatch);
        }
        let tx = self
            .connection
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(|_| EventStoreError::TransactionUnavailable)?;

        // TO_VALIDATE: preserve the existing namespace until the identity Owner freezes
        // ProducerIdentity + Scope + IdempotencyKey and canonical equality.
        let existing = tx
            .query_row(
                "SELECT event_row, payload_digest, scope_json, accepted_at, processing_state_json
             FROM accepted_events WHERE producer_actor_ref = ?1 AND idempotency_key = ?2",
                params![
                    envelope.producer_actor_ref.as_str(),
                    envelope.idempotency_key
                ],
                |row| {
                    Ok((
                        row.get::<_, i64>(0)?,
                        row.get::<_, String>(1)?,
                        row.get::<_, String>(2)?,
                        row.get::<_, String>(3)?,
                        row.get::<_, String>(4)?,
                    ))
                },
            )
            .optional()
            .map_err(|_| EventStoreError::TransactionUnavailable)?;

        if let Some((row_id, stored_digest, scope_json, accepted_at, state_json)) = existing {
            check_scope(&scope_json, scope)?;
            if stored_digest != actual_digest {
                return Err(EventStoreError::IdempotencyConflict);
            }
            let stored_bytes = tx
                .query_row(
                    "SELECT payload_bytes FROM event_payloads WHERE event_row = ?1",
                    params![row_id],
                    |row| row.get::<_, Vec<u8>>(0),
                )
                .optional()
                .map_err(|_| EventStoreError::TransactionUnavailable)?;
            match stored_bytes {
                Some(bytes) if bytes != payload_bytes => {
                    return Err(EventStoreError::PayloadIntegrityMismatch)
                }
                Some(_) => {}
                None => {
                    tx.execute(
                        "INSERT INTO event_payloads (event_row, payload_bytes, verified_digest) VALUES (?1, ?2, ?3)",
                        params![row_id, payload_bytes, actual_digest],
                    ).map_err(|_| EventStoreError::TransactionUnavailable)?;
                }
            }
            let original = receipt(row_id, accepted_at, stored_digest, &state_json)?;
            tx.commit()
                .map_err(|_| EventStoreError::TransactionUnavailable)?;
            return Ok(original);
        }

        let accepted_at = SqliteEventStore::now();
        let state_json = encode(&ProcessingState::Pending)?;
        let scope_json = encode(&envelope.scope_refs)?;
        let envelope_json = encode(&envelope)?;
        tx.execute(
            "INSERT INTO accepted_events
             (producer_actor_ref, idempotency_key, payload_digest, scope_json, envelope_json, accepted_at, processing_state_json)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7)",
            params![envelope.producer_actor_ref.as_str(), envelope.idempotency_key, envelope.payload_digest,
                    scope_json, envelope_json, accepted_at, state_json],
        ).map_err(|_| EventStoreError::TransactionUnavailable)?;
        let row_id = tx.last_insert_rowid();
        tx.execute(
            "INSERT INTO event_payloads (event_row, payload_bytes, verified_digest) VALUES (?1, ?2, ?3)",
            params![row_id, payload_bytes, actual_digest],
        ).map_err(|_| EventStoreError::TransactionUnavailable)?;
        tx.execute(
            "INSERT INTO compile_outbox (event_row, intent_kind, created_at) VALUES (?1, 'compile', ?2)",
            params![row_id, accepted_at],
        ).map_err(|_| EventStoreError::TransactionUnavailable)?;
        let accepted = receipt(row_id, accepted_at, actual_digest, &state_json)?;
        tx.commit()
            .map_err(|_| EventStoreError::TransactionUnavailable)?;
        Ok(accepted)
    }

    fn read_after(
```

### 2.5 `payload.rs` — 现有 `#[cfg(test)] mod tests` 头部与 helper（main）
```rust
#[cfg(test)]
mod tests {
    use super::*;
    use memory_domain::ScopeKind;
    use memory_event_store::EventClassification;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }
    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: id("scope-1"),
            scope_kind: ScopeKind::User,
            namespace_key: "user:scope-1".into(),
        }
    }
    fn envelope(key: &str, payload: &[u8]) -> EventEnvelope {
        EventEnvelope {
            event_kind: "observation".into(),
            source_type: "test".into(),
            source_id: id("source-1"),
            producer_actor_ref: id("actor-1"),
            scope_refs: vec![scope()],
            event_time: None,
            payload_ref: "payload://source-1".into(),
            payload_digest: digest(payload),
            classification: EventClassification::Observed,
            idempotency_key: key.into(),
            retention_class: "default".into(),
            correlation_id: id("correlation-1"),
        }
    }
    fn path() -> std::path::PathBuf {
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        std::env::temp_dir().join(format!(
            "event-payload-{}-{nonce}.sqlite",
            std::process::id()
        ))
    }
    fn cleanup(path: &std::path::Path) {
        let _ = std::fs::remove_file(path);
        let _ = std::fs::remove_file(path.with_extension("sqlite-wal"));
        let _ = std::fs::remove_file(path.with_extension("sqlite-shm"));
    }

```
（该 mod 内已有测试名示例：`payload_append_receipt_and_ordered_read_survive_reopen`、`payload_digest_mismatch_is_rejected_before_append`、`read_after_skips_non_intersecting_scopes_and_limits_visible_rows`、`read_after_fails_closed_on_empty_persisted_scope_list`、`read_after_fails_closed_on_invalid_persisted_scope_ref`、`read_after_paginates_interleaved_scope_rows_by_visible_limit`、`duplicate_payload_append_returns_original_receipt_without_duplicate_rows`。）

## 3. 旧分支上的原始测试（含它们依赖的 helper）

### 3.1 旧 `lib.rs` 测试 mod 的 helper
```rust
#[cfg(test)]
mod tests {
    use super::*;
    use memory_domain::ScopeKind;
    use memory_event_store::EventClassification;

    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }
    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: id("scope-1"),
            scope_kind: ScopeKind::User,
            namespace_key: "user:scope-1".into(),
        }
    }
    fn envelope(key: &str, digest: &str) -> EventEnvelope {
        EventEnvelope {
            event_kind: "observation".into(),
            source_type: "test".into(),
            source_id: id("source-1"),
            producer_actor_ref: id("actor-1"),
            scope_refs: vec![scope()],
            event_time: None,
            payload_ref: "payload://source-1".into(),
            payload_digest: digest.into(),
            classification: EventClassification::Observed,
            idempotency_key: key.into(),
            retention_class: "default".into(),
            correlation_id: id("correlation-1"),
        }
    }

    fn envelope_with_payload(key: &str, payload: &[u8]) -> EventEnvelope {
        envelope(key, &super::payload::digest(payload))
    }

    fn path() -> std::path::PathBuf {
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        std::env::temp_dir().join(format!("event-store-{}-{nonce}.sqlite", std::process::id()))
    }
    fn cleanup(path: &Path) {
        let _ = std::fs::remove_file(path);
        let _ = std::fs::remove_file(path.with_extension("sqlite-wal"));
        let _ = std::fs::remove_file(path.with_extension("sqlite-shm"));
    }
```

### 3.2 旧测试 A（原样，`eb54f2f:.../lib.rs:853`）
```rust
    #[test]
    fn accepted_event_and_payload_updates_are_rejected_without_changing_rows() {
        let mut store = SqliteEventStore::in_memory().unwrap();
        let receipt = store
            .accept_with_payload(
                envelope_with_payload("immutable-1", b"original"),
                b"original",
                &[scope()],
            )
            .unwrap();
        let event_row = SqliteEventStore::row_id(&receipt.event_id).unwrap();

        let original_event: (String, String, String) = store
            .connection
            .query_row(
                "SELECT scope_json, envelope_json, accepted_at
                 FROM accepted_events WHERE event_row = ?1",
                params![event_row],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
            )
            .unwrap();
        let original_payload: (Vec<u8>, String) = store
            .connection
            .query_row(
                "SELECT payload_bytes, verified_digest
                 FROM event_payloads WHERE event_row = ?1",
                params![event_row],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .unwrap();

        assert!(store
            .connection
            .execute(
                "UPDATE accepted_events SET scope_json = '[]' WHERE event_row = ?1",
                params![event_row],
            )
            .is_err());

        assert!(store
            .connection
            .execute(
                "UPDATE event_payloads SET payload_bytes = ?1 WHERE event_row = ?2",
                params![b"tampered".to_vec(), event_row],
            )
            .is_err());

        let unchanged_event: (String, String, String) = store
            .connection
            .query_row(
                "SELECT scope_json, envelope_json, accepted_at
                 FROM accepted_events WHERE event_row = ?1",
                params![event_row],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
            )
            .unwrap();
        let unchanged_payload: (Vec<u8>, String) = store
            .connection
            .query_row(
                "SELECT payload_bytes, verified_digest
                 FROM event_payloads WHERE event_row = ?1",
                params![event_row],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .unwrap();

        assert_eq!(unchanged_event, original_event);
        assert_eq!(unchanged_payload, original_payload);
    }
```

### 3.3 旧 `payload.rs` 测试 mod 的 helper
```rust
#[cfg(test)]
mod tests {
    use super::*;
    use memory_domain::ScopeKind;
    use memory_event_store::EventClassification;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }
    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: id("scope-1"),
            scope_kind: ScopeKind::User,
            namespace_key: "user:scope-1".into(),
        }
    }
    fn envelope(key: &str, payload: &[u8]) -> EventEnvelope {
        EventEnvelope {
            event_kind: "observation".into(),
            source_type: "test".into(),
            source_id: id("source-1"),
            producer_actor_ref: id("actor-1"),
            scope_refs: vec![scope()],
            event_time: None,
            payload_ref: "payload://source-1".into(),
            payload_digest: digest(payload),
            classification: EventClassification::Observed,
            idempotency_key: key.into(),
            retention_class: "default".into(),
            correlation_id: id("correlation-1"),
        }
    }
    fn path() -> std::path::PathBuf {
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        std::env::temp_dir().join(format!(
            "event-payload-{}-{nonce}.sqlite",
            std::process::id()
        ))
    }
    fn cleanup(path: &std::path::Path) {
        let _ = std::fs::remove_file(path);
        let _ = std::fs::remove_file(path.with_extension("sqlite-wal"));
        let _ = std::fs::remove_file(path.with_extension("sqlite-shm"));
    }
```

### 3.4 旧测试 B（原样，`eb54f2f:.../payload.rs:529`）
```rust
    #[test]
    fn rejected_accept_does_not_consume_sequence_and_cursor_is_exclusive() {
        let mut store = SqliteEventStore::in_memory().unwrap();

        let first = store
            .accept_with_payload(envelope("sequence-1", b"first"), b"first", &[scope()])
            .unwrap();

        assert_eq!(
            store.accept_with_payload(envelope("rejected", b"rejected"), b"rejected", &[],),
            Err(EventStoreError::ScopeMismatch)
        );

        let second = store
            .accept_with_payload(envelope("sequence-2", b"second"), b"second", &[scope()])
            .unwrap();

        let first_sequence = first
            .event_id
            .as_str()
            .strip_prefix("event:")
            .unwrap()
            .parse::<i64>()
            .unwrap();
        let second_sequence = second
            .event_id
            .as_str()
            .strip_prefix("event:")
            .unwrap()
            .parse::<i64>()
            .unwrap();

        assert!(first_sequence > 0);
        assert_eq!(second_sequence, first_sequence + 1);

        let initial = store.read_after(0, 10, &[scope()]).unwrap();
        assert_eq!(initial.len(), 2);
        assert_eq!(initial[0].sequence, first_sequence);
        assert_eq!(initial[1].sequence, second_sequence);

        let after_first = store.read_after(first_sequence, 10, &[scope()]).unwrap();
        assert_eq!(after_first.len(), 1);
        assert_eq!(after_first[0].sequence, second_sequence);

        let after_second = store.read_after(second_sequence, 10, &[scope()]).unwrap();
        assert!(after_second.is_empty());

        let repeated = store.read_after(second_sequence, 10, &[scope()]).unwrap();
        assert!(repeated.is_empty());

        let count: i64 = store
            .connection
            .query_row("SELECT COUNT(*) FROM accepted_events", [], |row| row.get(0))
            .unwrap();
        assert_eq!(count, 2);
    }
```

## 4. 你要交付什么

严格按下面结构输出，代码块必须能直接粘贴落盘、在 `cargo test -p memory-event-store-sqlite --lib` 下编译通过：

1. `### 文件: crates/memory-event-store-sqlite/src/payload.rs` → 一个完整 `#[test] fn`，函数名保持 `rejected_accept_does_not_consume_sequence_and_cursor_is_exclusive`。放在现有 `mod tests` 内。若需要新增 `use`，写在函数体内（`use ...;` 局部 use）以免动 mod 头部；若必须动 mod 头部，单独列出「需追加的 use 行」并说明插在哪一行之后。断言要覆盖：被拒 accept 不消耗 sequence（第二条 accepted 的 event_row == 第一条 + 1）、`read_after(first_seq)` 恰好返回第二条、`read_after(second_seq)` 为空（cursor 独占上界）、被拒的那次没有留下行（`accepted_events` 计数为 2、`event_payloads` 计数为 2）。
2. `### 文件: crates/memory-event-store-sqlite/src/lib.rs` → 一个完整 `#[test] fn`。函数名保持 `accepted_event_and_payload_updates_are_rejected_without_changing_rows`。**因为 SQL 触发器在 main 不存在**，这个函数名下的断言必须是你在第 1 节结论里认可的那个可证伪替代：敌意裸 SQL 篡改 payload_bytes（以及 envelope_json / scope_json 之一）后，(a) `read_after` 必须返回 `Err(EventStoreError::PayloadIntegrityMismatch)`（篡改 payload 时）或 `Err(EventStoreError::TransactionUnavailable)`（scope_json 破坏时），(b) `pending_compile_intents` 同样 fail-closed，(c) 恢复被篡改行之前/之后，未篡改列（`accepted_events.envelope_json`、`accepted_at`、`payload_digest`、`event_payloads.verified_digest`）必须逐字节不变 —— 即断言"篡改只能被检测，不能被当成事实"。函数开头用 `//` 注释明确写出：main 未安装 append-only 触发器（PR #1972 未合并），SQL 层 UPDATE 拒绝在本 PR 范围外，此处证明的是篡改可检测且未篡改列不变。**不许**写 `assert!(...is_err())` 这种依赖并不存在的触发器的空断言，也不许写永远为真的断言。
3. `### 需要新增的 helper` —— 如果两个测试需要 main 里尚不存在的 helper，给出完整函数体并说明放哪；能复用既有 helper（`scope()`/`envelope()`/`envelope_with_payload()`/`id()`/`path()`/`cleanup()`）就不要新增。注意 `lib.rs` 的 `envelope()` 签名是 `(key: &str, digest: &str)`，`payload.rs` 的是 `(key: &str, payload: &[u8])`；`digest()` 在 `payload` 模块内是 `pub(super) fn digest`，`lib.rs` 测试里通过 `super::payload::digest(...)` 调用（已有 `envelope_with_payload` 封装）。
4. `### 不可表达项声明` —— 一句话说明测试 A 原始断言哪里不可表达、替代断言为何仍然可证伪（说清"把哪个生产行为改坏会让它变红"）。

约束：只写测试代码；不新增依赖；不用 `unwrap()` 掩盖错误路径（读路径的 Err 用 `assert_eq!` 精确匹配变体）；不写 `#[ignore]`；不写 `println!` 噪声。