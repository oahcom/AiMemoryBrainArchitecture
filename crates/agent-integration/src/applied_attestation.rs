//! Content-bound Applied attestations authenticated by an explicit authority.
use sha2::{Digest, Sha256};
use std::fmt;

use memory_context::{validate_snapshot, ContextSnapshot};

/// Provisional reference-model profile; not an I/H production profile approval.
pub const SNAPSHOT_DIGEST_PROFILE: &str = "sha256/canonical-context-snapshot-json-v1";
/// Provisional reference-model profile; hashes the exact effective region bytes.
pub const MANAGED_REGION_DIGEST_PROFILE: &str = "sha256/raw-managed-region-bytes-v1";

/// SHA-256 of the exact canonical snapshot bytes committed by a DeliveryIntent.
pub fn snapshot_digest(bytes: &[u8]) -> String {
    hex(&Sha256::digest(bytes))
}

/// SHA-256 of the exact managed-region bytes observed at the inference boundary.
pub fn managed_region_digest(bytes: &[u8]) -> String {
    hex(&Sha256::digest(bytes))
}

pub fn verify_managed_region_digest(
    declared: &str,
    actual_bytes: &[u8],
) -> Result<(), AttestationError> {
    validate_digest(declared)?;
    if managed_region_digest(actual_bytes) != declared {
        return Err(AttestationError::DigestMismatch);
    }
    Ok(())
}

fn hex(bytes: &[u8]) -> String {
    let mut output = String::with_capacity(bytes.len() * 2);
    for byte in bytes {
        use fmt::Write;
        write!(&mut output, "{byte:02x}").expect("writing to String cannot fail");
    }
    output
}

