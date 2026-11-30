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

```yaml
work_item_id: AID-2026-383
status: BLOCKED
implementation:
  status: IMPLEMENTED
  pull_request: 1617
  merge_commit_sha: bb759e89869af8114c70322ea9dfdb021b1ead1c
  merged_at: "2026-11-29T08:06:22Z"
  merge_method: SQUASH
  merge_actor: oahcom
  merged_head_sha: 8c362c40016e81a9b5ead9189e32b70ac4d1372d
  recorded_base_sha: d34f06467f03eb17755b3ae31df9522f7a2ab309
```

The merge metadata above records the observed event. It does not assert
that the merge was governance-conforming.

## 5.2 Required nine-key review mapping

The review mapping must contain exactly these nine keys:

```yaml
review:
  required: true
  status: BLOCKED
  implementation_identity: NOT_AVAILABLE
  reviewer_identity: NOT_AVAILABLE
  evidence_refs:
    - "14-ai-development/work-items/AID-2026-383/review-r8-exact-head.md"
    - "14-ai-development/work-items/AID-2026-415/review-r9-exact-head.md"
    - "14-ai-development/work-items/AID-2026-415/evidence.md"
  blocker_reason: >-
    PR #1617 was merged by external automation while its recorded disposition
    remained BLOCKED — NOT READY TO MERGE and this work item's review remained
    PENDING with reviewer_identity NOT_ASSIGNED. The r9 post-merge exact-head
    review concluded BLOCKED — CORRECTIONS REQUIRED. BLK-04 and BLK-05 were
    only PARTIALLY RESOLVED; BLK-06 and BLK-07 were NOT RESOLVED. The observed
    merge is not pre-merge approval or retroactive authorization.
  exception_ref: null
  reviewed_base_sha: d34f06467f03eb17755b3ae31df9522f7a2ab309
  reviewed_head_sha: 8c362c40016e81a9b5ead9189e32b70ac4d1372d
```

The nine-key contract is unchanged. `reviewer_identity: NOT_AVAILABLE`
does not invent a reviewer identity. The session identifier records the
review session; it is not a natural-person identity.

## 5.3 Owner acceptance

Owner acceptance remains:

`NOT_RECORDED`

Neither the PR #1617 merge, the r9 report, nor a post-merge Integration
Owner disposition is Owner acceptance.

# 6. Required evidence corrections

## 6.1 BLK-04 — PR #1500 merge-time body evidence

The r9 review found that the AID-2026-383 manifest and evidence still
made unqualified claims that the PR #1500 body recorded particular
values at merge time.

There is no archived PR #1500 merge-time body snapshot in the evidence
described by the r9 report. The preserved r7 review artifact quotes:

- `Disposition: BLOCKED`;
- `Review state: NOT_REVIEWED`;
- `Actual merge commit SHA: NOT MERGED`.

The r7 artifact is the source for those quoted values. Its reviewer
identity is `NOT_RECORDED`, and its timestamp is `NOT_VERIFIED`.

The corrected manifest and evidence must say that the values are
quoted in the preserved r7 post-merge review artifact. They must not
claim that the quoted values were independently verified against a
merge-time PR-body snapshot.

The independently observed PR #1500 merge metadata remains a separate
evidence category and must not be weakened or conflated with the
unverified historical body snapshot.

## 6.2 BLK-05 — local validation provenance

The local command outputs previously recorded against
`d9c803da12da218328c20e8a6e13a59b01e14698` are historical
operator-produced observations.

The r9 reviewer established:

- d9 is not an ancestor of the r9 tree;
- the d9 and r9 versions of
  `scripts/governance/session_evidence/validate.py` differ;
- the d9 and r9 versions of
  `tests/session_evidence/test_validate.py` differ;
- the evidence-bearing commit and d9 have diverged from their common
  merge base.

Therefore the d9 command outputs do not prove local validation of
the r9 tree.

The recorded historical outputs include:

- traceability: 142 warnings;
- blob pins: 190 manifests, 362 pins, 362 valid;
- repository hygiene: 189 manifests and zero reported violations;
- manifest schema: 36 AC4 violations and 119 other schema violations,
  with exit code 0;
- line endings: 2,275 files inspected and zero violations;
- session identity: 89 violations, 89 baselined, zero new;
- document management: 1,001 classified and 365 unclassified.

These values are retained only as historical operator-produced
observations for d9. They are not represented as r9 exact-head local
validation, and they are not GitHub Actions results.

Any future local rerun must record the exact commit/tree, command,
arguments, complete output, and exit code.

## 6.3 BLK-06 — merge-state correction and post-merge disposition

The r9 report established that PR #1617 had already been merged while
its recorded pre-merge disposition remained BLOCKED and its work-item
review remained PENDING / NOT_ASSIGNED.

The record correction must:

- replace the current-state assertion `Actual merge commit SHA: NOT_MERGED`
  with the observed merge commit SHA;
- retain the historical fact that the PR body at merge recorded
  `BLOCKED — NOT READY TO MERGE`;
- retain the fact that AID-2026-383 review was PENDING and the reviewer
  was NOT_ASSIGNED at merge;
- preserve the empty GitHub PR reviews API result;
- preserve the r9 verdict as a post-merge BLOCKED review;
- record a separate proposed post-merge disposition.

The proposed disposition is not effective until a natural person's
identity and authority are established from an authoritative source
and that person actually signs it.

No signer, appointment, delegation, signature, or effective timestamp
is inferred or invented in this evidence file.

## 6.4 BLK-07 — Owner acceptance terminology

The AID-2026-361 INDEX acceptance summary previously used `PENDING`.
The r9 report found that this disagreed with the authoritative
AID-2026-361 manifest and INDEX state, both of which record
`NOT_RECORDED`.

The corrected AID-2026-383 evidence and INDEX summary must use:

`Owner acceptance: NOT_RECORDED`

A signed Integration Owner disposition is not Owner acceptance.

# 7. Other r9 invariants

The r9 report recorded the following invariant results:

