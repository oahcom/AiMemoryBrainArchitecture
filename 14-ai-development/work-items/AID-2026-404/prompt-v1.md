---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-28"
      last_verification_note: "Reconstructed task snapshot; not the original platform-transmitted bytes."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-404 — Stabilize historical Issue declaration validation

## Reconstruction and provenance

This file is a reconstructed, publishable representation of the task prompt. It is not the original platform transmission, a raw conversation export, or proof of the exact bytes delivered to the implementing session. Its digest and byte count identify this reconstructed file only. Prompt provenance remains `NOT_VERIFIED`.

## Repository and work item

Repository: `oahcom/AiMemoryBrainArchitecture`

Work item: `AID-2026-404`

Tracking issue: `#1626`

The maximum AID number on `main` at task creation was reported as 401. The provisional label AID-2026-402 was withdrawn because the claim ledger already assigned AID-2026-402 to PR #1610. Register this work item as AID-2026-404.

## Objective

Fix retroactive validation of Issue declarations. A historical Issue may have been edited after the policy effective date, so its current body must not be used to invalidate a previously accepted `LEGACY_UNDECLARED` mapping. The exception is narrow: `LEGACY_UNDECLARED` is accepted only when `issue.is_historical` is true and the mapping row's reference list is empty (`N/A`). A post-policy Issue must not use this exception. Existing declaration parsing and all unrelated validation rules remain unchanged.

## Required implementation

1. Replace `check_03_issue_policy_declarations` in `scripts/governance/session_evidence/validate.py` with the adjudicated implementation:
   - Parse the Issue declaration using `_parse_issue_declaration`.
   - For `LEGACY_UNDECLARED`, require both a historical Issue and empty `row_refs`; otherwise raise `ValidationError`.
   - For a non-legacy mapping, retain the existing handling of missing declarations, historical Issue requirements, and status comparison.
   - Do not broaden the exemption to new Issues or non-empty references.

2. Replace `test_rejects_legacy_undeclared_for_post_policy_issue` in `tests/session_evidence/test_validate.py` with a fixture that passes `issue_created="2100-01-01T00:00:00Z"` to `make_valid_world`. The fixture effective boundary is `2099-01-01T00:00:00Z`, so this constructs a post-policy Issue. Keep the assertion that validator exit status is nonzero.

3. Add `tests/session_evidence/test_gate_stability.py` with four focused tests using `validate.IssueRecord`, `validate.parse_utc_timestamp`, `support.issue_url`, `support.ISSUE_BODY_YES`, `support.ISSUE_BODY_NO`, `support.ISSUE_BODY_UNDECLARED`, and `validate.check_03_issue_policy_declarations`:
   - Historical Issue, current body later filled with `YES`, mapping `LEGACY_UNDECLARED` and no references: PASS.
   - Post-policy Issue, mapping `LEGACY_UNDECLARED` and no references: FAIL.
   - Historical Issue, mapping `LEGACY_UNDECLARED` with a non-empty reference list: FAIL.
   - Historical Issue whose body declares `NO`, but mapping says `YES`: FAIL.
   Include `if __name__ == "__main__": unittest.main()`.

## Scope boundary

Only the validator function and its focused tests change. Do not include the separate #1595 PR-commit path-attribution work. Do not change declaration syntax, mapping parsing, Related Issues set equality, head-tree evidence validation, manifest bidirectional consistency, blob-pin behavior, workflows, branch protection, or CI topology.

## Supplied execution evidence and limitations

The operator reports that the execution side performed Git operations and ran `python -m unittest tests.session_evidence.test_validate` on the complete fixture tree. The measured run before correcting the post-policy fixture test was `Ran 100 tests` and `FAILED (failures=1, errors=4)`. The single failure was the old test named `test_rejects_legacy_undeclared_for_post_policy_issue`: its fixture Issue was actually historical. The four baseline errors were attributed to the archived fixture tree lacking `.github` templates and were also present on the unmodified baseline. Do not claim the suite is green, CI passed, or the change was merged.

## Completion and reporting constraints

Record the four focused regression cases. Report only measured results. Do not invent a commit, pull request, CI result, independent review, merge, or Owner acceptance. The implementation status may be recorded as `IMPLEMENTED`; PR and merge state remain pending/unrecorded until observed.
