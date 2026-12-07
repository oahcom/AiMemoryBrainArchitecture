use memory_runtime::*;

fn candidate(memory: &str, version: &str, scope: &str, epoch: u64) -> CandidateRecord {
    CandidateRecord {
        memory_id: memory.into(),
        version_id: version.into(),
        scope_id: scope.into(),
        tenant_id: "tenant-a".into(),
        canonical_cursor: CanonicalCommitCursor::new(10),
        forget_fence_cursor: None,
        permission_epoch: PermissionEpoch::new(epoch),
    }
}

fn filter() -> RetrievalScopeFilter {
    RetrievalScopeFilter {
        trusted_scopes: vec!["trusted".into()],
        principal_id: "principal-1".into(),
        required_cursor: CanonicalCommitCursor::new(5),
    }
}

fn watermark(gap: bool, cursor: u64) -> IndexWatermark {
    let mut watermark = IndexWatermark::new(
        "partition-1",
        IndexPartitionKind::Fts5,
        CanonicalCommitCursor::new(cursor),
        0,
        gap,
    );
    watermark.applied_fence_cursor = Some(ForgetFenceCursor::new(cursor));
    watermark.permission_epoch = Some(PermissionEpoch::new(0));
    watermark
}

fn authority(fence: u64, fenced: &[&str], epoch: u64) -> SuppressionAuthorityState {
    SuppressionAuthorityState::Current {
        active_fence_cursor: ForgetFenceCursor::new(fence),
        fenced_memory_ids: fenced.iter().map(|s| (*s).into()).collect(),
        current_permission_epoch: PermissionEpoch::new(epoch),
    }
}

fn generated(records: &[CandidateRecord]) -> CandidateBatch {
    candidate_generation(&filter(), &watermark(false, 10), records).unwrap()
}

#[test]
fn happy_path_emits_authorized_unfenced_candidates() {
    let mut checkpoint = SuppressionCheckpoint::default();
    let batch = generated(&[candidate("m1", "v1", "trusted", 2)]);
    let checked =
        apply_suppression_checkpoint(batch, &mut checkpoint, &authority(1, &[], 2)).unwrap();
    assert_eq!(
        emit_results(checked, &checkpoint, &authority(1, &[], 2))
            .unwrap()
            .len(),
        1
    );
}

#[test]
fn scope_predicate_drops_out_of_scope_candidates() {
    let batch = generated(&[
        candidate("m1", "v1", "trusted", 2),
        candidate("m2", "v1", "other", 2),
    ]);
    assert_eq!(batch.candidates.len(), 1);
    assert_eq!(batch.candidates[0].memory_id, "m1");
}

#[test]
fn empty_principal_and_empty_scopes_fail_closed() {
    let mut f = filter();
    f.principal_id.clear();
    assert_eq!(
        candidate_generation(&f, &watermark(false, 10), &[]),
        Err(RuntimeSuppressionError::EmptyPrincipal)
    );
    f = filter();
    f.trusted_scopes.clear();
    assert_eq!(
        candidate_generation(&f, &watermark(false, 10), &[]),
        Err(RuntimeSuppressionError::EmptyTrustedScopes)
    );
}

#[test]
fn watermark_gap_fails_closed() {
    assert_eq!(
        candidate_generation(&filter(), &watermark(true, 10), &[]),
        Err(RuntimeSuppressionError::IndexGap)
    );
}

#[test]
fn watermark_with_unreported_fence_fails_closed_as_unknown_gap_state() {
    let unknown = IndexWatermark::new(
        "partition-1",
        IndexPartitionKind::Fts5,
        CanonicalCommitCursor::new(10),
        0,
        false,
    );
    assert_eq!(
        candidate_generation(&filter(), &unknown, &[]),
        Err(RuntimeSuppressionError::IndexGapUnknown)
    );
}

#[test]
fn watermark_lag_fails_closed() {
    assert_eq!(
        candidate_generation(&filter(), &watermark(false, 4), &[]),
        Err(RuntimeSuppressionError::IndexStale)
    );
}

#[test]
fn exact_pair_dedup_preserves_distinct_versions() {
    let batch = generated(&[
        candidate("m1", "v1", "trusted", 2),
        candidate("m1", "v1", "trusted", 2),
        candidate("m1", "v2", "trusted", 2),
    ]);
    assert_eq!(batch.candidates.len(), 2);
}

#[test]
fn unknown_checkpoint_authority_fails_closed() {
    let mut checkpoint = SuppressionCheckpoint::default();
    assert_eq!(
        apply_suppression_checkpoint(
            generated(&[candidate("m1", "v1", "trusted", 2)]),
            &mut checkpoint,
            &SuppressionAuthorityState::Unknown
        ),
        Err(RuntimeSuppressionError::AuthorityIndeterminate)
    );
}

#[test]
fn unknown_final_authority_fails_closed() {
    assert_eq!(
        emit_results(
            CheckedBatch { candidates: vec![] },
            &SuppressionCheckpoint::default(),
            &SuppressionAuthorityState::Unknown
        ),
        Err(RuntimeSuppressionError::AuthorityIndeterminate)
    );
}

#[test]
fn fenced_memory_is_suppressed_and_recorded() {
    let mut checkpoint = SuppressionCheckpoint::default();
    let checked = apply_suppression_checkpoint(
        generated(&[candidate("m1", "v1", "trusted", 2)]),
        &mut checkpoint,
        &authority(1, &["m1"], 2),
    )
    .unwrap();
    assert!(checked.candidates.is_empty());
    assert!(checkpoint.suppressed_memory_ids.contains("m1"));
}

