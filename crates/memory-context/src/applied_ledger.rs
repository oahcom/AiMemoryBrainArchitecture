//! G-owned Applied Ledger domain types, deterministic canonical hashing,
//! authority evaluation gate, and persistence port abstraction.
//!
//! Core invariants:
//! - `ValidatedAppliedDecision` has strictly private fields and intentionally
//!   does not implement `Deserialize`, ensuring only `GAppliedAuthority::evaluate`
//!   can mint a Full Applied decision after all identity, forget-fence, C outcome,
//!   and 7-gate checks pass.
//! - `memory-context` (Owner G) never depends on concrete storage backends such
//!   as `memory-storage-sqlite`; concrete stores implement `AppliedLedgerStore`.

use std::collections::BTreeMap;
use std::fmt;

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

/// Domain separator for `GAppliedIdentityKey` (includes trailing NUL byte `\0`).
pub const IDENTITY_DOMAIN_SEPARATOR: &[u8] = b"AIMBA-G-APPLIED-IDENTITY-v1\0";

/// Domain separator for `EvidenceSetDigest` (includes trailing NUL byte `\0`).
pub const EVIDENCE_DOMAIN_SEPARATOR: &[u8] = b"AIMBA-G-APPLIED-EVIDENCE-v1\0";

/// Minimum character length for `forget_fence_currentness_proof_digest`.
pub const MIN_FORGET_FENCE_DIGEST_LEN: usize = 16;

/// Validation errors returned when inputs fail fail-closed structural checks.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub enum AppliedDecisionError {
    /// A required string field was empty or contained only whitespace.
    EmptyField { field: String },
    /// A digest or hex identifier failed structural validation.
    InvalidDigest { field: String, reason: String },
}

impl fmt::Display for AppliedDecisionError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::EmptyField { field } => {
                write!(f, "required field `{field}` must not be empty or whitespace")
            }
            Self::InvalidDigest { field, reason } => {
                write!(f, "invalid digest in field `{field}`: {reason}")
            }
        }
    }
}

impl std::error::Error for AppliedDecisionError {}

/// Four-field D-owned ForgetFence currentness carrier.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ForgetFenceCurrentnessCarrier {
    pub forget_fence_currentness_proof_ref: String,
    pub forget_fence_currentness_proof_digest: String,
    pub forget_fence_namespace_ref: String,
    pub forget_fence_generation_high_water: u64,
}

impl ForgetFenceCurrentnessCarrier {
    /// Fail-closed structural validation:
    /// - all three string references must be non-empty and not whitespace-only;
    /// - `forget_fence_currentness_proof_digest` must be at least 16 characters
    ///   and contain no whitespace.
    pub fn validate(&self) -> Result<(), AppliedDecisionError> {
        validate_non_empty(
            "forget_fence_currentness_proof_ref",
            &self.forget_fence_currentness_proof_ref,
        )?;
        validate_non_empty(
            "forget_fence_currentness_proof_digest",
            &self.forget_fence_currentness_proof_digest,
        )?;
        validate_non_empty(
            "forget_fence_namespace_ref",
            &self.forget_fence_namespace_ref,
        )?;

        if self
            .forget_fence_currentness_proof_digest
            .chars()
            .any(char::is_whitespace)
        {
            return Err(AppliedDecisionError::InvalidDigest {
                field: "forget_fence_currentness_proof_digest".to_string(),
                reason: "digest must not contain whitespace".to_string(),
            });
        }

        if self.forget_fence_currentness_proof_digest.chars().count() < MIN_FORGET_FENCE_DIGEST_LEN
        {
            return Err(AppliedDecisionError::InvalidDigest {
                field: "forget_fence_currentness_proof_digest".to_string(),
                reason: format!(
                    "digest length must be at least {MIN_FORGET_FENCE_DIGEST_LEN} characters"
                ),
            });
        }

        Ok(())
    }

