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
        - "14-ai-development/work-items/AID-2026-402/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-28"
      last_verification_note: "This record transcribes supplied local measurements and mutation results. It does not claim an independent rerun, CI execution, review or acceptance."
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
    canonical_scope: "Implementation measurements and verification evidence for AID-2026-402 memory-context ChangeSet repairs."
    canonical_scope_id: "ai-development/aid-2026-402-changeset-evidence"
    canonical_scope_keywords:
      - "AID-2026-402"
      - "memory-context"
      - "ChangeSet"
      - "ReplaceEntry"
      - "duplicate membership"
      - "evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Evidence — AID-2026-402

## 1. Evidence boundary

This document records the supplied implementation facts, local test results, mutation negative controls and remaining governance boundaries for AID-2026-402.

Repository:

`oahcom/AiMemoryBrainArchitecture`

Working tree:

`D:\code\wt-changeset`

Branch:

`feat/aid-changeset-holes`

Task-start base:

`a4550edc7b847318797de8e1caba221b8da1660f`

The branch is uncommitted and is intended to be rebased onto the declared base.

All implementation and test results in this record are supplied local operator measurements. They are not claims of an independent rerun by this authoring session.

## 2. Implementation diff

The supplied command was:

```bash
git diff --stat
```

The result was:

```text
crates/memory-context/src/lib.rs | 114 +++++++++++++++++++++++++++++++++++++++
1 file changed, 114 insertions(+)
```

The implementation change is restricted to:

`crates/memory-context/src/lib.rs`

The supplied diff contains two implementation repairs and four new regression tests.

No implementation source SHA-256 was supplied.

No commit SHA was supplied.

## 3. H1 — Immutable ReplaceEntry binding

The affected location is the `ReplaceEntry` branch in `apply_operations`, measured at lines 2255-2259.

The supplied implementation guard is:

```rust
                if entries[index].memory_id != entry.memory_id
                    || entries[index].memory_version_id != entry.memory_version_id
                {
                    return Err(ContextError::ImmutableMemoryVersion);
                }
```

This enforces two immutable identity constraints:

1. The replacement must preserve `memory_id`.
2. The replacement must preserve `memory_version_id`.

If either differs from the existing entry, the operation returns:

`ContextError::ImmutableMemoryVersion`

The guard does not prohibit valid mutable content changes when both immutable bindings are retained.

The four-test regression suite includes separate negative cases for the two immutable bindings and a positive case for content-only replacement.

## 4. H2 — Duplicate membership validation

The affected function is:

`validate_unique_entries`

The supplied implementation is:

```rust
fn validate_unique_entries(entries: &[ContextEntryVersion]) -> Result<(), ContextError> {
    let mut ids = HashSet::new();
    let mut memberships = HashSet::new();
    for entry in entries {
        if !ids.insert(entry.entry_id.clone()) {
            return Err(ContextError::DuplicateEntryId);
        }
        let membership = (
            entry.memory_id.clone(),
            entry.memory_version_id.clone(),
        );
        if !memberships.insert(membership) {
            return Err(ContextError::DuplicateMembership);
        }
    }
    Ok(())
}
```

The function enforces two separate uniqueness invariants:

- No repeated `entry_id`.
- No repeated `(memory_id, memory_version_id)` membership.

The first returns:

`ContextError::DuplicateEntryId`

The second returns:

`ContextError::DuplicateMembership`

A successful entry-ID uniqueness check does not bypass the separate membership check.

## 5. New regression tests

The four retained tests are:

| Test | Coverage |
|---|---|
| `replace_entry_rejects_memory_id_change` | Reject a changed memory_id |
| `replace_entry_rejects_memory_version_id_change` | Reject a changed memory_version_id |
| `replace_entry_preserves_memory_binding_while_updating_content` | Permit content update with unchanged immutable bindings |
| `commit_rejects_duplicate_memory_version_membership` | Reject duplicate membership during commit |

The test bodies were inserted unchanged from the previously supplied definitions.

The fifth proposed test:

`commit_rejects_replace_entry_creating_duplicate_membership`

was removed under:

`DECISION: A`

The exact removal rationale is:

`第五项 commit_rejects_replace_entry_creating_duplicate_membership 已按你的 DECISION: A 删除。`

It is intentionally excluded from the final regression suite.

## 6. Unit-test evidence

The supplied command was:

```bash
cargo test -p memory-context --lib
```

Reported result:

```text
89 passed
0 failed
```

The local machine has no C compiler. The `libsqlite3-sys` dependency could not build under the ordinary local environment.

To execute the library tests, four unreferenced dev-dependencies were temporarily commented out.

After the test execution, those four dev-dependency entries were restored.

The resulting working-tree status contained only:

```text
M crates/memory-context/src/lib.rs
```

This means the temporary test-environment adjustment was not retained as a repository change.

