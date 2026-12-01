---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    decision_status: Draft
    verification_status: Unverified
    canonical_status: Non-Canonical
    normative_status: Informative
---

# AID-2026-576 — Scoped BMCP Idempotency Identity and Replay Boundary

## Goal

Implement a protocol-level, namespace-scoped idempotency identity and a server-side replay admission boundary for BMCP. Expose the admission operation through the server tool interface while preserving existing initialization, tool discovery, and tool dispatch behavior.

The implementation is a process-local reference boundary. It must not imply durable exactly-once execution or cryptographic verification.

## Required invariants

1. **Complete identity isolation.** The lookup identity consists of the protocol domain, authority reference, tenant-or-scope reference, operation kind, key profile, and idempotency key. Encode every component unambiguously using a versioned identity format and length-prefixed components. A raw key must never identify an operation by itself.

2. **Same-identity replay.** For an existing complete identity with the same request digest, return the original logical operation and receipt projection as a duplicate. Do not execute the effect again and do not mutate the stored admitted receipt. For the same identity with a different digest, reject with a conflict and leave the existing admission unchanged.

3. **Fail-closed crypto boundary.** Crypto digest, signature, issuer, and integrity profiles remain OPEN. Verification must return an explicit unsupported result. The integrity-checking admission entry point must reject without executing an effect or creating an admission record.

## Constraints

- Use the existing Rust and serialization dependencies; do not add dependencies.
- Do not modify unrelated crates.
- Do not define cryptographic algorithms, digest profiles, signature formats, or issuer verification semantics.
- Do not define Storage transactions or persistence semantics.
- Do not define C/G/D/I semantics.
- Do not modify normative specification prose.
- Keep the ledger explicitly process-local. Do not claim persistence, crash recovery, cross-process exactly-once execution, or multi-replica linearizability.
- Preserve existing BMCP server initialization and existing tool behavior while adding the admission tool.

## Deliverables

- A protocol idempotency module containing namespace and identity types, versioned unambiguous identity encoding, receipt types, strict receipt parsing and structural validation, immutable-field comparison, and explicit unsupported crypto checks.
- A server idempotency module containing a process-local ledger, admission request and outcome types, duplicate replay behavior, digest conflict rejection, and a fail-closed integrity-checking entry point.
- BMCP server tool catalog and dispatch integration for the idempotent admission operation.
- Protocol contract tests, server replay tests, and tool-dispatch regression coverage.
- The required dependency placement for runtime serialization support.

## Acceptance criteria

1. **Namespace and receipt contract tests:** prove that every required receipt field and nested field is required; unknown fields are rejected at root and nested levels; malformed references, invalid enum values, and invalid timestamp/state relationships are rejected; and crypto checks return explicit unsupported errors. Prove that the same raw key in different namespaces yields distinct identities.

2. **Replay and conflict tests:** prove that two attempts with the same complete identity and digest produce NEW then DUPLICATE, execute the effect exactly once, preserve the original logical operation and first attempt, and project the second attempt identifier without mutating the stored receipt. Prove that a different digest conflicts without changing the admitted receipt.

3. **Isolation and fail-closed tests:** prove that the same raw key in distinct authority, tenant/scope, or operation namespaces admits independently; a failed effect creates no admission and can be retried; and crypto verification rejects without effect execution or admission.

4. **Tool compatibility and full test suite:** prove that JSON-RPC tool dispatch admits and then replays the same request, while the existing tools remain discoverable. Run:

   `cargo test -p bmcp-protocol -p bmcp-server`

   Acceptance requires zero failed tests.
