use std::io::{Read, Write};
use std::net::TcpStream;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Barrier};
use std::thread;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use bmcp_server::composition::ProductionMemoryReadComposition;
use bmcp_server::{
    AuthenticatedTransportIdentity, RequestOutcome, RunningServer, ServerConfig,
    ServerRuntimePorts, TransportAuthenticationError, TransportAuthenticator,
    TransportCredentialExtractor,
};
use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_runtime::{
    AuthorityPortResult, CanonicalCommitCursor, ForgetFenceCursor, PermissionEpoch,
    ResolvedPrincipal, VerifiedIndexAuthority, VerifiedIndexGeneration,
};
use memory_storage::{CommitRequest, MemoryStorage};
use memory_storage_sqlite::authority::{AdvanceFenceRequest, DAuthorityPort, SqliteDAuthority};
use memory_storage_sqlite::{CanonicalFenceTargetKind, SqliteMemoryStorage};
use rusqlite::params;
use serde_json::Value;

const TENANT_A_SECRET: &str = "pep-closure-tenant-a-secret";
const TENANT_B_SECRET: &str = "pep-closure-tenant-b-secret";

fn temp_db_path(label: &str) -> PathBuf {
    let nonce = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .expect("clock after UNIX epoch")
        .as_nanos();
    std::env::temp_dir().join(format!(
        "rt-pep-closure-{label}-{}-{nonce}.db",
        std::process::id()
    ))
}

fn cleanup_db(path: &Path) {
    let _ = std::fs::remove_file(path);
    let _ = std::fs::remove_file(path.with_extension("db-wal"));
    let _ = std::fs::remove_file(path.with_extension("db-shm"));
}

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid test opaque id")
}

fn tenant_scope(tenant_id: &str) -> ScopeRef {
    ScopeRef {
        scope_id: id(tenant_id),
        scope_kind: ScopeKind::Project,
        namespace_key: "tenant".to_owned(),
    }
}

fn seed_memory(
    storage: &mut SqliteMemoryStorage,
    tenant_id: &str,
    memory_id: &str,
    version_id: &str,
    claim_id: &str,
    content: &str,
) {
    let scope = tenant_scope(tenant_id);
    let mem_id = id(memory_id);
    let ver_id = id(version_id);

    storage
        .create_memory(
            Memory {
                memory_id: mem_id.clone(),
                memory_kind: "pep-test".to_owned(),
                scope_refs: vec![scope.clone()],
                current_version_id: None,
                lifecycle_state: MemoryLifecycle::Active,
                retention_class: "test".to_owned(),
                sensitivity: "test".to_owned(),
                created_at: "2026-12-08T00:00:00Z".to_owned(),
                updated_at: "2026-12-08T00:00:00Z".to_owned(),
            },
            std::slice::from_ref(&scope),
        )
        .expect("create memory");

    let claim = Claim {
        claim_id: id(claim_id),
        subject_ref: id(&format!("{memory_id}-subject")),
        predicate: "content".to_owned(),
        object_value: content.to_owned(),
        polarity: "positive".to_owned(),
        epistemic_status: EpistemicStatus::Observed,
        confidence: None,
        temporal_ref: None,
        asserted_at: "2026-12-08T00:00:00Z".to_owned(),
        scope_refs: vec![scope.clone()],
        qualifiers: Vec::new(),
        evidence_refs: Vec::new(),
    };

    storage
        .commit_version(
            CommitRequest {
                memory_id: mem_id.clone(),
                expected_current_version: None,
                new_version: MemoryVersion {
                    memory_version_id: ver_id,
                    memory_id: mem_id,
                    version_number: 1,
                    parent_version_id: None,
                    created_at: "2026-12-08T00:00:00Z".to_owned(),
                    author_kind: "pep-test".to_owned(),
                    change_reason: "seed".to_owned(),
                    claims: vec![claim],
                    entity_refs: Vec::new(),
                    relation_refs: Vec::new(),
                    source_refs: Vec::new(),
                    provenance_refs: Vec::new(),
                    content_digest: format!("digest-{memory_id}"),
                    schema_version: "1".to_owned(),
                },
                idempotency_key: format!("pep-{memory_id}-commit"),
                request_digest: format!("pep-{memory_id}-digest"),
            },
            std::slice::from_ref(&scope),
        )
        .expect("commit version");
}