    fn to_canonical_value(&self) -> CanonicalJsonValue {
        let mut map = BTreeMap::new();
        map.insert(
            "forget_fence_currentness_proof_digest".to_string(),
            CanonicalJsonValue::Str(self.forget_fence_currentness_proof_digest.clone()),
        );
        map.insert(
            "forget_fence_currentness_proof_ref".to_string(),
            CanonicalJsonValue::Str(self.forget_fence_currentness_proof_ref.clone()),
        );
        map.insert(
            "forget_fence_generation_high_water".to_string(),
            CanonicalJsonValue::U64(self.forget_fence_generation_high_water),
        );
        map.insert(
            "forget_fence_namespace_ref".to_string(),
            CanonicalJsonValue::Str(self.forget_fence_namespace_ref.clone()),
        );
        CanonicalJsonValue::Object(map)
    }
}

/// Domain-separated SHA-256 hex digest identifying a `GAppliedIdentity`.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Hash, Serialize, Deserialize)]
pub struct GAppliedIdentityKey(String);

impl GAppliedIdentityKey {
    /// Returns the lowercase hexadecimal digest string.
    pub fn as_str(&self) -> &str {
        &self.0
    }

    /// Consumes the key and returns the inner hex string.
    pub fn into_inner(self) -> String {
        self.0
    }

    /// Reconstructs a key from a stored 64-character hexadecimal SHA-256 string.
    pub fn from_hex(hex: impl Into<String>) -> Result<Self, AppliedDecisionError> {
        let hex = hex.into();
        if hex.len() != 64 || !hex.bytes().all(|b| b.is_ascii_hexdigit()) {
            return Err(AppliedDecisionError::InvalidDigest {
                field: "identity_key".to_string(),
                reason: "expected 64-character ASCII hex SHA-256 digest".to_string(),
            });
        }
        Ok(Self(hex.to_ascii_lowercase()))
    }
}

impl AsRef<str> for GAppliedIdentityKey {
    fn as_ref(&self) -> &str {
        self.as_str()
    }
}

impl fmt::Display for GAppliedIdentityKey {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

impl From<GAppliedIdentityKey> for String {
    fn from(value: GAppliedIdentityKey) -> Self {
        value.0
    }
}

/// Strictly 9-field logical identity for a G-Applied ledger entry.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct GAppliedIdentity {
    pub context_id: String,
    pub context_version: String,
    pub delivery_id: String,
    pub delivery_attempt_id: String,
    pub inference_request_id: String,
    pub final_request_boundary_id: String,
    pub provider_attempt_ref: String,
    pub h_delivery_binding_ref: String,
    pub coc_participant_ref: String,
}

impl GAppliedIdentity {
    /// Validates that all 9 identity fields are non-empty and not whitespace-only.
    pub fn validate(&self) -> Result<(), AppliedDecisionError> {
        validate_non_empty("context_id", &self.context_id)?;
        validate_non_empty("context_version", &self.context_version)?;
        validate_non_empty("delivery_id", &self.delivery_id)?;
        validate_non_empty("delivery_attempt_id", &self.delivery_attempt_id)?;
        validate_non_empty("inference_request_id", &self.inference_request_id)?;
        validate_non_empty(
            "final_request_boundary_id",
            &self.final_request_boundary_id,
        )?;
        validate_non_empty("provider_attempt_ref", &self.provider_attempt_ref)?;
        validate_non_empty("h_delivery_binding_ref", &self.h_delivery_binding_ref)?;
        validate_non_empty("coc_participant_ref", &self.coc_participant_ref)?;
        Ok(())
    }

    /// Produces deterministic, lexicographically sorted compact canonical JSON
    /// independent of `serde_json/preserve_order`.
    pub fn canonical_json(&self) -> String {
        let mut map = BTreeMap::new();
        map.insert(
            "coc_participant_ref".to_string(),
            CanonicalJsonValue::Str(self.coc_participant_ref.clone()),
        );
        map.insert(
            "context_id".to_string(),
            CanonicalJsonValue::Str(self.context_id.clone()),
        );
        map.insert(
            "context_version".to_string(),
            CanonicalJsonValue::Str(self.context_version.clone()),
        );
        map.insert(
            "delivery_attempt_id".to_string(),
            CanonicalJsonValue::Str(self.delivery_attempt_id.clone()),
        );
        map.insert(
            "delivery_id".to_string(),
            CanonicalJsonValue::Str(self.delivery_id.clone()),
        );
        map.insert(
            "final_request_boundary_id".to_string(),
            CanonicalJsonValue::Str(self.final_request_boundary_id.clone()),
        );
        map.insert(
            "h_delivery_binding_ref".to_string(),
            CanonicalJsonValue::Str(self.h_delivery_binding_ref.clone()),
        );
        map.insert(
            "inference_request_id".to_string(),
            CanonicalJsonValue::Str(self.inference_request_id.clone()),
        );
        map.insert(
            "provider_attempt_ref".to_string(),
            CanonicalJsonValue::Str(self.provider_attempt_ref.clone()),
        );
        encode_canonical_json(&CanonicalJsonValue::Object(map))
    }

