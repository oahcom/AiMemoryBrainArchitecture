use crate::{
    CandidateRecord, CanonicalCommitCursor, ForgetFenceCursor, GapState, IndexWatermark,
    PermissionEpoch,
};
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
///
/// All fields are private; production construction is restricted to
/// `convert_index_watermark_single_audited`.
///
/// ```compile_fail
/// use memory_runtime::{
///     CanonicalCommitCursor, DerivedIndexWatermark, ForgetFenceCursor,
///     GapState, IndexPartitionKind, PermissionEpoch, VerifiedIndexGeneration,
/// };
/// let _ = DerivedIndexWatermark {
///     partition_id: "p".to_owned(), partition_kind: IndexPartitionKind::Fts5,
///     applied_through: CanonicalCommitCursor(10), applied_fence_cursor: ForgetFenceCursor(7),
///     permission_epoch: PermissionEpoch::new(1), verified_generation: VerifiedIndexGeneration(3),
///     gap_state: GapState::KnownNoGap,
/// };
/// ```
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DerivedIndexWatermark {
    partition_id: String,
    partition_kind: IndexPartitionKind,
    applied_through: CanonicalCommitCursor,
    applied_fence_cursor: ForgetFenceCursor,
    permission_epoch: PermissionEpoch,
    verified_generation: VerifiedIndexGeneration,
    gap_state: GapState,
}

impl DerivedIndexWatermark {
    pub fn partition_id(&self) -> &str {
        &self.partition_id
    }

    pub fn partition_kind(&self) -> IndexPartitionKind {
        self.partition_kind
    }

    pub fn applied_through(&self) -> CanonicalCommitCursor {
        self.applied_through
    }

    pub fn applied_fence_cursor(&self) -> ForgetFenceCursor {
        self.applied_fence_cursor
    }

    pub fn permission_epoch(&self) -> PermissionEpoch {
        self.permission_epoch
    }

    pub fn verified_generation(&self) -> VerifiedIndexGeneration {
        self.verified_generation
    }

    pub fn gap_state(&self) -> GapState {
        self.gap_state
    }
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

/// A provider-issued snapshot with private fields.
///
/// Downstream code cannot forge an authoritative snapshot by constructing this
/// value. A snapshot must still pass `VerifiedReadAuthority::from_provider`.
///
/// ```compile_fail
/// use memory_runtime::{
///     AuthorityKnowledge, CanonicalCommitCursor, ForgetFenceCursor,
///     PermissionEpoch, ResolvedPrincipal, VerifiedAuthorityStamp,
///     VerifiedIndexGeneration,
/// };
/// use std::collections::BTreeSet;
///
/// let _stamp = VerifiedAuthorityStamp {
///     knowledge: AuthorityKnowledge::Known,
///     principal: Some(ResolvedPrincipal {
///         principal_id: "alice".into(),
///         tenant_id: "tenant-a".into(),
///     }),
///     scopes: Some(BTreeSet::from(["memory:read".to_owned()])),
///     permission_epoch: Some(PermissionEpoch::new(1)),
///     fence_cursor: Some(ForgetFenceCursor(1)),
///     commit_cursor: Some(CanonicalCommitCursor(1)),
///     index_generation: Some(VerifiedIndexGeneration(1)),
/// };
/// ```
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerifiedAuthorityStamp {
    knowledge: AuthorityKnowledge,
    principal: Option<ResolvedPrincipal>,
    scopes: Option<BTreeSet<String>>,
    permission_epoch: Option<PermissionEpoch>,
    fence_cursor: Option<ForgetFenceCursor>,
    commit_cursor: Option<CanonicalCommitCursor>,
    index_generation: Option<VerifiedIndexGeneration>,
}

mod private {
    pub trait Sealed {}
}

/// Trusted authority source.
///
/// This trait is sealed so downstream crates cannot implement an authority
/// issuer. Implementations must resolve values from authoritative identity,
/// authorization, forget-fence and commit systems.
///
/// ```compile_fail
/// use memory_runtime::{
///     AuthorityProvider, AuthorityProviderError, VerifiedAuthorityStamp,
///     VerifiedReadRequest,
/// };
///
/// struct ForgedProvider;
///
/// impl AuthorityProvider for ForgedProvider {
///     fn issue_snapshot(
///         &self,
///         _request: &VerifiedReadRequest,
///     ) -> Result<VerifiedAuthorityStamp, AuthorityProviderError> {
///         unreachable!()
///     }
/// }
/// ```
#[allow(private_bounds)]
pub trait AuthorityProvider: private::Sealed {
    fn issue_snapshot(
        &self,
        request: &VerifiedReadRequest,
    ) -> Result<VerifiedAuthorityStamp, AuthorityProviderError>;
}

/// An authority snapshot accepted by the verified-read gate.
///
/// All fields are private. The only constructor is `from_provider`.
///
/// ```compile_fail
/// use memory_runtime::{AuthorityKnowledge, VerifiedReadAuthority};
///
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
    /// Constructs authority bound to three independently issued evidence values.
    ///
    /// This constructor intentionally leaves index generation unknown.
    /// Evidence verification is not derived-index verification.
    pub(super) fn from_bound_evidence(
        principal: ResolvedPrincipal,
        scopes: BTreeSet<String>,
        permission_epoch: PermissionEpoch,
        fence_cursor: ForgetFenceCursor,
        commit_cursor: CanonicalCommitCursor,
    ) -> Self {
        Self {
            knowledge: AuthorityKnowledge::Known,
            principal: Some(principal),
            scopes: Some(scopes),
            permission_epoch: Some(permission_epoch),
            fence_cursor: Some(fence_cursor),
            commit_cursor: Some(commit_cursor),
            index_generation: None,
        }
    }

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
    IndexGapUnknown,
    PartitionPermissionEpochMismatch,
    PartitionFenceBehind,
    PartitionCommitBehind,
    PartitionGenerationMismatch,
    CrossPartitionInconsistency,
    CandidateBeyondCommitCursor,
    CandidateScopeNotAuthorized,
    CandidatePermissionEpochMismatch,
    CandidateBeyondFenceCursor,
    CandidateFenceBehind,
    CandidateMissingFenceCursor,
}

