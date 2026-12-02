use memory_runtime::{
    verified_read_candidates, verified_read_pipeline, AuthorityKnowledge, AuthorityProvider,
    AuthorityProviderError, CandidateRecord, CanonicalCommitCursor, DerivedIndexWatermark,
    ForgetFenceCursor, IndexPartitionKind, IsolationKey, PermissionEpoch, ResolvedPrincipal,
    TrustedPartitionRegistry, VerifiedAuthorityStamp, VerifiedIndexGeneration,
    VerifiedReadAuthority, VerifiedReadContext, VerifiedReadError, VerifiedReadRequest,
};
use std::collections::{BTreeMap, BTreeSet};

const FTS5_ID: &str = "fts5-primary";
const VECTOR_ID: &str = "vector-primary";

struct MockAuthorityProvider {
    result: Result<VerifiedAuthorityStamp, AuthorityProviderError>,
}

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
    ResolvedPrincipal::new(principal_id, tenant_id).expect("valid principal")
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
        PermissionEpoch(permission_epoch),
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

fn provider_for(request: &VerifiedReadRequest) -> MockAuthorityProvider {
    MockAuthorityProvider {
        result: Ok(stamp_for(request)),
    }
}

fn authority(request: &VerifiedReadRequest) -> VerifiedReadAuthority {
    VerifiedReadAuthority::from_provider(&provider_for(request), request)
        .expect("mock provider supplies a complete trusted snapshot")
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
        permission_epoch: PermissionEpoch(permission_epoch),
        verified_generation: VerifiedIndexGeneration(generation),
        has_gap,
    }
}

fn watermarks(request: &VerifiedReadRequest) -> Vec<DerivedIndexWatermark> {
    vec![
        watermark(
            IndexPartitionKind::Fts5,
            request.permission_epoch.0,
            request.fence_cursor.0,
            request.commit_cursor.0,
            request.index_generation.0,
            false,
        ),
        watermark(
            IndexPartitionKind::Vector,
            request.permission_epoch.0,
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
    VerifiedReadContext::verify(request, authority, watermarks)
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
        permission_epoch: PermissionEpoch(permission_epoch),
    }
}

#[test]
fn e2e_04_isolation_key_separates_principals_and_tenants() {
    let first = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let second = request(principal("bob", "tenant-a"), 1, 10, 20, 3);
    let third = request(principal("alice", "tenant-b"), 1, 10, 20, 3);

    let first_ctx = verify(&first, &authority(&first), &watermarks(&first)).expect("first read");
    let second_ctx =
        verify(&second, &authority(&second), &watermarks(&second)).expect("second read");
    let third_ctx = verify(&third, &authority(&third), &watermarks(&third)).expect("third read");

    assert_ne!(first_ctx.isolation_key(), second_ctx.isolation_key());
    assert_ne!(first_ctx.isolation_key(), third_ctx.isolation_key());
    assert_ne!(second_ctx.isolation_key(), third_ctx.isolation_key());

    let repeated = verify(&first, &authority(&first), &watermarks(&first)).expect("repeated read");
    assert_eq!(first_ctx.isolation_key(), repeated.isolation_key());
}

#[test]
fn e2e_04_isolation_key_separates_scope_sets() {
    let first = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let mut second = first.clone();
    second.scopes = scopes(&["memory:read", "memory:private"]);

    let first_context =
        verify(&first, &authority(&first), &watermarks(&first)).expect("first read");
    let second_context =
        verify(&second, &authority(&second), &watermarks(&second)).expect("second read");

    assert_ne!(
        first_context.isolation_key(),
        second_context.isolation_key()
    );
}

#[test]
fn vr01_authority_is_created_only_from_provider_snapshot() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let admitted = authority(&current);
    let ctx = verify(&current, &admitted, &watermarks(&current)).expect("verified");

    assert_eq!(
        ctx.isolation_key(),
        &IsolationKey {
            principal: current.principal.clone(),
            scopes: current.scopes.clone(),
            permission_epoch: current.permission_epoch,
            fence_cursor: current.fence_cursor,
            commit_cursor: current.commit_cursor,
            index_generation: current.index_generation,
        }
    );
    assert_eq!(ctx.fts5_watermark(), &watermarks(&current)[0]);
    assert_eq!(ctx.vector_watermark(), &watermarks(&current)[1]);
}

