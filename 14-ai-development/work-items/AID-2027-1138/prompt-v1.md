# Executed Prompt Snapshot — AID-2027-1138 (Issue #1759)

Implement deterministic, fail-closed work-item claim record reconciliation tooling and policy for Issue #1759 (`chore(governance): reconcile the ledger-only, ref-only and multi-AID claim records`, `Refs #1875`) without violating branch protection ruleset `28372909` or mutating protected refs directly:

1. Encode the Issue #1759 reconciliation policy (`scripts/ci/claim_reconciliation_policy.py`) covering the 4 approved historical multi-AID batch PRs (`#354`, `#625`, `#1056`, `#1067`) and all 12 Owner adjudication queue items (`Q01`..`Q12`).
2. Implement `scripts/ci/reconcile_work_item_claims.py` (< 1000L) classifying all 6 Issue #1759 slices (A ref-only + duplicate branch/issue & null-issue detection, B tree-only, C B-only/null-PR, D multi-AID PR cardinality, E stale CLAIMED in tree, F ABANDONED without history), handling quarantine attestations and SHA-pinned orphan refs while failing closed (`exit 2`) on missing/corrupt authorities, supporting `--enforce-cardinality` (`exit 1`), resumable `--emit-plan` / `--resume-from`, and `--verify-post-migration`.
3. Add comprehensive offline unit tests (`scripts/ci/test_reconcile_work_item_claims.py`, < 1000L) and wire them into `.github/workflows/work-item-id-claim.yml`.
4. Register `AID-2027-1138`, pass all local CI validators (`RC=0`), open PR targeting `release/2026-12-12`, and verify live `scripts.governance.session_evidence.validate` (`RC=0`).
