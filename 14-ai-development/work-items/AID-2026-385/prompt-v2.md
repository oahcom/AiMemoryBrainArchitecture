---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-385/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Byte-identical copy of the prompt sent to the implementing AI session; the shipped digest of the untrimmed prompt is pinned in the adjacent manifest and in session-evidence-c4-append-only.md."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Task input for the C4 append-only enforcement round: make accepted events and payloads immutable at the SQLite level."
    canonical_scope_id: "ai-development/aid-2026-385-c4-append-only-prompt"
    canonical_scope_keywords:
      - "AID-2026-385"
      - "append-only"
      - "BEFORE UPDATE trigger"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
---
你是 Rust 架构实现者。仓库：oahcom/AiMemoryBrainArchitecture（main=7115dd1df）。本次只允许改这四个 crate：memory-event-store、memory-event-store-sqlite、agent-integration、brain-cli。产物只能是 crates/ 内的 Rust 代码与 Rust 测试，不许新增脚本，不许改 ADR（除非某条断言无法用代码修好）。Windows + GNU toolchain，无 WSL。

我已逐条取证，得到 4 条判定（含文档 file:line 与代码 file:line）：

F1 CONFIRMED_DRIFT｜事件存储“追加不可变”只有约定级，没有 DB 级约束。
- 文档：docs/en/04-memory-compiler/event-ingestion-engine.md:24「persist immutable source Event … as one recoverable unit」；:68「recorded_at … is immutable」；:74 `event_record: ImmutableEvent`；docs/en/02-domain-model/typed-reference-and-scope-semantics.md:125「Event payload is immutable for a given digest/version … no in-place mutation」。
- 代码：crates/memory-event-store-sqlite/src/lib.rs:136-164 建表无任何约束/触发器；同文件 :591-595 与 :674-680 的测试直接 `UPDATE event_payloads`；src/payload.rs:425-428、:449-456 直接 `UPDATE accepted_events SET scope_json=…`。即：UPDATE 在 DB 层完全放行。
- 约束：DELETE 必须继续放行——治理性遗忘在 src/forget_fence.rs:196-198 就是 `DELETE FROM compile_outbox/event_payloads/accepted_events`（restore 反复活路径）。所以不能一刀切禁止 DELETE。
- 你决定怎么改（我倾向改代码）。

F2 UNVERIFIABLE（文档明示 OPEN）/ 机制 CONSISTENT｜事件顺序与序号。
- 文档：docs/en/04-memory-compiler/event-ingestion-engine.md:245「OPEN: per-source ordering guarantees and late/out-of-order event policy」——即顺序策略本身没有可被证伪的断言。
- 代码：lib.rs:139 `event_row INTEGER PRIMARY KEY AUTOINCREMENT`（单调、不复用）；payload.rs:228 `WHERE e.event_row > ?1 ORDER BY e.event_row ASC`（游标排他、不回退）。
- 结论：策略层 UNVERIFIABLE，机制层 CONSISTENT。但需要一个负向测试把“游标排他 + 序号严格递增 + 被拒绝的 accept 不占序号”钉住。

F3 CONFIRMED_DRIFT｜agent-integration 失败边界：持久化失败会先改内存状态再返回 Err。
- 文档：docs/en/07-agent-integration/inference-boundary-model.md:125「Adapter MUST NOT report Applied merely because it received/parsed/queued/cached…」；:157「Applied versions are monotonic…」；:228「Durable integrity-checked applied state may be reported. Otherwise state is unknown」；:232「## 12. Failure isolation」；:246「Ensure offline caches honor Forget, revocation, and retention」。
- 代码：crates/agent-integration/src/lib.rs:788-790 `state.applied = Some(snapshot); self.persist(session_id)?;`；:793-796 `clear` 先 `applied=None` 再 persist；:798-801 `disconnect` 先改 connected 再 persist；:803-809 `reconnect` 同理；:741-751 `persist`。结果：`apply/clear/disconnect/reconnect` 返回 Err 时，内存状态已经前进或已清空——失败改状态；clear 的持久化失败还会在重启后把已清除的 applied 复活。
- 修法方向：先落盘、后提交内存（write-then-commit）。InMemory 适配器的行为不要改。

