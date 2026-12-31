---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/replay-parity-pr-3976-20261231.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/replay-parity-pr-3976-20261231.md"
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
        - "14-ai-development/reports/replay-parity-pr-3976-20261231.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-31"
      last_verification_note: "Combine replay verification for PR #3976 (eb555bcda380231627085ec888e4f026500ebfc3) against origin/main 1d9344349016e1360b6f33b4ab74a65e5712f94c and origin/release/2026-12-31 cd8062c1550400a96073fe61066b7d2547dce3d6; _compute_combined_final_tree returns err=None and main's original test module is byte-preserved. The 17 tests absent from main are relocated into two new test modules: release runs 32 passed / 26 subtests (baseline 32 passed / 26 subtests), and the simulated final main tree runs 28 passed / 4 skipped / 12 subtests with no failures from main's older workflows."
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
    canonical_scope: "Combine replay parity verification record for PR #3976 against origin/main on release/2026-12-31, preserving release test coverage through relocated test modules."
    canonical_scope_id: "ai-development/replay-parity-pr-3976-20261231"
    canonical_scope_keywords:
      - "replay-parity"
      - "combine-with-commit"
      - "pr-3976"
      - "release-2026-12-31"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Combine Replay Parity Record: PR #3976 (2026-12-31)

- **Source Commit**: historical PR `#3976` (`eb555bcda380231627085ec888e4f026500ebfc3`, parent `1f3e867fe3d1cfc713f97e808dbfb71ed33db5e0`, merged 2026-12-14, base `release/2026-12-14`)
- **Target Main Baseline**: `origin/main` @ `1d9344349016e1360b6f33b4ab74a65e5712f94c`
- **Release Baseline**: `origin/release/2026-12-31` @ `cd8062c1550400a96073fe61066b7d2547dce3d6`
- **Combine Declaration**: `Aimba-Combine-With-Commit: eb555bcda380231627085ec888e4f026500ebfc3`

## Root Cause of the Replay Block

- `cherry-pick eb555bcda380` onto `origin/main` is rejected as `cherry_pick_blocked_by_missing_ancestor`: the commit's first parent `1f3e867fe3d1` is a release-only commit that is not an ancestor of `main`, so the replay cannot reach the state `#3976` was written against. Main never received the `#3976` CI gate changes (RT verdict v2, merge_group meta-gate YAML AST, mutation suite).
- Main's `scripts/test_check_required_contexts_merge_group.py` has **not** evolved past the 2026-11-29 blob `0e7c46ef6367ae4184cb683a8a03ae7a95617a3d` (293 lines, 15 GateTest tests, last changed by `9d60851cdb`, PR #1664). It never received `#3945`, `#3976`, `#4030`, or `#4234`; those changes live only on the release branch. This corrects the earlier, inaccurate claim that main had removed `TestStandardizedWorkflowConcurrency`.
- All 19 paths of `#3976` were inspected against parent `1f3e867fe3d1`, `#3976`, current `release/2026-12-31` and `main`: 10 paths are absent on `main` (added by `#3976`), 7 paths are at their pre-`#3976` state, 1 path (`scripts/ci/hygiene_schema_rules.py`) already equals `#3976`, and `scripts/test_check_required_contexts_merge_group.py` is the sole conflicting path. The release module has 32 tests while main's has 15: 17 release tests are absent from main, including 11 added by `#3976` itself (six GateTest cases and five gate-function cases).
- The earlier carrier attempt overwrote the release module with main's older blob and therefore deleted 17 active tests. That regression is removed in this design.

## Carrier Design

- A single carrier commit sits on top of the current release head and declares `Aimba-Combine-With-Commit` for `eb555bcda380231627085ec888e4f026500ebfc3`.
- It sets `scripts/test_check_required_contexts_merge_group.py` to main's exact blob (`0e7c46ef6367ae4184cb683a8a03ae7a95617a3d`) so the train's parity-aligned resolution preserves main's original test module as-is and does not apply `#3976`'s test edits to that file. Unlike the rejected attempt, this is paired with full test relocation, so release test coverage is not lost.
- Two new test modules relocate all 17 release tests absent from main:
  - `scripts/test_merge_group_meta_gate_regressions.py` carries the six `#3976` GateTest cases verbatim on a plain `unittest.TestCase` with the `run_gate` helper copied from `GateTest`; it does not inherit the base test methods.
  - `scripts/test_standardized_workflow_concurrency.py` carries the complete `TestStandardizedWorkflowConcurrency` class (11 tests) and its helpers. Four tests have compatibility skip guards: three inspect repository workflows and run only where the `#3639` standardized concurrency blocks exist; the status-function test runs only where `#4234` `always()`/`cancelled()` merge_group semantics exist. Release runs all 11; on main's final tree 4 skip and 7 pass.
- All other `#3976` paths are left untouched, so the combined net diff applies 17 `#3976` paths to main plus the two relocated test modules and this trilingual report. No workflow or governance-config path is touched.

## Verification

- `git merge-base --is-ancestor eb555bcda380231627085ec888e4f026500ebfc3 origin/release/2026-12-31` exits `0`; the same check against `origin/main` exits `1`.
- Release-tree pytest on the carrier tree: `scripts/test_check_required_contexts_merge_group.py` 15 passed / 8 subtests; new GateTest module 6 passed / 4 subtests; relocated concurrency module 11 passed / 14 subtests; total **32 passed / 26 subtests**, identical to the pre-carrier release baseline (32 passed / 26 subtests).
- Release-train combine simulation on the exact carrier tree: `_compute_combined_final_tree(...)` returns `err=None`; the final tree differs from `origin/main` by 17 `#3976` paths, the two new test modules, and this report's three files. `scripts/test_check_required_contexts_merge_group.py` is absent from that diff and therefore stays at main's original blob.
- Simulated final main tree pytest: old module 15 passed / 8 subtests; new GateTest module 6 passed / 4 subtests; relocated concurrency module 7 passed / 4 skipped; total **28 passed / 4 skipped / 12 subtests** with no failures caused by main's older workflows.
- `check_document_management.py --require-changed` and `check_bilingual_docs.py` pass on this report's three-file mirror set.
- Scope: replay-parity carrier record; the carrier adds only test relocation and this trilingual report. It does not alter production behavior, workflows, or governance configuration.
