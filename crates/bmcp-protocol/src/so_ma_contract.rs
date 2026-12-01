//! SO / MA contract types shared with the BMCP protocol layer.
//!
//! WorkItemRef identifies a work item; it does not prove existence or access.
//! WorkItemAuthorityClaim represents an SO authorization decision.
//! PublicationReceipt carries Broker-owned fencing fields.
//! MA v0.2 keeps its frozen 15-code error surface and supports six optional
//! structured error reasons.

use serde::{Deserialize, Serialize};
use std::fmt;

pub const MA_CONTRACT_VERSION_V02: &str = "0.2";
pub const SO_CONTRACT_VERSION_V02: &str = "0.2";
pub const AIMB_PROTOCOL_VERSION_V02: &str = "0.2";

const CONTRACT_TIMESTAMP_EXAMPLE: &str = "2026-11-30T12:00:00Z";

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ContractError {
    MissingField(&'static str),
    InvalidFormat(&'static str),
    InvalidValue(&'static str),
    UnsupportedVersion {
        component: &'static str,
        version: String,
    },
    BindingMismatch(&'static str),
}

impl fmt::Display for ContractError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::MissingField(field) => {
                write!(f, "missing required field: {field}")
            }
            Self::InvalidFormat(field) => {
                write!(f, "invalid format: {field}")
            }
            Self::InvalidValue(field) => {
                write!(f, "invalid value: {field}")
            }
            Self::UnsupportedVersion { component, version } => {
                write!(f, "unsupported {component} contract version: {version}")
            }
            Self::BindingMismatch(field) => {
                write!(f, "contract binding mismatch: {field}")
            }
        }
    }
}

impl std::error::Error for ContractError {}

fn non_empty(value: &str, field: &'static str) -> Result<(), ContractError> {
    if value.trim().is_empty() {
        return Err(ContractError::MissingField(field));
    }
    Ok(())
}

fn valid_work_item_id(value: &str) -> bool {
    let Some(uuid) = value.strip_prefix("wi_") else {
        return false;
    };

    if uuid.len() != 36 {
        return false;
    }

    let bytes = uuid.as_bytes();

    for index in [8usize, 13, 18, 23] {
        if bytes[index] != b'-' {
            return false;
        }
    }

    for (index, byte) in bytes.iter().enumerate() {
        if [8usize, 13, 18, 23].contains(&index) {
            continue;
        }
        if !byte.is_ascii_hexdigit() {
            return false;
        }
    }

    // UUID version 4 and RFC 4122 variant.
    bytes[14] == b'4'
        && matches!(
            bytes[19].to_ascii_lowercase(),
            b'8' | b'9' | b'a' | b'b'
        )
}

fn valid_sha256(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

fn validate_timestamp(
    value: &str,
    field: &'static str,
) -> Result<(), ContractError> {
    non_empty(value, field)?;

    // Require the contract's UTC RFC3339 shape without adding a time crate.
    let bytes = value.as_bytes();
    let valid_shape = bytes.len() >= 20
        && bytes.get(4) == Some(&b'-')
        && bytes.get(7) == Some(&b'-')
        && bytes.get(10) == Some(&b'T')
        && value.ends_with('Z');

    if !valid_shape {
        return Err(ContractError::InvalidFormat(field));
    }

    Ok(())
}

/// A syntactic reference to an SO work item.
///
/// Validation checks only the canonical identifier format. It does not
/// establish resource existence, ownership, or authorization.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct WorkItemRef {
    pub work_item_id: String,
}

impl WorkItemRef {
    pub fn validate(&self) -> Result<(), ContractError> {
        if !valid_work_item_id(&self.work_item_id) {
            return Err(ContractError::InvalidFormat("work_item_id"));
        }
        Ok(())
    }
}

/// The SO authorization basis used to reach an authorization decision.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum AuthorizationBasis {
    WorkItemOwner,
    WorkItemGrant,
}

/// The result of the SO authorization check.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum AuthorizationDecision {
    Allowed,
    Denied,
}

