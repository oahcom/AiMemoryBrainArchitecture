use memory_runtime::{
    verified_read_pipeline, AuthorityKnowledge, CanonicalCommitCursor, DerivedIndexWatermark,
    ForgetFenceCursor, IndexPartitionKind, IsolationKey, PermissionEpoch, ResolvedPrincipal,
    VerifiedIndexGeneration, VerifiedReadAuthority, VerifiedReadContext, VerifiedReadError,
    VerifiedReadRequest,
};
use std::collections::BTreeSet;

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

fn authority(request: &VerifiedReadRequest) -> VerifiedReadAuthority {
    VerifiedReadAuthority::known(
        request.principal.clone(),
        request.scopes.clone(),
        request.permission_epoch,
        request.fence_cursor,
        request.commit_cursor,
        request.index_generation,
    )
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
        IndexPartitionKind::Fts5 => "fts5-primary",
        IndexPartitionKind::Vector => "vector-primary",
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

// E2E-04: different principals and tenants cannot share working-set keys.
#[test]
fn e2e_04_isolation_key_separates_principals_and_tenants() {
    let first = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let second = request(principal("bob", "tenant-a"), 1, 10, 20, 3);
    let third = request(principal("alice", "tenant-b"), 1, 10, 20, 3);

    let first_context =
        verify(&first, &authority(&first), &watermarks(&first)).expect("first read should verify");

    let second_context = verify(&second, &authority(&second), &watermarks(&second))
        .expect("second read should verify");

    let third_context =
        verify(&third, &authority(&third), &watermarks(&third)).expect("third read should verify");

    let first_key: IsolationKey = first_context.isolation_key;
    let second_key: IsolationKey = second_context.isolation_key;
    let third_key: IsolationKey = third_context.isolation_key;

    assert_ne!(first_key, second_key);
    assert_ne!(first_key, third_key);
    assert_ne!(second_key, third_key);

    // Identical identities and authority dimensions produce identical keys.
    let repeated = verify(&first, &authority(&first), &watermarks(&first))
        .expect("repeated read should verify");

    assert_eq!(first_key, repeated.isolation_key);
}

// E2E-04: scope sets are part of the working-set isolation identity.
#[test]
fn e2e_04_isolation_key_separates_scope_sets() {
    let first = request(principal("alice", "tenant-a"), 1, 10, 20, 3);

    let mut second = first.clone();
    second.scopes = scopes(&["memory:read", "memory:private"]);

    let first_context =
        verify(&first, &authority(&first), &watermarks(&first)).expect("first read should verify");

    let second_context = verify(&second, &authority(&second), &watermarks(&second))
        .expect("second read should verify");

    assert_ne!(first_context.isolation_key, second_context.isolation_key);
}

// E2E-06: permission epoch changes invalidate an old request.
#[test]
fn e2e_06_permission_epoch_change_is_rejected() {
    let old_request = request(principal("alice", "tenant-a"), 4, 10, 20, 3);

    let mut new_authority = authority(&old_request);
    new_authority.permission_epoch = Some(PermissionEpoch(5));

    assert_eq!(
        verify(&old_request, &new_authority, &watermarks(&old_request)),
        Err(VerifiedReadError::PermissionEpochMismatch)
    );

    // Even with matching authority, stale index partitions are rejected.
    let new_request = request(principal("alice", "tenant-a"), 5, 10, 20, 3);
    let mut stale_watermarks = watermarks(&new_request);

    for watermark in &mut stale_watermarks {
        watermark.permission_epoch = PermissionEpoch(4);
    }

    assert_eq!(
        verify(&new_request, &authority(&new_request), &stale_watermarks),
        Err(VerifiedReadError::PartitionPermissionEpochMismatch)
    );
}

// E2E-07: an unapplied forget fence blocks retrieval.
#[test]
fn e2e_07_forget_fence_cursor_intercepts_stale_indexes() {
    let current = request(principal("alice", "tenant-a"), 1, 12, 20, 3);

    let mut stale = watermarks(&current);

    for watermark in &mut stale {
        watermark.applied_fence_cursor = ForgetFenceCursor(11);
    }

    assert_eq!(
        verify(&current, &authority(&current), &stale),
        Err(VerifiedReadError::PartitionFenceBehind)
    );

    // The authoritative fence itself must also match the request.
    let mut changed_authority = authority(&current);
    changed_authority.fence_cursor = Some(ForgetFenceCursor(13));

    assert_eq!(
        verify(&current, &changed_authority, &watermarks(&current)),
        Err(VerifiedReadError::FenceCursorMismatch)
    );
}

// E2E-08: commit cursor lag and rollback are rejected.
#[test]
fn e2e_08_canonical_commit_cursor_lag_and_rollback_are_rejected() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 30, 3);

    // Both indexes are behind the required canonical commit cursor.
    let mut lagging = watermarks(&current);

    for watermark in &mut lagging {
        watermark.applied_through = CanonicalCommitCursor(29);
    }

    assert_eq!(
        verify(&current, &authority(&current), &lagging),
        Err(VerifiedReadError::PartitionCommitBehind)
    );

    // One partition rolling back is independently rejected.
    let mut rolled_back = watermarks(&current);
    rolled_back[1].applied_through = CanonicalCommitCursor(20);

    assert_eq!(
        verify(&current, &authority(&current), &rolled_back),
        Err(VerifiedReadError::PartitionCommitBehind)
    );

    // Authority must not silently substitute a different cursor.
    let mut changed_authority = authority(&current);
    changed_authority.commit_cursor = Some(CanonicalCommitCursor(29));

    assert_eq!(
        verify(&current, &changed_authority, &watermarks(&current)),
        Err(VerifiedReadError::CommitCursorMismatch)
    );
}

