//! Deterministic, fail-closed G-side admission for derivative publication.
//!
//! This module does not perform persistence, head advancement, or delivery.
//! Its receipt checks establish structural evidence only; they do not prove
//! D/Storage atomic registration, crash recovery, or atomic visibility.

use crate::{validate_snapshot, ContextError, ContextSnapshot};
use memory_domain::OpaqueId;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;

const ATOMICITY_RECEIPT_PREFIX: &str = "atomicity-receipt:v1:";

fn first_registration_sequence() -> u64 {
    1
}

/// Scope information used to identify whether a registration barrier applies.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct FenceScope {
    pub context_id: OpaqueId,
    pub affected_lineages: Vec<String>,
}

/// A closed registration barrier supplied by the authoritative caller.
///
/// A zero sequence, empty closure timestamp, or unknown lineage scope is
/// treated as insufficient evidence and therefore fails closed.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct RegistrationBarrier {
    pub barrier_id: String,
    pub context_id: OpaqueId,
    pub barrier_sequence: u64,
    pub closed_at: String,
    pub affected_lineages: Vec<String>,
}

/// A D registration record.
///
/// The receipt is opaque to G. G can check its presence and structural
/// version prefix, but cannot independently authenticate D's atomicity proof.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct RegistrationRecord {
    pub registration_sequence: u64,
    pub atomicity_receipt: Option<String>,
    pub registered_at: String,
}

/// Errors encountered while constructing the local registration ledger.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum RegistrationRecordError {
    EmptyProducerWorkItemId,
    InvalidRegistrationSequence { expected: u64, actual: u64 },
    EmptyRegisteredAt,
    DuplicateProducerWorkItemId { producer_work_item_id: String },
    SequenceOverflow,
}

/// Result of looking up a producer work item.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum RegistrationLookup {
    Known(RegistrationRecord),
    Unknown,
}

/// Local, serializable dependency-registration evidence.
///
/// `record` accepts only a contiguous sequence beginning at one. This
/// prevents a locally constructed ledger from silently treating a gap as
/// successful registration evidence. It does not prove that the ledger
/// contains every registration in the authoritative D registry.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct DependencyLedger {
    records: HashMap<String, RegistrationRecord>,
    #[serde(default = "first_registration_sequence")]
    next_registration_sequence: u64,
}

impl Default for DependencyLedger {
    fn default() -> Self {
        Self {
            records: HashMap::new(),
            next_registration_sequence: first_registration_sequence(),
        }
    }
}

impl DependencyLedger {
    /// Record one registration in contiguous sequence order.
    pub fn record(
        &mut self,
        producer_work_item_id: impl Into<String>,
        record: RegistrationRecord,
    ) -> Result<(), RegistrationRecordError> {
        let producer_work_item_id = producer_work_item_id.into();

        if producer_work_item_id.trim().is_empty() {
            return Err(RegistrationRecordError::EmptyProducerWorkItemId);
        }

        if record.registered_at.trim().is_empty() {
            return Err(RegistrationRecordError::EmptyRegisteredAt);
        }

        if self.records.contains_key(&producer_work_item_id) {
            return Err(RegistrationRecordError::DuplicateProducerWorkItemId {
                producer_work_item_id,
            });
        }

        if record.registration_sequence != self.next_registration_sequence {
            return Err(RegistrationRecordError::InvalidRegistrationSequence {
                expected: self.next_registration_sequence,
                actual: record.registration_sequence,
            });
        }

        let next = self
            .next_registration_sequence
            .checked_add(1)
            .ok_or(RegistrationRecordError::SequenceOverflow)?;

        self.records.insert(producer_work_item_id, record);
        self.next_registration_sequence = next;

        Ok(())
    }

    /// Return a cloned record or an explicit unknown result.
    pub fn lookup(&self, producer_work_item_id: &str) -> RegistrationLookup {
        match self.records.get(producer_work_item_id) {
            Some(record) => RegistrationLookup::Known(record.clone()),
            None => RegistrationLookup::Unknown,
        }
    }

