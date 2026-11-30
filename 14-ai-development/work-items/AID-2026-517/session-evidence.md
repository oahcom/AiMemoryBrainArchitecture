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
        - "14-ai-development/work-items/AID-2026-517/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring record; repository application, compilation, local gates, exact-Head CI, independent review and Owner acceptance are not verified."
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
# Session role / use case

This session authored the proposed bmcp-protocol Engineering Memory contract and its integration tests for the MA-driven AIMB self-convergent development workflow.

implementing_ai_session: 6b0da75c-1cbc-83ec-ae8e-28a52837986b

## Actual AI input

The user assigned this session the role of sole Rust/protocol governance architect for the first AIMB crate migration.

The supplied repository measurements identified:

- bmcp-protocol: 3 files, 3204 LOC, zero internal dependencies, one direct dependent.
- memory-domain: 9 files, 6302 LOC, 13 internal dependents and workspace doctest coupling.
- bmcp-protocol existing dependencies: serde, serde_json and sha2.
- Existing crate baseline: 86 unit tests and 4 integration tests passed.
- Existing protocol index and conformance gates must remain unchanged.
- The MA source model is `src/adapter/models.rs::MemoryEntry`, with fields `id`, `session_id`, `work_item_id`, `content`, `embedding`, `metadata`, `created_at`, `access_count` and `last_accessed`.
- MA permits a missing `work_item_id` to default to None.
- New AIMB code must remain a pure data contract and must not add MA runtime dependencies.

The user prohibited new schemas, new message types, changes to the protocol index, changes to conformance tests, CI scripts, branch protection, and unrelated crates.

The requested deliverables were a unique crate-selection decision, complete Rust implementation and tests, AID manifest, prompt snapshot, session evidence, INDEX row, PR description, Issue description and ordered Windows PowerShell verification plan.

A second exchange supplied the compiler diagnostic for the first draft (missing `E: serde::de::Error` bounds on the `Visitor` implementations) and the corrected complete module.

## AI-visible output

The session selected bmcp-protocol and rejected memory-domain based on measured coupling, independent testability and failure radius.

It authored:

- `crates/bmcp-protocol/src/engineering_memory.rs`
- An EOF-only module declaration in `crates/bmcp-protocol/src/lib.rs`
- `crates/bmcp-protocol/tests/engineering_memory.rs`
- The AID-2026-517 prompt snapshot
- The AID-2026-517 manifest
- This session-evidence record
- One proposed work-item INDEX row
- A proposed PR body
- A proposed tracking Issue title and body

The implementation defines the MA-compatible EngineeringMemory data structure, recursive duplicate-key detection, strict parsing, field validation and SHA-256 digest functions.

The implementation was mechanically applied by the coordinating operator, formatted with the repository's rustfmt and executed locally at crate scope. The following remain unverified:

- Exact-Head CI results on the platform runner.
- Workspace doctests and workspace clippy executed locally (the local Windows host lacks the C toolchain required by `libsqlite3-sys`), so those verdicts exist only as CI evidence.
- Manifest schema, prompt commit trace, blob pins, registry, hygiene and document-management verdicts.
- Work-item claim ref and ledger projection readback.
- Session Evidence PR/Issue declarations.
- Independent review and Owner acceptance.

This evidence records authoring output, not proof of repository integration, independent review, domain acceptance, production readiness or deployment.
