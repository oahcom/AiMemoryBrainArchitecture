//! Backend-neutral durable Event Store contract.
//! 事件接收是持久化边界，不等于编译或 Canonical Memory Commit。
//! 本契约将 D-issued Fence/Cursor 与 Storage-derived projection 分离，
//! 防止 Storage 实现方成为逻辑 Fence authority。

use memory_domain::{OpaqueId, ScopeRef, TimeValue};

#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub enum EventClassification {
    Observed,
    Reported,
    Planned,
    Predicted,
    Attempted,
    Outcome,
    Administrative,
    Unknown,
}

#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct EventEnvelope {
    pub event_kind: String,
    pub source_type: String,
    pub source_id: OpaqueId,
    pub producer_actor_ref: OpaqueId,
    pub scope_refs: Vec<ScopeRef>,
    pub event_time: Option<TimeValue>,
    pub payload_ref: String,
    pub payload_digest: String,
    pub classification: EventClassification,
    pub idempotency_key: String,
    pub retention_class: String,
    pub correlation_id: OpaqueId,
}

#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct AcceptedReceipt {
    pub event_id: OpaqueId,
    pub receipt_id: OpaqueId,
    pub accepted_at: String,
    pub payload_digest: String,
    pub processing_state: ProcessingState,
}

#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub enum ProcessingState {
    Pending,
    Suppressed,
    Processing,
    Compiled,
    DeadLetter,
}

/// An opaque logical Fence/Cursor issued by D.
///
/// This type MUST represent an exact D-issued authority value. Storage MUST NOT
/// construct, deserialize, increment, reconstruct, or substitute this value
/// (contract L87-L88/L195/L198/L248/L297/L307/L309).
///
/// Construction is restricted to the crate's sealed D authority capability.
/// Consumers MUST use the read-only accessors. This type MUST NOT be confused
/// with a Storage-derived [`FenceProjection`].
///
/// ```compile_fail
/// let _ = memory_event_store::IssuedFence::new(1, 2);
/// ```
///
/// ```compile_fail
/// let _ = memory_event_store::IssuedFence {
///     scope: todo!(),
///     generation: 1,
///     cursor: todo!(),
/// };
/// ```
///
/// ```compile_fail
/// let _ = memory_event_store::IssuedFence::default();
/// ```
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct IssuedFence {
    scope: ScopeRef,
    generation: u64,
    cursor: OpaqueId,
}

impl IssuedFence {
    /// Returns the scope to which this D-issued authority value is bound.
    pub fn scope(&self) -> &ScopeRef {
        &self.scope
    }

    /// Returns the exact generation issued by D.
    pub fn generation(&self) -> u64 {
        self.generation
    }

    /// Returns the exact cursor issued by D.
    pub fn cursor(&self) -> &OpaqueId {
        &self.cursor
    }

    /// Creates a Storage-facing projection of this exact D-issued value.
    ///
    /// This operation MUST NOT allocate or advance logical authority.
    /// The returned projection is data only and MUST NOT be treated as an
    /// independently issued Fence/Cursor (contract L195/L198/L248).
    pub fn projection(&self) -> FenceProjection {
        FenceProjection {
            scope: self.scope.clone(),
            generation: self.generation,
            cursor: self.cursor.clone(),
        }
    }
}

/// Sealed capability for issuing logical Fence/Cursor values.
///
/// Implementations MUST be controlled by the D authority boundary.
/// Storage implementations MUST NOT implement this capability or mint
/// logical authority (contract L88/L195/L297).
pub trait FenceIssuingAuthority: sealed::Sealed {
    /// Issues an opaque D-authoritative Fence/Cursor for one scope.
    ///
    /// The caller MUST supply the exact generation and cursor committed by D.
    /// Implementations MUST NOT derive either value from Storage-local state
    /// (contract L88/L297/L301/L307/L309).
    fn issue_fence(&self, scope: ScopeRef, generation: u64, cursor: OpaqueId) -> IssuedFence {
        IssuedFence {
            scope,
            generation,
            cursor,
        }
    }
}

mod sealed {
    pub trait Sealed {}
}

/// Internal D authority capability.
///
/// The private constructor and sealed implementation ensure that external
/// Storage crates cannot obtain or implement the issuance capability.
///
/// This crate ships no production issuer: D's canonical-commit path owns the
/// real capability. The token exists so the seal itself is exercised by the
/// tests below; it is compiled out of production builds so that no code path
/// inside this crate can mint authority either (contract L297/L307).
#[cfg(test)]
struct DAuthorityToken;

#[cfg(test)]
impl sealed::Sealed for DAuthorityToken {}

#[cfg(test)]
impl FenceIssuingAuthority for DAuthorityToken {}