    /// Number of locally recorded producer work items.
    pub fn len(&self) -> usize {
        self.records.len()
    }

    /// Whether the local ledger contains no registration records.
    pub fn is_empty(&self) -> bool {
        self.records.is_empty()
    }
}

/// A derivative publication request evaluated against a registration barrier.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct DerivativePublication {
    pub producer_work_item_id: String,
    pub context_id: OpaqueId,
    pub registration_sequence: Option<u64>,
    pub lineages: Vec<String>,
    pub registered_after_close: bool,
}

/// Stable terminal decision for G-side derivative admission.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum TerminalDisposition {
    Published,
    RejectedLateDerivative {
        producer_work_item_id: String,
        registration_sequence: u64,
        barrier_sequence: u64,
    },
    BlockedUnknownRegistration {
        producer_work_item_id: String,
        reason: String,
    },
    BlockedUnknownAtomicity {
        producer_work_item_id: String,
    },
}

fn blocked_registration(publication: &DerivativePublication, reason: &str) -> TerminalDisposition {
    TerminalDisposition::BlockedUnknownRegistration {
        producer_work_item_id: publication.producer_work_item_id.clone(),
        reason: reason.to_owned(),
    }
}

fn valid_atomicity_receipt(receipt: &str) -> bool {
    receipt
        .strip_prefix(ATOMICITY_RECEIPT_PREFIX)
        .is_some_and(|value| !value.trim().is_empty())
}

fn barrier_scope_applies(
    barrier: &RegistrationBarrier,
    publication: &DerivativePublication,
) -> Result<bool, String> {
    if barrier.context_id != publication.context_id {
        return Err("context_scope_mismatch".to_owned());
    }

    if barrier.barrier_id.trim().is_empty() {
        return Err("unknown_barrier_identity".to_owned());
    }

    if barrier.barrier_sequence == 0 || barrier.closed_at.trim().is_empty() {
        return Err("unknown_barrier_closure".to_owned());
    }

    if barrier.affected_lineages.is_empty() || publication.lineages.is_empty() {
        return Err("unknown_lineage_scope".to_owned());
    }

    if barrier
        .affected_lineages
        .iter()
        .any(|lineage| lineage.trim().is_empty())
        || publication
            .lineages
            .iter()
            .any(|lineage| lineage.trim().is_empty())
    {
        return Err("ambiguous_lineage_scope".to_owned());
    }

    Ok(publication
        .lineages
        .iter()
        .any(|lineage| barrier.affected_lineages.contains(lineage)))
}

/// Evaluate derivative publication without IO or clock access.
///
/// Unknown registration, sequence gaps, ambiguous scope, and unverifiable
/// receipt evidence fail closed. A structurally valid receipt is not proof
/// of D/Storage atomicity; that cross-component guarantee remains OPEN.
pub fn evaluate_derivative_publication(
    barrier: Option<&RegistrationBarrier>,
    ledger: &DependencyLedger,
    publication: &DerivativePublication,
) -> TerminalDisposition {
    if publication.producer_work_item_id.trim().is_empty() {
        return blocked_registration(publication, "empty_producer_work_item_id");
    }

    let record = match ledger.lookup(&publication.producer_work_item_id) {
        RegistrationLookup::Known(record) => record,
        RegistrationLookup::Unknown => {
            return blocked_registration(publication, "unknown_registration");
        }
    };

    let registration_sequence = match publication.registration_sequence {
        Some(sequence) if sequence > 0 => sequence,
        _ => {
            return blocked_registration(publication, "unknown_registration_sequence");
        }
    };

    if registration_sequence != record.registration_sequence {
        return blocked_registration(publication, "registration_sequence_mismatch");
    }

    if record.registered_at.trim().is_empty() {
        return blocked_registration(publication, "unknown_registration_time");
    }

    let receipt_is_valid = record
        .atomicity_receipt
        .as_deref()
        .is_some_and(valid_atomicity_receipt);

    if !receipt_is_valid {
        return TerminalDisposition::BlockedUnknownAtomicity {
            producer_work_item_id: publication.producer_work_item_id.clone(),
        };
    }

    let Some(barrier) = barrier else {
        return TerminalDisposition::Published;
    };

    let applies = match barrier_scope_applies(barrier, publication) {
        Ok(applies) => applies,
        Err(reason) => return blocked_registration(publication, &reason),
    };

    if !applies {
        return TerminalDisposition::Published;
    }

    if publication.registered_after_close {
        return TerminalDisposition::RejectedLateDerivative {
            producer_work_item_id: publication.producer_work_item_id.clone(),
            registration_sequence,
            barrier_sequence: barrier.barrier_sequence,
        };
    }

    if registration_sequence > barrier.barrier_sequence {
        return TerminalDisposition::RejectedLateDerivative {
            producer_work_item_id: publication.producer_work_item_id.clone(),
            registration_sequence,
            barrier_sequence: barrier.barrier_sequence,
        };
    }

    TerminalDisposition::Published
}

