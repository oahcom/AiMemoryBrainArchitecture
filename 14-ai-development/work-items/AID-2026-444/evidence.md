---
document_metadata:
  domain: ai-development
  role: work-item-evidence
  steward: AI Development Governance Steward
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-444/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Contains supplied pre-migration measurements and reproducible execution commands. Migration and verification have not yet been executed by the delegated operator."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Evidence — AID-2026-444

## 1. Repository and source pins

Repository: `oahcom/AiMemoryBrainArchitecture`

Base branch: `main`

Measured base:

`58668e08f967b5a3190786e3840f5c9d3c1c5159`

Review-contract freeze commit:

`9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`

Issue: #1701

## 2. Measured inventory

The following are supplied measurements against the measured base, not
claims of post-migration execution.

| Measurement | Count |
|---|---:|
| Work-item manifests | 223 |
| Frozen review-contract identities | 1,137 |
| Identities still real | 1,137 |
| Stale identities | 0 |
| Unrecorded new findings | 0 |
| Affected manifests | 177 |
| Already-compliant manifests | 46 |
| Initial migration completion | 0/1,137 |

## 3. Cohort measurements

| Cohort | Finding shape | Count |
|---|---|---:|
| M0 | REVIEW_NODE_MISSING | 66 |
| M1 | Bare scalar `review: PENDING` | 6 |
| M2 | REVIEW_STRUCTURE_INVALID | 28 |
| M3 | Partial nine-key nodes and associated invalid fields | 77 |
| M4 | Already compliant | 46 |
| Total | All work-item manifests | 223 |

The 177 affected manifests comprise M0 through M3.

## 4. Violation distribution

| Violation | Count |
|---|---:|
| REVIEW_FIELD_MISSING_BLOCKER_REASON | 105 |
| REVIEW_FIELD_MISSING_REVIEWER_IDENTITY | 105 |
| REVIEW_FIELD_MISSING_EVIDENCE_REFS | 105 |
| REVIEW_FIELD_MISSING_REVIEWED_BASE_SHA | 105 |
| REVIEW_FIELD_MISSING_EXCEPTION_REF | 105 |
| REVIEW_FIELD_MISSING_IMPLEMENTATION_IDENTITY | 105 |
| REVIEW_FIELD_MISSING_REQUIRED | 105 |
| REVIEW_FIELD_MISSING_REVIEWED_HEAD_SHA | 104 |
| REVIEW_STATUS_INVALID | 104 |
| REVIEW_FIELD_UNKNOWN | 94 |
| REVIEW_NODE_MISSING | 66 |
| REVIEW_STRUCTURE_INVALID | 28 |
| REVIEW_NODE_NOT_MAPPING | 6 |
| Total | 1,137 |

## 5. Source locations

- `scripts/ci/check_repository_hygiene.py:1106-1107` — baseline path and taxonomy version.
- `scripts/ci/check_repository_hygiene.py:1123-1126` — freeze commit and frozen finding count.
- `scripts/ci/check_repository_hygiene.py:1127-1137` — nine required fields.
- `scripts/ci/check_repository_hygiene.py:1138-1143` — permitted statuses.
- `scripts/ci/check_repository_hygiene.py:1308` — review violation scanner.
- `scripts/ci/check_repository_hygiene.py:1525-1549` — review state invariants.
- `scripts/ci/check_repository_hygiene.py:1732-1754` — review baseline ratchet.
- `scripts/ci/check_repository_hygiene.py:1964-2004` — baseline bootstrap writer.
- `scripts/ci/tests/test_review_contract_baseline.py:27-38` — canonical compliant node.
- `scripts/ci/autofill_work_item_manifests.py:362` — review appears only in proposal-tool prose, not as a migration implementation.

## 6. Additional measured facts

- No affected manifest has multiple `review:` declarations.
- No affected manifest has a tab character inside its review block.
- `AID-2026-287` has no final newline.
- `AID-2026-293` has no final newline.
- These two manifests require final-LF normalization in addition to review-node repair.
- No other affected manifest requires a change outside the review-node block according to the supplied measurement.
- The 177-path inventory is supplied separately by the executor in `paths.txt`.

## 7. Reproducible execution commands

From the repository root, with the executor-provided path list:
