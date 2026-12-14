---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-1095/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Records 1-to-1 Work Item AID-2027-1095 implementation and verification for Issue #1791 (AC #8 and AC #9); not Owner ratification or independent acceptance."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Informative worker-session provenance for Issue #1791 and AID-2027-1095."
    canonical_scope_id: "ai-development/AID-2027-1095-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-1791"
      - "claim-work-item"
      - "repair-projection"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---
# Session Evidence

## Work item

AID-2027-1095 — fix(ci): distinguish CONFLICT vs PENDING outcomes and add `--repair-projection` regression tests (Issue #1791).

## Session role / use case

AI-assisted implementation and regression-test closure for the remaining two acceptance criteria of Issue `#1791` (`AC #8` and `AC #9`) on branch `fix/issue-1791-repair-projection-outcomes-and-tests` targeting `release/2026-12-12`.

## Executed prompt snapshot

- File: `14-ai-development/work-items/AID-2027-1095/prompt-v1.md`
- SHA-256: `ca60f59ce89d7eeeb066f9b685ba00eb590356cca6116115a2ebc56da55771c2`
- Size (bytes): `1337`
- Git blob SHA: `ee9e9fa9d7d2dd65137894ed8a84a9e56c0d5fd9`
- Provenance: `NOT_VERIFIED` (`prompt_status: RECONSTRUCTED_NOT_FROZEN`; `implementing_ai_session: NOT_AVAILABLE`; `session_reference_status: NOT_RECORDED`; `prompt-v1.md` is a reconstructed summary snapshot, not a frozen verbatim raw execution transcript)

## Scope and verification

- Target issue: `#1791`
- Branch: `fix/issue-1791-repair-projection-outcomes-and-tests`
- Initial execution baseline: `release/2026-12-12` (`f94672bc821368861de3e97bbacef293c9b67efd`)
- Current PR verification baseline: `release/2026-12-13` (`858b0ca823d97bb715ff71c214cf31b658b41359`)
- Changed code/test files (2 files):
  - `scripts/ci/claim_work_item.py`
  - `scripts/ci/test_work_item_claims.py`
- Independent cold-start reviews and Owner acceptance are not claimed by this Work Item record.

### Local validation command exit codes

| Command | Exit code |
| --- | --- |
| `python3 -m unittest scripts/ci/test_work_item_claims.py` | `0` (43/43 passed) |
| `python3 scripts/ci/check_test_reachability.py` | `0` |
| `python3 scripts/ci/check_repository_hygiene.py --base origin/release/2026-12-13 --head HEAD` | `0` |
| `python3 scripts/check_bilingual_docs.py` | `0` |
| `python3 scripts/ci/check_work_item_documentation_links.py --tree HEAD --baseline origin/release/2026-12-13` | `0` |
| `python3 -m scripts.governance.session_evidence.validate` | `0` |

## Actual AI input

Original raw implementing-session prompt payload was not recorded (`prompt_status: RECONSTRUCTED_NOT_FROZEN`, `implementing_ai_session: NOT_AVAILABLE`, `session_reference_status: NOT_RECORDED`, `executed_prompt_provenance: NOT_VERIFIED`). The reconstructed summary snapshot (`RECONSTRUCTED_NOT_FROZEN`) recorded in `14-ai-development/work-items/AID-2027-1095/prompt-v1.md` (`1337` bytes, SHA-256 `ca60f59ce89d7eeeb066f9b685ba00eb590356cca6116115a2ebc56da55771c2`) reads verbatim:

```text
# Executed Prompt Snapshot (AID-2027-1095 / Issue #1791)

Close the remaining two acceptance criteria gaps for Issue #1791 (`Add safe resume and reconciliation for partially registered work-item claims`) targeting `release/2026-12-12`:

1. AC #8 (Explicit success, conflict, and pending outcomes): In `scripts/ci/claim_work_item.py`, distinguish explicit A/B identity or projection conflicts (`Conflict`, exit code `3`, `ERROR: B_PROJECTION_CONFLICT`, `OUTCOME: CONFLICT`) from transient push retry exhaustion (`Incomplete`, exit code `2`, `ERROR: B_PROJECTION_PENDING`, `OUTCOME: PENDING`) and success (`exit 0`, `OUTCOME: SUCCESS`) without breaking existing callers.
2. AC #9 (Automated regression tests): Add real bare-git-repo `--repair-projection` regression tests in `scripts/ci/test_work_item_claims.py` covering (a) interrupted A-written / B-missing recovery with dual-authority verification, (b) repeated `--repair-projection` idempotency, (c) explicit fail-closed `CONFLICT` on A/B SHA mismatch, duplicate B rows, and PR mismatch without misreporting `PENDING`, (d) transient push failure exhaustion reporting `PENDING`, and (e) already-complete claim idempotent no-op.
3. Register 1-to-1 Work Item `AID-2027-1095` and verify all local tests and governance gates return exit 0 before opening a PR against `release/2026-12-12`.
```

## AI-visible output

```text
Updated scripts/ci/claim_work_item.py to distinguish Conflict (exit 3, ERROR: B_PROJECTION_CONFLICT, OUTCOME: CONFLICT)
from Incomplete/pending (exit 2, ERROR: B_PROJECTION_PENDING, OUTCOME: PENDING) and SUCCESS (exit 0, OUTCOME: SUCCESS);
added 7 real bare-git-repo --repair-projection regression tests to scripts/ci/test_work_item_claims.py (43/43 passing);
claimed AID-2027-1095 and registered 14-ai-development/work-items/AID-2027-1095/{manifest.yaml,prompt-v1.md,session-evidence.md};
verified all local unit tests and governance/hygiene/bilingual/reachability/session-evidence validators exit 0.
```
