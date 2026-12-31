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
      last_verification_note: "Combine replay verification for PR #3976 (eb555bcda380231627085ec888e4f026500ebfc3) against origin/main 07e0823db286dcc1efe9316aa5fe7feb07e8774a and origin/release/2026-12-31 8398743db54419cd43dbfd2e1341dfe7ec1f7047; _compute_combined_final_tree returns err=None and main's original test module is byte-preserved. The 17 tests absent from main are relocated into two new test modules and wired into CI: release runs 32 passed / 26 subtests (baseline 32 passed / 26 subtests), and the simulated final main tree runs 28 passed / 4 explicitly skipped / 12 subtests with no failures."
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
- **Target Main Baseline**: `origin/main` @ `07e0823db286dcc1efe9316aa5fe7feb07e8774a`
- **Release Baseline**: `origin/release/2026-12-31` @ `8398743db54419cd43dbfd2e1341dfe7ec1f7047`
- **Combine Declaration**: `Aimba-Combine-With-Commit: eb555bcda380231627085ec888e4f026500ebfc3`

## Root Cause of the Replay Block

- `cherry-pick eb555bcda380` onto `origin/main` is rejected as `cherry_pick_blocked_by_missing_ancestor`: the commit's first parent `1f3e867fe3d1` is a release-only commit that is not an ancestor of `main`, so the replay cannot reach the state `#3976` was written against. Main never received the `#3976` CI gate changes (RT verdict v2, merge_group meta-gate YAML AST, mutation suite).
- Main's `scripts/test_check_required_contexts_merge_group.py` has **not** evolved past the 2026-11-29 blob `0e7c46ef6367ae4184cb683a8a03ae7a95617a3d` (293 lines, 15 GateTest tests, last changed by `9d60851cdb`, PR #1664). It never received `#3945`, `#3976`, `#4030`, or `#4234`; those changes live only on the release branch. This corrects the earlier, inaccurate claim that main had removed `TestStandardizedWorkflowConcurrency`.
- All 19 paths of `#3976` were inspected against parent `1f3e867fe3d1`, `#3976`, current `release/2026-12-31` and `main`: 10 paths are absent on `main` (added by `#3976`), 7 paths are at their pre-`#3976` state, 1 path (`scripts/ci/hygiene_schema_rules.py`) already equals `#3976`, and `scripts/test_check_required_contexts_merge_group.py` is the sole conflicting path. The release module has 32 tests while main's has 15: 17 release tests are absent from main, including 11 added by `#3976` itself (six GateTest cases and five gate-function cases).
- The earlier carrier attempt overwrote the release module with main's older blob and therefore deleted 17 active tests. That regression is removed in this design.

## Carrier Design

- The carrier is published as a fast-forward branch update without force-push: its head is a merge commit whose first parent is the current release head and whose second parent is the earlier PR #5149 carrier head. The effective carrier diff relative to the release head is the parity-path alignment, the two relocated test modules, the mutation-suite/CI wiring below, and this trilingual report.
- It sets `scripts/test_check_required_contexts_merge_group.py` to main's exact blob (`0e7c46ef6367ae4184cb683a8a03ae7a95617a3d`) so the train's parity-aligned resolution preserves main's original test module as-is and does not apply `#3976`'s test edits to that file. Because parity equality requires that byte-exact blob, the release-only `sys.path` preamble cannot be added to this file; both relocated modules insert `scripts/` into `sys.path`, and every CI invocation runs from `scripts/` as main's module already requires. Unlike the rejected attempt, this is paired with full test relocation, so release test coverage is not lost.
- Two new test modules relocate all 17 release tests absent from main:
  - `scripts/test_merge_group_meta_gate_regressions.py` carries the six `#3976` GateTest cases verbatim on a plain `unittest.TestCase`; `run_gate` is reused by assigning `_base.GateTest.run_gate` instead of copying the fixture, and no base test methods are inherited.
  - `scripts/test_standardized_workflow_concurrency.py` carries the complete `TestStandardizedWorkflowConcurrency` class (11 tests) and its helpers. Four release-only tests use `_SKIP_RELEASE_ONLY_ON_MAIN`, which reads only the standard CI target variables (`GITHUB_BASE_REF`/`GITHUB_REF`) and never calls tested behavior, parses tested workflows, or catches exceptions. Release-target runs execute all 11; main-target runs skip only those four with an explicit reason, so a release regression cannot turn the guard into a silent skip.
- `scripts/run_gate_mutation_suite.py` now points M04/M05/M06 at the relocated GateTest cases and includes the new test module in their support files.
- CI wiring now runs all three test modules together in `scripts/ci/run_pr_gate_segments_456.sh`, `.github/workflows/ci-docs-protocol-hygiene.yml`, and `.github/workflows/repository-hygiene.yml`. The two workflow files are governance-protected paths and require normal Owner/protected-path approval; this carrier does not bypass the auto-merge guard.
- The remaining `#3976` paths are unchanged; aside from the parity path and the mutation-suite targets, `#3976`'s production payload applies unchanged. The combined net diff adds 17 `#3976` paths to main plus the two relocated test modules, the mutation-suite/CI wiring, and this trilingual report.

## Verification

- `git merge-base --is-ancestor eb555bcda380231627085ec888e4f026500ebfc3 origin/release/2026-12-31` exits `0`; the same check against `origin/main` exits `1`.
- Release-tree exact CI unittest entrypoint (`cd scripts && python3 -m unittest -v ...`): `Ran 32 tests ... OK`. Release-tree pytest: old module 15 passed / 8 subtests; new GateTest module 6 passed / 4 subtests; relocated concurrency module 11 passed / 14 subtests; total **32 passed / 26 subtests**, identical to the pre-carrier release baseline.
- `scripts/ci/check_test_reachability.py` on the carrier: **280 test files, 280 reachable, 0 unreachable**. `pytest tests/merge_group/test_run_gate_mutation_suite.py`: **3 passed** (including the 14-mutant, 100% kill-rate check).
- Release-train combine simulation on the exact carrier tree: `_compute_combined_final_tree(...)` returns `err=None`; the final tree differs from `origin/main` by the 17 `#3976` paths, the two relocated test modules, the mutation-suite/CI wiring, and this report's three files. `scripts/test_check_required_contexts_merge_group.py` is absent from that diff and therefore stays at main's original blob.
- Simulated final main tree with `GITHUB_REF=refs/heads/main`: exact unittest entrypoint `Ran 32 tests ... OK (skipped=4)`; pytest old 15/8, relocated GateTest 6/4, relocated concurrency 7 passed / 4 explicitly skipped, total **28 passed / 4 skipped / 12 subtests**; `tests/merge_group/test_run_gate_mutation_suite.py` **3 passed**; reachability **242 test files, 242 reachable, 0 unreachable**.
- `check_document_management.py --require-changed` and `check_bilingual_docs.py` pass on this report's three-file mirror set.
- Scope: replay-parity carrier record; the carrier changes test relocation, test/CI wiring, and this trilingual report. It does not alter production gate behavior or governance configuration; the protected workflow edits require normal approval.
