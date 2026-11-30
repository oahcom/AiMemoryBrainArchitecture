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
      last_verification_note: "Reconstructed task snapshot; original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---
# AID-2026-438 — Explicit no-related-Issue declaration for Session Evidence

## Authority and execution model

Act as the design and implementation authority for this work item in the
repository `oahcom/AiMemoryBrainArchitecture`.

The mechanical executor applies the supplied changes, runs the prescribed
checks, publishes the branch and PR, and reports exact outputs. The executor
must not independently redesign the behavior, broaden scope, or claim a
verification result that was not observed.

This prompt snapshot is a reconstructed, publishable representation of the
task instructions. It is not the original platform-transmitted prompt bytes,
a raw conversation export, or an independently verified transcript.
Prompt provenance is `NOT_VERIFIED`. Any digest and byte count recorded in
the manifest identify the written snapshot file only, after its bytes and
Git blob have been computed.

## Repository baseline

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Exact base commit: `cc2ddcea5c25c940359b20078c0fcd94d17a801a`
- Tracking Issue: #1716
- Work Item: `AID-2026-438`
- Highest existing Work Item identifier at assignment: `AID-2026-437`
- Claim authority: `refs/heads/work-item-claims`
- Claim command after the PR number exists:

  `python scripts/ci/claim_work_item.py --id AID-2026-438 --pull-request <PR_NUMBER>`

The baseline validator test command was reported as:

`python -m unittest tests.session_evidence.test_validate`

with 109 tests passing at the stated base. This is a supplied baseline
measurement, not a claim that the proposed patch has passed.

## Objective

Allow a PR body to explicitly declare that it has no related GitHub Issues,
without weakening or bypassing the existing Session Evidence validation for
PRs that do reference Issues.

The only accepted no-related-Issue declaration is the exact canonical field:

`Related issue(s): NONE`

The `NONE` token is case-sensitive and must be the complete field value.
It is not a prose convention, an alias, a partial value, or a substitute
for an Issue reference.

When this declaration is used, the PR must still contain the per-Issue
mapping table header and Markdown separator row, but the table must contain
no data rows.

## Required parser behavior

1. Accept exactly one canonical `Related issue(s)` field whose complete
   value is `NONE`.
2. Return an empty Issue-number list for that exact declaration.
3. Reject a missing or empty Related issue(s) field.
4. Reject malformed values, including lowercase `none`, punctuation,
   explanatory suffixes, combined `NONE` and Issue references, or any
   additional text in the field.
5. Reject `Owning Issue: NONE`. The legacy alias must not become a second
   spelling for the explicit no-related-Issue declaration.
6. Reject duplicate or ambiguous Related issue(s) declarations, including
   a canonical `NONE` declaration combined with another canonical field
   or an alias.
7. Ignore field-like examples inside fenced Markdown code blocks and
   inline-code spans consistently with the existing field parser.
8. Preserve existing parsing and validation behavior for ordinary
   Issue-bearing PR bodies.

## Required mapping-table behavior

For the explicit `NONE` declaration:

- The three-column mapping table header is still required.
- The Markdown separator row is still required.
- No Issue data rows are allowed.
- A missing table, missing separator, duplicate separator, or any data row
  must fail closed.
- The parser returns an empty mapping dictionary only for the exact
  `NONE` declaration with the required empty table.

For ordinary Issue-bearing PRs, preserve existing mapping behavior:
every Related Issue must have exactly one mapping row, and unrelated or
duplicate mapping rows remain invalid.

## Implementation boundary

Modify only these five existing files:

- `scripts/governance/session_evidence/validate.py`
- `.github/PULL_REQUEST_TEMPLATE.md`
- `tests/session_evidence/test_validate.py`
- `scripts/ci/test_precheck_pr_body.py`
- `14-ai-development/work-items/INDEX.md`

Create these three Work Item files:

- `14-ai-development/work-items/AID-2026-438/manifest.yaml`
- `14-ai-development/work-items/AID-2026-438/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-438/session-evidence.md`

Do not modify workflows, required contexts, branch protection, baselines,
suppression lists, or unrelated validators. Do not modify the claim ledger
as part of this patch. Claim the Work Item through the authoritative
claim command after a PR number is assigned.

## Required regression coverage

Cover at least:

- Exact canonical `NONE` accepted.
- Empty Related issue(s) rejected.
- Malformed `NONE` variants rejected.
- `Owning Issue: NONE` rejected.
- Duplicate and ambiguous Related issue(s) declarations rejected.
- Empty mapping table accepted only with exact `NONE`.
- Empty mapping table without `NONE` rejected.
- `NONE` combined with a data row rejected.
- Missing mapping table or missing separator rejected.
- Existing ordinary Issue-bearing behavior remains covered by the
  pre-existing regression suite.

The precheck tests must exercise the actual `Preflight.check_body()` path
using the existing test helpers and fixture conventions.

## Verification commands

Run and report the actual exit status and output for:

1. `python -m unittest tests.session_evidence.test_validate`
2. `python -m unittest scripts.ci.test_precheck_pr_body`
3. `git diff --check`
4. The repository's applicable document-management and repository-hygiene
   checks, using the exact base and tested Head.
5. Manifest blob-pin verification on the exact tested commit.
6. The PR-body precheck using the actual proposed PR body and Work Item ID.

Do not claim any command passed unless it was executed and its result
observed. Do not claim CI success, merge, independent review, or Owner
acceptance unless corresponding evidence exists.

## PR and Issue disposition

The implementation PR references tracking Issue #1716. That Issue predates
the effective declaration policy and has no AI-assisted declaration.
Its per-Issue mapping row must therefore be:

`| #1716 | LEGACY_UNDECLARED | N/A |`

The PR-level AI-assisted declaration is `YES`, because this implementation
work is AI-assisted. The PR-level Session Evidence reference must point to
the new `session-evidence.md`.

The new parser capability is intended to support future PRs with no related
Issues. This implementation PR itself remains linked to #1716.

## Completion conditions

The work is complete only when:

- The patch applies cleanly to the exact stated base.
- The required parser and precheck regression tests pass.
- The three Work Item files are present and internally consistent.
- Prompt snapshot digest and byte count are computed from the written file
  and its Git blob, then substituted into the manifest.
- The PR body passes the actual precheck.
- Applicable repository gates have been run and their results recorded.

A successful local patch application or local test run is not a CI pass,
merge, independent review, or Owner acceptance.
