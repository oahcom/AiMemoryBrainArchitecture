//! MC-03 Evidence Manager.
//!
//! Normative source: `02-domain-model/core-entities.md` §8 (Evidence)
//! and `02-domain-model/phase-2-domain-extension.md` §3.5 (Evidence).
//!
//! This module manages evidence registration and attachment eligibility.
//! It does not assess truth, infer source reliability, calculate independent
//! support, or maintain a second provenance/ancestry model.
//!
//! Evidence identity, role, and scope are owned by the domain `Evidence`.
//! Source details and availability are owned by `EvidenceExtension`.
//! `Evidence::validate_against` is the domain enforcement point for the
//! relationship between those two records.
//!
//! Four invariants drive the design:
//!
//! 1. **Re-registration is idempotent.** Registering the same Evidence and
//!    extension under the same identity yields `AlreadyPresent`; a different
//!    payload under that identity is rejected.
//! 2. **Domain validation is authoritative.** The registry validates the
//!    Evidence and its extension through `Evidence::validate_against`.
//! 3. **Unavailable evidence is not attachable.** Restricted, unavailable,
//!    and forgotten evidence are deferred with an explicit reason.
//! 4. **Provenance validation belongs to the Domain layer.** This registry
//!    does not duplicate provenance validation, store provenance records,
//!    or maintain a parallel ancestry graph.

use std::collections::BTreeMap;

use memory_domain::{
    scope_set_contains_all, DomainError, Evidence, EvidenceAvailability, EvidenceExtension,
    OpaqueId, ScopeRef,
};

// ---------------------------------------------------------------------------
// Registration outcomes

/// Why an Evidence record was not added to the registry.
///
/// Every variant is a decision, not a failure: the caller keeps the record
/// and decides what to do. Nothing here mutates canonical state.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum EvidenceRejection {
    /// The Evidence or its extension violates a domain invariant.
    InvalidRecord(DomainError),
    /// Same identity, different content. Registering both would make the
    /// evidence identity ambiguous, so the second record is refused.
    IdentityConflict { evidence_id: OpaqueId },
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum RegistrationOutcome {
    Registered,
    AlreadyPresent,
    Rejected(EvidenceRejection),
}

// ---------------------------------------------------------------------------
// Registry

/// A registered Evidence record and its domain extension.
///
/// The Evidence owns its identity, role, and scope. The extension owns the
/// source details and availability. The registry does not introduce another
/// representation of either record.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct EvidenceEntry {
    pub evidence: Evidence,
    pub extension: EvidenceExtension,
}

/// An append-only Evidence registry.
///
/// Entries are keyed by the canonical `Evidence.evidence_id`. Re-registering
/// an identical entry is idempotent; a different entry under the same ID is
/// rejected rather than overwriting the original.
#[derive(Clone, Debug, Default)]
pub struct EvidenceRegistry {
    evidence: BTreeMap<OpaqueId, EvidenceEntry>,
}

impl EvidenceRegistry {
    pub fn new() -> Self {
        Self::default()
    }

    /// Register an Evidence record and its extension.
    ///
    /// The domain's `validate_against` method is the single validation
    /// authority for the Evidence/extension pair.
    pub fn register_evidence(
        &mut self,
        evidence: Evidence,
        extension: EvidenceExtension,
    ) -> RegistrationOutcome {
        if let Err(error) = evidence.validate_against(&extension) {
            return RegistrationOutcome::Rejected(EvidenceRejection::InvalidRecord(error));
        }

        let evidence_id = evidence.evidence_id.clone();
        let entry = EvidenceEntry {
            evidence,
            extension,
        };

        if let Some(existing) = self.evidence.get(&evidence_id) {
            return if existing == &entry {
                RegistrationOutcome::AlreadyPresent
            } else {
                RegistrationOutcome::Rejected(EvidenceRejection::IdentityConflict { evidence_id })
            };
        }

        self.evidence.insert(evidence_id, entry);
        RegistrationOutcome::Registered
    }

    /// Return a registered Evidence entry by its canonical identity.
    pub fn get_evidence(&self, id: &OpaqueId) -> Option<&EvidenceEntry> {
        self.evidence.get(id)
    }

    /// Whether an Evidence identity is registered.
    pub fn contains_evidence(&self, id: &OpaqueId) -> bool {
        self.evidence.contains_key(id)
    }

    /// Number of registered Evidence entries.
    pub fn evidence_count(&self) -> usize {
        self.evidence.len()
    }

    /// Decide whether a Claim may cite this Evidence when no scope context
    /// is available.
    ///
    /// This compatibility entry point deliberately fails closed for
    /// Available evidence: without the citing Claim's required scopes, the
    /// registry cannot establish that the Evidence is eligible for attachment.
    /// Call `attachment_decision_for_scopes` when that context is available.
    pub fn attachment_decision(&self, evidence_id: &OpaqueId) -> AttachmentDecision {
        let Some(entry) = self.evidence.get(evidence_id) else {
            return AttachmentDecision::UnknownEvidence {
                evidence_id: evidence_id.clone(),
            };
        };

        match &entry.extension.availability {
            EvidenceAvailability::Available => AttachmentDecision::Defer {
                reason: "scope required: attachment requires explicit scope context".into(),
            },
            EvidenceAvailability::Unavailable => AttachmentDecision::Defer {
                reason: "unavailable: source payload is not retained".into(),
            },
            EvidenceAvailability::Restricted => AttachmentDecision::Defer {
                reason: "restricted: evidence is not currently attachable".into(),
            },
            EvidenceAvailability::Forgotten => AttachmentDecision::Defer {
                reason: "forgotten: source was erased under a forget fence".into(),
            },
        }
    }

