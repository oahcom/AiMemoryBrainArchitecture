# Executed Prompt Snapshot (AID-2027-1095 / Issue #1791)

Close the remaining two acceptance criteria gaps for Issue #1791 (`Add safe resume and reconciliation for partially registered work-item claims`) targeting `release/2026-12-12`:

1. AC #8 (Explicit success, conflict, and pending outcomes): In `scripts/ci/claim_work_item.py`, distinguish explicit A/B identity or projection conflicts (`Conflict`, exit code `3`, `ERROR: B_PROJECTION_CONFLICT`, `OUTCOME: CONFLICT`) from transient push retry exhaustion (`Incomplete`, exit code `2`, `ERROR: B_PROJECTION_PENDING`, `OUTCOME: PENDING`) and success (`exit 0`, `OUTCOME: SUCCESS`) without breaking existing callers.
2. AC #9 (Automated regression tests): Add real bare-git-repo `--repair-projection` regression tests in `scripts/ci/test_work_item_claims.py` covering (a) interrupted A-written / B-missing recovery with dual-authority verification, (b) repeated `--repair-projection` idempotency, (c) explicit fail-closed `CONFLICT` on A/B SHA mismatch, duplicate B rows, and PR mismatch without misreporting `PENDING`, (d) transient push failure exhaustion reporting `PENDING`, and (e) already-complete claim idempotent no-op.
3. Register 1-to-1 Work Item `AID-2027-1095` and verify all local tests and governance gates return exit 0 before opening a PR against `release/2026-12-12`.
