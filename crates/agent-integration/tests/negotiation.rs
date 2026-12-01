use agent_integration::negotiation::{
    AcknowledgementStatus, ConformanceEvidence, HandshakeState, MessageId, NegotiationRegistry,
    NegotiationRequest, RejectionCode, RejectionReason, MESSAGE_ID_MAX_LEN,
};
use agent_integration::{AdapterError, AdapterOperation, CapabilityTier};

const SCHEMA_VERSION: u32 = 1;

fn all_operations() -> Vec<AdapterOperation> {
    vec![
        AdapterOperation::SubmitScopedTelemetry,
        AdapterOperation::RequestActiveRecall,
        AdapterOperation::InsertMiddlewareMemorySlot,
        AdapterOperation::AttestMiddlewareApplication,
        AdapterOperation::ObserveFullInferenceBoundary,
        AdapterOperation::ApplyFullBoundaryMemory,
        AdapterOperation::AttestFullBoundaryApplication,
        AdapterOperation::ReconcileSnapshotAndDelta,
    ]
}

fn tier_two_operations() -> Vec<AdapterOperation> {
    vec![
        AdapterOperation::SubmitScopedTelemetry,
        AdapterOperation::RequestActiveRecall,
        AdapterOperation::InsertMiddlewareMemorySlot,
        AdapterOperation::AttestMiddlewareApplication,
    ]
}

fn tier_three_operations() -> Vec<AdapterOperation> {
    vec![
        AdapterOperation::SubmitScopedTelemetry,
        AdapterOperation::RequestActiveRecall,
    ]
}

fn request(
    message_id: &str,
    tier: CapabilityTier,
    operations: Vec<AdapterOperation>,
) -> NegotiationRequest {
    NegotiationRequest::new(
        MessageId::new(message_id).expect("valid message ID"),
        "adapter-test",
        tier,
        operations,
        SCHEMA_VERSION,
    )
    .expect("valid negotiation request")
}

fn tier_one_evidence() -> ConformanceEvidence {
    ConformanceEvidence::new(CapabilityTier::Tier1, "evidence-tier-1").expect("valid evidence")
}

fn tier_two_evidence() -> ConformanceEvidence {
    ConformanceEvidence::new(CapabilityTier::Tier2, "evidence-tier-2").expect("valid evidence")
}

#[test]
fn proposed_handshake_is_accepted_with_matching_conformance_evidence() {
    let mut registry = NegotiationRegistry::new(SCHEMA_VERSION);
    let message_id = registry
        .propose(request(
            "message-accepted-1",
            CapabilityTier::Tier1,
            all_operations(),
        ))
        .expect("proposal accepted");

    let session = registry.session_mut(&message_id).expect("session exists");

    assert_eq!(session.state(), &HandshakeState::Proposed);
    let received_ack = session.acknowledgement();
    assert_eq!(received_ack.status, AcknowledgementStatus::Received);
    received_ack
        .validate_for(session)
        .expect("Received acknowledgement matches Proposed");

    let response = session
        .complete_conformance(Some(tier_one_evidence()))
        .expect("conformance completion");

    assert_eq!(response.state, HandshakeState::Accepted);
    assert_eq!(response.negotiated_tier, Some(CapabilityTier::Tier1));
    assert_eq!(response.degradation, None);
    assert_eq!(session.state(), &HandshakeState::Accepted);

    let accepted_ack = session.acknowledgement();
    assert_eq!(accepted_ack.status, AcknowledgementStatus::Accepted);
    accepted_ack
        .validate_for(session)
        .expect("Accepted acknowledgement matches Accepted");

    for operation in all_operations() {
        assert_eq!(session.authorize_operation(operation), Ok(()));
    }
}