F4 CONSISTENT｜brain-cli 退出码。
- 文档：crates/brain-cli/README.md:80-87（`0` = 成功构建+输出；`1` = usage 或 runtime error）。
- 代码：crates/brain-cli/src/main.rs:93-98（Err → stderr + exit 1）、:437-442（未知 verb → Err(usage)）。缺失：没有测试钉住“未知 verb → 1”，也没有测试钉住“delivery 失败不改变退出码”（main.rs:791-803 注释明确 delivery 失败只打印、不改 CLI 成功）。
- 只需补一个负向测试文件，不改代码。

下面是需要你处理的现有代码原文（逐字）。

=== BLOCK 1: crates/memory-event-store-sqlite/src/lib.rs 的 initialize() ===
```rust
    fn initialize(&self) -> Result<(), EventStoreError> {
        self.connection.execute_batch(
            "BEGIN IMMEDIATE;
             CREATE TABLE IF NOT EXISTS accepted_events (
                event_row INTEGER PRIMARY KEY AUTOINCREMENT,
                producer_actor_ref TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                scope_json TEXT NOT NULL,
                envelope_json TEXT NOT NULL,
                accepted_at TEXT NOT NULL,
                processing_state_json TEXT NOT NULL,
                UNIQUE(producer_actor_ref, idempotency_key)
            );
            CREATE TABLE IF NOT EXISTS event_payloads (
                event_row INTEGER PRIMARY KEY REFERENCES accepted_events(event_row) ON DELETE RESTRICT,
                payload_bytes BLOB NOT NULL,
                verified_digest TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS compile_outbox (
                outbox_row INTEGER PRIMARY KEY AUTOINCREMENT,
                event_row INTEGER NOT NULL UNIQUE REFERENCES accepted_events(event_row) ON DELETE RESTRICT,
                intent_kind TEXT NOT NULL CHECK (intent_kind = 'compile'),
                created_at TEXT NOT NULL
            );
            INSERT OR IGNORE INTO compile_outbox (event_row, intent_kind, created_at)
                SELECT event_row, 'compile', accepted_at FROM accepted_events;
            COMMIT;"
        ).map_err(|_| EventStoreError::TransactionUnavailable)
    }
```

=== BLOCK 2: lib.rs 第 578-601 行（现有篡改测试 1）===
```rust
    #[test]
    fn pending_compile_intents_fails_closed_when_stored_bytes_are_tampered() {
        let mut store = SqliteEventStore::in_memory().unwrap();
        let payload = b"Original accepted payload.";

        let receipt = store
            .accept_with_payload(envelope_with_payload("op-1", payload), payload, &[scope()])
            .unwrap();

        let event_row = SqliteEventStore::row_id(&receipt.event_id).unwrap();

        store
            .connection
            .execute(
                "UPDATE event_payloads SET payload_bytes = ?1 WHERE event_row = ?2",
                params![b"Tampered accepted payload.".to_vec(), event_row],
            )
            .unwrap();

        assert_eq!(
            store.pending_compile_intents(),
            Err(EventStoreError::PayloadIntegrityMismatch),
        );
    }
```

=== BLOCK 3: lib.rs 第 663-686 行（现有篡改测试 2）===
```rust
    #[test]
    fn pending_compile_intent_fails_closed_when_stored_payload_is_tampered_with() {
        let mut store = SqliteEventStore::in_memory().unwrap();
        store
            .accept_with_payload(
                envelope_with_payload("op-1", b"payload-one"),
                b"payload-one",
                &[scope()],
            )
            .unwrap();

        store
            .connection
            .execute(
                "UPDATE event_payloads SET payload_bytes = ?1",
                params![b"payload-evil".to_vec()],
            )
            .unwrap();

        assert_eq!(
            store.pending_compile_intents().unwrap_err(),
            EventStoreError::PayloadIntegrityMismatch
        );
    }
```

=== BLOCK 4: lib.rs 第 829-843 行（tests 模块最后一段，用于定位新测试插入点）===
```rust
    #[test]
    fn empty_scope_and_missing_payload_identity_are_rejected() {
        let mut store = SqliteEventStore::in_memory().unwrap();
        assert_eq!(
            store.accept(envelope("op-1", "digest-1"), &[]),
            Err(EventStoreError::ScopeMismatch)
        );
        let mut invalid = envelope("op-1", "digest-1");
        invalid.payload_digest.clear();
        assert_eq!(
            store.accept(invalid, &[scope()]),
            Err(EventStoreError::InvalidEnvelope)
        );
    }
}
```

