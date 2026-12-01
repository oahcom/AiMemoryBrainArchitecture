//! Deterministic, in-process Session H negotiation reference model.
//!
//! This module models schema-version agreement, message identity,
//! acknowledgements, conformance decisions, and fail-closed tier degradation.
//! It does not define BMCP wire encoding, authentication, network transport,
//! or production Adapter registration.

use super::{authorize, AdapterError, AdapterOperation, CapabilityTier};
use std::collections::BTreeMap;

/// Maximum permitted message-ID length, measured in ASCII bytes.
pub const MESSAGE_ID_MAX_LEN: usize = 128;

/// Minimum permitted message-ID length, measured in ASCII bytes.
pub const MESSAGE_ID_MIN_LEN: usize = 1;

/// Schema version used by the local deterministic negotiation registry.
///
/// The caller must supply this value; this module does not select a repository
/// protocol version or infer compatibility between different versions.
pub type NegotiationSchemaVersion = u32;

/// Stable message identity supplied by the caller.
///
/// Ordering is derived only so the registry can detect duplicate IDs using a
/// deterministic `BTreeMap`; it does not imply wire-level canonical ordering.
#[derive(Clone, Debug, Eq, PartialEq, Ord, PartialOrd, Hash)]
pub struct MessageId(String);

impl MessageId {
    pub fn new(value: impl Into<String>) -> Result<Self, AdapterError> {
        let value = value.into();
        let bytes = value.as_bytes();

        if bytes.len() < MESSAGE_ID_MIN_LEN {
            return Err(AdapterError::InvalidNegotiationMessageId {
                reason: "message ID must not be empty",
            });
        }
        if bytes.len() > MESSAGE_ID_MAX_LEN {
            return Err(AdapterError::InvalidNegotiationMessageId {
                reason: "message ID exceeds MESSAGE_ID_MAX_LEN",
            });
        }
        if !bytes.iter().all(|byte| (0x20..=0x7e).contains(byte)) {
            return Err(AdapterError::InvalidNegotiationMessageId {
                reason: "message ID must contain only visible ASCII bytes",
            });
        }

        Ok(Self(value))
    }

    pub fn as_str(&self) -> &str {
        &self.0
    }
}

/// Adapter declaration submitted to the Session H reference model.
///
/// `supported_operations` is a declaration, not proof that those operations
/// passed conformance. `schema_version` must exactly match the registry's
/// configured version.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct NegotiationRequest {
    pub message_id: MessageId,
    pub adapter_id: String,
    pub claimed_tier: CapabilityTier,
    pub supported_operations: Vec<AdapterOperation>,
    pub schema_version: NegotiationSchemaVersion,
}

impl NegotiationRequest {
    pub fn new(
        message_id: MessageId,
        adapter_id: impl Into<String>,
        claimed_tier: CapabilityTier,
        supported_operations: Vec<AdapterOperation>,
        schema_version: NegotiationSchemaVersion,
    ) -> Result<Self, AdapterError> {
        let adapter_id = adapter_id.into();

        if adapter_id.trim().is_empty() {
            return Err(AdapterError::EmptyIdentity {
                field: "negotiation.adapter_id",
            });
        }
        if supported_operations.is_empty() {
            return Err(AdapterError::InvalidNegotiationRequest {
                reason: "supported_operations must not be empty",
            });
        }

        // Reject duplicate operation declarations rather than silently
        // normalizing caller input.
        for (index, operation) in supported_operations.iter().enumerate() {
            if supported_operations[..index].contains(operation) {
                return Err(AdapterError::InvalidNegotiationRequest {
                    reason: "supported_operations contains a duplicate operation",
                });
            }
        }

        // A declaration cannot claim to support an operation forbidden by its
        // own declared tier. This is only a declaration sanity check; evidence
        // is still required before any operation can be authorized.
        for operation in &supported_operations {
            authorize(claimed_tier, *operation)?;
        }

        Ok(Self {
            message_id,
            adapter_id,
            claimed_tier,
            supported_operations,
            schema_version,
        })
    }
}

/// Acknowledgement states are intentionally distinct from conformance states.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum AcknowledgementStatus {
    Received,
    Accepted,
    Rejected,
}

/// Acknowledgement correlated to one negotiation message.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Acknowledgement {
    pub message_id: MessageId,
    pub status: AcknowledgementStatus,
}

impl Acknowledgement {
    pub fn validate_for(&self, session: &NegotiationSession) -> Result<(), AdapterError> {
        if self.message_id != session.request.message_id {
            return Err(AdapterError::InvalidAcknowledgement {
                reason: "acknowledgement message ID does not match the request",
            });
        }

        let expected = match session.state {
            HandshakeState::Proposed => AcknowledgementStatus::Received,
            HandshakeState::Accepted => AcknowledgementStatus::Accepted,
            HandshakeState::Rejected { .. } => AcknowledgementStatus::Rejected,
        };

        if self.status != expected {
            return Err(AdapterError::InvalidAcknowledgement {
                reason: "acknowledgement status does not match handshake state",
            });
        }

        Ok(())
    }
}

