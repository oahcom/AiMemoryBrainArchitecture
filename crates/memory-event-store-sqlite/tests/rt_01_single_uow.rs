//! RT-01 event acceptance and compile outbox integration tests.
//!
//! Both adapters must use the same ActiveWriteTx supplied by
//! memory-storage-sqlite. Neither adapter may open its own connection,
//! start a nested transaction, or commit independently.

use memory_domain::{OpaqueId, ScopeKind, ScopeRef};
use memory_event_store::uow_ports::{CompileOutboxPort, EventAcceptanceDraft, EventAcceptancePort};
use memory_event_store::EventClassification;
use memory_event_store_sqlite::{SqliteCompileOutbox, SqliteEventAcceptance, SqliteEventStore};
use memory_storage_sqlite::SqliteMemoryStorage;
use rusqlite::Connection;
use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid opaque ID")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("rt01-event-scope"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:rt01-event".to_owned(),
    }
}

fn envelope() -> memory_event_store::EventEnvelope {
    memory_event_store::EventEnvelope {
        event_kind: "observation".into(),
        source_type: "test".into(),
        source_id: id("rt01-source"),
        producer_actor_ref: id("rt01-actor"),
        scope_refs: vec![scope()],
        event_time: None,
        payload_ref: "payload://rt01-source".into(),
        payload_digest: "rt01-payload-digest".into(),
        classification: EventClassification::Observed,
        idempotency_key: "rt01-idempotency".into(),
        retention_class: "default".into(),
        correlation_id: id("rt01-correlation"),
    }
}

fn draft() -> EventAcceptanceDraft {
    let envelope = envelope();
    EventAcceptanceDraft {
        producer_actor_ref: envelope.producer_actor_ref.as_str().to_owned(),
        idempotency_key: envelope.idempotency_key.clone(),
        payload_digest: envelope.payload_digest.clone(),
        envelope_json: serde_json::to_string(&envelope).expect("serialize envelope"),
        scope_json: serde_json::to_string(&envelope.scope_refs).expect("serialize scope"),
    }
}

struct Fixture {
    path: PathBuf,
    storage: SqliteMemoryStorage,
}

impl Fixture {
    fn new(label: &str) -> Self {
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .expect("system clock")
            .as_nanos();
        let path = std::env::temp_dir().join(format!(
            "rt01-event-{label}-{}-{nonce}.sqlite",
            std::process::id()
        ));
        let storage = SqliteMemoryStorage::open(&path).expect("open storage database");
        let _event_store = SqliteEventStore::open(&path).expect("initialize event schema");
        Self { path, storage }
    }

    fn readback(&self) -> Connection {
        Connection::open(&self.path).expect("open independent readback connection")
    }
}

impl Drop for Fixture {
    fn drop(&mut self) {
        for suffix in ["", "-wal", "-shm"] {
            let mut name = self.path.as_os_str().to_os_string();
            name.push(suffix);
            let _ = std::fs::remove_file(PathBuf::from(name));
        }
    }
}

fn count(connection: &Connection, table: &str) -> i64 {
    assert!(matches!(table, "accepted_events" | "compile_outbox"));
    connection
        .query_row(&format!("SELECT COUNT(*) FROM {table}"), [], |row| {
            row.get(0)
        })
        .expect("count rows")
}

#[test]
fn event_acceptance_and_compile_outbox_share_one_transaction() {
    let mut fixture = Fixture::new("positive");
    let draft = draft();
    let event_row;
    let outbox_row;
    {
        let mut tx = fixture.storage.begin_write().expect("BEGIN IMMEDIATE");
        event_row = SqliteEventAcceptance
            .accept_event(&mut tx, &draft)
            .expect("accept event");
        let accepted_count: i64 = tx
            .query_row(
                "SELECT COUNT(*) FROM accepted_events WHERE event_row = ?1",
                [event_row],
                |row| row.get(0),
            )
            .expect("count accepted event");
        let outbox_count: i64 = tx
            .query_row(
                "SELECT COUNT(*) FROM compile_outbox WHERE event_row = ?1",
                [event_row],
                |row| row.get(0),
            )
            .expect("count outbox before enqueue");
        assert_eq!(accepted_count, 1);
        assert_eq!(outbox_count, 0, "acceptance must not insert compile_outbox");
        outbox_row = SqliteCompileOutbox
            .enqueue_compile(&mut tx, event_row)
            .expect("enqueue compile");
        tx.commit().expect("commit single UoW");
    }
    let readback = fixture.readback();
    let accepted_count: i64 = readback
        .query_row(
            "SELECT COUNT(*) FROM accepted_events WHERE event_row = ?1",
            [event_row],
            |row| row.get(0),
        )
        .expect("read accepted event");
    let outbox_count: i64 = readback
        .query_row(
            "SELECT COUNT(*) FROM compile_outbox WHERE event_row = ?1 AND outbox_row = ?2",
            rusqlite::params![event_row, outbox_row],
            |row| row.get(0),
        )
        .expect("read compile outbox");
    assert_eq!(accepted_count, 1);
    assert_eq!(outbox_count, 1);
    assert_eq!(count(&readback, "accepted_events"), 1);
    assert_eq!(count(&readback, "compile_outbox"), 1);
}

