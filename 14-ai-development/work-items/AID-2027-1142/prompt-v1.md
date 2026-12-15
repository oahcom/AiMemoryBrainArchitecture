# Prompt v1 — AID-2027-1142 (#1199 P1 Root-Cause Remediation)

Based on `origin/release/2026-12-12`, submit a minimal root-cause remediation PR for `#1199`:
1. Unify unknown-tokenizer fallback formula (`BYTE_RATIO_FALLBACK` UTF-8 script-bucket upper bound) and `ERR_UNKNOWN_TOKENIZER_PROFILE` fail-closed trigger across `06-memory-context/context-budget-and-sufficiency.md` §10.1 and `06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md` §3.
2. Clear residual `OPEN` in `context-budget-and-sufficiency.md` §8.
3. Add C/F/G field ownership table, strict unknown-field fail-closed rejection (`additionalProperties: false` / `ERR_UNKNOWN_PROFILE_FIELD`), planning-estimate vs. post-render exact measurement binding, and G/H rendering + BMCP/Adapter serialization contract references.
4. Synchronize `docs/en/` and `docs/zh-CN/` bilingual mirrors and `Source revision` blob pointers, register compliant `AID-2027-1142`, and verify with `check_source_revision_pointers.py`.