/// A rebuildable Storage projection of an exact D-issued Fence/Cursor.
///
/// This public data shape is deliberately distinct from [`IssuedFence`].
/// Storage MAY persist and rebuild this projection, but MUST NOT allocate
/// an independent sequence, generation, or cursor, define authority coverage,
/// or use it as an issuance capability (contract L195/L198/L248).
///
/// The projection MUST preserve the exact D-issued scope, generation, and
/// cursor. Its generation is an observed authority value, not a Storage
/// sequence number (contract L88/L198/L297/L309).
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct FenceProjection {
    /// Scope associated with the authoritative D-issued value.
    pub scope: ScopeRef,
    /// Exact D-issued generation; never a Storage-local sequence.
    pub generation: u64,
    /// Exact D-issued cursor.
    pub cursor: OpaqueId,
}

impl FenceProjection {
    /// Returns whether this projection regresses relative to an existing one.
    ///
    /// A projection for another scope is also rejected. Implementations MUST
    /// perform this comparison against the currently committed projection,
    /// not against local row order or a locally allocated sequence
    /// (contract L89/L92/L195/L198).
    pub fn regresses_from(&self, current: &Self) -> bool {
        self.scope != current.scope || self.generation < current.generation
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum EventStoreError {
    CapacityUnavailable,
    IdempotencyConflict,
    ScopeMismatch,
    PermissionDenied,
    InvalidEnvelope,
    PayloadIntegrityMismatch,
    NotFoundOrNotVisible,
    TransactionUnavailable,
    /// The implementation cannot validate or persist D-issued Fence state.
    ///
    /// Fence-related operations MUST fail closed when authoritative input or
    /// implementation support is unavailable (contract L87/L89/L297/L301).
    FenceAuthorityUnavailable,
}

pub trait EventStore {
    fn accept(
        &mut self,
        envelope: EventEnvelope,
        scope: &[ScopeRef],
    ) -> Result<AcceptedReceipt, EventStoreError>;

    fn status(
        &self,
        event_id: &OpaqueId,
        scope: &[ScopeRef],
    ) -> Result<Option<AcceptedReceipt>, EventStoreError>;

    fn replay(
        &mut self,
        event_id: &OpaqueId,
        scope: &[ScopeRef],
    ) -> Result<AcceptedReceipt, EventStoreError>;

    /// Atomically applies an exact D-issued Fence/Cursor to its bound scope.
    ///
    /// Implementations MUST reject stale or regressing generations and MUST
    /// leave the previously committed projection unchanged on rejection.
    /// Comparison MUST use the authoritative generation and scope, never
    /// Storage-local row order or an independently allocated sequence.
    ///
    /// Implementations MUST serialize Fence validation and publication against
    /// concurrent authority changes (contract L87-L89/L92/L195/L198/L248).
    ///
    /// The default implementation fails closed. Implementations MUST NOT
    /// synthesize replacement authority when this operation is unavailable
    /// (contract L297/L307/L309).
    fn apply_issued_fence(
        &mut self,
        _fence: &IssuedFence,
    ) -> Result<FenceProjection, EventStoreError> {
        Err(EventStoreError::FenceAuthorityUnavailable)
    }

    /// Reads the rebuildable projection for one scope.
    ///
    /// The result MUST be treated only as a Storage projection, never as an
    /// issuance capability or proof that Storage issued logical authority.
    /// Implementations MUST NOT manufacture a projection when authoritative
    /// state is unavailable (contract L195/L198/L248/L307).
    ///
    /// The default implementation fails closed.
    fn fence_projection(
        &self,
        _scope: &ScopeRef,
    ) -> Result<Option<FenceProjection>, EventStoreError> {
        Err(EventStoreError::FenceAuthorityUnavailable)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use memory_domain::{OpaqueId, ScopeKind};

    fn id(v: &str) -> OpaqueId {
        OpaqueId::new(v).unwrap()
    }

    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: id("s1"),
            scope_kind: ScopeKind::User,
            namespace_key: "user:s1".into(),
        }
    }

    // This crate can mint through its internal D capability; external crates
    // cannot construct the token, implement the sealed capability, or mint.
    fn issued(generation: u64, cursor: &str) -> IssuedFence {
        let authority = DAuthorityToken;
        authority.issue_fence(scope(), generation, id(cursor))
    }

    struct FakeEventStore {
        projection: Option<FenceProjection>,
    }

    impl EventStore for FakeEventStore {
        fn accept(
            &mut self,
            _envelope: EventEnvelope,
            _scope: &[ScopeRef],
        ) -> Result<AcceptedReceipt, EventStoreError> {
            Err(EventStoreError::TransactionUnavailable)
        }

        fn status(
            &self,
            _event_id: &OpaqueId,
            _scope: &[ScopeRef],
        ) -> Result<Option<AcceptedReceipt>, EventStoreError> {
            Err(EventStoreError::TransactionUnavailable)
        }

        fn replay(
            &mut self,
            _event_id: &OpaqueId,
            _scope: &[ScopeRef],
        ) -> Result<AcceptedReceipt, EventStoreError> {
            Err(EventStoreError::TransactionUnavailable)
        }

        fn apply_issued_fence(
            &mut self,
            fence: &IssuedFence,
        ) -> Result<FenceProjection, EventStoreError> {
            let next = fence.projection();

            if let Some(current) = &self.projection {
                if next.regresses_from(current) {
                    return Err(EventStoreError::InvalidEnvelope);
                }
            }

            self.projection = Some(next.clone());
            Ok(next)
        }

        fn fence_projection(
            &self,
            requested_scope: &ScopeRef,
        ) -> Result<Option<FenceProjection>, EventStoreError> {
            Ok(self
                .projection
                .as_ref()
                .filter(|projection| &projection.scope == requested_scope)
                .cloned())
        }
    }

    #[test]
    fn accepted_receipt_is_not_a_compilation_receipt() {
        let receipt = AcceptedReceipt {
            event_id: id("e1"),
            receipt_id: id("r1"),
            accepted_at: "now".into(),
            payload_digest: "d1".into(),
            processing_state: ProcessingState::Pending,
        };
        assert_eq!(receipt.processing_state, ProcessingState::Pending);
    }

    #[test]
    fn envelope_requires_explicit_scope_and_idempotency_identity() {
        let envelope = EventEnvelope {
            event_kind: "observation".into(),
            source_type: "test".into(),
            source_id: id("source"),
            producer_actor_ref: id("actor"),
            scope_refs: vec![scope()],
            event_time: None,
            payload_ref: "payload".into(),
            payload_digest: "digest".into(),
            classification: EventClassification::Observed,
            idempotency_key: "op1".into(),
            retention_class: "default".into(),
            correlation_id: id("corr"),
        };
        assert_eq!(envelope.scope_refs.len(), 1);
        assert!(!envelope.idempotency_key.is_empty());
    }

    #[test]
    fn issued_fence_is_minted_only_through_the_internal_authority_capability() {
        let fence = issued(7, "cursor-7");

        assert_eq!(fence.scope(), &scope());
        assert_eq!(fence.generation(), 7);
        assert_eq!(fence.cursor(), &id("cursor-7"));

        let projection = fence.projection();
        assert_eq!(projection.scope, scope());
        assert_eq!(projection.generation, 7);
        assert_eq!(projection.cursor, id("cursor-7"));
    }

    #[test]
    fn lower_generation_is_rejected_without_overwriting_the_projection() {
        let mut store = FakeEventStore { projection: None };

        let high = issued(9, "cursor-9");
        let low = issued(8, "cursor-8");

        store.apply_issued_fence(&high).unwrap();

        assert_eq!(
            store.apply_issued_fence(&low),
            Err(EventStoreError::InvalidEnvelope)
        );

        let persisted = store.fence_projection(&scope()).unwrap().unwrap();
        assert_eq!(persisted.generation, 9);
        assert_eq!(persisted.cursor, id("cursor-9"));
    }

    #[test]
    fn fence_methods_fail_closed_for_implementations_without_fence_support() {
        // This implementation intentionally implements only the original
        // EventStore methods. The default fence methods require no adaptation.
        struct LegacyFake;

        impl EventStore for LegacyFake {
            fn accept(
                &mut self,
                _envelope: EventEnvelope,
                _scope: &[ScopeRef],
            ) -> Result<AcceptedReceipt, EventStoreError> {
                Err(EventStoreError::TransactionUnavailable)
            }

            fn status(
                &self,
                _event_id: &OpaqueId,
                _scope: &[ScopeRef],
            ) -> Result<Option<AcceptedReceipt>, EventStoreError> {
                Err(EventStoreError::TransactionUnavailable)
            }

            fn replay(
                &mut self,
                _event_id: &OpaqueId,
                _scope: &[ScopeRef],
            ) -> Result<AcceptedReceipt, EventStoreError> {
                Err(EventStoreError::TransactionUnavailable)
            }
        }

        let mut store = LegacyFake;
        let fence = issued(1, "cursor-1");

        assert_eq!(
            store.apply_issued_fence(&fence),
            Err(EventStoreError::FenceAuthorityUnavailable)
        );
        assert_eq!(
            store.fence_projection(&scope()),
            Err(EventStoreError::FenceAuthorityUnavailable)
        );
    }
}
