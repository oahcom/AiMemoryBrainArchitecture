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
        - "#1129"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "This file records the executed cargo runs. No independent verification is claimed."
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
    canonical_scope: "Red-before and green-after execution evidence for AID-2026-381."
    canonical_scope_id: "ai-development/aid-2026-381-evidence"
    canonical_scope_keywords:
      - "AID-2026-381"
      - "execution evidence"
      - "red-before"
      - "green-after"
      - "cargo tests"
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

---

# Evidence — AID-2026-381

## 1. Evidence boundary

This record captures the defect reproduction, the bounded production change,
and the regression and package-test results supplied from the worktree.

Repository: `oahcom/AiMemoryBrainArchitecture`

Tracking issue: [#1129](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1129)

Worktree: `D:\code\wt-1129`

Branch: `fix/1129-scope-projection`

Task-start base:

`29dfd1b5f4c4215cabd4df07a2e7998ae9f933d3`

`origin/main` subsequently advanced to
`f732d3a4cc91a2c9a1e24c5b104dc34768899af8`. The intervening changes affect
none of this work item's paths.

The evidence supports the specific claim that `read_memory` no longer returns
scope references outside the caller's supplied scopes, as exercised by the
described regression test.

It does not establish independent review, Owner acceptance, CI results,
authorization, merge status, or correctness of other read paths.

## 2. Work item identity

| Field | Value |
|---|---|
| Work item | `AID-2026-381` |
| Title | Project Memory scope_refs to the caller's scopes on read_memory |
| Class / risk | `SECURITY` / `R2` |
| Status | `DISPATCHED` |
| ID status | `PROVISIONAL` |
| Sponsor | `USER-PRINCIPAL-DELEGATED` |
| Accountable owner | `USER-PRINCIPAL-DELEGATED` |
| Acceptance authority | `NOT_ASSIGNED` |
| Attribution | user-authorized operator (delegated by account owner) |
| Date | `2026-11-29` |
| Repository | `oahcom/AiMemoryBrainArchitecture` |
| Base branch | `main` |
| Base commit | `29dfd1b5f4c4215cabd4df07a2e7998ae9f933d3` |
| Tracking issue | `#1129` |
| Branch | `fix/1129-scope-projection` |
| Worktree | `D:\code\wt-1129` |

## 3. The defect as measured

Issue #1129 concerns disclosure of hidden Scope membership through
`Memory.scope_refs`.

The affected implementation is:

`crates/memory-storage-sqlite/src/lib.rs`

Within `impl MemoryStorage for SqliteMemoryStorage`, the affected method is
`fn read_memory`.

The prior probe, documented on issue #1129 and not committed, reported:

```text
PROBE reader holding [s1] sees scope_refs=["s1", "s2"]
```

This demonstrates the defect: a reader holding only `s1` could observe the
stored membership reference `s2`.

## 4. The change

The decoded value changes from immutable to mutable:

```rust
let mut memory: Memory = Self::decode(&memory_json)?;
```

Immediately after the existing identity check:

```rust
if &memory.memory_id != memory_id {
    return Err(StorageError::InvalidSchema);
}
```

the implementation inserts:

```rust
        // Disclose only the scopes the caller actually holds. The intersection is
        // non-empty because `scope_allowed` already succeeded, so the reduced
        // value still satisfies `Memory::validate`.
        memory.scope_refs.retain(|stored| scope.contains(stored));
        memory.validate().map_err(|_| StorageError::InvalidSchema)?;
```

The regression test is named:

`read_memory_reduces_scope_refs_to_the_callers_scopes`

It asserts all of the following:

1. A memory declaring `[s1, s2]`, read with `[s1]`, returns exactly `[s1]`.
2. The same two-scope memory, read with `[s1, s2]`, returns both references.
3. The same two-scope memory, read with `[s2]`, returns exactly `[s2]`.
4. A memory declaring `[s1, s2, s3]`, read with `[s1]`, returns exactly `[s1]`.
5. The last projection equals the projection of the two-scope memory read with `[s1]`, so the number of hidden scope references is not observable through this result.

The change does not modify the public signature, stored rows, or
`scope_allowed` semantics.

## 5. Red-before transcript

The regression test was present while the production change was reverted.

Command:

```text
cargo test -p memory-storage-sqlite read_memory_reduces_scope_refs
```

Result:

```text
test tests::read_memory_reduces_scope_refs_to_the_callers_scopes ... FAILED
thread 'tests::read_memory_reduces_scope_refs_to_the_callers_scopes' panicked at crates\memory-storage-sqlite\src\lib.rs:1372:9:
assertion `left == right` failed
  left: [ScopeRef { scope_id: OpaqueId("s1"), scope_kind: User, namespace_key: "user:s1" }, ScopeRef { scope_id: OpaqueId("s2"), scope_kind: User, namespace_key: "user:s2" }]
 right: [ScopeRef { scope_id: OpaqueId("s1"), scope_kind: User, namespace_key: "user:s1" }]
```

The actual result contained both stored scope references while the expected
result contained only the caller's `s1` reference.

This is the regression test failing against the unfixed behavior.

## 6. Green-after transcript

After the production change was applied, the focused regression test passed.

The package-level verification command was:

```text
cargo test -p memory-storage-sqlite -p memory-store
```

Reported output:

```text
running 61 tests
test result: ok. 61 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.38s
running 15 tests
test result: ok. 15 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
running 6 tests
test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
running 3 tests
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
running 2 tests
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.02s
running 2 tests
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

All six reported test groups passed.

These are worktree test results, not CI results.

## 7. What the change does not cover

The evidence and implementation are bounded to the disclosure of hidden scope
membership through `read_memory`.

In particular, this work item does not establish that:

- `read_current` has been fixed.
- `read_version` has been fixed.
- Any other read path has been fixed.
- `scope_allowed` authorization semantics have changed.
- Stored SQLite rows or their serialization have changed.
- Any other Memory invariant has been addressed.
- Independent review has occurred.
- Owner acceptance has been granted.
- CI has passed.
- A pull request has been merged.

No authorization or acceptance decision is asserted by this evidence record.

## 8. Commands to re-run

Focused regression test:

```bash
cargo test -p memory-storage-sqlite read_memory_reduces_scope_refs
```

Package-level tests:

```bash
cargo test -p memory-storage-sqlite -p memory-store
```

The focused test should fail against the original production behavior with the
regression test retained, and pass with the described projection change.
