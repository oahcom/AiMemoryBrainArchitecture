use crate::{CandidateRecord, CanonicalCommitCursor, ForgetFenceCursor, PermissionEpoch};
use std::collections::BTreeSet;

/// A generation of verified derived indexes.
///
/// This is deliberately distinct from canonical commit and forget-fence cursors.
///
/// ```compile_fail
/// use memory_runtime::{ForgetFenceCursor, VerifiedIndexGeneration};
/// let generation = VerifiedIndexGeneration(7);
/// let fence = ForgetFenceCursor(7);
/// assert_eq!(generation, fence);
/// ```
///
/// ```compile_fail
/// use memory_runtime::{CanonicalCommitCursor, VerifiedIndexGeneration};
/// let generation = VerifiedIndexGeneration(7);
/// let commit = CanonicalCommitCursor(7);
/// assert_eq!(generation, commit);
/// ```
///
/// Callers cannot construct an authority directly:
///
/// ```compile_fail
/// use memory_runtime::{AuthorityKnowledge, VerifiedReadAuthority};
/// let _ = VerifiedReadAuthority {
///     knowledge: AuthorityKnowledge::Known,
///     principal: None,
///     scopes: None,
///     permission_epoch: None,
///     fence_cursor: None,
///     commit_cursor: None,
///     index_generation: None,
/// };
/// ```
#[derive(Clone, Copy, Debug, Default, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct VerifiedIndexGeneration(pub u64);

/// A principal resolved by an authoritative identity resolver.
#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct ResolvedPrincipal {
    pub principal_id: String,
    pub tenant_id: String,
}

impl ResolvedPrincipal {
    pub fn new(
        principal_id: impl Into<String>,
        tenant_id: impl Into<String>,
    ) -> Result<Self, VerifiedReadError> {
        let principal_id = principal_id.into();
        let tenant_id = tenant_id.into();

        if principal_id.trim().is_empty() {
            return Err(VerifiedReadError::InvalidPrincipal);
        }
        if tenant_id.trim().is_empty() {
            return Err(VerifiedReadError::InvalidTenant);
        }

        Ok(Self {
            principal_id,
            tenant_id,
        })
    }
}

/// The kind of a derived-index partition.
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub enum IndexPartitionKind {
    Fts5,
    Vector,
}

/// A watermark carrying the verification state of one index partition.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DerivedIndexWatermark {
    pub partition_id: String,
    pub partition_kind: IndexPartitionKind,
    pub applied_through: CanonicalCommitCursor,
    pub applied_fence_cursor: ForgetFenceCursor,
    pub permission_epoch: PermissionEpoch,
    pub verified_generation: VerifiedIndexGeneration,
    pub has_gap: bool,
}

/// Complete isolation identity for a verified read working set.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct IsolationKey {
    pub principal: ResolvedPrincipal,
    pub scopes: BTreeSet<String>,
    pub permission_epoch: PermissionEpoch,
    pub fence_cursor: ForgetFenceCursor,
    pub commit_cursor: CanonicalCommitCursor,
    pub index_generation: VerifiedIndexGeneration,
}

/// The six dimensions requested by a verified read.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerifiedReadRequest {
    pub principal: ResolvedPrincipal,
    pub scopes: BTreeSet<String>,
    pub permission_epoch: PermissionEpoch,
    pub fence_cursor: ForgetFenceCursor,
    pub commit_cursor: CanonicalCommitCursor,
    pub index_generation: VerifiedIndexGeneration,
}

impl VerifiedReadRequest {
    pub fn new(
        principal: ResolvedPrincipal,
        scopes: BTreeSet<String>,
        permission_epoch: PermissionEpoch,
        fence_cursor: ForgetFenceCursor,
        commit_cursor: CanonicalCommitCursor,
        index_generation: VerifiedIndexGeneration,
    ) -> Self {
        Self {
            principal,
            scopes,
            permission_epoch,
            fence_cursor,
            commit_cursor,
            index_generation,
        }
    }
}

/// Whether the authority provider returned a complete snapshot.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum AuthorityKnowledge {
    Known,
    Unknown,
}

