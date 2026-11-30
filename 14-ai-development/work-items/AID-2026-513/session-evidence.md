---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Coordinator-reported execution facts; the prompt snapshot is committed in the work-item directory with the recorded LF-normalized measurements. Independent verification and approval are not asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-513 Session Evidence

## Session role / use case

- Role: IMPLEMENTER
- Work item: AID-2026-513
- Pull request: #1835
- Branch: `fix/aid-2026-476-red-merges-report-only`
- Use case: Change the Audit red required merges workflow to report-only and use a rolling 24-hour reporting window.

## Actual AI input

- ChatGPT conversation reference: `6b0d8e41-93e0-83ec-8f1f-c1a1c95ea209`
- The executed prompt snapshot is committed as `14-ai-development/work-items/AID-2026-513/prompt-v1.md`.
- The committed prompt snapshot contains 54709 bytes and has SHA-256 `5384d4b700a019d55f0a91cdcc25e3422dcb6a27b2762d71183cb6cce1cb6e24`.
- The prompt snapshot is the executed prompt artifact after normalization under the repository's `*.md text eol=lf` rule.
- The prompt snapshot's repository blob identifier is `cd6c55edb95bc1903d3f3efc6aecbf76fed3fe26`.

## AI-visible output

- The raw ChatGPT reply was saved locally at `replies/reply-6b0d8e41-225727.md`; that local reply file is not recorded as a committed work-item artifact.
- The AI-assisted output covered the report-only behavior and rolling 24-hour reporting-window change in `.github/workflows/red-required-merges.yml`.
- The committed work-item artifacts include this session evidence file and `prompt-v1.md`.

## Execution boundary

- The coordinator reported executing the following command from `scripts/ci` using Windows PowerShell and Python 3.12.3:

  ```text
  python -m unittest test_check_red_required_merges.py test_failure_set_diff.py test_bind_gov_doc_001_input.py
  ```

- The coordinator reported: 99 tests ran, OK.
- The coordinator performed the local application and test execution. This record does not claim independent verification of those actions.
- Corrected-head CI, independent review and Owner acceptance are not asserted by this evidence record.
