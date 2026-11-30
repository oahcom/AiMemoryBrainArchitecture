---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-517/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring record; implementation, local tests, exact-Head CI, independent review and Owner acceptance are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-517"
      - "Issue #1849"
      - "BMCP Engineering Memory protocol"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
# AID-2026-517 — BMCP Engineering Memory protocol for MA-driven AIMB

## Objective

Establish bmcp-protocol as the first independently verifiable AIMB crate for the migration of MA-driven self-convergent development.

Implement a pure-data Engineering Memory contract compatible with the minimum field set of the MA MemoryEntry model.

The protocol must provide:
- A serializable EngineeringMemory structure.
- Strict JSON parsing.
- Rejection of duplicate keys, unknown fields, missing required fields and incorrect types.
- Validation of required identifiers and memory content.
- Stable SHA-256 content digests.
- A public parsing and digest API usable by MA.

## Repository baseline

Repository: oahcom/AiMemoryBrainArchitecture.

Measurement-time origin/main:
6433301a688c3e28a973669d183f9ea929360190

The repository is highly concurrent. The integrating operator must rebase onto the current origin/main before merge.

The selected crate is crates/bmcp-protocol.

It has no internal crate dependencies, depends only on serde, serde_json and sha2, and has an existing independently runnable test suite.

memory-domain is not selected because it has 13 internal dependents, 6302 LOC and workspace doctest coupling.

## Implementation scope

Allowed files:

- crates/bmcp-protocol/src/engineering_memory.rs
- crates/bmcp-protocol/src/lib.rs (append only)
- crates/bmcp-protocol/tests/engineering_memory.rs

No other Rust files may be changed.

The implementation must preserve the existing BMCP DispatchMessage protocol.

## Non-goals

- No new Cargo dependencies.
- No new schema files.
- No new message_type constants.
- No DispatchMessage variants.
- No protocol-index.md changes.
- No changes to conformance tests.
- No changes to CI or governance scripts.
- No SQLite, network, async runtime or filesystem integration.
- No changes to memory-domain or bmcp-server.

## MA compatibility contract

The data fields correspond to MA MemoryEntry:

id, session_id, work_item_id, content, embedding, metadata, created_at, access_count and last_accessed.

The work_item_id field retains MA's legacy missing-field compatibility behavior.

The protocol layer does not introduce UUID, chrono, sqlx, tokio or other MA dependencies.

## Acceptance criteria

AC1: Valid MA-compatible memory records parse and serialize.

AC2: Duplicate keys at root and nested JSON levels, unknown fields, missing required fields and type errors are rejected.

AC3: Invalid identifiers, empty content, invalid embedding and negative access counts are rejected.

AC4: Identical records produce identical SHA-256 digests, while changed content or metadata produces different digests.

AC5: Existing BMCP protocol conformance and workspace tests remain green.

## Verification

The implementing operator must run the exact commands in the work-item verification plan.

No check is considered PASS until it has run successfully on the exact PR Head SHA.

Repository integration, independent review and Owner acceptance are separate states.

## Authority boundary

The implementing AI authors the protocol contract and tests.

The coordinating operator mechanically applies the supplied content, runs gates, opens the PR and monitors CI.

An independent review session must inspect the exact Head.

The accountable Owner and acceptance authority remain responsible for domain acceptance.

This prompt does not claim that the work is merged, independently reviewed, accepted or production-ready.
