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

# Session Evidence — AID-2026-576

## Implementing session identity

- implementing_ai_session: `NOT_RECORDED`
- session_reference_status: `NOT_RECORDED`
- The provider conversation identifier was not exposed to the implementation author. No provider conversation ID or independently verifiable session reference is asserted.

## Executed prompt snapshot

- Snapshot: `14-ai-development/work-items/AID-2026-576/prompt-v1.md`
- SHA-256: `8670be31ed963e4b0cfa2d1547786bea2e155f27c118fba26a47db3dd4a0c890`
- Byte count: `4523`
- Git blob SHA: `8b23783a7b155f35f9a23a65ee18b192c0a00744`
- Provenance: `NOT_VERIFIED`

The digest, byte count, and blob identifier are placeholders pending the operator's post-write calculation and repository readback. They are not represented as independently verified values in this record.

## AI input materials

The implementation task was grounded in the user-provided scope, invariants, repository baseline, and implementation constraints, together with the following source and test materials:

- Protocol crate module declarations and existing protocol serialization conventions.
- Existing BMCP server library, tool catalog, and tool dispatch implementation.
- Existing protocol and server Cargo dependency declarations.
- Existing protocol contract-test and server integration-test conventions.
- The user-provided requirements for complete namespace identity, strict receipt structure, immutable receipt fields, replay behavior, conflict handling, and fail-closed crypto handling.

The concrete implementation surface recorded for this work item comprises:

- Protocol identity and receipt contract.
- Protocol module export.
- Server process-local idempotency ledger.
- Server tool catalog and dispatch integration.
- Protocol idempotency contract tests.
- Server replay and JSON-RPC dispatch tests.
- Server runtime serialization dependency placement.
- Existing tool-dispatch test expectation updated for the additional tool.

## AI-visible implementation output

The resulting implementation was reported as landed on branch `feat/aid-bmcp-h-replay-boundary`, based on `main` at `d448fd6f657c70e6748870745848e81989e65983`.

Added implementation and test components:

- Protocol namespace, identity encoding, receipt structure, strict parsing, structural validation, immutable-field comparison, and unsupported crypto verification.
- Process-local server ledger with NEW admission, DUPLICATE replay, digest conflict rejection, and a fail-closed integrity-checking entry point.
- BMCP admission tool registration and dispatch.

Modified integration points:

- Protocol module export.
- Server library tool catalog and dispatch.
- Server dependency placement for runtime serialization.
- Existing tool-dispatch test count to account for the additional tool.

## Test execution evidence

The reported command was:

```text
cargo test -p bmcp-protocol -p bmcp-server
```

Reported results:

| Test group | Tests | Failures |
|---|---:|---:|
| Protocol unit tests | 8 | 0 |
| Protocol idempotency contract tests | 9 | 0 |
| Protocol P0 conformance tests | 4 | 0 |
| Protocol engineering memory tests | 16 | 0 |
| Server unit tests | 3 | 0 |
| Server idempotency replay tests | 6 | 0 |
| Server protocol parity tests | 4 | 0 |
| Server runtime scenario tests | 14 | 0 |
| Server tool dispatch tests | 13 | 0 |
| **Total** | **77** | **0** |

All listed test groups were reported PASS. This evidence records the user-provided execution result; it does not independently attest to a CI run or an exact remote-head execution.

## Local toolchain

- Rust project toolchain invoked through Cargo.
- Test runner: `cargo test`.
- Scope: `bmcp-protocol` and `bmcp-server`.
- No additional dependency was reported as introduced for the idempotency implementation.
- No CI run identifier, CI URL, or independent reviewer identity is recorded here.