| Invariant | r9 result | Evidence |
|---|---|---|
| AID-2026-361 manifest | PASS | Top-level BLOCKED; implementation IMPLEMENTED; nine-key review mapping; review BLOCKED |
| AID-2026-383 state at r9 head | PASS | Top-level IN_PROGRESS; implementation IN_PROGRESS; review PENDING; reviewer NOT_ASSIGNED |
| Diff/path equality | PASS | Nine changed paths equalled `implementation.files_changed` |
| AID-2026-268 exclusion | PASS | AID-2026-268 manifest was absent from the PR #1617 diff |
| Signed disposition integrity | PASS — text integrity | Original signed text remained a prefix; errata was append-only |
| r8 report preservation | PASS — file content | Complete r8 report retained |

The AID-2026-383 state recorded in the r9 report is a historical
observation of the r9 target tree. This work item's post-merge
correction changes its current record to BLOCKED / IMPLEMENTED /
BLOCKED as specified in section 5.

The signed AID-2026-361 disposition must remain textually unchanged.
Any correction to its locator or metadata must be append-only errata.
The r9 text-integrity finding is not a claim of cryptographic signature
verification.

# 8. Post-merge disposition boundary

The separate disposition record is:

`14-ai-development/work-items/AID-2026-415/post-merge-disposition.md`

Its required decision boundary is:

1. Record the merge as an observed repository fact.
2. Do not retroactively authorize or ratify the merge.
3. Do not grant a retroactive exception.
4. Preserve r8 and r9 reports and their original verdicts.
5. Keep AID-2026-383 top-level BLOCKED, implementation IMPLEMENTED,
   and review BLOCKED.
6. Do not roll back or revert PR #1617 solely because its governance
   preconditions were not met.
7. Require a separate explicit decision for any rollback or remedial
   implementation change.
8. Do not treat the disposition as Owner acceptance of AID-2026-361
   or AID-2026-383.

Until the signer and authority are verified and a signature is recorded,
the disposition must remain proposed, unsigned, and not effective.

# 9. Scope and file-change accounting

The new work item's `implementation.files_changed` must be generated
from the final PR diff. It must equal the actual changed-path set:
no missing path, extra path, or duplicate path.

The AID-2026-383 correction must not claim that AID-2026-268 was
changed by PR #1617. The AID-2026-268 manifest was not in that PR's diff.

Do not assume the N34 path list or an earlier draft remains current
after the new PR is created. Recompute the set from the final diff.

# 10. Explicit non-claims

This evidence does not claim:

- that PR #1617 was governance-conforming;
- that PR #1617 received pre-merge independent review;
- that the r9 report is pre-merge approval;
- that successful CI is equivalent to review or authorization;
- that the r7 quotes are independently verified merge-time PR #1500
  body contents;
- that d9 local command outputs apply to the r9 tree;
- that a proposed unsigned disposition is effective;
- that any signed Integration Owner disposition is Owner acceptance;
- that Owner acceptance of AID-2026-361 or AID-2026-383 exists;
- that a rollback or revert is authorized.

The merge is recorded, not ratified. The existing implementation is
not rolled back solely to erase the governance violation.

## Known unresolved claim-gate blocker

The Work item ID claim gate currently reports an unresolved
CLAIM_TREE_MISMATCH for AID-2026-383.

The preserved historical claim is:

- Claim ref: `refs/heads/aid-claims/AID-2026-383`
- Claim commit: `8539298179a1263793b2f8c19a3f414855b5976b`
- Claim creation time: `2026-11-29T06:34:58Z`

The reported violation states that AID-2026-383 is already
present in the base tree.

This is a known and intentionally unresolved governance blocker.

The Owner decision is to preserve the historical claim unchanged.
No deletion, expiration, rewriting, replacement, or concealment
of this claim is authorized by the present disposition.

The existence of this historical claim does not establish that
the current PR satisfies the Work item ID claim gate.

PR #1673 therefore remains open and merge-blocked while this
violation remains unresolved.

This blocker is independent of the Session Evidence check.
A successful Session Evidence result does not resolve
CLAIM_TREE_MISMATCH.

Independent exact-head review r10 is also pending.
No r10 acceptance or approval is implied by this evidence entry.

The work item remains BLOCKED until the outstanding governance
conditions are independently verified and an authorized
Owner decision changes its status.

This record documents the observed gate result and the current
Owner disposition. It does not waive the gate, authorize a merge,
retroactively ratify PR #1617, or make the proposed post-merge
disposition effective.

## Recorded base versus pull-request target base

The recorded `base_commit_sha` in the AID-2026-415 manifest
and the GitHub pull request `base.sha` represent two different
historical coordinates.

The manifest value:

`9ff0221f1efe1058898e8c37412b6156217d1048`

records the main-branch baseline at work-item creation.

The PR API value observed during independent r10 review:

`928be58a74d059fdaab177d4c931bbe5339531d1`

records the pull request's target-branch base at that review observation.

These values have different meanings and are not required
to be identical.

The original manifest value is preserved as historical
work-item creation evidence. It must not be overwritten
merely because the main branch subsequently advanced.

For exact-head pull-request review, the applicable diff base
is the PR API `base.sha` observed for the exact review snapshot.
That value must be recorded separately with its observation
time and associated PR head SHA.

The manifest creation baseline must not be substituted for
the PR target base, and the PR target base must not be
retroactively substituted for the manifest creation baseline.

The r10 finding BLK-01 therefore identifies a review-coordinate
semantics problem. It does not establish that the historical
manifest creation baseline is false.

The r10 review remains BLOCKED. This clarification does not
retroactively change its verdict or resolve its other findings.

## GitHub Actions zero-run observation

The following commits were reported as having no associated
GitHub Actions workflow runs:

- `04bbb3cb`
- `af92b757bbf46b92e44b6963d2b81b1d9c9732f9`

The reported API observations were:

- `/actions/runs?head_sha=...` returned `total_count=0`.
- `/commits/{sha}/check-runs` returned `total_count=0`.

These observations do not establish successful CI execution.

They also do not establish that all required checks failed.

The correct classification is:

`NOT RUN / NO CHECK-RUN EVIDENCE`

The previously observed 24-context result for
`c6099c23bfdf77bc187e18ade3f919a4a2563943`
belongs to that historical commit and must not be reused
as verification evidence for either subsequent commit.

The cause of the missing workflow runs remains under investigation.

No claim is made that the required 24 contexts have passed
on the current PR head.

This limitation is independent of the unresolved
AID-2026-383 CLAIM_TREE_MISMATCH.

Both conditions remain outstanding.