/// Errors produced by the single audited watermark conversion.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum WatermarkConvertError {
    EmptyPartitionId,
    UnregisteredPartition,
    MissingPermissionEpoch,
    MissingFenceCursor,
    UnverifiedGeneration,
    MissingVerifiedCommitCursor,
    WatermarkAheadOfVerifiedCommit,
}

/// Converts a persisted runtime watermark into a verified derived watermark.
///
/// The persisted watermark contributes only its partition ID, applied
/// canonical cursor, and gap state. Verification metadata is obtained
/// exclusively from the privately constructed authority and trusted registry.
///
/// The persisted cursor may legitimately lag the authority commit cursor.
/// Such lag is preserved rather than overwritten.
///
/// This function performs no I/O and does not mutate any input.
pub(crate) fn convert_index_watermark_single_audited(
    persisted: &IndexWatermark,
    authority: &VerifiedReadAuthority,
    registry: &dyn TrustedPartitionRegistry,
) -> Result<DerivedIndexWatermark, WatermarkConvertError> {
    if persisted.partition_id.trim().is_empty() {
        return Err(WatermarkConvertError::EmptyPartitionId);
    }

    let partition_kind = registry
        .kind_for(&persisted.partition_id)
        .ok_or(WatermarkConvertError::UnregisteredPartition)?;

    let permission_epoch = authority
        .permission_epoch
        .ok_or(WatermarkConvertError::MissingPermissionEpoch)?;

    let applied_fence_cursor = authority
        .fence_cursor
        .ok_or(WatermarkConvertError::MissingFenceCursor)?;

    let verified_generation = authority
        .index_generation
        .ok_or(WatermarkConvertError::UnverifiedGeneration)?;

    let verified_commit_cursor = authority
        .commit_cursor
        .ok_or(WatermarkConvertError::MissingVerifiedCommitCursor)?;

    if persisted.applied_through > verified_commit_cursor {
        return Err(WatermarkConvertError::WatermarkAheadOfVerifiedCommit);
    }

    Ok(DerivedIndexWatermark {
        partition_id: persisted.partition_id.clone(),
        partition_kind,
        applied_through: persisted.applied_through,
        applied_fence_cursor,
        permission_epoch,
        verified_generation,
        gap_state: persisted.gap_state,
    })
}

/// Converts a batch of persisted watermarks through the single audited path.
pub fn convert_persisted_watermarks(
    persisted: &[IndexWatermark],
    authority: &VerifiedReadAuthority,
    registry: &dyn TrustedPartitionRegistry,
) -> Result<Vec<DerivedIndexWatermark>, WatermarkConvertError> {
    persisted
        .iter()
        .map(|watermark| convert_index_watermark_single_audited(watermark, authority, registry))
        .collect()
}