The reported 89-test result is an operator-supplied local measurement. It is not a GitHub Actions result or an independent rerun.

No claim is made that the full ordinary dependency build succeeded.

## 7. Mutation negative-control evidence

Two targeted mutation experiments were supplied.

### 7.1 H1 — Immutable binding guard

The three-line H1 guard was removed.

The following tests failed:

- `replace_entry_rejects_memory_id_change`
- `replace_entry_rejects_memory_version_id_change`

The remaining tests passed.

This demonstrates that the tests detect removal of each immutable identity constraint.

### 7.2 H2 — Duplicate membership rejection

The following rejection:

```rust
if !memberships.insert(membership) {
    return Err(ContextError::DuplicateMembership);
}
```

was replaced with:

```rust
let _ = memberships.insert(membership);
```

The test:

`commit_rejects_duplicate_memory_version_membership`

failed.

This demonstrates that the test detects removal of the duplicate-membership enforcement.

### 7.3 Mutation procedure and limits

Both experiments followed this procedure:

1. Remove or weaken the implementation predicate.
2. Execute the tests.
3. Observe the corresponding failure.
4. Restore the implementation.

These are two demonstrated negative controls.

They are not exhaustive mutation testing and do not establish mutation coverage for every condition in the crate.

## 8. Existing regression evidence

The following existing tests remained green:

- `rollback_replaces_changed_entry_with_target_revision`
- `duplicate_memory_version_membership_is_rejected`
- Both existing superseded snapshot tests.

The supplied aggregate result remained:

```text
89 passed
0 failed
```

No regression was reported in these existing cases.

## 9. Work-item identity and implementation state

| Field | Value |
|---|---|
| Work Item | AID-2026-402 |
| Title | Fix memory-context ChangeSet immutable binding and duplicate membership validation |
| Class | MEMORY-CONTEXT/DATA-INTEGRITY |
| Risk | R2 |
| Status | IMPLEMENTED |
| ID status | PROVISIONAL |
| Repository | oahcom/AiMemoryBrainArchitecture |
| Working tree | `D:\code\wt-changeset` |
| Branch | `feat/aid-changeset-holes` |
| Base branch | main |
| Task-start base | `a4550edc7b847318797de8e1caba221b8da1660f` |
| Tracking Issue | PENDING |
| Implementation commit | NOT_ASSIGNED |
| Push | NOT_PERFORMED |
| Rebase | PENDING |
| Pull request | PENDING |
| CI | NOT_RUN |
| Independent reviewer | NOT_ASSIGNED |
| Acceptance authority | NOT_ASSIGNED |

The implementation is limited to one source file.

The intended post-rebase change must preserve the same implementation boundary.

No PR or Issue number is asserted.

## 10. Remaining verification and acceptance boundaries

The following repository checks remain required on the final rebased branch:

```bash
python scripts/check_document_management.py --require-changed
python scripts/check_document_management.py --strict
python scripts/check_traceability.py
python scripts/check_line_endings.py
python scripts/check_repository_hygiene.py
git diff --check
```

The final branch must verify:

- H1 is present in the `ReplaceEntry` branch.
- H2 is present in `validate_unique_entries`.
- All four retained tests exist and pass.
- The fifth test remains removed.
- Existing rollback and duplicate-membership tests remain green.
- The final implementation diff is restricted to `crates/memory-context/src/lib.rs`.
- The four temporary dev-dependency modifications have not been retained.
- The five work-item files exist.
- The INDEX row is unique and links to the correct manifest.
- The prompt SHA-256 matches the final prompt file bytes.
- The prompt Git blob SHA matches the actual Git blob.
- The initial-registration trace declaration is accepted by the repository checker.
- The executed prompt snapshot is assembled with the specified source bytes and frontmatter.

No CI result is available.

No independent review is recorded.

No Owner acceptance is recorded.

No production deployment or end-to-end authorization claim is made.

## 11. Final evidence disposition

The supplied evidence supports the following:

- H1 implementation: IMPLEMENTED.
- H2 implementation: IMPLEMENTED.
- New regression tests: 4 retained.
- Removed fifth test: removed under DECISION: A.
- Local library tests: 89 passed, 0 failed.
- H1 mutation negative control: demonstrated.
- H2 mutation negative control: demonstrated.
- Existing rollback regression: green.
- Existing duplicate-membership regression: green.
- Existing superseded snapshot regressions: green.
- Implementation file boundary: one file.
- Commit: NOT_ASSIGNED.
- Rebase: PENDING.
- Push: NOT_PERFORMED.
- PR: PENDING.
- CI: NOT_RUN.
- Independent review: NOT_ASSIGNED.
- Acceptance authority: NOT_ASSIGNED.
- Implementing AI session: NOT_RECORDED.
- Session reference: NOT_RECORDED.

This evidence records the supplied implementation and verification results without extending them into unsupported CI, review, acceptance or production claims.
