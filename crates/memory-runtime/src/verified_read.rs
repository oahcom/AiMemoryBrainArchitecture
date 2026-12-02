use crate::{CanonicalCommitCursor, ForgetFenceCursor, PermissionEpoch};
use std::collections::BTreeSet;

/// A generation of verified derived indexes.
///
/// This is deliberately a separate type from canonical commit and forget
/// fence cursors. These values represent different authorities and must
/// never be compared interchangeably.
///
/// ```compile_fail
/// use memory_runtime::{ForgetFenceCursor, VerifiedIndexGeneration};
///
/// let generation = VerifiedIndexGeneration(7);
/// let fence = ForgetFenceCursor(7);
/// assert_eq!(generation, fence);
/// ```
///
/// ```compile_fail
/// use memory_runtime::{CanonicalCommitCursor, VerifiedIndexGeneration};
///
/// let generation = VerifiedIndexGeneration(7);
/// let commit = CanonicalCommitCursor(7);
/// assert_eq!(generation, commit);
/// ```
#[derive(Clone, Copy, Debug, Default, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct VerifiedIndexGeneration(pub u64);

/// A principal resolved by an authoritative identity resolver.
///
/// Both identifiers must contain non-whitespace characters.
#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct ResolvedPrincipal {
    pub principal_id: String,
    pub tenant_id: String,
}

impl ResolvedPrincipal {
    /// Constructs a resolved principal.
    ///
    /// Empty or whitespace-only identifiers are rejected.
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

/// The kind of a derived index partition.
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub enum IndexPartitionKind {
    Fts5,
    Vector,
}

/// A watermark carrying the complete verification state of one
/// derived-index partition.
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

/// A complete isolation identity for a verified read working set.
///
/// Every field participates in equality. Two working sets cannot be
/// considered identical when their principal, tenant, scopes, permission
/// epoch, forget fence, canonical cursor, or index generation differs.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct IsolationKey {
    pub principal: ResolvedPrincipal,
    pub scopes: BTreeSet<String>,
    pub permission_epoch: PermissionEpoch,
    pub fence_cursor: ForgetFenceCursor,
    pub commit_cursor: CanonicalCommitCursor,
    pub index_generation: VerifiedIndexGeneration,
}

impl IsolationKey {
    fn new(request: &VerifiedReadRequest) -> Self {
        Self {
            principal: request.principal.clone(),
            scopes: request.scopes.clone(),
            permission_epoch: request.permission_epoch,
            fence_cursor: request.fence_cursor,
            commit_cursor: request.commit_cursor,
            index_generation: request.index_generation,
        }
    }
}

/// The six dimensions requested by a verified read.
///
/// These are explicit expectations, not inferred from index watermarks.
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

/// Whether the authority source has supplied a complete, trustworthy
/// snapshot.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum AuthorityKnowledge {
    Known,
    Unknown,
}

/// The authoritative state against which a read request is verified.
///
/// Optional fields are intentional: missing authority information must
/// produce rejection rather than being interpreted as a default value.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerifiedReadAuthority {
    pub knowledge: AuthorityKnowledge,
    pub principal: Option<ResolvedPrincipal>,
    pub scopes: Option<BTreeSet<String>>,
    pub permission_epoch: Option<PermissionEpoch>,
    pub fence_cursor: Option<ForgetFenceCursor>,
    pub commit_cursor: Option<CanonicalCommitCursor>,
    pub index_generation: Option<VerifiedIndexGeneration>,
}

impl VerifiedReadAuthority {
    /// Creates a complete known authority snapshot.
    pub fn known(
        principal: ResolvedPrincipal,
        scopes: BTreeSet<String>,
        permission_epoch: PermissionEpoch,
        fence_cursor: ForgetFenceCursor,
        commit_cursor: CanonicalCommitCursor,
        index_generation: VerifiedIndexGeneration,
    ) -> Self {
        Self {
            knowledge: AuthorityKnowledge::Known,
            principal: Some(principal),
            scopes: Some(scopes),
            permission_epoch: Some(permission_epoch),
            fence_cursor: Some(fence_cursor),
            commit_cursor: Some(commit_cursor),
            index_generation: Some(index_generation),
        }
    }

    /// Creates an explicitly unknown authority snapshot.
    ///
    /// This state is always rejected by `VerifiedReadContext::verify`.
    pub fn unknown() -> Self {
        Self {
            knowledge: AuthorityKnowledge::Unknown,
            principal: None,
            scopes: None,
            permission_epoch: None,
            fence_cursor: None,
            commit_cursor: None,
            index_generation: None,
        }
    }
}

