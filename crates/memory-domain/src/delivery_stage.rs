//! Canonical delivery lifecycle stages and unforgeable stage evidence.
//!
//! `Received`, `Accepted`, and `Applied` are domain-authoritative stages backed
//! by typed evidence structures; they are never downgraded to optional telemetry.

use crate::{CanonicalCommitCursor, DomainError, OpaqueId};

/// Canonical progression stages for a memory delivery.
#[derive(serde::Serialize, serde::Deserialize, Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum DeliveryStage {
    Pending,
    Delivered,
    Received,
    Accepted,
    Applied,
    Rejected,
    Expired,
    Superseded,
    Abandoned,
}

/// Error returned when a delivery attempts an illegal stage transition.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct DeliveryTransitionError {
    pub from: DeliveryStage,
    pub to: DeliveryStage,
}

impl std::fmt::Display for DeliveryTransitionError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(
            f,
            "illegal delivery stage transition: {:?} -> {:?}",
            self.from, self.to
        )
    }
}

impl std::error::Error for DeliveryTransitionError {}

impl DeliveryStage {
    /// Strict finite-state transition table:
    /// `Pending -> Delivered -> Received -> Accepted -> Applied`, with terminal
    /// exits (`Rejected`, `Expired`, `Superseded`, `Abandoned`) from any active
    /// stage and zero outgoing transitions from terminal stages.
    pub const fn can_transition_to(self, next: Self) -> bool {
        use DeliveryStage::*;
        matches!(
            (self, next),
            (
                Pending,
                Delivered | Rejected | Expired | Superseded | Abandoned
            ) | (
                Delivered,
                Received | Rejected | Expired | Superseded | Abandoned
            ) | (
                Received,
                Accepted | Rejected | Expired | Superseded | Abandoned
            ) | (
                Accepted,
                Applied | Rejected | Expired | Superseded | Abandoned
            )
        )
    }

    pub const fn validate_transition(self, next: Self) -> Result<(), DeliveryTransitionError> {
        if self.can_transition_to(next) {
            Ok(())
        } else {
            Err(DeliveryTransitionError {
                from: self,
                to: next,
            })
        }
    }

    pub const fn is_terminal(self) -> bool {
        matches!(
            self,
            Self::Applied | Self::Rejected | Self::Expired | Self::Superseded | Self::Abandoned
        )
    }

    pub const fn requires_evidence(self) -> bool {
        matches!(self, Self::Received | Self::Accepted | Self::Applied)
    }
}

fn require_non_blank(field: &'static str, value: &str) -> Result<(), DomainError> {
    if value.trim().is_empty() {
        return Err(DomainError::EmptyRequiredField(field));
    }
    Ok(())
}

/// Unforgeable domain evidence proving a delivery reached [`DeliveryStage::Received`].
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ReceivedEvidence {
    delivery_id: OpaqueId,
    receiver_ref: OpaqueId,
    received_at: String,
    transport_digest: String,
}

impl ReceivedEvidence {
    pub fn new(
        delivery_id: OpaqueId,
        receiver_ref: OpaqueId,
        received_at: impl Into<String>,
        transport_digest: impl Into<String>,
    ) -> Result<Self, DomainError> {
        let received_at = received_at.into();
        let transport_digest = transport_digest.into();
        require_non_blank("received_at", &received_at)?;
        require_non_blank("transport_digest", &transport_digest)?;
        Ok(Self {
            delivery_id,
            receiver_ref,
            received_at,
            transport_digest,
        })
    }

    pub fn delivery_id(&self) -> &OpaqueId {
        &self.delivery_id
    }
    pub fn receiver_ref(&self) -> &OpaqueId {
        &self.receiver_ref
    }
    pub fn received_at(&self) -> &str {
        &self.received_at
    }
    pub fn transport_digest(&self) -> &str {
        &self.transport_digest
    }
}

/// Unforgeable domain evidence proving a delivery reached [`DeliveryStage::Accepted`].
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AcceptedEvidence {
    delivery_id: OpaqueId,
    acceptor_ref: OpaqueId,
    accepted_at: String,
    received_evidence_ref: OpaqueId,
}

impl AcceptedEvidence {
    pub fn new(
        delivery_id: OpaqueId,
        acceptor_ref: OpaqueId,
        accepted_at: impl Into<String>,
        received_evidence_ref: OpaqueId,
    ) -> Result<Self, DomainError> {
        let accepted_at = accepted_at.into();
        require_non_blank("accepted_at", &accepted_at)?;
        Ok(Self {
            delivery_id,
            acceptor_ref,
            accepted_at,
            received_evidence_ref,
        })
    }