#[test]
fn identical_acceptance_and_outbox_replay_preserve_original_rows() {
    let mut fixture = Fixture::new("replay");
    let draft = draft();
    let original_event_row;
    let original_outbox_row;
    {
        let mut tx = fixture
            .storage
            .begin_write()
            .expect("first BEGIN IMMEDIATE");
        original_event_row = SqliteEventAcceptance
            .accept_event(&mut tx, &draft)
            .expect("first acceptance");
        original_outbox_row = SqliteCompileOutbox
            .enqueue_compile(&mut tx, original_event_row)
            .expect("first enqueue");
        tx.commit().expect("first commit");
    }
    {
        let mut tx = fixture
            .storage
            .begin_write()
            .expect("replay BEGIN IMMEDIATE");
        let replay_event_row = SqliteEventAcceptance
            .accept_event(&mut tx, &draft)
            .expect("idempotent acceptance replay");
        assert_eq!(replay_event_row, original_event_row);
        let replay_outbox_row = SqliteCompileOutbox
            .enqueue_compile(&mut tx, replay_event_row)
            .expect("idempotent outbox replay");
        assert_eq!(replay_outbox_row, original_outbox_row);
        tx.commit().expect("replay commit");
    }
    let readback = fixture.readback();
    assert_eq!(count(&readback, "accepted_events"), 1);
    assert_eq!(count(&readback, "compile_outbox"), 1);
}

#[test]
fn missing_accepted_event_cannot_create_compile_outbox() {
    let mut fixture = Fixture::new("missing-event");
    let mut tx = fixture.storage.begin_write().expect("BEGIN IMMEDIATE");
    let result = SqliteCompileOutbox.enqueue_compile(&mut tx, i64::MAX);
    assert!(result.is_err());
    drop(tx);
    let readback = fixture.readback();
    assert_eq!(count(&readback, "accepted_events"), 0);
    assert_eq!(count(&readback, "compile_outbox"), 0);
}

#[test]
fn acceptance_and_outbox_roll_back_together() {
    let mut fixture = Fixture::new("rollback");
    let draft = draft();
    {
        let mut tx = fixture.storage.begin_write().expect("BEGIN IMMEDIATE");
        let event_row = SqliteEventAcceptance
            .accept_event(&mut tx, &draft)
            .expect("accept event");
        SqliteCompileOutbox
            .enqueue_compile(&mut tx, event_row)
            .expect("enqueue compile");
    }
    let readback = fixture.readback();
    assert_eq!(count(&readback, "accepted_events"), 0);
    assert_eq!(count(&readback, "compile_outbox"), 0);
}

#[test]
fn active_write_tx_rejects_nested_transaction_control() {
    let mut storage = SqliteMemoryStorage::in_memory().expect("create in-memory storage");
    let tx = storage.begin_write().expect("begin outer UoW");
    for sql in [
        "BEGIN",
        "begin immediate",
        "COMMIT",
        "END",
        "ROLLBACK",
        "SAVEPOINT nested",
        "RELEASE nested",
        "-- comment\nBEGIN IMMEDIATE",
        "/* comment */ COMMIT",
        "SELECT 1; BEGIN",
    ] {
        assert!(tx.execute(sql, []).is_err());
        assert!(tx.query_row(sql, [], |_| Ok(())).is_err());
        assert!(tx.query_collect(sql, [], |_| Ok(())).is_err());
    }
    tx.execute(
        "CREATE TABLE IF NOT EXISTS rt01_nested_tx_probe (id INTEGER PRIMARY KEY)",
        [],
    )
    .expect("outer transaction remains active");
    tx.commit().expect("commit outer transaction");
}
