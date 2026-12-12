# Prompt v1 — Enable PR-Scoped Cancel-in-Progress for document-management.yml (#3875)

Close the remaining Pure-Arch CI workflow concurrency gap for Issue #3875 on `release/2026-12-12`:
- Update `.github/workflows/document-management.yml` from `cancel-in-progress: false` to `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`, matching `branch-freshness.yml`, `session-evidence.yml`, `session-identity-ratchet.yml`, and `work-item-id-claim.yml` while keeping `push`, `merge_group`, and `workflow_dispatch` non-cancelling.
- Update `scripts/check_required_contexts_merge_group.py`, `scripts/test_check_required_contexts_merge_group.py`, and `scripts/ci/test_work_item_uniqueness.py` to enforce the PR-scoped `cancel-in-progress` expression and reject both literal `true` and literal `false`.
- Preserve all invariants I-01..I-24, do not touch `crates/**`, and verify all local CI gates pass.