#[test]
fn vr01_unknown_provider_snapshot_is_rejected() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let mut stamp = stamp_for(&current);
    stamp.knowledge = AuthorityKnowledge::Unknown;

    assert_eq!(
        authority_from_stamp(&current, stamp),
        Err(VerifiedReadError::UnknownAuthority)
    );
}

#[test]
fn vr01_incomplete_or_malformed_provider_snapshot_is_rejected() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);

    let mut stamp = stamp_for(&current);
    stamp.index_generation = None;
    assert_eq!(
        authority_from_stamp(&current, stamp),
        Err(VerifiedReadError::MissingIndexGeneration)
    );

    let mut stamp = stamp_for(&current);
    stamp.principal = Some(ResolvedPrincipal {
        principal_id: " ".into(),
        tenant_id: "tenant-a".into(),
    });
    assert_eq!(
        authority_from_stamp(&current, stamp),
        Err(VerifiedReadError::InvalidPrincipal)
    );

    let mut stamp = stamp_for(&current);
    stamp.scopes = Some(scopes(&[" "]));
    assert_eq!(
        authority_from_stamp(&current, stamp),
        Err(VerifiedReadError::InvalidScope)
    );

    let provider = MockAuthorityProvider {
        result: Err(AuthorityProviderError::Unavailable),
    };
    assert_eq!(
        VerifiedReadAuthority::from_provider(&provider, &current),
        Err(VerifiedReadError::AuthorityProvider(
            AuthorityProviderError::Unavailable
        ))
    );
}

