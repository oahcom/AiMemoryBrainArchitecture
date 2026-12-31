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
      last_verification_note: "Combine replay verification for PR #3976 (eb555bcda380231627085ec888e4f026500ebfc3) against origin/main 1d9344349016e1360b6f33b4ab74a65e5712f94c and origin/release/2026-12-31 43f6539a1f191e16ea1645d518436d5eee8b10cf; _compute_combined_final_tree returns err=None and the final tree applies 17 #3976 paths to main plus this trilingual report, with scripts/test_check_required_contexts_merge_group.py parity-aligned to main's blob."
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
    canonical_scope: "Combine replay parity verification record for PR #3976 against origin/main on release/2026-12-31."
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
- **Release Baseline**: `origin/release/2026-12-31` @ `43f6539a1f191e16ea1645d518436d5eee8b10cf`
- **Combine Declaration**: `Aimba-Combine-With-Commit: eb555bcda380231627085ec888e4f026500ebfc3`

## Root Cause of the Replay Block

- `cherry-pick eb555bcda380` onto `origin/main` is rejected as `cherry_pick_blocked_by_missing_ancestor`: the commit's first parent `1f3e867fe3d1` is a release-only commit that is not an ancestor of `main`, so the replay cannot reach the state `#3976` was written against. Main never received the `#3976` CI gate changes (RT verdict v2, merge_group meta-gate YAML AST, mutation suite).
- All 19 paths of `#3976` were inspected against parent `1f3e867fe3d1`, `#3976`, current `release/2026-12-31` and `main`: 10 paths are absent on `main` (added by `#3976`), 7 paths are at their pre-`#3976` state on `main`, 1 path (`scripts/ci/hygiene_schema_rules.py`) is already equal to `#3976` on `main`, and 1 path (`scripts/test_check_required_contexts_merge_group.py`) has unrelated main-side evolution (the `TestStandardizedWorkflowConcurrency` class was removed on main) that conflicts with the `#3976` test additions.

## Carrier Design

- The carrier commit is placed on top of the current release head and declares `Aimba-Combine-With-Commit` for `eb555bcda380231627085ec888e4f026500ebfc3`.
- It changes exactly one source file: `scripts/test_check_required_contexts_merge_group.py` is set to the exact `origin/main` blob (`0e7c46ef6367ae4184cb683a8a03ae7a95617a3d`). This is the sole conflicting path; it lets the train's parity-aligned resolution (`_try_parity_aligned_merge`, main tree entry == combiner tree entry) resolve that path to the main version, so main's own test version is preserved and the `#3976` test additions on that one file are not applied to main.
- All other 18 `#3976` paths are left untouched by the carrier, so the combined net diff applies `#3976`'s CI gate, schema, test and work-item changes to main cleanly.
- It adds only this trilingual report (`14-ai-development/reports/` plus `docs/en` and `docs/zh-CN` mirrors); no workflow or governance-config path is touched.

## Verification

- `git merge-base --is-ancestor eb555bcda380231627085ec888e4f026500ebfc3 origin/release/2026-12-31` exits `0`; the same check against `origin/main` exits `1`.
- Release-train combine simulation on the exact carrier tree: `_compute_combined_final_tree(...)` returns `err=None`; the final tree differs from `origin/main^{tree}` by 17 `#3976` paths plus this report's three new files. `scripts/test_check_required_contexts_merge_group.py` stays at main's blob.
- Scope: replay-parity carrier record only; no CI or production behavior is altered by this report.