    /// Computes `hex(SHA-256(b"AIMBA-G-APPLIED-IDENTITY-v1\0" || canonical_identity_json_bytes))`.
    pub fn identity_key(&self) -> GAppliedIdentityKey {
        let canonical = self.canonical_json();
        GAppliedIdentityKey(domain_separated_sha256_hex(
            IDENTITY_DOMAIN_SEPARATOR,
            canonical.as_bytes(),
        ))
    }
}

/// Terminal or unresolved submission outcome reported by Owner C.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum CSubmitOutcomeKind {
    HandoffAccepted,
    HandoffRejected,
    NotInvoked,
    Unknown,
    InDoubt,
}

impl CSubmitOutcomeKind {
    /// Canonical uppercase representation used inside canonical evidence JSON
    /// and durable SQLite status columns.
    pub fn as_canonical_str(self) -> &'static str {
        match self {
            Self::HandoffAccepted => "HANDOFF_ACCEPTED",
            Self::HandoffRejected => "HANDOFF_REJECTED",
            Self::NotInvoked => "NOT_INVOKED",
            Self::Unknown => "UNKNOWN",
            Self::InDoubt => "IN_DOUBT",
        }
    }

    /// Parses the canonical uppercase outcome string.
    pub fn from_canonical_str(raw: &str) -> Option<Self> {
        match raw {
            "HANDOFF_ACCEPTED" => Some(Self::HandoffAccepted),
            "HANDOFF_REJECTED" => Some(Self::HandoffRejected),
            "NOT_INVOKED" => Some(Self::NotInvoked),
            "UNKNOWN" => Some(Self::Unknown),
            "IN_DOUBT" => Some(Self::InDoubt),
            _ => None,
        }
    }
}

/// Strictly 7 boolean gates required for Full Applied authorization.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct GAppliedGates {
    pub c_outcome_authenticated: bool,
    pub h_evidence_authenticated: bool,
    pub coc_terminal_proof_valid: bool,
    pub i_authorization_current: bool,
    pub d_forget_fence_clear: bool,
    pub storage_terminal_resolution_valid: bool,
    pub g_context_delivery_current: bool,
}

impl GAppliedGates {
    /// Returns `true` if and only if all 7 gates passed.
    pub fn all_passed(&self) -> bool {
        self.c_outcome_authenticated
            && self.h_evidence_authenticated
            && self.coc_terminal_proof_valid
            && self.i_authorization_current
            && self.d_forget_fence_clear
            && self.storage_terminal_resolution_valid
            && self.g_context_delivery_current
    }

    /// Returns the names of all gates that did not pass, in deterministic order.
    pub fn failed_gates(&self) -> Vec<&'static str> {
        let mut failed = Vec::new();
        if !self.c_outcome_authenticated {
            failed.push("c_outcome_authenticated");
        }
        if !self.h_evidence_authenticated {
            failed.push("h_evidence_authenticated");
        }
        if !self.coc_terminal_proof_valid {
            failed.push("coc_terminal_proof_valid");
        }
        if !self.i_authorization_current {
            failed.push("i_authorization_current");
        }
        if !self.d_forget_fence_clear {
            failed.push("d_forget_fence_clear");
        }
        if !self.storage_terminal_resolution_valid {
            failed.push("storage_terminal_resolution_valid");
        }
        if !self.g_context_delivery_current {
            failed.push("g_context_delivery_current");
        }
        failed
    }

    fn to_canonical_value(&self) -> CanonicalJsonValue {
        let mut map = BTreeMap::new();
        map.insert(
            "c_outcome_authenticated".to_string(),
            CanonicalJsonValue::Bool(self.c_outcome_authenticated),
        );
        map.insert(
            "coc_terminal_proof_valid".to_string(),
            CanonicalJsonValue::Bool(self.coc_terminal_proof_valid),
        );
        map.insert(
            "d_forget_fence_clear".to_string(),
            CanonicalJsonValue::Bool(self.d_forget_fence_clear),
        );
        map.insert(
            "g_context_delivery_current".to_string(),
            CanonicalJsonValue::Bool(self.g_context_delivery_current),
        );
        map.insert(
            "h_evidence_authenticated".to_string(),
            CanonicalJsonValue::Bool(self.h_evidence_authenticated),
        );
        map.insert(
            "i_authorization_current".to_string(),
            CanonicalJsonValue::Bool(self.i_authorization_current),
        );
        map.insert(
            "storage_terminal_resolution_valid".to_string(),
            CanonicalJsonValue::Bool(self.storage_terminal_resolution_valid),
        );
        CanonicalJsonValue::Object(map)
    }
}