/// Failure returned by an authority provider.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum AuthorityProviderError {
    Unknown,
    Unavailable,
    InvalidSnapshot,
}

/// A provider-issued snapshot.
///
/// A snapshot is not itself an admitted authority: it must pass
/// `VerifiedReadAuthority::from_provider`.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerifiedAuthorityStamp {
    pub knowledge: AuthorityKnowledge,
    pub principal: Option<ResolvedPrincipal>,
    pub scopes: Option<BTreeSet<String>>,
    pub permission_epoch: Option<PermissionEpoch>,
    pub fence_cursor: Option<ForgetFenceCursor>,
    pub commit_cursor: Option<CanonicalCommitCursor>,
    pub index_generation: Option<VerifiedIndexGeneration>,
}

/// Trusted authority source.
///
/// Implementations must resolve these values from the authoritative identity,
/// authorization, forget-fence and commit systems. They must not copy
/// untrusted request claims into a stamp without independently validating
/// them.
pub trait AuthorityProvider {
    fn issue_snapshot(
        &self,
        request: &VerifiedReadRequest,
    ) -> Result<VerifiedAuthorityStamp, AuthorityProviderError>;
}

/// An authority snapshot accepted by the verified-read gate.
///
/// All fields are private. The only constructor is `from_provider`.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerifiedReadAuthority {
    knowledge: AuthorityKnowledge,
    principal: Option<ResolvedPrincipal>,
    scopes: Option<BTreeSet<String>>,
    permission_epoch: Option<PermissionEpoch>,
    fence_cursor: Option<ForgetFenceCursor>,
    commit_cursor: Option<CanonicalCommitCursor>,
    index_generation: Option<VerifiedIndexGeneration>,
}

impl VerifiedReadAuthority {
    /// Obtains and validates a snapshot from a trusted provider.
    pub fn from_provider<P: AuthorityProvider + ?Sized>(
        provider: &P,
        request: &VerifiedReadRequest,
    ) -> Result<Self, VerifiedReadError> {
        let stamp = provider
            .issue_snapshot(request)
            .map_err(VerifiedReadError::AuthorityProvider)?;

        if stamp.knowledge == AuthorityKnowledge::Unknown {
            return Err(VerifiedReadError::UnknownAuthority);
        }

        let principal = stamp.principal.ok_or(VerifiedReadError::MissingPrincipal)?;
        let scopes = stamp.scopes.ok_or(VerifiedReadError::MissingScopes)?;
        let permission_epoch = stamp
            .permission_epoch
            .ok_or(VerifiedReadError::MissingPermissionEpoch)?;
        let fence_cursor = stamp
            .fence_cursor
            .ok_or(VerifiedReadError::MissingFenceCursor)?;
        let commit_cursor = stamp
            .commit_cursor
            .ok_or(VerifiedReadError::MissingCommitCursor)?;
        let index_generation = stamp
            .index_generation
            .ok_or(VerifiedReadError::MissingIndexGeneration)?;

        validate_principal(&principal)?;
        validate_scopes(&scopes)?;

        Ok(Self {
            knowledge: AuthorityKnowledge::Known,
            principal: Some(principal),
            scopes: Some(scopes),
            permission_epoch: Some(permission_epoch),
            fence_cursor: Some(fence_cursor),
            commit_cursor: Some(commit_cursor),
            index_generation: Some(index_generation),
        })
    }
}

/// Registry of trusted index partitions.
pub trait TrustedPartitionRegistry {
    fn kind_for(&self, partition_id: &str) -> Option<IndexPartitionKind>;
}