fn validate_digest(value: &str) -> Result<(), AttestationError> {
    if value.len() != 64
        || !value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
    {
        return Err(AttestationError::InvalidDigest);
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

fn append_field(hash: &mut Sha256, value: &[u8]) {
    hash.update((value.len() as u64).to_be_bytes());
    hash.update(value);
}

/// HMAC-SHA256 over a domain-separated, length-prefixed canonical identity.
fn mac(
    key: &[u8; 32],
    authority_id: &str,
    identity: &DeliveryIdentity,
    digest: &str,
    applied_at: &str,
) -> String {
    let mut payload = Sha256::new();
    payload.update(b"agent-integration/applied-attestation/v2");
    append_field(&mut payload, SNAPSHOT_DIGEST_PROFILE.as_bytes());
    append_field(&mut payload, MANAGED_REGION_DIGEST_PROFILE.as_bytes());
    append_field(&mut payload, authority_id.as_bytes());
    append_field(&mut payload, identity.delivery_id.as_bytes());
    append_field(&mut payload, identity.delivery_attempt_id.as_bytes());
    append_field(&mut payload, identity.context_id.as_bytes());
    append_field(&mut payload, identity.context_session_id.as_bytes());
    append_field(&mut payload, identity.context_version_id.as_bytes());
    append_field(&mut payload, &identity.target_context_version.to_be_bytes());
    append_field(&mut payload, identity.snapshot_digest.as_bytes());
    append_field(&mut payload, identity.managed_region_id.as_bytes());
    append_field(
        &mut payload,
        identity.expected_managed_region_digest.as_bytes(),
    );
    append_field(&mut payload, identity.adapter_id.as_bytes());
    append_field(&mut payload, identity.adapter_instance_id.as_bytes());
    append_field(&mut payload, identity.agent_instance_id.as_bytes());
    append_field(&mut payload, identity.boundary_id.as_bytes());
    append_field(&mut payload, identity.inference_request_id.as_bytes());
    append_field(&mut payload, applied_at.as_bytes());
    append_field(&mut payload, digest.as_bytes());
    let inner = payload.finalize();

    let mut ipad = [0x36_u8; 64];
    let mut opad = [0x5c_u8; 64];
    for (index, byte) in key.iter().enumerate() {
        ipad[index] ^= byte;
        opad[index] ^= byte;
    }
    let mut inner_hash = Sha256::new();
    inner_hash.update(ipad);
    inner_hash.update(inner);
    let inner_result = inner_hash.finalize();
    let mut outer_hash = Sha256::new();
    outer_hash.update(opad);
    outer_hash.update(inner_result);
    hex(&outer_hash.finalize())
}

/// Immutable identity of one logical Delivery and one concrete DeliveryAttempt.
///
/// The constructor derives context identity, version sequence, and canonical
/// snapshot digest from a validated ContextSnapshot. The expected managed-region
/// digest is computed from the exact bytes committed before dispatch.
///
/// Fields cannot be supplied directly:
///
/// ```compile_fail
/// use agent_integration::DeliveryIdentity;
/// let _forged = DeliveryIdentity { delivery_id: String::new() };
/// ```
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DeliveryIdentity {
    delivery_id: String,
    delivery_attempt_id: String,
    context_id: String,
    context_session_id: String,
    context_version_id: String,
    target_context_version: u64,
    snapshot_digest: String,
    managed_region_id: String,
    expected_managed_region_digest: String,
    adapter_id: String,
    adapter_instance_id: String,
    agent_instance_id: String,
    boundary_id: String,
    inference_request_id: String,
}

/// An authority-authenticated proof for exactly one DeliveryAttempt.
///
/// All fields are private; construction is restricted to AttestationAuthority.
///
/// ```compile_fail
/// use agent_integration::BoundAppliedAttestation;
/// let _forged = BoundAppliedAttestation { mac_hex: String::new() };
/// ```
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct BoundAppliedAttestation {
    delivery_id: String,
    delivery_attempt_id: String,
    context_id: String,
    context_session_id: String,
    context_version_id: String,
    target_context_version: u64,
    snapshot_digest: String,
    managed_region_id: String,
    managed_region_digest: String,
    snapshot_digest_profile: String,
    managed_region_digest_profile: String,
    adapter_id: String,
    adapter_instance_id: String,
    agent_instance_id: String,
    boundary_id: String,
    inference_request_id: String,
    applied_at: String,
    authority_id: String,
    mac_hex: String,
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
    trusted_verifier: AttestationVerifier,
    state: BoundDeliveryState,
    attestation: Option<BoundAppliedAttestation>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum AttestationError {
    EmptyField(&'static str),
    IdentityMismatch(&'static str),
    InvalidDigest,
    DigestMismatch,
    InvalidVersion,
    InvalidSnapshot,
    InvalidState,
    InvalidAuthority,
    InvalidAttestationSignature,
}

impl fmt::Display for AttestationError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::EmptyField(field) => write!(formatter, "empty attestation field: {field}"),
            Self::IdentityMismatch(field) => {
                write!(formatter, "attestation identity mismatch: {field}")
            }
            Self::InvalidDigest => formatter.write_str("invalid SHA-256 digest"),
            Self::DigestMismatch => formatter.write_str("digest does not match committed bytes"),
            Self::InvalidVersion => formatter.write_str("target context version must be positive"),
            Self::InvalidSnapshot => {
                formatter.write_str("context snapshot is not canonical and valid")
            }
            Self::InvalidState => formatter.write_str("invalid delivery state"),
            Self::InvalidAuthority => formatter.write_str("invalid attestation authority"),
            Self::InvalidAttestationSignature => {
                formatter.write_str("invalid attestation signature")
            }
        }
    }
}

impl std::error::Error for AttestationError {}

pub struct AttestationAuthority {
    authority_id: String,
    secret_key: [u8; 32],
}

#[derive(Clone, Eq, PartialEq)]
pub struct AttestationVerifier {
    authority_id: String,
    verification_key: [u8; 32],
}

impl fmt::Debug for AttestationVerifier {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter
            .debug_struct("AttestationVerifier")
            .field("authority_id", &self.authority_id)
            .finish_non_exhaustive()
    }
}

impl DeliveryIdentity {
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        delivery_id: impl Into<String>,
        delivery_attempt_id: impl Into<String>,
        context_version_id: impl Into<String>,
        snapshot: &ContextSnapshot,
        managed_region_id: impl Into<String>,
        expected_managed_region_bytes: &[u8],
        adapter_id: impl Into<String>,
        adapter_instance_id: impl Into<String>,
        boundary_id: impl Into<String>,
        inference_request_id: impl Into<String>,
    ) -> Result<Self, AttestationError> {
        validate_snapshot(snapshot).map_err(|_| AttestationError::InvalidSnapshot)?;
        let canonical_snapshot = snapshot
            .serialize()
            .map_err(|_| AttestationError::InvalidSnapshot)?;
        let value = Self {
            delivery_id: delivery_id.into(),
            delivery_attempt_id: delivery_attempt_id.into(),
            context_id: snapshot.identity.context_id.as_str().to_owned(),
            context_session_id: snapshot.identity.session_id.as_str().to_owned(),
            context_version_id: context_version_id.into(),
            target_context_version: snapshot.context_version,
            snapshot_digest: snapshot_digest(canonical_snapshot.as_bytes()),
            managed_region_id: managed_region_id.into(),
            expected_managed_region_digest: managed_region_digest(expected_managed_region_bytes),
            adapter_id: adapter_id.into(),
            adapter_instance_id: adapter_instance_id.into(),
            agent_instance_id: snapshot.identity.agent_instance_id.as_str().to_owned(),
            boundary_id: boundary_id.into(),
            inference_request_id: inference_request_id.into(),
        };
        value.validate()?;
        Ok(value)
    }

    pub fn validate(&self) -> Result<(), AttestationError> {
        for (value, field) in [
            (self.delivery_id.as_str(), "delivery_id"),
            (self.delivery_attempt_id.as_str(), "delivery_attempt_id"),
            (self.context_id.as_str(), "context_id"),
            (self.context_session_id.as_str(), "context_session_id"),
            (self.context_version_id.as_str(), "context_version_id"),
            (self.managed_region_id.as_str(), "managed_region_id"),
            (self.adapter_id.as_str(), "adapter_id"),
            (self.adapter_instance_id.as_str(), "adapter_instance_id"),
            (self.agent_instance_id.as_str(), "agent_instance_id"),
            (self.boundary_id.as_str(), "boundary_id"),
            (self.inference_request_id.as_str(), "inference_request_id"),
        ] {
            nonempty(value, field)?;
        }
        if self.target_context_version == 0 {
            return Err(AttestationError::InvalidVersion);
        }
        validate_digest(&self.snapshot_digest)?;
        validate_digest(&self.expected_managed_region_digest)
    }

    pub fn delivery_id(&self) -> &str {
        &self.delivery_id
    }
    pub fn delivery_attempt_id(&self) -> &str {
        &self.delivery_attempt_id
    }
    pub fn context_id(&self) -> &str {
        &self.context_id
    }
    pub fn context_session_id(&self) -> &str {
        &self.context_session_id
    }
    pub fn context_version_id(&self) -> &str {
        &self.context_version_id
    }
    pub fn target_context_version(&self) -> u64 {
        self.target_context_version
    }
    pub fn snapshot_digest(&self) -> &str {
        &self.snapshot_digest
    }
    pub fn managed_region_id(&self) -> &str {
        &self.managed_region_id
    }
    pub fn expected_managed_region_digest(&self) -> &str {
        &self.expected_managed_region_digest
    }
    pub fn adapter_id(&self) -> &str {
        &self.adapter_id
    }
    pub fn adapter_instance_id(&self) -> &str {
        &self.adapter_instance_id
    }
    pub fn agent_instance_id(&self) -> &str {
        &self.agent_instance_id
    }
    pub fn boundary_id(&self) -> &str {
        &self.boundary_id
    }
    pub fn inference_request_id(&self) -> &str {
        &self.inference_request_id
    }
}

