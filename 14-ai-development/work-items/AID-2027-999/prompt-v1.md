# Executed Prompt Snapshot — AID-2027-999 (PR #3930)

- Work Item ID: `AID-2027-999`
- Pull Request: `#3930`
- Related Issue(s): #3120, #1868
- Base Branch: `release/2026-12-11` (`b469602acc90fcf0d2a78b3ac8b3c7c5539f08e2`)

## Objective

Remediate the 9 pre-existing GOV-DOC-002 (`DM-02` / `DM-12`) metadata violations on `04-memory-compiler/phase-1-event-store-contract.md` and `04-memory-compiler/phase-1-event-store-contract-zh-CN.md`, add compliant `document_metadata` and 40-char Root blob SHA pointers to their 4 `docs/{en,zh-CN}/` mirrors, and add a narrow fail-closed `DM-14` historical-archive metadata remediation guard with TDD unit tests in `scripts/check_document_management.py`.

## Scoped Paths

- `scripts/check_document_management.py`
- `scripts/test_check_document_management_dm14_remediation.py`
- `04-memory-compiler/phase-1-event-store-contract.md`
- `04-memory-compiler/phase-1-event-store-contract-zh-CN.md`
- `docs/en/04-memory-compiler/phase-1-event-store-contract.md`
- `docs/zh-CN/04-memory-compiler/phase-1-event-store-contract.md`
- `docs/en/04-memory-compiler/phase-1-event-store-contract-zh-CN.md`
- `docs/zh-CN/04-memory-compiler/phase-1-event-store-contract-zh-CN.md`
