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
        - "14-ai-development/work-items/AID-2026-383/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Every result below was produced in this working tree by the quoted command. No CI result and no merge SHA for this correction is claimed."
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
    canonical_scope: "Execution and audit evidence for the AID-2026-383 post-merge governance record correction."
    canonical_scope_id: "ai-development/aid-2026-383-execution-evidence"
    canonical_scope_keywords:
      - "AID-2026-383"
      - "post-merge disposition"
      - "record correction"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# What this work item closes

PR #1500 was merged by external automation on `2026-11-29T03:54:25Z` as squash
commit `3b2456d288cffcea04328e6f8736b2032ff38579`, whose only parent is
`a30cd767b5a9df0f367cab5706096cba775445ad`. The GitHub PR reviews API returned
an empty list. No independently verified merge-time PR-body snapshot is
available. The archived seventh-round post-merge review artifact quotes
`Disposition: BLOCKED`, `Review state: NOT_REVIEWED`, and
`Actual merge commit SHA: NOT MERGED`. These are r7-artifact quotations only;
they are not independently verified merge-time PR-body contents. The r7
reviewer identity is `NOT_RECORDED`, and its timestamp is `NOT_VERIFIED`.
The seventh-round post-merge exact-head review of
`d2be277a7e900eac029040e2588dd15aaeafbb07` concluded `BLOCKED`. Its quoted
body values and its review conclusion are preserved as historical evidence,
not upgraded into a verified merge-time body snapshot.

This work item closes the resulting record gap and nothing else:

| Gap | Before | After |
|---|---|---|
| PR #1500 merge outcome in the record | PR body said `NOT MERGED`, disposition `BLOCKED` | PR body records the squash merge, the single parent, the actor, the timestamp and the empty reviews API |
| Owner disposition | absent | `post-merge-disposition.md`, signed `2026-11-29T05:15:54Z`, no retroactive exception |
| Post-merge review | only in a session transcript | `post-merge-review.md`, verbatim, behind a metadata wrapper |
| AID-2026-361 status | `IN_REVIEW`, review `PENDING`, identities `NOT_AVAILABLE` | top-level `BLOCKED`, nine-key `review.status: BLOCKED`, `implementation.status: IMPLEMENTED`, real merge metadata |
| INDEX AID-2026-361 row | `IN_REVIEW — PR #1500 open` | post-merge facts, review `BLOCKED`, Owner acceptance `NOT_RECORDED` |

# Files changed

- `14-ai-development/work-items/AID-2026-383/` — `manifest.yaml`,
  `evidence.md`, `session-evidence.md`, `prompt-v1.md`, `post-merge-review.md`,
  `post-merge-disposition.md`.
- `14-ai-development/work-items/AID-2026-361/manifest.yaml` — governance fields
  corrected; scope, prompt pin, session-evidence block and test list unchanged.
- `14-ai-development/work-items/INDEX.md` — AID-2026-361 row refreshed,
  AID-2026-383 row appended.

`AID-2026-268/manifest.yaml` is not changed by this PR. The third
session-evidence identifier normalization originating in main-side PR #1570
was independently landed by upstream PR #1619 (commit `695040001`), which
carried blob `27ae7444…`. The PR #1617 pre-correction head
`21cf456d` also carried blob `27ae7444…`. The current main tree observed at
dispatch (`349e8402`) carries blob
`90053b1d1b78f1c31cc91d23d86eb5ecfbd1d18b`, which includes the later
`# Original recorded value:` comment. The corrected PR #1617 head
`6578b9ec` carries that same `90053b1d1b78f1c31cc91d23d86eb5ecfbd1d18b`
blob as current main. Thus the pre-correction tree was not byte-identical to
current main for this manifest; the corrected head is. The manifest is absent
from this PR's diff. Accordingly, AID-2026-268 is not listed in this work
item's `implementation.files_changed` and is not claimed as an action
performed by AID-2026-383.

No checker, test, workflow, required-context or branch-protection file is
touched.

# Case table (input → expected → actual)

| # | Input | Expected | Actual |
|---:|---|---|---|
| 1 | AID-2026-361 `review` block | exactly nine keys, `status: BLOCKED` with non-empty `blocker_reason`, both SHAs present | pass |
| 2 | AID-2026-361 `implementation.status` | `IMPLEMENTED` | pass |
| 3 | AID-2026-383 manifest | schema-v2 top-level keys all present | pass |
| 4 | AID-2026-383 `documentation[].path` | every path exists in the Git tree | pass |
| 5 | INDEX | one row per work-item directory, no duplicate AID | pass |
| 6 | Index row refresh | old AID-2026-361 activity cells replaced, no cell left claiming the carrier is open | pass |
| 7 | Ranged hygiene | zero new review-contract findings relative to the base | pass |