/// Errors produced by the verified-read admission gate.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum VerifiedReadError {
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
    IndexGap,
    PartitionPermissionEpochMismatch,
    PartitionFenceBehind,
    PartitionCommitBehind,
    PartitionGenerationMismatch,
    CrossPartitionInconsistency,
}

/// A read context admitted by all six authority dimensions and both
/// required derived-index partitions.
///
/// This type can only be constructed through successful verification.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerifiedReadContext {
    pub isolation_key: IsolationKey,
    pub fts5_watermark: DerivedIndexWatermark,
    pub vector_watermark: DerivedIndexWatermark,
}

impl VerifiedReadContext {
    /// Verifies the requested read against an authoritative snapshot and
    /// both required derived-index partitions.
    ///
    /// The gate fails closed when:
    ///
    /// - authority is unknown or incomplete;
    /// - principal or tenant differs;
    /// - requested scopes are not authorized;
    /// - any of the six requested dimensions differs from authority;
    /// - either partition is missing, duplicated, or has a gap;
    /// - a partition has a stale fence, commit cursor, epoch, or generation;
    /// - the two partitions disagree on their verification state.
    pub fn verify(
        request: &VerifiedReadRequest,
        authority: &VerifiedReadAuthority,
        watermarks: &[DerivedIndexWatermark],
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

        // Validate the request itself before admitting it.
        if request.principal.principal_id.trim().is_empty() {
            return Err(VerifiedReadError::InvalidPrincipal);
        }

        if request.principal.tenant_id.trim().is_empty() {
            return Err(VerifiedReadError::InvalidTenant);
        }

        if request.scopes.is_empty() {
            return Err(VerifiedReadError::EmptyScopes);
        }

        if request.scopes.iter().any(|scope| scope.trim().is_empty()) {
            return Err(VerifiedReadError::InvalidScope);
        }

        if authoritative_scopes
            .iter()
            .any(|scope| scope.trim().is_empty())
        {
            return Err(VerifiedReadError::InvalidScope);
        }

        // Dimension 1: Principal, including tenant identity.
        if &request.principal != authoritative_principal {
            return Err(VerifiedReadError::PrincipalMismatch);
        }

        // Dimension 2: requested scopes must be authorized.
        if !request.scopes.is_subset(authoritative_scopes) {
            return Err(VerifiedReadError::ScopeNotAuthorized);
        }

        // Dimension 3: permission epoch.
        if request.permission_epoch != authoritative_epoch {
            return Err(VerifiedReadError::PermissionEpochMismatch);
        }

        // Dimension 4: forget fence.
        if request.fence_cursor != authoritative_fence {
            return Err(VerifiedReadError::FenceCursorMismatch);
        }

        // Dimension 5: canonical commit cursor.
        if request.commit_cursor != authoritative_commit {
            return Err(VerifiedReadError::CommitCursorMismatch);
        }

        // Dimension 6: verified index generation.
        if request.index_generation != authoritative_generation {
            return Err(VerifiedReadError::IndexGenerationMismatch);
        }

        let mut fts5 = None;
        let mut vector = None;

        for watermark in watermarks {
            if watermark.partition_id.trim().is_empty() {
                return Err(VerifiedReadError::InvalidPartitionId);
            }

            match watermark.partition_kind {
                IndexPartitionKind::Fts5 => {
                    if fts5.is_some() {
                        return Err(VerifiedReadError::DuplicatePartition);
                    }
                    fts5 = Some(watermark);
                }
                IndexPartitionKind::Vector => {
                    if vector.is_some() {
                        return Err(VerifiedReadError::DuplicatePartition);
                    }
                    vector = Some(watermark);
                }
            }
        }

        let fts5 = fts5.ok_or(VerifiedReadError::MissingFts5Partition)?;
        let vector = vector.ok_or(VerifiedReadError::MissingVectorPartition)?;

        Self::verify_partition(fts5, request)?;
        Self::verify_partition(vector, request)?;

        // Both partitions must represent one coherent verification
        // generation and the same authority boundary.
        if fts5.permission_epoch != vector.permission_epoch
            || fts5.applied_fence_cursor != vector.applied_fence_cursor
            || fts5.applied_through != vector.applied_through
            || fts5.verified_generation != vector.verified_generation
        {
            return Err(VerifiedReadError::CrossPartitionInconsistency);
        }

        Ok(Self {
            isolation_key: IsolationKey::new(request),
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
}

/// Executes a read operation only after the verified-read gate succeeds.
///
/// The operation is never invoked when verification fails.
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
