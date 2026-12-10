# Executed Prompt Snapshot (AID-2027-883)

## Objective
Fix the repo-wide `Session Evidence self-test (base)` failure on `release/2026-12-10` caused by drifted citation line numbers in `14-ai-development/work-items/AID-2026-345/carrier-data.yaml` (`01-system-architecture/system-quality-attributes.md:239` -> `:249` and `:253` -> `:265`).

## Constraints
- Base branch: `release/2026-12-10`
- Do not modify `main`, `crates/**`, `00-governance/**`, or `14-ai-development/work-items/INDEX.md`.
- Re-pin only the drifted line numbers in `14-ai-development/work-items/AID-2026-345/carrier-data.yaml`.
- Verify `python3 -m unittest discover -s tests/session_evidence -p "test_*.py"` passes 100% with 0 failures.
- Allocate an independent 1-to-1 `AID-2027-883` claim bound to PR #3874 and pass all local governance checks.