```markdown
# Local validation provenance and limitations

The following command outputs were previously recorded by the operator as
having been produced against commit
`d9c803da12da218328c20e8a6e13a59b01e14698`. They are retained as historical
operator-reported observations only. They are not independently reproduced
results for the r9 head, the PR #1617 merge commit, or the current main tip.

The r9 exact-head review found that `d9c803da` is not an ancestor of the
r9 evidence-carrying commit. Their histories diverge from merge-base
`d73d52bd9cac91990bb803a6e28bbb81eef6e142`. The relevant files also differ:
the `scripts/governance/session_evidence/validate.py` blob and the
`tests/session_evidence/test_validate.py` content at `d9c803da` do not match
those in the r9 tree. Therefore, the historical d9 outputs do not establish
the behavior or validation result of the r9 tree.

## Historical operator-reported outputs — not r9 validation

| Command | Previously reported output | Provenance status |
|---|---|---|
| `python scripts/check_traceability.py --index-only` | `0 requirements / 189 work items / 0 errors / 142 warnings`; exit `0` | Operator-reported for d9; not reproduced for r9 |
| `python scripts/ci/check_manifest_blob_pins.py --commit HEAD` | `manifests=190 pins=362 ok=362 mismatch=0 path_missing=0 incomplete=0 unbound=0; ledger_records=2`; exit `0` | Operator-reported for d9; not reproduced for r9 |
| `python scripts/ci/check_repository_hygiene.py --base d73d52bd9cac91990bb803a6e28bbb81eef6e142 --head d9c803da12da218328c20e8a6e13a59b01e14698` | `review_contract_violation_count=0; manifests=189; in_scope=174; excluded_by_record_type=5; unrecognized=10; violations=0; 7 new paths admitted; merge_base=d73d52bd9cac91990bb803a6e28bbb81eef6e142`; exit `0` | Operator-reported for d9; not reproduced for r9 |
| `python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json` | `AC4 violations: 36 manifest(s); Other schema violations: 119 manifest(s)`; exit `0` | Operator-reported for d9; exit `0` does not mean zero reported baseline violations |
| `python scripts/ci/check_line_endings.py` | `2275 files inspected, 0 binary skipped, 0 violations`; exit `0` | Operator-reported for d9; not reproduced for r9 |
| `python scripts/ci/check_session_identity.py` | `89 violations, 89 baselined, 0 new; no_evidence_section=33`; exit `0` | Operator-reported for d9; not reproduced for r9 |
| `python scripts/check_document_management.py --require-changed origin/main` | `PASS (incremental): no GOV-DOC-002 violations; 1001 classified, 365 unclassified`; exit `0` | Operator-reported for d9; not reproduced for r9 |

## Historical-value reconciliation

Earlier counts such as 138/141 traceability warnings, 181/187 manifests,
332/330 blob pins with two missing paths, and 180/186 hygiene manifests are
retained only as observations from their respective earlier trees. The d9
values in the table above are later operator-reported observations, but the
r9 review did not independently reproduce them.

No value in these historical tables is asserted as a result for r9 head
`8c362c40016e81a9b5ead9189e32b70ac4d1372d`, merge commit
`bb759e89869af8114c70322ea9dfdb021b1ead1c`, or current main. No local
command output is represented as a GitHub Actions result.

## GitHub Actions evidence is separate

The r9 review reported that all 24 GitHub Actions contexts on PR #1617 head
`8c362c40016e81a9b5ead9189e32b70ac4d1372d` completed successfully. That is
GitHub-hosted exact-head check evidence, not a reproduction of the local
commands listed above. The merge commit's 18 successful contexts are a
separate merge-commit observation; `Session identity preflight` was skipped.

The exact-head check results do not retroactively constitute an independent
review approval. The PR reviews API returned an empty list, and the r9
independent review concluded `BLOCKED`.

A future local verification must name its exact commit SHA, use the validator
and test files from that same tree, preserve the complete command output and
exit code, and state whether the tested commit is the PR head, merge commit,
or current main. No such new local rerun is claimed by this record.

# Not claimed

No CI result, merge SHA, Owner acceptance or independent review of this
correction is asserted. `AID-2026-361` remains `BLOCKED`; signing the post-merge
disposition is not acceptance. The 171 base review-contract findings are carried
as a previously reported historical measurement and were not recomputed here.
