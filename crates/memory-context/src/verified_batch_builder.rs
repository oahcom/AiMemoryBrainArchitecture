//! Type-gated context builder accepting only a sealed [`VerifiedCandidateBatch`].

use memory_domain::{
    BatchSealAuthority, ForgetFenceCursor, OpaqueId, PermissionEpoch, VerifiedCandidateBatch,
    VerifiedItemDigest,
};

use crate::{
    build_context_with_selection, ContextBudget, ContextBuildOutcome, ContextCandidate,
    ContextError, ContextIdentity,
};

impl VerifiedItemDigest for ContextCandidate {
    fn verified_item_digest(&self) -> String {
        let scopes = self
            .scope_refs
            .iter()
            .map(|scope| {
                format!(
                    "{:?}:{}:{}",
                    scope.scope_kind,
                    scope.scope_id.as_str(),
                    scope.namespace_key
                )
            })
            .collect::<Vec<_>>()
            .join(",");
        let sources = self
            .source_refs
            .iter()
            .map(OpaqueId::as_str)
            .collect::<Vec<_>>()
            .join(",");
        let evidence = self
            .evidence_refs
            .iter()
            .map(OpaqueId::as_str)
            .collect::<Vec<_>>()
            .join(",");
        let qualifiers = self.epistemic_qualifiers.join(",");
        format!(
            "entry_id={}:{}|memory_id={}:{}|version_id={}:{}|lifecycle={:?}|tier={:?}|priority={}|taint={:?}|scopes={}:{}|sources={}:{}|evidence={}:{}|qualifiers={}:{}|activation_reason={}:{}|content_hash={}:{}|content={}:{}",
            self.entry_id.as_str().len(),
            self.entry_id.as_str(),
            self.memory_id.as_str().len(),
            self.memory_id.as_str(),
            self.memory_version_id.as_str().len(),
            self.memory_version_id.as_str(),
            self.memory_lifecycle,
            self.tier,
            self.priority,
            self.taint,
            scopes.len(),
            scopes,
            sources.len(),
            sources,
            evidence.len(),
            evidence,
            qualifiers.len(),
            qualifiers,
            self.activation_reason.len(),
            self.activation_reason,
            self.content_hash.len(),
            self.content_hash,
            self.rendered_content.len(),
            self.rendered_content,
        )
    }
}

