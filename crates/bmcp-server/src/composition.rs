use std::collections::BTreeSet;
use std::fmt;
use std::path::Path;
use std::sync::{Arc, Mutex};

use memory_runtime::{
    AuthorityPortError, AuthorityPortResult, AuthorityProviderError, AuthorizationAuthority,
    AuthorizationSnapshot, CanonicalCommitAuthority, CanonicalCommitCursor, ForgetFenceAuthority,
    ForgetFenceCursor, IdentityResolver, PermissionEpoch, ResolvedPrincipal,
    VerifiedIndexAuthority, VerifiedIndexGeneration, VerifiedReadAuthority,
    VerifiedReadAuthorityFactory, VerifiedReadError,
};
use memory_storage::StorageError;
use memory_storage_sqlite::identity_authority::{AuthorityLookupError, IdentityStatus};
use memory_storage_sqlite::{CanonicalFenceTargetKind, SqliteMemoryStorage};

use crate::memory_read::{
    MemoryReadPort, MemoryReadPortError, ReadVerifiedRequest, ReadVerifiedResponse,
    SearchCandidatesRequest, SearchCandidatesResponse,
};
use crate::sqlite_memory_read::SqliteMemoryReadPort;
use crate::{
    handle_request_body_with_transport_authenticator_and_memory_port, RequestOutcome,
    TransportAuthenticator,
};

/// Extracts an out-of-band transport credential and the inner JSON-RPC request
/// body from one transport frame.
///
/// Implementations belong to the trusted transport boundary and must never
/// read identity fields out of JSON-RPC parameters.
pub trait TransportCredentialExtractor: Send + Sync {
    fn extract<'a>(&self, frame: &'a [u8]) -> Option<(&'a [u8], &'a [u8])>;
}

/// Runtime dependency ports injected into `RunningServer` by the composition root.
#[derive(Clone)]
pub struct ServerRuntimePorts {
    pub authenticator: Arc<dyn TransportAuthenticator>,
    pub credential_extractor: Arc<dyn TransportCredentialExtractor>,
    pub memory_port: Arc<dyn MemoryReadPort>,
}

impl fmt::Debug for ServerRuntimePorts {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("ServerRuntimePorts").finish_non_exhaustive()
    }
}

fn map_lookup_error(error: AuthorityLookupError) -> AuthorityPortError {
    match error {
        AuthorityLookupError::Unknown => AuthorityPortError::Unknown,
        AuthorityLookupError::Unavailable => AuthorityPortError::Unavailable,
        AuthorityLookupError::Invalid | AuthorityLookupError::Stale => AuthorityPortError::Invalid,
    }
}

fn map_storage_error(error: StorageError) -> AuthorityPortError {
    match error {
        StorageError::TransactionUnavailable
        | StorageError::WriteLockBusy { .. }
        | StorageError::WriteTransactionFailed { .. } => AuthorityPortError::Unavailable,
        StorageError::InvalidSchema => AuthorityPortError::Invalid,
        _ => AuthorityPortError::Invalid,
    }
}

fn map_verified_read_error(error: VerifiedReadError) -> MemoryReadPortError {
    match error {
        VerifiedReadError::AuthorityProvider(AuthorityProviderError::Unavailable) => {
            MemoryReadPortError::Unavailable
        }
        VerifiedReadError::AuthorityProvider(AuthorityProviderError::InvalidSnapshot) => {
            MemoryReadPortError::IntegrityFailure
        }
        VerifiedReadError::AuthorityProvider(AuthorityProviderError::SnapshotDrifted) => {
            MemoryReadPortError::Unauthorized
        }
        _ => MemoryReadPortError::Unauthorized,
    }
}

fn parse_candidate_id_parts(candidate_id: &str) -> Option<(&str, &str)> {
    let (memory_id, version_id) = candidate_id.split_once('|')?;
    if memory_id.trim().is_empty() || version_id.trim().is_empty() || version_id.contains('|') {
        return None;
    }
    Some((memory_id, version_id))
}

/// Bridges the 4 SQLite-backed authority ports directly to `SqliteMemoryStorage`
/// without introducing a second authorization semantics in `bmcp-server`.
struct SqliteAuthorityAdapter {
    storage: Mutex<SqliteMemoryStorage>,
}

