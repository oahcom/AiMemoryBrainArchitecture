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
        - "14-ai-development/work-items/AID-2026-381/manifest.yaml"
        - "14-ai-development/work-items/AID-2026-381/evidence.md"
        - "#1129"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "The change and the two cargo runs are recorded in evidence.md. The implementing session identifier and exact prompt transmission provenance must be verified from the actual implementation session."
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
    canonical_scope: "Implementing session identity, task-input snapshot provenance and AI-visible work evidence for AID-2026-381."
    canonical_scope_id: "ai-development/aid-2026-381-session-provenance"
    canonical_scope_keywords:
      - "AID-2026-381"
      - "session evidence"
      - "executed prompt"
      - "read_memory"
      - "scope projection"
      - "#1129"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Session Evidence — AID-2026-381

## Session identity

```yaml
role: IMPLEMENTER
issue_refs:
  - "#1129"
implementing_ai_session: NOT_RECORDED
executed_prompt_snapshot_file: 14-ai-development/work-items/AID-2026-381/prompt-v1-executed.md
executed_prompt_sha256: 419420e898945d3ac7c0bd34ae1910c65eaf6966236147aa0c53ccc88ca9659b
executed_prompt_bytes: 4500
executed_prompt_provenance: NOT_VERIFIED
session_reference_status: NOT_RECORDED
session_evidence_ref: 14-ai-development/work-items/AID-2026-381/session-evidence.md
```

## Session role / use case

This record documents implementation work for work item `AID-2026-381`, tracking issue `#1129`.

- Class: `SECURITY`
- Risk: `R2`
- Status: `DISPATCHED`
- ID status: `PROVISIONAL`

The implementation objective was to prevent `read_memory` from disclosing stored scope membership outside the caller's supplied scopes.

## Actual AI input

The initial prompt snapshot is:

- File: `14-ai-development/work-items/AID-2026-381/prompt-v1.md`
- Size: 3910 bytes
- SHA-256: `1cc823ce562e2faea557892459899cc10b48cd29fa35c3a5b5ed6f9b29a9f235`
- Git blob: `1e15ccee6d977e3ad9e31e29d3107820de47a3b4`

The implementing session identifier and exact prompt transmission provenance have not been recorded or verified.

## Executed prompt snapshot

- File: `14-ai-development/work-items/AID-2026-381/prompt-v1-executed.md`
- Size: 4500 bytes
- SHA-256: `419420e898945d3ac7c0bd34ae1910c65eaf6966236147aa0c53ccc88ca9659b`
- Git blob: `bd28026170cbb2d65f3bb5176a01042d067a88e0`
- Provenance: `NOT_VERIFIED`

## AI-visible output

The change consists of two production-line changes in `crates/memory-storage-sqlite/src/lib.rs`, within `read_memory`:

1. Make the decoded `Memory` mutable.
2. Immediately after the existing identity check, retain only `scope_refs` contained in the caller's scopes and validate the projected memory, mapping validation failures to `StorageError::InvalidSchema`.

One regression test was added:

`read_memory_reduces_scope_refs_to_the_callers_scopes`

The test covers exact projections for single-scope and two-scope reads, and verifies that a larger hidden scope set produces the same caller-visible projection.

## Tool and repository actions

Repository: `oahcom/AiMemoryBrainArchitecture`

- Task-start base: `29dfd1b5f4c4215cabd4df07a2e7998ae9f933d3`
- Branch: `fix/1129-scope-projection`
- Worktree: `D:\code\wt-1129`

Two commits:

- `fix(security): project Memory scope_refs to the caller's scopes on read_memory`
- `docs(aid-2026-381): register the read_memory scope projection with evidence`

The PR has not yet been opened.

## Verification and provenance

### Red-before

With the regression test present and the production change reverted:

```text
test tests::read_memory_reduces_scope_refs_to_the_callers_scopes ... FAILED
assertion `left == right` failed
left: [ScopeRef { scope_id: OpaqueId("s1"), ... }, ScopeRef { scope_id: OpaqueId("s2"), ... }]
right: [ScopeRef { scope_id: OpaqueId("s1"), ... }]
```

### Green-after

Command:

```bash
cargo test -p memory-storage-sqlite -p memory-store
```

Results:

| Test group | Passed | Failed |
|---|---:|---:|
| 1 | 61 | 0 |
| 2 | 15 | 0 |
| 3 | 6 | 0 |
| 4 | 3 | 0 |
| 5 | 2 | 0 |
| 6 | 2 | 0 |

All reported test groups passed.

CI was not run. No review has occurred. No Owner acceptance has been recorded. No merge has occurred.

The implementing AI session identifier remains `NOT_RECORDED`, and exact prompt transmission provenance remains `NOT_VERIFIED`.

## Evidence references

1. `14-ai-development/work-items/AID-2026-381/manifest.yaml`
2. `14-ai-development/work-items/AID-2026-381/evidence.md`
3. `14-ai-development/work-items/AID-2026-381/prompt-v1.md`
4. `14-ai-development/work-items/AID-2026-381/prompt-v1-executed.md`
5. `crates/memory-storage-sqlite/src/lib.rs`
6. Tracking issue `#1129`

This record does not claim that any other read path is fixed, that `read_current` or `read_version` disclose scope membership, or that the change is authorised.
