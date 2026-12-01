//! I-side attestation references.
//!
//! This module restores the three-state attestation reference without
//! duplicating the attestation data type, issuer identifier, or validator
//! already owned by authorization.rs.
//!
//! Attestation and authorization-decision records have distinct issuer
//! identifiers under the same I-controlled trust-authorization policy.
//! An attestation reference is a candidate only; it does not confer authority.
//!
//! Wire form per ADR-031 §2.4:
//! - Absent: the string "absent".
//! - PendingI: the legacy unit value (JSON null).
//! - Issued: a flat, validated four-field object.

pub use crate::{AttestorData, AttestorRef, I_DEV_BASELINE_ATTESTOR};

use crate::DomainError;

/// The three possible states of an attestation reference.
///
/// The issued variant stores the existing validated AttestorRef rather than
/// raw AttestorData. This prevents construction of an issued state through
/// an unvalidated struct literal.
#[derive(Clone, Debug, Eq, PartialEq)]
enum IssuedAttestorRefState {
    Absent,
    PendingI,
    Issued(AttestorRef),
}

/// A three-state attestation reference.
///
/// `Absent` means no attestor reference was recorded.
/// `PendingI` preserves the legacy presence-only placeholder.
/// `Issued` carries validated attestation content but confers no authority.
///
/// Issued content must enter through `from_issued_data`, which delegates
/// validation to the existing AttestorRef constructor.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct IssuedAttestorRef {
    state: IssuedAttestorRefState,
}

impl IssuedAttestorRef {
    /// Explicit absence.
    pub const fn absent() -> Self {
        Self {
            state: IssuedAttestorRefState::Absent,
        }
    }

    /// Legacy presence-only placeholder.
    pub const fn pending_i() -> Self {
        Self {
            state: IssuedAttestorRefState::PendingI,
        }
    }

    /// Construct an issued candidate from complete attestation data.
    ///
    /// This reuses the existing public `AttestorRef::from_issued_data`
    /// API in authorization.rs (line 340), which invokes the same
    /// attestation-family validator used by its deserialization path.
    /// No second issuer-validation implementation is introduced here.
    ///
    /// The resulting value is a candidate, not proof of authenticity
    /// or durable issuance.
    pub fn from_issued_data(data: AttestorData) -> Result<Self, DomainError> {
        let validated = AttestorRef::from_issued_data(data)?;

        Ok(Self {
            state: IssuedAttestorRefState::Issued(validated),
        })
    }

    pub const fn is_absent(&self) -> bool {
        matches!(self.state, IssuedAttestorRefState::Absent)
    }

    pub const fn is_pending(&self) -> bool {
        matches!(self.state, IssuedAttestorRefState::PendingI)
    }

    pub const fn is_issued(&self) -> bool {
        matches!(self.state, IssuedAttestorRefState::Issued(_))
    }

    /// The validated issued content, if present.
    pub fn data(&self) -> Option<&AttestorData> {
        match &self.state {
            IssuedAttestorRefState::Absent | IssuedAttestorRefState::PendingI => None,
            IssuedAttestorRefState::Issued(reference) => reference.data(),
        }
    }
}

// Freeze the canonical issued-construction signature at compile time.
//
// Changing the input to AuthorizationDecisionData, changing the return
// type, or changing the error type makes this assignment fail to compile.
const _: fn(AttestorData) -> Result<IssuedAttestorRef, DomainError> =
    IssuedAttestorRef::from_issued_data;

// The Issued representation is intentionally AttestorRef, not
// AuthorizationDecisionRef. Its private state also prevents external
// callers from constructing an issued value through a struct literal.
// There are deliberately no From implementations accepting decision
// records or decision references.

impl serde::Serialize for IssuedAttestorRef {
    fn serialize<S: serde::Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        match &self.state {
            IssuedAttestorRefState::Absent => serializer.serialize_str("absent"),
            IssuedAttestorRefState::PendingI => serializer.serialize_unit(),
            IssuedAttestorRefState::Issued(reference) => {
                use serde::ser::SerializeStruct;

                let data = reference
                    .data()
                    .expect("issued AttestorRef must contain data");

                let mut object = serializer.serialize_struct("IssuedAttestorRef", 4)?;
                object.serialize_field("attestation_id", &data.attestation_id)?;
                object.serialize_field("issuer", &data.issuer)?;
                object.serialize_field("subject_digest", &data.subject_digest)?;
                object.serialize_field("issued_at", &data.issued_at)?;
                object.end()
            }
        }
    }
}

#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct IssuedAttestorWire {
    attestation_id: crate::OpaqueId,
    issuer: String,
    subject_digest: crate::OpaqueId,
    issued_at: String,
}

struct IssuedAttestorRefVisitor;

impl<'de> serde::de::Visitor<'de> for IssuedAttestorRefVisitor {
    type Value = IssuedAttestorRef;

    fn expecting(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        formatter.write_str(
            "the attestor absence marker, legacy unit value, \
             legacy pending marker, or a flat issued attestor object",
        )
    }

    fn visit_unit<E: serde::de::Error>(self) -> Result<Self::Value, E> {
        Ok(IssuedAttestorRef::pending_i())
    }

    fn visit_none<E: serde::de::Error>(self) -> Result<Self::Value, E> {
        Ok(IssuedAttestorRef::pending_i())
    }

    fn visit_str<E: serde::de::Error>(self, value: &str) -> Result<Self::Value, E> {
        match value {
            "absent" => Ok(IssuedAttestorRef::absent()),
            "pending_i" => Ok(IssuedAttestorRef::pending_i()),
            _ => Err(E::custom("unknown attestor reference marker")),
        }
    }