impl SqliteAuthorityAdapter {
    fn new(storage: SqliteMemoryStorage) -> Self {
        Self {
            storage: Mutex::new(storage),
        }
    }

    fn is_target_fenced(
        &self,
        memory_id: &str,
        version_id: &str,
    ) -> Result<bool, MemoryReadPortError> {
        let storage = self
            .storage
            .lock()
            .map_err(|_| MemoryReadPortError::Unavailable)?;

        let memory_fenced = storage
            .is_canonical_target_fenced(CanonicalFenceTargetKind::Memory, memory_id)
            .map_err(|_| MemoryReadPortError::Unavailable)?;
        let version_fenced = storage
            .is_canonical_target_fenced(CanonicalFenceTargetKind::Version, version_id)
            .map_err(|_| MemoryReadPortError::Unavailable)?;

        Ok(memory_fenced || version_fenced)
    }
}

impl IdentityResolver for SqliteAuthorityAdapter {
    fn resolve(&self, presented: &ResolvedPrincipal) -> AuthorityPortResult<ResolvedPrincipal> {
        let storage = self
            .storage
            .lock()
            .map_err(|_| AuthorityPortError::Unavailable)?;

        let identity = storage
            .read_transport_identity(&presented.principal_id)
            .map_err(map_lookup_error)?;

        if identity.status != IdentityStatus::Active {
            return Err(AuthorityPortError::Unknown);
        }
        if identity.principal_id != presented.principal_id {
            return Err(AuthorityPortError::Invalid);
        }
        if identity.tenant_id != presented.tenant_id {
            return Err(AuthorityPortError::Unknown);
        }

        ResolvedPrincipal::new(identity.principal_id, identity.tenant_id)
            .map_err(|_| AuthorityPortError::Invalid)
    }
}

impl AuthorizationAuthority for SqliteAuthorityAdapter {
    fn authorization_for(
        &self,
        principal: &ResolvedPrincipal,
    ) -> AuthorityPortResult<AuthorizationSnapshot> {
        let storage = self
            .storage
            .lock()
            .map_err(|_| AuthorityPortError::Unavailable)?;

        let snapshot = storage
            .read_authorization_snapshot(&principal.principal_id, &principal.tenant_id)
            .map_err(map_lookup_error)?;

        if snapshot.principal_id != principal.principal_id
            || snapshot.tenant_id != principal.tenant_id
            || snapshot.grant_domain != "memory"
            || snapshot.epoch == 0
            || snapshot.scopes.is_empty()
        {
            return Err(AuthorityPortError::Invalid);
        }

        let scopes = snapshot
            .scopes
            .into_iter()
            .map(|grant| grant.scope_id)
            .collect::<BTreeSet<_>>();

        Ok(AuthorizationSnapshot {
            scopes,
            permission_epoch: PermissionEpoch::new(snapshot.epoch),
        })
    }
}

impl ForgetFenceAuthority for SqliteAuthorityAdapter {
    fn current_fence(
        &self,
        _principal: &ResolvedPrincipal,
    ) -> AuthorityPortResult<ForgetFenceCursor> {
        let storage = self
            .storage
            .lock()
            .map_err(|_| AuthorityPortError::Unavailable)?;

        let watermarks = storage
            .canonical_authority_watermarks()
            .map_err(map_storage_error)?;

        if watermarks.max_d_fence_generation == 0 {
            return Err(AuthorityPortError::Unknown);
        }
        if watermarks.max_d_fence_generation > i64::MAX as u64 {
            return Err(AuthorityPortError::Invalid);
        }

        Ok(ForgetFenceCursor::new(watermarks.max_d_fence_generation))
    }
}

impl CanonicalCommitAuthority for SqliteAuthorityAdapter {
    fn current_commit(
        &self,
        _principal: &ResolvedPrincipal,
    ) -> AuthorityPortResult<CanonicalCommitCursor> {
        let storage = self
            .storage
            .lock()
            .map_err(|_| AuthorityPortError::Unavailable)?;

        let cursor = storage
            .canonical_commit_cursor()
            .map_err(map_storage_error)?;

        if cursor == 0 {
            return Err(AuthorityPortError::Unknown);
        }
        if cursor > i64::MAX as u64 {
            return Err(AuthorityPortError::Invalid);
        }

        Ok(CanonicalCommitCursor::new(cursor))
    }
}