#[test]
fn e2e_06_permission_epoch_change_is_rejected() {
    let old_request = request(principal("alice", "tenant-a"), 4, 10, 20, 3);
    let mut changed_stamp = stamp_for(&old_request);
    changed_stamp.permission_epoch = Some(PermissionEpoch(5));
    let changed_authority =
        authority_from_stamp(&old_request, changed_stamp).expect("complete provider snapshot");

    assert_eq!(
        verify(&old_request, &changed_authority, &watermarks(&old_request)),
        Err(VerifiedReadError::PermissionEpochMismatch)
    );

    let new_request = request(principal("alice", "tenant-a"), 5, 10, 20, 3);
    let mut stale = watermarks(&new_request);
    for item in &mut stale {
        item.permission_epoch = PermissionEpoch(4);
    }

    assert_eq!(
        verify(&new_request, &authority(&new_request), &stale),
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
    let changed_authority =
        authority_from_stamp(&current, changed_stamp).expect("complete snapshot");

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

    let mut changed_stamp = stamp_for(&current);
    changed_stamp.commit_cursor = Some(CanonicalCommitCursor(29));
    let changed_authority =
        authority_from_stamp(&current, changed_stamp).expect("complete snapshot");

    assert_eq!(
        verify(&current, &changed_authority, &watermarks(&current)),
        Err(VerifiedReadError::CommitCursorMismatch)
    );
}

#[test]
fn e2e_09_six_dimension_gate_rejects_each_mismatch() {
    let base = request(principal("alice", "tenant-a"), 2, 10, 20, 4);
    let indexes = watermarks(&base);

    assert!(verify(&base, &authority(&base), &indexes).is_ok());

    let mut stamp = stamp_for(&base);
    stamp.principal = Some(principal("bob", "tenant-a"));
    let changed = authority_from_stamp(&base, stamp).expect("complete snapshot");
    assert_eq!(
        verify(&base, &changed, &indexes),
        Err(VerifiedReadError::PrincipalMismatch)
    );

    let mut stamp = stamp_for(&base);
    stamp.principal = Some(principal("alice", "tenant-b"));
    let changed = authority_from_stamp(&base, stamp).expect("complete snapshot");
    assert_eq!(
        verify(&base, &changed, &indexes),
        Err(VerifiedReadError::PrincipalMismatch)
    );

    let mut stamp = stamp_for(&base);
    stamp.scopes = Some(scopes(&["memory:public"]));
    let changed = authority_from_stamp(&base, stamp).expect("complete snapshot");
    assert_eq!(
        verify(&base, &changed, &indexes),
        Err(VerifiedReadError::ScopeNotAuthorized)
    );

    let mut stamp = stamp_for(&base);
    stamp.permission_epoch = Some(PermissionEpoch(3));
    let changed = authority_from_stamp(&base, stamp).expect("complete snapshot");
    assert_eq!(
        verify(&base, &changed, &indexes),
        Err(VerifiedReadError::PermissionEpochMismatch)
    );

    let mut stamp = stamp_for(&base);
    stamp.fence_cursor = Some(ForgetFenceCursor(11));
    let changed = authority_from_stamp(&base, stamp).expect("complete snapshot");
    assert_eq!(
        verify(&base, &changed, &indexes),
        Err(VerifiedReadError::FenceCursorMismatch)
    );

    let mut stamp = stamp_for(&base);
    stamp.commit_cursor = Some(CanonicalCommitCursor(21));
    let changed = authority_from_stamp(&base, stamp).expect("complete snapshot");
    assert_eq!(
        verify(&base, &changed, &indexes),
        Err(VerifiedReadError::CommitCursorMismatch)
    );

    let mut stamp = stamp_for(&base);
    stamp.index_generation = Some(VerifiedIndexGeneration(5));
    let changed = authority_from_stamp(&base, stamp).expect("complete snapshot");
    assert_eq!(
        verify(&base, &changed, &indexes),
        Err(VerifiedReadError::IndexGenerationMismatch)
    );
}

#[test]
fn e2e_09_invalid_identity_and_empty_scopes_fail_closed() {
    assert_eq!(
        ResolvedPrincipal::new("   ", "tenant-a"),
        Err(VerifiedReadError::InvalidPrincipal)
    );
    assert_eq!(
        ResolvedPrincipal::new("alice", "  "),
        Err(VerifiedReadError::InvalidTenant)
    );

    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let mut invalid = current.clone();
    invalid.scopes.clear();

    assert_eq!(
        verify(&invalid, &authority(&current), &watermarks(&invalid)),
        Err(VerifiedReadError::EmptyScopes)
    );
}

#[test]
fn e2e_17_both_fts5_and_vector_partitions_are_required() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let admitted = authority(&current);
    let indexes = watermarks(&current);

    assert!(verify(&current, &admitted, &indexes).is_ok());

    assert_eq!(
        verify(&current, &admitted, &indexes[..1]),
        Err(VerifiedReadError::MissingVectorPartition)
    );
    assert_eq!(
        verify(&current, &admitted, &indexes[1..]),
        Err(VerifiedReadError::MissingFts5Partition)
    );
}

#[test]
fn e2e_17_gap_in_either_partition_rejects_read() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let admitted = authority(&current);

    let mut indexes = watermarks(&current);
    indexes[0].has_gap = true;
    assert_eq!(
        verify(&current, &admitted, &indexes),
        Err(VerifiedReadError::IndexGap)
    );

    let mut indexes = watermarks(&current);
    indexes[1].has_gap = true;
    assert_eq!(
        verify(&current, &admitted, &indexes),
        Err(VerifiedReadError::IndexGap)
    );
}

