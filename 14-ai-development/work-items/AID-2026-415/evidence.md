---
document_metadata:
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
        - "14-ai-development/work-items/AID-2026-415/manifest.yaml"
        - "14-ai-development/work-items/AID-2026-415/post-merge-disposition.md"
        - "14-ai-development/work-items/AID-2026-415/review-r9-exact-head.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "This record transcribes the supplied N34 GitHub API/git observations and r8/r9 review evidence. It is not an independent re-fetch of those sources. Local d9 validation outputs are historical operator-produced observations and are not attributed to the r9 tree."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Post-merge execution and governance evidence for PR #1617 and the AID-2026-383 record correction."
    canonical_scope_id: "ai-development/aid-2026-415-post-merge-evidence"
    canonical_scope_keywords:
      - "AID-2026-415"
      - "AID-2026-383"
      - "PR #1617"
      - "post-merge disposition"
      - "r9 review"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Purpose and evidence boundary

This file records the post-merge governance facts and corrective actions
for PR #1617. It distinguishes:

- observed GitHub merge metadata;
- the PR's governance state at merge time;
- GitHub Actions results for identified commits;
- r8 and r9 independent-review conclusions;
- local operator-produced command output;
- proposed post-merge disposition;
- Owner acceptance.

The facts below are based on the N34 observations supplied for this
work item. Unless a source is explicitly identified as independently
re-fetched, this file does not claim a new independent API observation.

The PR #1617 merge is an observed repository fact. It is not evidence
of pre-merge authorization, independent approval, ratification, or
a retroactive exception.

# 1. PR #1617 observed merge facts

Repository: `oahcom/AiMemoryBrainArchitecture`

| Field | Observed value |
|---|---|
| PR | #1617 |
| State | `closed` |
| Merged | `true` |
| Merged at | `2026-11-29T08:06:22Z` |
| Merge commit | `bb759e89869af8114c70322ea9dfdb021b1ead1c` |
| Merge method | squash |
| Merge commit parent | `f858f825520bccab316d96dd04e7181fea76fe15` |
| PR head at merge | `8c362c40016e81a9b5ead9189e32b70ac4d1372d` |
| PR recorded base | `d34f06467f03eb17755b3ae31df9522f7a2ab309` |
| Merge actor | `oahcom` |
| GitHub PR reviews API | `[]` |
| Main observed after merge | `9ff0221f1efe1058898e8c37412b6156217d1048` |

The merge commit has one parent. The merge was a squash merge.

The main tip reported at the N35 observation was
`9ff0221f1efe1058898e8c37412b6156217d1048`, three commits ahead of
the PR #1617 merge commit.

The merge is recorded as an event that occurred. No inference is made
that the event complied with the PR's recorded governance conditions.

# 2. Governance state at merge time

At merge time, the PR description still recorded:

- `Disposition: BLOCKED — NOT READY TO MERGE`;
- `Actual merge commit SHA: NOT_MERGED`.

At the same time, AID-2026-383 still recorded:

- top-level `status: IN_PROGRESS`;
- `implementation.status: IN_PROGRESS`;
- `implementation.pull_request: 1617`;
- `review.status: PENDING`;
- `review.reviewer_identity: NOT_ASSIGNED`.

The GitHub PR reviews API returned an empty list.

The event sequence supplied for the merge was:

| Time (UTC) | Event |
|---|---|
| `08:05:46Z` | GitHub quota recovered; failed jobs were rerun |
| Approximately `08:06:1xZ` | 24 of 24 PR-head contexts became successful |
| `08:06:22Z` | External automation performed the squash merge |
| `08:08:29Z` | PR body CI section was edited after the merge |
| `08:20Z` | r9 independent review returned BLOCKED |

The post-merge PR-body edit did not create a pre-merge review,
pre-merge authorization, or retroactive approval.

# 3. GitHub Actions evidence

## 3.1 PR head at merge

Exact head:

