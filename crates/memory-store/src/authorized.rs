use std::collections::hash_map::DefaultHasher;
use std::hash::{Hash, Hasher};

use memory_authorization::{
    AuthorizationAuditRecord, AuthorizationAuthority, AuthorizationCapability, AuthorizationEffect,
    AuthorizationError, AuthorizationOperation, AuthorizationRequest, AuthorizationTarget,
    EpochError, PermissionEpochRegistry, PolicyDomain, ReasonCode, VerifiedAuthorization,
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

/// An opaque authorization context minted by `AuthorizedMemoryStore::authorize`.
///
/// ```compile_fail
/// use memory_store::AuthorizationContext;
/// fn forge() { let _ = AuthorizationContext { capability: todo!(),
///     authority: todo!(), epoch_registry: todo!(), policy_domain: todo!(),
///     audience: todo!(), target: todo!() }; }
/// ```
#[derive(Clone)]
pub struct AuthorizationContext<'a> {
    capability: AuthorizationCapability,
    authority: &'a dyn AuthorizationAuthority,
    epoch_registry: &'a PermissionEpochRegistry,
    policy_domain: &'a PolicyDomain,
    audience: memory_authorization::AuthorizationAudience,
    target: AuthorizationTarget,
}

#[derive(Debug)]
pub struct AuthorizedOutcome<T> {
    pub result: Result<T, AuthorizedStoreError>,
    pub audit: AuthorizationAuditRecord,
}

pub struct AuthorizedMemoryStore<'a, S: MemoryStorage> {
    storage: S,
    authority: &'a dyn AuthorizationAuthority,
    epoch_registry: &'a PermissionEpochRegistry,
    policy_domain: &'a PolicyDomain,
    audience: memory_authorization::AuthorizationAudience,
}

impl<'a, S: MemoryStorage> AuthorizedMemoryStore<'a, S> {
    pub fn new(
        storage: S,
        authority: &'a dyn AuthorizationAuthority,
        epoch_registry: &'a PermissionEpochRegistry,
        policy_domain: &'a PolicyDomain,
        audience: memory_authorization::AuthorizationAudience,
    ) -> Self {
        Self {
            storage,
            authority,
            epoch_registry,
            policy_domain,
            audience,
        }
    }

    pub fn into_storage(self) -> S {
        self.storage
    }