=== BLOCK 5: crates/memory-event-store-sqlite/src/payload.rs 第 415-461 行（现有篡改测试 3、4）===
```rust
    #[test]
    fn read_after_fails_closed_on_empty_persisted_scope_list() {
        let mut store = SqliteEventStore::in_memory().unwrap();
        store
            .accept_with_payload(
                envelope("corrupt-empty", b"payload"),
                b"payload",
                &[scope()],
            )
            .unwrap();
        store
            .connection
            .execute("UPDATE accepted_events SET scope_json = '[]'", [])
            .unwrap();

        assert_eq!(
            store.read_after(0, 10, &[scope()]),
            Err(EventStoreError::TransactionUnavailable),
        );
    }

    #[test]
    fn read_after_fails_closed_on_invalid_persisted_scope_ref() {
        let mut store = SqliteEventStore::in_memory().unwrap();
        store
            .accept_with_payload(
                envelope("corrupt-invalid", b"payload"),
                b"payload",
                &[scope()],
            )
            .unwrap();
        let mut invalid = scope();
        invalid.namespace_key.clear();
        let encoded = encode(&vec![invalid]).unwrap();
        store
            .connection
            .execute(
                "UPDATE accepted_events SET scope_json = ?1",
                params![encoded],
            )
            .unwrap();

        assert_eq!(
            store.read_after(0, 10, &[scope()]),
            Err(EventStoreError::TransactionUnavailable),
        );
    }
```

=== BLOCK 6: payload.rs 第 519-539 行（tests 模块结尾，用于定位新测试插入点）===
```rust
    #[test]
    fn duplicate_payload_append_returns_original_receipt_without_duplicate_rows() {
        let mut store = SqliteEventStore::in_memory().unwrap();
        let first = store
            .accept_with_payload(envelope("k1", b"same"), b"same", &[scope()])
            .unwrap();
        let retry = store
            .accept_with_payload(envelope("k1", b"same"), b"same", &[scope()])
            .unwrap();
        assert_eq!(retry, first);
        let count: i64 = store
            .connection
            .query_row("SELECT COUNT(*) FROM accepted_events", [], |r| r.get(0))
            .unwrap();
        let payload_count: i64 = store
            .connection
            .query_row("SELECT COUNT(*) FROM event_payloads", [], |r| r.get(0))
            .unwrap();
        assert_eq!((count, payload_count), (1, 1));
    }
}
```

=== BLOCK 7: crates/memory-event-store-sqlite/tests/resilience.rs 第 99-145 行（集成篡改测试，用裸 Connection）===
```rust
#[test]
fn ordered_read_rejects_payload_and_verified_digest_tampering() {
    let path = db_path("tamper");
    let (payload_row, digest_row) = {
        let mut store = SqliteEventStore::open(&path).unwrap();
        let first = store
            .accept_with_payload(
                envelope("tamper-bytes", b"original-bytes"),
                b"original-bytes",
                &[scope()],
            )
            .unwrap();
        let second = store
            .accept_with_payload(
                envelope("tamper-verified", b"original-digest"),
                b"original-digest",
                &[scope()],
            )
            .unwrap();
        (first.event_id, second.event_id)
    };

    let connection = Connection::open(&path).unwrap();
    let row_id = |event_id: &OpaqueId| {
        event_id
            .as_str()
            .strip_prefix("event:")
            .unwrap()
            .parse::<i64>()
            .unwrap()
    };
    connection
        .execute(
            "UPDATE event_payloads SET payload_bytes = ?1 WHERE event_row = ?2",
            rusqlite::params![b"modified-bytes".as_slice(), row_id(&payload_row)],
        )
        .unwrap();
    connection
        .execute(
            "UPDATE event_payloads SET verified_digest = ?1 WHERE event_row = ?2",
            rusqlite::params![
                "sha256:0000000000000000000000000000000000000000000000000000000000000000",
                row_id(&digest_row)
            ],
        )
        .unwrap();
    drop(connection);

    let store = SqliteEventStore::open(&path).unwrap();
    assert_eq!(
        store.read_after(0, 10, &[scope()]),
        Err(EventStoreError::PayloadIntegrityMismatch)
    );
    cleanup(&path);
}
```