/// Complete evidence bundle evaluated by `GAppliedAuthority`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct GAppliedEvidenceSet {
    pub c_outcome: CSubmitOutcomeKind,
    pub c_outcome_record_ref: String,
    pub h_evidence_ref: String,
    pub permission_epoch: u64,
    pub forget_fence: ForgetFenceCurrentnessCarrier,
    pub gates: GAppliedGates,
    pub extra_evidence: BTreeMap<String, String>,
}

impl GAppliedEvidenceSet {
    /// Validates structural requirements on the evidence set.
    pub fn validate(&self) -> Result<(), AppliedDecisionError> {
        validate_non_empty("c_outcome_record_ref", &self.c_outcome_record_ref)?;
        validate_non_empty("h_evidence_ref", &self.h_evidence_ref)?;
        self.forget_fence.validate()?;
        Ok(())
    }

    /// Produces deterministic, lexicographically sorted compact canonical JSON.
    pub fn canonical_json(&self) -> String {
        let mut extra = BTreeMap::new();
        for (k, v) in &self.extra_evidence {
            extra.insert(k.clone(), CanonicalJsonValue::Str(v.clone()));
        }

        let mut map = BTreeMap::new();
        map.insert(
            "c_outcome".to_string(),
            CanonicalJsonValue::Str(self.c_outcome.as_canonical_str().to_string()),
        );
        map.insert(
            "c_outcome_record_ref".to_string(),
            CanonicalJsonValue::Str(self.c_outcome_record_ref.clone()),
        );
        map.insert(
            "extra_evidence".to_string(),
            CanonicalJsonValue::Object(extra),
        );
        map.insert(
            "forget_fence".to_string(),
            self.forget_fence.to_canonical_value(),
        );
        map.insert("gates".to_string(), self.gates.to_canonical_value());
        map.insert(
            "h_evidence_ref".to_string(),
            CanonicalJsonValue::Str(self.h_evidence_ref.clone()),
        );
        map.insert(
            "permission_epoch".to_string(),
            CanonicalJsonValue::U64(self.permission_epoch),
        );

        encode_canonical_json(&CanonicalJsonValue::Object(map))
    }

    /// Computes `hex(SHA-256(b"AIMBA-G-APPLIED-EVIDENCE-v1\0" || canonical_evidence_json_bytes))`.
    pub fn evidence_digest(&self) -> String {
        let canonical = self.canonical_json();
        domain_separated_sha256_hex(EVIDENCE_DOMAIN_SEPARATOR, canonical.as_bytes())
    }
}

/// Authority-minted proof of a Full Applied decision.
///
/// All fields are strictly private and `Deserialize` is intentionally omitted
/// so no external caller (Adapter, Owner C, or Storage) can forge this type.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct ValidatedAppliedDecision {
    identity_key: GAppliedIdentityKey,
    identity: GAppliedIdentity,
    evidence_digest: String,
    canonical_evidence_json: String,
    forget_fence: ForgetFenceCurrentnessCarrier,
    permission_epoch: u64,
}

impl ValidatedAppliedDecision {
    pub fn identity_key(&self) -> &GAppliedIdentityKey {
        &self.identity_key
    }