#[test]
fn e2e_17_cross_partition_inconsistency_is_rejected() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let admitted = authority(&current);

    let mut indexes = watermarks(&current);
    indexes[1].applied_through = CanonicalCommitCursor(21);
    assert_eq!(
        verify(&current, &admitted, &indexes),
        Err(VerifiedReadError::CrossPartitionInconsistency)
    );

    let mut indexes = watermarks(&current);
    indexes[1].applied_fence_cursor = ForgetFenceCursor(11);
    assert_eq!(
        verify(&current, &admitted, &indexes),
        Err(VerifiedReadError::CrossPartitionInconsistency)
    );
}

#[test]
fn vr02_same_partition_id_cannot_satisfy_both_kinds() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let admitted = authority(&current);
    let mut indexes = watermarks(&current);
    indexes[1].partition_id = indexes[0].partition_id.clone();

    assert_eq!(
        verify(&current, &admitted, &indexes),
        Err(VerifiedReadError::DuplicatePartition)
    );
}

#[test]
fn vr02_duplicate_partition_is_rejected() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let admitted = authority(&current);
    let mut indexes = watermarks(&current);
    indexes.push(indexes[0].clone());

    assert_eq!(
        verify(&current, &admitted, &indexes),
        Err(VerifiedReadError::DuplicatePartition)
    );
}

#[test]
fn vr02_registry_rejects_unregistered_or_wrong_kind_partitions() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let admitted = authority(&current);
    let indexes = watermarks(&current);
    let registry = MockPartitionRegistry::standard();

    assert!(VerifiedReadContext::verify_with_partitions(
        &current,
        &admitted,
        &indexes,
        (FTS5_ID, VECTOR_ID),
        &registry,
    )
    .is_ok());

    assert_eq!(
        VerifiedReadContext::verify_with_partitions(
            &current,
            &admitted,
            &indexes,
            ("unregistered-fts", VECTOR_ID),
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
}

#[test]
fn vr02_watermark_ids_must_match_expected_registered_ids() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let admitted = authority(&current);
    let mut indexes = watermarks(&current);
    indexes[0].partition_id = "other-fts".to_owned();

    let mut registry = MockPartitionRegistry::standard();
    registry
        .partitions
        .insert("other-fts".to_owned(), IndexPartitionKind::Fts5);

    assert_eq!(
        VerifiedReadContext::verify_with_partitions(
            &current,
            &admitted,
            &indexes,
            (FTS5_ID, VECTOR_ID),
            &registry,
        ),
        Err(VerifiedReadError::PartitionIdMismatch)
    );
}

#[test]
fn vr02_expected_partition_ids_must_be_distinct() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let admitted = authority(&current);
    let indexes = watermarks(&current);
    let registry = MockPartitionRegistry::standard();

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
fn e2e_17_index_generation_mismatch_is_rejected() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let admitted = authority(&current);
    let mut indexes = watermarks(&current);
    indexes[0].verified_generation = VerifiedIndexGeneration(2);

    assert_eq!(
        verify(&current, &admitted, &indexes),
        Err(VerifiedReadError::PartitionGenerationMismatch)
    );
}

#[test]
fn vr03_candidate_after_snapshot_cursor_is_rejected() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let admitted = authority(&current);
    let mut indexes = watermarks(&current);

    for item in &mut indexes {
        item.applied_through = CanonicalCommitCursor(30);
    }

    let context = verify(&current, &admitted, &indexes).expect("indexes are sufficiently fresh");
    let candidates = vec![candidate("m1", "v1", "memory:read", 20, Some(10), 1)];

    assert_eq!(
        context.admit_candidates(&candidates),
        Ok(candidates.clone())
    );

    let future = vec![candidate("m2", "v2", "memory:read", 21, Some(10), 1)];
    assert_eq!(
        context.admit_candidates(&future),
        Err(VerifiedReadError::CandidateBeyondCommitCursor)
    );
}

