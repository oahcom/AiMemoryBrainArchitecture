# Prompt Snapshot — AID-2027-190 (PR #3429 / Issue #3091)

## Task
Backfill the independent 1-to-1 work-item bundle (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) for PR #3429 (`Freeze Phase 1 storage authority split and 01 §14-§16 mapping (#3091, split 1/4 from #3253)`) on `release/2026-12-11`, without touching `14-ai-development/work-items/INDEX.md`, `crates/**`, or any baseline files.

## Declared Business Documentation
- `10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md`
- `docs/en/10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md`
- `docs/zh-CN/10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md`

## Verification Requirements
- `python3 scripts/ci/check_work_item_documentation_links.py --tree HEAD` reports zero new violations.
- All three external business documents are explicitly declared in `manifest.yaml` under `documentation` and `scope.in_scope`.
- `session-evidence.md` includes `## AI-visible output` and compliant `document_metadata`.