/// Type-gated context builder accepting only a sealed [`VerifiedCandidateBatch`].
///
/// Verifies the authority-bound seal tag and revalidates revocation epoch and
/// forget-fence freshness in O(1) before any candidate validation, budget
/// selection, or rendering runs. Forged or stale batches fail closed immediately.
pub fn build_context_from_verified_batch(
    identity: ContextIdentity,
    context_version: u64,
    budget: ContextBudget,
    batch: VerifiedCandidateBatch<ContextCandidate>,
    seal_authority: &BatchSealAuthority,
    current_epoch: PermissionEpoch,
    current_fence: ForgetFenceCursor,
) -> Result<ContextBuildOutcome, ContextError> {
    let (_stamp, items) = batch
        .verify_and_unpack(seal_authority, current_epoch, current_fence)
        .map_err(ContextError::BatchFreshness)?;

    build_context_with_selection(identity, context_version, budget, items)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{content_hash_for, ContextTier};
    use memory_domain::{
        BatchFreshnessError, BatchVerificationStamp, CanonicalCommitCursor, MemoryLifecycle,
        ScopeKind, ScopeRef, TaintSet,
    };

    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }

    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: id("scope-user-1"),
            scope_kind: ScopeKind::User,
            namespace_key: "user:1".into(),
        }
    }

    fn identity() -> ContextIdentity {
        ContextIdentity {
            context_id: id("ctx-1"),
            scope_refs: vec![scope()],
            agent_id: id("agent-1"),
            agent_instance_id: id("agent-instance-1"),
            session_id: id("session-1"),
            task_id: Some(id("task-1")),
            environment_id: None,
            purpose: "task-working-context".into(),
            schema_version: "1".into(),
        }
    }

    fn candidate(entry: &str, tier: ContextTier, priority: i32, content: &str) -> ContextCandidate {
        ContextCandidate {
            entry_id: id(entry),
            memory_id: id(&format!("memory-{entry}")),
            memory_version_id: id(&format!("version-{entry}")),
            memory_lifecycle: MemoryLifecycle::Active,
            scope_refs: vec![scope()],
            tier,
            priority,
            activation_reason: "direct task relevance".into(),
            rendered_content: content.into(),
            source_refs: vec![id(&format!("source-{entry}"))],
            evidence_refs: vec![],
            epistemic_qualifiers: vec!["reported".into()],
            content_hash: content_hash_for(content),
            taint: TaintSet::clean(),
        }
    }

    fn budget() -> ContextBudget {
        ContextBudget { max_entries: 8, max_rendered_bytes: 1024 }
    }

    fn stamp(epoch: PermissionEpoch, fence: ForgetFenceCursor) -> BatchVerificationStamp {
        BatchVerificationStamp::new("tenant-1", epoch, fence, CanonicalCommitCursor::new(100)).unwrap()
    }

    #[test]
    fn build_context_from_verified_batch_succeeds_for_fresh_batch() {
        let seal_authority = BatchSealAuthority::generate();
        let (epoch, fence) = (PermissionEpoch::new(5), ForgetFenceCursor::new(12));
        let candidates = vec![
            candidate("b", ContextTier::P1, 2, "second"),
            candidate("a", ContextTier::P0, 1, "first"),
        ];
        let batch = VerifiedCandidateBatch::seal(&seal_authority, stamp(epoch, fence), candidates.clone());
        let outcome = build_context_from_verified_batch(
            identity(), 3, budget(), batch, &seal_authority, epoch, fence,
        ).unwrap();
        let expected = build_context_with_selection(identity(), 3, budget(), candidates).unwrap();
        assert_eq!(outcome, expected);
        assert_eq!(outcome.snapshot.context_version, 3);
        assert_eq!(outcome.snapshot.entries.len(), 2);
        assert_eq!(outcome.snapshot.entries[0].entry_id, id("a"));
    }

    #[test]
    fn build_context_from_verified_batch_fails_closed_on_epoch_drift() {
        let seal_authority = BatchSealAuthority::generate();
        let (verified_epoch, current_epoch) = (PermissionEpoch::new(5), PermissionEpoch::new(6));
        let fence = ForgetFenceCursor::new(12);
        let batch = VerifiedCandidateBatch::seal(
            &seal_authority,
            stamp(verified_epoch, fence),
            vec![candidate("a", ContextTier::P0, 1, "ok")],
        );
        let invalid_budget = ContextBudget { max_entries: 0, max_rendered_bytes: 0 };
        let err = build_context_from_verified_batch(
            identity(), 1, invalid_budget, batch, &seal_authority, current_epoch, fence,
        ).unwrap_err();
        assert_eq!(err, ContextError::BatchFreshness(BatchFreshnessError::PermissionEpochStale {
            verified: verified_epoch, current: current_epoch,
        }));
    }

    #[test]
    fn build_context_from_verified_batch_fails_closed_on_forget_fence_drift() {
        let seal_authority = BatchSealAuthority::generate();
        let epoch = PermissionEpoch::new(5);
        let (verified_fence, current_fence) = (ForgetFenceCursor::new(12), ForgetFenceCursor::new(13));
        let batch = VerifiedCandidateBatch::seal(
            &seal_authority,
            stamp(epoch, verified_fence),
            vec![candidate("a", ContextTier::P0, 1, "ok")],
        );
        let err = build_context_from_verified_batch(
            identity(), 0, budget(), batch, &seal_authority, epoch, current_fence,
        ).unwrap_err();
        assert_eq!(err, ContextError::BatchFreshness(BatchFreshnessError::ForgetFenceStale {
            verified: verified_fence, current: current_fence,
        }));
    }

    #[test]
    fn build_context_from_verified_batch_fails_closed_on_forged_seal_authority() {
        let trusted_authority = BatchSealAuthority::generate();
        let forged_authority = BatchSealAuthority::generate();
        let (epoch, fence) = (PermissionEpoch::new(5), ForgetFenceCursor::new(12));
        let forged_batch = VerifiedCandidateBatch::seal(
            &forged_authority,
            stamp(epoch, fence),
            vec![candidate("a", ContextTier::P0, 1, "forged")],
        );
        let invalid_budget = ContextBudget { max_entries: 0, max_rendered_bytes: 0 };
        let err = build_context_from_verified_batch(
            identity(), 0, invalid_budget, forged_batch, &trusted_authority, epoch, fence,
        ).unwrap_err();
        assert_eq!(err, ContextError::BatchFreshness(BatchFreshnessError::InvalidSeal));
    }
}