impl AttestationAuthority {
    pub fn verifier(&self) -> AttestationVerifier {
        AttestationVerifier {
            authority_id: self.authority_id.clone(),
            verification_key: self.secret_key,
        }
    }

    pub fn new(
        authority_id: impl Into<String>,
        secret_key: [u8; 32],
    ) -> Result<Self, AttestationError> {
        let authority_id = authority_id.into();
        if authority_id.trim().is_empty() || secret_key.iter().all(|byte| *byte == 0) {
            return Err(AttestationError::InvalidAuthority);
        }
        Ok(Self {
            authority_id,
            secret_key,
        })
    }

    pub fn issue_applied(
        &self,
        identity: &DeliveryIdentity,
        managed_region_bytes: &[u8],
        applied_at: impl Into<String>,
    ) -> Result<BoundAppliedAttestation, AttestationError> {
        identity.validate()?;
        let applied_at = applied_at.into();
        nonempty(&applied_at, "applied_at")?;
        verify_managed_region_digest(
            &identity.expected_managed_region_digest,
            managed_region_bytes,
        )?;
        let digest = managed_region_digest(managed_region_bytes);
        let mac_hex = mac(
            &self.secret_key,
            &self.authority_id,
            identity,
            &digest,
            &applied_at,
        );
        Ok(BoundAppliedAttestation {
            delivery_id: identity.delivery_id.clone(),
            delivery_attempt_id: identity.delivery_attempt_id.clone(),
            context_id: identity.context_id.clone(),
            context_session_id: identity.context_session_id.clone(),
            context_version_id: identity.context_version_id.clone(),
            target_context_version: identity.target_context_version,
            snapshot_digest: identity.snapshot_digest.clone(),
            managed_region_id: identity.managed_region_id.clone(),
            managed_region_digest: digest,
            snapshot_digest_profile: SNAPSHOT_DIGEST_PROFILE.to_owned(),
            managed_region_digest_profile: MANAGED_REGION_DIGEST_PROFILE.to_owned(),
            adapter_id: identity.adapter_id.clone(),
            adapter_instance_id: identity.adapter_instance_id.clone(),
            agent_instance_id: identity.agent_instance_id.clone(),
            boundary_id: identity.boundary_id.clone(),
            inference_request_id: identity.inference_request_id.clone(),
            applied_at,
            authority_id: self.authority_id.clone(),
            mac_hex,
        })
    }

