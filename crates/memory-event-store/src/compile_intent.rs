//! Backend-neutral view over a pending compile intent read from a durable outbox.
//!
//! A pending intent is evidence, not a request: the compiler has to read
//! `(receipt, envelope, payload bytes)` from whichever store produced the row,
//! without naming that store's types. `CompileIntentView` is that read-only
//! contract.
//!
//! The payload is exposed as bytes, never as a `String`. The compiler re-digests
//! the exact bytes and rejects non-UTF-8 payloads, so a convenience decoding
//! accessor here would move that decision into the adapter.

use crate::{AcceptedReceipt, EventEnvelope};

/// Read-only access to the three parts of a pending compile intent.
pub trait CompileIntentView {
    fn receipt(&self) -> &AcceptedReceipt;

    fn envelope(&self) -> &EventEnvelope;

    fn payload_bytes(&self) -> &[u8];
}
