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
      last_verification_note: "Reconstructed task snapshot from the multi-turn implementation request. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-521 — task snapshot (reconstructed)

Repository: `oahcom/AiMemoryBrainArchitecture`

Pull request: #1857

Head branch: `fix/claim-null-pr-authorization`

## Assignment

Correct the work-item claim uniqueness checker so that a legacy B-ledger
projection row with a null `pull_request` binding can be recognized as owned
by the current pull request only through verified corresponding A-claim
evidence.

The B ledger remains part of the blocking evaluation. Do not bypass the B
projection check.

## Required authorization rules

1. A B-ledger row with a non-null `pull_request` binding is owned only by
   that exact pull-request number in the same repository.
2. A non-null B binding to another PR is authoritative. A source-branch match
   must never override it.
3. A null-bound B row may use the legacy projection fallback only when its
   reservation ref is exactly
   `refs/heads/aid-claims/<work_item_id>`.
4. The corresponding A record must exist and have status `CLAIMED`.
5. The A record must contain a `claim` mapping.
6. The A record's `pull_request_number` must be null or equal to the current
   pull-request number.
7. The A record's `source_branch` must be a non-empty string, must not equal
   `manual`, and must exactly match the current pull-request head ref.
8. Missing or malformed projection identity, missing A evidence, terminal A
   status, conflicting PR identity, missing or manual source branch, and
   mismatched branch evidence must fail closed.
9. Push events must not gain a source-branch fallback.
10. Merge-group handling must continue resolving the owning PR and supplying
    that PR's head ref.

## Implementation scope

Modify only the following existing implementation files:

- `scripts/ci/check_work_item_uniqueness.py`
- `scripts/ci/test_work_item_uniqueness.py`
- `.github/workflows/document-management.yml`

Add the work-item package:

- `14-ai-development/work-items/AID-2026-521/manifest.yaml`
- `14-ai-development/work-items/AID-2026-521/session-evidence.md`
- `14-ai-development/work-items/AID-2026-521/prompt-v1.md`

Register the work item in:

- `14-ai-development/work-items/INDEX.md`

## Regression requirements

Cover at least:

- A null-bound B projection with matching A source-branch evidence.
- A null-bound B projection with a mismatched source branch.
- Missing or empty A source branch.
- A manual A source branch.
- Missing A record.
- Terminal A record.
- Conflicting A pull-request binding.
- A B row explicitly bound to another PR, even if its branch matches.
- A null-bound B row whose reservation ref is not the exact A claim ref.
- Push handling without a pull-request identity.

Preserve existing tests for explicit PR ownership, repository identity,
post-merge behavior, terminal claims, and workflow event inputs.

## Verification and reporting constraints

Do not claim tests or CI passed unless their results were actually observed.
Distinguish coordinator-reported local test results from independent
re-execution and exact-head GitHub CI.

Do not change existing A claim records or B projection rows except by using
the repository's controlled claim-allocation tool for the newly assigned
work-item ID. Bind the new claim to PR #1857 and branch
`fix/claim-null-pr-authorization`.

Do not weaken workflow permissions, required contexts, claim allocation
authority, or unrelated governance rules.

No related Issue is associated with this work item. The manifest's
`session_evidence[].issue_refs` must therefore be an empty list.