=== BLOCK 8: crates/agent-integration/src/lib.rs 第 705-817 行（FileContextDeliveryAdapter 全部实现）===
```rust
pub struct FileContextDeliveryAdapter {
    root: PathBuf,
    sessions: BTreeMap<String, SessionState>,
}

impl FileContextDeliveryAdapter {
    /// Open a directory of per-session records, creating it if missing.
    pub fn open(root: impl AsRef<Path>) -> Result<Self, AdapterError> {
        let root = root.as_ref().to_path_buf();
        fs::create_dir_all(&root).map_err(persistence_error)?;

        let mut sessions = BTreeMap::new();
        for entry in fs::read_dir(&root).map_err(persistence_error)? {
            let path = entry.map_err(persistence_error)?.path();
            if path.extension().and_then(OsStr::to_str) != Some("json") {
                continue;
            }
            let Some(session_id) = path.file_stem().and_then(OsStr::to_str) else {
                continue;
            };
            validate_session_id(session_id)?;
            let text = fs::read_to_string(&path).map_err(persistence_error)?;
            let state = decode_state(&text).ok_or_else(|| AdapterError::Persistence {
                reason: format!("unreadable session record: {}", path.display()),
            })?;
            sessions.insert(session_id.to_owned(), state);
        }

        Ok(Self { root, sessions })
    }

    fn session(&mut self, session_id: &str) -> Result<&mut SessionState, AdapterError> {
        validate_session_id(session_id)?;
        Ok(self.sessions.entry(session_id.to_owned()).or_default())
    }

    fn persist(&self, session_id: &str) -> Result<(), AdapterError> {
        let path = self.root.join(format!("{session_id}.json"));
        let state = &self.sessions[session_id];
        if state.applied.is_none() && state.connected {
            return match fs::remove_file(&path) {
                Err(error) if error.kind() != ErrorKind::NotFound => Err(persistence_error(error)),
                _ => Ok(()),
            };
        }
        fs::write(&path, encode_state(state)).map_err(persistence_error)
    }
}

impl ContextDeliveryAdapter for FileContextDeliveryAdapter {
    fn apply(
        &mut self,
        session_id: &str,
        snapshot: DeliveryPayload,
    ) -> Result<ApplyOutcome, AdapterError> {
        let state = self.session(session_id)?;
        if !state.connected {
            return Err(AdapterError::SessionDisconnected {
                session_id: session_id.to_owned(),
            });
        }

        if let Some(applied) = state.applied.as_ref() {
            if snapshot.version == applied.version && snapshot == *applied {
                return Ok(ApplyOutcome::AlreadyApplied);
            }
        }
        let current = state.applied.as_ref().map_or(0, |applied| applied.version);
        let expected = current
            .checked_add(1)
            .ok_or(AdapterError::VersionExhausted)?;
        if snapshot.version > expected {
            return Err(AdapterError::VersionGap {
                current,
                received: snapshot.version,
            });
        }
        if snapshot.version != expected {
            return Err(AdapterError::VersionMismatch {
                expected,
                received: snapshot.version,
            });
        }
        state.applied = Some(snapshot);
        self.persist(session_id)?;
        Ok(ApplyOutcome::Applied)
    }

    fn clear(&mut self, session_id: &str) -> Result<(), AdapterError> {
        self.session(session_id)?.applied = None;
        self.persist(session_id)
    }

    fn disconnect(&mut self, session_id: &str) -> Result<(), AdapterError> {
        self.session(session_id)?.connected = false;
        self.persist(session_id)
    }

    fn reconnect(&mut self, session_id: &str) -> Result<Option<u64>, AdapterError> {
        let state = self.session(session_id)?;
        state.connected = true;
        let version = state.applied.as_ref().map(|snapshot| snapshot.version);
        self.persist(session_id)?;
        Ok(version)
    }

    fn applied_snapshot(&self, session_id: &str) -> Option<&DeliveryPayload> {
        if validate_session_id(session_id).is_err() {
            return None;
        }
        self.sessions.get(session_id)?.applied.as_ref()
    }
}
```
补充事实：`SessionState` 是 `#[derive(Debug)] struct SessionState { applied: Option<DeliveryPayload>, connected: bool }`，实现了 `Default`（applied=None, connected=true）；`DeliveryPayload` 是 `Clone + PartialEq + Eq`；`encode_state(&SessionState) -> String`、`decode_state(&str) -> Option<SessionState>`、`persistence_error(io::Error) -> AdapterError::Persistence{reason}` 都在同文件。