fn seed_authority(
    path: &Path,
    principal_id: &str,
    tenant_id: &str,
    status: &str,
    epoch: u64,
    scopes: &[&str],
) {
    let conn = rusqlite::Connection::open(path).expect("open sqlite for authority seed");
    let revoked_at = if status == "revoked" {
        Some("2026-12-08T00:01:00Z")
    } else {
        None
    };

    conn.execute(
        "INSERT OR REPLACE INTO memory_transport_identities \
         (principal_id, tenant_id, principal_class, status, created_at, revoked_at) \
         VALUES (?1, ?2, 'memory_reader', ?3, '2026-12-08T00:00:00Z', ?4)",
        params![principal_id, tenant_id, status, revoked_at],
    )
    .expect("seed identity");

    conn.execute(
        "INSERT OR REPLACE INTO memory_authorization_epochs \
         (principal_id, tenant_id, grant_domain, epoch) \
         VALUES (?1, ?2, 'memory', ?3)",
        params![principal_id, tenant_id, epoch as i64],
    )
    .expect("seed epoch");

    conn.execute(
        "DELETE FROM memory_authorization_grants \
         WHERE principal_id = ?1 AND tenant_id = ?2 AND grant_domain = 'memory'",
        params![principal_id, tenant_id],
    )
    .expect("clear old grants");

    for scope in scopes {
        conn.execute(
            "INSERT INTO memory_authorization_grants \
             (principal_id, tenant_id, grant_domain, scope_id, epoch, status) \
             VALUES (?1, ?2, 'memory', ?3, ?4, 'active')",
            params![principal_id, tenant_id, *scope, epoch as i64],
        )
        .expect("seed grant");
    }
    conn.execute(
        "UPDATE canonical_authority_watermarks SET max_d_fence_generation = 1 WHERE singleton = 1",
        [],
    )
    .expect("seed fence watermark");
    conn.execute(
        "UPDATE canonical_commit_authority SET max_d_commit_cursor = 1 WHERE singleton = 1",
        [],
    )
    .expect("seed commit cursor");
}

struct StubVerifiedIndexAuthority;

impl VerifiedIndexAuthority for StubVerifiedIndexAuthority {
    fn verified_generation(
        &self,
        _principal: &ResolvedPrincipal,
        _permission_epoch: PermissionEpoch,
        _fence_cursor: ForgetFenceCursor,
        _commit_cursor: CanonicalCommitCursor,
    ) -> AuthorityPortResult<VerifiedIndexGeneration> {
        Ok(VerifiedIndexGeneration(1))
    }
}

struct StaticAuthenticator {
    credential: Vec<u8>,
    principal_id: String,
    tenant_id: String,
    scopes: Vec<String>,
    permission_epoch: Option<u64>,
}

impl TransportAuthenticator for StaticAuthenticator {
    fn authenticate(
        &self,
        credential: &[u8],
    ) -> Result<AuthenticatedTransportIdentity, TransportAuthenticationError> {
        if credential != self.credential.as_slice() {
            return Err(TransportAuthenticationError::InvalidCredential);
        }

        let identity = AuthenticatedTransportIdentity::from_verified_claims(
            self.principal_id.clone(),
            self.tenant_id.clone(),
            "memory_reader",
            self.scopes.clone(),
            [
                "memory.search_candidates".to_owned(),
                "memory.read_verified".to_owned(),
            ],
        )?;

        match self.permission_epoch {
            Some(epoch) => identity.with_permission_epoch(epoch),
            None => Ok(identity),
        }
    }
}

fn search_rpc(query: &str) -> Vec<u8> {
    serde_json::json!({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "memory.search_candidates",
            "arguments": { "query": query }
        }
    })
    .to_string()
    .into_bytes()
}

fn read_rpc(candidate_id: &str) -> Vec<u8> {
    serde_json::json!({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "memory.read_verified",
            "arguments": { "candidate_id": candidate_id }
        }
    })
    .to_string()
    .into_bytes()
}

fn parse_outcome(outcome: RequestOutcome) -> Value {
    match outcome {
        RequestOutcome::Responded { body } => {
            serde_json::from_str(&body).expect("response must be valid JSON")
        }
        other => panic!("expected Responded, got {other:?}"),
    }
}

fn extract_tool_error(response: &Value) -> String {
    assert_eq!(
        response["result"]["isError"], true,
        "expected tool error: {response}"
    );
    let text = response["result"]["content"][0]["text"]
        .as_str()
        .expect("tool error text");
    let parsed: Value = serde_json::from_str(text).expect("tool error JSON");
    parsed["error"]
        .as_str()
        .expect("error code field")
        .to_owned()
}

