//! PARTIAL SLICE — NOT E2E-VS-01 COMPLETE.
//!
//! This file verifies only independently reachable, fail-closed production
//! boundaries. It is deliberately not an end-to-end proof of EventStore +
//! Storage shared-UoW, Compiler publication, complete provenance continuity, or
//! Storage restore anti-resurrection.
//!
//! Upstream blockers (see B1–B4 in the delivery report):
//! - B1: memory-storage-sqlite exposes no public revision-write API that joins
//!   a caller-owned ActiveWriteTx; therefore a test cannot prove EventStore
//!   receipt + canonical Storage revision share one transaction.
//! - B2: the production publication authority has no issuers for participant
//!   admission and protected visibility; its real proof must remain fail-closed.
//! - B3: BMCP authenticated retrieval is now exercised. Its SQLite adapter emits
//!   conservative Unknown/Unchecked provenance; Context stores source/evidence
//!   refs rather than the structured ProvenanceRecord, so that full record is
//!   not round-tripped through Context/Delivery.
//! - B4: memory-storage-sqlite restore does not reconcile all live per-target
//!   D fences or rebind its live path; this test covers only the separate,
//!   real AuthoritativeForgetFence restore gate. After restore, the persistent
//!   target fence is asserted still present; first-read suppression by the
//!   Storage restore path remains cut off by B4 (no manual fence replay).
//! - The T1/T2 production APIs are exercised. Storage revision writes cannot
//!   participate in the caller-owned ActiveWriteTx (B1), so EventStore receipt
//!   and outbox are tested in their own real shared transaction, not atomically
//!   with a canonical Storage revision. The payload extension also uses its
//!   public own-transaction API: no accept_with_payload_in_transaction exists.
//!
//! Real production paths exercised below are called out at each test/hop.
//! No fake publication authority, hand-written SQL business mutation, ignored
//! test, or production-code patch is used here.

use agent_integration::{
    ApplyOutcome, ContextDeliveryAdapter, DeliveryPayload, FileContextDeliveryAdapter,
};
use bmcp_server::{
    composition::ProductionMemoryReadComposition, AuthenticatedTransportIdentity,
    TransportAuthenticationError, TransportAuthenticator,
};
use memory_compiler::admission::{
    AdmissionLedger, DependencyRegistrationRequest, ProducerRegistrationRequest,
    RegistrationDisposition,
};
use memory_compiler::publication_authority::AdmissionPublicationAuthority;
use memory_compiler::{
    AcceptedEvent, ExtractionStage, Identity, IngestionStage, MemoryCompiler, NormalizationStage,
    ProducerWorkItemId, PublicationDisposition, StagingInput, WorkerLease,
};
use memory_context::{
    build_context, content_hash_for, ContextBudget, ContextCandidate, ContextIdentity, ContextTier,
};
use memory_domain::{
    CanonicalCommitRef, CanonicalFenceTargetKind, Claim, ContentTrust, ContentTrustState,
    EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
    TaintSet,
};
use memory_event_store::{EventClassification, EventEnvelope};
use memory_event_store_sqlite::authoritative_fence::{
    AuthoritativeForgetFence, AuthoritativeTargetFenceProjection, D_AUTHORITY_ISSUER,
};
use memory_event_store_sqlite::SqliteAdmissionLedger;
use memory_event_store_sqlite::{PayloadEventStoreExt, SqliteEventStore};
use memory_storage::{CommitRequest, MemoryStorage};
use memory_storage_sqlite::SqliteMemoryStorage;
use sha2::{Digest, Sha256};
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT_TEST_ID: AtomicU64 = AtomicU64::new(1);

struct TestDir(PathBuf);

impl TestDir {
    fn new(label: &str) -> Self {
        let id = NEXT_TEST_ID.fetch_add(1, Ordering::Relaxed);
        let path = std::env::temp_dir().join(format!(
            "brain-cli-vs01-partial-{label}-{}-{id}",
            std::process::id()
        ));
        fs::create_dir_all(&path).expect("create unique test directory");
        Self(path)
    }

    fn path(&self, name: &str) -> PathBuf {
        self.0.join(name)
    }
}

impl Drop for TestDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

// Test projection fixture for the real AuthoritativeForgetFence persistence and
// restore-gate APIs. It carries D issuer metadata but does NOT invoke a D issuer.
fn target(target_id: &str) -> AuthoritativeTargetFenceProjection {
    AuthoritativeTargetFenceProjection {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: target_id.to_owned(),
        namespace_key: "tenant:partial-slice".to_owned(),
        issuer: D_AUTHORITY_ISSUER.to_owned(),
        d_fence_generation: 1,
        d_commit_cursor: 11,
        i_permission_epoch: 1,
        reason_digest: format!("sha256:forget-{target_id}"),
    }
}

