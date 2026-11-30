---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "The executor supplied the implementation diff and reported two successful local unittest runs. The session identifier, prompt snapshot measurements, exact committed Head and platform-side execution provenance require mechanical replacement or independent verification."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-520 Session Evidence

## Session role / use case

IMPLEMENTER — prevent creation of immutable AID claim records without
a binding target, preserving both pull-request-origin and issue-origin
claim creation while retaining existing claim-ref immutability and
authorization semantics.

This work was performed for PR #1861 in repository
`oahcom/AiMemoryBrainArchitecture`, on branch
`fix/aid-claim-requires-binding-target`.

The work-item claim is:

- Work Item ID: `AID-2026-520`
- Claim ref: `refs/heads/aid-claims/AID-2026-520`
- Claim ref object: `4e2fc9f6f64c918b8260de1df839a836bdb53a29`
- Claim record `claim.pull_request_number`: `1861`
- Claim record `claim.issue_number`: `null`
- Principal / actor: `oahcom`

The claim record was supplied as an already-created immutable record.
This work item does not attempt to update or repair it.

## Actual AI input

The ChatGPT session identifier is:

- `conv_id`: `6b0dc94f-5eb0-83ec-aebb-c43c59fe43c4`
- Account: `acct2`
- Session model: `not recorded by the executor`
- Channel: ChatGPT conversation

implementing_ai_session: 6b0dc94f-5eb0-83ec-aebb-c43c59fe43c4

The executed prompt is archived as:

`14-ai-development/work-items/AID-2026-520/prompt-v1.md`

The executor reports that the committed `prompt-v1.md` measurements
have been written into the manifest fields
`executed_prompt_sha256`, `executed_prompt_bytes`, and
`prompt_file_blob_sha`, and into the corresponding INDEX row. The
reported actual values are SHA-256
`6322a3ba52409ba0a8721c3f7095c80338d77fbb6eb2f0290c4914f828748524`,
12771 bytes, and Git blob
`2e4c837eb7ab2a4fecfb490937192c9dc4f1bd13`.

The original task specification is included in the prompt archive.
The committed prompt snapshot's final byte count, digest and blob
identity are subject to mechanical repinning. The original
platform-transmitted bytes and transmission provenance are not
independently verified by this record.

## AI-visible output

The ChatGPT session produced the implementation-oriented work-item
documentation and Pull Request description for AID-2026-520.

The supplied implementation diff covers:

- `scripts/ci/claim_work_item_id.py`
- `scripts/ci/claim_work_item.py`
- `scripts/ci/check_work_item_uniqueness.py`
- `scripts/ci/test_claim_work_item_id.py`
- `scripts/ci/test_work_item_claims.py`

The implementation introduces an explicit unbound-claim validation
problem, performs validation before claim creation writes, adds
wrapper-side configuration preflight, forwards `--issue`, preserves
historical null-binding representation, and improves the orphan-claim
uniqueness diagnostic.

The supplied diff also includes regression tests for the new behavior.

The raw ChatGPT response has not been independently established as a
committed repository artifact by this evidence record.

The executor's role is reported as mechanical application,
documentation registration, prompt repinning and verification.
No independent review or acceptance is claimed.

## Execution boundary

The implementation is scoped to preventing new permanently unbound
claims.

The executor supplied these local verification results:

Environment: Windows PowerShell, Python 3.12.3.

Command:

`python -m unittest test_claim_work_item_id.py`

Reported result:

`Ran 55 tests, OK`

Command:

`python -m unittest test_work_item_claims.py`

Reported result:

`Ran 31 tests, OK`

These results are executor-reported local test outcomes. They are not
claims of successful GitHub Actions execution or verification against
the final PR Head.

The change explicitly preserves:

- ruleset 28372909 and its immutable claim-ref restrictions;
- existing `is_own_claim()` semantics;
- existing `a_claim_authorises()` semantics;
- issue-origin claim creation and authorization behavior;
- existing work-item uniqueness enforcement.

The implementation does not provide an update or deletion mechanism for
historical claim records. A claim with no PR binding may be authorised
for a pull request by exactly one matching create-only PR_BOUND event,
without modifying the claim record; otherwise, subsequent work requires
a different AID.

The executor environment is Windows PowerShell with Python 3.12.3.
WSL and `bash -lc` are outside the execution boundary.

The following remain unverified or pending:

- final committed PR Head SHA;
- corrected-Head GitHub Actions results;
- full applicable repository governance checks;
- exact-head work-item uniqueness verification;
- exact-head traceability and document-management checks;
- independent reviewer identity and review result;
- Owner acceptance and integration authority;
- mergeability and actual merge status.

This evidence records the supplied AI-assisted implementation output
and executor-reported local verification. It does not assert that
the PR has been independently reviewed, accepted, merged or deployed.