#[test]
fn rejection_contains_structured_reason_and_cannot_be_silently_accepted() {
    let mut registry = NegotiationRegistry::new(SCHEMA_VERSION);
    let message_id = registry
        .propose(request(
            "message-rejected-1",
            CapabilityTier::Tier1,
            all_operations(),
        ))
        .expect("proposal accepted");

    let session = registry.session_mut(&message_id).expect("session exists");

    let reason = RejectionReason::new(
        RejectionCode::ConformanceFailed,
        "the required inference boundary attestation was not demonstrated",
    );

    let response = session.reject(reason.clone()).expect("explicit rejection");

    assert_eq!(
        response.state,
        HandshakeState::Rejected {
            reason: reason.clone()
        }
    );
    assert_eq!(response.negotiated_tier, None);

    let degradation = response
        .degradation
        .expect("rejection must record degradation");
    assert_eq!(degradation.from_tier, CapabilityTier::Tier1);
    assert_eq!(degradation.to_tier, CapabilityTier::Tier3);
    assert_eq!(degradation.reason, reason);

    let rejected_ack = session.acknowledgement();
    assert_eq!(rejected_ack.status, AcknowledgementStatus::Rejected);
    rejected_ack
        .validate_for(session)
        .expect("Rejected acknowledgement matches Rejected");

    assert_eq!(
        session.complete_conformance(Some(tier_one_evidence())),
        Err(AdapterError::HandshakeAlreadyCompleted)
    );

    assert_eq!(
        session.authorize_operation(AdapterOperation::SubmitScopedTelemetry),
        Err(AdapterError::MissingConformanceEvidence)
    );
}

#[test]
fn missing_conformance_evidence_rejects_and_records_tier_three_ceiling() {
    let mut registry = NegotiationRegistry::new(SCHEMA_VERSION);
    let message_id = registry
        .propose(request(
            "message-no-evidence",
            CapabilityTier::Tier1,
            all_operations(),
        ))
        .expect("proposal accepted");

    let session = registry.session_mut(&message_id).expect("session exists");

    let response = session
        .complete_conformance(None)
        .expect("missing evidence becomes explicit rejection");

    match response.state {
        HandshakeState::Rejected { reason } => {
            assert_eq!(reason.code, RejectionCode::MissingConformanceEvidence);
            assert!(!reason.detail.is_empty());
        }
        other => panic!("expected Rejected, got {other:?}"),
    }

    let degradation = response.degradation.expect("degradation must be explicit");
    assert_eq!(degradation.to_tier, CapabilityTier::Tier3);
    assert_eq!(response.negotiated_tier, None);

    // Tier3 is only a degradation ceiling here, not an evidence-backed
    // accepted tier. No operation may be authorized without conformance.
    for operation in all_operations() {
        assert_eq!(
            session.authorize_operation(operation),
            Err(AdapterError::MissingConformanceEvidence)
        );
    }
}

#[test]
fn message_id_rejects_empty_value() {
    assert_eq!(
        MessageId::new(""),
        Err(AdapterError::InvalidNegotiationMessageId {
            reason: "message ID must not be empty"
        })
    );
}

#[test]
fn message_id_rejects_value_over_maximum_length() {
    let value = "x".repeat(MESSAGE_ID_MAX_LEN + 1);

    assert_eq!(
        MessageId::new(value),
        Err(AdapterError::InvalidNegotiationMessageId {
            reason: "message ID exceeds MESSAGE_ID_MAX_LEN"
        })
    );
}

#[test]
fn message_id_rejects_non_ascii_value() {
    assert_eq!(
        MessageId::new("message-é"),
        Err(AdapterError::InvalidNegotiationMessageId {
            reason: "message ID must contain only visible ASCII bytes"
        })
    );
}

#[test]
fn message_id_rejects_control_characters() {
    assert_eq!(
        MessageId::new("message\nid"),
        Err(AdapterError::InvalidNegotiationMessageId {
            reason: "message ID must contain only visible ASCII bytes"
        })
    );
}

