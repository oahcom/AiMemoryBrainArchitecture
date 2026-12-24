# Session Evidence — AID-2028-020

## 1. Work Item & Scope Summary
- **Work Item ID**: `AID-2028-020` (atomically claimed via `refs/heads/aid-claims/AID-2028-020`, claim commit `c85c0e380518b36801b676550a42fc018335ab43`, principal `oahcom0831-design`, projected into `work-item-claims`).
- **Related Issue**: `#4809` (`test(ci): add contract unit tests for scripts/ci/work_item_claim_records.py`).
- **Target Base Branch**: `release/2026-12-24` (`origin/release/2026-12-24` at `e01f8076a5813f1a733ce01fdc20a60c035d3184`).
- **Source Branch**: `test/ci-work-item-claim-records-20261224`.
- **Target Under Test**: `scripts/ci/work_item_claim_records.py` (unmodified).
- **Added Test Module**: `tests/ci/fast_track/test_work_item_claim_records_contract.py` (100% Python 3.11 `-S` stdlib-only, 15 contract tests).

## 2. Coverage Highlights
- **Primary record contracts**: valid primary YAML record parsing without touching `claim.yaml`, empty mapping acceptance, custom `record_path_template` formatting, keyword-only parameter enforcement (`try_git_fn`, `record_path_template`), fail-closed `yaml.YAMLError` handling without legacy fallback, fail-closed non-mapping rejection (empty, `null`, sequence, string, int, bool) without legacy fallback, and propagation of non-`YAMLError` exceptions.
- **Legacy `claim.yaml` fallback contracts**: fallback trigger on `None` or non-zero `returncode`, field normalization (`work_item_id`, `status`, stripped `claim.source_branch`), missing `status` normalization to `None`, missing primary + legacy error reporting referencing primary path, fail-closed invalid YAML, non-mapping rejection, `work_item_id` mismatch rejection, invalid/blank/non-string `branch` rejection, and validation order precedence.
- **Real Git integration contracts**: temporary real Git repository commits verifying missing record, legacy `claim.yaml` fallback, corrupt primary YAML non-bypass (even when valid `claim.yaml` coexists), and valid primary record precedence.

## 3. Local Verification Record
- `/home/ubuntu/.local/bin/python3.11 -S -m unittest tests/ci/fast_track/test_work_item_claim_records_contract.py -v`: Ran 15 tests, OK (exit 0).
- `python3 -m unittest tests/ci/fast_track/test_work_item_claim_records_contract.py -v`: Ran 15 tests, OK (exit 0).
- `python3 scripts/ci/check_test_reachability.py`: 255 test files, 255 reachable, 0 unreachable (exit 0).
- Post-commit and post-PR-binding governance checks (`check_manifest_parse.py`, `check_work_item_manifest_schema.py`, `check_work_item_claims.py`, `check_work_item_uniqueness.py`, `check_pr_body_path_claims.py`, `git diff --check origin/release/2026-12-24`) verified in CI and local pre-flight.
