---
document_metadata:
  domain: ai-development
  role: review-report
  steward: AI Development Governance Steward
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-466/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The migration was executed by the delegated operator and the local gates were run; CI, independent review and Owner acceptance remain unverified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: review-contract-migration-issue-1701
    canonical_scope_keywords:
      - "Issue #1701"
      - "Review contract migration"
      - "Frozen inventory retirement"
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Issue #1701 review-contract migration report

## 1. Purpose and scope

This report records the Issue #1701 review-contract migration in `oahcom/AiMemoryBrainArchitecture`. It distinguishes the historical frozen inventory, the findings remaining after parallel migrations on `main`, and the final state on this branch.

The migration repairs review metadata structure. It does not perform or attest to independent review. Migrated records without recorded independent review remain `PENDING`.

## 2. Repository and revision pins

- Tracking issue: `#1701`
- Work item: `AID-2026-466`
- Pull request: `#1818`
- Frozen inventory commit: `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`
- Initial measurement base: `58668e08f967b5a3190786e3840f5c9d3c1c5159`
- Final gate base: `3f4c0e1132fce8cf532a7c077c6556b736b537fe`
- Migration branch: `fix/1701-review-contract-migration`
- Landing head: `747a2a5876b733c02c5e9e71ddbe91af9e43aad7`

## 3. Three-state inventory