    pub fn verify_applied(
        &self,
        identity: &DeliveryIdentity,
        attestation: &BoundAppliedAttestation,
        managed_region_bytes: &[u8],
    ) -> Result<(), AttestationError> {
        self.verifier()
            .verify_applied(identity, attestation, managed_region_bytes)
    }
}

impl AttestationVerifier {
    pub fn authority_id(&self) -> &str {
        &self.authority_id
    }

    pub fn verify_applied(
        &self,
        identity: &DeliveryIdentity,
        attestation: &BoundAppliedAttestation,
        managed_region_bytes: &[u8],
    ) -> Result<(), AttestationError> {
        attestation.validate_against(identity)?;
        if attestation.authority_id != self.authority_id {
            return Err(AttestationError::InvalidAttestationSignature);
        }
        verify_managed_region_digest(
            &identity.expected_managed_region_digest,
            managed_region_bytes,
        )?;
        verify_managed_region_digest(&attestation.managed_region_digest, managed_region_bytes)?;
        let expected = mac(
            &self.verification_key,
            &self.authority_id,
            identity,
            &attestation.managed_region_digest,
            &attestation.applied_at,
        );
        if !constant_time_eq(expected.as_bytes(), attestation.mac_hex.as_bytes()) {
            return Err(AttestationError::InvalidAttestationSignature);
        }
        Ok(())
    }
}

fn constant_time_eq(left: &[u8], right: &[u8]) -> bool {
    if left.len() != right.len() {
        return false;
    }
    left.iter()
        .zip(right)
        .fold(0_u8, |difference, (a, b)| difference | (a ^ b))
        == 0
}

