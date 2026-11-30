---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-449/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Records the supplied measurements and decisions. Final PR-head gate results, independent review, and Owner acceptance are not asserted."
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
    canonical_scope: "Informative evidence record for AID-2026-449 and PR #1751."
    canonical_scope_id: "ai-development/aid-2026-446-evidence"
    canonical_scope_keywords:
      - branch freshness
      - session evidence
      - PR governance
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Evidence record - AID-2026-449

## 1. Purpose

This record documents the governance and documentation work required to
resolve the two red required checks reported for PR #1751:

1. `Session Evidence` reported a missing Work Item ID and no AID identifier
   in the PR body.
2. `GOV-DOC-001 structural checks` rejected the newly added
   `scripts/ci/branch-freshness-doctrine.md` because that path is outside
   `NORMATIVE_ROOTS`.

The work supplies a registered AID, its manifest, evidence records, a
session-evidence document, an executed-prompt snapshot, and a PR-body
description with the required per-Issue mapping.

## 2. Bilingual structural gate decision

The doctrine document is moved from:

` scripts/ci/branch-freshness-doctrine.md`

to:

`14-ai-development/work-items/AID-2026-449/branch-freshness-doctrine.md`

The leading space above is typographical only; the actual source path has no
leading space.

The destination is inside the `14-ai-development` normative root and under
the `work-items/` prefix, which is pair-exempt. The document therefore no
longer qualifies as a new Markdown file outside the governed roots, and it
does not require an English/Chinese counterpart under the stated prefix
exception.

The operator must perform the move with `git mv` and ensure that the old path
is absent from the resulting PR tree. No bilingual validator exception or
registry change is required.

The document's substantive content is retained at its new location.

## 3. Session Evidence decision

The PR declares:

- Work Item ID: `AID-2026-449`
- Related issue: `#719`
- AI-assisted work: `YES`
- Session evidence: `14-ai-development/work-items/AID-2026-449/session-evidence.md`

Issue #719 is represented as `LEGACY_UNDECLARED` with `N/A` evidence refs
because it is a pre-policy Issue and has no applicable declaration. The
session-evidence manifest entry uses `issue_refs: []`, representing PR-scope
evidence without Issue attribution.

The session-evidence document records the role, the actual task input, and
the AI-visible output. The executed prompt snapshot is separately registered
in the manifest with its measured SHA-256 and byte length to be supplied by
the operator.

## 4. Technical facts retained from PR #1751

The branch freshness predicate is:

```text
git merge-base --is-ancestor BASE HEAD
```

The predicate is evaluated at line 79 of
`scripts/ci/check_branch_freshness.py`. The gate does not compare
`merge_base` with `BASE` and does not require linear history. The
`merge_base` value is used to size the `merge_base...head` increment.

The PR changes the warning and error text to instruct contributors to merge
the latest base branch into their branch. It does not change the predicate,
guarded paths, exit codes, or diff sizing.

Three separate work packages encountered the mismatch between the gate's
actual predicate and its previous rebase-oriented failure message:

- One merged the base and could not tell whether that was sufficient.
- One rebased and force-pushed an unreviewed branch to comply with the
  failure message.
- One had a "do not rebase" constraint that it could not reconcile with
  the failure message.

The self-check adds cases for a current-base merge and a stale-base merge.
The existing case 3 behavior is retained while its rebase-oriented comment
is removed.

## 5. Supplied local measurements

The existing PR description reports the following local measurements:

Base: `e8878cee1`

Head: `4c4c21739bec763e675c469af0c6658dfd52bb41`

| Shape | Command | Result |
|---|---|---|
| 2 commits behind, guarded path touched | gate, `BASE_SHA=733d7ab72`, `HEAD_SHA=b0389a38c` | exit 1, `::error::branch is 2 commit(s) behind 733d7ab72 and touches 1 guarded path(s); merge the latest base branch into this branch before review ...` |
| Same branch, `git merge --no-ff origin/main` | `BASE_SHA=733d7ab72`, `HEAD_SHA=58390fd55` | exit 0, `fresh: 733d7ab72 is an ancestor of 58390fd55` |
| Same branch, `git merge --no-ff origin/main~1` (stale ref) | gate | exit 1, still stale by 1 commit |
| Linear history on the base tip | gate | exit 0, `fresh:` |

The supplied local test result is:

```text
python scripts/ci/test_check_branch_freshness.py
  -> 11/11 passed, exit 0
```

These are the measurements reported for the local test environment and
identified commits. They are not a claim that CI passed on the final PR head.

## 6. Scope boundaries

This work does not:

- Change the freshness predicate.
- Change the guarded path set.
- Change exit codes or the `merge_base...head` increment.
- Rebase, force-push, or amend any pushed branch.
- Change `.gitattributes`.
- Expand a baseline.
- Add a required context.
- Weaken a validator or remove a test.
- Claim that CI passed on the final PR head.
- Claim independent review or Owner acceptance.

The project discipline text in the round-level `COMMON.md` is outside this
repository and is not part of this PR's repository diff.

## 7. Verification status

The two required checks were reported red on the supplied pre-remediation
head. This record describes the structural remediation and the intended
resulting repository state.

The operator is responsible for applying the files, measuring the prompt
snapshot SHA-256 and byte length, recording the prompt blob SHA, committing
the changes, and running the required checks on the resulting PR head.

No final gate result is asserted in this record.

Independent review: not completed or claimed.

Owner acceptance: not completed or claimed.

CI success on the final PR head: not completed or claimed.
