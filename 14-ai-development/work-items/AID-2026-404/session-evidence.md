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
      last_verification_note: "Session identity was supplied for this record; prompt snapshot is reconstructed and its original transmission provenance is not verified. Execution measurements are recorded as operator-reported."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Session Evidence — AID-2026-404

## Session role / use case

- Role: IMPLEMENTER.
- Use case: implement the #1626 historical Issue declaration exception and add regression coverage for historical and post-policy Issue mappings.

## Actual AI input

The prompt snapshot at `14-ai-development/work-items/AID-2026-404/prompt-v1.md` is a reconstructed, publishable representation of the task instructions.

It is not the original platform-transmitted prompt bytes, a verbatim transport capture, or an independently verified transcript. Its recorded SHA-256 and byte count identify the reconstructed file only. Prompt provenance remains `NOT_VERIFIED`.

## AI-visible output

The AI session produced the adjudicated validator-function replacement, the corrected post-policy fixture-test body, and the four-case `test_gate_stability.py` regression suite.

This is a description of the requested and authored work products, not a verbatim transcript of the AI-visible output.

## Implementing session

The implementing session identity recorded for this work is:

```yaml
implementing_ai_session: 6b0bcafb-ac98-83ea-a272-826140268a91
```

The session identity is recorded as supplied. This document does not claim independent verification of the platform session transcript.

## Work-item identity correction

The work was initially packaged under the provisional label AID-2026-402. That label was withdrawn because the claim ledger on `refs/heads/work-item-claims` already contained a CLAIMED record assigning AID-2026-402 to PR #1610.

The operator reported AID-2026-403 in use by PR #1629 and AID-2026-406 manually claimed. AID-2026-404 was reported free in both the work-item tree and claim ledger. The package is therefore re-registered as AID-2026-404. The underlying implementation scope and Issue #1626 reference are unchanged.

## Execution-side work and measurements

The execution side performed the Git operations and test runs. The implementing session's recorded outputs are not represented here as a complete raw transcript.

The operator reports the following initial package measurements:

- `python scripts/ci/check_manifest_parse.py`: 189 manifests found, 189 parsed, 0 failed.
- `python scripts/ci/check_manifest_blob_pins.py --commit HEAD`: 360 pins, 360 ok, 0 mismatch, 0 path_missing, 0 unbound.
- `python -m unittest tests.session_evidence.test_validate tests.session_evidence.test_gate_stability`: Ran 104 tests, OK.

The initial CI failure for PR #1641 reported:
- AID-2026-402 was already claimed by PR #1610.
- `base_commit_sha` was missing.
- Two documentation entries used the unsupported relationship value `test`.
- The work item had no INDEX row.

These failures concern work-item registration and traceability metadata. The operator supplied the corrections recorded in the re-registered AID-2026-404 package.

No successful CI rerun after these corrections is asserted by this evidence record. No merge, independent review, or Owner acceptance is claimed.

## Scope boundary

The implementation remains limited to the #1626 Issue declaration validation behavior and its focused tests.

The separate #1595 PR-commit path-attribution change is not included. Declaration syntax, mapping parsing, Related Issues set equality, head-tree evidence validation, manifest bidirectional consistency, blob-pin behavior, workflows, branch protection, and CI topology were not changed by this work item.