/// 1. Composition-root PEP matrix test:
///    valid 6-dim allow, revoked principal deny, tenant mismatch deny,
///    insufficient scope deny, stale permission_epoch deny, missing VerifiedIndexAuthority deny.
#[test]
fn pep_composition_matrix_enforces_all_six_dimensions() {
    let path = temp_db_path("matrix");
    {
        let mut storage = SqliteMemoryStorage::open(&path).expect("open sqlite");
        seed_memory(
            &mut storage,
            "tenant-a",
            "mem-a",
            "ver-a",
            "claim-a",
            TENANT_A_SECRET,
        );
        seed_memory(
            &mut storage,
            "tenant-b",
            "mem-b",
            "ver-b",
            "claim-b",
            TENANT_B_SECRET,
        );
    }

    seed_authority(
        &path,
        "principal-a",
        "tenant-a",
        "active",
        5,
        &["memory.candidates.read", "memory.verified.read"],
    );
    seed_authority(
        &path,
        "principal-revoked",
        "tenant-a",
        "revoked",
        5,
        &["memory.candidates.read", "memory.verified.read"],
    );
    seed_authority(
        &path,
        "principal-search-only",
        "tenant-a",
        "active",
        5,
        &["memory.candidates.read"],
    );

    // 1a. Missing VerifiedIndexAuthority -> Unavailable (Fail-Closed).
    {
        let unconfigured =
            ProductionMemoryReadComposition::open(&path).expect("open unconfigured composition");
        let auth = StaticAuthenticator {
            credential: b"cred-a".to_vec(),
            principal_id: "principal-a".to_owned(),
            tenant_id: "tenant-a".to_owned(),
            scopes: vec![
                "memory.candidates.read".to_owned(),
                "memory.verified.read".to_owned(),
            ],
            permission_epoch: Some(5),
        };
        let resp =
            parse_outcome(unconfigured.handle_request(&read_rpc("mem-a|ver-a"), b"cred-a", &auth));
        assert_eq!(extract_tool_error(&resp), "Unavailable");
        assert!(!resp.to_string().contains(TENANT_A_SECRET));
    }

    let composition = ProductionMemoryReadComposition::open_with_verified_index(
        &path,
        Arc::new(StubVerifiedIndexAuthority),
    )
    .expect("open verified composition");

    // 1b. Valid 6-dimensional request -> Allowed.
    let valid_auth = StaticAuthenticator {
        credential: b"cred-a".to_vec(),
        principal_id: "principal-a".to_owned(),
        tenant_id: "tenant-a".to_owned(),
        scopes: vec![
            "memory.candidates.read".to_owned(),
            "memory.verified.read".to_owned(),
        ],
        permission_epoch: Some(5),
    };
    let search_ok = parse_outcome(composition.handle_request(
        &search_rpc(TENANT_A_SECRET),
        b"cred-a",
        &valid_auth,
    ));
    assert_eq!(search_ok["result"]["isError"], false);
    assert!(search_ok.to_string().contains("mem-a|ver-a"));

    let read_ok =
        parse_outcome(composition.handle_request(&read_rpc("mem-a|ver-a"), b"cred-a", &valid_auth));
    assert_eq!(read_ok["result"]["isError"], false);
    assert!(read_ok.to_string().contains(TENANT_A_SECRET));

    // 1c. Revoked principal -> Unauthorized.
    let revoked_auth = StaticAuthenticator {
        credential: b"cred-revoked".to_vec(),
        principal_id: "principal-revoked".to_owned(),
        tenant_id: "tenant-a".to_owned(),
        scopes: vec![
            "memory.candidates.read".to_owned(),
            "memory.verified.read".to_owned(),
        ],
        permission_epoch: Some(5),
    };
    let revoked_resp = parse_outcome(composition.handle_request(
        &read_rpc("mem-a|ver-a"),
        b"cred-revoked",
        &revoked_auth,
    ));
    assert_eq!(extract_tool_error(&revoked_resp), "Unauthorized");
    assert!(!revoked_resp.to_string().contains(TENANT_A_SECRET));

    // 1d. Tenant mismatch (principal-a claims tenant-b) -> Unauthorized.
    let mismatch_auth = StaticAuthenticator {
        credential: b"cred-mismatch".to_vec(),
        principal_id: "principal-a".to_owned(),
        tenant_id: "tenant-b".to_owned(),
        scopes: vec![
            "memory.candidates.read".to_owned(),
            "memory.verified.read".to_owned(),
        ],
        permission_epoch: Some(5),
    };
    let mismatch_resp = parse_outcome(composition.handle_request(
        &read_rpc("mem-b|ver-b"),
        b"cred-mismatch",
        &mismatch_auth,
    ));
    assert_eq!(extract_tool_error(&mismatch_resp), "Unauthorized");
    assert!(!mismatch_resp.to_string().contains(TENANT_B_SECRET));

    // 1e. Insufficient scope in DB (claims memory.verified.read, DB only grants memory.candidates.read) -> Unauthorized.
    let low_scope_auth = StaticAuthenticator {
        credential: b"cred-low-scope".to_vec(),
        principal_id: "principal-search-only".to_owned(),
        tenant_id: "tenant-a".to_owned(),
        scopes: vec![
            "memory.candidates.read".to_owned(),
            "memory.verified.read".to_owned(),
        ],
        permission_epoch: Some(5),
    };
    let low_scope_resp = parse_outcome(composition.handle_request(
        &read_rpc("mem-a|ver-a"),
        b"cred-low-scope",
        &low_scope_auth,
    ));
    assert_eq!(extract_tool_error(&low_scope_resp), "Unauthorized");
    assert!(!low_scope_resp.to_string().contains(TENANT_A_SECRET));

    // 1f. Stale permission_epoch (claim epoch 4 < DB epoch 5) -> Unauthorized.
    let stale_epoch_auth = StaticAuthenticator {
        credential: b"cred-stale".to_vec(),
        principal_id: "principal-a".to_owned(),
        tenant_id: "tenant-a".to_owned(),
        scopes: vec![
            "memory.candidates.read".to_owned(),
            "memory.verified.read".to_owned(),
        ],
        permission_epoch: Some(4),
    };
    let stale_resp = parse_outcome(composition.handle_request(
        &read_rpc("mem-a|ver-a"),
        b"cred-stale",
        &stale_epoch_auth,
    ));
    assert_eq!(extract_tool_error(&stale_resp), "Unauthorized");
    assert!(!stale_resp.to_string().contains(TENANT_A_SECRET));

    // Also verify with_permission_epoch(0) fails closed.
    let zero_epoch = AuthenticatedTransportIdentity::from_verified_claims(
        "principal-a",
        "tenant-a",
        "memory_reader",
        ["memory.verified.read".to_owned()],
        ["memory.read_verified".to_owned()],
    )
    .unwrap()
    .with_permission_epoch(0);
    assert_eq!(
        zero_epoch,
        Err(TransportAuthenticationError::InvalidIdentity)
    );

    drop(composition);
    cleanup_db(&path);
}