/// Fail-closed 5th authority port used when no verified index authority is wired.
struct UnconfiguredVerifiedIndexAuthority;

impl VerifiedIndexAuthority for UnconfiguredVerifiedIndexAuthority {
    fn verified_generation(
        &self,
        _principal: &ResolvedPrincipal,
        _permission_epoch: PermissionEpoch,
        _fence_cursor: ForgetFenceCursor,
        _commit_cursor: CanonicalCommitCursor,
    ) -> AuthorityPortResult<VerifiedIndexGeneration> {
        Err(AuthorityPortError::Unavailable)
    }
}

/// Production PEP wrapper over `SqliteMemoryReadPort` backed by
/// `memory_runtime::VerifiedReadAuthorityFactory`.
///
/// Crate-private: it has no consumer outside `bmcp-server`, and
/// `ProductionMemoryReadComposition::memory_port` publishes it only through
/// `dyn MemoryReadPort`. Keeping the concrete wrapper out of the public API
/// avoids freezing an internal composition detail as a compatibility
/// promise.
pub(crate) struct VerifiedMemoryReadPort {
    inner: SqliteMemoryReadPort,
    authority_ports: SqliteAuthorityAdapter,
    verified_index: Arc<dyn VerifiedIndexAuthority + Send + Sync>,
}

impl VerifiedMemoryReadPort {
    fn open_with_verified_index(
        path: impl AsRef<Path>,
        verified_index: Arc<dyn VerifiedIndexAuthority + Send + Sync>,
    ) -> Result<Self, MemoryReadPortError> {
        let path = path.as_ref();
        let read_storage =
            SqliteMemoryStorage::open(path).map_err(|_| MemoryReadPortError::Unavailable)?;
        let authority_storage =
            SqliteMemoryStorage::open(path).map_err(|_| MemoryReadPortError::Unavailable)?;

        Ok(Self {
            inner: SqliteMemoryReadPort::new(read_storage),
            authority_ports: SqliteAuthorityAdapter::new(authority_storage),
            verified_index,
        })
    }

    fn authority_factory(&self) -> VerifiedReadAuthorityFactory<'_> {
        VerifiedReadAuthorityFactory::new(
            &self.authority_ports,
            &self.authority_ports,
            &self.authority_ports,
            &self.authority_ports,
            self.verified_index.as_ref(),
        )
    }

    fn authorize_pre_read(
        &self,
        principal_id: &str,
        tenant_id: &str,
        scopes: &BTreeSet<String>,
        permission_epoch: Option<u64>,
    ) -> Result<VerifiedReadAuthority, MemoryReadPortError> {
        let presented = ResolvedPrincipal::new(principal_id, tenant_id)
            .map_err(|_| MemoryReadPortError::Unauthorized)?;

        if scopes.is_empty() {
            return Err(MemoryReadPortError::Unauthorized);
        }

        let Some(expected_epoch) = permission_epoch.filter(|&epoch| epoch >= 1) else {
            return Err(MemoryReadPortError::Unauthorized);
        };

        let authority = self
            .authority_factory()
            .issue_for_principal(&presented, scopes)
            .map_err(map_verified_read_error)?;

        if authority.permission_epoch() != Some(PermissionEpoch::new(expected_epoch)) {
            return Err(MemoryReadPortError::Unauthorized);
        }

        Ok(authority)
    }

    /// Post-read fail-closed re-verification before exposing any content or
    /// candidates. If identity, authorization (epoch/scopes), or forget fence
    /// changed during the read, the response is discarded.
    fn reverify_post_read(
        &self,
        authority: &VerifiedReadAuthority,
    ) -> Result<(), MemoryReadPortError> {
        self.authority_factory()
            .recheck_before_emit(authority)
            .map_err(map_verified_read_error)
    }
}

impl MemoryReadPort for VerifiedMemoryReadPort {
    fn search_candidates(
        &self,
        request: SearchCandidatesRequest,
    ) -> Result<SearchCandidatesResponse, MemoryReadPortError> {
        if !request.scopes.contains("memory.candidates.read") {
            return Err(MemoryReadPortError::Unauthorized);
        }

        let required_scopes = BTreeSet::from(["memory.candidates.read".to_owned()]);
        let authority = self.authorize_pre_read(
            &request.principal_id,
            &request.tenant_id,
            &required_scopes,
            request.permission_epoch,
        )?;

        let mut response = self.inner.search_candidates(request)?;
        let mut visible_candidates = Vec::with_capacity(response.candidates.len());
        for candidate in response.candidates {
            let (memory_id, version_id) = parse_candidate_id_parts(&candidate.candidate_id)
                .ok_or(MemoryReadPortError::IntegrityFailure)?;
            if !self
                .authority_ports
                .is_target_fenced(memory_id, version_id)?
            {
                visible_candidates.push(candidate);
            }
        }
        response.candidates = visible_candidates;
        self.reverify_post_read(&authority)?;
        Ok(response)
    }

    fn read_verified(
        &self,
        request: ReadVerifiedRequest,
    ) -> Result<ReadVerifiedResponse, MemoryReadPortError> {
        if !request.scopes.contains("memory.verified.read") {
            return Err(MemoryReadPortError::Unauthorized);
        }

        let required_scopes = BTreeSet::from(["memory.verified.read".to_owned()]);
        let authority = self.authorize_pre_read(
            &request.principal_id,
            &request.tenant_id,
            &required_scopes,
            request.permission_epoch,
        )?;

        let (memory_id, version_id) = parse_candidate_id_parts(&request.candidate_id)
            .ok_or(MemoryReadPortError::InvalidRequest)?;
        if self
            .authority_ports
            .is_target_fenced(memory_id, version_id)?
        {
            return Err(MemoryReadPortError::NotFound);
        }

        let response = self.inner.read_verified(request)?;
        self.reverify_post_read(&authority)?;
        Ok(response)
    }
}

/// Production BMCP composition for file-backed SQLite memory reads.
pub struct ProductionMemoryReadComposition {
    read_port: Arc<VerifiedMemoryReadPort>,
}

impl ProductionMemoryReadComposition {
    /// Opens a file-backed composition with an explicit fail-closed
    /// `UnconfiguredVerifiedIndexAuthority` so no read can bypass
    /// `VerifiedReadAuthorityFactory`.
    pub fn open(path: impl AsRef<Path>) -> Result<Self, MemoryReadPortError> {
        Self::open_with_verified_index(path, Arc::new(UnconfiguredVerifiedIndexAuthority))
    }

    /// Opens a file-backed composition with an explicitly injected 5th
    /// authority port (`VerifiedIndexAuthority`).
    pub fn open_with_verified_index(
        path: impl AsRef<Path>,
        verified_index: Arc<dyn VerifiedIndexAuthority + Send + Sync>,
    ) -> Result<Self, MemoryReadPortError> {
        let read_port = VerifiedMemoryReadPort::open_with_verified_index(path, verified_index)?;

        Ok(Self {
            read_port: Arc::new(read_port),
        })
    }

    /// Returns a shared `MemoryReadPort` handle suitable for `ServerRuntimePorts`.
    pub fn memory_port(&self) -> Arc<dyn MemoryReadPort> {
        Arc::clone(&self.read_port) as Arc<dyn MemoryReadPort>
    }

    pub fn handle_request(
        &self,
        body: &[u8],
        credential: &[u8],
        authenticator: &dyn TransportAuthenticator,
    ) -> RequestOutcome {
        handle_request_body_with_transport_authenticator_and_memory_port(
            body,
            credential,
            authenticator,
            Some(self.read_port.as_ref()),
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use memory_domain::{
        Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind,
        ScopeRef,
    };
    use memory_storage::{CommitRequest, MemoryStorage};
    use rusqlite::params;
    use std::path::PathBuf;
    use std::sync::atomic::{AtomicU64, Ordering};
    use std::time::{SystemTime, UNIX_EPOCH};

    struct StaticVerifiedIndexAuthority;

    impl VerifiedIndexAuthority for StaticVerifiedIndexAuthority {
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

    struct TestDb {
        path: PathBuf,
    }

    impl TestDb {
        fn new(label: &str) -> Self {
            static NEXT: AtomicU64 = AtomicU64::new(0);
            let seq = NEXT.fetch_add(1, Ordering::Relaxed);
            let nanos = SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .expect("clock after UNIX epoch")
                .as_nanos();
            let path = std::env::temp_dir().join(format!(
                "bmcp-composition-{label}-{}-{seq}-{nanos}.db",
                std::process::id()
            ));
            Self { path }
        }

        fn seed_memory_and_authority(&self) {
            let mut storage = SqliteMemoryStorage::open(&self.path).expect("open sqlite");
            let scope = ScopeRef {
                scope_id: OpaqueId::new("tenant-a").expect("valid scope id"),
                scope_kind: ScopeKind::Project,
                namespace_key: "tenant".to_owned(),
            };
            let mem_id = OpaqueId::new("mem-a").expect("valid mem id");
            let ver_id = OpaqueId::new("ver-a").expect("valid ver id");

            storage
                .create_memory(
                    Memory {
                        memory_id: mem_id.clone(),
                        memory_kind: "unit-test".to_owned(),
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
                claim_id: OpaqueId::new("claim-a").expect("valid claim id"),
                subject_ref: OpaqueId::new("subject-a").expect("valid subject id"),
                predicate: "content".to_owned(),
                object_value: "secret-content-a".to_owned(),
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
                            author_kind: "unit-test".to_owned(),
                            change_reason: "seed".to_owned(),
                            claims: vec![claim],
                            entity_refs: Vec::new(),
                            relation_refs: Vec::new(),
                            source_refs: Vec::new(),
                            provenance_refs: Vec::new(),
                            content_digest: "digest-mem-a".to_owned(),
                            schema_version: "1".to_owned(),
                        },
                        idempotency_key: "unit-mem-a-commit".to_owned(),
                        request_digest: "unit-mem-a-digest".to_owned(),
                    },
                    std::slice::from_ref(&scope),
                )
                .expect("commit version");
            drop(storage);

            let conn = rusqlite::Connection::open(&self.path).expect("open raw sqlite");
            conn.execute(
                "INSERT OR REPLACE INTO memory_transport_identities \
                 (principal_id, tenant_id, principal_class, status, created_at, revoked_at) \
                 VALUES (?1, ?2, 'memory_reader', 'active', '2026-12-08T00:00:00Z', NULL)",
                params!["principal-a", "tenant-a"],
            )
            .expect("seed identity");
            conn.execute(
                "INSERT OR REPLACE INTO memory_authorization_epochs \
                 (principal_id, tenant_id, grant_domain, epoch) \
                 VALUES (?1, ?2, 'memory', 1)",
                params!["principal-a", "tenant-a"],
            )
            .expect("seed epoch");
            for scope in ["memory.candidates.read", "memory.verified.read"] {
                conn.execute(
                    "INSERT OR REPLACE INTO memory_authorization_grants \
                     (principal_id, tenant_id, grant_domain, scope_id, epoch, status) \
                     VALUES (?1, ?2, 'memory', ?3, 1, 'active')",
                    params!["principal-a", "tenant-a", scope],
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

        fn open_port(&self) -> VerifiedMemoryReadPort {
            VerifiedMemoryReadPort::open_with_verified_index(
                &self.path,
                Arc::new(StaticVerifiedIndexAuthority),
            )
            .expect("open verified memory read port")
        }
    }

    impl Drop for TestDb {
        fn drop(&mut self) {
            let _ = std::fs::remove_file(&self.path);
            let _ = std::fs::remove_file(self.path.with_extension("db-wal"));
            let _ = std::fs::remove_file(self.path.with_extension("db-shm"));
        }
    }

    #[test]
    fn reverify_post_read_rejects_fence_generation_advance() {
        let db = TestDb::new("reverify-fence");
        db.seed_memory_and_authority();
        let port = db.open_port();

        let scopes = BTreeSet::from(["memory.verified.read".to_owned()]);
        let authority = port
            .authorize_pre_read("principal-a", "tenant-a", &scopes, Some(1))
            .expect("pre-read authorization must succeed");

        let response = port
            .inner
            .read_verified(ReadVerifiedRequest {
                principal_id: "principal-a".to_owned(),
                tenant_id: "tenant-a".to_owned(),
                scopes,
                permission_epoch: Some(1),
                candidate_id: "mem-a|ver-a".to_owned(),
            })
            .expect("inner read must succeed before reverify");
        assert_eq!(response.content, "secret-content-a");

        let conn = rusqlite::Connection::open(&db.path).expect("open sqlite for mutation");
        conn.execute(
            "UPDATE canonical_authority_watermarks SET max_d_fence_generation = 2 WHERE singleton = 1",
            [],
        )
        .expect("advance fence generation");

        assert_eq!(
            port.reverify_post_read(&authority),
            Err(MemoryReadPortError::Unauthorized)
        );
    }

    #[test]
    fn reverify_post_read_rejects_permission_epoch_advance() {
        let db = TestDb::new("reverify-epoch");
        db.seed_memory_and_authority();
        let port = db.open_port();

        let scopes = BTreeSet::from(["memory.verified.read".to_owned()]);
        let authority = port
            .authorize_pre_read("principal-a", "tenant-a", &scopes, Some(1))
            .expect("pre-read authorization must succeed");

        let response = port
            .inner
            .read_verified(ReadVerifiedRequest {
                principal_id: "principal-a".to_owned(),
                tenant_id: "tenant-a".to_owned(),
                scopes,
                permission_epoch: Some(1),
                candidate_id: "mem-a|ver-a".to_owned(),
            })
            .expect("inner read must succeed before reverify");
        assert_eq!(response.content, "secret-content-a");

        let conn = rusqlite::Connection::open(&db.path).expect("open sqlite for mutation");
        conn.execute(
            "UPDATE memory_authorization_epochs SET epoch = 2 \
             WHERE principal_id = 'principal-a' AND tenant_id = 'tenant-a' AND grant_domain = 'memory'",
            [],
        )
        .expect("advance authorization epoch");
        conn.execute(
            "UPDATE memory_authorization_grants SET epoch = 2 \
             WHERE principal_id = 'principal-a' AND tenant_id = 'tenant-a' AND grant_domain = 'memory'",
            [],
        )
        .expect("advance authorization grant epoch");

        assert_eq!(
            port.reverify_post_read(&authority),
            Err(MemoryReadPortError::Unauthorized)
        );
    }

    #[test]
    fn reverify_post_read_rejects_revoked_transport_identity() {
        let db = TestDb::new("reverify-revoked");
        db.seed_memory_and_authority();
        let port = db.open_port();

        let scopes = BTreeSet::from(["memory.verified.read".to_owned()]);
        let authority = port
            .authorize_pre_read("principal-a", "tenant-a", &scopes, Some(1))
            .expect("pre-read authorization must succeed");

        let response = port
            .inner
            .read_verified(ReadVerifiedRequest {
                principal_id: "principal-a".to_owned(),
                tenant_id: "tenant-a".to_owned(),
                scopes,
                permission_epoch: Some(1),
                candidate_id: "mem-a|ver-a".to_owned(),
            })
            .expect("inner read must succeed before reverify");
        assert_eq!(response.content, "secret-content-a");

        let conn = rusqlite::Connection::open(&db.path).expect("open sqlite for mutation");
        conn.execute(
            "UPDATE memory_transport_identities SET status = 'revoked', revoked_at = '2026-12-08T00:01:00Z' \
             WHERE principal_id = 'principal-a'",
            [],
        )
        .expect("revoke transport identity");

        assert_eq!(
            port.reverify_post_read(&authority),
            Err(MemoryReadPortError::Unauthorized)
        );
    }

    #[test]
    fn authorize_pre_read_rejects_missing_or_zero_permission_epoch() {
        let db = TestDb::new("missing-epoch");
        db.seed_memory_and_authority();
        let port = db.open_port();
        let scopes = BTreeSet::from(["memory.verified.read".to_owned()]);

        assert_eq!(
            port.authorize_pre_read("principal-a", "tenant-a", &scopes, None),
            Err(MemoryReadPortError::Unauthorized)
        );
        assert_eq!(
            port.authorize_pre_read("principal-a", "tenant-a", &scopes, Some(0)),
            Err(MemoryReadPortError::Unauthorized)
        );
    }

    #[test]
    fn zero_fence_and_commit_cursors_fail_closed() {
        let db = TestDb::new("zero-cursors");
        db.seed_memory_and_authority();
        let port = db.open_port();
        let principal = ResolvedPrincipal::new("principal-a", "tenant-a").expect("valid principal");
        let scopes = BTreeSet::from(["memory.verified.read".to_owned()]);

        let conn = rusqlite::Connection::open(&db.path).expect("open sqlite");
        conn.execute(
            "UPDATE canonical_authority_watermarks SET max_d_fence_generation = 0 WHERE singleton = 1",
            [],
        )
        .expect("reset fence to 0");
        assert_eq!(
            port.authority_ports.current_fence(&principal),
            Err(AuthorityPortError::Unknown)
        );
        assert_eq!(
            port.authorize_pre_read("principal-a", "tenant-a", &scopes, Some(1)),
            Err(MemoryReadPortError::Unauthorized)
        );

        conn.execute(
            "UPDATE canonical_authority_watermarks SET max_d_fence_generation = 1 WHERE singleton = 1",
            [],
        )
        .expect("restore fence to 1");
        conn.execute(
            "UPDATE canonical_commit_authority SET max_d_commit_cursor = 0 WHERE singleton = 1",
            [],
        )
        .expect("reset commit cursor to 0");
        assert_eq!(
            port.authority_ports.current_commit(&principal),
            Err(AuthorityPortError::Unknown)
        );
        assert_eq!(
            port.authorize_pre_read("principal-a", "tenant-a", &scopes, Some(1)),
            Err(MemoryReadPortError::Unauthorized)
        );
    }

    #[test]
    fn operation_level_scope_enforced_and_non_memory_scopes_ignored() {
        let db = TestDb::new("op-scope");
        db.seed_memory_and_authority();
        let port = db.open_port();

        let missing_search_scope = port.search_candidates(SearchCandidatesRequest {
            principal_id: "principal-a".to_owned(),
            tenant_id: "tenant-a".to_owned(),
            scopes: BTreeSet::from(["memory.verified.read".to_owned()]),
            permission_epoch: Some(1),
            query: "secret".to_owned(),
            limit: 10,
        });
        assert_eq!(missing_search_scope, Err(MemoryReadPortError::Unauthorized));

        let missing_read_scope = port.read_verified(ReadVerifiedRequest {
            principal_id: "principal-a".to_owned(),
            tenant_id: "tenant-a".to_owned(),
            scopes: BTreeSet::from(["memory.candidates.read".to_owned()]),
            permission_epoch: Some(1),
            candidate_id: "mem-a|ver-a".to_owned(),
        });
        assert_eq!(missing_read_scope, Err(MemoryReadPortError::Unauthorized));

        let with_extra_non_memory_scope = port
            .search_candidates(SearchCandidatesRequest {
                principal_id: "principal-a".to_owned(),
                tenant_id: "tenant-a".to_owned(),
                scopes: BTreeSet::from([
                    "memory.candidates.read".to_owned(),
                    "other.domain.read".to_owned(),
                ]),
                permission_epoch: Some(1),
                query: "secret".to_owned(),
                limit: 10,
            })
            .expect("non-memory scope must not interfere with memory grant check");
        assert_eq!(with_extra_non_memory_scope.candidates.len(), 1);
    }

    #[test]
    fn map_verified_read_error_distinguishes_invalid_snapshot_from_unauthorized() {
        assert_eq!(
            map_verified_read_error(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::InvalidSnapshot,
            )),
            MemoryReadPortError::IntegrityFailure
        );
        assert_eq!(
            map_verified_read_error(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::SnapshotDrifted,
            )),
            MemoryReadPortError::Unauthorized
        );
        assert_eq!(
            map_verified_read_error(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::Unavailable,
            )),
            MemoryReadPortError::Unavailable
        );
    }

    #[test]
    fn parse_candidate_id_parts_rejects_malformed_inputs() {
        assert_eq!(
            parse_candidate_id_parts("mem-1|ver-1"),
            Some(("mem-1", "ver-1"))
        );
        assert_eq!(parse_candidate_id_parts("mem-only"), None);
        assert_eq!(parse_candidate_id_parts("|ver-1"), None);
        assert_eq!(parse_candidate_id_parts("mem-1|"), None);
        assert_eq!(parse_candidate_id_parts("mem-1|ver-1|extra"), None);
    }
}
