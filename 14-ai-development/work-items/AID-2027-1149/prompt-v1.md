Repair Issue #3304 (fix #3183 DM-02/DM-12 front-matter regressions and add strict DM-14 metadata-repair whitelist) on origin/release/2026-12-11:

1. Read Issue #3304 and scripts/check_document_management.py (`historical_archive_change_errors()` and `_is_machine_approval_retirement()`).
2. Implement a strict 4-invariant narrow DM-14 front-matter metadata-repair whitelist in an independent helper module (`scripts/dm14_metadata_repair.py`, < 200 lines) with minimal wiring in `scripts/check_document_management.py`:
   - Closed YAML front-matter on both base and HEAD; byte-for-byte identical body after closing delimiter (including blank lines and newlines) and byte-identical pre-metadata front-matter prefix.
   - Core identity and lifecycle fields (`domain`, `role`, `steward`, `authority`, `lifecycle.approval` including `decision_status`, `lifecycle.usage_status`, `lifecycle.modification_status`, `lifecycle.evidence_verification`, `lifecycle.supersession`, existing `lifecycle.archival.archived_date`) strictly unchanged; only `lifecycle.archival` mistyped keys (`archived_reason` -> `archival_reason`, `archived_reference` -> `archival_reference`, value-preserving) and `bilingual_counterpart` mirror fields may be repaired.
   - Base has >= 1 DM-02/DM-12 error (no other document errors) and HEAD has 0 errors under full `check_document()` and `DM-12` checks.
   - Zero relaxation of any other rule (deletions, renames, type changes, body edits, non-repair metadata edits remain fail-closed).
3. Repair the 9 DM-02/DM-12 front-matter errors in `04-memory-compiler/phase-1-event-store-contract.md` and `04-memory-compiler/phase-1-event-store-contract-zh-CN.md` with zero body changes and without touching the 4 unclassified mirror stubs under `docs/{en,zh-CN}/`.
4. Add positive and negative unit tests in `tests/test_dm14_metadata_repair.py` (< 300 lines).
5. Claim an official Work Item ID (`AID-2027-116`) via `scripts/ci/claim_work_item_id.py`, create `14-ai-development/work-items/AID-2027-116/`, run all local governance and test gates to 100% PASS, push via SSH, and open a PR targeting `release/2026-12-11` (`Fixes #3304`).
