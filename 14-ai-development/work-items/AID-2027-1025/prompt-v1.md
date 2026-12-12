Execute Batch-162 pure-architecture remediation for reopened P0 Issue #3328 using Work Item AID-2027-1025 on release/2026-12-12 (6981b9e68e08f44008cd4b823d2a2f4e0d14cde4):

1. Add Layer-12 three-axis RT verdict schema scripts/ci/schemas/rt_verdict_v2.schema.json (claim_status, evidence_freshness, gate_action) and helper scripts/ci/rt_verdict_v2.py.
2. Update scripts/ci/check_rt_contract.py (execute_registry path) to fail closed with EXIT_UNVERIFIED (2) whenever UNVERIFIED > 0 or ledger baseline SHA != HEAD, keeping every .py file < 1000L.
3. Extract scripts/ci/rt_gates_provenance.py and update scripts/ci/check_rt_gates.py to disallow UNKNOWN commit SHA (fail-closed) without breaking callers.
4. Refresh 13-engineering-decisions/rt-evidence-ledger.md and 13-engineering-decisions/rt-evidence-ledger.en.md to release/2026-12-12 SHA 6981b9e68e08f44008cd4b823d2a2f4e0d14cde4 with honest provenance.
5. Refactor scripts/check_required_contexts_merge_group.py to yaml.safe_load AST (validating merge_group trigger, rejecting paths:/paths-ignore: bypasses, constant-false if:, and duplicate job keys/names) with unit tests.
6. Extend scripts/check_declared_check_contexts.py to support both main and release/* branches with unit tests.
7. Fix scripts/check_governance_operation_traceability.py (require_group_closure: bool = True default and remove dead len(values) != 5 branch) with unit tests.
8. Implement scripts/run_gate_mutation_suite.py (< 1000L) verifying 100% mutant kill rate across core CI meta-gates and wire unit tests under tests/merge_group/ so check_test_reachability.py passes without touching forbidden workflows.
9. Strictly preserve zero changes to crates/** and forbidden workflow files, claim AID-2027-1025, pass all local validators, and open PR targeting release/2026-12-12.
