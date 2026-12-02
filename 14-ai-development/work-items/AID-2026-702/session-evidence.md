---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

Work Item: AID-2026-702
Pull Request: #1960
Branch: feat/agent-integration-session-h-negotiation
Base branch: main
Base commit: 017cc3a90c3139d7347fcb5eb06af7aa3924e57b
Head commit at PR evidence capture: 9b85eddb3aa47969d44e7114f831c49c4ed4da58
Tracking issue: #1871

implementing_ai_session: 6b0c0b88-0d08-83ec-9b09-1b51f72da46d

## Actual AI input

The implementation request was to add the missing Session H negotiation reference model within `crates/agent-integration/` and its specification partition `07-agent-integration/`, without changing other crates or introducing external dependencies.

The requested model was deterministic and std-only. Its required surface included adapter capability-tier and operation declarations, schema version agreement, caller-supplied message IDs with validation, acknowledgement states, a Proposed-to-Accepted/Rejected conformance handshake, structured rejection reasons, evidence-backed degradation, and authorization failure whenever the effective tier was insufficient.

The request also required explicit tests for the accepted and rejected handshake paths, invalid message IDs, claimed-tier/evidence mismatch, every insufficient-tier operation, and repeated delivery using the same message ID.

The executed prompt snapshot is recorded at:

`14-ai-development/work-items/AID-2026-702/prompt-v1.md`

Operator-supplied prompt snapshot facts:

- Original prompt file: `D:\code\wb-migration\p-m11-a.md`
- Snapshot byte count: `6448`
- Snapshot SHA-256: `c7ce4a765984209d4e6621e6cad40ffbcc2eefb26de72582523de171cd80c9d2`
- `executed_prompt_provenance`: `NOT_VERIFIED`

The original source is a session-provided input reference. Its provenance is not independently verified by this record.

## AI-visible output

The implementation output for PR #1960 consists of:

- `crates/agent-integration/src/negotiation.rs`: deterministic in-process negotiation declarations, schema version checking, visible-ASCII message ID validation, acknowledgement validation, conformance state transitions, structured rejection, evidence-backed tier degradation, authorization enforcement, and duplicate message-ID rejection.
- `crates/agent-integration/src/lib.rs`: public module wiring, crate documentation updated to describe the reference-model boundary, and negotiation-specific `AdapterError` variants appended without changing existing variants.
- `crates/agent-integration/tests/negotiation.rs`: 16 integration tests covering the requested negotiation and authorization paths.

The model does not implement BMCP wire encoding, authentication, network transport, remote identity binding, or production Adapter registration.

## Local validation

The following results were supplied by the operator as actual local command output. They are recorded as operator-reported results, not as independently reproduced verification.

Environment:

`CARGO_TARGET_DIR=D:\code\_targets\aimb`

Commands and reported results:

- `cargo test -p agent-integration`
  - 36 + 2 + 19 + 6 + 16 tests passed
  - 79 total
  - 0 failed
- `cargo clippy -p agent-integration --all-targets -- -D warnings`
  - exit code 0
- `cargo fmt -p agent-integration -- --check`
  - exit code 0

The 63 pre-existing tests were not modified. The 16 new tests are in `crates/agent-integration/tests/negotiation.rs`.

## Pull request and review state

PR #1960:

- Title: `feat(agent-integration): add the Session H negotiation reference model`
- Head: `9b85eddb3aa47969d44e7114f831c49c4ed4da58`
- State: OPEN
- Mergeability: MERGEABLE
- Merge state: BLOCKED
- Operator-reported checks: 8 pass, 23 pending, 1 fail
- Sole reported failing check: Session Evidence

No independent exact-head review is asserted by this record.

No Owner acceptance is asserted by this record.

## Rework: replay identity (2026-12-02)

The first implementation treated a repeated `message_id` as a hard error
(`DuplicateNegotiationMessageId`). That conflicts with two statements already on
`main`:

- `07-agent-integration/agent-integration-architecture-completion.md:143` — a
  retryable mutation reuses the same owner-defined operation/idempotency
  identity and reconciles before creating another logical operation.
- `07-agent-integration/agent-integration-architecture-completion.md:272` —
  replay/idempotency uses only owner-defined operation identity; MCP request IDs
  and trace IDs are not idempotency keys.

The H idempotency contract (`crates/bmcp-protocol/src/idempotency.rs`, PR #2064
branch) names a five-dimensional `IdempotencyNamespace` and a `Duplicate`
receipt disposition, not a protocol error.

Reworked in branch `feat/agent-integration-h-replay-alignment` (head
`6bc3d14fbaa27ca5a6679b4734379c0b4dbc4c83`), which is a rework of the same work
item, not a new scope:

- `NegotiationRequest` carries an `IdempotencyNamespace`
  (`authority_ref`, `tenant_or_scope_ref`, `operation_kind`, `key_profile`,
  `idempotency_key`), each dimension validated non-empty and length-bounded.
- `message_id` is narrowed to a correlation id. It no longer establishes
  idempotency identity.
- `submit` returns `SubmitOutcome { message_id, replayed }` and reconciles:
  same message id plus the same declaration is a replay; a different message id
  under the same namespace resolves to the first session, also a replay.
- `AdapterError::DuplicateNegotiationMessageId` is retained and narrowed to the
  one case that is still an error: the same message id bound to a different
  declaration.

Local validation on that head, `CARGO_TARGET_DIR=D:\code\_targets\aimb`:

- `cargo test -p agent-integration` — 36 + 2 + 19 + 6 + 24 tests passed, 87
  total, 0 failed
- `cargo clippy -p agent-integration --all-targets -- -D warnings` — exit 0
- `cargo fmt -p agent-integration -- --check` — exit 0

Tests in `crates/agent-integration/tests/negotiation.rs` grew from 16 to 24; the
added cases cover same-id/same-declaration replay, same-id/different-declaration
rejection, different-id/same-namespace replay, empty namespace dimension, and
over-length namespace dimension. The 63 pre-existing crate tests are unchanged.

No PR is opened for this branch: the repository has 84 open pull requests and the
Actions quota is exhausted, so every new pull request would report red for
reasons unrelated to this change.
