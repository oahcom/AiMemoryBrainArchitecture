//! Single-pass verified batch admission and suppression filtering.

use std::collections::BTreeSet;

use memory_domain::{
    BatchSealAuthority, BatchVerificationStamp, VerifiedCandidateBatch, VerifiedItemDigest,
};

use crate::{
    CandidateRecord, RuntimeSuppressionError, SuppressionAuthorityState, SuppressionCheckpoint,
    VerifiedReadContext, VerifiedReadError, VerifiedSuppressionError,
};

impl VerifiedItemDigest for CandidateRecord {
    fn verified_item_digest(&self) -> String {
        let fence = self
            .forget_fence_cursor
            .map(|cursor| cursor.value().to_string())
            .unwrap_or_else(|| "none".to_owned());
        format!(
            "memory_id={}:{}|version_id={}:{}|tenant_id={}:{}|scope_id={}:{}|commit_cursor={}|permission_epoch={}|forget_fence_cursor={}",
            self.memory_id.len(),
            self.memory_id,
            self.version_id.len(),
            self.version_id,
            self.tenant_id.len(),
            self.tenant_id,
            self.scope_id.len(),
            self.scope_id,
            self.canonical_cursor.value(),
            self.permission_epoch.value(),
            fence,
        )
    }
}

impl VerifiedReadContext {
    /// Admits and filters candidates in a single pass, returning a sealed
    /// [`VerifiedCandidateBatch<CandidateRecord>`].
    ///
    /// Hard eligibility fails closed for the entire batch before mutating
    /// `checkpoint`. Eligible candidates are deduplicated and filtered against
    /// `checkpoint` and `authority` in the same loop.
    pub fn admit_verified_batch(
        &self,
        candidates: &[CandidateRecord],
        checkpoint: &mut SuppressionCheckpoint,
        authority: &SuppressionAuthorityState,
        seal_authority: &BatchSealAuthority,
    ) -> Result<VerifiedCandidateBatch<CandidateRecord>, VerifiedSuppressionError> {
        let SuppressionAuthorityState::Current {
            active_fence_cursor,
            fenced_memory_ids,
            current_permission_epoch,
        } = authority
        else {
            return Err(VerifiedSuppressionError::Suppression(
                RuntimeSuppressionError::AuthorityIndeterminate,
            ));
        };

        let key = self.isolation_key();
        if *active_fence_cursor < key.fence_cursor
            || checkpoint
                .observed_fence_cursor
                .is_some_and(|observed| *active_fence_cursor < observed)
        {
            return Err(VerifiedSuppressionError::Suppression(
                RuntimeSuppressionError::CursorRegression,
            ));
        }

        let fenced: BTreeSet<&str> = fenced_memory_ids.iter().map(String::as_str).collect();
        let mut seen: BTreeSet<(&str, &str)> = BTreeSet::new();
        let mut admitted = Vec::with_capacity(candidates.len());
        let mut newly_suppressed = Vec::new();

        for candidate in candidates {
            let check = |err: VerifiedReadError| Err(VerifiedSuppressionError::VerifiedRead(err));
            if candidate.tenant_id.trim().is_empty() {
                return check(VerifiedReadError::CandidateMissingTenant);
            }
            if candidate.tenant_id != key.principal.tenant_id {
                return check(VerifiedReadError::CandidateTenantMismatch);
            }
            if candidate.canonical_cursor.value() > key.commit_cursor.value() {
                return check(VerifiedReadError::CandidateBeyondCommitCursor);
            }
            if !key.scopes.contains(&candidate.scope_id) {
                return check(VerifiedReadError::CandidateScopeNotAuthorized);
            }
            if candidate.permission_epoch != key.permission_epoch {
                return check(VerifiedReadError::CandidatePermissionEpochMismatch);
            }
            let Some(candidate_fence) = candidate.forget_fence_cursor else {
                return check(VerifiedReadError::CandidateMissingFenceCursor);
            };
            if candidate_fence.value() < key.fence_cursor.value() {
                return check(VerifiedReadError::CandidateFenceBehind);
            }
            if candidate_fence.value() > key.fence_cursor.value() {
                return check(VerifiedReadError::CandidateBeyondFenceCursor);
            }

            let suppressed = fenced.contains(candidate.memory_id.as_str())
                || checkpoint
                    .suppressed_memory_ids
                    .contains(&candidate.memory_id)
                || candidate.permission_epoch != *current_permission_epoch;
            if suppressed {
                newly_suppressed.push(candidate.memory_id.clone());
                continue;
            }
            if seen.insert((candidate.memory_id.as_str(), candidate.version_id.as_str())) {
                admitted.push(candidate.clone());
            }
        }

        checkpoint.observed_fence_cursor = Some(*active_fence_cursor);
        checkpoint.suppressed_memory_ids.extend(newly_suppressed);

        let stamp = BatchVerificationStamp::new(
            key.principal.tenant_id.clone(),
            key.permission_epoch,
            key.fence_cursor,
            key.commit_cursor,
        )
        .map_err(|_| VerifiedSuppressionError::VerifiedRead(VerifiedReadError::InvalidTenant))?;

        Ok(VerifiedCandidateBatch::seal(
            seal_authority,
            stamp,
            admitted,
        ))
    }
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeSet;

