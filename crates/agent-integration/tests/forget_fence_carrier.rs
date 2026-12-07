use agent_integration::{
    AdapterError, ApplyOutcome, DeliveryPayload, ForgetFenceCurrentnessCarrier,
};
use memory_context::{
    build_context, ContextBudget, ContextCandidate, ContextIdentity, ContextTier,
};
use memory_domain::{MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef, TaintSet};

fn sample_payload() -> DeliveryPayload {
    let scope = ScopeRef {
        scope_kind: ScopeKind::User,
        scope_id: OpaqueId::new("ws-1").unwrap(),
        namespace_key: "user:ws-1".to_string(),
    };
    let identity = ContextIdentity {
        context_id: OpaqueId::new("ctx-1").unwrap(),
        scope_refs: vec![scope.clone()],
        agent_id: OpaqueId::new("agent-1").unwrap(),
        agent_instance_id: OpaqueId::new("agent-inst-1").unwrap(),
        session_id: OpaqueId::new("sess-1").unwrap(),
        task_id: None,
        environment_id: None,
        purpose: "test".to_string(),
        schema_version: "1.0.0".to_string(),
    };
    let candidate = ContextCandidate {
        entry_id: OpaqueId::new("entry-1").unwrap(),
        memory_id: OpaqueId::new("mem-1").unwrap(),
        memory_version_id: OpaqueId::new("mv-1").unwrap(),
        memory_lifecycle: MemoryLifecycle::Active,
        scope_refs: vec![scope],
        tier: ContextTier::P0,
        priority: 10,
        activation_reason: "relevant".to_string(),
        rendered_content: "hello context".to_string(),
        source_refs: vec![OpaqueId::new("src-1").unwrap()],
        evidence_refs: vec![OpaqueId::new("ev-1").unwrap()],
        epistemic_qualifiers: vec![],
        content_hash: "ignored".to_string(),
        taint: TaintSet::clean(),
    };
    let budget = ContextBudget {
        max_entries: 10,
        max_rendered_bytes: 1024,
    };
    let snapshot = build_context(identity, 1, budget, vec![candidate]).unwrap();
    DeliveryPayload::from_snapshot(&snapshot).unwrap()
}

fn valid_carrier(ns: &str, high_water: u64) -> ForgetFenceCurrentnessCarrier {
    ForgetFenceCurrentnessCarrier {
        forget_fence_currentness_proof_ref: "d-proof-1".to_string(),
        forget_fence_currentness_proof_digest: "abcdef0123456789abcdef0123456789".to_string(),
        forget_fence_namespace_ref: ns.to_string(),
        forget_fence_generation_high_water: high_water,
    }
}

#[test]
fn delivery_payload_without_carrier_fails_closed() {
    let payload = sample_payload();
    assert!(payload.forget_fence_currentness().is_none());
    let err = payload
        .require_forget_fence_currentness("ns:ws-1", 5)
        .unwrap_err();
    assert_eq!(
        err,
        AdapterError::ForgetFenceNotCurrent {
            observed_generation: 0,
            current_generation: 5,
        }
    );
}

#[test]
fn delivery_payload_with_valid_carrier_and_matching_namespace_passes() {
    let payload = sample_payload()
        .with_forget_fence_currentness(valid_carrier("ns:ws-1", 7))
        .unwrap();
    let carrier = payload
        .require_forget_fence_currentness("ns:ws-1", 7)
        .unwrap();
    assert_eq!(carrier.forget_fence_generation_high_water, 7);
    assert_eq!(carrier.forget_fence_namespace_ref, "ns:ws-1");
}

#[test]
fn delivery_payload_rejects_cross_namespace_stale_future_and_malformed_carrier() {
    // 1. Malformed carrier (short digest)
    let mut bad = valid_carrier("ns:ws-1", 7);
    bad.forget_fence_currentness_proof_digest = "short".to_string();
    assert!(matches!(
        sample_payload().with_forget_fence_currentness(bad),
        Err(AdapterError::InvalidCurrentnessWitness { .. })
    ));

    let payload = sample_payload()
        .with_forget_fence_currentness(valid_carrier("ns:ws-1", 7))
        .unwrap();

    // 2. Cross-namespace replay rejected fail-closed
    assert_eq!(
        payload.require_forget_fence_currentness("ns:other-tenant", 7),
        Err(AdapterError::ForgetFenceNotCurrent {
            observed_generation: 7,
            current_generation: 7,
        })
    );

    // 3. Stale generation rejected fail-closed
    assert_eq!(
        payload.require_forget_fence_currentness("ns:ws-1", 8),
        Err(AdapterError::ForgetFenceNotCurrent {
            observed_generation: 7,
            current_generation: 8,
        })
    );

    // 4. Unknown future generation rejected fail-closed
    assert_eq!(
        payload.require_forget_fence_currentness("ns:ws-1", 6),
        Err(AdapterError::ForgetFenceNotCurrent {
            observed_generation: 7,
            current_generation: 6,
        })
    );
}

#[test]
fn adapter_apply_outcome_is_never_authoritative_g_applied() {
    for outcome in [
        ApplyOutcome::Applied,
        ApplyOutcome::AlreadyApplied,
        ApplyOutcome::MaterializedLocally,
        ApplyOutcome::AlreadyMaterializedLocally,
    ] {
        assert!(!outcome.is_authoritative_g_applied());
    }
}
