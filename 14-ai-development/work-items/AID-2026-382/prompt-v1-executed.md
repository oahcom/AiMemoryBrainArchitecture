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
        - "14-ai-development/work-items/AID-2026-382/evidence.md"
        - "#1128"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "The digest and byte count are recorded in the manifest. Executed prompt provenance is NOT_VERIFIED."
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
    canonical_scope: "Executed prompt snapshot for AID-2026-382."
    canonical_scope_id: "ai-development/aid-2026-382-executed-prompt"
    canonical_scope_keywords:
      - "AID-2026-382"
      - "executed prompt"
      - "provenance"
      - "NOT_VERIFIED"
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

# Author the minimal fix for #1128 (aggregate MemoryVersion references leak past the claim filter)

You are writing the patch. I will apply it verbatim. Output: one unified diff for `crates/memory-storage-sqlite/src/lib.rs`, plus a short justification and a list of non-fixes. No other commentary.

## The defect (issue #1128, open)

`SqliteMemoryStorage::read_version_row` authorizes the call against the stored version's scope set, then filters `version.claims` to the caller's scopes, then returns the same `MemoryVersion` unchanged. The unfiltered aggregate fields — `entity_refs`, `relation_refs`, `source_refs`, `provenance_refs` — and `content_digest` are derived from the whole version, including the Claims that were just hidden. A caller authorized for one scope therefore receives metadata derived from Claims it may not see, and a digest over content it cannot reconstruct.

Current code, immediately before `Ok(Some(version))`:

```rust
                // A Claim is an indivisible disclosure unit: if any of its ScopeRefs
                // is outside the caller-visible set, hide the entire Claim rather
                // than returning a partial or existence-revealing projection.
                version
                    .claims
                    .retain(|claim| scope_set_contains_all(scope, &claim.scope_refs));

                Ok(Some(version))
```

## What the patch must do

1. Decide, before filtering, whether filtering would remove any claim.
2. If it would, do not return the version under its canonical identity at all. Choose exactly one of `Ok(None)` or a `StorageError` variant that already exists in the enum, and state in one sentence why that choice cannot be turned into an existence oracle. Do not invent a new error variant unless no existing variant fits.
3. If no claim is removed, return the version exactly as today.
4. Do not change `read_current`, `read_version`, `read_memory`, `list_changes` or any public signature.
5. Keep the existing comment's reasoning where it still applies; do not leave a comment that describes behaviour the code no longer has.

## The test that must change

`sqlite_filters_nested_claims_by_the_callers_scope` currently asserts that a reader holding only `s1` receives the version with `claims.is_empty()`. That expectation is the defect. Update it to assert the new behaviour for the partial reader, and keep the assertions for the reader holding the full scope and for the historical read. Add one assertion that the partial reader cannot obtain the version by asking for the historical revision either.

Also add one test that would pass under either old or new behaviour only by accident, to prove the aggregate is not leaked: a version with two claims (one per scope), `entity_refs`/`relation_refs`/`source_refs`/`provenance_refs` non-empty and a `content_digest` value; assert the `s1`-only reader receives neither the version nor any of those values through any read path it can call.

## Constraints

- `cargo test -p memory-storage-sqlite` must stay green apart from the tests you change.
- No new dependency. No schema change. No migration.
- The repository forbids inventing identifiers: do not reference a work-item id in the diff.

## Output format

```
### diff
<unified diff>

### why this shape
<at most four sentences>

### tests changed
<bulleted list, one line each>

### what this does not fix
<at most three sentences>
```

---

## Follow-up

﻿One more existing test now fails under the new rule: `sqlite_hides_entire_multiscope_claim_from_partial_scope_reader`. It builds a version whose single Claim carries both scopes, then asserts:

```rust
        let partial_reader = store
            .read_current(&id("m1"), std::slice::from_ref(&first_scope))
            .unwrap()
            .unwrap();
        assert!(
            partial_reader.claims.is_empty(),
            "partial scope access must not disclose a partial Claim"
        );
```

Under the new rule that reader must receive `None`. Give me only the replacement for that block (the `let partial_reader = ...` statement and its `assert!`), matching the surrounding style, with a message that states what the reader must not obtain. Output only the Rust code, no fence, no commentary.