    pub fn identity(&self) -> &GAppliedIdentity {
        &self.identity
    }

    pub fn evidence_digest(&self) -> &str {
        &self.evidence_digest
    }

    pub fn canonical_evidence_json(&self) -> &str {
        &self.canonical_evidence_json
    }

    pub fn forget_fence(&self) -> &ForgetFenceCurrentnessCarrier {
        &self.forget_fence
    }

    pub fn permission_epoch(&self) -> u64 {
        self.permission_epoch
    }
}

/// Durable record representing a blocked or unresolved outcome (`Unknown`,
/// `InDoubt`, `HandoffRejected`, `NotInvoked`, or any failed gate).
///
/// Intentionally has no conversion path into `ValidatedAppliedDecision`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct NonFullAppliedRecord {
    identity_key: GAppliedIdentityKey,
    identity: GAppliedIdentity,
    evidence_digest: String,
    canonical_evidence_json: String,
    c_outcome: CSubmitOutcomeKind,
    gates: GAppliedGates,
    failed_gates: Vec<String>,
    forget_fence: ForgetFenceCurrentnessCarrier,
    permission_epoch: u64,
    block_reason: String,
}

impl NonFullAppliedRecord {
    pub fn identity_key(&self) -> &GAppliedIdentityKey {
        &self.identity_key
    }

    pub fn identity(&self) -> &GAppliedIdentity {
        &self.identity
    }

    pub fn evidence_digest(&self) -> &str {
        &self.evidence_digest
    }

    pub fn canonical_evidence_json(&self) -> &str {
        &self.canonical_evidence_json
    }

    pub fn c_outcome(&self) -> CSubmitOutcomeKind {
        self.c_outcome
    }

    pub fn gates(&self) -> &GAppliedGates {
        &self.gates
    }

    pub fn failed_gates(&self) -> &[String] {
        &self.failed_gates
    }

    pub fn forget_fence(&self) -> &ForgetFenceCurrentnessCarrier {
        &self.forget_fence
    }

    pub fn permission_epoch(&self) -> u64 {
        self.permission_epoch
    }

    pub fn block_reason(&self) -> &str {
        &self.block_reason
    }
}

/// Output of `GAppliedAuthority::evaluate`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum GAppliedEvaluation {
    FullApplied(ValidatedAppliedDecision),
    Blocked(NonFullAppliedRecord),
}

impl GAppliedEvaluation {
    pub fn is_full_applied(&self) -> bool {
        matches!(self, Self::FullApplied(_))
    }

    pub fn is_blocked(&self) -> bool {
        matches!(self, Self::Blocked(_))
    }
}

/// Exclusive Owner G authority capable of minting `ValidatedAppliedDecision`.
pub struct GAppliedAuthority;

/// Independent authority-evidence verifier port consumed by `GAppliedAuthority`.
///
/// Production callers must supply an implementation backed by real C/H/COC/I/D/Storage
/// verifiers rather than trusting caller-asserted booleans.
pub trait GAppliedEvidenceVerifier {
    fn verify_gates(
        &self,
        identity: &GAppliedIdentity,
        evidence: &GAppliedEvidenceSet,
    ) -> GAppliedGates;
}

impl GAppliedAuthority {
    /// Evaluates a candidate identity and evidence bundle using an independent
    /// `GAppliedEvidenceVerifier`, replacing any caller-supplied gate flags with
    /// the verifier's authoritative gate results before evaluation.
    pub fn evaluate_with_verifier(
        identity: GAppliedIdentity,
        mut evidence: GAppliedEvidenceSet,
        verifier: &impl GAppliedEvidenceVerifier,
    ) -> Result<GAppliedEvaluation, AppliedDecisionError> {
        identity.validate()?;
        evidence.validate()?;
        evidence.gates = verifier.verify_gates(&identity, &evidence);
        Self::evaluate(identity, evidence)
    }

