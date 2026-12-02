---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "14-ai-development/session-evidence/PR-fix-claim-drift-baseline.md"
    zh-CN: "14-ai-development/session-evidence/PR-fix-claim-drift-baseline.zh-CN.md"
---

# Session Evidence — Claim Authority Drift Baseline

## 1. Task inputs

This work followed the S8-R15 and S8-R16 decisions.

- S8-R15 classified the seven confirmed A-side-only claim records as known projection losses and selected explicit drift baselines rather than fabricating B-side CLAIMED rows.
- S8-R15 classified AID-2026-791 as B_ONLY_ACTIVE after its A-side quarantine attestation had already been created. The selected disposition was a B_ONLY_ACTIVE baseline entry, not an unapproved B-side tombstone mutation.
- S8-R15 identified the AID-2026-701 terminal-projection binding report as a gate defect. PR binding comparison was restricted to non-tombstone B-side statuses while PROJECTED_TERMINAL remained reported.
- S8-R16 classified AID-2026-566 as another A_ONLY known projection loss and selected a baseline entry. No B-side CLAIMED record was fabricated.

## 2. AI-assisted work

AI assistance was used to analyze the supplied drift findings, formulate the S8-R15 and S8-R16 dispositions, prepare the code and test changes, prepare the baseline entries, and draft this evidence record and the pull request description.

The repository contributor applied and committed the changes. This record does not claim that AI independently executed repository commands or performed an independent review.

## 3. Changes

The drift change consists of three existing files and this new evidence file.

1. `scripts/ci/check_claim_authority_drift.py`
   - PR binding comparison skips B-side tombstone statuses.
   - PROJECTED_TERMINAL reporting remains in place.

2. `scripts/ci/test_check_claim_authority_drift.py`
   - Added `test_07b_terminal_projection_skips_pr_binding`.
   - Added `test_07c_active_binding_mismatch_still_fails`.

3. `scripts/ci/baselines/claim-authority-drift.txt`
   - Added the seven A_ONLY entries from S8-R15.
   - Added the B_ONLY_ACTIVE entry for AID-2026-791.
   - Added the A_ONLY entry for AID-2026-566.
   - The baseline file was reported as retaining CRLF line endings.

4. `14-ai-development/session-evidence/PR-fix-claim-drift-baseline.md`
   - This evidence file.

No A-side immutable claim record was rewritten. No B-side CLAIMED record was fabricated. No saga was replayed. No force push was performed as part of the described disposition.

## 4. Local verification

The following local test result was reported:

`python scripts/ci/test_check_claim_authority_drift.py`

Result:

`25/25 passed`

The following local drift-gate result was reported:

`python scripts/ci/check_claim_authority_drift.py --ledger-ref refs/remotes/origin/work-item-claims`

Output:

`claim authorities agree within policy: A=224 B=410 in_flight=6 baselined=44`

`CLAIM-AUTHORITY-DRIFT: PASS`

Exit code: `0`

These results are reported as local results. They are not represented as GitHub Actions results.

## 5. Outstanding work

- Remote CI results for the final pull-request Head have not been retrieved: `NOT_RUN`.
- An independent review has not been performed: `NOT_REVIEWED`.
- Accountable Owner acceptance has not been recorded: `NOT_RECORDED`.

This evidence record does not claim that the pull request has been merged, that remote CI has passed, that an independent review has approved the change, or that the domain Owner has accepted it.