| State | Manifests in tree | Identities still real | Paths carrying findings |
|---|---:|---:|---:|
| Measurement base `58668e08f` (frozen issue inventory) | 223 | 1,137 | 177 |
| `origin/main` `b3a8e7f62` (after #1781 and #1825) | 233 | 1,111 | 151 |
| This branch head `747a2a587` | 234 | 0 | 0 |

The frozen inventory remains 1,137 identities. Pull requests #1781 and #1825 migrated 26 manifests before this branch merged, reducing the remaining findings to 1,111 identities across 151 manifests. This branch retired those remaining 1,111 identities. The final tree has zero findings.

## 4. Final accounting

| Measure | Final value |
|---|---:|
| Frozen historical identities | 1,137 |
| Retired by this branch | 1,111 |
| Preserved from main: manifests migrated by #1781 and #1825 | 26 |
| Remaining findings | 0 |
| Baseline identity lines | 0 |

The 26 manifests migrated on `main` are preserved and are not counted as migrations performed by this branch. The baseline file `scripts/ci/baselines/review-contract.txt` contains zero identity lines at the landing head.

## 5. Checker contract and migration semantics

The authoritative validator is `scripts/ci/check_repository_hygiene.py`. Its nine required review keys are:

- `required`
- `status`
- `implementation_identity`
- `reviewer_identity`
- `evidence_refs`
- `blocker_reason`
- `exception_ref`
- `reviewed_base_sha`
- `reviewed_head_sha`

The accepted statuses are `NOT_REQUIRED`, `PENDING`, `BLOCKED`, and `PASSED`, subject to the checker's status-specific invariants. The migration does not change the checker or weaken those invariants.

The branch's shape migration preserves historical review-node content as comments and supplies the required nine-key mapping for the 1,111 remaining identities. For items without recorded independent review, the mapping uses `required: true`, `status: PENDING`, `implementation_identity: NOT_RECORDED`, `reviewer_identity: NOT_RECORDED`, empty `evidence_refs`, and null blocker, exception, and reviewed-SHA fields.

The parallel migrations on `main` are preserved as merged, including their explicit `required: false`, `status: NOT_REQUIRED`, `implementation_identity: NOT_AVAILABLE`, and `reviewer_identity: NOT_ASSIGNED` values. This branch did not overwrite those 26 manifests or apply its generator output to them.

## 6. Parallel migration and claim residue

Pull request #1781 (`46e125cca`) migrated M0-01 review-contract debt, and pull request #1825 (`b3a8e7f62`) migrated M0-02 review-contract debt. Together they migrated 26 manifests before this branch merged the updated `main`.

During the GitHub REST API quota outage, this branch created `refs/heads/aid-claims/AID-2026-458` with `pull_request_number: null`. That unbound claim never authorized a pull request. The uniqueness checker rejected the identifier with `AID_ALREADY_CLAIMED` and `(pull request None)`. The create-only claim ref remains as an unbound tombstone; it authorizes nothing and blocks nothing in PR #1818.

This branch then claimed AID-2026-466 with PR binding:

- Claim ref: `refs/heads/aid-claims/AID-2026-466`
- Claim commit: `0230fbeee04b2486e90987acbbdb95327f69abb9`
- `pull_request_number`: `1818`
- Ledger: `work-item-claims` at `422fc0ff1`

Other identifiers taken by parallel sessions during the same window were AID-2026-444, AID-2026-452, AID-2026-457, AID-2026-460, AID-2026-462, AID-2026-463, AID-2026-464, and AID-2026-465.

## 7. Executed gate transcript

The following results were measured on pushed head `747a2a5876b733c02c5e9e71ddbe91af9e43aad7`, against base `3f4c0e1132fce8cf532a7c077c6556b736b537fe`:

```text
check_line_endings.py                                  2504 files, 0 violations, rc 0
check_manifest_parse.py .                              235 manifests, 235 parsed, 0 failed, rc 0
check_repository_hygiene.py --base 3f4c0e11 --head 747a2a587
    review_contract_base_findings=1111  head_findings=0
    new_findings=0  baseline_growth=0  violation_count=0
    index membership directories=245 linked=245
    rc 0
check_session_identity.py --preflight --base-ref origin/main
    PASS, 0 violations
check_work_item_claims.py --pull-request 1818
    PASS, violations=0
check_work_item_uniqueness.py --pull-request 1818 --remote origin
    PASS, introduced=1 shared=234 duplicate_declarations=0 historical_reserved=0
precheck_pr_body.py --work-item AID-2026-466 --pull-request 1818
    PASS
```

`check_work_item_manifest_schema.py` and `check_work_item_documentation_links.py` were last run one merge earlier and were clean (`new regressions: 0`, `violations: 0`). They were not rerun after the final two merges.

## 8. Source locations

- `scripts/ci/baselines/review-contract.txt`
- `scripts/ci/check_repository_hygiene.py`
- `scripts/ci/migrate_review_contract.py`
- `scripts/ci/tests/test_migrate_review_contract.py`
- `14-ai-development/work-items/AID-2026-466/manifest.yaml`
- `14-ai-development/work-items/AID-2026-466/evidence.md`
- `14-ai-development/work-items/AID-2026-466/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-466/session-evidence.md`
- `14-ai-development/reports/review-contract-migration-report.md`

## 9. Post-merge amendment (2026-12-01)

The branch was merged with `origin/main` before landing, and the review contract was tightened in the same change. The measurements above were taken at the pre-merge head `747a2a587`; the landing tree retires the identity set of the then-current `main` instead (1,095 identities over 135 manifests), with the same outcome: `review_contract_head_findings=0`, `new_findings=0`, `baseline_growth=0`, `violation_count=0`.

Three corrections were applied on top of the original migration:

1. **One identity vocabulary.** `implementation_identity` records `NOT_AVAILABLE` and `reviewer_identity` records `NOT_ASSIGNED`; the retired literal `NOT_RECORDED` is no longer emitted anywhere in the tree. The earlier draft used `NOT_RECORDED` for both fields, which the gate could not distinguish from a real identity name.
2. **The gate reads the field.** `check_repository_hygiene.py` now rejects the retired literal and the other field's sentinel in every status, and rejects `NOT_ASSIGNED`, `NOT_AVAILABLE`, `NOT_RECORDED` and the invalid marker as identities under `PASSED`.
3. **Evidence and SHAs are resolved, not parsed.** `evidence_refs` entries must resolve to a blob in the reviewed tree, or to a `pull`/`issues`/`commit` URL under this repository; a review SHA must resolve to a real commit object. Text that merely looks like a reference is a violation.

Consequence for the record: the claim in the earlier draft that the change carries "no checker change" no longer holds. The checker and its tests are part of this change, and they are what keeps the retired literal from returning.
