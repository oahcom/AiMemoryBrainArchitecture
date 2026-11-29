---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-382/manifest.yaml"
        - "#1128"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "The repository change and supplied checker measurements are recorded in the evidence artifact. The implementing session identifier and exact prompt transmission provenance must be verified from the actual implementation session."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Red-before and green-after execution evidence for AID-2026-382."
    canonical_scope_id: "ai-development/aid-2026-382-evidence"
    canonical_scope_keywords:
      - "AID-2026-382"
      - "session evidence"
      - "executed prompt"
      - "read_version_row"
      - "aggregate metadata"
      - "#1128"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Execution evidence — AID-2026-382

## 1. Work-item identification

| Field | Value |
|---|---|
| Work item | AID-2026-382 |
| Title | Hide a MemoryVersion whose Claims are not all visible to the caller |
| Class | SECURITY |
| Risk | R2 |
| Tracking issue | #1128 |
| Repository | oahcom/AiMemoryBrainArchitecture |
| Base branch | main |
| Base commit | `a30cd767b5a9df0f367cab5706096cba775445ad` |
| Branch | `fix/1128-aggregate-scope-leak` |
| Worktree | `D:\code\wt-1128` |
| Date | 2026-11-29 |
| Attribution | user-authorized operator (delegated by account owner) |

## 2. Change description

File: `crates/memory-storage-sqlite/src/lib.rs`

Function: `read_version_row`.

Before the change, the function filtered `version.claims` using `retain(...)` and returned the same `MemoryVersion`. Its aggregate metadata remained unchanged and continued to describe the complete version, including Claims hidden from the caller:

- `entity_refs`
- `relation_refs`
- `source_refs`
- `provenance_refs`
- `content_digest`

This produced a partial Claim projection accompanied by aggregate metadata for the complete version.

After the change, `read_version_row` checks whether any Claim is outside the caller's scopes. If at least one Claim is outside those scopes, it returns `Ok(None)`.

The complete MemoryVersion is therefore invisible under its canonical identity rather than being returned as a partial projection.

The behavior applies to `read_current` and `read_version` insofar as they route through `read_version_row`.

## 3. Red-before evidence

The new regression test was present before the production change.

Test:

`sqlite_hides_mixed_scope_version_and_aggregate_metadata`

Exact failure:

    thread 'tests::sqlite_hides_mixed_scope_version_and_aggregate_metadata' (41492) panicked at crates/memory-storage-sqlite/src/lib.rs:2541:9:
    assertion failed: store.read_current(&id("m1"),
    test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 60 filtered out; finished in 0.01s

This established that the regression test detected the pre-fix behavior.

## 4. Green-after evidence

After the production change, the following command was executed:

`cargo test -p memory-storage-sqlite`

Exact result:

    test result: ok. 61 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.50s

The workspace test command was also executed with this change applied:

`cargo test --workspace`

Result: no failing test reported.

No CI result is asserted by this evidence.

## 5. Regression coverage

### 5.1 Nested Claims

Test: `sqlite_filters_nested_claims_by_the_callers_scope`

Assertions:

- A partial-scope reader receives `None` for the current read.
- A partial-scope reader receives `None` for the historical read.
- A reader holding both required scopes continues to succeed.

### 5.2 Multiscope Claim

Test: `sqlite_hides_entire_multiscope_claim_from_partial_scope_reader`

Assertion:

- A reader holding only one of a Claim's two scopes receives `None`.

### 5.3 Mixed-scope version and aggregate metadata

Test: `sqlite_hides_mixed_scope_version_and_aggregate_metadata`

The test constructs a version containing one Claim per scope, with all four aggregate reference collections non-empty and a non-empty content digest.

Assertions:

- A full-scope reader receives all aggregate reference collections.
- A full-scope reader receives the non-empty content digest.
- A partial-scope reader receives `None` from `read_current`.
- A partial-scope reader receives `None` from `read_version`.
- `read_memory` still returns the memory.
- `list_changes` still returns the change record identity.
- Resolving that change record identity through `read_version` remains invisible.

## 6. Explicit change boundary and non-claims

The production change is confined to `read_version_row` and the version-reading behavior routed through it.

The following are unchanged:

- `read_memory`
- `list_changes`
- The event store

This change does not introduce an authorization decision. A caller who can name a scope can still read within that scope.

The evidence does not claim:

- Independent review.
- Owner acceptance.
- CI success.
- PR creation or merge.
- A merge commit.
- Changes to paths outside the stated `read_version_row` behavior and its callers `read_current` and `read_version`.

## 7. Prompt artifacts

| Artifact | Bytes | SHA-256 | Git blob |
|---|---:|---|---|
| `prompt-v1.md` | 3426 | `a4d888db2e47c7ac539c18b476ae27b69fc74a4912004a07ba084d44dfd6b771` | `f5807644dce2f922f5548ce279f73359fa2dabed` |
| `prompt-v1-executed.md` | 4254 | `0bcebaca069bebcfd417c5a919e6301a8c77876d413830501fc468b8b44e0e86` | `eafb4e2641a4772fb2755d42f057614434967162` |

The implementing AI session identifier is `NOT_RECORDED`.

Executed prompt provenance is `NOT_VERIFIED`.

Session reference status is `NOT_RECORDED`.

## 8. Changed files

- `crates/memory-storage-sqlite/src/lib.rs`
- `14-ai-development/work-items/AID-2026-382/manifest.yaml`
- `14-ai-development/work-items/AID-2026-382/evidence.md`
- `14-ai-development/work-items/AID-2026-382/session-evidence.md`
- `14-ai-development/work-items/AID-2026-382/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-382/prompt-v1-executed.md`
- `14-ai-development/work-items/INDEX.md`
---