/// Apply a successful admission decision to a candidate snapshot.
///
/// This is a visibility-admission function only. It validates the snapshot
/// and returns it unchanged on success. It never writes a Context head,
/// advances a version, creates a sendable DeliveryIntent, or persists a
/// publication receipt.
///
/// On rejection, the supplied snapshot is consumed but never mutated or
/// returned. Its entries therefore remain private to the caller.
pub fn admit_derived_snapshot(
    barrier: Option<&RegistrationBarrier>,
    ledger: &DependencyLedger,
    publication: &DerivativePublication,
    snapshot: ContextSnapshot,
) -> Result<ContextSnapshot, ContextError> {
    let disposition = evaluate_derivative_publication(barrier, ledger, publication);

    match disposition {
        TerminalDisposition::Published => {}
        TerminalDisposition::RejectedLateDerivative {
            producer_work_item_id,
            registration_sequence,
            barrier_sequence,
        } => {
            return Err(ContextError::LateDerivativeAfterClosedBarrier {
                producer_work_item_id,
                registration_sequence,
                barrier_sequence,
            });
        }
        TerminalDisposition::BlockedUnknownRegistration {
            producer_work_item_id,
            ..
        } => {
            return Err(ContextError::UnknownDerivativeRegistration {
                producer_work_item_id,
            });
        }
        TerminalDisposition::BlockedUnknownAtomicity {
            producer_work_item_id,
        } => {
            return Err(ContextError::UnknownDerivativeAtomicity {
                producer_work_item_id,
            });
        }
    }

    if snapshot.identity.context_id != publication.context_id {
        return Err(ContextError::AmbiguousDerivativeBarrierScope {
            context_id: publication.context_id.as_str().to_owned(),
        });
    }

    if let Some(barrier) = barrier {
        if barrier.context_id != publication.context_id
            || barrier.affected_lineages.is_empty()
            || publication.lineages.is_empty()
            || barrier.barrier_sequence == 0
            || barrier.closed_at.trim().is_empty()
        {
            return Err(ContextError::AmbiguousDerivativeBarrierScope {
                context_id: publication.context_id.as_str().to_owned(),
            });
        }

        // Every entry must retain source attribution. The publication's
        // lineage decision above applies to the whole derived artifact.
        for entry in &snapshot.entries {
            if entry.source_refs.is_empty() {
                return Err(ContextError::AmbiguousDerivativeBarrierScope {
                    context_id: publication.context_id.as_str().to_owned(),
                });
            }
        }
    }

    // Empty snapshots are valid visibility results. Return them without
    // invoking entry validation, which may impose entry-level requirements.
    if snapshot.entries.is_empty() {
        return Ok(snapshot);
    }

    validate_snapshot(&snapshot)?;

    Ok(snapshot)
}