fn initialized_event_store(path: &Path) {
    drop(SqliteEventStore::open(path).expect("initialize real EventStore schema"));
}

/// Compiler hop — REAL production CLI + publication gate, fail-closed only.
/// The real EventStore receipt and lease issuance hops are NOT reached here;
/// B1/B2 lack the public same-UoW writer and authoritative publication issuers.
/// Real Compiler CLI pipeline: the production authority returns false for
/// unsourced publication proofs, and the real gate reports Blocked rather
/// than Published. This is the B2-bounded substitute for a successful publish;
/// it intentionally does not synthesize a lease or authority proof in-test.
#[test]
fn compiler_production_path_reports_real_fail_closed_blocked_reason() {
    let dir = TestDir::new("compiler-blocked");
    let output_path = dir.path("context.json");
    let fixture = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("fixtures")
        .join("event.json");

    let output = Command::new(env!("CARGO_BIN_EXE_brain"))
        .args(["compile", "--input"])
        .arg(fixture)
        .arg("--out")
        .arg(&output_path)
        .output()
        .expect("run production brain compile command");

    assert_eq!(
        output.status.code(),
        Some(0),
        "stderr: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        stderr.contains("compiler stage blocked: publication not authorized"),
        "{stderr}"
    );
    assert!(
        stderr.contains("blocking flag: canonical_commit_confirmed"),
        "{stderr}"
    );
    assert!(
        stderr.contains("publication_participant_admitted"),
        "{stderr}"
    );
    assert!(
        stderr.contains("protected_visibility_authorized"),
        "{stderr}"
    );

    let sidecar = PathBuf::from(format!("{}.compiler-status", output_path.display()));
    let status = fs::read_to_string(sidecar).expect("read real compiler status sidecar");
    assert_eq!(
        status,
        format!(
            "{}\n",
            stderr
                .lines()
                .find(|line| line.contains("compiler stage blocked:"))
                .unwrap()
        )
    );
}

/// BMCP hop — REAL JSON-RPC ingress and production authentication gate.
/// B3 authentication negative control: verifies unauthenticated denial; the authenticated
/// ProductionMemoryReadComposition path is exercised in the tenant test below.
#[test]
fn bmcp_memory_read_rejects_missing_transport_authentication() {
    let request = serde_json::json!({
        "jsonrpc": "2.0",
        "id": 71,
        "method": "tools/call",
        "params": { "name": "memory.read_verified", "arguments": {} }
    });
    let request = serde_json::to_vec(&request).expect("serialize JSON-RPC request");

    let body = match bmcp_server::handle_request_body(&request) {
        bmcp_server::RequestOutcome::Responded { body } => body,
        other => panic!("expected real BMCP response, got {other:?}"),
    };
    let response: serde_json::Value = serde_json::from_str(&body).expect("parse JSON-RPC response");
    assert_eq!(
        response.pointer("/id").and_then(serde_json::Value::as_u64),
        Some(71)
    );
    assert_eq!(
        response
            .pointer("/result/isError")
            .and_then(serde_json::Value::as_bool),
        Some(true)
    );
    let inner_text = response
        .pointer("/result/content/0/text")
        .and_then(serde_json::Value::as_str)
        .expect("BMCP tool text");
    let inner: serde_json::Value = serde_json::from_str(inner_text).expect("parse BMCP tool error");
    assert_eq!(
        inner.get("error").and_then(serde_json::Value::as_str),
        Some("Unauthenticated")
    );
}