    use memory_domain::{BatchFreshnessError, BatchSealAuthority};

    use crate::{
        convert_persisted_watermarks, test_authority_for, CandidateRecord, CanonicalCommitCursor,
        ForgetFenceCursor, IndexPartitionKind, IndexWatermark, PermissionEpoch, ResolvedPrincipal,
        SuppressionAuthorityState, SuppressionCheckpoint, TrustedPartitionRegistry,
        VerifiedIndexGeneration, VerifiedReadContext, VerifiedReadError, VerifiedReadRequest,
        VerifiedSuppressionError,
    };

    const FTS5_ID: &str = "fts5-primary";
    const VECTOR_ID: &str = "vector-primary";

    struct StandardRegistry;

    impl TrustedPartitionRegistry for StandardRegistry {
        fn kind_for(&self, partition_id: &str) -> Option<IndexPartitionKind> {
            match partition_id {
                FTS5_ID => Some(IndexPartitionKind::Fts5),
                VECTOR_ID => Some(IndexPartitionKind::Vector),
                _ => None,
            }
        }
    }

    fn verified_context(epoch: u64, fence: u64, commit: u64) -> VerifiedReadContext {
        let req = VerifiedReadRequest::new(
            ResolvedPrincipal::new("alice", "tenant-a").unwrap(),
            BTreeSet::from(["memory:read".to_owned()]),
            PermissionEpoch::new(epoch),
            ForgetFenceCursor::new(fence),
            CanonicalCommitCursor::new(commit),
            VerifiedIndexGeneration(3),
        );
        let auth = test_authority_for(&req);
        let mk = |id: &str, kind| IndexWatermark {
            partition_id: id.to_owned(),
            partition_kind: kind,
            applied_through: CanonicalCommitCursor::new(commit),
            applied_fence_cursor: Some(ForgetFenceCursor::new(fence)),
            permission_epoch: Some(PermissionEpoch::new(epoch)),
            applied_lifecycle_cursor: None,
            index_generation: 0,
            schema_version: None,
            has_gap: false,
        };
        let raw = [
            mk(FTS5_ID, IndexPartitionKind::Fts5),
            mk(VECTOR_ID, IndexPartitionKind::Vector),
        ];
        let watermarks = convert_persisted_watermarks(&raw, &auth, &StandardRegistry).unwrap();
        VerifiedReadContext::verify_with_partitions(
            &req,
            &auth,
            &watermarks,
            (FTS5_ID, VECTOR_ID),
            &StandardRegistry,
        )
        .unwrap()
    }

    fn candidate(memory_id: &str, version_id: &str, tenant_id: &str) -> CandidateRecord {
        CandidateRecord {
            memory_id: memory_id.to_owned(),
            version_id: version_id.to_owned(),
            scope_id: "memory:read".to_owned(),
            tenant_id: tenant_id.to_owned(),
            canonical_cursor: CanonicalCommitCursor::new(20),
            forget_fence_cursor: Some(ForgetFenceCursor::new(10)),
            permission_epoch: PermissionEpoch::new(2),
        }
    }