struct TabPrefixCredentialExtractor;

impl TransportCredentialExtractor for TabPrefixCredentialExtractor {
    fn extract<'a>(&self, frame: &'a [u8]) -> Option<(&'a [u8], &'a [u8])> {
        let prefix = b"AUTH:";
        let rest = frame.strip_prefix(prefix)?;
        let sep = rest.iter().position(|byte| *byte == b'\t')?;
        let (credential, body_with_tab) = rest.split_at(sep);
        Some((credential, &body_with_tab[1..]))
    }
}

fn send_tcp_frame(addr: std::net::SocketAddr, frame: &[u8]) -> Value {
    let mut stream = TcpStream::connect(addr).expect("connect to RunningServer");
    stream
        .set_read_timeout(Some(Duration::from_secs(5)))
        .expect("set read timeout");
    stream.write_all(frame).expect("write frame");
    stream.write_all(b"\n").expect("write newline");
    stream.flush().expect("flush");

    let mut response = String::new();
    stream
        .read_to_string(&mut response)
        .expect("read response from server");
    serde_json::from_str(response.trim()).expect("server response must be valid JSON")
}

/// 2. TCP RunningServer end-to-end test:
///    real TCP listener with ServerConfig::with_runtime_ports, verifying
///    out-of-band credential read, missing/forged credential fail-closed,
///    and parameter spoofing rejection.
#[test]
fn tcp_running_server_enforces_out_of_band_credentials_and_pep() {
    let path = temp_db_path("tcp-e2e");
    {
        let mut storage = SqliteMemoryStorage::open(&path).expect("open sqlite");
        seed_memory(
            &mut storage,
            "tenant-a",
            "mem-a",
            "ver-a",
            "claim-a",
            TENANT_A_SECRET,
        );
        seed_memory(
            &mut storage,
            "tenant-b",
            "mem-b",
            "ver-b",
            "claim-b",
            TENANT_B_SECRET,
        );
    }

    seed_authority(
        &path,
        "principal-a",
        "tenant-a",
        "active",
        3,
        &["memory.candidates.read", "memory.verified.read"],
    );

    let composition = ProductionMemoryReadComposition::open_with_verified_index(
        &path,
        Arc::new(StubVerifiedIndexAuthority),
    )
    .expect("open verified composition");

    let ports = ServerRuntimePorts {
        authenticator: Arc::new(StaticAuthenticator {
            credential: b"valid-oob-token".to_vec(),
            principal_id: "principal-a".to_owned(),
            tenant_id: "tenant-a".to_owned(),
            scopes: vec![
                "memory.candidates.read".to_owned(),
                "memory.verified.read".to_owned(),
            ],
            permission_epoch: Some(3),
        }),
        credential_extractor: Arc::new(TabPrefixCredentialExtractor),
        memory_port: composition.memory_port(),
    };

    let server = RunningServer::start(ServerConfig::new("127.0.0.1:0").with_runtime_ports(ports))
        .expect("start TCP RunningServer");
    let addr = server.local_addr();

    // 2a. Valid out-of-band credential -> succeeds for tenant-a.
    let mut valid_frame = b"AUTH:valid-oob-token\t".to_vec();
    valid_frame.extend_from_slice(&read_rpc("mem-a|ver-a"));
    let ok_resp = send_tcp_frame(addr, &valid_frame);
    assert_eq!(ok_resp["result"]["isError"], false);
    assert!(ok_resp.to_string().contains(TENANT_A_SECRET));

    // 2b. Missing out-of-band credential -> Unauthenticated (Fail-Closed).
    let missing_resp = send_tcp_frame(addr, &read_rpc("mem-a|ver-a"));
    assert_eq!(extract_tool_error(&missing_resp), "Unauthenticated");
    assert!(!missing_resp.to_string().contains(TENANT_A_SECRET));

    // 2c. Forged out-of-band credential -> Unauthenticated (Fail-Closed).
    let mut forged_frame = b"AUTH:forged-token\t".to_vec();
    forged_frame.extend_from_slice(&read_rpc("mem-a|ver-a"));
    let forged_resp = send_tcp_frame(addr, &forged_frame);
    assert_eq!(extract_tool_error(&forged_resp), "Unauthenticated");
    assert!(!forged_resp.to_string().contains(TENANT_A_SECRET));

    // 2d. Argument spoofing (tenant_id / principal_id in arguments) -> rejected.
    let spoofed_args = serde_json::json!({
        "jsonrpc": "2.0",
        "id": 99,
        "method": "tools/call",
        "params": {
            "name": "memory.read_verified",
            "arguments": {
                "candidate_id": "mem-b|ver-b",
                "tenant_id": "tenant-b",
                "principal_id": "principal-b"
            }
        }
    })
    .to_string();
    let mut spoof_frame = b"AUTH:valid-oob-token\t".to_vec();
    spoof_frame.extend_from_slice(spoofed_args.as_bytes());
    let spoof_resp = send_tcp_frame(addr, &spoof_frame);
    assert_eq!(spoof_resp["error"]["code"], -32602);
    assert!(spoof_resp["error"]["message"]
        .as_str()
        .unwrap_or_default()
        .contains("unexpected argument"));
    assert!(!spoof_resp.to_string().contains(TENANT_B_SECRET));

    // 2e. Top-level params spoofing (tenant_id / principal_id in params) cannot override
    //     out-of-band identity; tenant-a still cannot read tenant-b's memory.
    let spoofed_params = serde_json::json!({
        "jsonrpc": "2.0",
        "id": 100,
        "method": "tools/call",
        "params": {
            "name": "memory.read_verified",
            "tenant_id": "tenant-b",
            "principal_id": "principal-b",
            "arguments": {
                "candidate_id": "mem-b|ver-b"
            }
        }
    })
    .to_string();
    let mut spoof_params_frame = b"AUTH:valid-oob-token\t".to_vec();
    spoof_params_frame.extend_from_slice(spoofed_params.as_bytes());
    let spoof_params_resp = send_tcp_frame(addr, &spoof_params_frame);
    assert_eq!(extract_tool_error(&spoof_params_resp), "NotFound");
    assert!(!spoof_params_resp.to_string().contains(TENANT_B_SECRET));

    server.shutdown().expect("shutdown server");
    drop(composition);
    cleanup_db(&path);
}

