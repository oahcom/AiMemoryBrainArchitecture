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
      last_verified_date: "2026-12-04"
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

# AID-2026-1011 Session Evidence - accepted-event mutation and cursor exclusivity

## Session role / use case

This record documents the AI-assisted authoring and coordinator verification of
work item AID-2026-1011: porting the two regression tests that are still
missing from PR #1972 (`fix/c4-event-store-append-only`, tip
`eb54f2fba62fba1676f98bf76fe6d4eff6c12b1f`) into the current
`memory-event-store-sqlite` API, without moving the rest of that branch.

The repository is based on `origin/main` at:

```text
e71f89de11239c79d0e002896a125bc581fbad48
```

## Actual AI input

The executed prompt snapshot is recorded at
`14-ai-development/work-items/AID-2026-1011/prompt-v1.md`.

Measured snapshot properties:

- SHA-256: `647f267644313f6a41395decfbc421db6f0181a04d984e2bbce1701aaef842c6`
- Bytes: `28631`
- Git blob: `c9528cd2e72c96d9c35d69a8d609b32cd46b1af1`

The prompt carried the two original test bodies and their helpers from
`eb54f2fba62f`, the current main sources of `lib.rs` and `payload.rs`
(`initialize`, the accept path, the read paths, and the existing test module
headers), and the measured finding that main carries no append-only triggers.
The test code was produced by a ChatGPT session
(`6b127297-de00-83ec-b4a0-2b6891edd892`, acct2) and applied verbatim. The
provenance of the prompt snapshot as an independently authenticated record of
model execution is NOT_VERIFIED.

## What is not expressible, and why