    /// Decide whether a Claim may cite this Evidence after checking scope.
    ///
    /// Every required scope must be present in the Evidence's scope set by
    /// full `ScopeRef` identity. An empty or invalid required scope set fails
    /// closed. Evidence availability is checked before returning `Attach`.
    pub fn attachment_decision_for_scopes(
        &self,
        evidence_id: &OpaqueId,
        required_scopes: &[ScopeRef],
    ) -> AttachmentDecision {
        let Some(entry) = self.evidence.get(evidence_id) else {
            return AttachmentDecision::UnknownEvidence {
                evidence_id: evidence_id.clone(),
            };
        };

        match &entry.extension.availability {
            EvidenceAvailability::Unavailable => {
                return AttachmentDecision::Defer {
                    reason: "unavailable: source payload is not retained".into(),
                };
            }
            EvidenceAvailability::Restricted => {
                return AttachmentDecision::Defer {
                    reason: "restricted: evidence is not currently attachable".into(),
                };
            }
            EvidenceAvailability::Forgotten => {
                return AttachmentDecision::Defer {
                    reason: "forgotten: source was erased under a forget fence".into(),
                };
            }
            EvidenceAvailability::Available => {}
        }

        if required_scopes.is_empty() {
            return AttachmentDecision::Defer {
                reason: "scope required: required scope set is empty".into(),
            };
        }

        if required_scopes
            .iter()
            .any(|scope| scope.validate().is_err())
        {
            return AttachmentDecision::Defer {
                reason: "scope invalid: required scope failed domain validation".into(),
            };
        }

        if !scope_set_contains_all(&entry.evidence.scope_refs, required_scopes) {
            return AttachmentDecision::Defer {
                reason: "scope mismatch: evidence does not contain every required scope".into(),
            };
        }

        AttachmentDecision::Attach
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum AttachmentDecision {
    Attach,
    Defer { reason: String },
    UnknownEvidence { evidence_id: OpaqueId },
}

#[cfg(test)]
mod tests {
    use super::*;
    use memory_domain::{
        ActorRef, EvidenceKind, EvidenceRef, EvidenceRole, EvidenceSourceRef, ExternalSourceRef,
        ScopeKind,
    };

    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }

    fn scope(value: &str) -> ScopeRef {
        ScopeRef {
            scope_id: id(value),
            scope_kind: ScopeKind::User,
            namespace_key: format!("user:{value}"),
        }
    }

    fn register_available(
        registry: &mut EvidenceRegistry,
        evidence_id: &str,
        evidence_scopes: Vec<ScopeRef>,
    ) -> OpaqueId {
        let evidence_key = id(evidence_id);
        let evidence = Evidence {
            evidence_id: evidence_key.clone(),
            source_ref: id("source-1"),
            recorded_at: "2026-12-01T00:00:00Z".to_owned(),
            scope_refs: evidence_scopes,
            role: EvidenceRole::Supports,
        };
        let extension = EvidenceExtension {
            evidence_ref: EvidenceRef::new(evidence_id).unwrap(),
            kind: EvidenceKind::Document,
            source_ref: EvidenceSourceRef::External(
                ExternalSourceRef::new("external-source-1").unwrap(),
            ),
            locator: None,
            observed_at: None,
            collector: ActorRef {
                actor_id: id("collector-1"),
            },
            integrity_digest: None,
            source_reliability_ref: None,
            availability: EvidenceAvailability::Available,
        };

        assert_eq!(
            registry.register_evidence(evidence, extension),
            RegistrationOutcome::Registered
        );

        evidence_key
    }

    #[test]
    fn available_evidence_attaches_only_when_all_required_scopes_match() {
        let mut registry = EvidenceRegistry::new();
        let evidence_id = register_available(
            &mut registry,
            "evidence-scope-match",
            vec![scope("scope-A"), scope("scope-B")],
        );

        assert_eq!(
            registry.attachment_decision_for_scopes(
                &evidence_id,
                &[scope("scope-A"), scope("scope-B")],
            ),
            AttachmentDecision::Attach
        );
    }

    #[test]
    fn available_evidence_defers_when_any_required_scope_is_missing() {
        let mut registry = EvidenceRegistry::new();
        let evidence_id = register_available(
            &mut registry,
            "evidence-scope-missing",
            vec![scope("scope-A")],
        );

        assert!(matches!(
            registry.attachment_decision_for_scopes(
                &evidence_id,
                &[scope("scope-A"), scope("scope-B")],
            ),
            AttachmentDecision::Defer { .. }
        ));
    }

    #[test]
    fn unscoped_attachment_decision_defers_available_evidence() {
        let mut registry = EvidenceRegistry::new();
        let evidence_id =
            register_available(&mut registry, "evidence-unscoped", vec![scope("scope-A")]);

        assert!(matches!(
            registry.attachment_decision(&evidence_id),
            AttachmentDecision::Defer { .. }
        ));
    }

    #[test]
    fn empty_required_scopes_are_rejected_for_attachment() {
        let mut registry = EvidenceRegistry::new();
        let evidence_id = register_available(
            &mut registry,
            "evidence-empty-required-scopes",
            vec![scope("scope-A")],
        );

        assert!(matches!(
            registry.attachment_decision_for_scopes(&evidence_id, &[]),
            AttachmentDecision::Defer { .. }
        ));
    }
}
