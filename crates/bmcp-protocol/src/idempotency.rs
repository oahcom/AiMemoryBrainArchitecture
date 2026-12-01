//! BMCP H idempotency namespace and replay-boundary receipt types.
//!
//! This module is an in-process reference implementation only. It does not
//! claim durable persistence, crash recovery, or multi-replica linearizability.
//!
//! Receipt digest/signature algorithms, canonical serialization, issuer trust,
//! and key profiles remain OPEN pending H/I registration and acceptance.
//! Cryptographic verification therefore fails closed with `Unsupported`.

use serde::{Deserialize, Serialize};
use std::error::Error;
use std::fmt;

pub const RECEIPT_SCHEMA: &str = "h-idempotency-receipt/0.1";

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum IdempotencyError {
    InvalidJson(String),
    InvalidField(&'static str),
    InvalidReceiptSchema(String),
    InvalidState(&'static str),
    IdentityComponentTooLarge,
    ImmutableFieldChanged(&'static str),
    Unsupported(&'static str),
}

impl fmt::Display for IdempotencyError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::InvalidJson(message) => {
                write!(f, "invalid idempotency receipt JSON: {message}")
            }
            Self::InvalidField(field) => {
                write!(f, "invalid or empty receipt field: {field}")
            }
            Self::InvalidReceiptSchema(schema) => {
                write!(f, "unsupported receipt schema: {schema}")
            }
            Self::InvalidState(message) => write!(f, "invalid receipt state: {message}"),
            Self::IdentityComponentTooLarge => {
                write!(f, "idempotency identity component is too large")
            }
            Self::ImmutableFieldChanged(field) => {
                write!(f, "immutable receipt field changed: {field}")
            }
            Self::Unsupported(feature) => {
                write!(
                    f,
                    "unsupported operation while crypto profile is OPEN: {feature}"
                )
            }
        }
    }
}

impl Error for IdempotencyError {}

/// The namespace dimensions owned by H for a logical operation.
///
/// Agent and Session are request/authorization attributes, not implicit
/// namespace dimensions. Transport attempts are represented separately.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct IdempotencyNamespace {
    pub authority_ref: String,
    pub tenant_or_scope_ref: String,
    pub operation_kind: String,
    pub key_profile: String,
    pub idempotency_key: String,
}

impl IdempotencyNamespace {
    fn validate(&self) -> Result<(), IdempotencyError> {
        require_non_empty(&self.authority_ref, "namespace.authority_ref")?;
        require_non_empty(&self.tenant_or_scope_ref, "namespace.tenant_or_scope_ref")?;
        require_non_empty(&self.operation_kind, "namespace.operation_kind")?;
        require_non_empty(&self.key_profile, "namespace.key_profile")?;
        require_non_empty(&self.idempotency_key, "namespace.idempotency_key")
    }
}

/// Request digest metadata supplied under a separately registered profile.
///
/// This type is structural only. It does not define or verify a digest
/// algorithm, canonical JSON representation, or cryptographic profile.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RequestDigest {
    pub profile: String,
    pub value: String,
}

impl RequestDigest {
    fn validate(&self) -> Result<(), IdempotencyError> {
        require_non_empty(&self.profile, "request_digest.profile")?;
        require_non_empty(&self.value, "request_digest.value")
    }
}

/// H receipt issuer references. Trust and key status belong to I.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ReceiptIssuer {
    pub authority_ref: String,
    pub key_ref: String,
}

impl ReceiptIssuer {
    fn validate(&self) -> Result<(), IdempotencyError> {
        require_non_empty(&self.authority_ref, "issuer.authority_ref")?;
        require_non_empty(&self.key_ref, "issuer.key_ref")
    }
}

/// Receipt integrity metadata. It is not cryptographically verified here.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ReceiptIntegrity {
    pub profile: String,
    pub digest: String,
    pub proof_ref: String,
}

