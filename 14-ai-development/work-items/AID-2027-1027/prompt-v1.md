# Prompt v1 — AID-2027-1027 (Issue #1146)

Implement the Pure-Arch normative contract and executable conformance validator for Issue #1146 (`[MEMORY CONTEXT] Validate that a ContextVersion parent belongs to the same Context`) targeting `release/2026-12-12`:

1. Update `06-memory-context/context-version-contract-convergence.md` and its 3 synchronized bilingual mirrors (`.zh-CN.md`, `docs/en/...`, `docs/zh-CN/...`) with the Issue #1146 Authoritative Same-Context Parent Lineage Validation Contract.
2. Add Pure-Arch validator `scripts/ci/check_context_parent_lineage_contract.py` and adversarial unit test suite `scripts/ci/test_context_parent_lineage_contract.py` (including `commit_rejects_parent_from_other_context` and replay/recovery checks).
3. Do not modify `crates/**`, `benchmarks/**`, or `14-ai-development/work-items/INDEX.md`.