/// Structured conformance rejection codes.
///
/// The detail string is caller-supplied explanatory evidence, not a wire-level
/// error-code registry.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RejectionCode {
    MissingConformanceEvidence,
    ConformanceFailed,
}

/// Structured reason attached to every rejected handshake.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RejectionReason {
    pub code: RejectionCode,
    pub detail: String,
}

impl RejectionReason {
    pub fn new(code: RejectionCode, detail: impl Into<String>) -> Self {
        Self {
            code,
            detail: detail.into(),
        }
    }
}

/// Evidence-backed maximum tier demonstrated by the Adapter.
///
/// `evidence_id` is an opaque caller-supplied reference. This reference model
/// does not authenticate, retrieve, or validate the referenced evidence.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ConformanceEvidence {
    pub supported_tier: CapabilityTier,
    pub evidence_id: String,
}

impl ConformanceEvidence {
    pub fn new(
        supported_tier: CapabilityTier,
        evidence_id: impl Into<String>,
    ) -> Result<Self, AdapterError> {
        let evidence_id = evidence_id.into();
        if evidence_id.trim().is_empty() {
            return Err(AdapterError::EmptyIdentity {
                field: "negotiation.conformance_evidence_id",
            });
        }

        Ok(Self {
            supported_tier,
            evidence_id,
        })
    }
}

/// Observable conformance-handshake state.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum HandshakeState {
    Proposed,
    Accepted,
    Rejected { reason: RejectionReason },
}

/// Explicit record of a tier reduction.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Degradation {
    pub from_tier: CapabilityTier,
    pub to_tier: CapabilityTier,
    pub reason: RejectionReason,
}

/// Result returned after conformance evaluation.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct NegotiationResponse {
    pub message_id: MessageId,
    pub schema_version: NegotiationSchemaVersion,
    pub state: HandshakeState,
    /// Present only when conformance evidence established an accepted tier.
    pub negotiated_tier: Option<CapabilityTier>,
    /// Present when the request was explicitly restricted to a lower tier.
    pub degradation: Option<Degradation>,
}

/// One deterministic negotiation attempt.
///
/// The state and effective tier are private so callers cannot silently
/// promote a Proposed or Rejected session to Accepted.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct NegotiationSession {
    request: NegotiationRequest,
    state: HandshakeState,
    effective_tier: Option<CapabilityTier>,
    evidence: Option<ConformanceEvidence>,
    degradation: Option<Degradation>,
}

impl NegotiationSession {
    fn proposed(request: NegotiationRequest) -> Self {
        Self {
            request,
            state: HandshakeState::Proposed,
            effective_tier: None,
            evidence: None,
            degradation: None,
        }
    }

    pub fn request(&self) -> &NegotiationRequest {
        &self.request
    }

    pub fn state(&self) -> &HandshakeState {
        &self.state
    }

    pub fn effective_tier(&self) -> Option<CapabilityTier> {
        self.effective_tier
    }

    pub fn degradation(&self) -> Option<&Degradation> {
        self.degradation.as_ref()
    }

    pub fn acknowledgement(&self) -> Acknowledgement {
        let status = match self.state {
            HandshakeState::Proposed => AcknowledgementStatus::Received,
            HandshakeState::Accepted => AcknowledgementStatus::Accepted,
            HandshakeState::Rejected { .. } => AcknowledgementStatus::Rejected,
        };

        Acknowledgement {
            message_id: self.request.message_id.clone(),
            status,
        }
    }