PR #1972's original assertion is that SQLite itself rejects `UPDATE
accepted_events` / `UPDATE event_payloads`. Current main never merged those
triggers (`git grep 'CREATE TRIGGER' origin/main -- crates/memory-event-store-sqlite`
has no hit; the only commits that added them, `20f23c5800` / `4f306ae313`,
exist only on the unmerged branch), and it cannot install them without a
production change: `ActiveWriteTx` exposes only `execute`, `query_row`,
`query_collect`, `last_insert_rowid`, `commit` and `commit_verified`, and
#2457 explicitly rejects multi-statement SQL, so `CREATE TRIGGER ... BEGIN ...
END` returns `EventStoreError::TransactionUnavailable`. Three existing tests
(`payload.rs`'s two `read_after_fails_closed_*` cases and `forget_fence.rs`'s
`malformed_scope_refuses_activation_without_partial_change`) also perform raw
`UPDATE`s on those tables and depend on them succeeding.

Restoring PR #1972's test body on this tree proves the gap: it exits `101` at
`crates/memory-event-store-sqlite/src/lib.rs:1228` on the
`assert!(...execute("UPDATE accepted_events ...").is_err())` line.

## Evidence

Red control 1 - PR #1972 test body on this tree: exit `101`, panicked at
`crates/memory-event-store-sqlite/src/lib.rs:1228`, `assertion failed:
store.connection.execute("UPDATE accepted_events SET scope_json = '[]' WHERE
event_row = ?1", ...)`.

Red control 2 - digest re-verification removed from `read_after`: the ported
test fails at `crates/memory-event-store-sqlite/src/lib.rs:1266`, `left: Ok([
StoredEvent { sequence: 1, ... payload_bytes: [116, 97, 109, 112, 101, 114, 101,
100] ... }])`, `right: Err(PayloadIntegrityMismatch)`.

Red control 3 - `read_after` filter changed from `e.event_row > ?1` to `>=`:
the ported sequence test fails at
`crates/memory-event-store-sqlite/src/payload.rs:598`, `left: 2`, `right: 1`.

Green, after applying the patch:

- `cargo test -p memory-event-store-sqlite --lib`: 60 passed, 0 failed (58
  before the patch).
- `cargo test -p memory-event-store-sqlite`: all unit, integration and doc
  test targets pass.

## Scope boundary

Only `#[cfg(test)]` code inside `crates/memory-event-store-sqlite/src/lib.rs`
and `crates/memory-event-store-sqlite/src/payload.rs` is added. No production
function, public API, SQL schema, dependency or `Cargo.lock` entry changes.

## Not asserted

Exact-Head CI, independent review and Owner acceptance are not asserted by this
record.

## AI-visible output

The assistant output below is the reply the ChatGPT session returned for the
executed prompt, copied verbatim from
`scripts/accounts/acct2/replies/reply-6b127297-155858.md` (conversation
`6b127297-de00-83ec-b4a0-2b6891edd892`). It is the source of the two test
functions that this PR applies; the only later change to them is `cargo fmt`.

````text
# reply for 6b127297 (prompt prompt1.md)

### 文件: `crates/memory-event-store-sqlite/src/payload.rs`

```rust
    #[test]
    fn rejected_accept_does_not_consume_sequence_and_cursor_is_exclusive() {
        let mut store = SqliteEventStore::in_memory().unwrap();

        let first = store
            .accept_with_payload(
                envelope("sequence-1", b"first"),
                b"first",
                &[scope()],
            )
            .unwrap();

        assert_eq!(
            store.accept_with_payload(
                envelope("rejected", b"rejected"),
                b"rejected",
                &[],
            ),
            Err(EventStoreError::ScopeMismatch)
        );

        let second = store
            .accept_with_payload(
                envelope("sequence-2", b"second"),
                b"second",
                &[scope()],
            )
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

        let first_event_row = SqliteEventStore::row_id(&first.event_id).unwrap();
        let second_event_row = SqliteEventStore::row_id(&second.event_id).unwrap();

        assert!(first_sequence > 0);
        assert_eq!(second_sequence, first_sequence + 1);

        // The physical AUTOINCREMENT sequence must not advance on rejection.
        assert_eq!(second_event_row, first_event_row + 1);

        let after_first = store
            .read_after(first_sequence, 10, &[scope()])
            .unwrap();

        assert_eq!(after_first.len(), 1);
        assert_eq!(after_first[0].sequence, second_sequence);

        // read_after uses an exclusive cursor: the cursor row itself is excluded.
        let after_second = store
            .read_after(second_sequence, 10, &[scope()])
            .unwrap();

        assert!(after_second.is_empty());

        let accepted_count: i64 = store
            .connection
            .query_row(
                "SELECT COUNT(*) FROM accepted_events",
                [],
                |row| row.get(0),
            )
            .unwrap();

        let payload_count: i64 = store
            .connection
            .query_row(
                "SELECT COUNT(*) FROM event_payloads",
                [],
                |row| row.get(0),
            )
            .unwrap();

        assert_eq!(accepted_count, 2);
        assert_eq!(payload_count, 2);
    }
```

### 文件: `crates/memory-event-store-sqlite/src/lib.rs`

```rust
    #[test]
    fn accepted_event_and_payload_updates_are_rejected_without_changing_rows() {
        // main has not installed append-only triggers (PR #1972 is unmerged).
        // Rejecting UPDATE at the SQL layer is outside this PR's scope.
        // This test proves that hostile SQL tampering is detected and that
        // columns not targeted by the hostile UPDATE remain byte-for-byte unchanged.

        let mut store = SqliteEventStore::in_memory().unwrap();
        let original_bytes = b"original";
        let receipt = store
            .accept_with_payload(
                envelope_with_payload("immutable-1", original_bytes),
                original_bytes,
                &[scope()],
            )
            .unwrap();

        let event_row = SqliteEventStore::row_id(&receipt.event_id).unwrap();

        let original_event: (String, String, String, String) = store
            .connection
            .query_row(
                "SELECT envelope_json, accepted_at, payload_digest, scope_json
                 FROM accepted_events WHERE event_row = ?1",
                params![event_row],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?)),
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

        let unchanged_columns = || -> (String, String, String, String) {
            store
                .connection
                .query_row(
                    "SELECT envelope_json, accepted_at, payload_digest,
                            (SELECT verified_digest FROM event_payloads
                             WHERE event_row = accepted_events.event_row)
                     FROM accepted_events WHERE event_row = ?1",
                    params![event_row],
                    |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?)),
                )
                .unwrap()
        };

        let original_untampered_columns = (
            original_event.0.clone(),
            original_event.1.clone(),
            original_event.2.clone(),
            original_payload.1.clone(),
        );

        // Hostile UPDATE bypasses the public append API and changes payload bytes.
        store
            .connection
            .execute(
                "UPDATE event_payloads SET payload_bytes = ?1 WHERE event_row = ?2",
                params![b"tampered".to_vec(), event_row],
            )
            .unwrap();

        // read_after must compare the declared, verified and recomputed digests.
        assert_eq!(
            store.read_after(0, 10, &[scope()]),
            Err(EventStoreError::PayloadIntegrityMismatch),
        );

        // The compiler-facing read path must independently fail closed.
        assert_eq!(
            store.pending_compile_intents(),
            Err(EventStoreError::PayloadIntegrityMismatch),
        );

        // Payload tampering must not silently alter any other persisted column.
        assert_eq!(unchanged_columns(), original_untampered_columns);

        // Restore the hostile payload write and verify the original bytes/digest.
        store
            .connection
            .execute(
                "UPDATE event_payloads SET payload_bytes = ?1 WHERE event_row = ?2",
                params![original_payload.0.clone(), event_row],
            )
            .unwrap();

        let restored_payload: (Vec<u8>, String) = store
            .connection
            .query_row(
                "SELECT payload_bytes, verified_digest
                 FROM event_payloads WHERE event_row = ?1",
                params![event_row],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .unwrap();

        assert_eq!(restored_payload, original_payload);
        assert_eq!(unchanged_columns(), original_untampered_columns);

        // Independently corrupt the persisted scope representation.
        // The read path must reject malformed scope data rather than treating
        // the corrupted representation as an accepted event.
        store
            .connection
            .execute(
                "UPDATE accepted_events SET scope_json = 'not-json'
                 WHERE event_row = ?1",
                params![event_row],
            )
            .unwrap();

        assert_eq!(
            store.read_after(0, 10, &[scope()]),
            Err(EventStoreError::TransactionUnavailable),
        );

        // The scope corruption must not modify envelope, acceptance time,
        // declared payload digest, or the payload's verified digest.
        assert_eq!(unchanged_columns(), original_untampered_columns);

        // Restore the scope representation and verify the accepted event
        // is readable again with its original payload.
        store
            .connection
            .execute(
                "UPDATE accepted_events SET scope_json = ?1 WHERE event_row = ?2",
                params![original_event.3, event_row],
            )
            .unwrap();

        assert_eq!(unchanged_columns(), original_untampered_columns);

        let restored_events = store.read_after(0, 10, &[scope()]).unwrap();
        assert_eq!(restored_events.len(), 1);
        assert_eq!(restored_events[0].payload_bytes, original_bytes);
        assert_eq!(restored_events[0].sequence, event_row);

        assert_eq!(
            store.pending_compile_intents().unwrap().len(),
            1,
        );
    }
```

### 需要新增的 helper

无。两个测试均复用现有 helper：

- `scope()`
- `envelope()` / `envelope_with_payload()`
- `SqliteEventStore::row_id()`

### 不可表达项声明

测试 A 原始的 SQL 层 UPDATE 拒绝及行内容不变断言依赖 main 尚未安装的 append-only 触发器，当前 PR 不改生产代码因此不可表达；替代测试通过破坏 payload bytes 或 scope_json 验证读取路径 fail-closed，若移除 digest 三方校验、允许篡改 payload 被读取，或允许损坏的 scope 被当作有效数据，测试即变红。
````
