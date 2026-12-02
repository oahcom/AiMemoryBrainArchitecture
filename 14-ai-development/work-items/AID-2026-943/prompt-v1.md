# AID-2026-943 Prompt Snapshot (v1)

Harden the `Work Item manifest schema (read-only baseline)` gate for Issue #1949:

1. Add `scripts/ci/test_work_item_manifest_schema_gate.py` verifying:
   - `.github/workflows/gates.yml` preserves the exact job name `Work Item manifest schema (read-only baseline)`.
   - `pull_request` (`branches: [main]`, no `paths`/`paths-ignore`), `merge_group` (`types: [checks_requested]`), and `push` (`branches: [main]`, no `paths`/`paths-ignore`) event coverage are preserved.
   - `scripts/ci/check_work_item_documentation_links.py` fails closed (exit != 0) when given an invalid baseline (`0000000000000000000000000000000000000000`).
   - The gate job runs `python3 scripts/ci/test_work_item_manifest_schema_gate.py`.
2. Add `- name: Test Work Item manifest schema gate wiring` to `.github/workflows/gates.yml`.
