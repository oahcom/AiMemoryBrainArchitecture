# Prompt Snapshot (v1) — Issue #4762

Create a clean, standalone, zero-overlap CI unit-test PR targeting `release/2026-12-24` in `oahcom/AiMemoryBrainArchitecture` that adds `scripts/ci/test_in_tree_ledger_guard.py` testing `scripts/ci/in_tree_ledger_guard.py`.

1. Work in an isolated temporary clone on `vm-43-ubuntu` based on fresh `origin/release/2026-12-24` (clean up `/tmp/...` before finishing).
2. Create 1 brand-new GitHub Issue in `oahcom/AiMemoryBrainArchitecture` (`#4762`: `test(ci): add unit tests for scripts/ci/in_tree_ledger_guard.py`) and link it with `Refs #4762` and `Related issue(s): #4762` in the commit and PR body.
3. Read `scripts/ci/in_tree_ledger_guard.py` in full and write comprehensive, non-trivial real-behavior unit tests in `scripts/ci/test_in_tree_ledger_guard.py` (testing real functions, edge cases, fail-closed paths, and real git-tree integration — no pure mocks or weakened assertions). Do not modify any other existing source or workflow files.
4. Allocate and atomically claim a fresh `AID-2028-*` work item (`AID-2028-017`) using the official claim script, create `manifest.yaml`, `prompt-v1.md`, and `session-evidence.md`, open the PR targeting `release/2026-12-24`, and immediately bind and project the `AID-2028-017` claim to the newly opened PR number via `scripts/ci/bind_claim_to_pull_request.py`.
5. Verify all local unit tests and CI governance validators pass with exit 0 before pushing and opening the PR.
