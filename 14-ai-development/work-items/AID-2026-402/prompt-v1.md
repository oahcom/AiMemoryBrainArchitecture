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
      last_verification_note: "Authoritative task specification for AID-2026-402. Prompt digest and Git blob digest are operator-calculated from the final file bytes."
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
    canonical_scope: "Authoritative task specification for memory-context ChangeSet immutable binding and duplicate membership repairs."
    canonical_scope_id: "ai-development/aid-2026-402-prompt"
    canonical_scope_keywords:
      - "AID-2026-402"
      - "memory-context"
      - "ChangeSet"
      - "ReplaceEntry"
      - "duplicate membership"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# AID-2026-402 — Memory-context ChangeSet Two-Hole Repair

## 1. Objective

Repair two integrity defects in the memory-context ChangeSet implementation in:

`oahcom/AiMemoryBrainArchitecture`

The implementation target is:

`crates/memory-context/src/lib.rs`

The work is restricted to two implementation defects:

- H1: `ReplaceEntry` must preserve the existing entry's immutable memory binding.
- H2: `validate_unique_entries` must reject duplicate memory-version membership.

The implementation branch is:

`feat/aid-changeset-holes`

The implementation worktree is:

`D:\code\wt-changeset`

The task-start base commit is:

`a4550edc7b847318797de8e1caba221b8da1660f`

The branch is uncommitted and is to be rebased onto that base.

## 2. Fixed implementation facts

The supplied implementation change is:

```text
git diff --stat

crates/memory-context/src/lib.rs | 114 +++++++++++++++++++++++++++++++++++++++
1 file changed, 114 insertions(+)
```

The implementation source has two targeted modifications and four new tests.

No implementation source digest or commit SHA has been supplied. Do not invent either value.

### H1 — ReplaceEntry immutable memory binding

The `ReplaceEntry` branch of `apply_operations`, currently around lines 2255-2259, must contain this exact guard:

```rust
                if entries[index].memory_id != entry.memory_id
                    || entries[index].memory_version_id != entry.memory_version_id
                {
                    return Err(ContextError::ImmutableMemoryVersion);
                }
```

This guard enforces both immutable bindings:

1. `memory_id`
2. `memory_version_id`

A replacement must not change either value.

A replacement that changes only mutable entry content while retaining both immutable bindings must remain valid.

A binding change must return:

`ContextError::ImmutableMemoryVersion`

### H2 — Duplicate membership validation

The `validate_unique_entries` function, currently around lines 2192-2208, must contain this exact implementation:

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

The two uniqueness conditions are independent:

- Entry identity uniqueness: `entry_id`.
- Memory-version membership uniqueness: `(memory_id, memory_version_id)`.

A duplicate membership must return:

`ContextError::DuplicateMembership`

Do not replace either condition with a weaker check.

Do not silently ignore a failed insertion into the membership set.

## 3. Required new regression tests

The four new tests are:

1. `replace_entry_rejects_memory_id_change`
2. `replace_entry_rejects_memory_version_id_change`
3. `replace_entry_preserves_memory_binding_while_updating_content`
4. `commit_rejects_duplicate_memory_version_membership`

The four test bodies were inserted unchanged from their previously supplied definitions.

Their intended coverage is:

| Test | Required behavior |
|---|---|
| `replace_entry_rejects_memory_id_change` | Reject changing memory_id during ReplaceEntry |
| `replace_entry_rejects_memory_version_id_change` | Reject changing memory_version_id during ReplaceEntry |
| `replace_entry_preserves_memory_binding_while_updating_content` | Permit mutable content replacement while preserving both immutable bindings |
| `commit_rejects_duplicate_memory_version_membership` | Reject a commit containing duplicate (memory_id, memory_version_id) membership |

The fifth proposed test:

`commit_rejects_replace_entry_creating_duplicate_membership`

was removed under the explicit decision:

`DECISION: A`

Do not reintroduce it.

The exact removal rationale is recorded as:

`第五项 \`commit_rejects_replace_entry_creating_duplicate_membership\` 已按你的 DECISION: A 删除。`

The four retained tests are the complete new regression-test scope for this work item.

## 4. Verification evidence supplied

The supplied test command was:

```bash
cargo test -p memory-context --lib
```

Reported result:

```text
89 passed
0 failed
```

Important environment limitation:

The local machine has no C compiler. Consequently, `libsqlite3-sys` could not be built in the ordinary test environment.

For the test execution only, four unreferenced dev-dependencies were temporarily commented out.

After testing, those four dev-dependency entries were restored.

The resulting `git status` showed only:

```text
M crates/memory-context/src/lib.rs
```

Do not claim that the normal full dependency build succeeded.

Do not claim that the temporary dev-dependency modification remains in the working tree.

The supplied test result is an operator measurement, not an independently rerun result.

## 5. Mutation negative controls

Two mutation negative controls were executed.

### 5.1 H1 mutation

The three-line immutable-binding guard was removed.

Both tests failed:

- `replace_entry_rejects_memory_id_change`
- `replace_entry_rejects_memory_version_id_change`