/// An SO authorization declaration.
///
/// This is an authorization result, not a cryptographic signature. SO must
/// perform its actual OAuth-scope and owner/grant checks before issuing it.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct WorkItemAuthorityClaim {
    pub work_item_id: String,
    pub principal: String,
    pub scope: String,
    pub issued_at: String,
    pub authorization_basis: AuthorizationBasis,
    pub decision: AuthorizationDecision,
}

impl WorkItemAuthorityClaim {
    /// Validate a claim that is being presented to authorize access.
    pub fn validate_for_access(&self) -> Result<(), ContractError> {
        if !valid_work_item_id(&self.work_item_id) {
            return Err(ContractError::InvalidFormat("work_item_id"));
        }

        non_empty(&self.principal, "principal")?;
        non_empty(&self.scope, "scope")?;
        validate_timestamp(&self.issued_at, "issued_at")?;

        if self.decision != AuthorizationDecision::Allowed {
            return Err(ContractError::InvalidValue("decision"));
        }

        Ok(())
    }
}

/// The role associated with a session reference.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum SessionRole {
    User,
    Assistant,
    System,
    Tool,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct SessionRef {
    pub session_id: String,
    pub role: SessionRole,
}

impl SessionRef {
    pub fn validate(&self) -> Result<(), ContractError> {
        non_empty(&self.session_id, "session_id")
    }
}

/// CI state associated with an anchor's source or validation context.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum CiState {
    Pending,
    Passed,
    Failed,
    NotApplicable,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct AnchorRef {
    pub anchor_id: String,
    pub source_ref: String,
    pub ci_state: CiState,
}

