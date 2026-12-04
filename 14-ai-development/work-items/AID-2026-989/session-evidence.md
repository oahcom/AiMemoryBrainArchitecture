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
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session role / use case

Repair authoring session for AID-2026-989, the CLAIM-BIND-FIX lane. The session was given the measured
defect that `scripts/ci/bind_claim_to_pull_request.py` resolves the claim's recorded `issue_number` only
through `repository.issue(n)`, while the documented flow `claim_work_item_id.py claim --pull-request <N>`
stores a pull request number in that field. Every such claim therefore failed closed with `NOT_FOUND` and
could never be rebound. ChatGPT authored the fix and the tests in a fresh session; the coordinator applied
the files verbatim, ran the commands below and opened the draft pull request.

# Measured defect

The claim `AID-2026-963` records `issue_number: 2187` and `source_branch: fix/delegation-v2-staleness`.
`#2187` is a pull request, `#2363` is the pull request whose head is that branch and it is CLOSED and
unmerged, so the transfer rule in `check_work_item_claims.py` would authorise the move. The tool refused
before that rule was ever reached:

```text
$ python scripts/ci/bind_claim_to_pull_request.py --work-item-id AID-2026-963 --pull-request 2363 --issue 2187 --repository oahcom/AiMemoryBrainArchitecture --reason repro-red
ERROR: GitHub rejected the binding query for #2363: [{'type': 'NOT_FOUND', 'path': ['repository', 'issue'], 'locations': [{'line': 10, 'column': 5}], 'message': 'Could not resolve to an Issue with the number of 2187.'}]
EXITCODE=2

$ python scripts/ci/bind_claim_to_pull_request.py --work-item-id AID-2026-963 --pull-request 2363 --repository oahcom/AiMemoryBrainArchitecture --reason repro-red
ERROR: claim records issue #2187; --issue None does not match it
EXITCODE=2
```

# The repair

The recorded number is resolved as an Issue first. A null Issue, or a `NOT_FOUND` error whose path is
exactly `["repository", "issue"]`, falls back to `repository.pullRequest(n)`. The resolved number must equal
the recorded number; a pull-request result must additionally be the target pull request, and a number that
resolves to neither kind is refused. No other check moved: `BRANCH_MISMATCH`, the cross-repository refusal,
`ISSUE_NOT_LINKED_TO_PR`, the closed-unmerged transfer rule and the create-only event ref behave as before.

# What was verified, and what was not

Verified in this session: the pre-fix red run, the post-fix green run, the two real GitHub API invocations
recorded above and below, the transfer-authorization pair, and `py_compile`.

Not verified: exact-head CI, independent review, and Owner acceptance. They are recorded as pending in the
manifest rather than asserted here.

```text
$ python -m unittest scripts.ci.test_bind_claim_to_pull_request     # against the unmodified HEAD tool
Ran 26 tests ... FAILED (failures=4, errors=2)
EXITCODE=1

$ python -m unittest scripts.ci.test_bind_claim_to_pull_request     # against the fixed tool
Ran 26 tests in 0.029s
OK
EXITCODE=0

$ python -m unittest ...test_closed_unmerged_predecessor_hands_the_binding_on ...test_merged_predecessor_may_not_hand_the_binding_on
Ran 2 tests in 54.590s
OK
EXITCODE=0

$ python scripts/ci/bind_claim_to_pull_request.py --work-item-id AID-2026-963 --pull-request 2400 --issue 2187 --repository oahcom/AiMemoryBrainArchitecture --reason post-fix-resolution-probe
ERROR: BRANCH_MISMATCH: pull request #2400 head is 'test/delegation-v2-assertions', claim source_branch is 'fix/delegation-v2-staleness'
EXITCODE=2
```

The post-fix probe reached the branch check, which is the intended refusal for a target whose head is not
the claim's branch; it produced no write because the failure precedes the create-only event ref.

# Boundary

This work item rebinds nothing. The nine historical gaps 575/911/918/922/937/938/948/954/975 and the
`952` / `#2278` collision are untouched; the fix only makes a later rebind possible.