## N47 — Second observed external merge: PR #1673

- Observation: PR #1673 is closed with `merged=true`.
- Merge commit: `3c0626dc167fea1f836e59cd27b34b452a568b8a`.
- PR head at merge: `55ee3114d79930914923e3a409c72f51a07339b1`.
- PR base at merge: `620c6176a2b30a6931846dc069ef7c4b37086227`.
- API `updated_at`: `2026-11-30T03:32:44Z`.
- Verification: pull request API metadata and Git history.
- Merge commit subject: `GOVERNANCE: record PR #1617 post-merge disposition and correct review evidence (AID-2026-415) (#1673)`.
- Tree verification: main contains all nine AID-2026-415 files from `55ee3114d79930914923e3a409c72f51a07339b1` byte-for-byte; main's manifest is the pre-N46 version.
- N46 exclusion: commit `be0416add`, including the N46 `review.blocker_reason` and `review.reviewer_identity` changes, was not included in PR #1673 and is not present on main by virtue of that merge.
- Current branch integration: merge commit `6625c4a5f` integrated the then-observed `origin/main@614956d7b`; this does not establish synchronization with the subsequently advanced main tip `ebcb823d`.
- CI limitation: `refs/pull/1673/merge` remained frozen at `0e11fa75`; subsequent PR heads did not receive regenerated test merge refs because the PR was not mergeable against main (`mergeable=false`). The 24 contexts on `c6099c23` are historical evidence for that earlier head only and must not be represented as checks for later heads.
- Governance classification: observed external merge while AID-2026-415 was `BLOCKED`; not ratified; no rollback authorized.
- Effective status: AID-2026-415 remains `BLOCKED`; `post-merge-disposition.md` remains `PROPOSED — NOT SIGNED — NOT EFFECTIVE`.


## N49 — PR #1722 exact-head CI results (24 contexts)

PR #1722 was created under the N48 Option A ruling, continuing to use AID-2026-415. No new work item was created, and no claim command was executed.

Exact PR coordinates reported at creation:

- PR: #1722
- Recorded PR API base SHA: `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`
- PR API head SHA: `8c85583170de8637cc9e2a23c3c6193ce7f06e3c`

The reported CI result comprises 24 contexts: 21 successful and 3 failed.

### Successful contexts (21)

The following contexts were reported successful:

1. audit
2. Bilingual docs coverage
3. BMCP conformance suite
4. BMCP protocol index
5. Branch freshness vs base
6. GOV-DOC-001
7. GOV-DOC-002
8. Markdown link integrity
9. Rust clippy
10. Rust doctests
11. Rust format
12. rust-workspace-test
13. Schema non-empty audit
14. Session Evidence
15. Session Evidence self-test (base/head)
16. Session identity preflight
17. Session identity ratchet
18. Work Item manifest schema
19. Work Item registry validator
20. Work-item claim uniqueness

The Session Evidence context became successful after the PR body's per-issue mapping row was corrected to:

`| #1021 | LEGACY_UNDECLARED | N/A |`

The PR-level `Session evidence reference(s):` field continues to reference:

`14-ai-development/work-items/AID-2026-415/session-evidence.md`

The implementing session identifier reported in that file is:

`6b093317-85b8-83ec-9aa9-91b47ca5f770`

### Failed context A — Work item ID claim

Reported failure:

```text
VIOLATION: CLAIM_TREE_MISMATCH AID-2026-415 ref=refs/heads/aid-claims/AID-2026-415
commit=f78b6d9cb90ae9535f881d0d93d302fcb31ef3e4: the id is already present in the base tree at
['14-ai-development/work-items/AID-2026-415/manifest.yaml']; a claim cannot authorise an id the tree already owns
```

The reported cause is the historical external merge of PR #1673, which placed AID-2026-415 in the main tree while the AID-2026-415 claim remained `CLAIMED` and bound to PR #1673. The claim therefore cannot authorize an ID already present in the base tree.

This is structurally analogous to the preserved AID-2026-383 `CLAIM_TREE_MISMATCH`.

The ownership conflict for AID-2026-415 predates PR #1722: the ID was already present in the base tree following the external merge of PR #1673, while the preserved AID-2026-415 claim remained bound to PR #1673. PR #1722 touches the existing AID-2026-415 manifest. Under the claim validator's rules, that touch causes the existing ID to be included in the current claim check and exposes the pre-existing claim-tree mismatch. The failure is therefore an inherited structural condition triggered by this PR's touch of the existing manifest. It must not be described either as an ownership conflict newly created by PR #1722 or as a failure having no causal relationship to the PR #1722 diff.

This condition is distinct from the historical AID-2026-383 `CLAIM_TREE_MISMATCH`, which remains a separate unresolved claim issue. The successful `Work-item claim uniqueness` context is also a separate result and does not resolve either claim-tree mismatch.

The historical AID-2026-415 and AID-2026-383 claims are not deleted, rewritten, expired, rebound, replaced, or hidden. This evidence entry authorizes none of those actions. Neither the external merge of PR #1617 nor the external merge of PR #1673 is retroactively ratified, and no rollback or revert is authorized.

### Failed context B — Repository hygiene

Reported failure:

```text
FAIL: test_abbreviated_sha_is_invalid (__main__.ManifestBasePointerTests)
AssertionError: 'reason=sha_must_be_40_hex' not found in '... reason=invalid_value_type value=95382938'
VIOLATION: base-pointer negative-case tests failed
```

The reported assessment is that this is a main-side negative-case test regression unrelated to the PR #1722 diff.

The local `check_repository_hygiene.py` check reportedly exited successfully at `8c8558317`. That local result does not establish that the separate CI invocation of `test_check_manifest_base_pointers.py` passed. The CI failure remains recorded as a failed context and must not be described as green.

### Failed context C — Prompt-to-commit trace ratchet

Reported failure:

```text
RATCHET NEW_FINDINGS:AID-2026-101:digest_head_mismatch,digest_pinned_mismatch
RATCHET NEW_FINDINGS:AID-2026-102:digest_head_mismatch,digest_pinned_mismatch
```

The reported findings concern AID-2026-101 and AID-2026-102, not AID-2026-415. They are recorded as ratchet findings requiring separate attribution and disposition. No change to either work item is authorized by this evidence entry.

### CI interpretation and review boundary