/// 3. Multi-threaded concurrent permission_epoch advance race test:
///    verifies 100% rejection of stale epoch after advance and zero lock poisoning.
#[test]
fn concurrent_permission_epoch_advance_rejects_stale_epoch_without_lock_poisoning() {
    let path = temp_db_path("concurrent-epoch");
    {
        let mut storage = SqliteMemoryStorage::open(&path).expect("open sqlite");
        seed_memory(
            &mut storage,
            "tenant-a",
            "mem-a",
            "ver-a",
            "claim-a",
            TENANT_A_SECRET,
        );
    }

    seed_authority(
        &path,
        "principal-a",
        "tenant-a",
        "active",
        10,
        &["memory.candidates.read", "memory.verified.read"],
    );

    let composition = Arc::new(
        ProductionMemoryReadComposition::open_with_verified_index(
            &path,
            Arc::new(StubVerifiedIndexAuthority),
        )
        .expect("open verified composition"),
    );

    let reader_threads = 4;
    let barrier = Arc::new(Barrier::new(reader_threads + 1));

    let mut handles = Vec::with_capacity(reader_threads);
    for _ in 0..reader_threads {
        let comp = Arc::clone(&composition);
        let bar = Arc::clone(&barrier);
        handles.push(thread::spawn(move || {
            let stale_auth = StaticAuthenticator {
                credential: b"cred-10".to_vec(),
                principal_id: "principal-a".to_owned(),
                tenant_id: "tenant-a".to_owned(),
                scopes: vec![
                    "memory.candidates.read".to_owned(),
                    "memory.verified.read".to_owned(),
                ],
                permission_epoch: Some(10),
            };
            bar.wait();
            for _ in 0..16 {
                let resp = parse_outcome(comp.handle_request(
                    &read_rpc("mem-a|ver-a"),
                    b"cred-10",
                    &stale_auth,
                ));
                let is_err = resp["result"]["isError"].as_bool().expect("isError bool");
                if is_err {
                    let code = extract_tool_error(&resp);
                    assert!(
                        code == "Unauthorized" || code == "Unavailable",
                        "unexpected error code during race: {code}"
                    );
                    assert!(!resp.to_string().contains(TENANT_A_SECRET));
                }
            }
        }));
    }

    let advance_path = path.clone();
    let advance_barrier = Arc::clone(&barrier);
    let advancer = thread::spawn(move || {
        let storage = SqliteMemoryStorage::open(&advance_path).expect("open advancing storage");
        advance_barrier.wait();
        storage
            .advance_authorization_epoch("principal-a", "tenant-a")
            .expect("advance epoch")
    });

    let new_epoch = advancer.join().expect("advancer must not panic");
    assert_eq!(new_epoch, 11);

    for handle in handles {
        handle.join().expect("reader worker must not panic");
    }

    // After advance completes, 100% of stale-epoch (10) calls must fail closed.
    let stale_auth = StaticAuthenticator {
        credential: b"cred-10".to_vec(),
        principal_id: "principal-a".to_owned(),
        tenant_id: "tenant-a".to_owned(),
        scopes: vec![
            "memory.candidates.read".to_owned(),
            "memory.verified.read".to_owned(),
        ],
        permission_epoch: Some(10),
    };
    for _ in 0..8 {
        let resp = parse_outcome(composition.handle_request(
            &read_rpc("mem-a|ver-a"),
            b"cred-10",
            &stale_auth,
        ));
        assert_eq!(extract_tool_error(&resp), "Unauthorized");
        assert!(!resp.to_string().contains(TENANT_A_SECRET));
    }

    // Fresh epoch (11) succeeds immediately, proving no lock poisoning.
    let fresh_auth = StaticAuthenticator {
        credential: b"cred-11".to_vec(),
        principal_id: "principal-a".to_owned(),
        tenant_id: "tenant-a".to_owned(),
        scopes: vec![
            "memory.candidates.read".to_owned(),
            "memory.verified.read".to_owned(),
        ],
        permission_epoch: Some(11),
    };
    let ok_resp = parse_outcome(composition.handle_request(
        &read_rpc("mem-a|ver-a"),
        b"cred-11",
        &fresh_auth,
    ));
    assert_eq!(ok_resp["result"]["isError"], false);
    assert!(ok_resp.to_string().contains(TENANT_A_SECRET));

    drop(composition);
    cleanup_db(&path);
}