`8c362c40016e81a9b5ead9189e32b70ac4d1372d`

Reported result:

- 24 contexts;
- 24 successful;
- no failing context in the reported set.

The reported successful contexts included:

- `Session Evidence`;
- `GOV-DOC-002`;
- `Repository hygiene`;
- `Branch freshness vs base`;
- `Work Item ID claim`;
- `Work-item claim uniqueness`.

These results apply to the identified PR head. They do not establish
independent review or Owner acceptance.

## 3.2 Merge commit

Exact merge commit:

`bb759e89869af8114c70322ea9dfdb021b1ead1c`

Reported result:

- 18 contexts successful;
- `Session identity preflight` skipped.

The skipped context is not counted as a successful execution. The
reported 18 successful contexts do not establish that all possible
pre-merge governance requirements were met.

## 3.3 Evidence classification

The 24 PR-head contexts and 18 merge-commit contexts are GitHub Actions
observations supplied for this record.

They must not be conflated with:

- local command output;
- independent review;
- a submitted GitHub PR review;
- Owner acceptance;
- pre-merge approval;
- a signed post-merge disposition.

# 4. Independent review history

## 4.1 r8

The r8 independent exact-head review concluded:

`BLOCKED — CORRECTIONS REQUIRED`

It identified BLK-01 through BLK-05.

The complete r8 report is preserved at:

`14-ai-development/work-items/AID-2026-383/review-r8-exact-head.md`

The r8 report is historical evidence. Its verdict is not substituted
for the r9 verdict.

## 4.2 r9

The r9 independent exact-head review used:

| Coordinate | Value |
|---|---|
| Review session | `6b0a5152-d1e8-83ec-8f8c-d5b8b5b9b56e` |
| PR head | `8c362c40016e81a9b5ead9189e32b70ac4d1372d` |
| Recorded base | `d34f06467f03eb17755b3ae31df9522f7a2ab309` |
| Dispatch-time main | `15fb2013c2dcf4a3ea8fdd6b301197de3b50cbb8` |

The r9 verdict was:

`BLOCKED — CORRECTIONS REQUIRED`

The complete supplied r9 report is preserved verbatim at:

`14-ai-development/work-items/AID-2026-415/review-r9-exact-head.md`

The r9 report is a post-merge review of the exact PR head. It is not
a pre-merge approval.

## 4.3 Finding disposition table

| Finding | r8 status | r9 status | Required post-merge handling |
|---|---|---|---|
| BLK-01 — Session Evidence PR-description contract | Raised | RESOLVED | Preserve the successful exact-head Session Evidence result and the parseable PR fields/table |
| BLK-02 — AID-2026-361 INDEX state | Raised | RESOLVED | Preserve the distinction between signed disposition and Owner acceptance |
| BLK-03 — AID-2026-268 blob history | Raised | RESOLVED | Preserve the corrected historical blob comparison and upstream attribution |
| BLK-04 — PR #1500 merge-time body evidence | Raised | PARTIALLY RESOLVED | Qualify manifest/evidence statements as quotations from the r7 artifact, not verified merge-time body contents |
| BLK-05 — Local validation provenance | Raised | PARTIALLY RESOLVED | Retain d9 outputs only as historical operator-produced observations; do not attribute them to the r9 tree |
| BLK-06 — PR #1617 merged while recorded review remained pending | Not in r8 | NOT RESOLVED | Record observed merge facts and obtain an authorized post-merge disposition without ratification |
| BLK-07 — Owner acceptance summary mismatch | Not in r8 | NOT RESOLVED | Replace `PENDING` with `NOT_RECORDED` in the AID-2026-361 acceptance summary |

The r9 review's overall verdict remains BLOCKED. Correcting records
after the merge does not alter that historical review verdict.

# 5. AID-2026-383 final record state

AID-2026-383 must record the implementation as integrated and the
governance/review state as blocked.

## 5.1 Required top-level and implementation values
