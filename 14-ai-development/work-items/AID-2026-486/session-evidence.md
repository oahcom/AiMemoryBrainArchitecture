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
      last_verification_note: "Contains the observed PR #1852 local command outputs supplied for this record; successful new-ID claim and projection have not yet been verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Session Evidence — AID-2026-486

## Session role / use case

The AI session acted as the implementation engineer for Issue #1772 and PR
#1852 in `oahcom/AiMemoryBrainArchitecture`. The implementation branch was
`fix/1772-preflight-base-ownership`, at
`badd538ca17d094a6a3f2182a4f885b1cf53dee8`, rebased onto
`origin/main` at `15132adb903f9c13bb71a88176eff60684600a4f`. The session
concerned offline PR-body work-item ownership preflight and its alignment with
the authoritative claim checker. This evidence records the commands and
results supplied for the PR #1852 local reproduction; it does not assert that
the replacement AID claim or B projection has been created.

## Actual AI input

The task required the preflight to use the selected base-tree manifest as D,
the local remote-tracking A claim snapshot as A, and the rebuildable B
projection only as a non-authoritative cache. It prohibited modifying the
authoritative claim checker, claim writer, claim protocol, uniqueness checker,
workflow definitions, required checks, branch protection, or remote behavior.
It required fail-closed handling of an unreadable base ref or incomplete A
record, preservation of PR-number binding semantics, and regression coverage
for B-only, A-over-B, D-and-A collision, and base-owned-without-A cases.

The PR #1852 reproduction input supplied the exact local commands and their
observed outputs for the uniqueness check, session-evidence validator, and
owner-governance traceability advisory. It also supplied the relevant A claim
fields for AID-2026-485 and the protocol restriction that create-only claims
must not be manually rewritten to manufacture PR ownership.

## AI-visible output

This session's visible output records the three local checks actually executed
for PR #1852. Each result is recorded with its observed exit status; no
successful claim creation, projection, or final CI result is inferred.

**1. Work-item uniqueness check**

Command:

```text
python -X utf8 scripts/ci/check_work_item_uniqueness.py --base refs/remotes/origin/main --head badd538ca17d094a6a3f2182a4f885b1cf53dee8 --registry-ref refs/remotes/origin/work-item-claims --remote origin --pull-request 1852 --repository oahcom/AiMemoryBrainArchitecture
```

Observed result: exit 1.

```text
VIOLATION: WORK_ITEM_PROJECTION_INCOMPLETE AID-2026-485 holds refs/heads/aid-claims/AID-2026-485 but has no row in refs/remotes/origin/work-item-claims (f0eb248e07709149fe532865e6e866e0e7c64991); the A claim was never projected into the ledger, so the allocation is not READY
WORK-ITEM UNIQUENESS: VIOLATION (base=15132adb903f9c13bb71a88176eff60684600a4f head=badd538ca17d094a6a3f2182a4f885b1cf53dee8 candidate_ids=249 target_ids=248 introduced=1 shared=248 duplicate_declarations=0 claim_refs=81 registry=refs/remotes/origin/work-item-claims (f0eb248e07709149fe532865e6e866e0e7c64991) historical_reserved=0)
```

**2. Session evidence validator**

Command:

```text
python -X utf8 -m scripts.governance.session_evidence.validate
```

Environment:

```text
GITHUB_REPOSITORY=oahcom/AiMemoryBrainArchitecture
GITHUB_EVENT_NAME=pull_request
PR_NUMBER=1852
AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC=<current UTC at execution>
```

Observed result: exit 1.

```text
MISSING: 14-ai-development/work-items/AID-2026-485/session-evidence.md: empty section AI-visible output
```

**3. Owner governance traceability advisory**

Command:

```text
python -X utf8 scripts/ci/check_owner_governance_traceability.py --baseline scripts/ci/baselines/owner-governance-traceability.txt
```

Observed result: exit 1.

The reported NEW paths were the AID-2026-490 evidence, prompt-v1, and session-evidence files, plus the three `reports/262-*` files. The supplied inspection confirmed that all these paths exist in the `origin/main` tree but are absent from the baseline file. The job was identified as advisory.

## Execution boundary

The implementation scope is limited to `scripts/ci/precheck_pr_body.py` and
`scripts/ci/test_precheck_pr_body.py` (repository path:
`scripts/ci/test_precheck_pr_body.py`), together with this work-item's
documentation and the corresponding INDEX entry. The reported local
reproductions did not establish that the authoritative checker, uniqueness
checker, claim writer, claim protocol, workflows, required checks, branch
protection, or remote behavior were modified. No successful new-ID claim,
B projection, final PR CI result, independent review, Owner acceptance, or
merge is recorded here.
