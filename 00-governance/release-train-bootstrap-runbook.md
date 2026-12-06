---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: guide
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
      last_verified_date: null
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
    normative_status: Normative
---

# Release Train Engine Bootstrap and Break-Glass Runbook

**Status:** Draft pending governance approval

**Scope:** Issue #2856; release-train engine bootstrap and emergency
recovery only.

## 1. Purpose and security boundary

The production release-train service runs daily at 22:00 CST (UTC+8)
from `origin/main`.

The daily development and release workflow normally follows:

`release/YYYY-MM-DD -> required checks and approvals -> 22:00 CST train -> main`

This creates a bootstrap dependency when a required engine repair exists
on the release branch but not on main. The production service continues
executing the old main engine, which may be incapable of promoting the
repair that would replace it.

This document defines a narrowly scoped emergency exception. It does
not authorize general release bypasses, business-code promotion, relaxed
branch protection, or unreviewed execution.

The engine scope is exactly:

- `scripts/ci/release_train.py`
- `scripts/ci/release_train_integration.py`
- `scripts/ci/release_approval.py`

The scope is deliberately explicit. A wildcard such as
`scripts/ci/release_train*.py` is not an authorization boundary.

## 2. Engine Bootstrap Break-Glass approval

### 2.1 Eligibility

Break-Glass may be considered only when all of the following are true:

1. A release-blocking P0 engine defect prevents the ordinary release
   train from promoting the engine repair.
2. The proposed commit modifies only the approved engine file set,
   together with strictly necessary tests or governance evidence.
3. The proposed commit has a stable, independently verified full Git
   commit SHA.
4. The ordinary release route has been shown to be unable to resolve
   the bootstrap dependency safely.

An operational inconvenience, delayed business feature, failing
non-engine PR, or preference for an earlier deployment is not
sufficient justification.

### 2.2 Four mandatory approval conditions

All four conditions are conjunctive. Missing even one condition
means Break-Glass is prohibited.

**Condition 1 — 2/2 independent reviews**

Two independent reviewers must each review the exact candidate commit.

Both reviews must:

- Be conducted in independent sessions.
- Identify the exact full commit SHA.
- Examine the engine changes and relevant regression tests.
- Explicitly approve the same candidate SHA.
- Disclose any shared authorship, delegated role, or conflict that
  would undermine independence.

An author reviewing their own implementation in another role within
the same session does not count.

**Condition 2 — Full CI green**

All required and applicable CI checks must pass against the exact
candidate commit SHA.

The evidence must identify:

- Commit SHA.
- Workflow and run identifiers.
- Check conclusions.
- Required-context results.
- Any applicable security and regression checks.

A passing result from an earlier commit, another PR, or a different
branch is not acceptable.

No skipped, pending, failed, or unavailable required check may be
represented as green.

**Condition 3 — Explicit repository-owner signature**

The repository owner must explicitly authorize the exception.

The authorization must state:

- Issue and PR identifiers.
- Exact candidate commit SHA.
- Reason for bypassing the ordinary release route.
- Approved engine paths.
- The one-time execution scope.
- Approval timestamp.
- The identity of the approving repository owner.

Silence, emoji reactions, implied consent, delegated implementation,
or a general approval of the release train do not constitute this
signature.

**Condition 4 — One controlled execution command**

The owner-approved execution command must be recorded verbatim in
the authorization record.

The operator must:

- Verify the command's target SHA before execution.
- Verify that the command targets only the approved engine commit.
- Execute it exactly once.
- Record its result and execution timestamp.
- Verify the resulting main commit afterward.

No command may accept an arbitrary PR head, arbitrary branch, or
unreviewed tree as a substitute for the approved SHA.

A retry requires a new authorization unless the original record
explicitly defines a safe, idempotent retry for the same SHA.

### 2.3 Prohibited shortcuts

The following are prohibited:

- Directly pushing an unreviewed branch to main.
- Using a PR head branch as an implicit authorization.
- Treating one reviewer plus an AI-generated second opinion as 2/2.
- Reusing CI results from another commit.
- Skipping owner approval because the issue is labelled P0.
- Expanding the allowed file set during execution.
- Executing an authorization against a different SHA.
- Converting a one-time exception into a permanent release path.

## 3. Audit and authorization boundary

Every Break-Glass authorization is single-commit and non-transferable.

The authorization is valid for exactly one full commit SHA.

It does not automatically authorize:

- A parent commit.
- A child commit.
- A rebased commit.
- A cherry-picked commit with a different SHA.
- A subsequent repair.
- A second execution.
- A different repository or branch.

The audit record must contain:

1. Issue and PR links.
2. The full approved commit SHA.
3. Both independent reviewer identities and approvals.
4. Exact-head CI workflow/run references.
5. Repository-owner identity and explicit signature.
6. Approval timestamp.
7. The verbatim one-time command.
8. Operator identity and execution timestamp.
9. Command result and post-execution main SHA.

The record must be retained in the relevant GitHub PR or Issue
conversation. The repository work-item evidence must reference the
same record.

Authorization cannot be delegated or transferred. A replacement
operator must obtain a new explicit authorization.

If any evidence is missing, ambiguous, or inconsistent, execution
must stop.

## 4. Anti-privilege-escalation red lines

The existing security isolation of `run_from_main.sh` for ordinary
business PRs MUST NOT change.

In particular:

- Ordinary business PRs continue to receive no direct production
  execution privilege.
- Ordinary business changes continue through the normal release
  branch and approval process.
- No PR-controlled script may acquire production credentials merely
  by being included in a release branch.
- No generic branch-head execution mechanism may be introduced.
- Break-Glass applies only to the three explicitly listed engine files.
- Tests and governance records do not become production execution
  permissions.

Any modification that expands `ENGINE_FILES` is itself an engine
change and must undergo the same review, CI, owner authorization,
and audit requirements.

A change to the engine-file allowlist must never silently expand the
scope of an existing authorization.

## 5. T-60-minute engine drift preflight

### 5.1 Schedule

At 21:00 CST every release day, execute:

```bash
python3 scripts/ci/check_release_train_drift.py \
  --base-ref origin/main \
  --release-ref release/YYYY-MM-DD