impl BoundAppliedAttestation {
    fn validate_against(&self, identity: &DeliveryIdentity) -> Result<(), AttestationError> {
        identity.validate()?;
        if self.snapshot_digest_profile != SNAPSHOT_DIGEST_PROFILE
            || self.managed_region_digest_profile != MANAGED_REGION_DIGEST_PROFILE
        {
            return Err(AttestationError::InvalidDigest);
        }
        if self.target_context_version != identity.target_context_version {
            return Err(AttestationError::IdentityMismatch("target_context_version"));
        }
        for (field, actual, expected) in [
            (
                "delivery_id",
                self.delivery_id.as_str(),
                identity.delivery_id.as_str(),
            ),
            (
                "delivery_attempt_id",
                self.delivery_attempt_id.as_str(),
                identity.delivery_attempt_id.as_str(),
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
                "context_version_id",
                self.context_version_id.as_str(),
                identity.context_version_id.as_str(),
            ),
            (
                "managed_region_id",
                self.managed_region_id.as_str(),
                identity.managed_region_id.as_str(),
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
                "snapshot_digest",
                self.snapshot_digest.as_str(),
                identity.snapshot_digest.as_str(),
            ),
            (
                "boundary_id",
                self.boundary_id.as_str(),
                identity.boundary_id.as_str(),
            ),
            (
                "inference_request_id",
                self.inference_request_id.as_str(),
                identity.inference_request_id.as_str(),
            ),
        ] {
            nonempty(actual, field)?;
            if actual != expected {
                return Err(AttestationError::IdentityMismatch(field));
            }
        }
        if self.managed_region_digest != identity.expected_managed_region_digest {
            return Err(AttestationError::DigestMismatch);
        }
        validate_digest(&self.managed_region_digest)?;
        nonempty(&self.applied_at, "applied_at")?;
        nonempty(&self.authority_id, "authority_id")?;
        nonempty(&self.mac_hex, "mac_hex")
    }

    pub fn delivery_id(&self) -> &str {
        &self.delivery_id
    }
    pub fn delivery_attempt_id(&self) -> &str {
        &self.delivery_attempt_id
    }
    pub fn context_id(&self) -> &str {
        &self.context_id
    }
    pub fn context_session_id(&self) -> &str {
        &self.context_session_id
    }
    pub fn context_version_id(&self) -> &str {
        &self.context_version_id
    }
    pub fn target_context_version(&self) -> u64 {
        self.target_context_version
    }
    pub fn snapshot_digest(&self) -> &str {
        &self.snapshot_digest
    }
    pub fn managed_region_id(&self) -> &str {
        &self.managed_region_id
    }
    pub fn managed_region_digest(&self) -> &str {
        &self.managed_region_digest
    }
    pub fn snapshot_digest_profile(&self) -> &str {
        &self.snapshot_digest_profile
    }
    pub fn managed_region_digest_profile(&self) -> &str {
        &self.managed_region_digest_profile
    }
    pub fn adapter_id(&self) -> &str {
        &self.adapter_id
    }
    pub fn adapter_instance_id(&self) -> &str {
        &self.adapter_instance_id
    }
    pub fn agent_instance_id(&self) -> &str {
        &self.agent_instance_id
    }
    pub fn boundary_id(&self) -> &str {
        &self.boundary_id
    }
    pub fn inference_request_id(&self) -> &str {
        &self.inference_request_id
    }
    pub fn applied_at(&self) -> &str {
        &self.applied_at
    }
    pub fn authority_id(&self) -> &str {
        &self.authority_id
    }
}

impl BoundDeliveryRecord {
    pub fn new(
        identity: DeliveryIdentity,
        trusted_verifier: AttestationVerifier,
    ) -> Result<Self, AttestationError> {
        identity.validate()?;
        Ok(Self {
            identity,
            trusted_verifier,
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

    /// Applied is reachable only after the trusted verifier validates the
    /// exact attempt identity and recomputes the managed-region digest.
    pub fn verify_and_record_applied(
        &mut self,
        attestation: BoundAppliedAttestation,
        managed_region_bytes: &[u8],
    ) -> Result<(), AttestationError> {
        if self.state != BoundDeliveryState::Accepted {
            return Err(AttestationError::InvalidState);
        }
        self.trusted_verifier
            .verify_applied(&self.identity, &attestation, managed_region_bytes)?;
        self.attestation = Some(attestation);
        self.state = BoundDeliveryState::Applied;
        Ok(())
    }

    pub fn applied_attestation(&self) -> Option<&BoundAppliedAttestation> {
        self.attestation.as_ref()
    }
}
