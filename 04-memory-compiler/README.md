---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: guide
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "367acd663af41085a5c580105d245deec37c52682cf7c08ca9494547f53a58ca"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "R53 superseded Issue #564 comment 7074302216 for the Memory Compiler reading-guide scope: this root README is Canonical / Informative, while the EN and ZH-CN files are Non-Canonical / Informative mirrors. The historical Issue #564 comment is unchanged. Content acceptance, independent semantic review and CI remain pending."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Canonical
    canonical_scope: "Memory Compiler reading guide: architecture document navigation and source specification index"
    canonical_scope_id: memory-compiler/reading-guide
    canonical_scope_keywords:
      - reading-guide
      - document-navigation
      - source-specification-index
      - bilingual-documentation
      - architecture-reading-order
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/04-memory-compiler/README.md"
    zh-CN: "docs/zh-CN/04-memory-compiler/README.md"
---

# Memory Compiler — Reading Guide

- Document ID: E-READING-GUIDE-001
- Version: 1.2
- Root reading-guide source restored from historical root Blob `6f235483aec156dce744846ddd2595ee96ba621c` (commit `7494d218`) and reconciled with the accepted #429 guide; batch-base EN mirror Blob `5f50d470bf26d46dfffad48ad23059fc7a36c489`; ZH-CN mirror Blob `1ce0146bfd4acfccc7c2747a5b1eaf6440002725`.
- Stage A frozen-snapshot validation base: `c58878fce24528a0842b4f8887c93ddbf465b566`.
- Chinese mirror: [Memory Compiler 阅读指南](../docs/zh-CN/04-memory-compiler/README.md).

## Available bilingual source specifications

1. [Compiler Overview](compiler-overview.md) — pipeline, boundaries, deterministic/model-assisted stages and safety invariants.
2. [Accepted Receipt and Idempotency Contract](../docs/en/04-memory-compiler/accepted-receipt-and-idempotency-contract.md) — durable acceptance, independent receipts, retry/replay and evidence boundaries.
3. [Compiler State and D Producer Admission](../docs/en/04-memory-compiler/compiler-state-and-producer-admission.md) — WorkItem/Attempt/Lease identity, D registration, barrier and terminal disposition.
4. [Compiler Stage Contract](../docs/en/04-memory-compiler/compiler-stage-contract.md) — the five-stage Rust reference pipeline; Provenance is cross-cutting, not a sixth stage.
   - Current-main bilingual source pins: EN Blob `6d733294232a93aa59123009d2a2801d9b83f459`; ZH-CN Blob `ad386cac5636b4ba3eaf8b93ad93afcb444e8b46` (main `d647e7d5eff0049fd6b223908f27d674b6c9f5f1`).

## Remaining core source specifications

The E branch inventory also contains Event Ingestion, Extraction/Normalization, Consolidation/Conflict Resolution, Evidence/Provenance, and Forget Fence/Derived Registration specifications. Their full bilingual companions remain pending and are tracked in [translation status](../docs/governance/translation-status.md).

## Architecture completion contract

The current [Compiler Overview](compiler-overview.md) §§20–28 records the Candidate IR / Canonical Schema boundary, five-stage topology, cross-cutting Provenance, D/I authority split and the #459 execution-lifecycle overlay with its in-memory recovery limits. Option A + I1 is DECIDED; B schema-freeze/consumer acceptance, D transaction/currentness/compatibility, I attestor/retention/Forget mapping and all cross-owner consumer contracts remain OPEN. The Runtime acceptance matrix is a plan only; Rust reference-crate unit tests do not constitute matrix or production integration evidence.

## Authority and status

E owns source ingestion/compilation orchestration, candidate generation, stage lineage, retries/replay and producer-side derivative evidence. D owns canonical identity/version/lifecycle and D-side Forget Fence semantics. I owns authorization/PermissionEpoch, revocation, retention and global Forget policy/completion. D/I authority checks jointly constrain protected publication. Storage/Consistency owns no semantics by default; its accountable implementation owner must be explicitly assigned.

CANDIDATE descriptions are not approved schemas. E emits neutral CandidateProposition/ExtractionIR only; it does not mint ClaimRef/ClaimRevisionRef/FactRef/FactRevisionRef or infer Fact from confidence. D owns canonical identity/revision/currentness/lifecycle and D ForgetFence; I owns authorization/PermissionEpoch, attestor authorization, retention and global Forget policy/completion. Exact B/D/I/H/Storage consumer contracts and transaction/compatibility evidence remain OPEN. No schema, DDL, public API, wire or Runtime freeze is authorized.

**Source/mirror status:** this root reading guide is the sole Canonical document for the `memory-compiler/reading-guide` scope and remains Informative. The EN and ZH-CN files under `docs/en` and `docs/zh-CN` are Non-Canonical language mirrors. R53 superseded the contrary reading-guide classification in Issue #564 comment 7074302216; that historical comment remains unchanged. The normative Compiler Overview and Extraction/Normalization specifications have separate canonical root sources.

## Implementation Mapping

| Reading-guide responsibility | Canonical source | Implementation location | Status |
|---|---|---|---|
| Compiler reading entry | This README | Documentation asset | DOCUMENTED |
| E pipeline specification | `compiler-overview.md` | See 04b mapping | DOCUMENTED |
| Remaining core source specifications | Listed source documents | Individual implementation mapping not established | UNKNOWN |
| Brain semantic inputs | Memory Brain canonical sources | UNKNOWN | UNKNOWN |
| Runtime consumer boundary | Runtime canonical sources | UNKNOWN | UNKNOWN |

This README is a navigation and authority document. It does not independently implement the compiler pipeline.

## Deviation Register

| ID | Difference | Status |
|---|---|---|
| MC-GUIDE-DEV-01 | Reading-guide completeness versus actual implementation coverage | NOT ESTABLISHED |
| MC-GUIDE-DEV-02 | Remaining core source specifications versus executable implementation | NOT ESTABLISHED |

## Unimplemented Items

| ID | Item | Status | Closure condition |
|---|---|---|---|
| MC-GUIDE-OPEN-01 | Remaining source specifications | Refer to Remaining core source specifications | Per-document verification |
| MC-GUIDE-OPEN-02 | Cross-reference completeness | UNKNOWN | All links and authority references verified |
| MC-GUIDE-OPEN-03 | Implementation coverage of indexed specifications | UNKNOWN | 04b and individual source evidence |

## Responsibility and Ownership

| Responsibility | Proposed role Owner | Human assignment |
|---|---|---|
| Compiler reading-guide authority | E — Memory Compiler | NEEDS-HUMAN |
| Brain semantic source coordination | D — Memory Brain | NEEDS-HUMAN |
| Architecture consistency | A — Architecture | NEEDS-HUMAN |
| Domain-contract coordination | B — Domain Model | NEEDS-HUMAN |