/// Errors produced by verified-read admission.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum VerifiedReadError {
    AuthorityProvider(AuthorityProviderError),
    UnknownAuthority,
    MissingPrincipal,
    MissingScopes,
    MissingPermissionEpoch,
    MissingFenceCursor,
    MissingCommitCursor,
    MissingIndexGeneration,
    InvalidPrincipal,
    InvalidTenant,
    InvalidScope,
    EmptyScopes,
    PrincipalMismatch,
    ScopeNotAuthorized,
    PermissionEpochMismatch,
    FenceCursorMismatch,
    CommitCursorMismatch,
    IndexGenerationMismatch,
    MissingFts5Partition,
    MissingVectorPartition,
    DuplicatePartition,
    InvalidPartitionId,
    SamePartitionId,
    MissingExpectedPartition,
    UnregisteredPartition,
    PartitionIdMismatch,
    PartitionKindMismatch,
    IndexGap,
    PartitionPermissionEpochMismatch,
    PartitionFenceBehind,
    PartitionCommitBehind,
    PartitionGenerationMismatch,
    CrossPartitionInconsistency,
    CandidateBeyondCommitCursor,
    CandidateScopeNotAuthorized,
    CandidatePermissionEpochMismatch,
    CandidateBeyondFenceCursor,
}

/// A read context admitted by all six authority dimensions and both partitions.
///
/// Its fields are private so external callers cannot construct a context
/// using a struct literal and bypass `verify`.
///
/// ```compile_fail
/// use memory_runtime::{
///     DerivedIndexWatermark, IsolationKey, VerifiedReadContext,
/// };
///
/// let _ = VerifiedReadContext {
///     isolation_key: todo!(),
///     fts5_watermark: todo!(),
///     vector_watermark: todo!(),
/// };
/// ```
///
/// Read-only access is available through the getters:
///
/// ```
/// use memory_runtime::VerifiedReadContext;
///
/// fn inspect(context: &VerifiedReadContext) {
///     let _key = context.isolation_key();
///     let _fts5 = context.fts5_watermark();
///     let _vector = context.vector_watermark();
/// }
/// ```
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerifiedReadContext {
    isolation_key: IsolationKey,
    fts5_watermark: DerivedIndexWatermark,
    vector_watermark: DerivedIndexWatermark,
}

impl VerifiedReadContext {
    /// Returns the admitted isolation key.
    pub fn isolation_key(&self) -> &IsolationKey {
        &self.isolation_key
    }

    /// Returns the admitted FTS5 watermark.
    pub fn fts5_watermark(&self) -> &DerivedIndexWatermark {
        &self.fts5_watermark
    }

    /// Returns the admitted vector-index watermark.
    pub fn vector_watermark(&self) -> &DerivedIndexWatermark {
        &self.vector_watermark
    }
}

fn validate_principal(principal: &ResolvedPrincipal) -> Result<(), VerifiedReadError> {
    if principal.principal_id.trim().is_empty() {
        return Err(VerifiedReadError::InvalidPrincipal);
    }
    if principal.tenant_id.trim().is_empty() {
        return Err(VerifiedReadError::InvalidTenant);
    }
    Ok(())
}

fn validate_scopes(scopes: &BTreeSet<String>) -> Result<(), VerifiedReadError> {
    if scopes.is_empty() {
        return Err(VerifiedReadError::EmptyScopes);
    }
    if scopes.iter().any(|scope| scope.trim().is_empty()) {
        return Err(VerifiedReadError::InvalidScope);
    }
    Ok(())
}

impl VerifiedReadContext {
    /// Verifies authority and the two index partitions.
    ///
    /// This compatibility entry point enforces distinct partition IDs and
    /// correct FTS5/Vector kinds. Use `verify_with_partitions` when the trusted
    /// partition registry and expected IDs are available.
    pub fn verify(
        request: &VerifiedReadRequest,
        authority: &VerifiedReadAuthority,
        watermarks: &[DerivedIndexWatermark],
    ) -> Result<Self, VerifiedReadError> {
        Self::verify_inner(request, authority, watermarks, None)
    }

