# Work Item Prompt Snapshot (AID-2027-1140)

## Task Summary

Extract the 10 orthogonal issue-closure-reconcile, audit-client, workflow, enforcement unit-test, and BMCP version-lifecycle documentation files from PR #3941 (`AID-2027-1008`) into a dedicated follow-up PR targeting `release/2026-12-12`, reusing already-claimed Work Item `AID-2027-1140` (`Refs #1872`), so both PR #3941 (29 files) and this follow-up PR (13 files) stay within the `<= 30` files-per-PR governance threshold with `0 crates/**` modifications.

## Scope

1. `.github/workflows/issue-closure-audit.yml`
2. `08-bmcp-protocol/version-lifecycle-state-machine.md`
3. `docs/en/08-bmcp-protocol/version-lifecycle-state-machine.md`
4. `docs/zh-CN/08-bmcp-protocol/version-lifecycle-state-machine.md`
5. `scripts/ci/check_issue_closure_audit.py`
6. `scripts/ci/issue_closure_audit_clients.py`
7. `scripts/ci/issue_closure_reconcile.py`
8. `scripts/ci/test_check_issue_closure_audit.py`
9. `scripts/ci/test_check_issue_closure_audit_enforcement.py`
10. `scripts/ci/test_issue_closure_reconcile.py`
11. `14-ai-development/work-items/AID-2027-1140/manifest.yaml`
12. `14-ai-development/work-items/AID-2027-1140/prompt-v1.md`
13. `14-ai-development/work-items/AID-2027-1140/session-evidence.md`

## Constraints

- Target base branch: `release/2026-12-12` (`0 crates/**`, no edits to `INDEX.md`).
- Reuse already-claimed `AID-2027-1140` with `prompt_file_commit_sha: null` and `prompt_commit_trace_initial_registration: true`.
- Pass all local governance, bilingual, source-pointer, test-reachability, session-identity, and unit-test gates (`exit 0`).