#[test]
fn cli_memory_db_flag_fails_closed_before_listening() {
    let output = std::process::Command::new(env!("CARGO_BIN_EXE_bmcp-server"))
        .args(["--memory-db", "/tmp/nonexistent-pep-check.db"])
        .output()
        .expect("run bmcp-server binary");

    assert!(
        !output.status.success(),
        "CLI must exit non-zero for --memory-db"
    );
    let stdout = String::from_utf8_lossy(&output.stdout);
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        !stdout.contains("listening on"),
        "must not listen: {stdout}"
    );
    assert!(
        stderr.contains("fail-closed"),
        "expected fail-closed diagnostic on stderr, got: {stderr}"
    );
}
#[test]
fn fenced_memory_and_version_are_excluded_from_search_and_return_not_found_on_read() {
    let path = temp_db_path("target-fence");
    {
        let mut storage = SqliteMemoryStorage::open(&path).expect("open sqlite");
        seed_memory(
            &mut storage,
            "tenant-a",
            "mem-active",
            "ver-active",
            "claim-active",
            "fence-probe active-visible-secret",
        );
        seed_memory(
            &mut storage,
            "tenant-a",
            "mem-fenced-mem",
            "ver-fenced-mem",
            "claim-fenced-mem",
            "fence-probe memory-fenced-secret",
        );
        seed_memory(
            &mut storage,
            "tenant-a",
            "mem-fenced-ver",
            "ver-fenced-ver",
            "claim-fenced-ver",
            "fence-probe version-fenced-secret",
        );
    }

    seed_authority(
        &path,
        "principal-a",
        "tenant-a",
        "active",
        5,
        &["memory.candidates.read", "memory.verified.read"],
    );

    {
        let conn = rusqlite::Connection::open(&path).expect("open sqlite for target fences");
        SqliteDAuthority
            .advance_fence_for_target(
                &conn,
                &AdvanceFenceRequest {
                    target_kind: CanonicalFenceTargetKind::Memory,
                    target_id: id("mem-fenced-mem"),
                    memory_id: id("mem-fenced-mem"),
                    reason_digest: "sha256:fence-memory".to_owned(),
                },
            )
            .expect("fence memory target");
        SqliteDAuthority
            .advance_fence_for_target(
                &conn,
                &AdvanceFenceRequest {
                    target_kind: CanonicalFenceTargetKind::Version,
                    target_id: id("ver-fenced-ver"),
                    memory_id: id("mem-fenced-ver"),
                    reason_digest: "sha256:fence-version".to_owned(),
                },
            )
            .expect("fence version target");
    }

    let composition = ProductionMemoryReadComposition::open_with_verified_index(
        &path,
        Arc::new(StubVerifiedIndexAuthority),
    )
    .expect("open verified composition");

    let auth = StaticAuthenticator {
        credential: b"cred-a".to_vec(),
        principal_id: "principal-a".to_owned(),
        tenant_id: "tenant-a".to_owned(),
        scopes: vec![
            "memory.candidates.read".to_owned(),
            "memory.verified.read".to_owned(),
        ],
        permission_epoch: Some(5),
    };

    let search_resp =
        parse_outcome(composition.handle_request(&search_rpc("fence-probe"), b"cred-a", &auth));
    assert_eq!(search_resp["result"]["isError"], false);
    let search_text = search_resp.to_string();
    assert!(search_text.contains("mem-active|ver-active"));
    assert!(!search_text.contains("mem-fenced-mem|ver-fenced-mem"));
    assert!(!search_text.contains("mem-fenced-ver|ver-fenced-ver"));

    let active_read = parse_outcome(composition.handle_request(
        &read_rpc("mem-active|ver-active"),
        b"cred-a",
        &auth,
    ));
    assert_eq!(active_read["result"]["isError"], false);
    assert!(active_read.to_string().contains("active-visible-secret"));

    let mem_fenced_read = parse_outcome(composition.handle_request(
        &read_rpc("mem-fenced-mem|ver-fenced-mem"),
        b"cred-a",
        &auth,
    ));
    assert_eq!(extract_tool_error(&mem_fenced_read), "NotFound");
    assert!(!mem_fenced_read.to_string().contains("memory-fenced-secret"));

    let ver_fenced_read = parse_outcome(composition.handle_request(
        &read_rpc("mem-fenced-ver|ver-fenced-ver"),
        b"cred-a",
        &auth,
    ));
    assert_eq!(extract_tool_error(&ver_fenced_read), "NotFound");
    assert!(!ver_fenced_read
        .to_string()
        .contains("version-fenced-secret"));

    drop(composition);
    cleanup_db(&path);
}

