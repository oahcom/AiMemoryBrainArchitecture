---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Local test, format and clippy outputs are recorded verbatim. Exact-Head CI, independent review and Owner acceptance are not established by this record."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-603 Session Evidence

## Session role / use case

IMPLEMENTER — close the memory-compiler evidence and recovery divergences a
specification readback found in `crates/memory-compiler/src/evidence.rs` and
`crates/memory-compiler/src/lib.rs`, inside the M03-C ownership boundary.

Repository: `oahcom/AiMemoryBrainArchitecture`
Base branch: `main`
Base commit: `017cc3a90c3139d7347fcb5eb06af7aa3924e57b`
Related tracking issue: NONE.

## Actual AI input

- `conv_id`: `6b0eaf18-0828-83ec-9345-279f2e251204`
- Account: `acct1`
- Channel: direct session connection, PoW channel

implementing_ai_session: 6b0eaf18-0828-83ec-9345-279f2e251204

The implementing_ai_session value is the platform conversation ID. Its
platform-side provenance is not independently verified.

The adjudication prompt is `M03-C-prompt-1.md` (19364 bytes, SHA-256
`de60fc9e0cdef4d9e7e0a2ab9f24067b758962db68c0e64d4c6d8f18e1f1df1f`), held in
the operating session's round directory rather than in this repository, so its
provenance is NOT_VERIFIED. The reply that carries the ruling is
`reply-6b0eaf18-192907.md` (SHA-256
`9ee7ce3def3b7b4202f09437fc54b88009c6269a4051ad0349eed33a3344d9c4`), also
outside the repository.

## AI-visible output

The session produced the scope ruling (D1, D2 and D5 implemented; D3, D4 and D6
recorded only), the replacement bodies for `mark_forgotten`,
`AttachmentDeferReason`, `attachment_decision`, `resume`, and the tests.

## Implementation summary

- `src/evidence.rs`: an already-registered entry can receive a forget fence.
  The transition is monotonic and leaves identity, role, scope and provenance
  untouched; a forgotten entry cannot be re-registered back to `Available`.
  `AttachmentDecision::Defer` carries `AttachmentDeferReason` instead of a
  free-text `String`.
- `src/lib.rs`: `MemoryCompiler::resume` no longer runs the staging or
  publication stages and no longer reports `Published`; it returns
  `CompilerError::PublicationReceiptUnavailable` until recovery can resolve the
  original `PublicationOperationId` and verify its durable `PublicationReceipt`.

## Verification performed

```
cargo test -p memory-compiler
  120 + 5 + 1 + 27 + 4 = 157 passed; 0 failed
cargo fmt --all -- --check                                              exit 0
cargo clippy -p memory-compiler --all-targets --all-features -- -D warnings   exit 0
git diff --check                                                        exit 0
```

`cargo test -p memory-compiler --no-default-features` fails in
`crates/memory-compiler/tests/authorization_authority.rs`, which imports the
`sqlite`-gated `admission` module unconditionally. That file is byte-identical
to `origin/main`, so the failure predates this change; the library itself
compiles without the default feature (`cargo check -p memory-compiler
--no-default-features`, exit 0).

## Explicit non-claims

This record does not claim exact-Head CI success, independent review, Owner
acceptance, or any specification change. D3 (caller-supplied admission booleans
in recovery), D4 (`AcceptedEvent` public field surface) and D6 (scope-aware
attachment authorisation) remain open divergences.
