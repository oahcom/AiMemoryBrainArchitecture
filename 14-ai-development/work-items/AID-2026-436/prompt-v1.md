---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "AID-2026-436 prompt snapshot; RECORDED_NOT_FROZEN"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt snapshot of the task input; local test results are recorded in the manifest, independent review is not claimed."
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
    canonical_scope: "AID-2026-436 prompt snapshot"
    canonical_scope_id: "ai-development/aid-2026-436-prompt"
    canonical_scope_keywords:
      - prompt
      - work-item
      - claim-authority
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Task input — AID-2026-436

## Repository and work-item context

Repository: `oahcom/AiMemoryBrainArchitecture`

Work item: `AID-2026-436`

Class: `CI/GOVERNANCE`

Risk: `R1`

Base branch: `main`

Base commit: `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`

## Observed defect

`GOV-DOC-002 metadata checks` is red on six open pull requests. Two of them are
work-item id registration failures, and the two failures are different halves of
the same gap:

- `#1685`: `VIOLATION: WORK_ITEM_ID_UNREGISTERED AID-2026-427 ... has no claim
  in refs/remotes/origin/work-item-claims`. The same pull request also fails
  `Work item ID claim`, so neither authority holds the id.
- `#1724`: `VIOLATION: AID-2026-431 is already CLAIMED in the claim ledger by
  pull request 1685`. The id was taken by another pull request and there is no
  documented release or renumbering path.

The repository carries two registration authorities that no single command
writes:

| Authority | Carrier | Reader | Writer |
|---|---|---|---|
| ① claim ref | `refs/heads/aid-claims/<AID>` plus `scripts/ci/aid-claims/records/<AID>.yaml` | `check_work_item_claims.py` | `scripts/ci/claim_work_item_id.py` |
| ② ledger | `refs/heads/work-item-claims` → `registry/work-item-claims.yaml` | `check_work_item_uniqueness.py --registry-ref` | `scripts/ci/claim_work_item.py` |

`precheck_pr_body.py` reads authority ② only, so a half registration passes the
local preflight and fails in CI.

## Decision question

Make a half registration impossible to mistake for a registration, without
weakening either gate and without touching another pull request's branch:

1. Provide one public registration entry that runs preflight, the create-only
   claim ref, the ledger update, and an agreement verdict, in that order.
2. Keep the two existing primitives as the atomic implementations; do not
   reimplement either atomic step.
3. Never delete a claim ref that already won the race. Repair is an idempotent
   resume that does not reallocate the id and does not reset the claim time.
4. Make the local preflight read both authorities, so a ledger entry alone is a
   local error rather than a CI surprise.

## Constraints

- `WORK_ITEM_ID_UNREGISTERED` stays blocking; no downgrade to a warning.
- No new exemptions, no baseline growth, no change to branch protection or to
  the required context list.
- `id_status: PROVISIONAL` in a manifest is not a substitute for registration.
- Only this work item's own branch is modified.

## Acceptance criteria

- `python scripts/ci/test_claim_authority.py` passes.
- `python -m unittest scripts.ci.test_precheck_pr_body` passes, including a case
  that fails on a ledger entry with no claim ref.
- `python scripts/check_document_management.py` reports no DM-01 violation for
  the files this work item adds.
- `python scripts/ci/check_work_item_claims.py` and
  `python scripts/ci/check_work_item_uniqueness.py` accept AID-2026-436.
