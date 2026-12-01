//! Final-visibility permission binding for the SQLite storage adapter.
//!
//! The permission epoch that authorizes a publication is re-derived from the
//! authorization authority inside the visibility commit transaction, after every
//! data-dependent check and before the canonical commit cursor is allocated.

use memory_domain::{scope_set_contains_all, Memory, MemoryVersion, OpaqueId, ScopeRef};
use memory_storage::{CommitReceipt, CommitSequence, StorageError};
use rusqlite::{params, OptionalExtension, Transaction, TransactionBehavior};

use crate::SqliteMemoryStorage;

pub(crate) type PublicationPermissionGate<'gate> =
    &'gate dyn Fn(&Transaction<'_>) -> Result<(), StorageError>;

#[allow(clippy::too_many_arguments)]
pub(crate) fn publish_prepared_authorized_transactional(
    store: &mut SqliteMemoryStorage,
    publication_id: &str,
    expected_current_version: Option<OpaqueId>,
    scope: &[ScopeRef],
    gate: Option<PublicationPermissionGate<'_>>,
) -> Result<CommitReceipt, StorageError> {
    SqliteMemoryStorage::validate_scope_set(scope)?;
    if publication_id.is_empty() {
        return Err(StorageError::InvalidSchema);
    }

    let tx = store
        .connection
        .transaction_with_behavior(TransactionBehavior::Immediate)
        .map_err(|_| StorageError::TransactionUnavailable)?;

    let row = tx
        .query_row(
            "SELECT p.memory_id, p.version_id, p.idempotency_key, p.request_digest,
                    p.expected_current_version, p.state, p.commit_sequence,
                    m.scope_json, m.current_version_id, m.memory_json, v.version_json
             FROM publication_preparations p
             JOIN memories m ON m.memory_id = p.memory_id
             JOIN versions v ON v.version_id = p.version_id
             WHERE p.publication_id = ?1",
            params![publication_id],
            |row| {
                Ok((
                    row.get::<_, String>(0)?,
                    row.get::<_, String>(1)?,
                    row.get::<_, String>(2)?,
                    row.get::<_, String>(3)?,
                    row.get::<_, Option<String>>(4)?,
                    row.get::<_, String>(5)?,
                    row.get::<_, Option<i64>>(6)?,
                    row.get::<_, String>(7)?,
                    row.get::<_, Option<String>>(8)?,
                    row.get::<_, String>(9)?,
                    row.get::<_, String>(10)?,
                ))
            },
        )
        .optional()
        .map_err(|_| StorageError::TransactionUnavailable)?
        .ok_or(StorageError::NotFoundOrNotVisible)?;

    let (
        memory_id_text,
        version_id_text,
        idempotency_key,
        request_digest,
        stored_expected,
        state,
        stored_sequence,
        scope_json,
        current_id,
        memory_json,
        version_json,
    ) = row;

    SqliteMemoryStorage::scope_allowed(&scope_json, scope)?;
    let memory_id = OpaqueId::new(memory_id_text).map_err(|_| StorageError::InvalidSchema)?;
    let version_id =
        OpaqueId::new(version_id_text.clone()).map_err(|_| StorageError::InvalidSchema)?;

    let prepared_version: MemoryVersion = SqliteMemoryStorage::decode(&version_json)?;

    SqliteMemoryStorage::ensure_not_forgotten(
        &tx,
        &memory_id,
        Some(&version_id),
        prepared_version.parent_version_id.as_ref(),
    )?;

    // Replay of a published preparation restores the original receipt and
    // never allocates a second sequence.
    if state == "Published" {
        let sequence = stored_sequence
            .filter(|value| *value > 0)
            .ok_or(StorageError::PublicationStateConflict)?;
        let receipt = CommitReceipt {
            memory_id,
            resulting_version_id: version_id,
            commit_sequence: CommitSequence(sequence as u64),
            idempotency_key,
        };
        tx.commit()
            .map_err(|_| StorageError::TransactionUnavailable)?;
        return Ok(receipt);
    }
    if state != "PreparedHidden" {
        return Err(StorageError::PublicationStateConflict);
    }

    if current_id.as_deref() != stored_expected.as_deref()
        || current_id.as_deref() != expected_current_version.as_ref().map(OpaqueId::as_str)
    {
        return Err(StorageError::StaleVersion);
    }

    let memory_scopes: Vec<ScopeRef> = SqliteMemoryStorage::decode(&scope_json)?;
    let version: MemoryVersion = SqliteMemoryStorage::decode(&version_json)?;
    version
        .validate()
        .map_err(|_| StorageError::InvalidSchema)?;
    if version.claims.iter().any(|claim| {
        !scope_set_contains_all(&memory_scopes, &claim.scope_refs)
            || !scope_set_contains_all(scope, &claim.scope_refs)
    }) {
        return Err(StorageError::ScopeMismatch);
    }

    // Re-validate the parent at publish time; the prepare-time check alone
    // cannot vouch for a pointer that may have moved since.
    if let Some(current_id) = current_id.as_deref() {
        if version.parent_version_id.as_ref().map(OpaqueId::as_str) != Some(current_id) {
            return Err(StorageError::StaleVersion);
        }
        let current_json: String = tx
            .query_row(
                "SELECT version_json FROM versions WHERE version_id = ?1",
                params![current_id],
                |row| row.get(0),
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;
        let current: MemoryVersion = SqliteMemoryStorage::decode(&current_json)?;
        version
            .validate_successor(&current)
            .map_err(|_| StorageError::StaleVersion)?;
    } else if version.version_number != 1 || version.parent_version_id.is_some() {
        return Err(StorageError::StaleVersion);
    }

    let key_exists: bool = tx
        .query_row(
            "SELECT EXISTS(SELECT 1 FROM idempotency WHERE idempotency_key = ?1)",
            params![idempotency_key.as_str()],
            |row| row.get(0),
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;
    if key_exists {
        return Err(StorageError::IdempotencyConflict);
    }

    if let Some(gate) = gate {
        gate(&tx)?;
    }

    let next_sequence: i64 = tx
        .query_row(
            "SELECT COALESCE(MAX(commit_sequence), 0) + 1 FROM commit_log",
            [],
            |row| row.get(0),
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;
    if next_sequence <= 0 {
        return Err(StorageError::TransactionUnavailable);
    }

    let changed = tx
        .execute(
            "UPDATE versions SET commit_sequence = ?1 WHERE version_id = ?2 AND commit_sequence < 0",
            params![next_sequence, version_id_text.as_str()],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;
    if changed != 1 {
        return Err(StorageError::PublicationStateConflict);
    }

    let mut updated_memory: Memory = SqliteMemoryStorage::decode(&memory_json)?;
    updated_memory.current_version_id = Some(version_id.clone());
    let updated_memory_json = SqliteMemoryStorage::encode(&updated_memory)?;
    tx.execute(
        "UPDATE memories SET current_version_id = ?1, memory_json = ?2 WHERE memory_id = ?3",
        params![version_id.as_str(), updated_memory_json, memory_id.as_str()],
    )
    .map_err(|_| StorageError::TransactionUnavailable)?;

    tx.execute(
        "INSERT INTO commit_log(commit_sequence, memory_id, version_id) VALUES (?1, ?2, ?3)",
        params![next_sequence, memory_id.as_str(), version_id.as_str()],
    )
    .map_err(|_| StorageError::TransactionUnavailable)?;

    let receipt = CommitReceipt {
        memory_id: memory_id.clone(),
        resulting_version_id: version_id.clone(),
        commit_sequence: CommitSequence(next_sequence as u64),
        idempotency_key: idempotency_key.clone(),
    };
    let receipt_json = SqliteMemoryStorage::encode(&receipt)?;
    tx.execute(
        "INSERT INTO idempotency(idempotency_key, memory_id, request_digest, receipt_json) VALUES (?1, ?2, ?3, ?4)",
        params![idempotency_key.as_str(), memory_id.as_str(), request_digest.as_str(), receipt_json],
    )
    .map_err(|_| StorageError::IdempotencyConflict)?;

    let changed = tx
        .execute(
            "UPDATE publication_preparations SET state = 'Published', commit_sequence = ?1
             WHERE publication_id = ?2 AND state = 'PreparedHidden'",
            params![next_sequence, publication_id],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;
    if changed != 1 {
        return Err(StorageError::PublicationStateConflict);
    }

    tx.commit()
        .map_err(|_| StorageError::TransactionUnavailable)?;
    Ok(receipt)
}

#[cfg(test)]
mod tests {
    use super::*;
    use memory_authorization::{
        mint_commit_permission_decision, AuthorizationAudience, AuthorizationAuthority,
        AuthorizationDecision, AuthorizationEffect, AuthorizationError, AuthorizationOperation,
        AuthorizationRequest, AuthorizationResourceRef, AuthorizationTarget, CapabilityReplayGuard,
        PermissionEpoch, PolicyRef, PrincipalRef, RequestContextRef, ScopeSet, Timestamp,
        VerifiedAuthorization,
    };
    use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
    use memory_storage::{MemoryStorage, PrepareRequest, PublicationState};
    use rusqlite::params;

    const NOW: &str = "2026-12-01T10:00:00Z";
    const EXPIRES_AT: &str = "2026-12-01T11:00:00Z";

    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).expect("valid test identifier")
    }

    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: id("scope-m1"),
            scope_kind: ScopeKind::User,
            namespace_key: "user-m1".to_owned(),
        }
    }

    fn memory() -> Memory {
        Memory {
            memory_id: id("m1"),
            memory_kind: "test-memory".to_owned(),
            scope_refs: vec![scope()],
            current_version_id: None,
            created_at: NOW.to_owned(),
            updated_at: NOW.to_owned(),
            retention_class: "test-retention".to_owned(),
            sensitivity: "test-sensitivity".to_owned(),
            lifecycle_state: MemoryLifecycle::Active,
        }
    }

    fn version(version_id: &str, version_number: u64, parent: Option<&str>) -> MemoryVersion {
        MemoryVersion {
            memory_id: id("m1"),
            memory_version_id: id(version_id),
            version_number,
            parent_version_id: parent.map(id),
            claims: Vec::new(),
            entity_refs: Vec::new(),
            relation_refs: Vec::new(),
            source_refs: Vec::new(),
            provenance_refs: Vec::new(),
            created_at: NOW.to_owned(),
            author_kind: "test-author".to_owned(),
            change_reason: "test-publication".to_owned(),
            content_digest: "test-content-digest".to_owned(),
            schema_version: "1".to_owned(),
        }
    }

    fn prepare(store: &mut SqliteMemoryStorage, publication_id: &str, version_id: &str) {
        store
            .create_memory(memory(), &[scope()])
            .expect("create test memory");

        store
            .prepare_version(
                PrepareRequest {
                    memory_id: id("m1"),
                    expected_current_version: None,
                    new_version: version(version_id, 1, None),
                    idempotency_key: format!("{publication_id}-idempotency"),
                    request_digest: format!("{publication_id}-digest"),
                    publication_id: publication_id.to_owned(),
                    generation: 1,
                },
                &[scope()],
            )
            .expect("prepare hidden version");
    }

    fn target() -> AuthorizationTarget {
        AuthorizationTarget::new(
            PrincipalRef::new("principal-test").expect("valid principal"),
            AuthorizationOperation::PublicationCommitVisibility,
            AuthorizationResourceRef::new("publication-m1").expect("valid resource"),
            ScopeSet::new(vec![scope()]).expect("valid scope set"),
            AuthorizationAudience::new("memory-storage-sqlite").expect("valid audience"),
        )
    }

    fn request() -> AuthorizationRequest {
        AuthorizationRequest::new(
            PrincipalRef::new("principal-test").expect("valid principal"),
            AuthorizationOperation::PublicationCommitVisibility,
            AuthorizationResourceRef::new("publication-m1").expect("valid resource"),
            ScopeSet::new(vec![scope()]).expect("valid scope set"),
            AuthorizationAudience::new("memory-storage-sqlite").expect("valid audience"),
            RequestContextRef::new("commit-permission-test").expect("valid request context"),
        )
    }

    struct TestAuthority {
        epoch: u64,
        watermark: u64,
        revoked: bool,
        now: String,
        expires_at: String,
        effect: AuthorizationEffect,
    }

    impl TestAuthority {
        fn new(epoch: u64, watermark: u64) -> Self {
            Self {
                epoch,
                watermark,
                revoked: false,
                now: NOW.to_owned(),
                expires_at: EXPIRES_AT.to_owned(),
                effect: AuthorizationEffect::Allow,
            }
        }

        fn bump_watermark(&mut self, value: u64) {
            self.watermark = value;
        }

        fn revoke(&mut self) {
            self.revoked = true;
        }

        fn set_now(&mut self, value: &str) {
            self.now = value.to_owned();
        }

        fn issue(
            &self,
            principal: &PrincipalRef,
            operation: AuthorizationOperation,
            resource: &AuthorizationResourceRef,
            granted_scope_set: &ScopeSet,
            audience: &AuthorizationAudience,
        ) -> Result<VerifiedAuthorization, AuthorizationError> {
            let decision = AuthorizationDecision::new(
                self.effect,
                principal.clone(),
                operation,
                resource.clone(),
                granted_scope_set.clone(),
                PermissionEpoch::new(self.epoch),
                memory_domain::AuthorizationDecisionRef::issued(id("decision-test")),
                PolicyRef::new("publication-policy")
                    .map_err(|_| AuthorizationError::AuthorityUnavailable)?,
                audience.clone(),
                Timestamp::new(self.now.clone())?,
                Timestamp::new(self.expires_at.clone())?,
                true,
            )?;

            Ok(VerifiedAuthorization::from_authority_decision(decision))
        }
    }

    impl AuthorizationAuthority for TestAuthority {
        fn authorize(
            &self,
            request: &AuthorizationRequest,
        ) -> Result<VerifiedAuthorization, AuthorizationError> {
            self.issue(
                &request.principal,
                request.operation,
                &request.resource,
                &request.requested_scope_set,
                &request.audience,
            )
        }

        fn commit_permission_decision(
            &self,
            _request: &AuthorizationRequest,
            target: &AuthorizationTarget,
        ) -> Result<VerifiedAuthorization, AuthorizationError> {
            self.issue(
                &target.expected_principal,
                target.operation,
                &target.resource,
                &target.required_scope_set,
                &target.audience,
            )
        }

        fn revalidate(
            &self,
            _capability: &memory_authorization::AuthorizationCapability,
            _target: &AuthorizationTarget,
        ) -> Result<(), AuthorizationError> {
            Ok(())
        }

        fn permission_epoch_high_watermark(
            &self,
            _principal: &PrincipalRef,
        ) -> Result<PermissionEpoch, AuthorizationError> {
            Ok(PermissionEpoch::new(self.watermark))
        }

        fn is_decision_revoked(
            &self,
            _decision_ref: &memory_domain::AuthorizationDecisionRef,
        ) -> Result<bool, AuthorizationError> {
            Ok(self.revoked)
        }

        fn current_time(&self) -> Result<Timestamp, AuthorizationError> {
            Timestamp::new(self.now.clone())
        }
    }

    fn replay_guard() -> CapabilityReplayGuard {
        CapabilityReplayGuard::new()
    }

    fn commit(
        store: &mut SqliteMemoryStorage,
        publication_id: &str,
        decision: &memory_authorization::CommitPermissionDecision,
        authority: &TestAuthority,
        replay_guard: &CapabilityReplayGuard,
    ) -> Result<CommitReceipt, StorageError> {
        let target = target();
        store.publish_prepared_authorized(
            publication_id,
            None,
            &[scope()],
            decision,
            &target,
            authority,
            replay_guard,
        )
    }

    fn commit_log_count(store: &SqliteMemoryStorage) -> i64 {
        store
            .connection
            .query_row("SELECT COUNT(*) FROM commit_log", [], |row| row.get(0))
            .expect("read commit log count")
    }

    fn assert_not_published(
        store: &SqliteMemoryStorage,
        publication_id: &str,
        version_id: &str,
        expected_log_count: i64,
    ) {
        assert_eq!(
            store.publication_state(publication_id, &[scope()]).unwrap(),
            Some(PublicationState::PreparedHidden)
        );
        assert!(store.read_current(&id("m1"), &[scope()]).unwrap().is_none());
        assert_eq!(commit_log_count(store), expected_log_count);

        let sequence: i64 = store
            .connection
            .query_row(
                "SELECT commit_sequence FROM versions WHERE version_id = ?1",
                params![version_id],
                |row| row.get(0),
            )
            .expect("read hidden version sequence");
        assert!(
            sequence < 0,
            "failed publication must retain negative sequence"
        );
    }

    fn assert_no_permission_binding(store: &SqliteMemoryStorage, publication_id: &str) {
        let exists: bool = store
            .connection
            .query_row(
                "SELECT EXISTS(
                    SELECT 1 FROM publication_permission_bindings
                    WHERE publication_id = ?1
                )",
                params![publication_id],
                |row| row.get(0),
            )
            .expect("check permission binding");
        assert!(!exists);
    }

    fn minted(authority: &TestAuthority) -> memory_authorization::CommitPermissionDecision {
        let request = request();
        let target = target();
        mint_commit_permission_decision(authority, &request, &target)
            .expect("mint commit permission decision")
    }

    #[test]
    fn authorized_publish_records_epoch_binding() {
        let mut store = SqliteMemoryStorage::in_memory().unwrap();
        prepare(&mut store, "authorized-publication", "authorized-version");

        let authority = TestAuthority::new(3, 3);
        let decision = minted(&authority);
        let receipt = commit(
            &mut store,
            "authorized-publication",
            &decision,
            &authority,
            &replay_guard(),
        )
        .expect("authorized publication succeeds");

        assert_eq!(receipt.commit_sequence, CommitSequence(1));
        assert_eq!(
            store
                .publication_state("authorized-publication", &[scope()])
                .unwrap(),
            Some(PublicationState::Published)
        );
        assert!(store
            .read_version(&id("m1"), &id("authorized-version"), &[scope()])
            .unwrap()
            .is_some());

        let binding: (i64, String) = store
            .connection
            .query_row(
                "SELECT i_permission_epoch, decision_ref
                 FROM publication_permission_bindings
                 WHERE publication_id = ?1",
                params!["authorized-publication"],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .expect("read permission binding");
        assert_eq!(
            binding,
            (authority.epoch as i64, "decision-test".to_owned())
        );
    }

    #[test]
    fn stale_cached_allow_is_rejected_after_revocation() {
        let mut store = SqliteMemoryStorage::in_memory().unwrap();
        prepare(&mut store, "stale-publication", "stale-version");

        let mut authority = TestAuthority::new(3, 3);
        let decision = minted(&authority);
        authority.bump_watermark(4);

        let result = commit(
            &mut store,
            "stale-publication",
            &decision,
            &authority,
            &replay_guard(),
        );
        assert_eq!(result, Err(StorageError::PermissionNotCurrent));
        assert_not_published(&store, "stale-publication", "stale-version", 0);
        assert_no_permission_binding(&store, "stale-publication");
    }

    #[test]
    fn caller_supplied_epoch_is_rejected() {
        let mut store = SqliteMemoryStorage::in_memory().unwrap();
        prepare(
            &mut store,
            "caller-epoch-publication",
            "caller-epoch-version",
        );

        let commit_authority = TestAuthority::new(3, 3);
        let high_rogue_authority = TestAuthority::new(5, 5);
        let high_decision = minted(&high_rogue_authority);
        let high_result = commit(
            &mut store,
            "caller-epoch-publication",
            &high_decision,
            &commit_authority,
            &replay_guard(),
        );
        assert_eq!(high_result, Err(StorageError::PermissionNotCurrent));
        assert_not_published(
            &store,
            "caller-epoch-publication",
            "caller-epoch-version",
            0,
        );
        assert_no_permission_binding(&store, "caller-epoch-publication");

        let low_rogue_authority = TestAuthority::new(1, 1);
        let low_decision = minted(&low_rogue_authority);
        let low_result = commit(
            &mut store,
            "caller-epoch-publication",
            &low_decision,
            &commit_authority,
            &replay_guard(),
        );
        assert_eq!(low_result, Err(StorageError::PermissionNotCurrent));
        assert_not_published(
            &store,
            "caller-epoch-publication",
            "caller-epoch-version",
            0,
        );
        assert_no_permission_binding(&store, "caller-epoch-publication");
    }

    #[test]
    fn expired_epoch_decision_is_rejected() {
        let mut store = SqliteMemoryStorage::in_memory().unwrap();
        prepare(&mut store, "expired-publication", "expired-version");

        let mut authority = TestAuthority::new(3, 3);
        let decision = minted(&authority);
        authority.set_now("2026-12-01T11:00:00Z");

        let result = commit(
            &mut store,
            "expired-publication",
            &decision,
            &authority,
            &replay_guard(),
        );
        assert_eq!(result, Err(StorageError::PermissionNotCurrent));
        assert_not_published(&store, "expired-publication", "expired-version", 0);
    }

    #[test]
    fn revocation_before_commit_fails_and_never_publishes() {
        let mut store = SqliteMemoryStorage::in_memory().unwrap();
        prepare(&mut store, "revoked-publication", "revoked-version");

        let mut revoked_authority = TestAuthority::new(3, 3);
        let revoked_decision = minted(&revoked_authority);
        revoked_authority.revoke();

        let failed = commit(
            &mut store,
            "revoked-publication",
            &revoked_decision,
            &revoked_authority,
            &replay_guard(),
        );
        assert_eq!(failed, Err(StorageError::PermissionNotCurrent));
        assert_eq!(
            store
                .publication_state("revoked-publication", &[scope()])
                .unwrap(),
            Some(PublicationState::PreparedHidden)
        );
        assert!(store.read_current(&id("m1"), &[scope()]).unwrap().is_none());
        assert_eq!(commit_log_count(&store), 0);

        let fresh_authority = TestAuthority::new(3, 3);
        let fresh_decision = minted(&fresh_authority);
        let receipt = commit(
            &mut store,
            "revoked-publication",
            &fresh_decision,
            &fresh_authority,
            &replay_guard(),
        )
        .expect("fresh authorization publishes successfully");

        assert_eq!(receipt.commit_sequence, CommitSequence(1));
        assert_eq!(
            store
                .publication_state("revoked-publication", &[scope()])
                .unwrap(),
            Some(PublicationState::Published)
        );
        assert!(store
            .read_version(&id("m1"), &id("revoked-version"), &[scope()])
            .unwrap()
            .is_some());
    }

    #[test]
    fn failed_commit_allocates_no_cursor() {
        let mut store = SqliteMemoryStorage::in_memory().unwrap();
        prepare(&mut store, "cursor-publication", "cursor-version");

        let mut stale_authority = TestAuthority::new(3, 3);
        let stale_decision = minted(&stale_authority);
        stale_authority.bump_watermark(4);

        let failed = commit(
            &mut store,
            "cursor-publication",
            &stale_decision,
            &stale_authority,
            &replay_guard(),
        );
        assert_eq!(failed, Err(StorageError::PermissionNotCurrent));

        let sequence: i64 = store
            .connection
            .query_row(
                "SELECT commit_sequence FROM versions WHERE version_id = ?1",
                params!["cursor-version"],
                |row| row.get(0),
            )
            .unwrap();
        assert!(sequence < 0);
        assert_eq!(commit_log_count(&store), 0);

        let fresh_authority = TestAuthority::new(3, 3);
        let fresh_decision = minted(&fresh_authority);
        let receipt = commit(
            &mut store,
            "cursor-publication",
            &fresh_decision,
            &fresh_authority,
            &replay_guard(),
        )
        .expect("fresh authorization should commit without a wasted cursor");

        assert_eq!(receipt.commit_sequence, CommitSequence(1));
    }
}