The other tests passed.

This demonstrates that both immutable binding predicates are detected by the corresponding tests.

### 5.2 H2 mutation

The duplicate-membership rejection:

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

This demonstrates that the test detects removal of the duplicate-membership rejection.

### 5.3 Mutation evidence boundary

Both experiments followed this sequence:

1. Delete or weaken the targeted implementation predicate.
2. Run the tests.
3. Observe the corresponding failure.
4. Restore the implementation.

These are two demonstrated negative controls.

They are not exhaustive mutation testing.

## 6. Existing regression coverage

The following existing tests remained green:

- `rollback_replaces_changed_entry_with_target_revision`
- `duplicate_memory_version_membership_is_rejected`
- Both existing superseded snapshot tests.

The supplied aggregate result was:

```text
89 passed
0 failed
```

The new tests and the existing regression tests must remain intact.

## 7. Implementation boundary

The only implementation file authorized to change is:

`crates/memory-context/src/lib.rs`

The measured implementation diff is:

```text
1 file changed, 114 insertions(+)
```

The implementation boundary consists of:

- H1 immutable binding validation in `apply_operations`.
- H2 duplicate membership validation in `validate_unique_entries`.
- Four new regression tests.

Do not:

- Modify any other implementation file.
- Change memory-domain contracts.
- Modify persistence schemas.
- Change database migrations.
- Modify memory-runtime.
- Change CI workflows.
- Change checker implementations.
- Change bilingual documentation baselines.
- Reintroduce the fifth removed test.
- Change existing test behavior outside the stated boundary.

## 8. Work-item governance registration

Register this work as:

`AID-2026-402`

Required records:

- `14-ai-development/work-items/AID-2026-402/manifest.yaml`
- `14-ai-development/work-items/AID-2026-402/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-402/prompt-v1-executed.md`
- `14-ai-development/work-items/AID-2026-402/evidence.md`
- `14-ai-development/work-items/AID-2026-402/session-evidence.md`

Add one registration row to:

`14-ai-development/work-items/INDEX.md`

The manifest must use:

- `class: MEMORY-CONTEXT/DATA-INTEGRITY`
- `risk: R2`
- `status: IMPLEMENTED`
- `id_status: PROVISIONAL`
- `acceptance_authority: NOT_ASSIGNED`
- `tracking_issue: PENDING`
- `base_commit_sha: a4550edc7b847318797de8e1caba221b8da1660f`

The manifest must also declare:

```yaml
prompt_commit_trace_initial_registration: true
findings:
  - commit_absent
```

The prompt digest and prompt Git blob digest must be calculated from the final actual prompt file bytes.

Use these placeholders until operator calculation:

- `<PROMPT_SHA256>`
- `<PROMPT_FILE_BLOB_SHA>`

Do not add:

- `prompt_file_commit_sha`
- `implementation_commit`
- `merge_commit`

Do not invent an Issue number, PR number, commit SHA, session ID, reviewer or approval.

## 9. Session evidence

The session record must explicitly declare:

```yaml
implementing_ai_session: NOT_RECORDED
session_reference_status: NOT_RECORDED
```

The executed prompt snapshot file must have Markdown document metadata frontmatter.

Its `canonical_scope_id` must be:

`ai-development/aid-2026-402-prompt-snapshot`

The executed prompt body is based on:

`_scratch/lcs/changeset-fix-r1.md`

The operator instruction for producing the snapshot is:

```text
OPERATOR: concatenate front-matter + _scratch/lcs/changeset-fix-r1.md bytes
```

Do not invent the resulting snapshot digest, byte count or session provenance.

## 10. Completion criteria and final state

Stage 1 ChangeSet repair is implementation-complete when:

1. H1 rejects changes to `memory_id`.
2. H1 rejects changes to `memory_version_id`.
3. Valid content-only replacement preserves both immutable bindings.
4. H2 rejects duplicate `(memory_id, memory_version_id)` membership.
5. The four retained regression tests pass.
6. The existing rollback and duplicate-membership tests remain green.
7. Both supplied mutation negative controls demonstrate the targeted tests fail when the implementation predicates are removed.
8. The fifth test remains deleted under DECISION: A.
9. The implementation change remains restricted to `crates/memory-context/src/lib.rs`.
10. The five AID-2026-402 governance files and INDEX row are registered.

The resulting state must remain explicit:

- Implementation: IMPLEMENTED.
- Local library tests: 89 passed, 0 failed (supplied operator measurement).
- Mutation negative controls: 2 demonstrated.
- Commit: NOT_ASSIGNED.
- Push: NOT_PERFORMED.
- Rebase: PENDING.
- Pull request: PENDING.
- CI: NOT_RUN.
- Independent reviewer: NOT_ASSIGNED.
- Acceptance authority: NOT_ASSIGNED.
- Tracking Issue: PENDING.
- Implementing AI session: NOT_RECORDED.
- Session reference: NOT_RECORDED.

No production deployment, complete runtime integration or end-to-end memory authorization claim is made.

This prompt is the authoritative task specification for AID-2026-402.