The 21 successful contexts, including Session Evidence, are recorded as successful results for the reported PR #1722 check run.

The three failed contexts remain failed. Their reported causes differ:

- AID-2026-415 claim-tree mismatch: structural blocker associated with the previously merged work-item tree and preserved claim binding;
- repository hygiene negative-case test: reported main-side regression unrelated to this PR diff;
- prompt-to-commit trace ratchet: reported new findings for AID-2026-101 and AID-2026-102.

These classifications are reported causal assessments and remain subject to independent exact-head verification in r11.

The 21 successful contexts do not cancel or waive the three failed contexts. Conversely, the existence of these failures does not, without causal evidence, establish that the PR #1722 diff introduced them.

This CI record does not authorize merging PR #1722, changing historical claims, retroactively ratifying either external merge, or rolling back either merge.

The AID-2026-415 work-item and review status remain `BLOCKED` pending the applicable independent review and authorized governance disposition.

## N52 — Post-r11 live PR coordinate observation

This is a post-review observation recorded after the completion of independent exact-head review r11. It supplements the historical review evidence and does not retroactively change what r11 independently observed.

PR: #1722  
PR URL: https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1722

Live PR API observation:

- Observation timestamp (UTC): `2026-11-30T05:32:58Z`
- PR state: `closed`
- API `base.sha`: `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`
- API `head.sha`: `d817bfd873de163b2ec933f0698d3787d3a0d620`

The expected r11 coordinates were:

- Base: `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`
- Head: `d817bfd873de163b2ec933f0698d3787d3a0d620`

Comparison:

- Base coordinate matches the expected r11 base: `YES`
- Head coordinate matches the expected r11 reviewed head: `YES`

This observation records the live PR API response at the stated time only. It does not establish that the PR remained unchanged before or after that observation, does not replace the archived r11 exact-head report, and does not authorize merging PR #1722.

## N53 — Third observed external merge: PR #1722

This section records the third observed external merge affecting AID-2026-415. It is a post-event evidence entry and does not retroactively alter the independent exact-head review r11.

### PR API observation

- Pull request: #1722
- Pull request URL: https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1722
- API state: `closed`
- API `merged`: `true`
- `merged_at`: `2026-11-30T05:20:09Z`
- `closed_at`: `2026-11-30T05:20:09Z`
- `merge_commit_sha`: `040e474bcae9875b3f02566c00cd923de6c9d5a5`

### Merge event observation

The pull request events contain the following sequence:

- `2026-11-30T05:20:09Z` — `closed`
- `2026-11-30T05:20:09Z` — `merged`, actor `oahcom`, commit `040e474bcae9875b3f02566c00cd923de6c9d5a5`

### Git observation

- Merged head: `d817bfd873de163b2ec933f0698d3787d3a0d620`
- Merged base: `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`
- Merge commit: `040e474bcae9875b3f02566c00cd923de6c9d5a5`
- The merge commit is an ancestor of the observed `main` tip `6edb5f942` (`git merge-base --is-ancestor` exited 0).

### Governance state at the merged head

The merged head is exactly the head reviewed by independent exact-head review r11:

- Review: r11
- Reviewed base: `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`
- Reviewed head: `d817bfd873de163b2ec933f0698d3787d3a0d620`
- Review verdict: `BLOCKED`
- Required contexts at that head: 23 success, 1 failure
- Failing context: `Work item ID claim`
- Failure: `CLAIM_TREE_MISMATCH` for AID-2026-415

The merged content did not include the subsequent F-02 PR-body clarification or F-03 evidence clarification. The r11 review archive files were also not part of the merged PR #1722 content.

### Classification and boundary

PR #1722 was merged externally while its exact-head governance review was BLOCKED. This entry records that event; it does not convert the event into an authorized or compliant merge.

The merge does not retroactively change the r11 verdict, does not resolve the AID-2026-415 claim-tree mismatch, and does not resolve the separate historical AID-2026-383 claim issue.

The successful `Work-item claim uniqueness` context remains distinct from the failing `Work item ID claim` context. It does not cancel or resolve the claim-tree mismatch.

The existing disposition remains:

`PROPOSED — NOT SIGNED — NOT EFFECTIVE`

No historical claim is deleted, rewritten, expired, rebound, replaced, or hidden. Neither PR #1617, PR #1673, nor PR #1722 is retroactively ratified by this evidence entry. No rollback or revert is authorized.

## N55 — Fourth observed external merge: PR #1740

This section records the fourth observed external merge affecting AID-2026-415. It is a post-event evidence entry and does not retroactively alter the independent exact-head review r12.

### PR API observation

- Pull request: #1740
- Pull request URL: https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1740
- API state after merge: `closed`
- API `merged`: `true`
- `merged_at`: `2026-11-30T05:57:36Z`
- `merge_commit_sha`: `733d7ab72518d62026a7f310b45260f23819a5ad`
- Merged head: `ce73eba3737446ee55cff91afd9f2448ef20d9b7`
- Merged base: `ef47699acf11782a677050aec3183234a44dc971`

### Git observation

- Merge commit: `733d7ab72518d62026a7f310b45260f23819a5ad`
- Observed `main` tip: `733d7ab72518d62026a7f310b45260f23819a5ad`

The merge commit was observed as the `main` tip after the merge. This Git observation is recorded separately from the PR API merge metadata.

### Relationship to independent review r12

The merged head is exactly the head designated for independent exact-head review r12:

- Review: r12
- Session: `6b0d10cb-1498-83ec-a693-1a9bb01c39ce`
- Recorded base: `ef47699acf11782a677050aec3183234a44dc971`
- Reviewed head: `ce73eba3737446ee55cff91afd9f2448ef20d9b7`
- Review verdict: `BLOCKED`

Review r12 independently identified that PR #1740 had been merged before the review was complete. It recorded the merge as an observed event, not an approved action.

The subsequent r12 verdict remains `BLOCKED` for the exact coordinates stated above. The external merge does not change that historical verdict.

### Classification and boundary

PR #1740 was externally merged while its independent exact-head review was in progress and before the final r12 `BLOCKED` conclusion was available.

This entry records that event only. It does not ratify or approve PR #1740, does not convert the merge into an authorized action, and does not make the AID-2026-415 proposed disposition effective.

The existing disposition remains:

`PROPOSED — NOT SIGNED — NOT EFFECTIVE`

No historical claim is deleted, rewritten, expired, rebound, replaced, or hidden by this evidence entry. No attempt to reconstruct or restore an unavailable historical claim ref is authorized. No rollback or revert is authorized.

## N55 — Historical claim-ref availability observations

This section records observations that the two historical claim refs were not available from the remote repository at the time of the checks described below.

It does not establish when, why, or by whom either ref became unavailable. It does not establish that a particular actor deleted, rewrote, expired, rebound, or replaced either historical claim. No causal relationship to PR #1722, PR #1740, or any other pull request is asserted.

### AID-2026-383

Historical claim record:

- Claim ref: `refs/heads/aid-claims/AID-2026-383`
- Historical claim commit recorded in the available evidence: `8539298179a1263793b2f8c19a3f414855b5976b`
- Recorded commit creation time: `2026-11-29T06:34:58Z`

Current remote availability observations:

- `git ls-remote origin refs/heads/aid-claims/AID-2026-383`: no output.
- GitHub ref lookup: HTTP 404, as reported by the independent r12 review.
- The ref was not present in the matching-refs results examined by that review.
- Observation timestamp(s) (UTC): `2026-11-30T06:10:57Z` (git ls-remote returned no output; GitHub ref lookup HTTP 404)

The historical commit record is retained as historical evidence. The current remote ref was not independently retrievable at the observation time.

The available observations do not establish the last time the ref was present, the time or mechanism by which it became unavailable, the responsible actor, or whether the commit remains reachable through another ref or object-retention mechanism.

### AID-2026-415

Historical claim record:

- Claim ref: `refs/heads/aid-claims/AID-2026-415`
- Previously observed claim commit: `f78b6d9cb90ae9535f881d0d93d302fcb31ef3e4`
- Previously recorded claim binding: PR #1673
- Previously observed as present during the r11 period.

Current remote availability observations:

- `git ls-remote origin refs/heads/aid-claims/AID-2026-415`: no output.
- GitHub ref lookup: HTTP 404, as reported by the independent r12 review.
- The ref was not present in the matching-refs results examined by that review.
- Observation timestamp(s) (UTC): `2026-11-30T06:10:58Z` (git ls-remote returned no output; GitHub ref lookup HTTP 404)

The earlier observation that the ref existed and the current observation that it is unavailable are distinct time-bounded observations. The available evidence does not establish when the ref became unavailable, the mechanism, or the responsible actor.

### Related claim-ref namespace observations

At the time of the reported inspection:

- 20 other refs under `refs/heads/aid-claims/` were observed.
- `refs/heads/aid-claims/AID-2026-383` and `refs/heads/aid-claims/AID-2026-415` were not among the observed refs.
- `refs/heads/work-item-claims` was observed at `a16ec29e48e825c597e563719da995bd71f63cb1`.
- Its previously observed value was `df8050340c453ac827402a075e79e70602d0db54`.

These namespace observations are recorded as separate remote-state facts. They do not establish that the `work-item-claims` ref update caused either historical claim ref to become unavailable.

### Attribution and governance boundary

The current evidence supports the statement that both historical claim refs were unavailable from the remote at the observation time.

The current evidence does not support attributing the unavailability to:
- PR #1722;
- PR #1740;
- the author or merger of either pull request;
- the repository Owner;
- any particular automation, person, or maintenance operation.

The historical claim records and their previously recorded commit identities remain part of the audit history. The absence of a currently advertised remote ref does not authorize deletion, rewriting, expiration, rebinding, replacement, or concealment of historical claim evidence.

No attempt to recreate or restore either ref is authorized by this observation.

This section does not resolve the historical AID-2026-383 or AID-2026-415 claim-governance issues and does not change AID-2026-415 from `BLOCKED`.

## N58 — Fifth observed external merge: PR #1749

PR #1749 was externally merged while AID-2026-415 remained BLOCKED.

- Pull request: #1749
- URL: https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1749
- State after merge: closed
- Merged: true
- Merged at: `2026-11-30T06:43:31Z`
- Merge commit: `cecf692f59c4525b5ba59fa90fe2c5bb137d972f`
- Merged PR head: `53a09e9de65068b5aa273544c58648ab08d9d03d`
- Merged PR base: `e8878cee1eed055aaca591ebd0f31a72ebf2cd1a`
- Merge event actor: `oahcom`
- Main tip observed after the merge: `cb342829e` (abbreviated observation; full object identity is not asserted here)

The merge event is recorded as an observed external event only. It is not retroactively ratified by this evidence entry or by subsequent corrective work. No rollback or revert is authorized.

The PR #1749 merged head contained the N55 claim-ref section Markdown-fence and heading-encoding defects and the unresolved `review-r12-prompt.md` evidence reference. The corrective commit `600c71f2ca0538dab53fd0935717a0a45f2a223c` was created and pushed after the merge. It was not included in the PR #1749 merge commit and was not part of main at the time of this observation.

This entry does not sign or activate the proposed post-merge disposition. AID-2026-415 remains BLOCKED, and the disposition remains `PROPOSED — NOT SIGNED — NOT EFFECTIVE`.

## N58 — Post-merge defect observation and corrective commit

The PR #1749 merge introduced the following archival defects into the main-line content because the merged head was `53a09e9de65068b5aa273544c58648ab08d9d03d`:

1. In `14-ai-development/work-items/AID-2026-415/evidence.md`, the N55 historical claim-ref availability section was enclosed by two stray standalone Markdown code-fence delimiters, and its heading contained the observed encoding corruption `鈥?`.
2. In `14-ai-development/work-items/AID-2026-415/review-r12-exact-head.md`, `document_metadata.evidence_reference` included `14-ai-development/work-items/AID-2026-415/review-r12-prompt.md`, which was not present at the reviewed PR #1749 head.
3. The PR #1749 body omitted `manifest.yaml` from its Files changed description. This is a PR metadata/documentation defect, not a third file-content defect in the merged repository tree.

The first two defects were present in the merged repository content. The third defect was present in the merged PR description.

A corrective commit was subsequently created and pushed:

- Corrective commit: `600c71f2ca0538dab53fd0935717a0a45f2a223c`
- Branch: `gov/aid-2026-415-audit-r12`
- Reported changed files: `evidence.md` and `review-r12-exact-head.md`
- Reported validation: six gates exited successfully
- Corrective commit status at this observation: pushed to its branch, not merged into main

The corrective changes remove the two stray code fences, restore the N55 heading, and remove the nonexistent prompt path from the r12 archive evidence references. The recorded claim-ref observation timestamps remain `2026-11-30T06:10:57Z` and `2026-11-30T06:10:58Z`.

The reported byte comparison against the source reply was not equal because the source reply still contained timestamp placeholders, whereas the repository record contains the actual observed timestamps. The reported comparison was 68 of 70 lines equal. This difference is intentional and does not authorize replacing the observed timestamps with placeholders. It does not, by itself, establish byte identity with any other source artifact.

The corrective commit has not been independently reviewed by r13 at this point. Its reported six successful validation gates are implementation-reported results until independently verified against the corrective PR's exact head.

No attribution is made concerning who introduced, approved, or caused the defects. The fact that the defects were present in the merged head does not establish an individual's intent or responsibility.

## N62 — Sixth observed external merge: PR #1754

The sixth observed external merge affecting AID-2026-415 was PR #1754.

- PR: #1754
- URL: https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1754
- State: `closed`
- Merged: `true`
- Merged at: `2026-11-30T07:33:13Z`
- Merge commit: `ed489c7ff47b4e3f445d934fd7132ced00776492`
- Merged head: `414d8ea55eed49368d4dcd2163c429abbad44f2f`

The merged PR contained the two-file corrective change:
- `evidence.md`: removal of the stray Markdown fences and restoration of the N55 heading;
- `review-r12-exact-head.md`: removal of the dangling `review-r12-prompt.md` evidence reference.

The merged head did not contain the subsequent `## Corrective archival session (PR #1754)` disclosure in `session-evidence.md`.

The disclosure was present on a follow-up branch but had not been merged at the time of this observation. Its branch presence does not establish that the disclosure is part of the main branch.

The r13 review of the merged head returned `BLOCKED`, specifically because the semantic relationship between the existing Session Evidence record and the corrective work for PR #1754 remained unverified.

This merge is recorded as an observed external event only. It does not retroactively ratify PR #1754 or its merge. No rollback, revert, or causal attribution is authorized or inferred.

The work item remains `BLOCKED`. The proposed disposition remains `PROPOSED — NOT SIGNED — NOT EFFECTIVE`.

### N65 — Seventh observed external merge: PR #1762

The following PR metadata was observed for PR #1762:

- PR: `#1762`
- Title: `docs(governance): disclose AID-2026-415 corrective archival session`
- State: `closed`
- `merged`: `true`
- `merged_at`: `2026-11-30T07:58:46Z`
- Merge commit: `10caf9276ed5dd8d7fef8a4496aaf06d36b94f27`
- Merged head: `0752bd5736b9cc6277b5d2a5bd782ca2612ff56b`
- Merged base: `0085ca713abccea73ca4088c1d8193548a9028f9`

The merged head is the exact head reviewed by the independent r13-bis review. The r13-bis verdict was `BLOCKED`, including a blocking finding that PR #1762 had been merged before the independent review and required pre-merge authority condition had been satisfied.

This is an observed historical event, not a ratification or retroactive authorization. The review verdict remains `BLOCKED`.

This is the seventh observed external merge in the AID-2026-415 history. The record does not infer the actor, authorization, or cause of the merge beyond the metadata stated above.

No historical claim ref is reconstructed, restored, rebound, or attributed by this entry.

### N65 — Correction of the observed external-merge count in Session Evidence

After PR #1762 was merged, inspection of the merged `session-evidence.md` found that the section `Corrective archival session (PR #1754)` contained the phrase `five observed external merges`.

That phrase was incorrect for the historical time period described by the section. At the time of the corrective archival work associated with PR #1754, six external merges had been observed, not five.

The historical count in `session-evidence.md` is therefore corrected from `five` to `six`. This correction preserves the time context of the corrective archival work and does not retroactively include the later PR #1762 merge in that earlier count.

Separately, as of this N65 observation, seven external merges have been observed in the AID-2026-415 governance history:

1. PR #1617
2. PR #1673
3. PR #1722
4. PR #1740
5. PR #1749
6. PR #1754
7. PR #1762

The distinction is intentional: six is the historically correct count at the time of the PR #1754 corrective archival work; seven is the cumulative observed count after the later PR #1762 merge.

The r13-bis finding concerning the incorrect `five` count remains a historical finding and is not rewritten. The correction does not change the r13-bis verdict `BLOCKED`.

All seven external merges remain observed-only. This correction does not ratify or retroactively authorize any merge.

No claim-ref history, work-item status, review status, reviewer identity, reviewed SHA field, or disposition state is changed by this correction.

### N66 — r13 and r13-bis report archival integrity observations

Two historical independent review reports for AID-2026-415 were added as separate archival files in the PR #1775 change set:

1. `review-r13-exact-head.md`
2. `review-r13-bis-exact-head.md`

The source reply files and report identities are:

**r13**

- Source reply: `reply-6b0d21e8-152053.md`
- Review session: `6b0d21e8-1d04-83ec-8bd7-4a784ea29b22`
- PR reviewed: `#1754`
- Reviewed base: `7a3d3ecff2203c07ed4a7b94ae826578696012eb`
- Reviewed head: `414d8ea55eed49368d4dcd2163c429abbad44f2f`
- Historical verdict: `BLOCKED`
- Archived path: `14-ai-development/work-items/AID-2026-415/review-r13-exact-head.md`

Reported report-body SHA-256:

- Source report body: `dcd7cee3437fc1396c4fe390406e9271ba549e8aa6d93735f9ef47399d9a09ed`
- Archived report body, excluding the added front matter and archival note: `dcd7cee3437fc1396c4fe390406e9271ba549e8aa6d93735f9ef47399d9a09ed`

The reported source and archived report-body hashes match.

**r13-bis**

- Source reply: `reply-6b0d2d42-160754.md`
- Review session: `6b0d2d42-7a14-83ec-9fc2-13dbaea27d64`
- PR reviewed: `#1762`
- Reviewed base: `0085ca713abccea73ca4088c1d8193548a9028f9`
- Reviewed head: `0752bd5736b9cc6277b5d2a5bd782ca2612ff56b`
- Historical verdict: `BLOCKED`
- Archived path: `14-ai-development/work-items/AID-2026-415/review-r13-bis-exact-head.md`

