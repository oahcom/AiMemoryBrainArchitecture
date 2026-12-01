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
      last_verification_note: "The coordinator reports that PR #1857 contains the checker, regression-test and workflow changes; the local uniqueness suite ran 52 tests successfully; and the old/new checker comparison covered 30 open PRs. These results have not been independently reproduced against the final head containing this work-item package. The original platform-transmitted prompt bytes and implementing session identity are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-521 Session Evidence

## Session role / use case

Role: IMPLEMENTER.

Purpose: Correct work-item claim uniqueness authorization for legacy
null-bound B-ledger projection rows by requiring matching A-claim
source-branch evidence.

Repository: `oahcom/AiMemoryBrainArchitecture`.

Pull request: #1857.

Head branch: `fix/claim-null-pr-authorization`.

The implementing AI session identity is `NOT_RECORDED`. This document does
not assert a human identity, authenticated model-session identifier,
independent review, or Owner acceptance.

This work preserves the B ledger as part of the blocking evaluation. It does
not treat a null `pull_request` value as sufficient ownership evidence.
Explicit non-null B-ledger PR bindings remain authoritative and must match
the current PR exactly. A null-bound B projection is eligible for the
fallback only when its reservation ref identifies the corresponding A
claim and the A record is live, non-conflicting, and contains a non-empty,
non-manual source branch exactly matching the current PR head ref.

Push handling must not gain a source-branch fallback. Merge-group handling
must continue resolving the owning PR and supplying its head ref.

## Actual AI input

The implementation request was supplied through a multi-turn conversation.
The exact platform-transmitted prompt payload was not preserved as a
byte-for-byte artifact. The committed `prompt-v1.md` is a reconstructed
task snapshot from the request and recorded constraints; it is not
represented as a verbatim transcript. Its original prompt provenance is
therefore `NOT_VERIFIED`.

The substantive requirements provided for the implementation were:

- Fix the B-ledger blocking path for null-bound projection rows without
  bypassing or skipping B-ledger validation.
- For a B row with non-null `pull_request`, authorize ownership only when
  that value exactly matches the current PR number in the same repository.
- Never allow a source-branch match to override a non-null B binding to
  another PR.
- For a null-bound B row, require the exact reservation ref
  `refs/heads/aid-claims/<work_item_id>`.
- Resolve the corresponding A record and require `status: CLAIMED`.
- Require the A record to contain a `claim` mapping.
- Require the A record's `pull_request_number` to be null or equal to the
  current PR number.
- Require the A record's `source_branch` to be a non-empty, non-`manual`
  string exactly matching the current PR head ref.
- Fail closed for missing A evidence, malformed projection identity,
  terminal A status, conflicting PR identity, missing or manual source
  branch, and branch mismatch.
- Preserve push behavior: push authorization must not use the PR branch
  fallback.
- Preserve merge-group behavior: resolve the owning PR and pass its head
  ref to the checker.
- Add regression coverage for positive ownership and fail-closed cases.
- Supply the pull-request head ref through the relevant workflow inputs.
- Do not transfer, rewrite, release, or reallocate existing claims.
- Do not weaken workflow permissions, required contexts, or governance
  thresholds.

No related Issue is associated with this PR. The manifest therefore records
`issue_refs: []`.

The need for a real work item was established by inspecting the Session
Evidence validator. In `_manifest_path_from_pr`, a PR declaring
`Work Item ID: NONE` is accepted only when `AI-assisted work` parses as
`NO`. When the PR declares AI-assisted work as `YES`, the validator raises
a `ValidationError` requiring a named work item whose manifest and session
evidence can be validated. Therefore, changing the evidence reference line
to a bare path alone cannot make `Work Item ID: NONE` valid for this
AI-assisted PR.

## AI-visible output

The AI-assisted implementation output on PR #1857 comprises the following
reported changes:

- `scripts/ci/check_work_item_uniqueness.py`: checker changes to authorize a
  null-bound B projection only through verified corresponding A-record
  evidence and an exact source-branch match, while retaining the B ledger
  in the blocking check.
- `scripts/ci/test_work_item_uniqueness.py`: regression tests for matching
  and mismatching source branches, missing A evidence, terminal A status,
  conflicting PR identity, malformed projection identity, and push
  behavior.
- `.github/workflows/document-management.yml`: workflow input wiring to
  supply the pull-request head ref to the checker in the relevant paths.

The coordinator reports the following local test result:

`python scripts/ci/test_work_item_uniqueness.py`

Result reported by the coordinator: `Ran 52 tests ... OK`.

The coordinator also reports an old-checker versus new-checker comparison
using the same base, registry and head-ref inputs across 30 open PRs:

- PR #1844: old checker failed; new checker passed.
- PR #1840: old checker failed; new checker passed.
- PR #1834: old checker failed; new checker passed.
- PRs #1814, #1810, #1797 and #1752 remained failing as expected and were
  identified as outside this PR's scope.
- The other 23 PRs retained their previous passing result.

These are coordinator-reported measurements. They are not represented as
independent re-execution by the authoring assistant, nor as verification
against the final head after adding this work-item package.

The coordinator reported that PR #1857 had `MERGEABLE` state and that
`Work-item claim uniqueness` was passing before this work-item package was
added. The `Session Evidence` hard check remained failing.

The specific validator failure was traced to the PR body declaring
`Work Item ID: NONE` together with `AI-assisted work: YES`. The validator's
`_manifest_path_from_pr` explicitly rejects that combination: `NONE` is
accepted only when AI-assisted work is `NO`; an AI-assisted PR must name a
work item so its session evidence can be checked against that work item's
manifest. This finding explains why changing the session-evidence reference
to a bare path did not, by itself, resolve the failure.

This work-item package and the corresponding PR body update are intended to
provide the required manifest-backed evidence. The resulting Session
Evidence check, claim uniqueness check after adding the manifest, and all
other exact-head CI results remain pending until observed on the final PR
head.

No independent review or Owner acceptance is asserted. Those statuses
remain pending or not recorded until the corresponding authoritative
records exist.