/// A read context admitted by all six authority dimensions and both partitions.
///
/// Its fields are private so external callers cannot construct a context using
/// a struct literal and bypass verification.
///
/// ```compile_fail
/// use memory_runtime::VerifiedReadContext;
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
    pub fn isolation_key(&self) -> &IsolationKey {
        &self.isolation_key
    }

    pub fn fts5_watermark(&self) -> &DerivedIndexWatermark {
        &self.fts5_watermark
    }

    pub fn vector_watermark(&self) -> &DerivedIndexWatermark {
        &self.vector_watermark
    }

    /// Verifies authority, expected partition IDs, and trusted registry kinds.
    ///
    /// This is the only public context-verification entry point. Both partition
    /// IDs must be explicitly expected and independently registered.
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
        match watermark.gap_state {
            GapState::KnownNoGap => {}
            GapState::KnownGap => {
                return Err(VerifiedReadError::IndexGap);
            }
            GapState::Unknown => {
                return Err(VerifiedReadError::IndexGapUnknown);
            }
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
    /// A candidate without a forget-fence cursor is rejected. Any invalid
    /// candidate rejects the entire batch.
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

            let candidate_fence = candidate
                .forget_fence_cursor
                .ok_or(VerifiedReadError::CandidateMissingFenceCursor)?;
            if candidate_fence.0 < key.fence_cursor.0 {
                return Err(VerifiedReadError::CandidateFenceBehind);
            }
            if candidate_fence.0 > key.fence_cursor.0 {
                return Err(VerifiedReadError::CandidateBeyondFenceCursor);
            }

            admitted.push(candidate.clone());
        }

        Ok(admitted)
    }
}