/// Restore hop — REAL AuthoritativeForgetFence persisted-state gate. A target-only D
/// fence must not be rejected merely because there is no namespace projection.
/// This does NOT exercise memory-storage-sqlite::restore_gate.rs (B4).
#[test]
fn target_only_persisted_fence_builds_gate_and_restores_event_store() {
    let dir = TestDir::new("target-only-restore");
    let fence = AuthoritativeForgetFence::open(dir.path("authority.sqlite"))
        .expect("open real authoritative fence");
    fence
        .apply_target_projection(&target("memory-target-only"))
        .expect("persist target projection fixture through real fence API");

    let targets = fence
        .target_projections()
        .expect("read persisted target projections");
    assert_eq!(targets, vec![target("memory-target-only")]);
    let gate = fence
        .restore_gate_from_persisted_state()
        .expect("target-only persisted state is a valid restore requirement");
    assert!(gate.required_projections.is_empty());
    assert_eq!(gate.required_targets, targets);

    let backup = dir.path("backup.sqlite");
    let live = dir.path("live.sqlite");
    initialized_event_store(&backup);
    initialized_event_store(&live);
    fence
        .restore_backup_with_gate(&backup, &live, &gate)
        .expect("real target-only authority gate permits restore");
    // B4 cut-off: EventStore's backup has been restored, but the D target fence
    // remains in its separate persistent authority DB. Any later Storage read
    // must consult this authority gate; we do not manually re-project/replay it.
    let _restored = SqliteEventStore::open(&live).expect("restored EventStore remains readable");
    assert_eq!(
        fence
            .target_projections()
            .expect("D fence survives restore"),
        targets
    );
}

/// Restore negative hop — REAL SC-13 completeness check: omitting one persisted target from the gate
/// must fail before staging/replacing the live EventStore file. Both targets
/// come from target_projections(); no synthetic authority rows are inserted.
#[test]
fn restore_gate_rejects_any_omitted_target_without_replacing_live_file() {
    let dir = TestDir::new("missing-target-restore");
    let fence = AuthoritativeForgetFence::open(dir.path("authority.sqlite"))
        .expect("open real authoritative fence");
    fence
        .apply_target_projection(&target("memory-target-a"))
        .expect("persist first D target");
    fence
        .apply_target_projection(&target("memory-target-b"))
        .expect("persist second D target");

    let persisted = fence.target_projections().expect("read persisted targets");
    assert_eq!(persisted.len(), 2);
    let mut incomplete = fence
        .restore_gate_from_persisted_state()
        .expect("build complete persisted-state gate");
    incomplete
        .required_targets
        .retain(|item| item.target_id != "memory-target-b");
    assert_eq!(incomplete.required_targets.len(), 1);

    let backup = dir.path("backup.sqlite");
    let live = dir.path("live.sqlite");
    initialized_event_store(&backup);
    initialized_event_store(&live);
    let live_before = fs::read(&live).expect("read live DB before rejected restore");

    let error = fence
        .restore_backup_with_gate(&backup, &live, &incomplete)
        .expect_err("omitted persisted target must be rejected");
    assert!(
        error
            .to_string()
            .contains("restore gate does not cover every live D-fenced target"),
        "{error}"
    );
    assert_eq!(
        fs::read(&live).expect("live DB remains present"),
        live_before,
        "SC-13 rejection must happen before replacing the live file"
    );
}

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid opaque id")
}

fn scoped(namespace: &str, scope_kind: ScopeKind) -> ScopeRef {
    ScopeRef {
        scope_id: id(namespace),
        scope_kind,
        namespace_key: namespace.to_owned(),
    }
}