    /// Internal evaluation core; production callers MUST go through
    /// `evaluate_with_verifier` so caller-asserted gate booleans cannot mint
    /// `ValidatedAppliedDecision`.
    fn evaluate(
        identity: GAppliedIdentity,
        evidence: GAppliedEvidenceSet,
    ) -> Result<GAppliedEvaluation, AppliedDecisionError> {
        identity.validate()?;
        evidence.validate()?;

        let identity_key = identity.identity_key();
        let canonical_evidence_json = evidence.canonical_json();
        let evidence_digest = domain_separated_sha256_hex(
            EVIDENCE_DOMAIN_SEPARATOR,
            canonical_evidence_json.as_bytes(),
        );

        let failed_gates: Vec<String> = evidence
            .gates
            .failed_gates()
            .into_iter()
            .map(str::to_string)
            .collect();

        if evidence.c_outcome != CSubmitOutcomeKind::HandoffAccepted || !failed_gates.is_empty() {
            let mut reasons = Vec::new();
            if evidence.c_outcome != CSubmitOutcomeKind::HandoffAccepted {
                reasons.push(format!(
                    "c_outcome={}",
                    evidence.c_outcome.as_canonical_str()
                ));
            }
            if !failed_gates.is_empty() {
                reasons.push(format!("failed_gates=[{}]", failed_gates.join(",")));
            }

            return Ok(GAppliedEvaluation::Blocked(NonFullAppliedRecord {
                identity_key,
                identity,
                evidence_digest,
                canonical_evidence_json,
                c_outcome: evidence.c_outcome,
                gates: evidence.gates,
                failed_gates,
                forget_fence: evidence.forget_fence,
                permission_epoch: evidence.permission_epoch,
                block_reason: reasons.join("; "),
            }));
        }

        Ok(GAppliedEvaluation::FullApplied(ValidatedAppliedDecision {
            identity_key,
            identity,
            evidence_digest,
            canonical_evidence_json,
            forget_fence: evidence.forget_fence,
            permission_epoch: evidence.permission_epoch,
        }))
    }
}

enum CanonicalJsonValue {
    Bool(bool),
    U64(u64),
    Str(String),
    Object(BTreeMap<String, CanonicalJsonValue>),
}

fn encode_canonical_json(value: &CanonicalJsonValue) -> String {
    let mut out = String::new();
    write_canonical_json(value, &mut out);
    out
}

fn write_canonical_json(value: &CanonicalJsonValue, out: &mut String) {
    match value {
        CanonicalJsonValue::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
        CanonicalJsonValue::U64(n) => out.push_str(&n.to_string()),
        CanonicalJsonValue::Str(s) => {
            let escaped = serde_json::to_string(s).expect("string serialization cannot fail");
            out.push_str(&escaped);
        }
        CanonicalJsonValue::Object(map) => {
            out.push('{');
            for (idx, (k, v)) in map.iter().enumerate() {
                if idx > 0 {
                    out.push(',');
                }
                let escaped_key =
                    serde_json::to_string(k).expect("key string serialization cannot fail");
                out.push_str(&escaped_key);
                out.push(':');
                write_canonical_json(v, out);
            }
            out.push('}');
        }
    }
}

fn domain_separated_sha256_hex(domain_separator: &[u8], payload: &[u8]) -> String {
    let mut hasher = Sha256::new();
    hasher.update(domain_separator);
    hasher.update(payload);
    let digest = hasher.finalize();
    let mut hex = String::with_capacity(digest.len() * 2);
    for byte in digest {
        use std::fmt::Write;
        let _ = write!(&mut hex, "{byte:02x}");
    }
    hex
}