    /// Verifies authority, expected partition IDs, and trusted registry kinds.
    pub fn verify_with_partitions(
        request: &VerifiedReadRequest,
        authority: &VerifiedReadAuthority,
        watermarks: &[DerivedIndexWatermark],
        expected_partitions: (&str, &str),
        registry: &dyn TrustedPartitionRegistry,
    ) -> Result<Self, VerifiedReadError> {
        let (expected_fts5, expected_vector) = expected_partitions;

        if expected_fts5.trim().is_empty() || expected_vector.trim().is_empty() {
            return Err(VerifiedReadError::InvalidPartitionId);
        }
        if expected_fts5 == expected_vector {
            return Err(VerifiedReadError::SamePartitionId);
        }

        match registry.kind_for(expected_fts5) {
            None => return Err(VerifiedReadError::UnregisteredPartition),
            Some(IndexPartitionKind::Fts5) => {}
            Some(IndexPartitionKind::Vector) => {
                return Err(VerifiedReadError::PartitionKindMismatch);
            }
        }

        match registry.kind_for(expected_vector) {
            None => return Err(VerifiedReadError::UnregisteredPartition),
            Some(IndexPartitionKind::Vector) => {}
            Some(IndexPartitionKind::Fts5) => {
                return Err(VerifiedReadError::PartitionKindMismatch);
            }
        }

        Self::verify_inner(
            request,
            authority,
            watermarks,
            Some((expected_fts5, expected_vector)),
        )
    }

    fn verify_inner(
        request: &VerifiedReadRequest,
        authority: &VerifiedReadAuthority,
        watermarks: &[DerivedIndexWatermark],
        expected: Option<(&str, &str)>,
    ) -> Result<Self, VerifiedReadError> {
        if authority.knowledge == AuthorityKnowledge::Unknown {
            return Err(VerifiedReadError::UnknownAuthority);
        }

        let authoritative_principal = authority
            .principal
            .as_ref()
            .ok_or(VerifiedReadError::MissingPrincipal)?;
        let authoritative_scopes = authority
            .scopes
            .as_ref()
            .ok_or(VerifiedReadError::MissingScopes)?;
        let authoritative_epoch = authority
            .permission_epoch
            .ok_or(VerifiedReadError::MissingPermissionEpoch)?;
        let authoritative_fence = authority
            .fence_cursor
            .ok_or(VerifiedReadError::MissingFenceCursor)?;
        let authoritative_commit = authority
            .commit_cursor
            .ok_or(VerifiedReadError::MissingCommitCursor)?;
        let authoritative_generation = authority
            .index_generation
            .ok_or(VerifiedReadError::MissingIndexGeneration)?;

        validate_principal(&request.principal)?;
        validate_scopes(&request.scopes)?;
        validate_scopes(authoritative_scopes)?;

        if &request.principal != authoritative_principal {
            return Err(VerifiedReadError::PrincipalMismatch);
        }
        if !request.scopes.is_subset(authoritative_scopes) {
            return Err(VerifiedReadError::ScopeNotAuthorized);
        }
        if request.permission_epoch != authoritative_epoch {
            return Err(VerifiedReadError::PermissionEpochMismatch);
        }
        if request.fence_cursor != authoritative_fence {
            return Err(VerifiedReadError::FenceCursorMismatch);
        }
        if request.commit_cursor != authoritative_commit {
            return Err(VerifiedReadError::CommitCursorMismatch);
        }
        if request.index_generation != authoritative_generation {
            return Err(VerifiedReadError::IndexGenerationMismatch);
        }

        let mut fts5: Option<&DerivedIndexWatermark> = None;
        let mut vector: Option<&DerivedIndexWatermark> = None;
        let mut ids = BTreeSet::new();

        for watermark in watermarks {
            if watermark.partition_id.trim().is_empty() {
                return Err(VerifiedReadError::InvalidPartitionId);
            }
            if !ids.insert(watermark.partition_id.as_str()) {
                return Err(VerifiedReadError::DuplicatePartition);
            }

            match watermark.partition_kind {
                IndexPartitionKind::Fts5 => {
                    if fts5.replace(watermark).is_some() {
                        return Err(VerifiedReadError::DuplicatePartition);
                    }
                }
                IndexPartitionKind::Vector => {
                    if vector.replace(watermark).is_some() {
                        return Err(VerifiedReadError::DuplicatePartition);
                    }
                }
            }
        }

        let fts5 = fts5.ok_or(VerifiedReadError::MissingFts5Partition)?;
        let vector = vector.ok_or(VerifiedReadError::MissingVectorPartition)?;

        if fts5.partition_id == vector.partition_id {
            return Err(VerifiedReadError::SamePartitionId);
        }

        if let Some((expected_fts5, expected_vector)) = expected {
            if fts5.partition_id != expected_fts5 || vector.partition_id != expected_vector {
                return Err(VerifiedReadError::PartitionIdMismatch);
            }
        }

        Self::verify_partition(fts5, request)?;
        Self::verify_partition(vector, request)?;

        if fts5.permission_epoch != vector.permission_epoch
            || fts5.applied_fence_cursor != vector.applied_fence_cursor
            || fts5.applied_through != vector.applied_through
            || fts5.verified_generation != vector.verified_generation
        {
            return Err(VerifiedReadError::CrossPartitionInconsistency);
        }

        Ok(Self {
            isolation_key: IsolationKey {
                principal: request.principal.clone(),
                scopes: request.scopes.clone(),
                permission_epoch: request.permission_epoch,
                fence_cursor: request.fence_cursor,
                commit_cursor: request.commit_cursor,
                index_generation: request.index_generation,
            },
            fts5_watermark: fts5.clone(),
            vector_watermark: vector.clone(),
        })
    }