// E2E-09: the six dimensions are independently enforced.
#[test]
fn e2e_09_six_dimension_gate_rejects_each_mismatch() {
    let base = request(principal("alice", "tenant-a"), 2, 10, 20, 4);
    let good_authority = authority(&base);
    let good_watermarks = watermarks(&base);

    assert!(verify(&base, &good_authority, &good_watermarks).is_ok());

    // Principal.
    let mut changed = good_authority.clone();
    changed.principal = Some(principal("bob", "tenant-a"));

    assert_eq!(
        verify(&base, &changed, &good_watermarks),
        Err(VerifiedReadError::PrincipalMismatch)
    );

    // Tenant.
    let mut changed = good_authority.clone();
    changed.principal = Some(principal("alice", "tenant-b"));

    assert_eq!(
        verify(&base, &changed, &good_watermarks),
        Err(VerifiedReadError::PrincipalMismatch)
    );

    // Scope.
    let mut changed = good_authority.clone();
    changed.scopes = Some(scopes(&["memory:public"]));

    assert_eq!(
        verify(&base, &changed, &good_watermarks),
        Err(VerifiedReadError::ScopeNotAuthorized)
    );

    // Permission epoch.
    let mut changed = good_authority.clone();
    changed.permission_epoch = Some(PermissionEpoch(3));

    assert_eq!(
        verify(&base, &changed, &good_watermarks),
        Err(VerifiedReadError::PermissionEpochMismatch)
    );

    // Forget fence.
    let mut changed = good_authority.clone();
    changed.fence_cursor = Some(ForgetFenceCursor(11));

    assert_eq!(
        verify(&base, &changed, &good_watermarks),
        Err(VerifiedReadError::FenceCursorMismatch)
    );

    // Canonical commit cursor.
    let mut changed = good_authority.clone();
    changed.commit_cursor = Some(CanonicalCommitCursor(21));

    assert_eq!(
        verify(&base, &changed, &good_watermarks),
        Err(VerifiedReadError::CommitCursorMismatch)
    );

    // Verified index generation.
    let mut changed = good_authority;
    changed.index_generation = Some(VerifiedIndexGeneration(5));

    assert_eq!(
        verify(&base, &changed, &good_watermarks),
        Err(VerifiedReadError::IndexGenerationMismatch)
    );
}

