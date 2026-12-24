# Executed Prompt Snapshot — AID-2027-1249 (Issue #4091)

Split the zero-coupled 5-file `scripts/ci/check_repository_hygiene.py` modularization refactor out of PR #3960 into an independent PR targeting `release/2026-12-13`:

1. Extract `scripts/ci/check_repository_hygiene.py`, `scripts/ci/hygiene_manifest_checks.py`, `scripts/ci/hygiene_path_admission.py`, `scripts/ci/hygiene_review_parser.py`, and `scripts/ci/hygiene_review_ratchet.py` cleanly onto `origin/release/2026-12-13` (all production `.py` files `< 1000` LOC, total changed files `<= 30`).
2. Preserve exact-path admission of `trusted-roots/approval-signers.json` in `scripts/ci/hygiene_path_admission.py` to unblock PR #3960 (Issue #4031).
3. Register globally unused Work Item `AID-2027-1249` bound to Issue #4091 with complete `manifest.yaml`, `prompt-v1.md`, and `session-evidence.md`.
4. Verify all 187 repository hygiene unit tests and all 8 local governance/CI gates pass (`EXIT=0`).
