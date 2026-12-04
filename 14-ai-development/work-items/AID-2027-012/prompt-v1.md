# AID-2027-012 — Track 3 S1-01A sibling-import self-check repair

## Work item
- Work Item ID: `AID-2027-012`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `1a23a8f2b1ffeffe2bfe2c891882c3585036c68d`
- PR scope: exactly two existing Python test files plus this work item's evidence files and required INDEX registration.

## Objective
Make the two repository-hygiene self-check modules import their sibling implementation modules when invoked from the repository root as `python -m unittest scripts.ci.<module>`.

## Exact implementation
1. In `scripts/ci/test_bind_gov_doc_001_input.py`, add `sys.path.insert(0, str(Path(__file__).resolve().parent))` after the imports of `sys` and `Path`, before `import bind_gov_doc_001_input as binding`.
2. In `scripts/ci/test_red_required_merges_debt.py`, import `sys` and `Path`, then add the same `sys.path.insert(...)` immediately before `import check_red_required_merges as detector`.

Do not change tests, assertions, fixtures, production modules, workflows, governance documents, baselines, exemptions, or any existing work-item manifest. Do not broaden the change to other imports or sibling tests.

## Acceptance
Both exact unittest module commands pass from repository root. Reverting only the inserted path setup in each test reproduces `ModuleNotFoundError` for its sibling import. Run session-identity preflight, work-item manifest validation, repository hygiene, and document-management incremental checks against the final PR base/head. Do not claim CI, review, or acceptance before evidence exists.