    /// Complete Proposed -> Accepted or Proposed -> Rejected.
    ///
    /// When evidence is absent, the handshake is Rejected and the declared
    /// tier is explicitly capped at Tier3 for bookkeeping. No operation is
    /// authorized in that state because there is no accepted conformance
    /// evidence. Tier3 here is a degradation ceiling, not a verified claim.
    ///
    /// When evidence supports a weaker tier than claimed, the handshake is
    /// Accepted at the weaker tier and records the reduction explicitly.
    pub fn complete_conformance(
        &mut self,
        evidence: Option<ConformanceEvidence>,
    ) -> Result<NegotiationResponse, AdapterError> {
        if self.state != HandshakeState::Proposed {
            return Err(AdapterError::HandshakeAlreadyCompleted);
        }

        match evidence {
            None => {
                let reason = RejectionReason::new(
                    RejectionCode::MissingConformanceEvidence,
                    "no conformance evidence was supplied",
                );
                self.degradation = Some(Degradation {
                    from_tier: self.request.claimed_tier,
                    to_tier: CapabilityTier::Tier3,
                    reason: reason.clone(),
                });
                self.effective_tier = Some(CapabilityTier::Tier3);
                self.state = HandshakeState::Rejected { reason };
            }
            Some(evidence) => {
                let claimed = self.request.claimed_tier;
                let evidenced = evidence.supported_tier;

                // Tier1 is strongest and sorts before Tier2/Tier3.
                // The weaker (greater) of the claim and evidence is the
                // maximum effective capability; evidence can never upgrade
                // the Adapter beyond its own declaration.
                let effective = if claimed >= evidenced {
                    claimed
                } else {
                    evidenced
                };

                if effective != claimed {
                    let reason = RejectionReason::new(
                        RejectionCode::ConformanceFailed,
                        format!(
                            "claimed tier {:?} exceeds evidence-supported tier {:?}",
                            claimed, evidenced
                        ),
                    );
                    self.degradation = Some(Degradation {
                        from_tier: claimed,
                        to_tier: effective,
                        reason,
                    });
                }

                self.effective_tier = Some(effective);
                self.evidence = Some(evidence);
                self.state = HandshakeState::Accepted;
            }
        }

        Ok(self.response())
    }

    /// Explicitly reject a Proposed handshake with a structured reason.
    pub fn reject(&mut self, reason: RejectionReason) -> Result<NegotiationResponse, AdapterError> {
        if self.state != HandshakeState::Proposed {
            return Err(AdapterError::HandshakeAlreadyCompleted);
        }

        self.degradation = Some(Degradation {
            from_tier: self.request.claimed_tier,
            to_tier: CapabilityTier::Tier3,
            reason: reason.clone(),
        });
        self.effective_tier = Some(CapabilityTier::Tier3);
        self.state = HandshakeState::Rejected { reason };

        Ok(self.response())
    }

    /// Authorize an operation only after an Accepted, evidence-backed
    /// handshake, only if it was declared, and only at the effective tier.
    pub fn authorize_operation(&self, operation: AdapterOperation) -> Result<(), AdapterError> {
        if self.state != HandshakeState::Accepted || self.evidence.is_none() {
            return Err(AdapterError::MissingConformanceEvidence);
        }

        if !self.request.supported_operations.contains(&operation) {
            return Err(AdapterError::OperationNotDeclared);
        }

        let actual = self
            .effective_tier
            .ok_or(AdapterError::MissingConformanceEvidence)?;

        // Reuse the crate's established tier enforcement. A lower tier cannot
        // execute an operation just because the request can represent it.
        authorize(actual, operation)
    }

    fn response(&self) -> NegotiationResponse {
        NegotiationResponse {
            message_id: self.request.message_id.clone(),
            schema_version: self.request.schema_version,
            state: self.state.clone(),
            negotiated_tier: if self.state == HandshakeState::Accepted {
                self.effective_tier
            } else {
                None
            },
            degradation: self.degradation.clone(),
        }
    }
}

/// Deterministic registry for one configured negotiation schema version.
///
/// Duplicate message IDs are explicitly rejected, including byte-for-byte
/// identical requests. Without a specified canonical wire representation,
/// silently treating separate submissions as equivalent would be an
/// unsupported idempotency claim.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct NegotiationRegistry {
    schema_version: NegotiationSchemaVersion,
    sessions: BTreeMap<MessageId, NegotiationSession>,
}

impl NegotiationRegistry {
    pub fn new(schema_version: NegotiationSchemaVersion) -> Self {
        Self {
            schema_version,
            sessions: BTreeMap::new(),
        }
    }

    pub fn schema_version(&self) -> NegotiationSchemaVersion {
        self.schema_version
    }

    /// Register a new Proposed handshake and return its message ID.
    pub fn propose(&mut self, request: NegotiationRequest) -> Result<MessageId, AdapterError> {
        if request.schema_version != self.schema_version {
            return Err(AdapterError::UnsupportedNegotiationSchema {
                expected: self.schema_version,
                received: request.schema_version,
            });
        }

        if self.sessions.contains_key(&request.message_id) {
            return Err(AdapterError::DuplicateNegotiationMessageId {
                message_id: request.message_id.as_str().to_owned(),
            });
        }

        let message_id = request.message_id.clone();
        self.sessions
            .insert(message_id.clone(), NegotiationSession::proposed(request));
        Ok(message_id)
    }

    pub fn session(&self, message_id: &MessageId) -> Option<&NegotiationSession> {
        self.sessions.get(message_id)
    }

    pub fn session_mut(&mut self, message_id: &MessageId) -> Option<&mut NegotiationSession> {
        self.sessions.get_mut(message_id)
    }
}
