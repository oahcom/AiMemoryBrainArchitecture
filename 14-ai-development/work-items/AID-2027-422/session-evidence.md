---
document_metadata:
  domain: ai-development
  role: work-record
  steward: NOT_ASSIGNED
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
        - "14-ai-development/work-items/AID-2027-422/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Records Option B exact-SHA exemption implementation for AID-2027-422; not Owner ratification."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "Informative worker-session provenance for AID-2027-422."
    canonical_scope_id: "ai-development/AID-2027-422-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "aid-2027-422"
      - "claim-invalid"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---
# Session Evidence

## Work item

AID-2027-422 — Option B exact-SHA baseline exemption for immutable broken `refs/heads/aid-claims/*` entries (`CLAIM_INVALID`) targeting `release/2026-12-10`.

## Session role / use case

AI-assisted implementation of exact-SHA baseline exemptions in `scripts/ci/baselines/aid-claim-orphan-refs.txt` and `scripts/ci/check_work_item_uniqueness.py`, unit tests in `scripts/ci/test_work_item_uniqueness.py`, plus 1-to-1 `AID-2027-422` registration.

## Session identity

implementing_ai_session: cd4b84e4-b9af-4831-b922-15ea5efe92a4

- `session_reference_status`: `RECORDED`.

## Actual AI input

- Initial prompt archived verbatim in `14-ai-development/work-items/AID-2027-422/prompt-v1.md` (SHA-256 `46f1f6c58863d0751bc9159e82c69ebb8cf590a7f60e2335aa92787744deb8b8`, 1489 bytes).
- Follow-up authorization for `AID-2027-902` (`f7ba1fe9e0fd1045f45d9ef6a8c825ac0e299bda`) archived verbatim in `14-ai-development/work-items/AID-2027-422/prompt-v2.md` (SHA-256 `15155f7451a248d057c3940a195654116cfb1ed670f52d25182a6ef1acb9c28b`, 984 bytes).

## AI-visible output

- Added exact 40-char tip SHAs for `AID-2027-171` (`0d1c772152abd62f31653935ac68a89414adcc31`), `AID-2027-172` (`6fa97de22dc43dd732334e9c682315a53b9a7335`), `AID-2027-210` (`0701f33f6528db08603a55f7c4b035bb9f123576`), `AID-2027-211` (`0701f33f6528db08603a55f7c4b035bb9f123576`), and `AID-2027-215` (`acf223d174a5894b200f029751b61f0e90e15177`) to `scripts/ci/baselines/aid-claim-orphan-refs.txt`.
- Added exact-SHA `LEGACY_LOWERCASE_CLAIMED_BASELINE` exemptions for `AID-2027-201` (`bcdc260a9e1281533e4cf3f8ca861bf27d926cb5`) and `AID-2027-902` (`f7ba1fe9e0fd1045f45d9ef6a8c825ac0e299bda`) in `scripts/ci/check_work_item_uniqueness.py`.
- Added `LegacyLowercaseClaimedBaselineTests` unit tests in `scripts/ci/test_work_item_uniqueness.py`.
- Verified `check_work_item_uniqueness.py` passes with `CLAIM_INVALID = 0` and exit code `0`.

## Verification boundary

Covers `scripts/ci/baselines/aid-claim-orphan-refs.txt`, `scripts/ci/check_work_item_uniqueness.py`, `scripts/ci/test_work_item_uniqueness.py`, and `14-ai-development/work-items/AID-2027-422/*`. Does not touch `crates/**`, `14-ai-development/work-items/INDEX.md`, or `main`.

## Acceptance and authority

Informative provenance record only. Does not constitute Owner ratification or merge authorization.

## Final disposition

- Disposition: IMPLEMENTED for `AID-2027-422`.
- Reviewer identity: `NOT_ASSIGNED`.
- Owner approval: `NOT_RECORDED`.