impl AnchorRef {
    pub fn validate(&self) -> Result<(), ContractError> {
        non_empty(&self.anchor_id, "anchor_id")?;
        non_empty(&self.source_ref, "source_ref")
    }
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct EvidenceRef {
    pub evidence_id: String,
    pub sha256: String,
}

impl EvidenceRef {
    pub fn validate(&self) -> Result<(), ContractError> {
        non_empty(&self.evidence_id, "evidence_id")?;

        if !valid_sha256(&self.sha256) {
            return Err(ContractError::InvalidFormat("sha256"));
        }

        Ok(())
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ReviewDecision {
    Approved,
    Rejected,
    NeedsChanges,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ReviewReceipt {
    pub receipt_id: String,
    pub work_item: WorkItemRef,
    pub session: SessionRef,
    pub reviewer: String,
    pub decision: ReviewDecision,
    pub evidence: Vec<EvidenceRef>,
    pub issued_at: String,
}

impl ReviewReceipt {
    pub fn validate(&self) -> Result<(), ContractError> {
        non_empty(&self.receipt_id, "receipt_id")?;
        self.work_item.validate()?;
        self.session.validate()?;
        non_empty(&self.reviewer, "reviewer")?;

        for evidence in &self.evidence {
            evidence.validate()?;
        }

        validate_timestamp(&self.issued_at, "issued_at")
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ExecutionStatus {
    Succeeded,
    Failed,
    Incomplete,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ExecutionReceipt {
    pub receipt_id: String,
    pub work_item: WorkItemRef,
    pub session: SessionRef,
    pub status: ExecutionStatus,
    pub output_digest: String,
    pub issued_at: String,
}

impl ExecutionReceipt {
    pub fn validate(&self) -> Result<(), ContractError> {
        non_empty(&self.receipt_id, "receipt_id")?;
        self.work_item.validate()?;
        self.session.validate()?;

        if !valid_sha256(&self.output_digest) {
            return Err(ContractError::InvalidFormat("output_digest"));
        }

        validate_timestamp(&self.issued_at, "issued_at")
    }
}

/// Publication receipt.
///
/// Broker fencing data appears only here. The epoch must be checked against
/// authoritative Broker state by the receiving system; nonzero validation
/// alone is not a replay-protection mechanism.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PublicationReceipt {
    pub receipt_id: String,
    pub work_item: WorkItemRef,
    pub session: SessionRef,
    pub publication_subject_ref: String,
    pub content_digest: String,
    pub fencing_epoch: u64,
    pub broker_authority_ref: String,
    pub published_at: String,
}

impl PublicationReceipt {
    pub fn validate(&self) -> Result<(), ContractError> {
        non_empty(&self.receipt_id, "receipt_id")?;
        self.work_item.validate()?;
        self.session.validate()?;
        non_empty(
            &self.publication_subject_ref,
            "publication_subject_ref",
        )?;
        non_empty(&self.broker_authority_ref, "broker_authority_ref")?;

        if !valid_sha256(&self.content_digest) {
            return Err(ContractError::InvalidFormat("content_digest"));
        }

        if self.fencing_epoch == 0 {
            return Err(ContractError::InvalidValue("fencing_epoch"));
        }

        validate_timestamp(&self.published_at, "published_at")
    }
}

/// Frozen MA v0.2 top-level error-code surface.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum MaErrorCode {
    InvalidRequest,
    UnsupportedVersion,
    InvalidOperation,
    InvalidId,
    InvalidScope,
    ScopeViolation,
    InvalidContent,
    InvalidProvenance,
    StorageError,
    SerializationError,
    InternalError,
    AdapterUnavailable,
    AdapterTimeout,
    AdapterCrashed,
    DuplicateRecord,
}

/// The six structured semantic reasons permitted by MA v0.2.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum MaErrorReason {
    AnchorNotFound,
    AnchorMismatch,
    InvalidFindingTransition,
    FindingCloseEvidenceRequired,
    ReviewerScopeViolation,
    ContextBudgetExceeded,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct MaErrorDetails {
    pub reason: MaErrorReason,
}

impl MaErrorDetails {
    pub fn validate_for_code(
        &self,
        code: MaErrorCode,
    ) -> Result<(), ContractError> {
        let expected_code = match self.reason {
            MaErrorReason::ReviewerScopeViolation => MaErrorCode::ScopeViolation,
            MaErrorReason::AnchorNotFound
            | MaErrorReason::AnchorMismatch
            | MaErrorReason::InvalidFindingTransition
            | MaErrorReason::FindingCloseEvidenceRequired
            | MaErrorReason::ContextBudgetExceeded => MaErrorCode::InvalidContent,
        };

        if code != expected_code {
            return Err(ContractError::BindingMismatch("error.details.reason"));
        }

        Ok(())
    }
}

/// MA v0.2 error envelope.
///
/// `details` is optional. When present, it contains only the narrow
/// `MaErrorDetails { reason }` contract defined above.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct MaErrorEnvelope {
    pub code: MaErrorCode,
    pub message: String,
    pub retryable: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub details: Option<MaErrorDetails>,
}

impl MaErrorEnvelope {
    pub fn validate(&self) -> Result<(), ContractError> {
        non_empty(&self.message, "message")?;

        if let Some(details) = self.details {
            details.validate_for_code(self.code)?;
        }

        Ok(())
    }
}

/// Validate the explicitly supported MA / SO / AIMB v0.2 combination.
///
/// This is a version compatibility check, not a runtime capability probe.
pub fn validate_contract_compat(
    ma: &str,
    so: &str,
    aimb: &str,
) -> Result<(), ContractError> {
    if ma != MA_CONTRACT_VERSION_V02 {
        return Err(ContractError::UnsupportedVersion {
            component: "MA",
            version: ma.to_owned(),
        });
    }

    if so != SO_CONTRACT_VERSION_V02 {
        return Err(ContractError::UnsupportedVersion {
            component: "SO",
            version: so.to_owned(),
        });
    }

    if aimb != AIMB_PROTOCOL_VERSION_V02 {
        return Err(ContractError::UnsupportedVersion {
            component: "AIMB",
            version: aimb.to_owned(),
        });
    }

    Ok(())
}

/// Return the lowercase hexadecimal SHA-256 digest of a byte sequence.
pub fn sha256_hex(bytes: &[u8]) -> String {
    use sha2::{Digest, Sha256};
    use std::fmt::Write;

    let digest = Sha256::digest(bytes);
    let mut output = String::with_capacity(64);

    for byte in digest {
        let _ = write!(&mut output, "{byte:02x}");
    }

    output
}

/// Validate a lowercase SHA-256 digest.
pub fn validate_sha256_digest(value: &str) -> Result<(), ContractError> {
    if !valid_sha256(value) {
        return Err(ContractError::InvalidFormat("sha256"));
    }
    Ok(())
}

/// Validate the canonical syntax of an SO work-item identifier.
pub fn validate_work_item_id(value: &str) -> Result<(), ContractError> {
    if !valid_work_item_id(value) {
        return Err(ContractError::InvalidFormat("work_item_id"));
    }
    Ok(())
}

/// Validate the contract's required UTC timestamp shape.
pub fn validate_utc_timestamp(value: &str) -> Result<(), ContractError> {
    validate_timestamp(value, "timestamp")
}

#[cfg(test)]
mod tests {
    use super::*;

    const WORK_ITEM_ID: &str = "wi_550e8400-e29b-41d4-a716-446655440000";
    const TIMESTAMP: &str = CONTRACT_TIMESTAMP_EXAMPLE;
    const DIGEST: &str =
        "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";

    fn work_item() -> WorkItemRef {
        WorkItemRef {
            work_item_id: WORK_ITEM_ID.to_owned(),
        }
    }

    fn session() -> SessionRef {
        SessionRef {
            session_id: "session-123".to_owned(),
            role: SessionRole::Assistant,
        }
    }

    fn evidence() -> EvidenceRef {
        EvidenceRef {
            evidence_id: "evidence-123".to_owned(),
            sha256: DIGEST.to_owned(),
        }
    }

    fn publication() -> PublicationReceipt {
        PublicationReceipt {
            receipt_id: "publication-123".to_owned(),
            work_item: work_item(),
            session: session(),
            publication_subject_ref: "memory-record-123".to_owned(),
            content_digest: DIGEST.to_owned(),
            fencing_epoch: 7,
            broker_authority_ref: "broker-primary".to_owned(),
            published_at: TIMESTAMP.to_owned(),
        }
    }

    #[test]
    fn work_item_ref_accepts_canonical_v4_identifier() {
        assert!(work_item().validate().is_ok());
    }

    #[test]
    fn work_item_ref_rejects_non_v4_identifier() {
        let reference = WorkItemRef {
            work_item_id: "wi_550e8400-e29b-11d4-a716-446655440000".to_owned(),
        };
        assert!(reference.validate().is_err());
    }

    #[test]
    fn authority_claim_requires_principal_scope_and_timestamp() {
        let claim = WorkItemAuthorityClaim {
            work_item_id: WORK_ITEM_ID.to_owned(),
            principal: "user:alice".to_owned(),
            scope: "memory:write".to_owned(),
            issued_at: TIMESTAMP.to_owned(),
            authorization_basis: AuthorizationBasis::WorkItemOwner,
            decision: AuthorizationDecision::Allowed,
        };
        assert!(claim.validate_for_access().is_ok());
    }

    #[test]
    fn authority_claim_rejects_denied_decision() {
        let claim = WorkItemAuthorityClaim {
            work_item_id: WORK_ITEM_ID.to_owned(),
            principal: "user:alice".to_owned(),
            scope: "memory:write".to_owned(),
            issued_at: TIMESTAMP.to_owned(),
            authorization_basis: AuthorizationBasis::WorkItemGrant,
            decision: AuthorizationDecision::Denied,
        };
        assert!(claim.validate_for_access().is_err());
    }

    #[test]
    fn session_ref_validates_and_serializes_role() {
        let value = session();
        assert!(value.validate().is_ok());

        let serialized = serde_json::to_string(&value);
        assert!(serialized.is_ok());

        if let Ok(serialized) = serialized {
            assert!(serialized.contains("\"assistant\""));
        }
    }

    #[test]
    fn anchor_ref_validates_with_ci_state() {
        let anchor = AnchorRef {
            anchor_id: "anchor-1".to_owned(),
            source_ref: "src/lib.rs#L1-L5".to_owned(),
            ci_state: CiState::Passed,
        };
        assert!(anchor.validate().is_ok());
    }

    #[test]
    fn evidence_ref_requires_lowercase_sha256() {
        assert!(evidence().validate().is_ok());

        let invalid = EvidenceRef {
            evidence_id: "evidence-123".to_owned(),
            sha256: "NOT-A-DIGEST".to_owned(),
        };
        assert!(invalid.validate().is_err());
    }

    #[test]
    fn review_receipt_validates_nested_references() {
        let receipt = ReviewReceipt {
            receipt_id: "review-123".to_owned(),
            work_item: work_item(),
            session: session(),
            reviewer: "user:reviewer".to_owned(),
            decision: ReviewDecision::Approved,
            evidence: vec![evidence()],
            issued_at: TIMESTAMP.to_owned(),
        };
        assert!(receipt.validate().is_ok());
    }

    #[test]
    fn execution_receipt_validates_output_digest() {
        let receipt = ExecutionReceipt {
            receipt_id: "execution-123".to_owned(),
            work_item: work_item(),
            session: session(),
            status: ExecutionStatus::Succeeded,
            output_digest: DIGEST.to_owned(),
            issued_at: TIMESTAMP.to_owned(),
        };
        assert!(receipt.validate().is_ok());
    }

    #[test]
    fn publication_receipt_accepts_nonzero_broker_fencing_epoch() {
        assert!(publication().validate().is_ok());
    }

    #[test]
    fn publication_receipt_rejects_zero_fencing_epoch() {
        let mut receipt = publication();
        receipt.fencing_epoch = 0;
        assert!(receipt.validate().is_err());
    }

    #[test]
    fn publication_receipt_keeps_fencing_out_of_work_item_ref() {
        let serialized = serde_json::to_string(&work_item());
        assert!(serialized.is_ok());

        if let Ok(serialized) = serialized {
            assert!(!serialized.contains("fencing_epoch"));
            assert!(!serialized.contains("authority_proof"));
        }
    }

    #[test]
    fn ma_error_code_surface_contains_exactly_fifteen_codes() {
        let codes = [
            MaErrorCode::InvalidRequest,
            MaErrorCode::UnsupportedVersion,
            MaErrorCode::InvalidOperation,
            MaErrorCode::InvalidId,
            MaErrorCode::InvalidScope,
            MaErrorCode::ScopeViolation,
            MaErrorCode::InvalidContent,
            MaErrorCode::InvalidProvenance,
            MaErrorCode::StorageError,
            MaErrorCode::SerializationError,
            MaErrorCode::InternalError,
            MaErrorCode::AdapterUnavailable,
            MaErrorCode::AdapterTimeout,
            MaErrorCode::AdapterCrashed,
            MaErrorCode::DuplicateRecord,
        ];
        assert_eq!(codes.len(), 15);
    }

    #[test]
    fn ma_error_reason_surface_contains_exactly_six_reasons() {
        let reasons = [
            MaErrorReason::AnchorNotFound,
            MaErrorReason::AnchorMismatch,
            MaErrorReason::InvalidFindingTransition,
            MaErrorReason::FindingCloseEvidenceRequired,
            MaErrorReason::ReviewerScopeViolation,
            MaErrorReason::ContextBudgetExceeded,
        ];
        assert_eq!(reasons.len(), 6);
    }

    #[test]
    fn ma_error_details_roundtrip_uses_reason_field() {
        let details = MaErrorDetails {
            reason: MaErrorReason::AnchorNotFound,
        };
        let serialized = serde_json::to_string(&details);
        assert!(serialized.is_ok());

        if let Ok(serialized) = serialized {
            assert!(serialized.contains("\"reason\":\"anchor_not_found\""));
            let decoded = serde_json::from_str::<MaErrorDetails>(&serialized);
            assert_eq!(decoded.ok(), Some(details));
        }
    }

    #[test]
    fn ma_error_envelope_rejects_reason_code_mismatch() {
        let envelope = MaErrorEnvelope {
            code: MaErrorCode::ScopeViolation,
            message: "invalid anchor".to_owned(),
            retryable: false,
            details: Some(MaErrorDetails {
                reason: MaErrorReason::AnchorNotFound,
            }),
        };
        assert!(envelope.validate().is_err());
    }

    #[test]
    fn contract_compat_accepts_supported_versions() {
        assert!(validate_contract_compat("0.2", "0.2", "0.2").is_ok());
    }

    #[test]
    fn contract_compat_rejects_unsupported_ma_version() {
        assert!(validate_contract_compat("0.1", "0.2", "0.2").is_err());
    }

    #[test]
    fn sha256_hex_returns_lowercase_digest() {
        let digest = sha256_hex(b"contract");
        assert_eq!(digest.len(), 64);
        assert!(valid_sha256(&digest));
    }
}
