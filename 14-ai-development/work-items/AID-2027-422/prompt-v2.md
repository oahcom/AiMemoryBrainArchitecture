# Follow-up Prompt Snapshot (AID-2027-422 — AID-2027-902 Extension)

## User Authorization
Following Ruleset 28372909 rejection (`GH013: Cannot update this protected ref`) on fast-forward update attempts for `refs/heads/aid-claims/AID-2027-201` and `refs/heads/aid-claims/AID-2027-902`:
- Extend `LEGACY_LOWERCASE_CLAIMED_BASELINE` in `scripts/ci/check_work_item_uniqueness.py` to also pin the exact 40-char tip SHA of `AID-2027-902` (`f7ba1fe9e0fd1045f45d9ef6a8c825ac0e299bda`, immutable legacy lowercase `status: claimed`).
- Keep `scripts/ci/baselines/aid-claim-orphan-refs.txt` sorted with all 7 immutable orphan refs (`AID-2027-020`, `AID-2027-063`, `AID-2027-171`, `AID-2027-172`, `AID-2027-210`, `AID-2027-211`, `AID-2027-215`).
- Add explicit unit test coverage for `AID-2027-902` (exact-SHA match accepted and wrong-SHA rejected) in `scripts/ci/test_work_item_uniqueness.py`.
- Verify `check_work_item_uniqueness.py` exits 0 with 0 violations across all remote claim refs.
