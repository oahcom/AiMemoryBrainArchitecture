# Work Item AID-2027-1072 — Issue #1257 (`lifecycle.archival` Owner Decision C)

## Objective
Record and enforce Owner Decision C for Issue `#1257` (`2026-11-29T03:43:33Z`, `oahcom`):
1. Document in `00-governance/architecture-document-metadata.schema.yaml` (bilingual EN/ZH comments on `lifecycle.archival`) that `lifecycle.archival` (including `archival_reference`, measured at 195/0 at `515b7144` and 1999/0 at `c72d25639571`) is declared unused and NOT part of the active required contract.
2. Remove the `archival` block from the copy-paste YAML template in `00-governance/templates/document-metadata-template.md`, and record bilingual guidance for Owner Decision C and the retention disposition of historical prose `superseded by` notes (47 docs at `515b7144`; 115 docs at `c72d25639571`, retained in place without mandatory retroactive migration).
3. Add a dedicated zero-overlap regression test suite `scripts/test_check_document_management_archival_optional.py` verifying template omission, schema optionality, zero-error validation when `archival` is omitted, legacy backward compatibility, and DM-05 enforcement for `usage_status: Archived`.

## Constraints
- Target base branch: `release/2026-12-12` (`c72d25639571977d978ce85e9683b10e2ee5b4bd`).
- Zero overlap with all active OPEN PRs; do not touch `02-domain-model/**`, `crates/**`, `14-ai-development/work-items/INDEX.md`, `00-governance/architecture-document-management-policy.md`, `scripts/check_document_management.py`, `scripts/test_check_document_management.py`, or `14-ai-development/PR-GOVERNANCE-001.md`.
- Pass all local unit tests and repository governance gates with zero self-violations.