Reported report-body SHA-256:

- Source report body: `41fc968247433a2f71d6723359c20efc19e28ab3f8d521d63f8fea94e073d43a`
- Archived report body, excluding the added front matter and archival note: `41fc968247433a2f71d6723359c20efc19e28ab3f8d521d63f8fea94e073d43a`

The reported source and archived report-body hashes match.

**Archival method and integrity boundary**

The archived files include front matter conforming to the repository's existing `document_metadata` schema and an archival note preceding the original report content.

The reported hash comparison covers the original report body only. It excludes the newly added front matter and archival note. The source reply wrapper, the Owner's closing text outside the report body, and the source reply's initial `# reply for …` line were not part of the archived report body.

The report-body hashes above document the reported source-to-archive byte-identity checks. They do not represent hashes of the complete archived files.

The complete archived-file SHA-256 values were not supplied in the N66 observation; only the following prefixes were reported:

- r13 archived file: `c0b561cf…`
- r13-bis archived file: `eae4407f…`

No full-file hash is inferred from these prefixes.

Both historical reports retain their own review session identifiers, exact reviewed coordinates, findings, and `BLOCKED` verdicts. Their archival does not revise either review, retroactively authorize either reviewed PR, or change AID-2026-415 governance state.

This record documents the reported archival-integrity measurements. Any subsequent independent review should recompute the source and archived report-body hashes from the actual available files before treating the comparison as independently reverified.

### N69 — Eighth observed external merge: PR #1775

The eighth observed external merge affecting AID-2026-415 was PR #1775.

- PR: `#1775`
- URL: https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1775
- Title: `docs(governance): complete AID-2026-415 post-merge historical records`
- State after merge: `closed`
- `merged`: `true`
- `merged_at`: `2026-11-30T08:58:16Z`
- `merged_by`: `oahcom`
- Merge commit: `66236bbe959b66644dae3cf940c9832522ff54a5`
- Merged head: `687817e6d02baf068f91cef7009ca6a9a314d5ab`
- Merged base: `f21a82040d7162fa4acf20d4343ce0565a41c7cd`

#### Relationship to r14

Independent exact-head review r14 was conducted in session:

`6b0d3792-ac94-83ec-8b2c-138700d0b255`

Its assigned review coordinates were:

- Base: `58668e08f967b5a3190786e3840f5c9d3c1c5159`
- Head: `ec1d4c951c852c2b009292490cedc7ef52022c0d`

The r14 overall verdict was `BLOCKED`.

R14-F01 was a BLOCKING finding. At `2026-11-30T08:53:47Z`, the reviewer observed that the live PR coordinates had changed to:

- Base: `f21a82040d7162fa4acf20d4343ce0565a41c7cd`
- Head: `687817e6d02baf068f91cef7009ca6a9a314d5ab`

R14-F02 was also BLOCKING. The original r13 and r13-bis source reply files were not available to the r14 reviewer, so source-report-body to archived-report-body byte identity remained `NOT VERIFIED`. The reviewer independently recomputed the archived report-body hashes and found them consistent with the values recorded in N66; that result does not establish source-to-archive byte identity.

PR #1775 was merged at `2026-11-30T08:58:16Z`, after the r14 `BLOCKED` verdict and after the live-coordinate change had been observed. The merge must not be characterized as following a passing r14 review or as having received pre-merge approval from r14.

#### Commit and tree observations

The merged head `687817e6d02baf068f91cef7009ca6a9a314d5ab` was reported as an externally generated merge commit titled:

`Merge branch 'main' into gov/aid-2026-415-history-records`

Its parents were:

- `ec1d4c951c852c2b009292490cedc7ef52022c0d` — the prior PR head;
- `f21a82040d7162fa4acf20d4343ce0565a41c7cd` — the updated main base.

The reported comparison against the prior PR head found nine main-side changed files associated with AID-2026-395/AID-2026-438 and CI changes. The five AID-2026-415 files from PR #1775 were reported unchanged by that merge-main update.

The merge commit for PR #1775 was:

`66236bbe959b66644dae3cf940c9832522ff54a5`

The main tip after the merge was observed at that same SHA. The main tree was reported to contain both archived historical review reports:

- `review-r13-exact-head.md`
- `review-r13-bis-exact-head.md`

These observations document repository state and ancestry. They do not establish prior authorization or retroactively change the r14 verdict.

#### Classification and governance boundary

PR #1775 is recorded as the eighth observed external merge in the AID-2026-415 history.

This is an observed event only. It does not ratify, authorize, approve, or validate the merge. It does not convert the r14 verdict to PASS, does not establish a pre-merge review of the merged head, and does not change the historical r14 findings.

The eight external merges remain observed-only.

No claim-ref history is reconstructed, restored, rebound, deleted, rewritten, or attributed by this record. The observations do not establish when, why, how, or by whom either historical claim ref became unavailable.

The AID-2026-415 work-item status and review status remain `BLOCKED`. `reviewer_identity` remains `NOT_AVAILABLE`. `reviewed_base_sha` and `reviewed_head_sha` remain `null`.

The disposition remains:

`PROPOSED — NOT SIGNED — NOT EFFECTIVE`

No rollback, revert, or retroactive ratification is authorized by this evidence entry.

### N69 — R14-F02 source-reply availability limitation

Independent exact-head review r14 reported that the original source reply files for the r13 and r13-bis reviews were not available within the reviewer's accessible environment.

The source reply files were reported to be held on the delegated execution host at:

- `D:\code\chatgpt-session-ops\scripts\accounts\acct2\replies\reply-6b0d21e8-152053.md`
- `D:\code\chatgpt-session-ops\scripts\accounts\acct2\replies\reply-6b0d2d42-160754.md`

The r14 reviewer did not have access to those host-local files. Their existence and possession were reported by the execution side; the files were not independently inspected by the r14 reviewer.

Accordingly, r14 independently recomputed the archived report-body hashes and found them consistent with the corresponding values recorded in N66:

- r13 archived report-body hash: `dcd7cee3437fc1396c4fe390406e9271ba549e8aa6d93735f9ef47399d9a09ed`
- r13-bis archived report-body hash: `41fc968247433a2f71d6723359c20efc19e28ab3f8d521d63f8fea94e073d43a`