=== BLOCK 9: crates/brain-cli/src/main.rs 相关片段 ===
```rust
fn main() {
    if let Err(error) = run() {
        eprintln!("brain: {error}");
        std::process::exit(1);
    }
}
```
```rust
fn run() -> Result<(), String> {
    let mut args = std::env::args().skip(1);
    // Dispatch production CLI verbs without shifting claim-carrier line anchors.
    // Authoritative forget enforces D/I single-authority projections.
    match args.next().as_deref() {
        Some("compile") => run_compile(args),
        Some("forget") => run_forget(args),
        Some("forget-authoritative") => run_forget_authoritative(args),
        _ => Err(usage()),
    }
}
```
```rust
    // Context delivery is independent of the compiler publication gate.
    // Delivery failures are observable but must not change CLI success.
    let session_id = snapshot.identity.session_id.as_str();
    let delivery = delivery_adapter(delivery_root.as_deref())
        .and_then(|mut adapter| deliver_snapshot(adapter.as_mut(), session_id, &snapshot));
    match delivery {
        Ok(version) => {
            eprintln!("delivery applied: session={session_id} version={version}");
        }
        Err(reason) => {
            eprintln!("delivery failed: {reason}");
        }
    }
```
fixture 路径约定：`PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("fixtures").join("event.json")`；二进制名 `env!("CARGO_BIN_EXE_brain")`。

════════════ 你要交付的东西（严格照此格式，中文说明 + 英文代码） ════════════

1) 判定表：F1..F4，每条一行「改代码 / 改 ADR / 补测试」，并各给一句理由。

2) 逐文件 PATCH。对每个被修改的**已有文件**，给出若干 `<<<OLD <path> >>>` … `<<<NEW>>>` … `<<<END>>>` 块：
   - OLD 必须是我上面给出的原文的**精确子串**（包含缩进、注释、标点，逐字节一致；不要重排版、不要改动无关行）；
   - NEW 是替换后的完整代码（可以是多个函数/测试一起）；
   - 每块上方一行注释说明改了什么、为什么。
   要求覆盖：
   - F1：在 `initialize()` 里加 DB 级约束（我只要 UPDATE 被拒；DELETE 必须继续允许，因为治理遗忘要 DELETE），并说明为什么这样选；同时把 BLOCK 2/3/5/7 里 4 处现有篡改测试改为“先显式移除守卫再篡改”，并用一句注释说明这是模拟绕过守卫的敌意写入者。新增一条不可变性负向测试（UPDATE 被拒 + 行内容未变），插在 BLOCK 4 位置前。
   - F2：在 payload.rs 新增一条顺序/游标负向测试（游标排他、不重复返回、不回退；且被拒绝的 accept 不占序号），插在 BLOCK 6 位置前。
   - F3：改写 BLOCK 8 的两个 impl，做到 write-then-commit，返回 Err 时内存状态不变。
   - F4：不改 main.rs。

3) 两个**新文件全文**：
   - `crates/agent-integration/tests/persist_failure_keeps_state.rs`：用“把 `<root>/<session>.json` 换成同名目录”的方式让落盘失败，覆盖 apply / clear / disconnect 三条失败路径，断言失败后 `applied_snapshot` 与连接状态不变（clear 失败后仍是旧版本；disconnect 失败后仍可继续 apply）。只用 std+本 crate，不引入新依赖。
   - `crates/brain-cli/tests/exit_code_contract.rs`：① 未知 verb → exit 1 且 stderr 含 usage 文本；② `--delivery-root` 指向一个已存在的普通文件（不是目录）→ delivery 失败但进程仍 exit 0，且 stderr 含 `delivery failed:`。用 `env!("CARGO_BIN_EXE_brain")` 与 `env!("CARGO_MANIFEST_DIR")/fixtures/event.json`，临时目录用 `std::env::temp_dir()` + 进程号 + 原子计数，结束清理。

4) PR 文案：
   - 标题（≤72 字符，conventional commits 风格，scope 用 `c4` 或相关 crate）；
   - 正文 Markdown，必须包含小节：`## Related issue(s)`、`## AI-assisted work`、`## Session evidence reference(s)`、`## Verification`（写清跑了哪些 cargo 命令、期望看到的测试名）、以及一张 per-Issue 映射表（Issue 用 `#F1`…`#F4` 占位，列：判定 / 载体 / 测试）。

代码要求：Rust 2021，`cargo check` 与 `cargo test` 必须过；不加依赖；不写 `unwrap()` 到生产路径（测试里可以）；注释只用英文，简短；不要重构无关代码。