#[test]
fn suppression_is_monotonic_when_fence_list_omits_memory() {
    let mut checkpoint = SuppressionCheckpoint::default();
    apply_suppression_checkpoint(
        generated(&[candidate("m1", "v1", "trusted", 2)]),
        &mut checkpoint,
        &authority(1, &["m1"], 2),
    )
    .unwrap();
    let checked = apply_suppression_checkpoint(
        generated(&[candidate("m1", "v2", "trusted", 2)]),
        &mut checkpoint,
        &authority(2, &[], 2),
    )
    .unwrap();
    assert!(checked.candidates.is_empty());
}

#[test]
fn suppression_is_idempotent() {
    let mut checkpoint = SuppressionCheckpoint::default();
    let records = [candidate("m1", "v1", "trusted", 2)];
    let first = apply_suppression_checkpoint(
        generated(&records),
        &mut checkpoint,
        &authority(1, &["m1"], 2),
    )
    .unwrap();
    let saved = checkpoint.clone();
    let second = apply_suppression_checkpoint(
        generated(&records),
        &mut checkpoint,
        &authority(1, &["m1"], 2),
    )
    .unwrap();
    assert_eq!(first, second);
    assert_eq!(checkpoint, saved);
}

#[test]
fn advanced_permission_epoch_keeps_historical_candidates_without_checkpoint_pollution() {
    let mut checkpoint = SuppressionCheckpoint::default();
    let historical = candidate("m1", "v1", "trusted", 1);
    let future = candidate("m2", "v1", "trusted", 3);

    let checked = apply_suppression_checkpoint(
        generated(&[historical.clone(), future]),
        &mut checkpoint,
        &authority(1, &[], 2),
    )
    .unwrap();
    assert_eq!(checked.candidates, vec![historical.clone()]);
    assert!(
        checkpoint.suppressed_memory_ids.is_empty(),
        "epoch differences must never pollute permanent forget suppression"
    );

    let emitted = emit_results(checked, &checkpoint, &authority(1, &[], 2)).unwrap();
    assert_eq!(emitted, vec![historical]);
}

#[test]
fn live_authorizer_denial_and_error_fail_closed_without_polluting_checkpoint() {
    let mut checkpoint = SuppressionCheckpoint::default();
    let historical = candidate("m1", "v1", "trusted", 1);

    // Live Owner I error fails closed without mutating the checkpoint.
    let err = apply_suppression_checkpoint_with_authorizer(
        generated(std::slice::from_ref(&historical)),
        &mut checkpoint,
        &authority(1, &[], 2),
        |_, _| Err(RuntimeSuppressionError::AuthorityIndeterminate),
    );
    assert_eq!(err, Err(RuntimeSuppressionError::AuthorityIndeterminate));
    assert_eq!(checkpoint, SuppressionCheckpoint::default());

    // Live Owner I revocation (Ok(false)) drops the candidate for this read
    // only and never records it in permanent ForgetFence suppression.
    let revoked = apply_suppression_checkpoint_with_authorizer(
        generated(std::slice::from_ref(&historical)),
        &mut checkpoint,
        &authority(1, &[], 2),
        |_, _| Ok(false),
    )
    .unwrap();
    assert!(revoked.candidates.is_empty());
    assert!(!checkpoint.suppressed_memory_ids.contains("m1"));

    // Once Owner I restores access, the historical candidate is visible again.
    let restored = apply_suppression_checkpoint_with_authorizer(
        generated(std::slice::from_ref(&historical)),
        &mut checkpoint,
        &authority(1, &[], 3),
        |_, _| Ok(true),
    )
    .unwrap();
    assert_eq!(restored.candidates, vec![historical.clone()]);

    // Live Owner I error at emit_results fails closed too.
    assert_eq!(
        emit_results_with_authorizer(
            restored.clone(),
            &checkpoint,
            &authority(1, &[], 3),
            |_, _| Err(RuntimeSuppressionError::AuthorityIndeterminate),
        ),
        Err(RuntimeSuppressionError::AuthorityIndeterminate)
    );

    // Live Owner I revocation at emit_results drops only for that handoff.
    assert!(emit_results_with_authorizer(
        restored.clone(),
        &checkpoint,
        &authority(1, &[], 3),
        |_, _| Ok(false),
    )
    .unwrap()
    .is_empty());
    assert_eq!(
        emit_results_with_authorizer(restored, &checkpoint, &authority(1, &[], 3), |_, _| {
            Ok(true)
        })
        .unwrap(),
        vec![historical]
    );
}

#[test]
fn final_handoff_rechecks_advanced_fence_epoch_and_regression() {
    let mut checkpoint = SuppressionCheckpoint::default();
    let m1 = candidate("m1", "v1", "trusted", 2);
    let m2 = candidate("m2", "v1", "trusted", 2);
    let checked = apply_suppression_checkpoint(
        generated(&[m1, m2.clone()]),
        &mut checkpoint,
        &authority(1, &[], 2),
    )
    .unwrap();
    // m1 is fenced at handoff; m2 (historical epoch 2 <= 3) stays eligible
    // until live Owner I denies it.
    let output = emit_results(checked.clone(), &checkpoint, &authority(2, &["m1"], 3)).unwrap();
    assert_eq!(output, vec![m2]);
    let revoked = emit_results_with_authorizer(
        checked.clone(),
        &checkpoint,
        &authority(2, &["m1"], 3),
        |_, _| Ok(false),
    )
    .unwrap();
    assert!(revoked.is_empty());
    assert_eq!(
        emit_results(checked, &checkpoint, &authority(0, &[], 2)),
        Err(RuntimeSuppressionError::CursorRegression)
    );
}