#[test]
fn vr03_candidate_outside_requested_scope_is_rejected() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let context =
        verify(&current, &authority(&current), &watermarks(&current)).expect("verified context");

    let candidates = vec![candidate("m1", "v1", "memory:private", 20, Some(10), 1)];

    assert_eq!(
        context.admit_candidates(&candidates),
        Err(VerifiedReadError::CandidateScopeNotAuthorized)
    );
}

#[test]
fn vr03_candidate_with_different_permission_epoch_is_rejected() {
    let current = request(principal("alice", "tenant-a"), 2, 10, 20, 3);
    let context =
        verify(&current, &authority(&current), &watermarks(&current)).expect("verified context");

    let candidates = vec![candidate("m1", "v1", "memory:read", 20, Some(10), 1)];

    assert_eq!(
        context.admit_candidates(&candidates),
        Err(VerifiedReadError::CandidatePermissionEpochMismatch)
    );
}

#[test]
fn vr03_candidate_with_future_fence_cursor_is_rejected() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let context =
        verify(&current, &authority(&current), &watermarks(&current)).expect("verified context");

    let candidates = vec![candidate("m1", "v1", "memory:read", 20, Some(11), 1)];

    assert_eq!(
        context.admit_candidates(&candidates),
        Err(VerifiedReadError::CandidateBeyondFenceCursor)
    );
}

#[test]
fn vr03_mixed_batch_is_rejected_atomically() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let context =
        verify(&current, &authority(&current), &watermarks(&current)).expect("verified context");

    let candidates = vec![
        candidate("valid", "v1", "memory:read", 20, Some(10), 1),
        candidate("future", "v2", "memory:read", 21, Some(10), 1),
    ];

    assert_eq!(
        context.admit_candidates(&candidates),
        Err(VerifiedReadError::CandidateBeyondCommitCursor)
    );
}

#[test]
fn vr03_verified_read_candidates_enforces_all_snapshot_bounds() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let indexes = watermarks(&current);
    let registry = MockPartitionRegistry::standard();
    let provider = provider_for(&current);
    let admitted_authority =
        VerifiedReadAuthority::from_provider(&provider, &current).expect("authority");

    let valid = candidate("m1", "v1", "memory:read", 19, Some(9), 1);
    let result = verified_read_candidates(
        &current,
        &admitted_authority,
        &indexes,
        (FTS5_ID, VECTOR_ID),
        &registry,
        std::slice::from_ref(&valid),
    );

    assert_eq!(result, Ok(vec![valid]));

    let future = candidate("m2", "v2", "memory:read", 21, Some(9), 1);
    assert_eq!(
        verified_read_candidates(
            &current,
            &admitted_authority,
            &indexes,
            (FTS5_ID, VECTOR_ID),
            &registry,
            &[future],
        ),
        Err(VerifiedReadError::CandidateBeyondCommitCursor)
    );
}

#[test]
fn verified_read_pipeline_never_runs_operation_after_failed_verification() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let mut indexes = watermarks(&current);
    indexes[0].has_gap = true;

    let mut invoked = false;
    let result = verified_read_pipeline(&current, &authority(&current), &indexes, |_| {
        invoked = true;
        Ok(())
    });

    assert_eq!(result, Err(VerifiedReadError::IndexGap));
    assert!(!invoked);
}

#[test]
fn verified_read_pipeline_supplies_isolated_context() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let indexes = watermarks(&current);

    let result = verified_read_pipeline(&current, &authority(&current), &indexes, |context| {
        assert_eq!(context.isolation_key().principal, current.principal);
        assert_eq!(
            context.isolation_key().index_generation,
            VerifiedIndexGeneration(3)
        );
        assert_eq!(
            context.fts5_watermark().partition_kind,
            IndexPartitionKind::Fts5
        );
        assert_eq!(
            context.vector_watermark().partition_kind,
            IndexPartitionKind::Vector
        );
        Ok(42_u64)
    });

    assert_eq!(result, Ok(42));
}
