//! Content-bound Applied attestations.
use sha2::{Digest, Sha256};

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DeliveryIdentity {
    pub delivery_id: String,
    pub context_id: String,
    pub context_session_id: String,
    pub target_context_version: u64,
    pub adapter_id: String,
    pub adapter_instance_id: String,
    pub agent_instance_id: String,
    pub boundary_id: String,
    pub applied_at: String,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct BoundAppliedAttestation {
    pub delivery_id: String,
    pub context_id: String,
    pub context_session_id: String,
    pub target_context_version: u64,
    pub adapter_id: String,
    pub adapter_instance_id: String,
    pub agent_instance_id: String,
    pub boundary_id: String,
    pub applied_at: String,
    pub managed_region_digest: String,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum BoundDeliveryState {
    Delivered,
    MaterializedLocally,
    Received,
    Accepted,
    Applied,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct BoundDeliveryRecord {
    identity: DeliveryIdentity,
    state: BoundDeliveryState,
    attestation: Option<BoundAppliedAttestation>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum AttestationError {
    EmptyField(&'static str),
    IdentityMismatch(&'static str),
    InvalidDigest,
    DigestMismatch,
    InvalidState,
}

pub fn managed_region_digest(bytes: &[u8]) -> String {
    let digest = Sha256::digest(bytes);
    let mut output = String::with_capacity(64);
    for byte in digest {
        use std::fmt::Write;
        write!(&mut output, "{byte:02x}").expect("writing to String cannot fail");
    }
    output
}

pub fn verify_managed_region_digest(
    declared: &str,
    actual_bytes: &[u8],
) -> Result<(), AttestationError> {
    if declared.len() != 64
        || !declared
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    {
        return Err(AttestationError::InvalidDigest);
    }
    if managed_region_digest(actual_bytes) != declared {
        return Err(AttestationError::DigestMismatch);
    }
    Ok(())
}

fn nonempty(value: &str, field: &'static str) -> Result<(), AttestationError> {
    if value.trim().is_empty() {
        Err(AttestationError::EmptyField(field))
    } else {
        Ok(())
    }
}

impl DeliveryIdentity {
    pub fn validate(&self) -> Result<(), AttestationError> {
        nonempty(&self.delivery_id, "delivery_id")?;
        nonempty(&self.context_id, "context_id")?;
        nonempty(&self.context_session_id, "context_session_id")?;
        nonempty(&self.adapter_id, "adapter_id")?;
        nonempty(&self.adapter_instance_id, "adapter_instance_id")?;
        nonempty(&self.agent_instance_id, "agent_instance_id")?;
        nonempty(&self.boundary_id, "boundary_id")?;
        nonempty(&self.applied_at, "applied_at")
    }
}

impl BoundAppliedAttestation {
    fn validate_against(&self, identity: &DeliveryIdentity) -> Result<(), AttestationError> {
        identity.validate()?;
        for (field, actual, expected) in [
            (
                "delivery_id",
                self.delivery_id.as_str(),
                identity.delivery_id.as_str(),
            ),
            (
                "context_id",
                self.context_id.as_str(),
                identity.context_id.as_str(),
            ),
            (
                "context_session_id",
                self.context_session_id.as_str(),
                identity.context_session_id.as_str(),
            ),
            (
                "adapter_id",
                self.adapter_id.as_str(),
                identity.adapter_id.as_str(),
            ),
            (
                "adapter_instance_id",
                self.adapter_instance_id.as_str(),
                identity.adapter_instance_id.as_str(),
            ),
            (
                "agent_instance_id",
                self.agent_instance_id.as_str(),
                identity.agent_instance_id.as_str(),
            ),
            (
                "boundary_id",
                self.boundary_id.as_str(),
                identity.boundary_id.as_str(),
            ),
            (
                "applied_at",
                self.applied_at.as_str(),
                identity.applied_at.as_str(),
            ),
        ] {
            nonempty(actual, field)?;
            if actual != expected {
                return Err(AttestationError::IdentityMismatch(field));
            }
        }
        if self.target_context_version != identity.target_context_version {
            return Err(AttestationError::IdentityMismatch("target_context_version"));
        }
        nonempty(&self.managed_region_digest, "managed_region_digest")
    }
}

impl BoundDeliveryRecord {
    pub fn new(identity: DeliveryIdentity) -> Result<Self, AttestationError> {
        identity.validate()?;
        Ok(Self {
            identity,
            state: BoundDeliveryState::Delivered,
            attestation: None,
        })
    }

    pub fn state(&self) -> BoundDeliveryState {
        self.state
    }

    pub fn mark_materialized_locally(&mut self) -> Result<(), AttestationError> {
        if self.state != BoundDeliveryState::Delivered {
            return Err(AttestationError::InvalidState);
        }
        self.state = BoundDeliveryState::MaterializedLocally;
        Ok(())
    }

    pub fn mark_received(&mut self) -> Result<(), AttestationError> {
        if !matches!(
            self.state,
            BoundDeliveryState::Delivered | BoundDeliveryState::MaterializedLocally
        ) {
            return Err(AttestationError::InvalidState);
        }
        self.state = BoundDeliveryState::Received;
        Ok(())
    }

    pub fn mark_accepted(&mut self) -> Result<(), AttestationError> {
        if self.state != BoundDeliveryState::Received {
            return Err(AttestationError::InvalidState);
        }
        self.state = BoundDeliveryState::Accepted;
        Ok(())
    }

    pub fn verify_and_record_applied(
        &mut self,
        attestation: BoundAppliedAttestation,
        managed_region_bytes: &[u8],
    ) -> Result<(), AttestationError> {
        if self.state != BoundDeliveryState::Accepted {
            return Err(AttestationError::InvalidState);
        }
        attestation.validate_against(&self.identity)?;
        verify_managed_region_digest(&attestation.managed_region_digest, managed_region_bytes)?;
        self.attestation = Some(attestation);
        self.state = BoundDeliveryState::Applied;
        Ok(())
    }

    pub fn applied_attestation(&self) -> Option<&BoundAppliedAttestation> {
        self.attestation.as_ref()
    }
}