    fn visit_map<A: serde::de::MapAccess<'de>>(self, map: A) -> Result<Self::Value, A::Error> {
        use serde::de::Error;

        let wire: IssuedAttestorWire =
            serde::Deserialize::deserialize(serde::de::value::MapAccessDeserializer::new(map))?;

        let data = AttestorData {
            attestation_id: wire.attestation_id,
            issuer: crate::IssuerId::new(wire.issuer)
                .map_err(|error| Error::custom(format!("invalid issuer: {error:?}")))?,
            subject_digest: wire.subject_digest,
            issued_at: wire.issued_at,
        };

        // Deserialization must use the same validated construction path
        // as ordinary issued-reference construction.
        IssuedAttestorRef::from_issued_data(data)
            .map_err(|error| Error::custom(format!("invalid issued attestor: {error:?}")))
    }
}

impl<'de> serde::Deserialize<'de> for IssuedAttestorRef {
    fn deserialize<D: serde::Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        deserializer.deserialize_any(IssuedAttestorRefVisitor)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample() -> AttestorData {
        AttestorData {
            attestation_id: crate::OpaqueId::new("attestation-1").unwrap(),
            issuer: crate::IssuerId::new(I_DEV_BASELINE_ATTESTOR).unwrap(),
            subject_digest: crate::OpaqueId::new("a".repeat(64)).unwrap(),
            issued_at: "2026-01-01T00:00:00Z".into(),
        }
    }

    #[test]
    fn absent_state_is_distinguishable() {
        let reference = IssuedAttestorRef::absent();

        assert!(reference.is_absent());
        assert!(!reference.is_pending());
        assert!(!reference.is_issued());
        assert!(reference.data().is_none());
    }

    #[test]
    fn pending_i_state_is_distinguishable() {
        let reference = IssuedAttestorRef::pending_i();

        assert!(!reference.is_absent());
        assert!(reference.is_pending());
        assert!(!reference.is_issued());
        assert!(reference.data().is_none());
    }

    #[test]
    fn issued_state_contains_validated_attestation_data() {
        let reference =
            IssuedAttestorRef::from_issued_data(sample()).expect("attestor data is valid");

        assert!(!reference.is_absent());
        assert!(!reference.is_pending());
        assert!(reference.is_issued());
        assert_eq!(reference.data(), Some(&sample()));
    }

    #[test]
    fn the_decision_issuer_is_refused() {
        let mut data = sample();
        data.issuer = crate::IssuerId::new(crate::I_DEV_BASELINE_ISSUER).unwrap();

        let result = IssuedAttestorRef::from_issued_data(data);

        assert_eq!(
            result.unwrap_err(),
            DomainError::InvalidCanonicalCommitField("issuer")
        );
    }

    #[test]
    fn absent_uses_the_absent_string_wire_form() {
        let encoded = serde_json::to_string(&IssuedAttestorRef::absent()).unwrap();

        assert_eq!(encoded, "\"absent\"");

        let decoded: IssuedAttestorRef = serde_json::from_str(&encoded).unwrap();

        assert!(decoded.is_absent());
    }

    #[test]
    fn pending_i_uses_the_legacy_null_wire_form() {
        let encoded = serde_json::to_string(&IssuedAttestorRef::pending_i()).unwrap();

        assert_eq!(encoded, "null");

        let decoded: IssuedAttestorRef = serde_json::from_str(&encoded).unwrap();

        assert!(decoded.is_pending());
        assert!(decoded.data().is_none());
    }

    #[test]
    fn legacy_pending_i_string_is_accepted() {
        let decoded: IssuedAttestorRef = serde_json::from_str("\"pending_i\"").unwrap();

        assert!(decoded.is_pending());
    }

    #[test]
    fn issued_wire_form_is_flat_and_round_trips() {
        let reference = IssuedAttestorRef::from_issued_data(sample()).expect("sample is valid");

        let encoded = serde_json::to_string(&reference).unwrap();

        assert_eq!(
            encoded,
            concat!(
                "{\"attestation_id\":\"attestation-1\",",
                "\"issuer\":\"i-attestor-proxy/dev-baseline-v1\",",
                "\"subject_digest\":\"",
                "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                "\",\"issued_at\":\"2026-01-01T00:00:00Z\"}"
            )
        );

        let decoded: IssuedAttestorRef = serde_json::from_str(&encoded).unwrap();

        assert_eq!(decoded, reference);
        assert!(decoded.is_issued());
        assert_eq!(decoded.data(), Some(&sample()));
    }

    #[test]
    fn issued_json_with_decision_issuer_is_refused() {
        let encoded = concat!(
            "{\"attestation_id\":\"attestation-1\",",
            "\"issuer\":\"i-owner-proxy/dev-baseline-v1\",",
            "\"subject_digest\":\"",
            "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            "\",\"issued_at\":\"2026-01-01T00:00:00Z\"}"
        );

        let decoded = serde_json::from_str::<IssuedAttestorRef>(encoded);

        assert!(decoded
            .unwrap_err()
            .to_string()
            .contains("InvalidCanonicalCommitField(\"issuer\")"));
    }

    #[test]
    fn issued_json_with_unknown_fields_is_refused() {
        let encoded = concat!(
            "{\"attestation_id\":\"attestation-1\",",
            "\"issuer\":\"i-attestor-proxy/dev-baseline-v1\",",
            "\"subject_digest\":\"",
            "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            "\",\"issued_at\":\"2026-01-01T00:00:00Z\",",
            "\"unexpected\":true}"
        );

        let decoded = serde_json::from_str::<IssuedAttestorRef>(encoded);

        assert!(decoded.is_err());
    }
}