// E2E-09: missing or unknown authority must never admit a read.
#[test]
fn e2e_09_unknown_and_incomplete_authority_fail_closed() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let indexes = watermarks(&current);

    assert_eq!(
        verify(&current, &VerifiedReadAuthority::unknown(), &indexes),
        Err(VerifiedReadError::UnknownAuthority)
    );

    let mut missing = authority(&current);
    missing.knowledge = AuthorityKnowledge::Known;
    missing.index_generation = None;

    assert_eq!(
        verify(&current, &missing, &indexes),
        Err(VerifiedReadError::MissingIndexGeneration)
    );
}

// E2E-09: malformed identity and empty scopes are rejected.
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
        verify(&invalid, &authority(&invalid), &watermarks(&invalid)),
        Err(VerifiedReadError::EmptyScopes)
    );
}

// E2E-17: both FTS5 and Vector partitions are mandatory.
#[test]
fn e2e_17_both_fts5_and_vector_partitions_are_required() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let authority = authority(&current);
    let indexes = watermarks(&current);

    assert!(verify(&current, &authority, &indexes).is_ok());

    assert_eq!(
        verify(&current, &authority, &indexes[..1]),
        Err(VerifiedReadError::MissingVectorPartition)
    );

    assert_eq!(
        verify(&current, &authority, &indexes[1..]),
        Err(VerifiedReadError::MissingFts5Partition)
    );
}

// E2E-17: a gap in either partition rejects the entire read.
#[test]
fn e2e_17_gap_in_either_partition_rejects_read() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let authority = authority(&current);

    let mut indexes = watermarks(&current);
    indexes[0].has_gap = true;

    assert_eq!(
        verify(&current, &authority, &indexes),
        Err(VerifiedReadError::IndexGap)
    );

    let mut indexes = watermarks(&current);
    indexes[1].has_gap = true;

    assert_eq!(
        verify(&current, &authority, &indexes),
        Err(VerifiedReadError::IndexGap)
    );
}

// E2E-17: partitions must agree on their verified generation and
// authoritative watermarks.
#[test]
fn e2e_17_cross_partition_inconsistency_is_rejected() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let authority = authority(&current);

    let mut indexes = watermarks(&current);
    indexes[1].applied_through = CanonicalCommitCursor(21);

    assert_eq!(
        verify(&current, &authority, &indexes),
        Err(VerifiedReadError::CrossPartitionInconsistency)
    );

    let mut indexes = watermarks(&current);
    indexes[1].applied_fence_cursor = ForgetFenceCursor(11);

    assert_eq!(
        verify(&current, &authority, &indexes),
        Err(VerifiedReadError::CrossPartitionInconsistency)
    );
}

// E2E-17: duplicate partitions cannot override or shadow one another.
#[test]
fn e2e_17_duplicate_partition_is_rejected() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let authority = authority(&current);

    let mut indexes = watermarks(&current);
    indexes.push(indexes[0].clone());

    assert_eq!(
        verify(&current, &authority, &indexes),
        Err(VerifiedReadError::DuplicatePartition)
    );
}

// E2E-17: index generation is not interchangeable with cursor values.
#[test]
fn e2e_17_index_generation_mismatch_is_rejected() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let authority = authority(&current);

    let mut indexes = watermarks(&current);
    indexes[0].verified_generation = VerifiedIndexGeneration(2);

    assert_eq!(
        verify(&current, &authority, &indexes),
        Err(VerifiedReadError::PartitionGenerationMismatch)
    );
}

// Pipeline: the actual operation must not execute when admission fails.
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

// Pipeline: a verified context is supplied to an admitted operation.
#[test]
fn verified_read_pipeline_supplies_isolated_context() {
    let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
    let indexes = watermarks(&current);

    let result = verified_read_pipeline(&current, &authority(&current), &indexes, |context| {
        assert_eq!(context.isolation_key.principal, current.principal);
        assert_eq!(
            context.isolation_key.index_generation,
            VerifiedIndexGeneration(3)
        );
        assert_eq!(
            context.fts5_watermark.partition_kind,
            IndexPartitionKind::Fts5
        );
        assert_eq!(
            context.vector_watermark.partition_kind,
            IndexPartitionKind::Vector
        );
        Ok(42_u64)
    });

    assert_eq!(result, Ok(42));
}
