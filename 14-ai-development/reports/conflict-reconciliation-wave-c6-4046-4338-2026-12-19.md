---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/conflict-reconciliation-wave-c6-4046-4338-2026-12-19.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/conflict-reconciliation-wave-c6-4046-4338-2026-12-19.md"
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
        - "14-ai-development/reports/conflict-reconciliation-wave-c6-4046-4338-2026-12-19.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-19"
      last_verification_note: "Wave C6 zero-loss reconciliation evidence for #4046 and #4338 on release/2026-12-19; CI-attested PR-body evidence remains subject to the new reconciliation PR checks."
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
    canonical_scope: "Zero-loss supersedes reconciliation audit record for Wave C6 (#4046, #4338) on release/2026-12-19."
    canonical_scope_id: "ai-development/conflict-reconciliation-wave-c6-4046-4338-2026-12-19"
    canonical_scope_keywords:
      - "conflict-reconciliation"
      - "supersedes"
      - "release-train"
      - "release-2026-12-19"
      - "pr-4046"
      - "pr-4338"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Zero-Loss Supersedes Reconciliation Audit Record — Wave C6 (#4046 and #4338) (`release/2026-12-19`)

## 1. Verification Baseline

- Verified locally on `vm-43-ubuntu` against `origin/release/2026-12-19` (`49351a7ffdd586c28c49c0720d3aca98c5c6519c`) and `origin/main` (`b1a7655e65f71af5e8c4ae68e69ef16acb66e988`); release is 305 commits ahead and 0 behind main.
- Both superseded commits are ancestors of the release tip and are not ancestors of main: #4046 `4aacef5c8a50af418d4ca5565c2a06a7b8d02cd8`; #4338 `ede6ed2f0bbcb26656a922be7a37aa06cc5ed4fe`.
- The audit is scoped to these exact merge commits and the ART implementation at `aimba-release-train` commit `4ce2814e0dd6`; it does not authorize any frozen `ready-for-release` PR changes.

## 2. #4046 — Complete Content Preservation

- The first-parent diff of #4046 contains exactly 10 paths: two canonical BMCP contracts, their four EN/zh-CN mirrors, one conformance test, and three Work Item evidence files. It changes no `crates/**`, `benchmarks/**`, Rust source, Cargo manifest, or workflow path.
- Exact blob comparison shows 7/10 #4046 commit blobs are byte-identical to `origin/main`: the canonical, EN, and zh-CN `production-read-path-authority-and-restore-fence-gating-contract.md` files, the conformance test, and all three Work Item evidence files.
- The remaining 3/10 paths are the root, EN, and zh-CN `bmcp-operation-registry-and-error-crosswalk-contract.md`. Their current `origin/release/2026-12-19` and `origin/main` blobs are identical (respectively `0c4be1caae1b36c10ee45333b39da9faf74453a5`, `99eb5b61645afddb50b1d99e9c6cc0bdf54706a7`, and `a6042c0b5c6e3e1a4ea1b0c3d5e6a5902f29c657`). Those evolved blobs differ from the #4046 commit blobs, but the later #4251/#4257 updates changed the idempotency 6-tuple and `-32020` definition without removing the #4046 additions. Direct checks on all three current blobs confirm the Owner D/E entries, `-32033` Owner I/D/G/H and pre-disclosure denial semantics, and `-32035` Owner H/G and retryable storage-lock/admission semantics remain present. The protocol-error versus tool-execution-error split is also retained. Thus the 7 exact commit-to-main paths plus the 3 evolved-but-identical registry mirrors preserve all 10 paths' #4046 semantic content.

## 3. #4338 — Path-Scoped Conflict and Zero-Loss Replay

- #4338 first-parent changes exactly three paths: `.github/workflows/pr-gate.yml`, `scripts/check_bilingual_docs.py`, and `scripts/test_check_bilingual_docs.py`.
- A real `git cherry-pick --no-commit ede6ed2f0bbcb26656a922be7a37aa06cc5ed4fe` against `origin/main` produced exactly one unmerged path: `.github/workflows/pr-gate.yml`. Both Python paths auto-merged without conflict.
- After restoring only `.github/workflows/pr-gate.yml` from the main-side HEAD (the same path-scoped `ours` action implemented by ART), the staged replay retained both Python paths with 32 insertions and 1 deletion. The bilingual checker regression suite then passed: 38 tests, `OK`.
- The dropped workflow hunk is superseded by main's current gate architecture. The old `trusted_ref` / `Release Boarding Preflight` bootstrap block changed by #4338 is absent from main's `.github/workflows/pr-gate.yml`; main instead enforces the explicit `allow-main-base` exception in the `PR Base Release Guard` condition (workflow lines 688–705) and `scripts/ci/check_pr_base_release_guard.py` (lines 304–314). Its focused test suite passed: 56 tests, `OK`. Thus dropping the obsolete two-line bootstrap adjustment does not remove the current main-base exception behavior.
- The retained `check_bilingual_docs.py` guard skips PR-body-only normative-root departure checks on `push` events, while the added tests preserve strict failure for an unapproved `pull_request` deletion. These retained changes passed the 38-test suite on the simulated replay tree.

## 4. ART Conflict-Reconciliation Semantics

- At `4ce2814e0dd6:scripts/ci/_release_train_conflict_reconciliation.py`, `apply_conflict_reconciliation()` restores only the sorted `unmerged_files` from current `HEAD` (lines 191–218). It verifies no unresolved index paths remain, then commits any remaining staged changes (lines 209–240); only an empty staged diff causes `cherry-pick --skip` (lines 219–229).
- The ART regression test `test_verified_supersedes_evidence_still_reconciles_ours_with_audit` asserts that the conflicting file keeps main's hotfix content while the victim's non-conflicting file and the superseder's file both land (lines 494–533). This matches the observed #4338 cherry-pick shape: one dropped workflow path, two retained Python paths.
- The supersedes marker is not trusted in isolation. ART binds review evidence to the PR head and merge commit, verifies the PR-body SHA-256 digest, and only then extracts superseded commit references (`_evidence_matches_item` / `_extract_verified_pr_body`, lines 376–430; `_extract_superseded_commit_refs`, lines 444–474). A dropped victim is retained as reconciled only if its superseder lands; otherwise ART ejects the unbacked drop and rebuilds staging (`eject_unbacked_supersedes_replays`, lines 243–260).

## 5. Wave C6 Superseded Commit Inventory

| PR | Superseded merge commit | Reconciliation evidence |
|---|---|---|
| `#4046` | `4aacef5c8a50af418d4ca5565c2a06a7b8d02cd8` | 7/10 #4046 commit blobs byte-identical to `origin/main` (4 identical across `#4046`/`origin/main`/`origin/release/2026-12-19`: conformance test and 3 AID-2027-1211 Work Item files; 3 commit-to-main identical: canonical/EN/zh-CN `production-read-path-authority-and-restore-fence-gating-contract.md`); remaining 3/10 (canonical/EN/zh-CN `bmcp-operation-registry-and-error-crosswalk-contract.md`) evolved identically on `origin/release/2026-12-19` and `origin/main` via #4251/#4257 with all #4046 semantic additions (Owner D/E, `-32033`, `-32035`, protocol-error vs tool-execution-error split) preserved. |
| `#4338` | `ede6ed2f0bbcb26656a922be7a37aa06cc5ed4fe` | Real replay conflicts only on `.github/workflows/pr-gate.yml`; both Python paths retained and tested; dropped workflow hunk is obsolete on main and its `allow-main-base` behavior is covered by main's current guard. |

The Wave C6 PR body carries both full commit IDs in `aimba-supersedes-commit` markers and uses the `no-issue-required` label. ART acceptance remains conditional on the independently verified review-evidence binding and the superseding PR landing.

## 6. Scope and Safety

- This reconciliation adds only the canonical report and its EN/zh-CN mirrors. It does not edit `.github/workflows/pr-gate.yml`, scripts, production source, `crates/**`, `benchmarks/**`, `*.rs`, or `Cargo.*`.
- No merge, workflow rerun, privileged command, or release promotion is performed by this report. Wave C6 is an audit record; promotion remains owned by Release Train.