fn seed_memory(
    storage: &mut SqliteMemoryStorage,
    memory_id: &str,
    scope: ScopeRef,
    content: &str,
    trust: ContentTrustState,
) {
    let memory_id = id(memory_id);
    let version_id = id(&format!("{}-v1", memory_id.as_str()));
    let source = id(&format!("source-{}", memory_id.as_str()));
    let now = "2026-12-06T00:00:00Z".to_owned();
    let memory = Memory {
        memory_id: memory_id.clone(),
        memory_kind: "fact".into(),
        scope_refs: vec![scope.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".into(),
        sensitivity: "normal".into(),
        created_at: now.clone(),
        updated_at: now.clone(),
    };
    let version = MemoryVersion {
        memory_version_id: version_id,
        memory_id: memory_id.clone(),
        version_number: 1,
        parent_version_id: None,
        created_at: now.clone(),
        author_kind: "user".into(),
        change_reason: "seed".into(),
        claims: vec![Claim {
            claim_id: id(&format!("claim-{}", memory_id.as_str())),
            subject_ref: memory_id.clone(),
            predicate: "contains".into(),
            object_value: content.into(),
            polarity: "positive".into(),
            epistemic_status: EpistemicStatus::Reported,
            confidence: None,
            temporal_ref: None,
            asserted_at: now,
            scope_refs: vec![scope.clone()],
            qualifiers: vec![],
            evidence_refs: vec![source.clone()],
        }],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![source],
        provenance_refs: vec![],
        content_digest: format!("sha256:{:x}", Sha256::digest(content.as_bytes())),
        schema_version: "1".into(),
    };
    storage
        .create_memory(memory, std::slice::from_ref(&scope))
        .expect("create memory");
    storage
        .commit_version_with_trust(
            CommitRequest {
                memory_id: memory_id.clone(),
                expected_current_version: None,
                new_version: version,
                idempotency_key: format!("seed-{}", memory_id.as_str()),
                request_digest: format!("sha256:{:x}", Sha256::digest(content.as_bytes())),
            },
            trust,
            &[scope],
        )
        .expect("commit version with trust");
}

/// B5 forget_t1/forget_t2 — REAL Storage APIs. SqliteMemoryStorage::open
/// initializes the D-authority singleton; forget_t1 invokes SqliteDAuthority
/// to mint and persist the D fence (no test SQL or caller-supplied D values).
#[test]
fn forget_t1_hides_then_forget_t2_reclaims_canary_and_clears_cleanup_debt() {
    let dir = TestDir::new("t1-t2-real");
    let path = dir.path("forget.sqlite");
    let scope = scoped("user:forget-partial", ScopeKind::User);
    let memory_id = id("forget-target");
    let canary = "VS01-REAL-T1-T2-CANARY-91e5";
    let mut storage =
        SqliteMemoryStorage::open(&path).expect("open Storage and D-authority schema");
    seed_memory(
        &mut storage,
        memory_id.as_str(),
        scope.clone(),
        canary,
        ContentTrustState::new(ContentTrust::Unverified, TaintSet::untrusted_source()),
    );
    storage
        .upsert_fts5_entry(
            memory_id.as_str(),
            "forget-target-v1",
            canary,
            std::slice::from_ref(&scope),
        )
        .expect("index canary");
    assert!(
        storage
            .canary_hits(canary.as_bytes())
            .expect("pre-T1 canary")
            > 0
    );

    let generation = storage
        .forget_t1(
            &memory_id,
            "sha256:forget-partial",
            std::slice::from_ref(&scope),
        )
        .expect("real T1 invokes D authority");
    assert!(generation > 0);
    assert!(storage
        .read_current(&memory_id, std::slice::from_ref(&scope))
        .expect("T1 read")
        .is_none());
    assert!(storage
        .pending_forget_cleanup()
        .expect("cleanup queue")
        .iter()
        .any(|task| task.memory_id == memory_id.as_str() && task.state == "pending"));

    let outcome = storage
        .forget_t2(&memory_id, canary.as_bytes())
        .expect("real T2 reclaim");
    assert_eq!(
        outcome.canary_hits, 0,
        "T2 must remove every canary byte: {outcome:?}"
    );
    assert_eq!(outcome.cleanup_state, "done");
    assert!(storage
        .pending_forget_cleanup()
        .expect("cleanup after T2")
        .iter()
        .all(|task| task.memory_id != memory_id.as_str()));
    eprintln!("forget_t1_generation={generation} forget_t2={outcome:?}");
}

/// B5 EventStore receipt/outbox — REAL receipt and outbox writes share the
/// Storage-owned ActiveWriteTx. The separate Storage revision write is B1's
/// known missing participant API and is deliberately not claimed here.
#[test]
fn event_acceptance_receipt_and_compile_outbox_are_visible_after_shared_tx_commit() {
    let dir = TestDir::new("event-outbox");
    let path = dir.path("shared.sqlite");
    let scope = scoped("tenant:event-outbox", ScopeKind::Project);
    let payload = br#"{"message":"accepted event payload"}"#;
    let digest = format!("sha256:{:x}", Sha256::digest(payload));
    let envelope = EventEnvelope {
        event_kind: "memory.observed".into(),
        source_type: "test-producer".into(),
        source_id: id("event-outbox-source"),
        producer_actor_ref: id("producer-outbox"),
        scope_refs: vec![scope.clone()],
        event_time: None,
        payload_ref: "payload:event-outbox".into(),
        payload_digest: digest.clone(),
        classification: EventClassification::Observed,
        idempotency_key: "idempotency-event-outbox".into(),
        retention_class: "standard".into(),
        correlation_id: id("correlation-event-outbox"),
    };
    let mut storage = SqliteMemoryStorage::open(&path).expect("open Storage schema");
    drop(SqliteEventStore::open(&path).expect("initialize EventStore schema on same file"));
    drop(SqliteAdmissionLedger::open(&path).expect("initialize Admission schema on same file"));
    let tx = storage.begin_write().expect("one Storage ActiveWriteTx");
    let receipt = SqliteEventStore::accept_in_transaction(
        &tx,
        envelope.clone(),
        std::slice::from_ref(&scope),
    )
    .expect("real receipt and outbox inside same tx");
    assert_eq!(receipt.payload_digest, digest);
    assert_eq!(
        receipt.processing_state,
        memory_event_store::ProcessingState::Pending
    );
    let accepted_event_id = receipt.event_id.clone();
    tx.commit().expect("commit shared ActiveWriteTx");

    let mut event_store = SqliteEventStore::open(&path).expect("reopen EventStore");
    let payload_receipt = event_store
        .accept_with_payload(envelope.clone(), payload, std::slice::from_ref(&scope))
        .expect("attach verified payload to accepted receipt");
    assert_eq!(payload_receipt, receipt);
    let pending = event_store
        .pending_compile_intents()
        .expect("read durable compile outbox");
    assert_eq!(pending.len(), 1);
    assert_eq!(pending[0].receipt().event_id, accepted_event_id);
    assert_eq!(pending[0].receipt().payload_digest, digest);
    assert_eq!(pending[0].envelope().event_kind, "memory.observed");
    eprintln!(
        "accepted_event_id={} pending_compile_intents={}",
        accepted_event_id.as_str(),
        pending.len()
    );
}

struct TenantAuthenticator {
    tenant: &'static str,
    credential: &'static [u8],
}
impl TransportAuthenticator for TenantAuthenticator {
    fn authenticate(
        &self,
        credential: &[u8],
    ) -> Result<AuthenticatedTransportIdentity, TransportAuthenticationError> {
        if credential != self.credential {
            return Err(TransportAuthenticationError::InvalidCredential);
        }
        AuthenticatedTransportIdentity::from_verified_claims(
            format!("principal-{}", self.tenant),
            self.tenant,
            "memory_reader",
            [
                "memory.candidates.read".to_owned(),
                "memory.verified.read".to_owned(),
            ],
            [
                "memory.search_candidates".to_owned(),
                "memory.read_verified".to_owned(),
            ],
        )
    }
}

fn rpc_read(candidate_id: &str) -> Vec<u8> {
    serde_json::json!({"jsonrpc":"2.0", "id":801, "method":"tools/call",
        "params":{"name":"memory.read_verified", "arguments":{"candidate_id":candidate_id}}})
    .to_string()
    .into_bytes()
}

/// B5 authenticated BMCP + tenant isolation — REAL ProductionMemoryReadComposition,
/// real transport authenticator, and real SQLite MemoryReadPort. B3's conservative
/// provenance is asserted as Unknown/Unchecked, not upgraded by the test.
#[test]
fn production_bmcp_authenticated_read_and_second_tenant_isolation() {
    let dir = TestDir::new("bmcp-tenants");
    let path = dir.path("tenant-memory.sqlite");
    let tenant_a_scope = ScopeRef {
        scope_id: id("tenant-a"),
        scope_kind: ScopeKind::Project,
        namespace_key: "tenant".into(),
    };
    let mut storage = SqliteMemoryStorage::open(&path).expect("open tenant Storage");
    seed_memory(
        &mut storage,
        "tenant-a-memory",
        tenant_a_scope,
        "tenant A secret",
        ContentTrustState::new(ContentTrust::Unverified, TaintSet::untrusted_source()),
    );
    drop(storage);

    let composition =
        ProductionMemoryReadComposition::open(&path).expect("real production composition");
    let auth_a = TenantAuthenticator {
        tenant: "tenant-a",
        credential: b"credential-a",
    };
    let read = composition.handle_request(
        &rpc_read("tenant-a-memory|tenant-a-memory-v1"),
        b"credential-a",
        &auth_a,
    );
    let body = match read {
        bmcp_server::RequestOutcome::Responded { body } => body,
        other => panic!("{other:?}"),
    };
    let response: serde_json::Value = serde_json::from_str(&body).unwrap();
    assert_eq!(response["result"]["isError"], false, "{response}");
    let text = response["result"]["content"][0]["text"]
        .as_str()
        .expect("tool text");
    let verified: serde_json::Value = serde_json::from_str(text).expect("verified response JSON");
    assert_eq!(verified["content"], "tenant A secret");
    assert_eq!(verified["taint"]["untrusted_source"], true);
    assert_eq!(verified["provenance"]["source_level"], "Unknown");
    assert_eq!(verified["provenance"]["signature_status"], "Unchecked");

    let auth_b = TenantAuthenticator {
        tenant: "tenant-b",
        credential: b"credential-b",
    };
    let cross = composition.handle_request(
        &rpc_read("tenant-a-memory|tenant-a-memory-v1"),
        b"credential-b",
        &auth_b,
    );
    let body = match cross {
        bmcp_server::RequestOutcome::Responded { body } => body,
        other => panic!("{other:?}"),
    };
    let cross_response: serde_json::Value = serde_json::from_str(&body).unwrap();
    assert_eq!(cross_response["result"]["isError"], true);
    assert!(
        !body.contains("tenant A secret"),
        "cross-tenant content leaked: {body}"
    );

    // Compatibility ingress has no MemoryReadPort: authentication succeeds,
    // but the read tool is NotWired. This is an explicit negative assertion.
    let no_port = bmcp_server::handle_request_body_with_transport_authenticator_and_memory_port(
        &rpc_read("tenant-a-memory|tenant-a-memory-v1"),
        b"credential-a",
        &auth_a,
        None,
    );
    let body = match no_port {
        bmcp_server::RequestOutcome::Responded { body } => body,
        other => panic!("{other:?}"),
    };
    assert!(
        body.contains("NotWired"),
        "expected NotWired without a port, got {body}"
    );
}

/// B5 Context + Delivery + Taint — real Storage trust persistence, real BMCP
/// authenticated read, real Context assembly, and real file delivery. Structured
/// provenance currently degrades at the SQLite BMCP adapter to Unknown/Unchecked
/// (B3); the assertion records that actual behavior. Context provenance fields
/// are refs only, so no full ProvenanceRecord round-trip is claimed.
#[test]
fn bmcp_taint_flows_through_context_and_file_delivery_without_becoming_clean() {
    let dir = TestDir::new("taint-context-delivery");
    let db = dir.path("taint.sqlite");
    let scope = ScopeRef {
        scope_id: id("tenant-taint"),
        scope_kind: ScopeKind::Project,
        namespace_key: "tenant".into(),
    };
    let mut storage = SqliteMemoryStorage::open(&db).expect("open taint storage");
    seed_memory(
        &mut storage,
        "taint-memory",
        scope.clone(),
        "untrusted source text",
        ContentTrustState::new(ContentTrust::Unverified, TaintSet::untrusted_source()),
    );
    let stored = storage
        .read_content_trust(
            &id("taint-memory"),
            &id("taint-memory-v1"),
            std::slice::from_ref(&scope),
        )
        .expect("read persisted trust")
        .expect("trust declaration");
    assert!(stored.taint.untrusted_source);
    drop(storage);

    let composition =
        ProductionMemoryReadComposition::open(&db).expect("production read composition");
    let auth = TenantAuthenticator {
        tenant: "tenant-taint",
        credential: b"taint-credential",
    };
    let result = composition.handle_request(
        &rpc_read("taint-memory|taint-memory-v1"),
        b"taint-credential",
        &auth,
    );
    let body = match result {
        bmcp_server::RequestOutcome::Responded { body } => body,
        other => panic!("{other:?}"),
    };
    let response: serde_json::Value = serde_json::from_str(&body).unwrap();
    let read: serde_json::Value =
        serde_json::from_str(response["result"]["content"][0]["text"].as_str().unwrap()).unwrap();
    let taint = TaintSet {
        untrusted_source: read["taint"]["untrusted_source"].as_bool().unwrap(),
        derived_from_untrusted: read["taint"]["derived_from_untrusted"].as_bool().unwrap(),
    };
    assert!(taint.untrusted_source);
    let provenance_level = read["provenance"]["source_level"].as_str().unwrap();
    assert_eq!(provenance_level, "Unknown");

    let context_scope = scope;
    let rendered = read["content"].as_str().unwrap().to_owned();
    let candidate = ContextCandidate {
        entry_id: id("taint-entry"),
        memory_id: id("taint-memory"),
        memory_version_id: id("taint-memory-v1"),
        memory_lifecycle: MemoryLifecycle::Active,
        scope_refs: vec![context_scope.clone()],
        tier: ContextTier::P0,
        priority: 10,
        activation_reason: "authenticated BMCP read".into(),
        content_hash: content_hash_for(&rendered),
        rendered_content: rendered,
        source_refs: vec![id("source-taint-memory")],
        evidence_refs: vec![id("source-taint-memory")],
        epistemic_qualifiers: vec![format!("provenance_source_level={provenance_level}")],
        taint,
    };
    let identity = ContextIdentity {
        context_id: id("taint-context"),
        scope_refs: vec![context_scope],
        agent_id: id("taint-agent"),
        agent_instance_id: id("taint-instance"),
        session_id: id("taint-session"),
        task_id: None,
        environment_id: None,
        purpose: "taint propagation test".into(),
        schema_version: "1".into(),
    };
    let snapshot = build_context(
        identity,
        1,
        ContextBudget {
            max_entries: 8,
            max_rendered_bytes: 4096,
        },
        vec![candidate],
    )
    .expect("build context from BMCP-derived candidate");
    assert!(snapshot.entries[0].taint.untrusted_source);
    let payload = DeliveryPayload::from_snapshot(&snapshot).expect("build real delivery payload");
    let delivery_root = dir.path("delivery");
    let mut adapter = FileContextDeliveryAdapter::open(&delivery_root).expect("open file adapter");
    assert_eq!(
        adapter.apply("taint-session", payload),
        Ok(ApplyOutcome::MaterializedLocally)
    );
    let reopened = FileContextDeliveryAdapter::open(&delivery_root).expect("reopen delivery");
    let delivered: serde_json::Value = serde_json::from_str(
        reopened
            .applied_snapshot("taint-session")
            .expect("persisted payload")
            .content(),
    )
    .expect("snapshot JSON");
    assert_eq!(delivered["entries"][0]["taint"]["untrusted_source"], true);
    assert_eq!(
        delivered["entries"][0]["taint"]["derived_from_untrusted"],
        false
    );
    assert_eq!(
        delivered["entries"][0]["epistemic_qualifiers"][0],
        "provenance_source_level=Unknown"
    );
}

/// B5 Compiler admission hop — REAL producer registration/receipt and two
/// REAL dependency receipts are consumed by MemoryCompiler + the production
/// AdmissionPublicationAuthority. The WorkerLease is only a pipeline input
/// fixture: this baseline has no public lease issuer/validator. No authority
/// booleans are fabricated; the production adapter returns false for missing
/// D publication receipts and the compiler returns Blocked, never Published.
#[test]
fn compiler_consumes_real_producer_and_dependency_receipts_then_blocks() {
    let dir = TestDir::new("compiler-real-admission");
    let admission_path = dir.path("admission.sqlite");
    let storage_path = dir.path("storage.sqlite");
    let scope = scoped("tenant:compiler-partial", ScopeKind::Project);
    let producer_id = id("compiler-real-producer");
    let work_id = id("compiler-real-work");
    let principal = producer_id.clone();

    let mut admission = AdmissionLedger::new(
        SqliteAdmissionLedger::open(&admission_path).expect("open real admission ledger"),
    );
    admission
        .register_producer(&producer_id, "registry-digest-real")
        .expect("register producer through production ledger");
    admission
        .register_producer_work(ProducerRegistrationRequest {
            producer_work_item_id: work_id.clone(),
            producer_class: "compiler".into(),
            producer_identity: producer_id.clone(),
            source_refs: vec![id("event-compiler-real")],
            source_lineage_digest: "lineage-compiler-real".into(),
            scope_refs: vec![scope.clone()],
            operation_id: id("operation-compiler-real"),
            correlation_id: id("correlation-compiler-real"),
            causation_id: Some(id("cause-compiler-real")),
            admission_canonical_commit_cursor: Some(id("pending-cursor")),
            canonical_commit_ref: CanonicalCommitRef::pending_d(),
            observed_fence_cursor: id("observed-fence-0"),
            permission_epoch: id("permission-epoch-1"),
            request_digest: "producer-request-real".into(),
            producer_schema_version: "v1".into(),
        })
        .expect("register real producer work item");
    let mut dependency_receipts = Vec::new();
    for (n, source) in ["source-real-a", "source-real-b"].iter().enumerate() {
        let dependency_receipt = admission
            .register_dependency(DependencyRegistrationRequest {
                dependency_registration_id: id(&format!("dependency-real-{n}")),
                artifact_ref: id("derivative-real"),
                artifact_version: id("publication-real"),
                producer_work_item_id: work_id.clone(),
                derivation_run_id: id("run-real"),
                source_ref: id(source),
                source_version: None,
                provenance_ref: id("provenance-real"),
                scope_refs: vec![scope.clone()],
                lineage_digest: "lineage-compiler-real".into(),
                required_dependency_count: 2,
                request_digest: format!("dependency-request-{n}"),
            })
            .expect("register real dependency receipt");
        dependency_receipts.push(dependency_receipt);
    }
    assert_eq!(dependency_receipts.len(), 2);
    assert!(dependency_receipts.iter().all(|receipt| {
        receipt.artifact_ref == id("derivative-real")
            && receipt.artifact_version == id("publication-real")
    }));
    let producer_receipt = admission
        .producer_receipt(&work_id, &principal)
        .expect("read producer receipt for authenticated principal");
    assert_eq!(
        producer_receipt.disposition,
        RegistrationDisposition::Accepted
    );
    assert!(admission
        .dependencies_complete(&id("derivative-real"), &id("publication-real"))
        .expect("verify dependency receipt closure"));
    drop(admission);

    // Compiler input is read back from the real EventStore pending intent,
    // not hand-constructed from test constants.
    let event_path = dir.path("accepted-event.sqlite");
    let payload = "real accepted event payload for compiler".as_bytes();
    let digest = format!("sha256:{:x}", Sha256::digest(payload));
    let envelope = EventEnvelope {
        event_kind: "memory.observed".into(),
        source_type: "compiler-e2e-test".into(),
        source_id: id("event-compiler-real"),
        producer_actor_ref: producer_id.clone(),
        scope_refs: vec![scope.clone()],
        event_time: None,
        payload_ref: "payload:compiler-real".into(),
        payload_digest: digest,
        classification: EventClassification::Observed,
        idempotency_key: "compiler-real-event-key".into(),
        retention_class: "standard".into(),
        correlation_id: id("correlation-compiler-event"),
    };
    let mut event_store = SqliteEventStore::open(&event_path).expect("open real EventStore");
    let receipt = event_store
        .accept_with_payload(envelope, payload, std::slice::from_ref(&scope))
        .expect("persist real event receipt, payload and compile outbox");
    let mut pending = event_store
        .pending_compile_intents()
        .expect("read pending compile intent");
    assert_eq!(pending.len(), 1);
    let intent = pending.remove(0);
    assert_eq!(intent.receipt(), &receipt);
    assert_eq!(intent.envelope().event_kind, "memory.observed");
    let event = AcceptedEvent {
        event_id: Identity::new(intent.receipt().event_id.as_str()).unwrap(),
        receipt_id: Identity::new(intent.receipt().receipt_id.as_str()).unwrap(),
        payload_digest: intent.receipt().payload_digest.clone(),
        payload: String::from_utf8(intent.payload_bytes()).expect("pending payload is UTF-8"),
        compile_intent_durable: true,
    };
    let normalized = NormalizationStage::run(
        ExtractionStage::run(
            IngestionStage::run(event.clone(), 1).expect("real ingestion stage"),
            1,
        )
        .expect("real extraction stage"),
        1,
    )
    .expect("real normalization stage");
    let staging = StagingInput {
        normalized,
        derivative_id: Identity::new("derivative-real").unwrap(),
        publication_id: Identity::new("publication-real").unwrap(),
        dependency_ids: vec![],
        dependency_closure_complete: false,
        producer_admitted: false,
        canonical_commit_cursor_recorded: false,
    };
    let lease = WorkerLease {
        operation_id: Identity::new("operation-compiler-real").unwrap(),
        worker_id: Identity::new("worker-compiler-test-input").unwrap(),
        generation: 1,
    };
    let storage =
        SqliteMemoryStorage::open(&storage_path).expect("open production Storage adapter");
    let authority_admission = AdmissionLedger::new(
        SqliteAdmissionLedger::open(&admission_path).expect("open authority admission handle"),
    );
    let authority = AdmissionPublicationAuthority::new(
        authority_admission,
        &storage,
        ProducerWorkItemId::new(work_id),
        principal,
    );
    let compiler_admission = AdmissionLedger::new(
        SqliteAdmissionLedger::open(&admission_path).expect("open compiler admission handle"),
    );
    let mut compiler = MemoryCompiler {
        authority,
        admission: compiler_admission,
    };
    let outcome = compiler
        .compile(
            event,
            staging,
            lease,
            1,
            &ProducerWorkItemId::new(id("compiler-real-work")),
            &producer_id,
        )
        .expect("real admission receipts reach production compiler publication gate");
    assert_eq!(outcome.disposition, PublicationDisposition::Blocked);
    assert_eq!(
        outcome.derivative.visibility,
        memory_compiler::Visibility::Hidden
    );
    assert_eq!(
        outcome.derivative.dependency_ids.len(),
        2,
        "Compiler must consume both dependency receipts"
    );
}
