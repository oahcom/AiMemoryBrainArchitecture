# Prompt Snapshot — AID-2027-183 (PR #3387 / Issue #3201)

## Task
Backfill the independent 1-to-1 work-item bundle (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) for PR #3387 (`Converge 4x3 preflight matrix & Stage-0 transition gate (#3201 Part A)`) on `release/2026-12-11`, without touching `14-ai-development/work-items/INDEX.md`, `crates/**`, or any baseline files.

## Declared Business Documentation
- `05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md`
- `docs/en/05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md`
- `docs/zh-CN/05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md`

## Verification Requirements
- `python3 scripts/ci/check_work_item_documentation_links.py --tree HEAD` reports zero new violations.
- All three external business documents are explicitly declared in `manifest.yaml` under `documentation` and `scope.in_scope`.
- `session-evidence.md` includes `## AI-visible output` and compliant `document_metadata`.
