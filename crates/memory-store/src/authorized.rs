use std::collections::hash_map::DefaultHasher;
use std::hash::{Hash, Hasher};

use memory_authorization::{
    AuthorizationAuditRecord, AuthorizationDecision, AuthorizationEffect, AuthorizationError,
    AuthorizationOperation, EpochError, PermissionEpochRegistry, PolicyDomain, ReasonCode,
    Timestamp,
};
use memory_domain::{Memory, MemoryVersion, OpaqueId, ScopeRef};
use memory_storage::{
    ChangePage, CommitReceipt, CommitRequest, CommitSequence, MemoryStorage, StorageError,
};

use crate::RevisionWrite;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum AuthorizedStoreError {
    Authorization(AuthorizationError),
    Epoch(EpochError),
    Storage(StorageError),
    ScopeMismatch,
    ResourceMismatch,
    InvalidAuditRecord,
    InvalidDomain(memory_domain::DomainError),
}

#[derive(Debug, Clone)]
pub struct AuthorizationContext<'a> {
    pub decision: &'a AuthorizationDecision,
    pub epoch_registry: &'a PermissionEpochRegistry,
    pub policy_domain: &'a PolicyDomain,
    pub now: &'a Timestamp,
    /// Must be populated from the authoritative decision-revocation source.
    pub decision_revoked: bool,
}

#[derive(Debug)]
pub struct AuthorizedOutcome<T> {
    pub result: Result<T, AuthorizedStoreError>,
    pub audit: AuthorizationAuditRecord,
}

pub struct AuthorizedMemoryStore<S: MemoryStorage> {
    storage: S,
}

impl<S: MemoryStorage> AuthorizedMemoryStore<S> {
    pub fn new(storage: S) -> Self {
        Self { storage }
    }

    pub fn into_storage(self) -> S {
        self.storage
    }

    pub fn create_memory(
        &mut self,
        memory: Memory,
        scope: &[ScopeRef],
        context: &AuthorizationContext<'_>,
    ) -> AuthorizedOutcome<()> {
        let resource_id = memory.memory_id.as_str().to_owned();
        let memory_scopes_granted = !memory.scope_refs.is_empty()
            && context
                .decision
                .granted_scope_set
                .contains_all(&memory.scope_refs);
        Self::run(
            context,
            AuthorizationOperation::MemoryCreate,
            &resource_id,
            scope,
            || {
                if !memory_scopes_granted {
                    return Err(AuthorizedStoreError::ScopeMismatch);
                }
                memory
                    .validate()
                    .map_err(AuthorizedStoreError::InvalidDomain)?;
                self.storage
                    .create_memory(memory, scope)
                    .map_err(AuthorizedStoreError::Storage)
            },
        )
    }

    pub fn write_revision(
        &mut self,
        write: RevisionWrite,
        scope: &[ScopeRef],
        context: &AuthorizationContext<'_>,
    ) -> AuthorizedOutcome<CommitReceipt> {
        let resource_id = write.memory_id.as_str().to_owned();
        Self::run(
            context,
            AuthorizationOperation::MemoryWriteVersion,
            &resource_id,
            scope,
            || {
                write
                    .revision
                    .validate()
                    .map_err(AuthorizedStoreError::InvalidDomain)?;
                if write.revision.memory_id != write.memory_id {
                    return Err(AuthorizedStoreError::ResourceMismatch);
                }
                self.storage
                    .commit_version(
                        CommitRequest {
                            memory_id: write.memory_id,
                            expected_current_version: write.expected_current_version,
                            new_version: write.revision,
                            idempotency_key: write.idempotency_key,
                            request_digest: write.request_digest,
                        },
                        scope,
                    )
                    .map_err(AuthorizedStoreError::Storage)
            },
        )
    }

    pub fn read_current(
        &self,
        memory_id: &OpaqueId,
        scope: &[ScopeRef],
        context: &AuthorizationContext<'_>,
    ) -> AuthorizedOutcome<Option<MemoryVersion>> {
        Self::run(
            context,
            AuthorizationOperation::MemoryReadVersion,
            memory_id.as_str(),
            scope,
            || {
                self.storage
                    .read_current(memory_id, scope)
                    .map_err(AuthorizedStoreError::Storage)
            },
        )
    }

    pub fn read_memory(
        &self,
        memory_id: &OpaqueId,
        scope: &[ScopeRef],
        context: &AuthorizationContext<'_>,
    ) -> AuthorizedOutcome<Option<Memory>> {
        Self::run(
            context,
            AuthorizationOperation::MemoryReadAggregate,
            memory_id.as_str(),
            scope,
            || {
                self.storage
                    .read_memory(memory_id, scope)
                    .map_err(AuthorizedStoreError::Storage)
            },
        )
    }

