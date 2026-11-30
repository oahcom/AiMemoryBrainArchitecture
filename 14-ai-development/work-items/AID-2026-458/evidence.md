---
document_metadata:
  domain: ai-development
  role: work-record
  steward: AI Development Governance Steward
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-458/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The migration was executed by the delegated operator and the local gates were run; CI, independent review and Owner acceptance remain unverified."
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

# Review-contract migration execution evidence

## 1. Purpose

This record captures measured evidence for the Issue #1701 review-contract migration. It distinguishes the frozen pre-migration inventory from the post-migration tree and records the commands, outputs, and gates actually executed.

## 2. Scope and pinned inputs

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Work item: `AID-2026-458`
- Tracking issue: `#1701`
- Initial inventory baseline commit: `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`
- Initial measured base: `58668e08f967b5a3190786e3840f5c9d3c1c5159`
- Post-merge base incorporated into the branch: `f21a82040`
- Hygiene checker: `scripts/ci/check_repository_hygiene.py`
- Migration generator: `scripts/ci/migrate_review_contract.py`
- Migration tests: `scripts/ci/tests/test_migrate_review_contract.py`

## 3. Frozen pre-migration inventory

The frozen review-contract baseline contained 1,137 identity lines across 177 affected manifests. The initial work-item tree contained 223 manifests; 46 were already compliant and were required to remain byte-identical.

| Measure | Pre-migration value |
|---|---:|
| Work-item manifests | 223 |
| Frozen violation identities | 1,137 |
| Affected manifests | 177 |
| Previously compliant manifests | 46 |
| Stale baseline identities | 0 |
| New findings outside the frozen inventory | 0 |

The baseline contained six header lines followed by 1,137 identity lines. The inventory was frozen at `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`.

### 3.1 Cohort inventory

| Cohort | Description | Manifests |
|---|---|---:|
| M0 | Missing review node | 66 |
| M1 | Bare scalar `review: PENDING` | 6 |
| M2 | Invalid review structure | 28 |
| M3 | Partial nine-key review node | 77 |
| M4 | Already compliant | 46 |
| **Total** | | **223** |

### 3.2 Frozen violation-code distribution

| Violation code | Identity count |
|---|---:|
| `REVIEW_FIELD_MISSING:blocker_reason` | 105 |
| `REVIEW_FIELD_MISSING:reviewer_identity` | 105 |
| `REVIEW_FIELD_MISSING:evidence_refs` | 105 |
| `REVIEW_FIELD_MISSING:reviewed_base_sha` | 105 |
| `REVIEW_FIELD_MISSING:exception_ref` | 105 |
| `REVIEW_FIELD_MISSING:implementation_identity` | 105 |
| `REVIEW_FIELD_MISSING:required` | 105 |
| `REVIEW_FIELD_MISSING:reviewed_head_sha` | 104 |
| `REVIEW_STATUS_INVALID` | 104 |
| `REVIEW_FIELD_UNKNOWN` | 94 |
| `REVIEW_NODE_MISSING` | 66 |
| `REVIEW_STRUCTURE_INVALID` | 28 |
| `REVIEW_NODE_NOT_MAPPING` | 6 |
| **Total** | **1,137** |

## 4. Migration semantics

The migration changes review-node shape only. It does not assert that an independent review occurred, does not manufacture reviewer or implementation identities, and does not convert historical records into approvals.

Every migrated item without recorded independent review has the nine-key review mapping with `required: true`, `status: PENDING`, `implementation_identity: NOT_RECORDED`, `reviewer_identity: NOT_RECORDED`, empty `evidence_refs`, and null blocker, exception, and reviewed-SHA fields. Historical review-node content is retained as comments. All 177 migrated items remain `PENDING`.

The 46 manifests already compliant before migration were preserved byte-identically. The only files whose changes outside review-node content were permitted were `AID-2026-287/manifest.yaml` and `AID-2026-293/manifest.yaml`, each normalized to a final LF.

## 5. Baseline and checker contract

The checker remains authoritative: `scripts/ci/check_repository_hygiene.py`. Its nine required review keys are `required`, `status`, `implementation_identity`, `reviewer_identity`, `evidence_refs`, `blocker_reason`, `exception_ref`, `reviewed_base_sha`, and `reviewed_head_sha`.

The migration regenerated `scripts/ci/baselines/review-contract.txt` from the frozen six-line header and zero identity lines. The resulting file is 410 bytes, contains six LF-terminated lines, has zero identity lines, and ends with a newline. The baseline diff reports 1,137 deletions and no additions.

## 6. Migration tests

The migration test module is `scripts/ci/tests/test_migrate_review_contract.py`. It exercises migration behavior, preservation of legacy content, idempotency, byte-identical handling of already-compliant input, and repository-level review-node invariants.

The executed test command and result are recorded in Section 7. The final run completed 11 tests successfully.

## 7. Executed migration and gate results

The following commands were executed on the branch:

