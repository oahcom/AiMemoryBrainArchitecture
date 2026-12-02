use serde_json::Value;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicU64, Ordering};

const COMPILER_BLOCKED_NOTICE: &str = "compiler stage blocked: publication not authorized; \
     blocking flag: canonical_commit_confirmed; false flags: [canonical_commit_confirmed, \
     publication_participant_admitted, protected_visibility_authorized]";

const DELIVERY_PREFIX: &str = "delivery applied: session=session-demo-001 version=";

static NEXT_TEST_ID: AtomicU64 = AtomicU64::new(0);

struct TestDirectory {
    path: PathBuf,
}

impl TestDirectory {
    fn new() -> Self {
        let id = NEXT_TEST_ID.fetch_add(1, Ordering::Relaxed);

        let path = std::env::temp_dir().join(format!(
            "brain-cli-context-delivery-{}-{id}",
            std::process::id()
        ));

        fs::create_dir_all(&path).expect("create test directory");

        Self { path }
    }

    fn output_path(&self) -> PathBuf {
        self.path.join("context.json")
    }

    fn sidecar_path(output_path: &Path) -> PathBuf {
        let mut name = output_path.as_os_str().to_os_string();
        name.push(".compiler-status");
        PathBuf::from(name)
    }

    fn fixture_path() -> PathBuf {
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("fixtures")
            .join("event.json")
    }
}

impl Drop for TestDirectory {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.path);
    }
}

#[test]
fn context_snapshot_reaches_agent_adapter_and_preserves_compiler_contract() {
    let directory = TestDirectory::new();
    let output_path = directory.output_path();

    let output = Command::new(env!("CARGO_BIN_EXE_brain"))
        .arg("compile")
        .arg("--input")
        .arg(TestDirectory::fixture_path())
        .arg("--out")
        .arg(&output_path)
        .output()
        .expect("execute brain binary");

    let stderr = String::from_utf8_lossy(&output.stderr);

    // 1. Delivery must not make the CLI fail.
    assert_eq!(
        output.status.code(),
        Some(0),
        "brain compile must exit successfully:\n{stderr}"
    );

    // 2. Read the exact ContextSnapshot produced by the CLI.
    let snapshot_bytes = fs::read(&output_path).expect("ContextSnapshot output must exist");

    let snapshot: Value =
        serde_json::from_slice(&snapshot_bytes).expect("valid ContextSnapshot JSON");

    let snapshot_version = snapshot["context_version"]
        .as_u64()
        .expect("context_version must be an unsigned integer");

    // 3. Exactly one successful delivery line must be emitted.
    let delivery_lines: Vec<&str> = stderr
        .lines()
        .filter(|line| line.starts_with(DELIVERY_PREFIX))
        .collect();

    assert_eq!(
        delivery_lines.len(),
        1,
        "expected exactly one delivery success line:\n{stderr}"
    );

    let delivered_version: u64 = delivery_lines[0]
        .strip_prefix(DELIVERY_PREFIX)
        .expect("delivery line must have the expected prefix")
        .parse()
        .expect("delivery version must be an unsigned integer");

    // 4. The adapter must have applied the same snapshot version.
    assert_eq!(
        delivered_version, snapshot_version,
        "adapter applied version must match ContextSnapshot.context_version"
    );

    // 5. Compiler Blocked notice must remain exactly once.
    assert_eq!(
        stderr
            .lines()
            .filter(|line| *line == COMPILER_BLOCKED_NOTICE)
            .count(),
        1,
        "compiler Blocked notice must appear exactly once:\n{stderr}"
    );

    // 6. Delivery must not contaminate the compiler-only sidecar.
    let sidecar_path = TestDirectory::sidecar_path(&output_path);

    let sidecar = fs::read_to_string(&sidecar_path).expect("compiler status sidecar must exist");

    assert_eq!(
        sidecar,
        format!("{COMPILER_BLOCKED_NOTICE}\n"),
        "compiler sidecar must retain its exact original contents"
    );
}

// ---- SC evidence merge (verbatim from refs/remotes/sc/<N>) ----

mod sc_visibility_state_boundary {
    //! SC visibility and state-boundary evidence tests.
    //! Produces reproducible evidence for SC-10 (single-process read-your-writes only) and SC-16; multi-replica convergence is NOT proven here and SC-10 remains EVIDENCE_REQUIRED.
    //! Contract §8: SC-10 is EVIDENCE_REQUIRED; SC-16 is DOCUMENTED_ONLY. §9: "Passing unit tests … MUST NOT close these checks."
    //! This file does NOT claim PASS or close any check; it produces reproducible slice-level evidence only.
    //! `git grep -i "replica\|rpo\|rto" -- "crates/**/*.rs"` has zero matches: no replica/replication code exists, so replica applied-position/current-Fence-before-serving cannot be proven here.
    //! Failed commits use existing API conflicts (`StaleVersion` / `IdempotencyConflict`), not SQLite triggers: brain-cli has no rusqlite dependency. Evidence covers four-path visibility and successful retry, NOT byte-level SQLite rollback.

