# Prompt v1 — AID-2027-1141 (#1175 P1 Root-Cause Remediation)

Based on `origin/release/2026-12-12`, submit a minimal root-cause remediation PR for `#1175`:
1. In `02-domain-model/formal-scope-composition-algebra-contract.md`:
   - Add Phase 1 single-ownership lock (`|owner_ids| == 1`) vs. Phase 2 multi-ownership extension boundary (`ownership Scope cardinality`).
   - Add required `environment_version` field and `UNVERSIONED_ENVIRONMENT_SCOPE` fail-closed error code.
2. In `02-domain-model/scope-and-permission-model.md` §14:
   - Add Stage-2 bidirectional back-link to `02-domain-model/formal-scope-composition-algebra-contract.md`.
3. Synchronize `docs/en/` and `docs/zh-CN/` bilingual mirrors and `Source revision` pointers, register compliant `AID-2027-1141`, and verify with `check_source_revision_pointers.py`.