/// Executes an operation only after the complete verified-read gate succeeds.
pub fn verified_read_pipeline<T, F>(
    request: &VerifiedReadRequest,
    authority: &VerifiedReadAuthority,
    watermarks: &[DerivedIndexWatermark],
    expected_partitions: (&str, &str),
    registry: &dyn TrustedPartitionRegistry,
    operation: F,
) -> Result<T, VerifiedReadError>
where
    F: FnOnce(&VerifiedReadContext) -> Result<T, VerifiedReadError>,
{
    let context = VerifiedReadContext::verify_with_partitions(
        request,
        authority,
        watermarks,
        expected_partitions,
        registry,
    )?;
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

#[cfg(test)]
pub(crate) fn test_authority_for(request: &VerifiedReadRequest) -> VerifiedReadAuthority {
    struct TestProvider(VerifiedAuthorityStamp);

    impl private::Sealed for TestProvider {}

    impl AuthorityProvider for TestProvider {
        fn issue_snapshot(
            &self,
            _request: &VerifiedReadRequest,
        ) -> Result<VerifiedAuthorityStamp, AuthorityProviderError> {
            Ok(self.0.clone())
        }
    }

    let provider = TestProvider(VerifiedAuthorityStamp {
        knowledge: AuthorityKnowledge::Known,
        principal: Some(request.principal.clone()),
        scopes: Some(request.scopes.clone()),
        permission_epoch: Some(request.permission_epoch),
        fence_cursor: Some(request.fence_cursor),
        commit_cursor: Some(request.commit_cursor),
        index_generation: Some(request.index_generation),
    });

    VerifiedReadAuthority::from_provider(&provider, request)
        .expect("test provider issues a complete authority snapshot")
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeMap;

    const FTS5_ID: &str = "fts5-primary";
    const VECTOR_ID: &str = "vector-primary";

    struct MockAuthorityProvider {
        result: Result<VerifiedAuthorityStamp, AuthorityProviderError>,
    }

    impl private::Sealed for MockAuthorityProvider {}

    impl AuthorityProvider for MockAuthorityProvider {
        fn issue_snapshot(
            &self,
            _request: &VerifiedReadRequest,
        ) -> Result<VerifiedAuthorityStamp, AuthorityProviderError> {
            self.result.clone()
        }
    }

    #[derive(Default)]
    struct MockPartitionRegistry {
        partitions: BTreeMap<String, IndexPartitionKind>,
    }

    impl MockPartitionRegistry {
        fn standard() -> Self {
            let mut registry = Self::default();
            registry
                .partitions
                .insert(FTS5_ID.to_owned(), IndexPartitionKind::Fts5);
            registry
                .partitions
                .insert(VECTOR_ID.to_owned(), IndexPartitionKind::Vector);
            registry
        }
    }

    impl TrustedPartitionRegistry for MockPartitionRegistry {
        fn kind_for(&self, partition_id: &str) -> Option<IndexPartitionKind> {
            self.partitions.get(partition_id).copied()
        }
    }

    fn principal(principal_id: &str, tenant_id: &str) -> ResolvedPrincipal {
        ResolvedPrincipal::new(principal_id, tenant_id).expect("valid test principal")
    }

    fn scopes(values: &[&str]) -> BTreeSet<String> {
        values.iter().map(|value| (*value).to_owned()).collect()
    }

    fn request(
        principal: ResolvedPrincipal,
        permission_epoch: u64,
        fence_cursor: u64,
        commit_cursor: u64,
        generation: u64,
    ) -> VerifiedReadRequest {
        VerifiedReadRequest::new(
            principal,
            scopes(&["memory:read"]),
            PermissionEpoch::new(permission_epoch),
            ForgetFenceCursor(fence_cursor),
            CanonicalCommitCursor(commit_cursor),
            VerifiedIndexGeneration(generation),
        )
    }

    fn stamp_for(request: &VerifiedReadRequest) -> VerifiedAuthorityStamp {
        VerifiedAuthorityStamp {
            knowledge: AuthorityKnowledge::Known,
            principal: Some(request.principal.clone()),
            scopes: Some(request.scopes.clone()),
            permission_epoch: Some(request.permission_epoch),
            fence_cursor: Some(request.fence_cursor),
            commit_cursor: Some(request.commit_cursor),
            index_generation: Some(request.index_generation),
        }
    }

    fn authority(request: &VerifiedReadRequest) -> VerifiedReadAuthority {
        let provider = MockAuthorityProvider {
            result: Ok(stamp_for(request)),
        };
        VerifiedReadAuthority::from_provider(&provider, request)
            .expect("valid internal test authority")
    }

    fn authority_from_stamp(
        request: &VerifiedReadRequest,
        stamp: VerifiedAuthorityStamp,
    ) -> Result<VerifiedReadAuthority, VerifiedReadError> {
        let provider = MockAuthorityProvider { result: Ok(stamp) };
        VerifiedReadAuthority::from_provider(&provider, request)
    }

    fn watermark(
        kind: IndexPartitionKind,
        permission_epoch: u64,
        fence_cursor: u64,
        commit_cursor: u64,
        generation: u64,
        has_gap: bool,
    ) -> DerivedIndexWatermark {
        let partition_id = match kind {
            IndexPartitionKind::Fts5 => FTS5_ID,
            IndexPartitionKind::Vector => VECTOR_ID,
        };

        DerivedIndexWatermark {
            partition_id: partition_id.to_owned(),
            partition_kind: kind,
            applied_through: CanonicalCommitCursor(commit_cursor),
            applied_fence_cursor: ForgetFenceCursor(fence_cursor),
            permission_epoch: PermissionEpoch::new(permission_epoch),
            verified_generation: VerifiedIndexGeneration(generation),
            gap_state: if has_gap {
                GapState::KnownGap
            } else {
                GapState::KnownNoGap
            },
        }
    }

    fn watermarks(request: &VerifiedReadRequest) -> Vec<DerivedIndexWatermark> {
        vec![
            watermark(
                IndexPartitionKind::Fts5,
                request.permission_epoch.value(),
                request.fence_cursor.0,
                request.commit_cursor.0,
                request.index_generation.0,
                false,
            ),
            watermark(
                IndexPartitionKind::Vector,
                request.permission_epoch.value(),
                request.fence_cursor.0,
                request.commit_cursor.0,
                request.index_generation.0,
                false,
            ),
        ]
    }

    fn verify(
        request: &VerifiedReadRequest,
        authority: &VerifiedReadAuthority,
        watermarks: &[DerivedIndexWatermark],
    ) -> Result<VerifiedReadContext, VerifiedReadError> {
        VerifiedReadContext::verify_with_partitions(
            request,
            authority,
            watermarks,
            (FTS5_ID, VECTOR_ID),
            &MockPartitionRegistry::standard(),
        )
    }

    fn candidate(
        memory_id: &str,
        version_id: &str,
        scope_id: &str,
        canonical_cursor: u64,
        fence_cursor: Option<u64>,
        permission_epoch: u64,
    ) -> CandidateRecord {
        CandidateRecord {
            memory_id: memory_id.to_owned(),
            version_id: version_id.to_owned(),
            scope_id: scope_id.to_owned(),
            canonical_cursor: CanonicalCommitCursor(canonical_cursor),
            forget_fence_cursor: fence_cursor.map(ForgetFenceCursor),
            permission_epoch: PermissionEpoch::new(permission_epoch),
        }
    }

    #[test]
    fn e2e_04_isolation_key_separates_principals_tenants_and_scopes() {
        let alice_a = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
        let bob_a = request(principal("bob", "tenant-a"), 1, 10, 20, 3);
        let alice_b = request(principal("alice", "tenant-b"), 1, 10, 20, 3);

        let alice_a_context =
            verify(&alice_a, &authority(&alice_a), &watermarks(&alice_a)).unwrap();
        let bob_a_context = verify(&bob_a, &authority(&bob_a), &watermarks(&bob_a)).unwrap();
        let alice_b_context =
            verify(&alice_b, &authority(&alice_b), &watermarks(&alice_b)).unwrap();

        assert_ne!(
            alice_a_context.isolation_key(),
            bob_a_context.isolation_key()
        );
        assert_ne!(
            alice_a_context.isolation_key(),
            alice_b_context.isolation_key()
        );
        assert_ne!(
            bob_a_context.isolation_key(),
            alice_b_context.isolation_key()
        );

        let mut expanded_scope_request = alice_a.clone();
        expanded_scope_request.scopes = scopes(&["memory:read", "memory:private"]);
        let expanded_scope_context = verify(
            &expanded_scope_request,
            &authority(&expanded_scope_request),
            &watermarks(&expanded_scope_request),
        )
        .unwrap();

        assert_ne!(
            alice_a_context.isolation_key(),
            expanded_scope_context.isolation_key()
        );
    }

    #[test]
    fn vr01_provider_issued_authority_and_incomplete_snapshots_fail_closed() {
        let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
        let admitted = authority(&current);
        let context = verify(&current, &admitted, &watermarks(&current)).unwrap();

        assert_eq!(context.isolation_key().principal, current.principal);
        assert_eq!(context.fts5_watermark(), &watermarks(&current)[0]);
        assert_eq!(context.vector_watermark(), &watermarks(&current)[1]);

        let mut unknown = stamp_for(&current);
        unknown.knowledge = AuthorityKnowledge::Unknown;
        assert_eq!(
            authority_from_stamp(&current, unknown),
            Err(VerifiedReadError::UnknownAuthority)
        );

        let mut missing_principal = stamp_for(&current);
        missing_principal.principal = None;
        assert_eq!(
            authority_from_stamp(&current, missing_principal),
            Err(VerifiedReadError::MissingPrincipal)
        );

        let mut missing_scopes = stamp_for(&current);
        missing_scopes.scopes = None;
        assert_eq!(
            authority_from_stamp(&current, missing_scopes),
            Err(VerifiedReadError::MissingScopes)
        );

        let mut missing_epoch = stamp_for(&current);
        missing_epoch.permission_epoch = None;
        assert_eq!(
            authority_from_stamp(&current, missing_epoch),
            Err(VerifiedReadError::MissingPermissionEpoch)
        );

        let mut missing_fence = stamp_for(&current);
        missing_fence.fence_cursor = None;
        assert_eq!(
            authority_from_stamp(&current, missing_fence),
            Err(VerifiedReadError::MissingFenceCursor)
        );

        let mut missing_commit = stamp_for(&current);
        missing_commit.commit_cursor = None;
        assert_eq!(
            authority_from_stamp(&current, missing_commit),
            Err(VerifiedReadError::MissingCommitCursor)
        );

        let mut missing_generation = stamp_for(&current);
        missing_generation.index_generation = None;
        assert_eq!(
            authority_from_stamp(&current, missing_generation),
            Err(VerifiedReadError::MissingIndexGeneration)
        );

        let unavailable = MockAuthorityProvider {
            result: Err(AuthorityProviderError::Unavailable),
        };
        assert_eq!(
            VerifiedReadAuthority::from_provider(&unavailable, &current),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::Unavailable
            ))
        );
    }

    #[test]
    fn e2e_06_permission_epoch_changes_are_rejected() {
        let current = request(principal("alice", "tenant-a"), 4, 10, 20, 3);

        let mut changed_stamp = stamp_for(&current);
        changed_stamp.permission_epoch = Some(PermissionEpoch::new(5));
        let changed_authority = authority_from_stamp(&current, changed_stamp).unwrap();

        assert_eq!(
            verify(&current, &changed_authority, &watermarks(&current)),
            Err(VerifiedReadError::PermissionEpochMismatch)
        );

        let next_epoch = request(principal("alice", "tenant-a"), 5, 10, 20, 3);
        let mut stale_indexes = watermarks(&next_epoch);
        for watermark in &mut stale_indexes {
            watermark.permission_epoch = PermissionEpoch::new(4);
        }

        assert_eq!(
            verify(&next_epoch, &authority(&next_epoch), &stale_indexes),
            Err(VerifiedReadError::PartitionPermissionEpochMismatch)
        );
    }

    #[test]
    fn e2e_07_forget_fence_cursor_intercepts_stale_indexes() {
        let current = request(principal("alice", "tenant-a"), 1, 12, 20, 3);
        let mut stale = watermarks(&current);
        for item in &mut stale {
            item.applied_fence_cursor = ForgetFenceCursor(11);
        }
        assert_eq!(
            verify(&current, &authority(&current), &stale),
            Err(VerifiedReadError::PartitionFenceBehind)
        );

        let mut changed_stamp = stamp_for(&current);
        changed_stamp.fence_cursor = Some(ForgetFenceCursor(13));
        let changed_authority = authority_from_stamp(&current, changed_stamp).unwrap();
        assert_eq!(
            verify(&current, &changed_authority, &watermarks(&current)),
            Err(VerifiedReadError::FenceCursorMismatch)
        );
    }

    #[test]
    fn e2e_08_canonical_commit_cursor_lag_and_rollback_are_rejected() {
        let current = request(principal("alice", "tenant-a"), 1, 10, 30, 3);
        let mut lagging = watermarks(&current);
        for item in &mut lagging {
            item.applied_through = CanonicalCommitCursor(29);
        }
        assert_eq!(
            verify(&current, &authority(&current), &lagging),
            Err(VerifiedReadError::PartitionCommitBehind)
        );

        let mut rolled_back = watermarks(&current);
        rolled_back[1].applied_through = CanonicalCommitCursor(20);
        assert_eq!(
            verify(&current, &authority(&current), &rolled_back),
            Err(VerifiedReadError::PartitionCommitBehind)
        );
    }

    #[test]
    fn e2e_09_six_dimension_gate_rejects_each_mismatch() {
        let base = request(principal("alice", "tenant-a"), 2, 10, 20, 4);
        let indexes = watermarks(&base);
        assert!(verify(&base, &authority(&base), &indexes).is_ok());

        let mut stamp = stamp_for(&base);
        stamp.principal = Some(principal("bob", "tenant-a"));
        assert_eq!(
            verify(
                &base,
                &authority_from_stamp(&base, stamp).unwrap(),
                &indexes
            ),
            Err(VerifiedReadError::PrincipalMismatch)
        );

        let mut stamp = stamp_for(&base);
        stamp.scopes = Some(scopes(&["memory:public"]));
        assert_eq!(
            verify(
                &base,
                &authority_from_stamp(&base, stamp).unwrap(),
                &indexes
            ),
            Err(VerifiedReadError::ScopeNotAuthorized)
        );

        let mut stamp = stamp_for(&base);
        stamp.permission_epoch = Some(PermissionEpoch::new(3));
        assert_eq!(
            verify(
                &base,
                &authority_from_stamp(&base, stamp).unwrap(),
                &indexes
            ),
            Err(VerifiedReadError::PermissionEpochMismatch)
        );

        let mut stamp = stamp_for(&base);
        stamp.fence_cursor = Some(ForgetFenceCursor(11));
        assert_eq!(
            verify(
                &base,
                &authority_from_stamp(&base, stamp).unwrap(),
                &indexes
            ),
            Err(VerifiedReadError::FenceCursorMismatch)
        );

        let mut stamp = stamp_for(&base);
        stamp.commit_cursor = Some(CanonicalCommitCursor(21));
        assert_eq!(
            verify(
                &base,
                &authority_from_stamp(&base, stamp).unwrap(),
                &indexes
            ),
            Err(VerifiedReadError::CommitCursorMismatch)
        );

        let mut stamp = stamp_for(&base);
        stamp.index_generation = Some(VerifiedIndexGeneration(5));
        assert_eq!(
            verify(
                &base,
                &authority_from_stamp(&base, stamp).unwrap(),
                &indexes
            ),
            Err(VerifiedReadError::IndexGenerationMismatch)
        );
    }

    #[test]
    fn e2e_17_partition_watermarks_must_be_complete_and_consistent() {
        let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
        let admitted = authority(&current);
        let indexes = watermarks(&current);

        assert_eq!(
            verify(&current, &admitted, &indexes[..1]),
            Err(VerifiedReadError::MissingVectorPartition)
        );
        assert_eq!(
            verify(&current, &admitted, &indexes[1..]),
            Err(VerifiedReadError::MissingFts5Partition)
        );

        let mut gapped = indexes.clone();
        gapped[0].gap_state = GapState::KnownGap;
        assert_eq!(
            verify(&current, &admitted, &gapped),
            Err(VerifiedReadError::IndexGap)
        );

        let mut inconsistent = indexes;
        inconsistent[1].applied_through = CanonicalCommitCursor(21);
        assert_eq!(
            verify(&current, &admitted, &inconsistent),
            Err(VerifiedReadError::CrossPartitionInconsistency)
        );
    }

    #[test]
    fn vr02_registry_and_partition_ids_are_enforced() {
        let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
        let admitted = authority(&current);
        let indexes = watermarks(&current);
        let registry = MockPartitionRegistry::standard();

        assert_eq!(
            VerifiedReadContext::verify_with_partitions(
                &current,
                &admitted,
                &indexes,
                ("unregistered", VECTOR_ID),
                &registry,
            ),
            Err(VerifiedReadError::UnregisteredPartition)
        );
        assert_eq!(
            VerifiedReadContext::verify_with_partitions(
                &current,
                &admitted,
                &indexes,
                (VECTOR_ID, FTS5_ID),
                &registry,
            ),
            Err(VerifiedReadError::PartitionKindMismatch)
        );
        assert_eq!(
            VerifiedReadContext::verify_with_partitions(
                &current,
                &admitted,
                &indexes,
                (FTS5_ID, FTS5_ID),
                &registry,
            ),
            Err(VerifiedReadError::SamePartitionId)
        );
    }

    #[test]
    fn vr03_candidate_admission_is_bounded_and_rejects_missing_fence() {
        let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
        let admitted = authority(&current);
        let mut indexes = watermarks(&current);
        for item in &mut indexes {
            item.applied_through = CanonicalCommitCursor(30);
        }
        let context = verify(&current, &admitted, &indexes).unwrap();

        let valid = candidate("m1", "v1", "memory:read", 20, Some(10), 1);
        assert_eq!(
            context.admit_candidates(std::slice::from_ref(&valid)),
            Ok(vec![valid])
        );

        let stale_fence = candidate("m7", "v7", "memory:read", 20, Some(9), 1);
        assert_eq!(
            context.admit_candidates(&[stale_fence]),
            Err(VerifiedReadError::CandidateFenceBehind)
        );

        let future = candidate("m2", "v2", "memory:read", 21, Some(10), 1);
        assert_eq!(
            context.admit_candidates(&[future]),
            Err(VerifiedReadError::CandidateBeyondCommitCursor)
        );

        let missing_fence = candidate("m3", "v3", "memory:read", 20, None, 1);
        assert_eq!(
            context.admit_candidates(&[missing_fence]),
            Err(VerifiedReadError::CandidateMissingFenceCursor)
        );

        let future_fence = candidate("m4", "v4", "memory:read", 20, Some(11), 1);
        assert_eq!(
            context.admit_candidates(&[future_fence]),
            Err(VerifiedReadError::CandidateBeyondFenceCursor)
        );

        let bad_scope = candidate("m5", "v5", "memory:private", 20, Some(10), 1);
        assert_eq!(
            context.admit_candidates(&[bad_scope]),
            Err(VerifiedReadError::CandidateScopeNotAuthorized)
        );

        let bad_epoch = candidate("m6", "v6", "memory:read", 20, Some(10), 2);
        assert_eq!(
            context.admit_candidates(&[bad_epoch]),
            Err(VerifiedReadError::CandidatePermissionEpochMismatch)
        );
    }

    #[test]
    fn verified_read_pipeline_and_candidates_enforce_registry_gate() {
        let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
        let admitted = authority(&current);
        let indexes = watermarks(&current);
        let registry = MockPartitionRegistry::standard();
        let valid = candidate("m1", "v1", "memory:read", 19, Some(10), 1);

        let out = verified_read_candidates(
            &current,
            &admitted,
            &indexes,
            (FTS5_ID, VECTOR_ID),
            &registry,
            std::slice::from_ref(&valid),
        );
        assert_eq!(out, Ok(vec![valid]));

        let mut invoked = false;
        let failed = verified_read_pipeline(
            &current,
            &admitted,
            &indexes,
            ("unregistered", VECTOR_ID),
            &registry,
            |_| {
                invoked = true;
                Ok(())
            },
        );
        assert_eq!(failed, Err(VerifiedReadError::UnregisteredPartition));
        assert!(!invoked);

        let ok = verified_read_pipeline(
            &current,
            &admitted,
            &indexes,
            (FTS5_ID, VECTOR_ID),
            &registry,
            |ctx| {
                assert_eq!(ctx.isolation_key().principal, current.principal);
                Ok(42_u64)
            },
        );
        assert_eq!(ok, Ok(42));
    }

    fn persisted(partition_id: &str, applied_through: u64, gap_state: GapState) -> IndexWatermark {
        IndexWatermark {
            partition_id: partition_id.to_owned(),
            applied_through: CanonicalCommitCursor(applied_through),
            gap_state,
        }
    }

    #[test]
    fn derived_watermark_has_one_production_construction_path() {
        let production = include_str!("verified_read.rs")
            .split("#[cfg(test)]")
            .next()
            .expect("verified_read production section exists");

        let construction_literals = production
            .lines()
            .map(str::trim)
            .filter(|line| *line == "Ok(DerivedIndexWatermark {")
            .count();
        assert_eq!(construction_literals, 1);

        let conversion = "pub(crate) fn convert_index_watermark_single_audited(";
        assert_eq!(production.matches(conversion).count(), 1);
        assert_eq!(
            production
                .matches("Default for DerivedIndexWatermark")
                .count(),
            0
        );
        assert_eq!(
            production
                .matches("From<IndexWatermark> for DerivedIndexWatermark")
                .count(),
            0
        );
    }

    #[test]
    fn unknown_gap_is_not_treated_as_no_gap() {
        let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
        let mut indexes = watermarks(&current);
        indexes[0].gap_state = GapState::Unknown;

        let result = VerifiedReadContext::verify_partition(&indexes[0], &current);

        assert_eq!(result, Err(VerifiedReadError::IndexGapUnknown));
        assert_ne!(result, Err(VerifiedReadError::IndexGap));
    }

    #[test]
    fn watermark_conversion_preserves_all_fields_and_gap_state() {
        let current = request(principal("alice", "tenant-a"), 7, 20, 100, 3);
        let admitted = authority(&current);
        let registry = MockPartitionRegistry::standard();

        let stored = persisted(FTS5_ID, 99, GapState::KnownNoGap);
        let derived =
            convert_index_watermark_single_audited(&stored, &admitted, &registry).unwrap();

        assert_eq!(derived.partition_id(), FTS5_ID);
        assert_eq!(derived.partition_kind(), IndexPartitionKind::Fts5);
        assert_eq!(derived.applied_through(), CanonicalCommitCursor(99));
        assert_eq!(derived.applied_fence_cursor(), ForgetFenceCursor(20));
        assert_eq!(derived.permission_epoch(), PermissionEpoch::new(7));
        assert_eq!(derived.verified_generation(), VerifiedIndexGeneration(3));
        assert_eq!(derived.gap_state(), GapState::KnownNoGap);
        assert_eq!(derived.applied_through(), stored.applied_through);

        let unknown = persisted(FTS5_ID, 99, GapState::Unknown);
        let derived_unknown =
            convert_index_watermark_single_audited(&unknown, &admitted, &registry).unwrap();

        assert_eq!(derived_unknown.gap_state(), GapState::Unknown);
        assert_ne!(derived_unknown.gap_state(), GapState::KnownNoGap);
    }

    #[test]
    fn watermark_conversion_requires_verified_generation() {
        let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
        let bound = VerifiedReadAuthority::from_bound_evidence(
            current.principal.clone(),
            current.scopes.clone(),
            current.permission_epoch,
            current.fence_cursor,
            current.commit_cursor,
        );
        let registry = MockPartitionRegistry::standard();

        assert_eq!(
            convert_index_watermark_single_audited(
                &persisted(FTS5_ID, 19, GapState::KnownNoGap),
                &bound,
                &registry,
            ),
            Err(WatermarkConvertError::UnverifiedGeneration)
        );
    }

    #[test]
    fn watermark_conversion_rejects_unverifiable_input() {
        let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
        let admitted = authority(&current);
        let registry = MockPartitionRegistry::standard();

        assert_eq!(
            convert_index_watermark_single_audited(
                &persisted("  ", 19, GapState::KnownNoGap),
                &admitted,
                &registry,
            ),
            Err(WatermarkConvertError::EmptyPartitionId)
        );
        assert_eq!(
            convert_index_watermark_single_audited(
                &persisted("unregistered", 19, GapState::KnownNoGap),
                &admitted,
                &registry,
            ),
            Err(WatermarkConvertError::UnregisteredPartition)
        );
        assert_eq!(
            convert_index_watermark_single_audited(
                &persisted(FTS5_ID, 21, GapState::KnownNoGap),
                &admitted,
                &registry,
            ),
            Err(WatermarkConvertError::WatermarkAheadOfVerifiedCommit)
        );
    }
}
