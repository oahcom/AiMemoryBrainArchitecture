# Prompt v1 — PR #2824 Release Approval Prompt Corrections

> PROVENANCE: RECONSTRUCTED
>
> The complete original initiating prompt was not recoverable from the
> harvested session transcript. This document reconstructs the operative
> requirements from Issues #2819/#2820, the recovered follow-up requests,
> and the actual PR #2824 diff.
>
> Do not represent this document as a verbatim copy of the original
> initiating prompt.

## Repository and task

Repository: oahcom/AiMemoryBrainArchitecture

Base branch: main

Base commit:
40afc35eb83761aa0f64dac893198bb064542a49

Target issues:
- #2819
- #2820

Implement the release approval prompt corrections described below.

The change must remain narrowly scoped to the two issues.

## Issue #2819 — Daytime integration branch semantics

Correct the stale release approval prompt that describes every included
PR as remaining OPEN until Phase 2 promotion.

The current release model distinguishes:

1. Integrated PRs:
   - Already MERGED into release/YYYY-MM-DD.
   - Already subject to Phase 0 evidence audit.
   - Must not be rejected merely because their GitHub state is not OPEN.

2. Candidate PRs:
   - Remain OPEN on GitHub.
   - Are rehearsed through release-staging/YYYY-MM-DD.

Update build_owner_review_prompt in scripts/ci/release_approval.py.

Requirements:

- Introduce optional keyword-only integrated_prs.
- Introduce optional keyword-only candidate_prs.
- Preserve compatibility with existing callers.
- Normalize positive PR numbers.
- Preserve first-occurrence ordering.
- Reject invalid PR numbers.
- Reject overlap between integrated_prs and candidate_prs.
- Distinguish None (not classified) from an explicitly empty sequence.
- Do not infer individual PR state or classification without evidence.
- Apply the new classification explanation on the default caller path too.

## Main required status-check inventory

Load the exact main required status-check inventory from:

scripts/ci/config/main-required-contexts.json

Requirements:

- Prefer trusted_ref when supplied.
- Otherwise use the repository root inventory.
- Only a missing inventory may trigger the module-local fallback.
- Malformed JSON must fail closed.
- An invalid inventory structure must fail closed.
- An absent active inventory must fail closed.
- Empty or invalid contexts must fail closed.
- Do not let non-required checks become substitutes for required checks.
- Do not allow Repository hygiene or another non-required check to
  independently justify rejecting a release.
- Preserve the authority to reject genuine code, architecture, security
  or test defects in the assigned domain.
- Preserve rejected_prs reporting obligations.

Support an optional keyword-only required_status_checks argument.

Validate explicitly supplied required checks as a non-empty sequence
of non-empty strings.

Preserve compatibility with callers that do not supply the new argument.

Inventory selection must remain compatible with release_train.py:
- A single active inventory may omit effective_from.
- Multiple active inventories with valid effective_from values use
  the greatest effective_from value.
- Do not silently accept malformed or empty contexts.

Do not modify scripts/ci/release_train.py.

## Issue #2820 — Single-turn automated review

Add the section:

## Single-Turn Automated Release Train Mode Override

The release approval prompt is executed in a single-turn, stateless
automated Release Train Gate context.

Treat these supplied values as the authoritative review boundary:

- release_sha
- included_prs
- changed_files
- diff_summary

Requirements:

- Do not stop for clarification.
- Do not request additional human input.
- Do not output INPUTS REQUIRED.
- Review the available evidence within the assigned Owner authority.
- If evidence is genuinely missing, identify the exact missing evidence
  and its impact.
- Missing evidence must result in verdict REJECT, not a request for
  another interactive turn.
- Regardless of APPROVE or REJECT, always produce a valid
  AIMBA_RELEASE_APPROVAL block.
- The block must contain owner, release_sha, session_id, verdict,
  rejected_prs and summary.
- Preserve the right to reject genuine defects.
- Do not expand the authority of any Owner.

## Owner I bilingual prompt

Update:

14-ai-development/prompts/owners/I/owner-session-v2.md

Add the equivalent single-turn override in English and Chinese.

Preserve the original interactive-mode clarification rules for ordinary
interactive sessions.

The automated Release Train override applies only to the single-turn
automated review context.

Maintain semantic parity between the English and Chinese clauses.

Do not expand Owner I's security or governance authority.

## Regression tests

Add:

scripts/ci/test_release_approval_prompts.py

The regression tests must cover:

- Default integrated/candidate classification behavior.
- Explicit integrated and candidate PR lists.
- Empty and unspecified classification differences.
- Duplicate and overlapping PR validation.
- Exact required-check inventory.
- Non-required check isolation.
- Invalid required-check inputs.
- Single-turn override instructions.
- Mandatory AIMBA_RELEASE_APPROVAL output.
- Preservation of Owner I's interactive-mode contract.
- English and Chinese semantic parity.
- Required inventory fallback and Fail-Closed behavior.
- Backward compatibility with existing callers.

Keep the test file below 1,000 lines.

Do not modify the existing release_train.py implementation.

## Test reachability

Register the new regression test file in:

.github/workflows/test-reachability.yml

Add the corresponding unittest invocation.

The new test file must be reachable through the workflow.

## Scope restrictions

Do not modify crates/**.

Do not modify scripts/ci/release_train.py.

Do not touch PR #2846.

Do not weaken required checks.

Do not remove Owner rejection authority.

Do not alter release promotion algorithms.

Do not invent test results, session identifiers or provenance.

## Expected changed files

1. .github/workflows/test-reachability.yml
2. 14-ai-development/prompts/owners/I/owner-session-v2.md
3. scripts/ci/release_approval.py
4. scripts/ci/test_release_approval_prompts.py

## Verification requirements

The PR description reports:

- 65/65 local unit tests passing.
- 150/150 test files reachable.
- No modification to release_train.py.
- git diff --check passing.

Treat those as reported results unless their raw outputs are independently
available.

The final review must distinguish reported results from verified CI
results.