    pub fn read_revision(
        &self,
        memory_id: &OpaqueId,
        version_id: &OpaqueId,
        scope: &[ScopeRef],
        context: &AuthorizationContext<'_>,
    ) -> AuthorizedOutcome<Option<MemoryVersion>> {
        Self::run(
            context,
            AuthorizationOperation::MemoryReadVersion,
            memory_id.as_str(),
            scope,
            || {
                self.storage
                    .read_version(memory_id, version_id, scope)
                    .map_err(AuthorizedStoreError::Storage)
            },
        )
    }

    pub fn list_changes(
        &self,
        after: Option<CommitSequence>,
        scope: &[ScopeRef],
        limit: usize,
        resource_id: &str,
        context: &AuthorizationContext<'_>,
    ) -> AuthorizedOutcome<ChangePage> {
        Self::run(
            context,
            AuthorizationOperation::MemoryListChanges,
            resource_id,
            scope,
            || {
                self.storage
                    .list_changes(after, scope, limit)
                    .map_err(AuthorizedStoreError::Storage)
            },
        )
    }

    fn run<T>(
        context: &AuthorizationContext<'_>,
        operation: AuthorizationOperation,
        resource_id: &str,
        scope: &[ScopeRef],
        action: impl FnOnce() -> Result<T, AuthorizedStoreError>,
    ) -> AuthorizedOutcome<T> {
        let decision = context.decision;
        let precheck_error = Self::check(context, operation, resource_id, scope);
        let result = match precheck_error {
            Some(error) => Err(error),
            None => action(),
        };
        let allowed = result.is_ok();
        let reason_code = match &result {
            Ok(_) => ReasonCode::Authorized,
            Err(AuthorizedStoreError::Authorization(error)) => ReasonCode::from(error),
            Err(AuthorizedStoreError::Epoch(_)) => ReasonCode::PermissionEpochStale,
            Err(AuthorizedStoreError::ScopeMismatch) => ReasonCode::ScopeMismatch,
            Err(AuthorizedStoreError::ResourceMismatch) => ReasonCode::ScopeMismatch,
            Err(_) => ReasonCode::AuthorizationIndeterminate,
        };
        let data = decision.decision_ref.data();
        let decision_id = data
            .map(|value| value.decision_id.clone())
            .unwrap_or_else(|| OpaqueId::new("missing-decision").unwrap());
        let issuer_id = OpaqueId::new(
            data.map(|value| value.issuer.as_str())
                .unwrap_or("unknown-issuer"),
        )
        .unwrap();
        let audit = AuthorizationAuditRecord::new(
            decision_id,
            OpaqueId::new(decision.policy_ref.as_str()).unwrap(),
            decision.permission_epoch,
            OpaqueId::new(decision.principal.as_str()).unwrap(),
            issuer_id,
            operation,
            "memory",
            scope_fingerprint(scope),
            allowed,
            reason_code,
        )
        .expect("scope fingerprint is non-empty hexadecimal");
        AuthorizedOutcome { result, audit }
    }

    fn check(
        context: &AuthorizationContext<'_>,
        operation: AuthorizationOperation,
        resource_id: &str,
        scope: &[ScopeRef],
    ) -> Option<AuthorizedStoreError> {
        let decision = context.decision;
        if decision.effect != AuthorizationEffect::Allow
            || !decision.authenticated
            || decision.decision_ref.data().is_none()
        {
            return Some(AuthorizedStoreError::Authorization(
                AuthorizationError::Denied,
            ));
        }
        if context.decision_revoked {
            return Some(AuthorizedStoreError::Authorization(
                AuthorizationError::DecisionRevoked,
            ));
        }
        if decision.operation != operation {
            return Some(AuthorizedStoreError::Authorization(
                AuthorizationError::OperationMismatch,
            ));
        }
        if decision.resource.as_str() != resource_id {
            return Some(AuthorizedStoreError::ResourceMismatch);
        }
        if scope.is_empty() || !decision.granted_scope_set.contains_all(scope) {
            return Some(AuthorizedStoreError::ScopeMismatch);
        }
        if decision.issued_at > *context.now || decision.expires_at <= *context.now {
            return Some(AuthorizedStoreError::Authorization(
                AuthorizationError::DecisionExpired,
            ));
        }
        match context
            .epoch_registry
            .authorize_at_current_epoch(context.policy_domain, decision.permission_epoch)
        {
            Ok(_) => None,
            Err(error) => Some(AuthorizedStoreError::Epoch(error)),
        }
    }
}

fn scope_fingerprint(scope: &[ScopeRef]) -> String {
    let mut hasher = DefaultHasher::new();
    for item in scope {
        item.scope_id.as_str().hash(&mut hasher);
        format!("{:?}", item.scope_kind).hash(&mut hasher);
        item.namespace_key.hash(&mut hasher);
    }
    format!("{:016x}", hasher.finish())
}
