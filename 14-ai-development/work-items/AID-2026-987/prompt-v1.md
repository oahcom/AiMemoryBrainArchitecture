---
work_item_id: AID-2026-987
title: Remove the Legacy Storage-Side Authoritative Forget Fence Entry Point
prompt_version: 1
date: "2026-12-03"
repository: oahcom/AiMemoryBrainArchitecture
base_branch: main
base_commit_sha: "87924de3233a5be4db89cf4563627f9bec24a9c7"
status: EXECUTED_PROMPT_SNAPSHOT
---

# Executed prompt snapshot

## 1. Ownership and execution boundary

- The coordinating ChatGPT session is the sole implementation author.
- The operator is an execution-line subagent.
- The operator only lands supplied content, runs verification commands, commits, pushes, opens the PR, and reports failures verbatim.
- Do not delegate implementation decisions to the operator.

## 2. Work item scope

- Work item: AID-2026-987.
- Repository: `oahcom/AiMemoryBrainArchitecture`.
- Base branch: `origin/main`.
- Base commit: `87924de3233a5be4db89cf4563627f9bec24a9c7`.
- Implement B24 only.
- Do not expand the change into full B18 or B25 migrations.
- The architectural invariant is that D is the sole fence issuer.

## 3. Established architectural facts

- PR #2372 (`5392794bf0`), #2384, and #2394 already migrated production forget paths to `DAuthorityPort`.
- `crates/memory-storage-sqlite/src/forget.rs` uses `advance_fence_for_target` for Memory T1 forget.
- `crates/memory-storage-sqlite/src/lib.rs` uses the same D authority path for Version forget.
- Both production paths project D-issued values instead of minting authority locally.
- The legacy Version forget path does not create a legacy `canonical_forget_fences` row.
- `DAuthorityPort::advance_fence` operates within the caller's `ActiveWriteTx`.
- `advance_fence_for_target` accepts a target request without caller-supplied D authority values.
- D mints generation and permission epoch and obtains the commit cursor from `canonical_commit_authority`.
- Missing D singleton evidence must fail closed.
- Existing authority coverage includes:
  - `rt02_single_uow_fence.rs`
  - `d_issuer_visibility_gate.rs`
  - `uow_atomicity.rs`
  - `d_issuer_fence_minting.rs`

## 4. Legacy entry-point evidence

- The legacy method is defined in:
  `crates/memory-storage-sqlite/src/authoritative_fence.rs`.
- Its method body occupies lines 114-261 at the supplied baseline.
- It opens its own `Immediate` write transaction.
- It accepts caller-supplied D fence generation, commit cursor, and permission epoch.
- It inserts into `authoritative_canonical_fences`.
- It updates `canonical_authority_watermarks`.
- It also updates memory lifecycle, performs FTS5 erasure, and tombstones payload.
- These responsibilities combine a second authority-writing mechanism with transaction ownership and forget projection.

## 5. Production-call-site classification

- The baseline grep reports 61 matching lines across 22 files.
- One match is the method definition.
- The remaining 60 matches are test-only calls.
- The operator verified every non-test source file containing calls against its `#[cfg(test)]` boundary.
- Production call-site count is zero.
- Do not claim that the legacy API is harmless merely because it currently has no production callers.
- Its continued availability permits a second authority-writing path.

## 6. Required implementation

- Remove `apply_authoritative_forget_fence`.
- Remove its obsolete caller-supplied authority protocol when repository-wide reference checks prove it has no remaining independent use.
- Do not replace it with another Storage-local fence issuer.
- Migrate test fixtures to the existing D authority APIs.
- Use `advance_fence_for_target` when the test requires D to issue a fence.
- Use `advance_fence` only when projecting an already D-issued fence inside the caller's active write transaction.
- Preserve all existing behavioral assertions.
- Preserve lifecycle transitions, FTS5 erasure, payload tombstones, anti-rollback, scope isolation, version isolation, and fail-closed behavior.
- Do not delete tests merely to eliminate legacy call sites.
- Any genuinely redundant test deletion requires an explicit old-coverage-to-new-coverage mapping.

## 7. Explicit preservation requirements

- Preserve `is_canonical_target_fenced`.
- Preserve `max_canonical_commit_cursor`.
- Preserve `init_authoritative_fence_schema`.
- Preserve `canonical_authority_watermarks`.
- Preserve `authoritative_canonical_fences`.
- Preserve `DAuthorityPort`.
- Preserve `advance_fence`.
- Preserve `advance_fence_for_target`.
- Preserve `advance_commit_cursor`.
- Preserve `canonical_commit_authority`.
- Preserve production forget wiring.
- Preserve FTS5 erase and payload tombstone behavior.
- Preserve all relevant existing test assertions.

## 8. Hard architectural constraints

- Do not introduce a second UoW implementation.
- Do not modify `sqlite_unit_of_work.rs`, which belongs to ongoing PR #2416.
- Do not modify the `ActiveWriteTx` encapsulation established by AID-2026-979.
- Do not introduce nested transaction escape hatches such as `begin_nested`.
- Do not add `#[allow(...)]`.
- Do not weaken existing assertions.
- Do not delete unrelated tests.
- Do not invent source contents or fixture behavior.
- Request source text before designing changes to files whose contents have not been supplied.

## 9. Diff and verification budget

- Total crates diff must not exceed 400 lines according to `git diff --numstat`.
- If the budget becomes insufficient, prioritize removal of the second authority path and preservation of the strongest existing behavioral coverage.
- Do not silently exceed the budget.
- Verify repository-wide removal of `apply_authoritative_forget_fence`.
- Verify obsolete `AuthoritativeCanonicalFence` construction references.
- Verify production forget paths still use D authority.
- Verify no new Storage-local generation or epoch minting exists.
- Verify no new UoW implementation exists.
- Verify `sqlite_unit_of_work.rs` remains untouched.
- Run targeted tests and applicable repository gates.
- Record actual command output, test counts, failures, and final diff statistics.
- Do not invent successful verification results.

## 10. Scope and governance

- Only B24 is authorized.
- Keep unrelated migration work out of the patch.
- Preserve existing D authority ownership boundaries.
- The work item remains provisional until the required repository registration and verification are completed.
- Evidence remains Unverified until the operator supplies actual execution results.
- Do not fabricate prompt hashes or Git blob hashes.
- The operator fills manifest hash values after landing the exact prompt snapshot.

## 11. Execution ownership

All code and prose must come from the coordinating ChatGPT session; the operator only lands the text, runs the commands and reports failures verbatim.