#[test]
fn message_id_accepts_visible_ascii_at_maximum_length() {
    let value = "x".repeat(MESSAGE_ID_MAX_LEN);
    let id = MessageId::new(value.clone()).expect("maximum length is valid");

    assert_eq!(id.as_str(), value);
}

#[test]
fn claimed_tier_above_evidence_is_accepted_only_at_evidence_supported_tier() {
    let mut registry = NegotiationRegistry::new(SCHEMA_VERSION);
    let message_id = registry
        .propose(request(
            "message-tier-reduction",
            CapabilityTier::Tier1,
            all_operations(),
        ))
        .expect("proposal accepted");

    let session = registry.session_mut(&message_id).expect("session exists");

    let response = session
        .complete_conformance(Some(tier_two_evidence()))
        .expect("evidence-backed tier reduction");

    assert_eq!(response.state, HandshakeState::Accepted);
    assert_eq!(response.negotiated_tier, Some(CapabilityTier::Tier2));

    let degradation = response
        .degradation
        .expect("higher claim must be explicitly reduced");
    assert_eq!(degradation.from_tier, CapabilityTier::Tier1);
    assert_eq!(degradation.to_tier, CapabilityTier::Tier2);
    assert_eq!(degradation.reason.code, RejectionCode::ConformanceFailed);

    // Tier1-only operations must fail after the effective tier is reduced.
    for operation in [
        AdapterOperation::ObserveFullInferenceBoundary,
        AdapterOperation::ApplyFullBoundaryMemory,
        AdapterOperation::AttestFullBoundaryApplication,
        AdapterOperation::ReconcileSnapshotAndDelta,
    ] {
        assert_eq!(
            session.authorize_operation(operation),
            Err(AdapterError::TierInsufficient {
                required: CapabilityTier::Tier1,
                actual: CapabilityTier::Tier2,
            })
        );
    }

    // Tier2 and Tier3 operations remain permitted when declared and evidenced.
    for operation in tier_two_operations() {
        assert_eq!(session.authorize_operation(operation), Ok(()));
    }
}

#[test]
fn tier_two_degradation_rejects_every_tier_one_only_operation() {
    let mut registry = NegotiationRegistry::new(SCHEMA_VERSION);
    let message_id = registry
        .propose(request(
            "message-tier-two",
            CapabilityTier::Tier2,
            tier_two_operations(),
        ))
        .expect("proposal accepted");

    let session = registry.session_mut(&message_id).expect("session exists");

    session
        .complete_conformance(Some(tier_two_evidence()))
        .expect("Tier2 conformance accepted");

    let tier_one_only_operations = [
        AdapterOperation::ObserveFullInferenceBoundary,
        AdapterOperation::ApplyFullBoundaryMemory,
        AdapterOperation::AttestFullBoundaryApplication,
        AdapterOperation::ReconcileSnapshotAndDelta,
    ];

    for operation in tier_one_only_operations {
        assert_eq!(
            session.authorize_operation(operation),
            Err(AdapterError::OperationNotDeclared)
        );
    }
}

#[test]
fn tier_three_effective_tier_cannot_execute_tier_two_or_tier_one_operations() {
    let mut registry = NegotiationRegistry::new(SCHEMA_VERSION);
    let message_id = registry
        .propose(request(
            "message-tier-three",
            CapabilityTier::Tier3,
            tier_three_operations(),
        ))
        .expect("proposal accepted");

    let session = registry.session_mut(&message_id).expect("session exists");

    let evidence =
        ConformanceEvidence::new(CapabilityTier::Tier3, "evidence-tier-3").expect("valid evidence");

    session
        .complete_conformance(Some(evidence))
        .expect("Tier3 conformance accepted");

    for operation in tier_three_operations() {
        assert_eq!(session.authorize_operation(operation), Ok(()));
    }

    for operation in [
        AdapterOperation::InsertMiddlewareMemorySlot,
        AdapterOperation::AttestMiddlewareApplication,
        AdapterOperation::ObserveFullInferenceBoundary,
        AdapterOperation::ApplyFullBoundaryMemory,
        AdapterOperation::AttestFullBoundaryApplication,
        AdapterOperation::ReconcileSnapshotAndDelta,
    ] {
        assert_eq!(
            session.authorize_operation(operation),
            Err(AdapterError::OperationNotDeclared)
        );
    }
}

