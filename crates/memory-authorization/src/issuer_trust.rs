//! Contract §1.4 (Issuer and trust): fail-closed issuer acceptance, no
//! transitive trust, overlapping key rotation with explicit key ids, and
//! distinct reason codes for every rejection.
use crate::Timestamp;
use memory_domain::IssuerId;
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CredentialType {
    SignedDecision,
    AccessToken,
}
/// Explicit key identifier. Rotation never resolves a key implicitly.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct KeyId(String);
impl KeyId {
    pub fn new(value: impl Into<String>) -> Result<Self, TrustError> {
        let value = value.into();
        if value.trim().is_empty() {
            return Err(TrustError::UnknownKey);
        }
        Ok(Self(value))
    }
    pub fn as_str(&self) -> &str {
        &self.0
    }
}
/// Half-open validity interval `[not_before, not_after)`.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct TrustWindow(Timestamp, Timestamp);
impl TrustWindow {
    pub fn new(not_before: Timestamp, not_after: Timestamp) -> Result<Self, TrustError> {
        if not_after <= not_before {
            return Err(TrustError::NotYetValid);
        }
        Ok(Self(not_before, not_after))
    }
    fn admit(&self, at: &Timestamp) -> Result<(), TrustError> {
        if at < &self.0 {
            Err(TrustError::NotYetValid)
        } else if at >= &self.1 {
            Err(TrustError::Expired)
        } else {
            Ok(())
        }
    }
}
/// One key inside an overlap window; several may be valid at once.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct TrustedKey {
    pub key_id: KeyId,
    pub window: TrustWindow,
    pub revoked: bool,
}
/// Injected signature check, mandatory on every evaluation.
pub trait SignatureVerifier {
    fn verify(&self, issuer: &IssuerId, key_id: &KeyId, signature: &[u8]) -> bool;
}
/// One issuer trust rule. `trusted_issuers` records delegation edges only;
/// delegation never grants trust.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct IssuerTrustConfig {
    pub issuer: IssuerId,
    pub tenant: String,
    pub audience: String,
    pub credential_type: CredentialType,
    pub window: TrustWindow,
    pub keys: Vec<TrustedKey>,
    pub revoked: bool,
    pub trusted_issuers: Vec<IssuerId>,
}
impl IssuerTrustConfig {
    fn key(&self, key_id: &KeyId) -> Option<&TrustedKey> {
        self.keys.iter().find(|key| &key.key_id == key_id)
    }
}
/// The credential being evaluated. The signature is checked, never audited.
#[derive(Clone, Copy, Debug)]
pub struct Presentation<'a> {
    pub issuer: &'a IssuerId,
    pub key_id: &'a KeyId,
    pub tenant: &'a str,
    pub audience: &'a str,
    pub credential_type: CredentialType,
    pub signature: &'a [u8],
}
/// Distinguishable fail-closed reasons.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum TrustError {
    UnknownIssuer,
    UnknownKey,
    InvalidSignature,
    NotYetValid,
    Expired,
    Revoked,
    AudienceMismatch,
    TenantMismatch,
    CredentialTypeMismatch,
    TrustNotTransitive,
    ClockIndeterminate,
}
impl TrustError {
    pub const fn code(self) -> &'static str {
        match self {
            Self::UnknownIssuer => "unknown_issuer",
            Self::UnknownKey => "unknown_key",
            Self::InvalidSignature => "invalid_signature",
            Self::NotYetValid => "not_yet_valid",
            Self::Expired => "expired",
            Self::Revoked => "revoked",
            Self::AudienceMismatch => "audience_mismatch",
            Self::TenantMismatch => "tenant_mismatch",
            Self::CredentialTypeMismatch => "credential_type_mismatch",
            Self::TrustNotTransitive => "trust_not_transitive",
            Self::ClockIndeterminate => "clock_indeterminate",
        }
    }
}
/// Audit trail for one decision. No field holds key material or signature bytes.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct TrustAuditRecord {
    pub issuer: String,
    pub key_id: String,
    pub trusted: bool,
    pub reason: Option<TrustError>,
}
/// `None` means an undecidable clock and is rejected.
pub fn evaluate_trust(
    configs: &[IssuerTrustConfig],
    presented: &Presentation<'_>,
    verifier: &dyn SignatureVerifier,
    now: Option<&Timestamp>,
) -> TrustAuditRecord {
    let outcome = decide(configs, presented, verifier, now);
    TrustAuditRecord {
        issuer: presented.issuer.as_str().to_owned(),
        key_id: presented.key_id.as_str().to_owned(),
        trusted: outcome.is_ok(),
        reason: outcome.err(),
    }
}
fn decide(
    configs: &[IssuerTrustConfig],
    presented: &Presentation<'_>,
    verifier: &dyn SignatureVerifier,
    now: Option<&Timestamp>,
) -> Result<(), TrustError> {
    let now = now.ok_or(TrustError::ClockIndeterminate)?;
    let Some(config) = configs
        .iter()
        .find(|config| config.issuer == *presented.issuer)
    else {
        let delegated = configs
            .iter()
            .any(|config| config.trusted_issuers.contains(presented.issuer));
        return Err(if delegated {
            TrustError::TrustNotTransitive
        } else {
            TrustError::UnknownIssuer
        });
    };
    if config.revoked {
        return Err(TrustError::Revoked);
    }
    if config.tenant != presented.tenant {
        return Err(TrustError::TenantMismatch);
    }
    if config.audience != presented.audience {
        return Err(TrustError::AudienceMismatch);
    }
    if config.credential_type != presented.credential_type {
        return Err(TrustError::CredentialTypeMismatch);
    }
    config.window.admit(now)?;
    let key = config.key(presented.key_id).ok_or(TrustError::UnknownKey)?;
    if key.revoked {
        return Err(TrustError::Revoked);
    }
    key.window.admit(now)?;
    if !verifier.verify(presented.issuer, presented.key_id, presented.signature) {
        return Err(TrustError::InvalidSignature);
    }
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;

    const TENANT: &str = "tenant-a";
    const AUDIENCE: &str = "memory-storage";
    const A: &str = "issuer-a";
    const B: &str = "issuer-b";
    const C: &str = "issuer-c";
    const K1: &str = "key-1";
    const K2: &str = "key-2";
    const NB: &str = "2026-01-01T00:00:00Z";
    const T1: &str = "2026-02-01T00:00:00Z";
    const T2: &str = "2026-03-01T00:00:00Z";
    const T3: &str = "2026-04-01T00:00:00Z";
    const NOW: &str = "2026-02-15T00:00:00Z";
    const LATER: &str = "2026-03-15T00:00:00Z";
    const END: &str = "2026-12-31T00:00:00Z";

    /// `*` accepts every key; any other value accepts one explicit key only.
    struct Stub(&'static str);

    impl SignatureVerifier for Stub {
        fn verify(&self, _: &IssuerId, key_id: &KeyId, _: &[u8]) -> bool {
            self.0 == "*" || key_id.as_str() == self.0
        }
    }

    #[derive(Clone, Copy)]
    struct Req<'a> {
        issuer: &'a str,
        key: &'a str,
        tenant: &'a str,
        audience: &'a str,
        credential_type: CredentialType,
        signature: &'a [u8],
        now: Option<&'a str>,
    }

    fn rq(issuer: &'static str, key: &'static str) -> Req<'static> {
        Req {
            issuer,
            key,
            tenant: TENANT,
            audience: AUDIENCE,
            credential_type: CredentialType::SignedDecision,
            signature: b"signature",
            now: Some(NOW),
        }
    }

    impl<'a> Req<'a> {
        fn at(mut self, now: &'a str) -> Self {
            self.now = Some(now);
            self
        }
    }

    fn ts(value: &str) -> Timestamp {
        Timestamp::new(value).unwrap()
    }

    fn window(from: &str, to: &str) -> TrustWindow {
        TrustWindow::new(ts(from), ts(to)).unwrap()
    }

    fn config(id: &str) -> IssuerTrustConfig {
        let key = |id: &str, from: &str, to: &str| TrustedKey {
            key_id: KeyId::new(id).unwrap(),
            window: window(from, to),
            revoked: false,
        };
        IssuerTrustConfig {
            issuer: IssuerId::new(id).unwrap(),
            tenant: TENANT.into(),
            audience: AUDIENCE.into(),
            credential_type: CredentialType::SignedDecision,
            window: window(NB, END),
            keys: vec![key(K1, NB, T2), key(K2, T1, T3)],
            revoked: false,
            trusted_issuers: Vec::new(),
        }
    }

    fn check(
        configs: &[IssuerTrustConfig],
        req: Req<'_>,
        verifier: &dyn SignatureVerifier,
    ) -> TrustAuditRecord {
        let issuer = IssuerId::new(req.issuer).unwrap();
        let key_id = KeyId::new(req.key).unwrap();
        let presented = Presentation {
            issuer: &issuer,
            key_id: &key_id,
            tenant: req.tenant,
            audience: req.audience,
            credential_type: req.credential_type,
            signature: req.signature,
        };
        evaluate_trust(configs, &presented, verifier, req.now.map(ts).as_ref())
    }

    #[test]
    fn issuer_trust_accepts_active_config() {
        let record = check(&[config(A)], rq(A, K2), &Stub("*"));
        assert!(record.trusted);
        assert_eq!(record.reason, None);
        assert_eq!((record.issuer.as_str(), record.key_id.as_str()), (A, K2));
    }

    #[test]
    fn issuer_trust_rejects_each_dimension_mismatch() {
        let configs = [config(A)];
        let reason = |req| check(&configs, req, &Stub("*")).reason;
        let mut tenant = rq(A, K2);
        tenant.tenant = "tenant-b";
        let mut audience = rq(A, K2);
        audience.audience = "other";
        let mut kind = rq(A, K2);
        kind.credential_type = CredentialType::AccessToken;
        let before = rq(A, K2).at("2025-12-31T23:59:59Z");
        let after = rq(A, K2).at(END);
        assert_eq!(reason(tenant), Some(TrustError::TenantMismatch));
        assert_eq!(reason(audience), Some(TrustError::AudienceMismatch));
        assert_eq!(reason(kind), Some(TrustError::CredentialTypeMismatch));
        assert_eq!(reason(before), Some(TrustError::NotYetValid));
        assert_eq!(reason(after), Some(TrustError::Expired));
    }

    #[test]
    fn issuer_trust_is_not_transitive() {
        let a = IssuerTrustConfig {
            trusted_issuers: vec![IssuerId::new(B).unwrap()],
            ..config(A)
        };
        let b = IssuerTrustConfig {
            trusted_issuers: vec![IssuerId::new(C).unwrap()],
            ..config(B)
        };
        let direct = check(&[a.clone(), b.clone()], rq(B, K2), &Stub("*"));
        let chained = check(&[a.clone(), b], rq(C, K2), &Stub("*"));
        let edge_only = check(&[a], rq(B, K2), &Stub("*"));
        assert!(direct.trusted, "B is trusted by its own direct config");
        assert!(!chained.trusted, "A trusts B, B trusts C: C is not trusted");
        assert_eq!(chained.reason, Some(TrustError::TrustNotTransitive));
        assert_eq!(edge_only.reason, Some(TrustError::TrustNotTransitive));
    }

    #[test]
    fn issuer_trust_key_rotation_uses_overlap_and_explicit_key_id() {
        let configs = [config(A)];
        let first = check(&configs, rq(A, K1), &Stub("*"));
        let second = check(&configs, rq(A, K2), &Stub("*"));
        let retired = check(&configs, rq(A, K1).at(LATER), &Stub("*"));
        let successor = check(&configs, rq(A, K2).at(LATER), &Stub("*"));
        let implicit = check(&configs, rq(A, K1), &Stub(K2));
        assert!(first.trusted);
        assert!(second.trusted, "overlap keeps both keys valid");
        assert_eq!(retired.reason, Some(TrustError::Expired));
        assert!(successor.trusted);
        assert_eq!(
            implicit.reason,
            Some(TrustError::InvalidSignature),
            "key-1 cannot borrow key-2 verification"
        );
    }

    #[test]
    fn issuer_trust_rejects_revoked_key_and_issuer_immediately() {
        let reason = |policy| check(&[policy], rq(A, K1), &Stub("*")).reason;
        let mut key_policy = config(A);
        key_policy.keys[0].revoked = true;
        let mut issuer_policy = config(A);
        issuer_policy.revoked = true;
        assert_eq!(reason(key_policy), Some(TrustError::Revoked));
        assert_eq!(reason(issuer_policy), Some(TrustError::Revoked));
    }

    #[test]
    fn issuer_trust_failure_codes_and_audit_record() {
        let secret = b"TOP-SECRET-SIGNATURE-BYTES";
        let configs = [config(A)];
        let reason = |req, verifier| check(&configs, req, verifier).reason;
        let mut bad = rq(A, K2);
        bad.signature = secret;
        let record = check(&configs, bad, &Stub("none"));
        assert_eq!(
            reason(rq("issuer-x", K2), &Stub("*")),
            Some(TrustError::UnknownIssuer)
        );
        assert_eq!(
            reason(rq(A, "key-9"), &Stub("*")),
            Some(TrustError::UnknownKey)
        );
        assert_eq!(
            reason(bad, &Stub("none")),
            Some(TrustError::InvalidSignature)
        );
        assert_eq!(record.reason.unwrap().code(), "invalid_signature");
        assert!(!format!("{record:?}").contains("TOP-SECRET"));
    }

    #[test]
    fn issuer_trust_rejects_indeterminate_clock() {
        let mut request = rq(A, K2);
        request.now = None;
        let record = check(&[config(A)], request, &Stub("*"));
        assert!(!record.trusted);
        assert_eq!(record.reason, Some(TrustError::ClockIndeterminate));
    }
}
