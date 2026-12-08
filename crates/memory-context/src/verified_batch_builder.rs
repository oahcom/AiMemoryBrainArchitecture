//! Type-gated context builder accepting only a sealed [`VerifiedCandidateBatch`].

use memory_domain::{
    BatchSealVerifier, ForgetFenceCursor, OpaqueId, PermissionEpoch, VerifiedCandidateBatch,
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

/// Composition-root context builder holding an immutable verification-only
/// [`BatchSealVerifier`] and bound `expected_tenant`. Callers cannot supply an
/// ad-hoc authority or cross-tenant batch at call time.
#[derive(Clone, Debug)]
pub struct VerifiedContextBuilder {
    verifier: BatchSealVerifier,
    expected_tenant: String,
}

impl VerifiedContextBuilder {
    pub fn new(verifier: BatchSealVerifier, expected_tenant: impl Into<String>) -> Self {
        Self {
            verifier,
            expected_tenant: expected_tenant.into(),
        }
    }

    pub fn build_context(
        &self,
        identity: ContextIdentity,
        context_version: u64,
        budget: ContextBudget,
        batch: VerifiedCandidateBatch<ContextCandidate>,
        current_epoch: PermissionEpoch,
        current_fence: ForgetFenceCursor,
    ) -> Result<ContextBuildOutcome, ContextError> {
        build_context_from_verified_batch(
            identity,
            context_version,
            budget,
            batch,
            &self.verifier,
            &self.expected_tenant,
            current_epoch,
            current_fence,
        )
    }
}

/// Type-gated context builder accepting only a sealed [`VerifiedCandidateBatch`].
///
/// Verifies the verifier-bound seal tag, revalidates revocation epoch and
/// forget-fence freshness in O(1), and enforces `stamp.tenant_id() == expected_tenant`
/// before any candidate validation, budget selection, or rendering runs.
// Mirrors the public builder inputs one-for-one; bundling them into a struct
// would only move the same arguments one level down.
#[allow(clippy::too_many_arguments)]
fn build_context_from_verified_batch(
    identity: ContextIdentity,
    context_version: u64,
    budget: ContextBudget,
    batch: VerifiedCandidateBatch<ContextCandidate>,
    seal_verifier: &BatchSealVerifier,
    expected_tenant: &str,
    current_epoch: PermissionEpoch,
    current_fence: ForgetFenceCursor,
) -> Result<ContextBuildOutcome, ContextError> {
    let (stamp, items) = batch
        .verify_and_unpack(seal_verifier, current_epoch, current_fence)
        .map_err(ContextError::BatchFreshness)?;
    if expected_tenant.trim().is_empty() || stamp.tenant_id() != expected_tenant {
        return Err(ContextError::ContextMismatch);
    }

    build_context_with_selection(identity, context_version, budget, items)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{content_hash_for, ContextTier};
    use memory_domain::{
        BatchFreshnessError, BatchSealAuthority, BatchVerificationStamp, CanonicalCommitCursor,
        MemoryLifecycle, ScopeKind, ScopeRef, TaintSet,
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
        ContextBudget {
            max_entries: 8,
            max_rendered_bytes: 1024,
        }
    }

    fn stamp(epoch: PermissionEpoch, fence: ForgetFenceCursor) -> BatchVerificationStamp {
        BatchVerificationStamp::new("tenant-1", epoch, fence, CanonicalCommitCursor::new(100))
            .unwrap()
    }

    #[test]
    fn build_context_from_verified_batch_succeeds_for_fresh_batch() {
        let seal_authority = BatchSealAuthority::generate();
        let verifier = seal_authority.verifier();
        let (epoch, fence) = (PermissionEpoch::new(5), ForgetFenceCursor::new(12));
        let candidates = vec![
            candidate("b", ContextTier::P1, 2, "second"),
            candidate("a", ContextTier::P0, 1, "first"),
        ];
        let batch =
            VerifiedCandidateBatch::seal(&seal_authority, stamp(epoch, fence), candidates.clone());
        let outcome = build_context_from_verified_batch(
            identity(),
            3,
            budget(),
            batch,
            &verifier,
            "tenant-1",
            epoch,
            fence,
        )
        .unwrap();
        let expected = build_context_with_selection(identity(), 3, budget(), candidates).unwrap();
        assert_eq!(outcome, expected);
        assert_eq!(outcome.snapshot.context_version, 3);
        assert_eq!(outcome.snapshot.entries.len(), 2);
        assert_eq!(outcome.snapshot.entries[0].entry_id, id("a"));
    }

    #[test]
    fn build_context_from_verified_batch_fails_closed_on_epoch_drift() {
        let seal_authority = BatchSealAuthority::generate();
        let verifier = seal_authority.verifier();
        let (verified_epoch, current_epoch) = (PermissionEpoch::new(5), PermissionEpoch::new(6));
        let fence = ForgetFenceCursor::new(12);
        let batch = VerifiedCandidateBatch::seal(
            &seal_authority,
            stamp(verified_epoch, fence),
            vec![candidate("a", ContextTier::P0, 1, "ok")],
        );
        let invalid_budget = ContextBudget {
            max_entries: 0,
            max_rendered_bytes: 0,
        };
        let err = build_context_from_verified_batch(
            identity(),
            1,
            invalid_budget,
            batch,
            &verifier,
            "tenant-1",
            current_epoch,
            fence,
        )
        .unwrap_err();
        assert_eq!(
            err,
            ContextError::BatchFreshness(BatchFreshnessError::PermissionEpochStale {
                verified: verified_epoch,
                current: current_epoch,
            })
        );
    }

    #[test]
    fn build_context_from_verified_batch_fails_closed_on_forget_fence_drift() {
        let seal_authority = BatchSealAuthority::generate();
        let verifier = seal_authority.verifier();
        let epoch = PermissionEpoch::new(5);
        let (verified_fence, current_fence) =
            (ForgetFenceCursor::new(12), ForgetFenceCursor::new(13));
        let batch = VerifiedCandidateBatch::seal(
            &seal_authority,
            stamp(epoch, verified_fence),
            vec![candidate("a", ContextTier::P0, 1, "ok")],
        );
        let err = build_context_from_verified_batch(
            identity(),
            0,
            budget(),
            batch,
            &verifier,
            "tenant-1",
            epoch,
            current_fence,
        )
        .unwrap_err();
        assert_eq!(
            err,
            ContextError::BatchFreshness(BatchFreshnessError::ForgetFenceStale {
                verified: verified_fence,
                current: current_fence,
            })
        );
    }

    #[test]
    fn build_context_from_verified_batch_fails_closed_on_forged_seal_authority() {
        let trusted_authority = BatchSealAuthority::generate();
        let forged_authority = BatchSealAuthority::generate();
        let trusted_verifier = trusted_authority.verifier();
        let (epoch, fence) = (PermissionEpoch::new(5), ForgetFenceCursor::new(12));
        let forged_batch = VerifiedCandidateBatch::seal(
            &forged_authority,
            stamp(epoch, fence),
            vec![candidate("a", ContextTier::P0, 1, "forged")],
        );
        let invalid_budget = ContextBudget {
            max_entries: 0,
            max_rendered_bytes: 0,
        };
        let err = build_context_from_verified_batch(
            identity(),
            0,
            invalid_budget,
            forged_batch,
            &trusted_verifier,
            "tenant-1",
            epoch,
            fence,
        )
        .unwrap_err();
        assert_eq!(
            err,
            ContextError::BatchFreshness(BatchFreshnessError::InvalidSeal)
        );
    }

    #[test]
    fn verified_context_builder_accepts_trusted_and_rejects_forged_authority_batch() {
        let trusted_authority = BatchSealAuthority::generate();
        let forged_authority = BatchSealAuthority::generate();
        let builder = VerifiedContextBuilder::new(trusted_authority.verifier(), "tenant-1");
        let (epoch, fence) = (PermissionEpoch::new(5), ForgetFenceCursor::new(12));

        let forged_batch = VerifiedCandidateBatch::seal(
            &forged_authority,
            stamp(epoch, fence),
            vec![candidate("a", ContextTier::P0, 1, "forged")],
        );
        let err = builder
            .build_context(identity(), 1, budget(), forged_batch, epoch, fence)
            .unwrap_err();
        assert_eq!(
            err,
            ContextError::BatchFreshness(BatchFreshnessError::InvalidSeal)
        );

        let trusted_batch = VerifiedCandidateBatch::seal(
            &trusted_authority,
            stamp(epoch, fence),
            vec![candidate("a", ContextTier::P0, 1, "trusted")],
        );
        let outcome = builder
            .build_context(identity(), 1, budget(), trusted_batch, epoch, fence)
            .unwrap();
        assert_eq!(outcome.snapshot.entries.len(), 1);
        assert_eq!(outcome.snapshot.entries[0].rendered_content, "trusted");
    }

    #[test]
    fn verified_context_builder_fails_closed_on_cross_tenant_batch() {
        let authority = BatchSealAuthority::generate();
        let builder_b = VerifiedContextBuilder::new(authority.verifier(), "tenant-b");
        let (epoch, fence) = (PermissionEpoch::new(5), ForgetFenceCursor::new(12));
        let stamp_a =
            BatchVerificationStamp::new("tenant-a", epoch, fence, CanonicalCommitCursor::new(100))
                .unwrap();
        let batch_a = VerifiedCandidateBatch::seal(
            &authority,
            stamp_a,
            vec![candidate("a", ContextTier::P0, 1, "tenant-a-secret")],
        );

        let err = builder_b
            .build_context(identity(), 1, budget(), batch_a, epoch, fence)
            .unwrap_err();
        assert_eq!(err, ContextError::ContextMismatch);
    }
}