    #[test]
    fn single_pass_admit_verified_batch_filters_suppressed_and_revalidates_freshness() {
        let ctx = verified_context(2, 10, 20);
        let mut checkpoint = SuppressionCheckpoint::default();
        let seal_authority = BatchSealAuthority::generate();
        let wrong_authority = BatchSealAuthority::generate();
        let authority = SuppressionAuthorityState::Current {
            active_fence_cursor: ForgetFenceCursor::new(10),
            fenced_memory_ids: vec!["m-fenced".to_owned()],
            current_permission_epoch: PermissionEpoch::new(2),
        };
        let candidates = vec![
            candidate("m-keep", "v1", "tenant-a"),
            candidate("m-keep", "v1", "tenant-a"),
            candidate("m-fenced", "v1", "tenant-a"),
        ];

        let batch = ctx
            .admit_verified_batch(&candidates, &mut checkpoint, &authority, &seal_authority)
            .unwrap();
        assert_eq!(batch.len(), 1);
        assert_eq!(batch.items()[0].memory_id, "m-keep");
        assert!(checkpoint.suppressed_memory_ids.contains("m-fenced"));
        assert_eq!(
            checkpoint.observed_fence_cursor,
            Some(ForgetFenceCursor::new(10))
        );

        assert_eq!(
            batch.revalidate_freshness(PermissionEpoch::new(2), ForgetFenceCursor::new(10)),
            Ok(())
        );
        assert_eq!(
            batch.revalidate_freshness(PermissionEpoch::new(3), ForgetFenceCursor::new(10)),
            Err(BatchFreshnessError::PermissionEpochStale {
                verified: PermissionEpoch::new(2),
                current: PermissionEpoch::new(3),
            })
        );
        assert_eq!(
            batch.revalidate_freshness(PermissionEpoch::new(2), ForgetFenceCursor::new(11)),
            Err(BatchFreshnessError::ForgetFenceStale {
                verified: ForgetFenceCursor::new(10),
                current: ForgetFenceCursor::new(11),
            })
        );
        assert_eq!(
            batch.clone().verify_and_unpack(
                &wrong_authority.verifier(),
                PermissionEpoch::new(2),
                ForgetFenceCursor::new(10),
            ),
            Err(BatchFreshnessError::InvalidSeal)
        );
        let (stamp, items) = batch
            .verify_and_unpack(
                &seal_authority.verifier(),
                PermissionEpoch::new(2),
                ForgetFenceCursor::new(10),
            )
            .unwrap();
        assert_eq!(stamp.tenant_id(), "tenant-a");
        assert_eq!(items.len(), 1);
        assert_eq!(items[0].memory_id, "m-keep");
    }

    #[test]
    fn single_pass_hard_eligibility_failure_leaves_checkpoint_untouched() {
        let ctx = verified_context(2, 10, 20);
        let mut checkpoint = SuppressionCheckpoint::default();
        let original = checkpoint.clone();
        let seal_authority = BatchSealAuthority::generate();
        let authority = SuppressionAuthorityState::Current {
            active_fence_cursor: ForgetFenceCursor::new(10),
            fenced_memory_ids: vec!["m-fenced".to_owned()],
            current_permission_epoch: PermissionEpoch::new(2),
        };
        let candidates = vec![
            candidate("m-fenced", "v1", "tenant-a"),
            candidate("m-foreign", "v1", "tenant-b"),
        ];

        let err = ctx
            .admit_verified_batch(&candidates, &mut checkpoint, &authority, &seal_authority)
            .unwrap_err();
        assert_eq!(
            err,
            VerifiedSuppressionError::VerifiedRead(VerifiedReadError::CandidateTenantMismatch)
        );
        assert_eq!(checkpoint, original);
    }

    #[test]
    fn cold_start_lagging_authority_cursor_is_rejected_without_mutating_checkpoint() {
        let ctx = verified_context(2, 10, 20);
        let mut checkpoint = SuppressionCheckpoint::default();
        assert_eq!(checkpoint.observed_fence_cursor, None);
        let original = checkpoint.clone();
        let seal_authority = BatchSealAuthority::generate();
        let authority = SuppressionAuthorityState::Current {
            active_fence_cursor: ForgetFenceCursor::new(9),
            fenced_memory_ids: vec!["m-fenced".to_owned()],
            current_permission_epoch: PermissionEpoch::new(2),
        };
        let candidates = vec![candidate("m-keep", "v1", "tenant-a")];

        let err = ctx
            .admit_verified_batch(&candidates, &mut checkpoint, &authority, &seal_authority)
            .unwrap_err();
        assert_eq!(
            err,
            VerifiedSuppressionError::Suppression(crate::RuntimeSuppressionError::CursorRegression)
        );
        assert_eq!(checkpoint.observed_fence_cursor, None);
        assert_eq!(checkpoint, original);
    }
}