    fn verify_partition(
        watermark: &DerivedIndexWatermark,
        request: &VerifiedReadRequest,
    ) -> Result<(), VerifiedReadError> {
        if watermark.has_gap {
            return Err(VerifiedReadError::IndexGap);
        }
        if watermark.permission_epoch != request.permission_epoch {
            return Err(VerifiedReadError::PartitionPermissionEpochMismatch);
        }
        if watermark.applied_fence_cursor.0 < request.fence_cursor.0 {
            return Err(VerifiedReadError::PartitionFenceBehind);
        }
        if watermark.applied_through.0 < request.commit_cursor.0 {
            return Err(VerifiedReadError::PartitionCommitBehind);
        }
        if watermark.verified_generation != request.index_generation {
            return Err(VerifiedReadError::PartitionGenerationMismatch);
        }
        Ok(())
    }

    /// Admits only candidates inside this exact request snapshot.
    ///
    /// Any out-of-bound candidate rejects the entire batch.
    pub fn admit_candidates(
        &self,
        candidates: &[CandidateRecord],
    ) -> Result<Vec<CandidateRecord>, VerifiedReadError> {
        let key = &self.isolation_key;
        let mut admitted = Vec::with_capacity(candidates.len());

        for candidate in candidates {
            if candidate.canonical_cursor.0 > key.commit_cursor.0 {
                return Err(VerifiedReadError::CandidateBeyondCommitCursor);
            }
            if !key.scopes.contains(&candidate.scope_id) {
                return Err(VerifiedReadError::CandidateScopeNotAuthorized);
            }
            if candidate.permission_epoch != key.permission_epoch {
                return Err(VerifiedReadError::CandidatePermissionEpochMismatch);
            }
            if candidate
                .forget_fence_cursor
                .is_some_and(|fence| fence.0 > key.fence_cursor.0)
            {
                return Err(VerifiedReadError::CandidateBeyondFenceCursor);
            }
            admitted.push(candidate.clone());
        }

        Ok(admitted)
    }
}

/// Executes an operation only after the verified-read gate succeeds.
pub fn verified_read_pipeline<T, F>(
    request: &VerifiedReadRequest,
    authority: &VerifiedReadAuthority,
    watermarks: &[DerivedIndexWatermark],
    operation: F,
) -> Result<T, VerifiedReadError>
where
    F: FnOnce(&VerifiedReadContext) -> Result<T, VerifiedReadError>,
{
    let context = VerifiedReadContext::verify(request, authority, watermarks)?;
    operation(&context)
}

/// Verifies the read and admits candidate records against the request snapshot.
pub fn verified_read_candidates(
    request: &VerifiedReadRequest,
    authority: &VerifiedReadAuthority,
    watermarks: &[DerivedIndexWatermark],
    expected_partitions: (&str, &str),
    registry: &dyn TrustedPartitionRegistry,
    candidates: &[CandidateRecord],
) -> Result<Vec<CandidateRecord>, VerifiedReadError> {
    let context = VerifiedReadContext::verify_with_partitions(
        request,
        authority,
        watermarks,
        expected_partitions,
        registry,
    )?;
    context.admit_candidates(candidates)
}
