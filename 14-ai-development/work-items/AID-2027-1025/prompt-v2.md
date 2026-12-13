# Prompt Snapshot v2 — AID-2027-1025 (#3976 / #3328 P1 Remediation)

Surgical P1 remediation on PR `#3976` (`AID-2027-1025`, target `release/2026-12-14`, `0 crates/**`):
- Keep `14-ai-development/work-items/AID-2027-1025/prompt-v1.md` immutable.
- Restore all 6 required `#3328` §6.4 gate categories (`13/13 KILLED`, `M01`–`M13`) in `scripts/run_gate_mutation_suite.py` by adding `M01`–`M03` for `check_rt_contract` (`rt_verdict_v2.py` & `rt_gates_provenance.py`), and enforce all 6 categories in `tests/merge_group/test_run_gate_mutation_suite.py`.
- Remove stale `.github/workflows/arch-gates.yml` from `scripts/ci/rt_verdict_v2.py`, and clarify in `13-engineering-decisions/rt-evidence-ledger.{md,en.md}` that `scripts/ci/rt_gates/` and `rt_verdict_v2.py` are local/CLI evaluators not yet wired into `.github/workflows/*.yml` (tracked in `#3328`).
- Unify `AID-2027-1025` Work Item attribution (`manifest.yaml` `base_commit_sha`, `issue_refs: []` PR-only attribution for `#3328`, removing unrelated `#1868` across `manifest.yaml`, `session-evidence.md`, and PR `#3976` body).
- Run `check_test_reachability.py`, `check_repository_hygiene.py`, `check_source_revision_pointers.py`, `check_bilingual_docs.py`, `run_gate_mutation_suite.py`, and all targeted `pytest`/`unittest` suites (`exit 0`).
