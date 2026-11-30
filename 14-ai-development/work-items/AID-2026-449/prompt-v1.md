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
      last_verification_note: "Normalized coordination brief for the AID-2026-449 implementation and documentation task."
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
    canonical_scope: "Executed coordination brief snapshot for AID-2026-449."
    canonical_scope_id: "ai-development/aid-2026-446-prompt"
    canonical_scope_keywords:
      - branch freshness
      - PR remediation
      - documentation
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Coordination brief: PR #1751 required-check remediation

## Objective

Produce complete repository file bodies and a complete pull-request description
for PR #1751 in `oahcom/AiMemoryBrainArchitecture`, addressing its two reported
red required checks without weakening any validator, baseline, test, or required
check.

The delegated operator applies the authored content byte-for-byte, measures
required pins, commits and pushes the changes, updates the PR description, and
runs the repository gates.

## Measured repository and PR facts

- Base branch: `main`.
- Base tip: `58668e08f`.
- Branch: `fix/branch-freshness-doctrine`.
- Supplied current head: `b545d0e8a13b16e4d3db26a79533b0fc792495aa`.
- The supplied head is a merge commit and already contains `main` at
  `68ea15d87`.
- PR title: `fix(ci): point branch freshness failures at merging the base, not rebasing (#719)`.
- Changed files before this remediation:
  - `scripts/ci/branch-freshness-doctrine.md` (new, 107 lines).
  - `scripts/ci/check_branch_freshness.py` (+6/-4).
  - `scripts/ci/test_check_branch_freshness.py` (+44/-2).

### Required-check failures

1. `Session Evidence`:

   `MISSING: PR description: missing Work Item ID field and no AID-YYYY-NNN identifier anywhere in the body (use NONE when the pull request has no work item)`

2. `GOV-DOC-001 structural checks`:

   The new Markdown file `scripts/ci/branch-freshness-doctrine.md` is outside
   `NORMATIVE_ROOTS`.

All other checks listed in the supplied measurements were green on the
supplied head, including Work Item ID claim, Work-item claim uniqueness,
Work Item manifest schema, Repository hygiene, Prompt-to-commit trace,
Session identity preflight/ratchet, and Branch freshness vs base.

## Technical facts to preserve

The branch freshness predicate is:

`git merge-base --is-ancestor BASE HEAD`

The predicate is unchanged. The gate does not compare `merge_base` with
`BASE`, and does not require linear history. `merge_base` is used to size
the `merge_base...head` increment.

The code change replaces rebase-oriented warning and error instructions
with instructions to merge the latest base branch into the working branch.
The predicate, guarded paths, exit codes, and diff sizing remain untouched.

Three separate work packages encountered the mismatch:

- One merged the base and could not tell whether that was sufficient.
- One rebased and force-pushed an unreviewed branch to comply with the
  failure message.
- One carried a "do not rebase" constraint it could not reconcile with
  the failure message.

The self-check adds current-base merge and stale-base merge cases. The
existing case 3 behavior remains unchanged while its rebase-oriented comment
is removed.

## Supplied local measurements

The existing PR description reports these measurements:

Base: `e8878cee1`

Head: `4c4c21739bec763e675c469af0c6658dfd52bb41`

| Shape | Command | Result |
|---|---|---|
| 2 commits behind, guarded path touched | gate, `BASE_SHA=733d7ab72`, `HEAD_SHA=b0389a38c` | exit 1, error names the behind count and directs the contributor to merge the latest base branch |
| Same branch, `git merge --no-ff origin/main` | `BASE_SHA=733d7ab72`, `HEAD_SHA=58390fd55` | exit 0, `fresh: 733d7ab72 is an ancestor of 58390fd55` |
| Same branch, `git merge --no-ff origin/main~1` (stale ref) | gate | exit 1, still stale by 1 commit |
| Linear history on the base tip | gate | exit 0, `fresh:` |

The supplied local test result is:

`python scripts/ci/test_check_branch_freshness.py` -> `11/11 passed, exit 0`.

These are local measurements and do not establish CI success on the final
PR head.

## Governance constraints and decisions

- The reserved work item ID is `AID-2026-449`.
- The linked Issue is `#719`.
- Issue #719 is pre-policy and has no declaration. Its PR-body mapping row
  must be `LEGACY_UNDECLARED` with `N/A`.
- The session-evidence manifest entry must use `issue_refs: []`, because
  the session record is PR-scope evidence rather than Issue attribution.
- The PR body must explicitly include:
  - `Work Item ID: AID-2026-449`
  - `Related issue(s): #719`
  - `AI-assisted work: YES`
  - `Session evidence reference(s): 14-ai-development/work-items/AID-2026-449/session-evidence.md`
  - The required per-Issue mapping table.
- Every new Markdown file must carry the required `document_metadata`
  front matter.
- The doctrine document must no longer be a new Markdown file outside
  `NORMATIVE_ROOTS`.
- The chosen relocation is:
  `scripts/ci/branch-freshness-doctrine.md` to
  `14-ai-development/work-items/AID-2026-449/branch-freshness-doctrine.md`.
- The destination is under the `14-ai-development` normative root and the
  pair-exempt `work-items/` prefix.
- The old path must be absent from the final PR tree.
- The work-item manifest must register all relevant documentation paths.
- The INDEX must receive an AID-2026-449 row.
- Prompt-to-commit trace metadata must retain the repository's established
  manifest shape and use measured values supplied by the operator.

## Explicit prohibitions

- Do not change the branch freshness predicate.
- Do not change the guarded path set or exit codes.
- Do not change diff sizing.
- Do not weaken any validator.
- Do not edit or expand any baseline.
- Do not delete or weaken any test.
- Do not add a required check.
- Do not rebase, force-push, or amend a published branch.
- Do not claim CI success on the final PR head.
- Do not claim independent review or Owner acceptance.

## Deliverables

1. Complete `14-ai-development/work-items/AID-2026-449/manifest.yaml`.
2. Complete `14-ai-development/work-items/AID-2026-449/evidence.md`.
3. Complete `14-ai-development/work-items/AID-2026-449/session-evidence.md`.
4. This executed prompt snapshot at
   `14-ai-development/work-items/AID-2026-449/prompt-v1.md`.
5. Complete relocated doctrine document at
   `14-ai-development/work-items/AID-2026-449/branch-freshness-doctrine.md`.
6. The AID-2026-449 row for
   `14-ai-development/work-items/INDEX.md`.
7. The complete final PR #1751 body.

The operator is responsible for measuring and substituting all required
session and prompt pin values and the post-commit head SHA. No unmeasured
hash, byte count, session identifier, or commit identifier may be invented.