#[test]
fn lower_tier_cannot_execute_operation_even_when_request_can_name_it() {
    // A Tier3 declaration containing a Tier1 operation is rejected while
    // constructing the request. Representability does not grant permission.
    assert_eq!(
        NegotiationRequest::new(
            MessageId::new("message-invalid-tier-claim").expect("valid ID"),
            "adapter-test",
            CapabilityTier::Tier3,
            vec![AdapterOperation::ApplyFullBoundaryMemory],
            SCHEMA_VERSION,
        ),
        Err(AdapterError::TierInsufficient {
            required: CapabilityTier::Tier1,
            actual: CapabilityTier::Tier3,
        })
    );
}

#[test]
fn duplicate_message_id_is_explicitly_rejected() {
    let mut registry = NegotiationRegistry::new(SCHEMA_VERSION);
    let first = request("message-duplicate", CapabilityTier::Tier1, all_operations());

    let first_id = registry
        .propose(first.clone())
        .expect("first proposal accepted");

    assert_eq!(
        registry.propose(first),
        Err(AdapterError::DuplicateNegotiationMessageId {
            message_id: "message-duplicate".to_owned()
        })
    );

    // The original session remains unchanged and Proposed.
    assert_eq!(
        registry
            .session(&first_id)
            .expect("original session remains")
            .state(),
        &HandshakeState::Proposed
    );
}

#[test]
fn schema_version_mismatch_is_rejected_before_registration() {
    let mut registry = NegotiationRegistry::new(SCHEMA_VERSION);
    let wrong_version_request = NegotiationRequest::new(
        MessageId::new("message-wrong-schema").expect("valid ID"),
        "adapter-test",
        CapabilityTier::Tier1,
        all_operations(),
        SCHEMA_VERSION + 1,
    )
    .expect("request shape is valid");

    assert_eq!(
        registry.propose(wrong_version_request),
        Err(AdapterError::UnsupportedNegotiationSchema {
            expected: SCHEMA_VERSION,
            received: SCHEMA_VERSION + 1,
        })
    );
}

#[test]
fn acknowledgement_with_wrong_status_is_rejected() {
    let mut registry = NegotiationRegistry::new(SCHEMA_VERSION);
    let message_id = registry
        .propose(request(
            "message-ack-status",
            CapabilityTier::Tier1,
            all_operations(),
        ))
        .expect("proposal accepted");

    let session = registry.session(&message_id).expect("session exists");

    let invalid_ack = agent_integration::negotiation::Acknowledgement {
        message_id: message_id.clone(),
        status: AcknowledgementStatus::Accepted,
    };

    assert_eq!(
        invalid_ack.validate_for(session),
        Err(AdapterError::InvalidAcknowledgement {
            reason: "acknowledgement status does not match handshake state"
        })
    );
}

#[test]
fn acknowledgement_with_wrong_message_id_is_rejected() {
    let mut registry = NegotiationRegistry::new(SCHEMA_VERSION);
    let message_id = registry
        .propose(request(
            "message-ack-correlation",
            CapabilityTier::Tier1,
            all_operations(),
        ))
        .expect("proposal accepted");

    let session = registry.session(&message_id).expect("session exists");

    let invalid_ack = agent_integration::negotiation::Acknowledgement {
        message_id: MessageId::new("different-message").expect("valid ID"),
        status: AcknowledgementStatus::Received,
    };

    assert_eq!(
        invalid_ack.validate_for(session),
        Err(AdapterError::InvalidAcknowledgement {
            reason: "acknowledgement message ID does not match the request"
        })
    );
}
