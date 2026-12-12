# Prompt Snapshot — AID-2027-1216 (Issue #1181 / Split from PR #3986)

Follow-up PR split from PR #3986 (`AID-2027-1153`) to enforce the `<= 30` files-per-PR redline on `release/2026-12-12`.

Scope:
1. Move the 3 fail-closed logical component traceability CI/script files from PR #3986 (`d2d40235f80cf9a9fcc8c12d9db7b9e818add85d`) onto `release/2026-12-12`:
   - `.github/workflows/logical-component-traceability.yml`
   - `scripts/ci/check_logical_component_traceability.py`
   - `scripts/ci/test_check_logical_component_traceability.py`
2. Register newly allocated Work Item `AID-2027-1216` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`), referencing Issue `#1181` (`Refs #1181`) and PR `#3986`.
3. Keep `<= 30` files, `0 crates/**`, `0 scripts/ci/release_train*.py`, and pass local AMBA validators (`check_work_item_claims.py`, `check_work_item_uniqueness.py`, `check_document_management.py`, `check_repository_hygiene.py`).
