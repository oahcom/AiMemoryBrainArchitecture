//! Adapter from a durable compile-outbox row to a compiler `AcceptedEvent`.
//!
//! RT-19 stage 4 moved this adapter out of `memory-compiler`: it is the only
//! place that names the concrete `SqliteEventStore` intent type, so it belongs
//! to the composition root, not to the compiler business crate.

use memory_compiler::{raw_payload_digest, AcceptedEvent, CompilerError, Identity};
use memory_event_store_sqlite::PendingCompileIntent;

/// Build the compiler input from a pending compile intent read out of the
/// durable outbox.
///
/// This is the only place a production caller gets an `AcceptedEvent` whose
/// `compile_intent_durable` is not a lie. `IngestionStage::run` rejects
/// `compile_intent_durable == false`, so the flag has to come from evidence
/// rather than from the caller. The evidence here is that the row was returned
/// by `SqliteEventStore::pending_compile_intents()`, whose query inner-joins
/// `compile_outbox` with `accepted_events` and `event_payloads`: a row exists
/// only because a `compile_outbox` row exists.
///
/// The bytes are re-digested instead of trusted. The store verified them on
/// write, but the intent is a snapshot taken later, and an adapter that copies
/// `receipt.payload_digest` without recomputing would pass a tampered payload
/// straight into compilation.
///
/// The struct is sealed: its fields are private, and its only source is a
/// store-backed row returned by `SqliteEventStore::pending_compile_intents()`.
/// Callers cannot construct a forged intent with
/// `compile_intent_durable: true`. The remaining guarantee boundary is that
/// the payload bytes are re-digested by this adapter rather than trusted from
/// the stored receipt or envelope.
pub fn accepted_event_from(
    intent: &PendingCompileIntent,
) -> Result<AcceptedEvent, CompilerError> {
    let event_id = Identity::new(intent.receipt().event_id.as_str().to_owned())?;
    let receipt_id = Identity::new(intent.receipt().receipt_id.as_str().to_owned())?;

    // Lossy decoding would silently change the bytes whose digest was accepted.
    let payload =
        String::from_utf8(intent.payload_bytes()).map_err(|_| CompilerError::InvalidPayloadEncoding)?;

    let computed_digest = raw_payload_digest(&payload);
    if intent.receipt().payload_digest != computed_digest {
        return Err(CompilerError::PayloadDigestMismatch {
            declared: intent.receipt().payload_digest.clone(),
            computed: computed_digest,
        });
    }
    if intent.envelope().payload_digest != computed_digest {
        return Err(CompilerError::PayloadDigestMismatch {
            declared: intent.envelope().payload_digest.clone(),
            computed: computed_digest,
        });
    }

    Ok(AcceptedEvent {
        event_id,
        receipt_id,
        payload_digest: computed_digest,
        payload,
        compile_intent_durable: true,
    })
}