#[test]
fn concurrent_fence_advance_and_identity_revocation_reject_without_lock_poisoning() {
    let path = temp_db_path("concurrent-fence-revoke");
    {
        let mut storage = SqliteMemoryStorage::open(&path).expect("open sqlite");
        seed_memory(
            &mut storage,
            "tenant-a",
            "mem-forget",
            "ver-forget",
            "claim-forget",
            "forget-race-secret",
        );
        seed_memory(
            &mut storage,
            "tenant-a",
            "mem-survive",
            "ver-survive",
            "claim-survive",
            "survive-race-secret",
        );
    }

    seed_authority(
        &path,
        "principal-a",
        "tenant-a",
        "active",
        5,
        &["memory.candidates.read", "memory.verified.read"],
    );
    seed_authority(
        &path,
        "principal-revokable",
        "tenant-a",
        "active",
        5,
        &["memory.candidates.read", "memory.verified.read"],
    );

    let composition = Arc::new(
        ProductionMemoryReadComposition::open_with_verified_index(
            &path,
            Arc::new(StubVerifiedIndexAuthority),
        )
        .expect("open verified composition"),
    );

    // Phase 1: concurrent advance_fence_for_target while readers hammer mem-forget|ver-forget.
    let reader_threads = 4;
    let fence_barrier = Arc::new(Barrier::new(reader_threads + 1));
    let mut fence_handles = Vec::with_capacity(reader_threads);
    for _ in 0..reader_threads {
        let comp = Arc::clone(&composition);
        let bar = Arc::clone(&fence_barrier);
        fence_handles.push(thread::spawn(move || {
            let auth = StaticAuthenticator {
                credential: b"cred-a".to_vec(),
                principal_id: "principal-a".to_owned(),
                tenant_id: "tenant-a".to_owned(),
                scopes: vec![
                    "memory.candidates.read".to_owned(),
                    "memory.verified.read".to_owned(),
                ],
                permission_epoch: Some(5),
            };
            bar.wait();
            for _ in 0..16 {
                let resp = parse_outcome(comp.handle_request(
                    &read_rpc("mem-forget|ver-forget"),
                    b"cred-a",
                    &auth,
                ));
                let is_err = resp["result"]["isError"].as_bool().expect("isError bool");
                if is_err {
                    let code = extract_tool_error(&resp);
                    assert!(
                        code == "NotFound" || code == "Unauthorized" || code == "Unavailable",
                        "unexpected error code during fence race: {code}"
                    );
                    assert!(!resp.to_string().contains("forget-race-secret"));
                }
            }
        }));
    }

    let fence_path = path.clone();
    let fence_writer_barrier = Arc::clone(&fence_barrier);
    let fence_writer = thread::spawn(move || {
        let conn = rusqlite::Connection::open(&fence_path).expect("open sqlite for fence race");
        conn.busy_timeout(Duration::from_secs(5))
            .expect("set busy timeout");
        fence_writer_barrier.wait();
        SqliteDAuthority
            .advance_fence_for_target(
                &conn,
                &AdvanceFenceRequest {
                    target_kind: CanonicalFenceTargetKind::Memory,
                    target_id: id("mem-forget"),
                    memory_id: id("mem-forget"),
                    reason_digest: "sha256:concurrent-forget".to_owned(),
                },
            )
            .expect("advance fence for mem-forget")
    });

    let evidence = fence_writer.join().expect("fence writer must not panic");
    assert!(evidence.d_fence_generation >= 1);
    for handle in fence_handles {
        handle.join().expect("fence reader worker must not panic");
    }

    let principal_a_auth = StaticAuthenticator {
        credential: b"cred-a".to_vec(),
        principal_id: "principal-a".to_owned(),
        tenant_id: "tenant-a".to_owned(),
        scopes: vec![
            "memory.candidates.read".to_owned(),
            "memory.verified.read".to_owned(),
        ],
        permission_epoch: Some(5),
    };
    for _ in 0..8 {
        let resp = parse_outcome(composition.handle_request(
            &read_rpc("mem-forget|ver-forget"),
            b"cred-a",
            &principal_a_auth,
        ));
        assert_eq!(extract_tool_error(&resp), "NotFound");
        assert!(!resp.to_string().contains("forget-race-secret"));
    }
    let search_after_fence = parse_outcome(composition.handle_request(
        &search_rpc("forget-race-secret"),
        b"cred-a",
        &principal_a_auth,
    ));
    assert_eq!(search_after_fence["result"]["isError"], false);
    assert!(!search_after_fence
        .to_string()
        .contains("mem-forget|ver-forget"));

    let survive_ok = parse_outcome(composition.handle_request(
        &read_rpc("mem-survive|ver-survive"),
        b"cred-a",
        &principal_a_auth,
    ));
    assert_eq!(survive_ok["result"]["isError"], false);
    assert!(survive_ok.to_string().contains("survive-race-secret"));

    // Phase 2: concurrent memory_transport_identities revocation while readers hammer reads.
    let revoke_barrier = Arc::new(Barrier::new(reader_threads + 1));
    let mut revoke_handles = Vec::with_capacity(reader_threads);
    for _ in 0..reader_threads {
        let comp = Arc::clone(&composition);
        let bar = Arc::clone(&revoke_barrier);
        revoke_handles.push(thread::spawn(move || {
            let auth = StaticAuthenticator {
                credential: b"cred-revokable".to_vec(),
                principal_id: "principal-revokable".to_owned(),
                tenant_id: "tenant-a".to_owned(),
                scopes: vec![
                    "memory.candidates.read".to_owned(),
                    "memory.verified.read".to_owned(),
                ],
                permission_epoch: Some(5),
            };
            bar.wait();
            for _ in 0..16 {
                let resp = parse_outcome(comp.handle_request(
                    &read_rpc("mem-survive|ver-survive"),
                    b"cred-revokable",
                    &auth,
                ));
                let is_err = resp["result"]["isError"].as_bool().expect("isError bool");
                if is_err {
                    let code = extract_tool_error(&resp);
                    assert!(
                        code == "Unauthorized" || code == "Unavailable",
                        "unexpected error code during revocation race: {code}"
                    );
                    assert!(!resp.to_string().contains("survive-race-secret"));
                }
            }
        }));
    }

    let revoke_path = path.clone();
    let revoker_barrier = Arc::clone(&revoke_barrier);
    let revoker = thread::spawn(move || {
        let conn = rusqlite::Connection::open(&revoke_path).expect("open sqlite for revocation");
        conn.busy_timeout(Duration::from_secs(5))
            .expect("set busy timeout");
        revoker_barrier.wait();
        let updated = conn
            .execute(
                "UPDATE memory_transport_identities \
                 SET status = 'revoked', revoked_at = '2026-12-08T00:05:00Z' \
                 WHERE principal_id = ?1",
                params!["principal-revokable"],
            )
            .expect("revoke transport identity");
        assert_eq!(updated, 1);
    });

    revoker.join().expect("revoker must not panic");
    for handle in revoke_handles {
        handle.join().expect("revoke reader worker must not panic");
    }

    let revoked_auth = StaticAuthenticator {
        credential: b"cred-revokable".to_vec(),
        principal_id: "principal-revokable".to_owned(),
        tenant_id: "tenant-a".to_owned(),
        scopes: vec![
            "memory.candidates.read".to_owned(),
            "memory.verified.read".to_owned(),
        ],
        permission_epoch: Some(5),
    };
    for _ in 0..8 {
        let resp = parse_outcome(composition.handle_request(
            &read_rpc("mem-survive|ver-survive"),
            b"cred-revokable",
            &revoked_auth,
        ));
        assert_eq!(extract_tool_error(&resp), "Unauthorized");
        assert!(!resp.to_string().contains("survive-race-secret"));
    }

    let healthy_resp = parse_outcome(composition.handle_request(
        &read_rpc("mem-survive|ver-survive"),
        b"cred-a",
        &principal_a_auth,
    ));
    assert_eq!(healthy_resp["result"]["isError"], false);
    assert!(healthy_resp.to_string().contains("survive-race-secret"));

    drop(composition);
    cleanup_db(&path);
}