However, the source-report-body hashes could not be independently recomputed by the r14 reviewer from the original source reply files. The source-to-archive byte-identity comparison therefore remains:

`NOT VERIFIED`

The independently recomputed archive hashes establish only the hash values of the archived report bodies. They do not establish that the unavailable source reply bodies are byte-identical to those archived bodies.

The source reply files are not added to the repository by this record. No claim is made that the r14 reviewer inspected those files, and no source-to-archive byte-identity result is upgraded from `NOT VERIFIED`.

R14-F02 remains a historical BLOCKING finding in the r14 report. This evidence note does not rewrite that finding, alter the r14 verdict, or retroactively change the review result.

If a future authorized reviewer obtains the original source reply files through an independently accessible and reproducible process, that reviewer may perform a new source-to-archive byte comparison and record the result as a new observation. Such a later result must not rewrite the historical r14 report.

No AID-2026-415 status, review field, disposition, or historical claim ref is changed by this note.

### N70 — Ninth observed external merge: PR #1788

**Classification:** OBSERVED-ONLY — NOT RATIFIED

PR #1788 was externally merged at `2026-11-30T09:31:49Z`.

Observed metadata supplied for this record:

| Field | Value |
|---|---|
| Repository | `oahcom/AiMemoryBrainArchitecture` |
| PR | #1788 |
| Merged | `true` |
| Merged at | `2026-11-30T09:31:49Z` |
| Merged by | `oahcom` |
| Merge commit | `451dac04de09ae8b6e9843f4088acdbed72e62a9` |
| Merged head | `946622c5a71e566cdbc08210e9d5394abdaaaec1` |
| Merged base | `035881e7b3a15a48a54c559546cb70713fbf7f45` |

The merged PR head `946622c5a71e566cdbc08210e9d5394abdaaaec1` was reported as an external merge-main commit with ordered parents:

1. `0fb0d90f616b5640daf5d0ad4cf699dab6537042`
2. `035881e7b3a15a48a54c559546cb70713fbf7f45`

The resulting merge commit became the reported main tip:

`451dac04de09ae8b6e9843f4088acdbed72e62a9`

The PR-4 three-file content was reported unchanged by the merge-main advancement.

#### R15 initial coordinate gate

Requested coordinates:

- Base: `927de900ba22f596a15e46ae31d5e3991f3dab30`
- Head: `0fb0d90f616b5640daf5d0ad4cf699dab6537042`

Observed live coordinates:

- Base: `035881e7b3a15a48a54c559546cb70713fbf7f45`
- Head: `946622c5a71e566cdbc08210e9d5394abdaaaec1`

Both coordinates mismatched.

R15-F01: BLOCKING — initial coordinate mismatch.

R15-F02: OBSERVED — PR #1788 was already externally merged.

R15-F03: The original report's remaining findings and unperformed-check classification must be preserved verbatim. The review did not proceed beyond the coordinate gate.

Overall verdict:

`BLOCKED — REVIEW TERMINATED`

No r15 PASS was produced.

Remaining checks:

`NOT PERFORMED / NOT VERIFIED`

#### Historical merge count

The cumulative observed external merge count is nine:

#1617, #1673, #1722, #1740, #1749, #1754, #1762, #1775, and #1788.

#### Governance boundary

AID-2026-415 remains `BLOCKED`.

`review.status` remains `BLOCKED`.

`reviewer_identity` remains `NOT_AVAILABLE`.

`reviewed_base_sha` and `reviewed_head_sha` remain `null`.

Disposition remains:

`PROPOSED — NOT SIGNED — NOT EFFECTIVE`

No historical claim ref is reconstructed, restored, recreated, rebound, replaced, hidden, or newly attributed.

No external merge is ratified. No rollback or revert is authorized.

The ninth merge is recorded as an observed external event only.

### N71 — Temporary Hold on New PR Creation for AID-2026-415

**Decision classification:** Proposed procedural safeguard pending explicit Owner confirmation.

#### Rule

New PR creation for AID-2026-415 governance-history work is temporarily suspended.

Until the Owner explicitly establishes and authorizes the next-stage review and merge-authorization procedure, activity is limited to preserving and accurately archiving existing historical evidence.

#### Rationale

Nine external merges have been observed while AID-2026-415 remained BLOCKED.

Independent review attempts r13, r13-bis, r14, and r15 did not produce a completed passing pre-merge review.

The r15 review terminated at its initial coordinate gate because both the live base and live head differed from the assigned immutable coordinates.

PR #1788 was already merged when this mismatch was observed.

The repeated workflow has not provided a reliable opportunity to complete independent review before external merging.

Creating another PR under the same unresolved workflow would repeat the established failure pattern.

#### Permitted activities

1. Archive existing independent review reports without rewriting their findings.
2. Preserve observed external merge metadata and Git ancestry evidence.
3. Correct archival references and documentation metadata.
4. Run read-only validation on historical records.
5. Preserve all existing governance invariants.

#### Prohibited activities

1. Creating another PR for AID-2026-415 governance-history work under the unresolved workflow.
2. Treating an external merge as independent review approval.
3. Treating post-merge review as retroactive authorization.
4. Modifying branch protection, rulesets, or automated merge configuration under this archival instruction.
5. Reconstructing, restoring, recreating, rebinding, replacing, or newly attributing historical claim refs.
6. Rewriting historical review reports or findings.
7. Authorizing rollback or revert.

#### Reopening condition

New PR creation may resume only after an explicit Owner decision establishes:

- the intended review model;
- the required ordering of review and merge;
- the identity and authority of the merge decision-maker;
- the mechanism preventing automatic merging from being represented as independent review approval;
- the required final review coordinates and evidence.

That decision must be recorded separately.

#### Governance state

AID-2026-415 remains BLOCKED.

`review.status`: `BLOCKED`

`reviewer_identity`: `NOT_AVAILABLE`

`reviewed_base_sha`: `null`

`reviewed_head_sha`: `null`

Disposition:

`PROPOSED — NOT SIGNED — NOT EFFECTIVE`

The nine external merges remain observed-only.

This procedural safeguard is not an Owner signature, an effective disposition, or merge authorization.
