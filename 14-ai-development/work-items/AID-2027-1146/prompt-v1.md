# Executed Prompt Snapshot (AID-2027-1146 / PR #4023)

Remediate all P1/P2 PR-Issue lifecycle synchronization, release approval schema SSOT,
and bilingual governance mirror pointer findings on branch `fix/amba-release-lifecycle-p1`
targeting `release/2026-12-12` (PR #4023, superseding #3946):
1. Align `00-governance/pure-arch-release-train-and-review-evidence-contract.md`,
   `00-governance/release-fast-track-preapproval-contract.md`, their EN/ZH mirrors,
   `00-governance/schemas/aimba-release-approval.schema.json`, and `scripts/ci/release_approval.py`
   on the 6-field `AIMBA_RELEASE_APPROVAL` schema and `GATE-GOV-RT-06`, refreshing all
   bilingual `Source revision` / `源版本` Git blob SHA pointers.
2. Fix `list_commits_between` and `_sync_push` in `scripts/ci/pr_issue_lifecycle.py` with
   parent-based DAG frontier pruning, strict `len(shas) == total_commits` verification,
   fail-closed handling for diverged/deleted branches, and `copy.deepcopy` cache isolation.
3. Add pure-stdlib (`python3 -S`) unit test coverage in `scripts/ci/test_pr_issue_lifecycle.py`
   and `scripts/ci/test_release_approval.py`, and register 1-to-1 Work Item `AID-2027-1146`.
