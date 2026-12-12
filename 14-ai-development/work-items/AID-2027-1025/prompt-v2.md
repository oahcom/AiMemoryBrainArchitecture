# Prompt Snapshot v2 — AID-2027-1025 (#3976 / #3328 P1-1 + P1-2 Fix)

Surgical P1-1 + P1-2 remediation on PR `#3976` (`AID-2027-1025`, target `release/2026-12-12`, `0 crates/**`, `<= 30f`):
- Keep `14-ai-development/work-items/AID-2027-1025/prompt-v1.md` immutable.
- Replace unconditional `--allow-stale-ledger` in `.github/workflows/arch-gates.yml` (line 97) with `--allow-unchanged-rt-ancestor` so `rt-gates` allows unchanged-RT ancestors while staying fail-closed (`exit 2`) whenever any RT-scoped path changes (`scripts/ci/check_rt_`, `scripts/ci/rt_`, `crates/`, `08-bmcp-protocol/`).
- Re-anchor `13-engineering-decisions/rt-evidence-ledger.md` and `13-engineering-decisions/rt-evidence-ledger.en.md` to the post-RT-change commit `e03322e509abc908742f22022474ea9daf6103c5` so PR `#3976` itself evaluates `FRESH` under `--allow-unchanged-rt-ancestor`.
- Reconcile `14-ai-development/work-items/AID-2027-1025/manifest.yaml` (`in_scope`, `out_of_scope`, `documentation`, `implementation.files_changed`, `review.evidence_refs`) and `session-evidence.md` to eliminate the `out_of_scope` contradiction without adding `#3328` to `session_evidence[0].issue_refs`.
- Run all targeted tests, mutation suite (`13/13 KILLED`), `check_rt_contract.py --gate-report`, `check_work_item_claims.py --pull-request 3976`, `check_work_item_uniqueness.py`, and `scripts.governance.session_evidence.validate` sequentially (`exit 0`).