impl ReceiptIntegrity {
    fn validate(&self) -> Result<(), IdempotencyError> {
        require_non_empty(&self.profile, "integrity.profile")?;
        require_non_empty(&self.digest, "integrity.digest")?;
        require_non_empty(&self.proof_ref, "integrity.proof_ref")
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum ReceiptState {
    #[serde(rename = "PENDING")]
    Pending,
    #[serde(rename = "SUCCEEDED")]
    Succeeded,
    #[serde(rename = "FAILED")]
    Failed,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum ReceiptDisposition {
    #[serde(rename = "NEW")]
    New,
    #[serde(rename = "DUPLICATE")]
    Duplicate,
    #[serde(rename = "CONFLICT")]
    Conflict,
}

/// Structurally validated H idempotency receipt.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct IdempotencyReceipt {
    pub receipt_schema: String,
    pub receipt_id: String,
    pub protocol_domain: String,
    pub namespace: IdempotencyNamespace,
    pub logical_operation_id: String,
    pub request_digest: RequestDigest,
    pub final_request_boundary_ref: String,
    pub first_attempt_id: String,
    pub observed_attempt_id: String,
    pub receipt_state: ReceiptState,
    pub disposition: ReceiptDisposition,
    pub admitted_at: String,
    pub terminal_at: Option<String>,
    pub domain_commit_ref: Option<String>,
    pub c_outcome_ref: Option<String>,
    pub applied_attestation_ref: Option<String>,
    pub issuer: ReceiptIssuer,
    pub integrity: ReceiptIntegrity,
}

impl IdempotencyReceipt {
    /// Parse a receipt while rejecting unknown or missing fields.
    ///
    /// Struct deserialization rejects duplicate struct fields, and
    /// `deny_unknown_fields` applies recursively to each nested receipt type.
    pub fn parse_strict(input: &str) -> Result<Self, IdempotencyError> {
        let receipt: Self = serde_json::from_str(input)
            .map_err(|error| IdempotencyError::InvalidJson(error.to_string()))?;
        receipt.validate_structure()?;
        Ok(receipt)
    }

    /// Validate every receipt field and the receipt-state timestamp relation.
    ///
    /// This is structural validation only; it does not authenticate integrity
    /// metadata, verify an issuer, or select a cryptographic profile.
    pub fn validate_structure(&self) -> Result<(), IdempotencyError> {
        if self.receipt_schema != RECEIPT_SCHEMA {
            return Err(IdempotencyError::InvalidReceiptSchema(
                self.receipt_schema.clone(),
            ));
        }

        require_non_empty(&self.receipt_id, "receipt_id")?;
        require_non_empty(&self.protocol_domain, "protocol_domain")?;
        self.namespace.validate()?;
        require_non_empty(&self.logical_operation_id, "logical_operation_id")?;
        self.request_digest.validate()?;
        require_non_empty(
            &self.final_request_boundary_ref,
            "final_request_boundary_ref",
        )?;
        require_non_empty(&self.first_attempt_id, "first_attempt_id")?;
        require_non_empty(&self.observed_attempt_id, "observed_attempt_id")?;
        require_non_empty(&self.admitted_at, "admitted_at")?;

        validate_optional_ref(&self.terminal_at, "terminal_at")?;
        validate_optional_ref(&self.domain_commit_ref, "domain_commit_ref")?;
        validate_optional_ref(&self.c_outcome_ref, "c_outcome_ref")?;
        validate_optional_ref(&self.applied_attestation_ref, "applied_attestation_ref")?;

        self.issuer.validate()?;
        self.integrity.validate()?;

        match (self.receipt_state, self.terminal_at.as_deref()) {
            (ReceiptState::Pending, None) => {}
            (ReceiptState::Pending, Some(_)) => {
                return Err(IdempotencyError::InvalidState(
                    "PENDING receipt must have terminal_at=null",
                ));
            }
            (ReceiptState::Succeeded | ReceiptState::Failed, Some(_)) => {}
            (ReceiptState::Succeeded | ReceiptState::Failed, None) => {
                return Err(IdempotencyError::InvalidState(
                    "terminal receipt must have a terminal_at value",
                ));
            }
        }

        Ok(())
    }

    /// Fail closed because the receipt integrity crypto profile remains OPEN.
    pub fn verify_integrity(&self) -> Result<(), IdempotencyError> {
        Err(IdempotencyError::Unsupported(
            "receipt digest/signature verification",
        ))
    }

    /// Fail closed because issuer trust and key registration belong to I.
    pub fn verify_issuer(&self) -> Result<(), IdempotencyError> {
        Err(IdempotencyError::Unsupported(
            "issuer trust-anchor and key verification",
        ))
    }

    /// Return the complete H identity represented by this receipt.
    pub fn identity(&self) -> IdempotencyIdentity {
        IdempotencyIdentity {
            protocol_domain: self.protocol_domain.clone(),
            namespace: self.namespace.clone(),
        }
    }
}

/// Compare the receipt fields that become immutable at admission.
///
/// Attempt observations and the other explicitly mutable/projection fields
/// are intentionally excluded. This function does not verify crypto metadata.
pub fn ensure_immutable_fields_unchanged(
    admitted: &IdempotencyReceipt,
    candidate: &IdempotencyReceipt,
) -> Result<(), IdempotencyError> {
    if admitted.receipt_id != candidate.receipt_id {
        return Err(IdempotencyError::ImmutableFieldChanged("receipt_id"));
    }
    if admitted.protocol_domain != candidate.protocol_domain {
        return Err(IdempotencyError::ImmutableFieldChanged("protocol_domain"));
    }
    if admitted.namespace != candidate.namespace {
        return Err(IdempotencyError::ImmutableFieldChanged("namespace"));
    }
    if admitted.logical_operation_id != candidate.logical_operation_id {
        return Err(IdempotencyError::ImmutableFieldChanged(
            "logical_operation_id",
        ));
    }
    if admitted.request_digest != candidate.request_digest {
        return Err(IdempotencyError::ImmutableFieldChanged("request_digest"));
    }
    if admitted.final_request_boundary_ref != candidate.final_request_boundary_ref {
        return Err(IdempotencyError::ImmutableFieldChanged(
            "final_request_boundary_ref",
        ));
    }
    if admitted.first_attempt_id != candidate.first_attempt_id {
        return Err(IdempotencyError::ImmutableFieldChanged("first_attempt_id"));
    }

    Ok(())
}

/// Complete H idempotency identity.
///
/// The encoding uses a version tag and byte-length-prefixed UTF-8 components.
/// It is not a cryptographic digest.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct IdempotencyIdentity {
    pub protocol_domain: String,
    pub namespace: IdempotencyNamespace,
}

impl IdempotencyIdentity {
    pub fn encode(&self) -> Result<Vec<u8>, IdempotencyError> {
        self.namespace.validate()?;
        require_non_empty(&self.protocol_domain, "protocol_domain")?;

        encode_components(&[
            "h-idempotency-identity/0.1",
            &self.protocol_domain,
            &self.namespace.authority_ref,
            &self.namespace.tenant_or_scope_ref,
            &self.namespace.operation_kind,
            &self.namespace.key_profile,
            &self.namespace.idempotency_key,
        ])
    }
}

fn require_non_empty(value: &str, field: &'static str) -> Result<(), IdempotencyError> {
    if value.trim().is_empty() {
        return Err(IdempotencyError::InvalidField(field));
    }
    Ok(())
}

fn validate_optional_ref(
    value: &Option<String>,
    field: &'static str,
) -> Result<(), IdempotencyError> {
    if let Some(value) = value {
        require_non_empty(value, field)?;
    }
    Ok(())
}

fn encode_components(components: &[&str]) -> Result<Vec<u8>, IdempotencyError> {
    let mut encoded = Vec::new();

    for component in components {
        let bytes = component.as_bytes();
        let length =
            u64::try_from(bytes.len()).map_err(|_| IdempotencyError::IdentityComponentTooLarge)?;
        encoded.extend_from_slice(&length.to_be_bytes());
        encoded.extend_from_slice(bytes);
    }

    Ok(encoded)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn length_prefix_encoding_distinguishes_adjacent_components() {
        let left = encode_components(&["a", "bc"]);
        let right = encode_components(&["ab", "c"]);

        assert!(left.is_ok());
        assert!(right.is_ok());
        assert_ne!(left.unwrap_or_default(), right.unwrap_or_default());
    }

    #[test]
    fn complete_identity_includes_every_namespace_dimension() {
        let base = IdempotencyIdentity {
            protocol_domain: "bmcp".to_owned(),
            namespace: IdempotencyNamespace {
                authority_ref: "authority-a".to_owned(),
                tenant_or_scope_ref: "tenant-a".to_owned(),
                operation_kind: "write".to_owned(),
                key_profile: "opaque-v1".to_owned(),
                idempotency_key: "same-key".to_owned(),
            },
        };
        let mut changed = base.clone();
        changed.namespace.authority_ref = "authority-b".to_owned();

        assert_ne!(base.encode(), changed.encode());
    }

    #[test]
    fn crypto_verification_fails_closed() {
        let receipt = sample_receipt();

        assert!(matches!(
            receipt.verify_integrity(),
            Err(IdempotencyError::Unsupported(_))
        ));
        assert!(matches!(
            receipt.verify_issuer(),
            Err(IdempotencyError::Unsupported(_))
        ));
    }

    fn sample_receipt() -> IdempotencyReceipt {
        IdempotencyReceipt {
            receipt_schema: RECEIPT_SCHEMA.to_owned(),
            receipt_id: "receipt-1".to_owned(),
            protocol_domain: "bmcp".to_owned(),
            namespace: IdempotencyNamespace {
                authority_ref: "authority-1".to_owned(),
                tenant_or_scope_ref: "tenant-1".to_owned(),
                operation_kind: "write".to_owned(),
                key_profile: "opaque-v1".to_owned(),
                idempotency_key: "key-1".to_owned(),
            },
            logical_operation_id: "operation-1".to_owned(),
            request_digest: RequestDigest {
                profile: "open-profile".to_owned(),
                value: "opaque-value".to_owned(),
            },
            final_request_boundary_ref: "boundary-1".to_owned(),
            first_attempt_id: "attempt-1".to_owned(),
            observed_attempt_id: "attempt-1".to_owned(),
            receipt_state: ReceiptState::Pending,
            disposition: ReceiptDisposition::New,
            admitted_at: "2026-12-01T00:00:00Z".to_owned(),
            terminal_at: None,
            domain_commit_ref: None,
            c_outcome_ref: None,
            applied_attestation_ref: None,
            issuer: ReceiptIssuer {
                authority_ref: "h-authority".to_owned(),
                key_ref: "key-ref".to_owned(),
            },
            integrity: ReceiptIntegrity {
                profile: "open-profile".to_owned(),
                digest: "opaque-digest".to_owned(),
                proof_ref: "proof-ref".to_owned(),
            },
        }
    }
}