    pub fn delivery_id(&self) -> &OpaqueId {
        &self.delivery_id
    }
    pub fn acceptor_ref(&self) -> &OpaqueId {
        &self.acceptor_ref
    }
    pub fn accepted_at(&self) -> &str {
        &self.accepted_at
    }
    pub fn received_evidence_ref(&self) -> &OpaqueId {
        &self.received_evidence_ref
    }
}

/// Unforgeable domain evidence reference proving a delivery reached [`DeliveryStage::Applied`].
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AppliedEvidenceRef {
    delivery_id: OpaqueId,
    commit_cursor: CanonicalCommitCursor,
    applied_at: String,
    accepted_evidence_ref: OpaqueId,
}

impl AppliedEvidenceRef {
    pub fn new(
        delivery_id: OpaqueId,
        commit_cursor: CanonicalCommitCursor,
        applied_at: impl Into<String>,
        accepted_evidence_ref: OpaqueId,
    ) -> Result<Self, DomainError> {
        let applied_at = applied_at.into();
        require_non_blank("applied_at", &applied_at)?;
        Ok(Self {
            delivery_id,
            commit_cursor,
            applied_at,
            accepted_evidence_ref,
        })
    }

    pub fn delivery_id(&self) -> &OpaqueId {
        &self.delivery_id
    }
    pub const fn commit_cursor(&self) -> CanonicalCommitCursor {
        self.commit_cursor
    }
    pub fn applied_at(&self) -> &str {
        &self.applied_at
    }
    pub fn accepted_evidence_ref(&self) -> &OpaqueId {
        &self.accepted_evidence_ref
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }

    #[test]
    fn canonical_forward_chain_is_strictly_enforced() {
        use DeliveryStage::*;
        assert!(Pending.can_transition_to(Delivered));
        assert!(Delivered.can_transition_to(Received));
        assert!(Received.can_transition_to(Accepted));
        assert!(Accepted.can_transition_to(Applied));

        for (from, to) in [
            (Pending, Received),
            (Pending, Accepted),
            (Pending, Applied),
            (Delivered, Accepted),
            (Delivered, Applied),
            (Received, Applied),
            (Received, Delivered),
            (Accepted, Received),
            (Pending, Pending),
        ] {
            assert!(
                !from.can_transition_to(to),
                "{from:?} -> {to:?} must be rejected"
            );
            assert_eq!(
                from.validate_transition(to),
                Err(DeliveryTransitionError { from, to })
            );
        }
    }

    #[test]
    fn terminal_stages_forbid_all_outgoing_transitions() {
        use DeliveryStage::*;
        let all = [
            Pending, Delivered, Received, Accepted, Applied, Rejected, Expired, Superseded,
            Abandoned,
        ];
        for terminal in [Applied, Rejected, Expired, Superseded, Abandoned] {
            assert!(terminal.is_terminal());
            for next in all {
                assert!(!terminal.can_transition_to(next));
            }
        }
    }

    #[test]
    fn evidence_stages_require_non_blank_evidence_fields() {
        assert!(DeliveryStage::Received.requires_evidence());
        assert!(DeliveryStage::Accepted.requires_evidence());
        assert!(DeliveryStage::Applied.requires_evidence());
        assert!(!DeliveryStage::Pending.requires_evidence());

        assert_eq!(
            ReceivedEvidence::new(id("d1"), id("r1"), "  ", "sha256:abc"),
            Err(DomainError::EmptyRequiredField("received_at"))
        );
        assert_eq!(
            ReceivedEvidence::new(id("d1"), id("r1"), "2026-12-08T00:00:00Z", ""),
            Err(DomainError::EmptyRequiredField("transport_digest"))
        );
        let received =
            ReceivedEvidence::new(id("d1"), id("r1"), "2026-12-08T00:00:00Z", "sha256:abc")
                .unwrap();
        assert_eq!(received.transport_digest(), "sha256:abc");

        let accepted =
            AcceptedEvidence::new(id("d1"), id("a1"), "2026-12-08T00:00:01Z", id("ev-rec"))
                .unwrap();
        assert_eq!(accepted.received_evidence_ref(), &id("ev-rec"));

        let applied = AppliedEvidenceRef::new(
            id("d1"),
            CanonicalCommitCursor::new(42),
            "2026-12-08T00:00:02Z",
            id("ev-acc"),
        )
        .unwrap();
        assert_eq!(applied.commit_cursor(), CanonicalCommitCursor::new(42));
    }
}