    pub fn authorize(
        &self,
        request: &AuthorizationRequest,
        target: AuthorizationTarget,
    ) -> Result<AuthorizationContext<'a>, AuthorizedStoreError> {
        if request.audience != self.audience
            || target.audience != self.audience
            || request.principal != target.expected_principal
            || request.operation != target.operation
            || request.resource != target.resource
            || request.requested_scope_set != target.required_scope_set
        {
            return Err(AuthorizedStoreError::Authorization(
                AuthorizationError::AudienceMismatch,
            ));
        }
        let verified = self
            .authority
            .authorize(request)
            .map_err(AuthorizedStoreError::Authorization)?;
        Self::build_context(
            verified,
            self.authority,
            self.epoch_registry,
            self.policy_domain,
            self.audience.clone(),
            target,
        )
    }

    fn build_context(
        verified: VerifiedAuthorization,
        authority: &'a dyn AuthorizationAuthority,
        registry: &'a PermissionEpochRegistry,
        domain: &'a PolicyDomain,
        audience: memory_authorization::AuthorizationAudience,
        target: AuthorizationTarget,
    ) -> Result<AuthorizationContext<'a>, AuthorizedStoreError> {
        let context = AuthorizationContext {
            capability: verified.into_capability(),
            authority,
            epoch_registry: registry,
            policy_domain: domain,
            audience,
            target,
        };
        Self::validate_context(&context)?;
        Ok(context)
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
                .capability
                .granted_scope_set()
                .contains_all(&memory.scope_refs);
        self.run(
            context,
            AuthorizationOperation::MemoryCreate,
            &resource_id,
            scope,
            |storage| {
                if !memory_scopes_granted {
                    return Err(AuthorizedStoreError::ScopeMismatch);
                }
                memory
                    .validate()
                    .map_err(AuthorizedStoreError::InvalidDomain)?;
                storage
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
        self.run(
            context,
            AuthorizationOperation::MemoryWriteVersion,
            &resource_id,
            scope,
            |storage| {
                write
                    .revision
                    .validate()
                    .map_err(AuthorizedStoreError::InvalidDomain)?;
                if write.revision.memory_id != write.memory_id {
                    return Err(AuthorizedStoreError::ResourceMismatch);
                }
                storage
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
        &mut self,
        memory_id: &OpaqueId,
        scope: &[ScopeRef],
        context: &AuthorizationContext<'_>,
    ) -> AuthorizedOutcome<Option<MemoryVersion>> {
        self.run(
            context,
            AuthorizationOperation::MemoryReadVersion,
            memory_id.as_str(),
            scope,
            |storage| {
                storage
                    .read_current(memory_id, scope)
                    .map_err(AuthorizedStoreError::Storage)
            },
        )
    }

    pub fn read_memory(
        &mut self,
        memory_id: &OpaqueId,
        scope: &[ScopeRef],
        context: &AuthorizationContext<'_>,
    ) -> AuthorizedOutcome<Option<Memory>> {
        self.run(
            context,
            AuthorizationOperation::MemoryReadAggregate,
            memory_id.as_str(),
            scope,
            |storage| {
                storage
                    .read_memory(memory_id, scope)
                    .map_err(AuthorizedStoreError::Storage)
            },
        )
    }

    pub fn read_revision(
        &mut self,
        memory_id: &OpaqueId,
        version_id: &OpaqueId,
        scope: &[ScopeRef],
        context: &AuthorizationContext<'_>,
    ) -> AuthorizedOutcome<Option<MemoryVersion>> {
        self.run(
            context,
            AuthorizationOperation::MemoryReadVersion,
            memory_id.as_str(),
            scope,
            |storage| {
                storage
                    .read_version(memory_id, version_id, scope)
                    .map_err(AuthorizedStoreError::Storage)
            },
        )
    }

    pub fn list_changes(
        &mut self,
        after: Option<CommitSequence>,
        scope: &[ScopeRef],
        limit: usize,
        resource_id: &str,
        context: &AuthorizationContext<'_>,
    ) -> AuthorizedOutcome<ChangePage> {
        self.run(
            context,
            AuthorizationOperation::MemoryListChanges,
            resource_id,
            scope,
            |storage| {
                storage
                    .list_changes(after, scope, limit)
                    .map_err(AuthorizedStoreError::Storage)
            },
        )
    }

    fn run<T>(
        &mut self,
        context: &AuthorizationContext<'_>,
        operation: AuthorizationOperation,
        resource_id: &str,
        scope: &[ScopeRef],
        action: impl FnOnce(&mut S) -> Result<T, AuthorizedStoreError>,
    ) -> AuthorizedOutcome<T> {
        let decision = &context.capability;
        let precheck_error = self.check(context, operation, resource_id, scope);
        let result = match precheck_error {
            Some(error) => Err(error),
            None => action(&mut self.storage),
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
        let data = decision.decision_ref().data();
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
            OpaqueId::new(decision.policy_ref().as_str()).unwrap(),
            decision.permission_epoch(),
            OpaqueId::new(decision.principal().as_str()).unwrap(),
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

    fn validate_context(context: &AuthorizationContext<'_>) -> Result<(), AuthorizedStoreError> {
        let cap = &context.capability;
        if cap.effect() != AuthorizationEffect::Allow
            || !cap.principal_is_authenticated()
            || cap.decision_ref().data().is_none()
        {
            return Err(AuthorizedStoreError::Authorization(
                AuthorizationError::Denied,
            ));
        }
        if cap.audience() != &context.audience || context.target.audience != context.audience {
            return Err(AuthorizedStoreError::Authorization(
                AuthorizationError::AudienceMismatch,
            ));
        }
        let issuer = cap
            .decision_ref()
            .data()
            .ok_or(AuthorizedStoreError::Authorization(
                AuthorizationError::MissingDecision,
            ))?;
        if issuer.issuer != context.policy_domain.issuer {
            return Err(AuthorizedStoreError::Authorization(
                AuthorizationError::AuthorityUnavailable,
            ));
        }
        if cap.principal() != &context.target.expected_principal
            || cap.operation() != context.target.operation
            || cap.resource() != &context.target.resource
            || !context
                .target
                .required_scope_set
                .is_subset_of(cap.granted_scope_set())
        {
            return Err(AuthorizedStoreError::Authorization(
                AuthorizationError::Denied,
            ));
        }
        let now = context
            .authority
            .current_time()
            .map_err(AuthorizedStoreError::Authorization)?;
        if cap.issued_at() > &now || cap.expires_at() <= &now {
            return Err(AuthorizedStoreError::Authorization(
                AuthorizationError::DecisionExpired,
            ));
        }
        let (authority_epoch, _) = context
            .authority
            .permission_epoch_high_watermark(context.policy_domain)
            .map_err(AuthorizedStoreError::Authorization)?;
        let registry_epoch = context
            .epoch_registry
            .authorize_at_current_epoch(context.policy_domain, cap.permission_epoch())
            .map_err(AuthorizedStoreError::Epoch)?;
        if authority_epoch != registry_epoch {
            return Err(AuthorizedStoreError::Authorization(
                AuthorizationError::AuthorityUnavailable,
            ));
        }
        if context
            .authority
            .is_decision_revoked(cap.decision_ref())
            .map_err(AuthorizedStoreError::Authorization)?
        {
            return Err(AuthorizedStoreError::Authorization(
                AuthorizationError::DecisionRevoked,
            ));
        }
        context
            .authority
            .revalidate(cap, &context.target)
            .map_err(AuthorizedStoreError::Authorization)
    }

    fn check(
        &self,
        context: &AuthorizationContext<'_>,
        operation: AuthorizationOperation,
        resource_id: &str,
        scope: &[ScopeRef],
    ) -> Option<AuthorizedStoreError> {
        if !std::ptr::eq(context.authority, self.authority)
            || !std::ptr::eq(context.epoch_registry, self.epoch_registry)
            || !std::ptr::eq(context.policy_domain, self.policy_domain)
            || context.audience != self.audience
        {
            return Some(AuthorizedStoreError::Authorization(
                AuthorizationError::Denied,
            ));
        }
        if context.target.operation != operation || context.target.resource.as_str() != resource_id
        {
            return Some(AuthorizedStoreError::Authorization(
                AuthorizationError::OperationMismatch,
            ));
        }
        if scope.is_empty() || !context.capability.granted_scope_set().contains_all(scope) {
            return Some(AuthorizedStoreError::ScopeMismatch);
        }
        Self::validate_context(context).err()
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
