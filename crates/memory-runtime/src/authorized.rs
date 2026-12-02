use std::collections::hash_map::DefaultHasher;
use std::hash::{Hash, Hasher};

use memory_authorization::{
    AuthorizationAuditRecord, AuthorizationDecision, AuthorizationEffect, AuthorizationError,
    AuthorizationOperation, EpochError, PermissionEpochRegistry, PolicyDomain, ReasonCode,
    Timestamp,
};
use memory_domain::{Memory, MemoryVersion, OpaqueId, ScopeRef};
use memory_store::{
    ChangePage, CommitReceipt, CommitSequence, MemoryStorage, MemoryStore, MemoryStoreError,
    RevisionWrite,
};

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum AuthorizedStoreError {
    Authorization(AuthorizationError),
    Epoch(EpochError),
    Storage(memory_store::StorageError),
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
    store: MemoryStore<S>,
}

impl<S: MemoryStorage> AuthorizedMemoryStore<S> {
    pub fn new(store: MemoryStore<S>) -> Self {
        Self { store }
    }

    pub fn into_store(self) -> MemoryStore<S> {
        self.store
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
                self.store
                    .create_memory(memory, scope)
                    .map_err(map_store_error)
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
                self.store
                    .write_revision(write, scope)
                    .map_err(map_store_error)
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
                self.store
                    .read_current(memory_id, scope)
                    .map_err(map_store_error)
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
                self.store
                    .read_memory(memory_id, scope)
                    .map_err(map_store_error)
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
                self.store
                    .read_revision(memory_id, version_id, scope)
                    .map_err(map_store_error)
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
                self.store
                    .list_changes(after, scope, limit)
                    .map_err(map_store_error)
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

fn map_store_error(error: MemoryStoreError) -> AuthorizedStoreError {
    match error {
        MemoryStoreError::InvalidDomain(error) => AuthorizedStoreError::InvalidDomain(error),
        MemoryStoreError::Storage(error) => AuthorizedStoreError::Storage(error),
        MemoryStoreError::MemoryIdentityMismatch => AuthorizedStoreError::ResourceMismatch,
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