fn validate_non_empty(field: &str, value: &str) -> Result<(), AppliedDecisionError> {
    if value.trim().is_empty() {
        return Err(AppliedDecisionError::EmptyField {
            field: field.to_string(),
        });
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    struct StaticVerifier(GAppliedGates);

    impl GAppliedEvidenceVerifier for StaticVerifier {
        fn verify_gates(
            &self,
            _identity: &GAppliedIdentity,
            _evidence: &GAppliedEvidenceSet,
        ) -> GAppliedGates {
            self.0
        }
    }

    fn valid_identity() -> GAppliedIdentity {
        GAppliedIdentity {
            context_id: "ctx-1".to_string(),
            context_version: "cv-7".to_string(),
            delivery_id: "delivery-9".to_string(),
            delivery_attempt_id: "attempt-2".to_string(),
            inference_request_id: "infer-44".to_string(),
            final_request_boundary_id: "boundary-3".to_string(),
            provider_attempt_ref: "provider-attempt-5".to_string(),
            h_delivery_binding_ref: "h-binding-8".to_string(),
            coc_participant_ref: "participant-6".to_string(),
        }
    }

    fn valid_carrier() -> ForgetFenceCurrentnessCarrier {
        ForgetFenceCurrentnessCarrier {
            forget_fence_currentness_proof_ref: "d-proof-001".to_string(),
            forget_fence_currentness_proof_digest: "abcdef0123456789abcdef0123456789".to_string(),
            forget_fence_namespace_ref: "ns:tenant-a:default".to_string(),
            forget_fence_generation_high_water: 12,
        }
    }

    fn all_true_gates() -> GAppliedGates {
        GAppliedGates {
            c_outcome_authenticated: true,
            h_evidence_authenticated: true,
            coc_terminal_proof_valid: true,
            i_authorization_current: true,
            d_forget_fence_clear: true,
            storage_terminal_resolution_valid: true,
            g_context_delivery_current: true,
        }
    }

    fn valid_evidence() -> GAppliedEvidenceSet {
        let mut extra = BTreeMap::new();
        extra.insert("z_key".to_string(), "z_val".to_string());
        extra.insert("a_key".to_string(), "a_val".to_string());
        GAppliedEvidenceSet {
            c_outcome: CSubmitOutcomeKind::HandoffAccepted,
            c_outcome_record_ref: "c-rec-1".to_string(),
            h_evidence_ref: "h-ev-1".to_string(),
            permission_epoch: 5,
            forget_fence: valid_carrier(),
            gates: all_true_gates(),
            extra_evidence: extra,
        }
    }

    #[test]
    fn evaluate_mints_full_applied_when_accepted_and_all_gates_pass() {
        let verifier = StaticVerifier(all_true_gates());
        let eval = GAppliedAuthority::evaluate_with_verifier(
            valid_identity(),
            valid_evidence(),
            &verifier,
        )
        .unwrap();
        let GAppliedEvaluation::FullApplied(decision) = eval else {
            panic!("expected FullApplied");
        };
        assert_eq!(decision.identity_key().as_str().len(), 64);
        assert_eq!(decision.evidence_digest().len(), 64);
        assert_eq!(decision.permission_epoch(), 5);
        assert_eq!(
            decision.forget_fence().forget_fence_generation_high_water,
            12
        );
    }

    #[test]
    fn non_accepted_c_outcomes_never_mint_full_applied() {
        for outcome in [
            CSubmitOutcomeKind::Unknown,
            CSubmitOutcomeKind::InDoubt,
            CSubmitOutcomeKind::HandoffRejected,
            CSubmitOutcomeKind::NotInvoked,
        ] {
            let mut ev = valid_evidence();
            ev.c_outcome = outcome;
            let verifier = StaticVerifier(all_true_gates());
            let eval =
                GAppliedAuthority::evaluate_with_verifier(valid_identity(), ev, &verifier).unwrap();
            let GAppliedEvaluation::Blocked(record) = eval else {
                panic!("outcome {outcome:?} must never mint FullApplied");
            };
            assert_eq!(record.c_outcome(), outcome);
            assert!(record
                .block_reason()
                .contains(outcome.as_canonical_str()));
        }
    }

    #[test]
    fn each_of_seven_gates_is_mandatory() {
        let mut cases = Vec::new();
        let mut g = all_true_gates();
        g.c_outcome_authenticated = false;
        cases.push(("c_outcome_authenticated", g));

        let mut g = all_true_gates();
        g.h_evidence_authenticated = false;
        cases.push(("h_evidence_authenticated", g));

        let mut g = all_true_gates();
        g.coc_terminal_proof_valid = false;
        cases.push(("coc_terminal_proof_valid", g));

        let mut g = all_true_gates();
        g.i_authorization_current = false;
        cases.push(("i_authorization_current", g));

        let mut g = all_true_gates();
        g.d_forget_fence_clear = false;
        cases.push(("d_forget_fence_clear", g));

        let mut g = all_true_gates();
        g.storage_terminal_resolution_valid = false;
        cases.push(("storage_terminal_resolution_valid", g));

        let mut g = all_true_gates();
        g.g_context_delivery_current = false;
        cases.push(("g_context_delivery_current", g));

        for (gate_name, gates) in cases {
            let mut ev = valid_evidence();
            ev.gates = gates;
            let verifier = StaticVerifier(gates);
            let eval =
                GAppliedAuthority::evaluate_with_verifier(valid_identity(), ev, &verifier).unwrap();
            let GAppliedEvaluation::Blocked(record) = eval else {
                panic!("gate {gate_name} failure must block FullApplied");
            };
            assert_eq!(record.failed_gates(), &[gate_name.to_string()]);
        }
    }

    #[test]
    fn verifier_overrides_caller_asserted_true_gates() {
        let mut failed_gates = all_true_gates();
        failed_gates.i_authorization_current = false;
        let verifier = StaticVerifier(failed_gates);
        // Caller tries to assert all_true_gates(), but verifier rejects I auth.
        let eval = GAppliedAuthority::evaluate_with_verifier(
            valid_identity(),
            valid_evidence(),
            &verifier,
        )
        .unwrap();
        assert!(eval.is_blocked());
    }

    #[test]
    fn canonical_evidence_digest_is_order_independent_for_extra_evidence() {
        let mut ev1 = valid_evidence();
        ev1.extra_evidence.clear();
        ev1.extra_evidence.insert("b".to_string(), "2".to_string());
        ev1.extra_evidence.insert("a".to_string(), "1".to_string());

        let mut ev2 = valid_evidence();
        ev2.extra_evidence.clear();
        ev2.extra_evidence.insert("a".to_string(), "1".to_string());
        ev2.extra_evidence.insert("b".to_string(), "2".to_string());

        assert_eq!(ev1.canonical_json(), ev2.canonical_json());
        assert_eq!(ev1.evidence_digest(), ev2.evidence_digest());
    }

    #[test]
    fn domain_separators_include_nul_and_never_collide() {
        let payload = b"{\"same\":\"payload\"}";
        let id_hash = domain_separated_sha256_hex(IDENTITY_DOMAIN_SEPARATOR, payload);
        let ev_hash = domain_separated_sha256_hex(EVIDENCE_DOMAIN_SEPARATOR, payload);
        let without_nul = domain_separated_sha256_hex(b"AIMBA-G-APPLIED-IDENTITY-v1", payload);

        assert_ne!(id_hash, ev_hash);
        assert_ne!(id_hash, without_nul);
    }

    #[test]
    fn identity_rejects_empty_or_whitespace_fields() {
        let mut id = valid_identity();
        id.delivery_attempt_id = "   ".to_string();
        let verifier = StaticVerifier(all_true_gates());
        let err =
            GAppliedAuthority::evaluate_with_verifier(id, valid_evidence(), &verifier).unwrap_err();
        assert_eq!(
            err,
            AppliedDecisionError::EmptyField {
                field: "delivery_attempt_id".to_string()
            }
        );
    }

    #[test]
    fn forget_fence_carrier_fails_closed_on_missing_short_or_whitespace_digest() {
        let verifier = StaticVerifier(all_true_gates());
        let mut ev = valid_evidence();
        ev.forget_fence.forget_fence_namespace_ref = "".to_string();
        assert!(matches!(
            GAppliedAuthority::evaluate_with_verifier(valid_identity(), ev, &verifier),
            Err(AppliedDecisionError::EmptyField { field }) if field == "forget_fence_namespace_ref"
        ));

        let mut ev = valid_evidence();
        ev.forget_fence.forget_fence_currentness_proof_digest = "short".to_string();
        assert!(matches!(
            GAppliedAuthority::evaluate_with_verifier(valid_identity(), ev, &verifier),
            Err(AppliedDecisionError::InvalidDigest { field, .. })
                if field == "forget_fence_currentness_proof_digest"
        ));

        let mut ev = valid_evidence();
        ev.forget_fence.forget_fence_currentness_proof_digest =
            "abcdef0123456789 with space".to_string();
        assert!(matches!(
            GAppliedAuthority::evaluate_with_verifier(valid_identity(), ev, &verifier),
            Err(AppliedDecisionError::InvalidDigest { field, .. })
                if field == "forget_fence_currentness_proof_digest"
        ));
    }
}
