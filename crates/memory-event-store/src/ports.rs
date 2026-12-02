//! Ports an adapter must satisfy for consumers that may not name the adapter.
//!
//! These are the seams that keep `memory-compiler` free of `rusqlite` and of
//! the SQLite event store: the compiler sees a pending compile intent and a
//! forget-fence projection through these traits, and the composition root
//! injects the concrete store.

use crate::{AcceptedReceipt, EventEnvelope};

/// A pending compile intent, as much of it as the compiler is allowed to read.
pub trait PendingCompileIntentView {
    fn receipt(&self) -> &AcceptedReceipt;
    fn envelope(&self) -> &EventEnvelope;
    fn payload_bytes(&self) -> Vec<u8>;
}

/// One namespace's authoritative Forget Fence watermarks.
///
/// Only the two watermarks the publication gate compares are exposed; the
/// projection's issuer, commit cursor and reason digest stay in the adapter.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct FenceProjection {
    pub namespace_key: String,
    pub d_fence_generation: u64,
    pub i_permission_epoch: u64,
}

/// Reads the authoritative projection for one namespace.
pub trait FenceProjectionSource {
    fn projection_for(&self, namespace_key: &str) -> Result<Option<FenceProjection>, String>;
}