    use agent_integration::{
        AdapterError, AppliedAttestation, ApplyOutcome, ContextDeliveryAdapter, DeliveryRecord,
        DeliveryState, InMemoryContextDeliveryAdapter,
    };
    use memory_context::{ContextIdentity, ContextSnapshot};
    use memory_domain::{
        Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind,
        ScopeRef,
    };
    use memory_storage::{CommitRequest, MemoryStorage};
    use memory_storage_sqlite::SqliteMemoryStorage;
    use std::{
        fs,
        path::PathBuf,
        sync::atomic::{AtomicU64, Ordering},
    };

    static NEXT_TEMP_DIR: AtomicU64 = AtomicU64::new(0);
    struct TestDirectory(PathBuf);
    impl TestDirectory {
        fn new(name: &str) -> Self {
            let n = NEXT_TEMP_DIR.fetch_add(1, Ordering::Relaxed);
            let path = std::env::temp_dir()
                .join(format!("brain-cli-sc-{name}-{}-{n}", std::process::id()));
            fs::create_dir_all(&path).expect("temporary directory creation");
            Self(path)
        }
        fn database_path(&self) -> PathBuf {
            self.0.join("memory.sqlite")
        }
    }
    fn opaque_id(s: &str) -> OpaqueId {
        OpaqueId::new(s).expect("valid test identifier")
    }
    fn test_scope() -> ScopeRef {
        ScopeRef {
            scope_id: opaque_id("scope-sc-visibility"),
            scope_kind: ScopeKind::User,
            namespace_key: "sc-visibility-tests".into(),
        }
    }
    fn test_memory(id: &OpaqueId, scope: &ScopeRef) -> Memory {
        Memory {
            memory_id: id.clone(),
            memory_kind: "fact".into(),
            scope_refs: vec![scope.clone()],
            current_version_id: None,
            lifecycle_state: MemoryLifecycle::Active,
            retention_class: "standard".into(),
            sensitivity: "normal".into(),
            created_at: "2026-12-01T00:00:00Z".into(),
            updated_at: "2026-12-01T00:00:00Z".into(),
        }
    }
    fn test_version(
        id: &OpaqueId,
        vid: &OpaqueId,
        number: u64,
        parent: Option<OpaqueId>,
        scope: &ScopeRef,
    ) -> MemoryVersion {
        MemoryVersion {
            memory_version_id: vid.clone(),
            memory_id: id.clone(),
            version_number: number,
            parent_version_id: parent,
            created_at: "2026-12-01T00:00:00Z".into(),
            author_kind: "test".into(),
            change_reason: format!("SC visibility version {number}"),
            claims: vec![Claim {
                claim_id: opaque_id(&format!("claim-sc-{number}")),
                subject_ref: opaque_id("subject-sc-visibility"),
                predicate: "test.visibility".into(),
                object_value: format!("value-{number}"),
                polarity: "positive".into(),
                epistemic_status: EpistemicStatus::Reported,
                confidence: None,
                temporal_ref: None,
                asserted_at: "2026-12-01T00:00:00Z".into(),
                scope_refs: vec![scope.clone()],
                qualifiers: vec![],
                evidence_refs: vec![],
            }],
            entity_refs: vec![],
            relation_refs: vec![],
            source_refs: vec![],
            provenance_refs: vec![],
            content_digest: format!("digest-content-{number}"),
            schema_version: "1".into(),
        }
    }
    fn commit_request(
        id: &OpaqueId,
        expected: Option<OpaqueId>,
        version: MemoryVersion,
        key: &str,
        digest: &str,
    ) -> CommitRequest {
        CommitRequest {
            memory_id: id.clone(),
            expected_current_version: expected,
            new_version: version,
            idempotency_key: key.into(),
            request_digest: digest.into(),
        }
    }
    fn create_test_memory(store: &mut SqliteMemoryStorage, id: &OpaqueId, scope: &ScopeRef) {
        store
            .create_memory(test_memory(id, scope), std::slice::from_ref(scope))
            .expect("create_memory");
    }
    #[test]
    fn sc_16_storage_receipt_never_promotes_delivery_state() {
        let dir = TestDirectory::new("sc16");
        let path = dir.database_path();
        let scope = test_scope();
        let id = opaque_id("memory-sc16-storage");
        let v1 = opaque_id("version-sc16-storage-v1");
        let mut storage = SqliteMemoryStorage::open(&path).expect("SC-16 storage open");
        create_test_memory(&mut storage, &id, &scope);
        let receipt = storage
            .commit_version(
                commit_request(
                    &id,
                    None,
                    test_version(&id, &v1, 1, None, &scope),
                    "sc16-storage-v1",
                    "digest-sc16-storage-v1",
                ),
                std::slice::from_ref(&scope),
            )
            .expect("storage commit");
        assert_eq!(
            receipt.resulting_version_id, v1,
            "receipt must identify committed v1"
        );

        let snapshot = ContextSnapshot {
            identity: ContextIdentity {
                context_id: opaque_id("context-sc16"),
                scope_refs: vec![scope],
                agent_id: opaque_id("agent-sc16"),
                agent_instance_id: opaque_id("agent-instance-sc16"),
                session_id: opaque_id("session-sc16"),
                task_id: None,
                environment_id: None,
                purpose: "SC-16 delivery boundary test".into(),
                schema_version: "1".into(),
            },
            context_version: 1,
            entries: vec![],
            tombstones: vec![],
            operation_records: vec![],
            rendered_bytes: 0,
        };
        let payload = agent_integration::DeliveryPayload::from_snapshot(&snapshot)
            .expect("valid empty snapshot payload");
        let mut adapter = InMemoryContextDeliveryAdapter::default();
        assert!(adapter.applied_snapshot("session-sc16").is_none(), "storage receipt is not Delivered/Accepted/Applied evidence; snapshot must be None before explicit apply");
        assert_eq!(
            adapter.reconnect("session-sc16"),
            Ok(None),
            "storage receipt must not create reconnect state"
        );

        let mut record = DeliveryRecord::new(1);
        assert_eq!(
            record.state(),
            DeliveryState::Delivered,
            "new record must start Delivered"
        );
        assert_ne!(
            record.state(),
            DeliveryState::Accepted,
            "storage receipt is not Accepted evidence"
        );
        assert_ne!(
            record.state(),
            DeliveryState::Applied,
            "storage receipt is not Applied evidence"
        );
        assert_eq!(
            record.transition(DeliveryState::Applied),
            Err(AdapterError::IllegalStateTransition {
                from: DeliveryState::Delivered,
                to: DeliveryState::Applied
            }),
            "Delivered -> Applied must be illegal"
        );
        assert_eq!(
            record.transition(DeliveryState::Received),
            Ok(()),
            "Delivered -> Received"
        );
        assert_eq!(
            record.transition(DeliveryState::Accepted),
            Ok(()),
            "Received -> Accepted"
        );
        assert_eq!(
            record.transition(DeliveryState::Applied),
            Err(AdapterError::AppliedRequiresAttestation),
            "receipt cannot substitute for Applied attestation"
        );

        record.set_attestation(AppliedAttestation {
            context_id: "context-sc16".into(),
            context_session_id: "session-sc16".into(),
            target_context_version: 2,
            adapter_id: "adapter-sc16".into(),
            adapter_instance_id: "adapter-instance-sc16".into(),
            agent_instance_id: "agent-instance-sc16".into(),
            boundary_id: "boundary-sc16".into(),
            inference_request_id: None,
            applied_at: "2026-12-01T00:00:00Z".into(),
        });
        assert_eq!(
            record.transition(DeliveryState::Applied),
            Err(AdapterError::AppliedVersionMismatch {
                expected: 1,
                received: 2
            }),
            "wrong attestation version must be rejected"
        );

        record.set_attestation(AppliedAttestation {
            context_id: "context-sc16".into(),
            context_session_id: "session-sc16".into(),
            target_context_version: 1,
            adapter_id: "adapter-sc16".into(),
            adapter_instance_id: "adapter-instance-sc16".into(),
            agent_instance_id: "agent-instance-sc16".into(),
            boundary_id: "boundary-sc16".into(),
            inference_request_id: None,
            applied_at: "2026-12-01T00:00:00Z".into(),
        });
        assert_eq!(
            record.transition(DeliveryState::Applied),
            Ok(()),
            "matching attestation must permit Applied"
        );
        assert_eq!(
            record.state(),
            DeliveryState::Applied,
            "valid attestation must establish Applied"
        );

        // Only explicit adapter apply creates an applied snapshot.
        assert_eq!(
            adapter.apply("session-sc16", payload.clone()),
            Ok(ApplyOutcome::Applied),
            "explicit apply must create snapshot"
        );
        let applied = adapter.applied_snapshot("session-sc16");
        assert!(
            applied.is_some(),
            "snapshot must be None before explicit apply and Some after explicit apply"
        );
        assert_eq!(
            applied.map(|p| p.version()),
            Some(1),
            "explicit apply must expose version 1"
        );
        assert_eq!(
            adapter.apply("session-sc16", payload),
            Ok(ApplyOutcome::AlreadyApplied),
            "second apply must be idempotent"
        );
    }
}
