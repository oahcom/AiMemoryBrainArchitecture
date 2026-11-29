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
`a30cd767b5a9df0f367cab5706096cba775445ad`. At merge time the PR body still
recorded `Disposition: BLOCKED`, `Review state: NOT_REVIEWED` and
`Actual merge commit SHA: NOT MERGED`, and the GitHub PR reviews API returned an
empty list. The seventh-round post-merge exact-head review of
`d2be277a7e900eac029040e2588dd15aaeafbb07` concluded `BLOCKED` for that
governance-record conflict.

This work item closes the resulting record gap and nothing else:

| Gap | Before | After |
|---|---|---|
| PR #1500 merge outcome in the record | PR body said `NOT MERGED`, disposition `BLOCKED` | PR body records the squash merge, the single parent, the actor, the timestamp and the empty reviews API |
| Owner disposition | absent | `post-merge-disposition.md`, signed `2026-11-29T05:15:54Z`, no retroactive exception |
| Post-merge review | only in a session transcript | `post-merge-review.md`, verbatim, behind a metadata wrapper |
| AID-2026-361 status | `IN_REVIEW`, review `PENDING`, identities `NOT_AVAILABLE` | top-level `BLOCKED`, nine-key `review.status: BLOCKED`, `implementation.status: IMPLEMENTED`, real merge metadata |
| INDEX AID-2026-361 row | `IN_REVIEW — PR #1500 open` | post-merge facts, review `BLOCKED`, acceptance `PENDING` |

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
# Exact-head verification

All commands below were run against PR head
`d9c803da12da218328c20e8a6e13a59b01e14698`.

The commit carrying this verification record is later than the tested head
and changes documentation only. The validation inputs and implementation
tree examined by these commands were not changed by that documentation-only
commit. These results therefore describe the tested `d9c803da` tree; they
are not represented as commands rerun against the later commit carrying
this record.

## Current exact-head command results

| Command | Exact-head result | Exit |
|---|---|---:|
| `python scripts/check_traceability.py --index-only` | `0 requirements / 189 work items / 0 errors / 142 warnings` | `0` |
| `python scripts/ci/check_manifest_blob_pins.py --commit HEAD` | `manifests=190 pins=362 ok=362 mismatch=0 path_missing=0 incomplete=0 unbound=0; ledger_records=2` | `0` |
| `python scripts/ci/check_repository_hygiene.py --base d73d52bd9cac91990bb803a6e28bbb81eef6e142 --head d9c803da12da218328c20e8a6e13a59b01e14698` | `review_contract_violation_count=0; manifests=189; in_scope=174; excluded_by_record_type=5; unrecognized=10; violations=0; 7 new paths admitted; merge_base=d73d52bd9cac91990bb803a6e28bbb81eef6e142` | `0` |
| `python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json` | `AC4 violations: 36 manifest(s); Other schema violations: 119 manifest(s)` | `0` |
| `python scripts/ci/check_line_endings.py` | `2275 files inspected, 0 binary skipped, 0 violations` | `0` |
| `python scripts/ci/check_session_identity.py` | `89 violations, 89 baselined, 0 new; no_evidence_section=33` | `0` |
| `python scripts/check_document_management.py --require-changed origin/main` | `PASS (incremental): no GOV-DOC-002 violations; 1001 classified, 365 unclassified` | `0` |

## Reconciliation with earlier recorded values

| Check | Earlier recorded value | Earlier source / status | Current tested-head value |
|---|---|---|---|
| Traceability warnings | `138 warnings` / later `141 warnings` | Earlier evidence snapshots produced on earlier trees and inventories | `142 warnings`; 189 work items; 0 errors; exit 0 |
| Manifest inventory in blob-pin check | `manifests=181` / later `manifests=187` | Earlier evidence snapshots produced on earlier trees | `manifests=190`; 362 pins; exit 0 |
| Blob-pin result | `pins=332 ok=330 path_missing=2`, exit 1; later `pins=356 ok=356 path_missing=0`, exit 0 | Earlier evidence snapshots produced on earlier trees | `pins=362 ok=362 path_missing=0 mismatch=0 incomplete=0 unbound=0`, exit 0 |
| Hygiene manifest inventory | `manifests=180` / later `manifests=186` | Earlier evidence snapshots produced on earlier base/head comparisons | `manifests=189`; 0 violations; 7 new paths admitted; exit 0 |
| Line-ending inventory | Earlier count not retained as the current result | Earlier evidence snapshot | `2275 files inspected; 0 violations`; exit 0 |
| Document-management inventory | Earlier count not retained as the current result | Earlier evidence snapshot | `1001 classified; 365 unclassified`; exit 0 |

The earlier values are historical outputs from earlier trees and inventories.
They are not results for tested head
`d9c803da12da218328c20e8a6e13a59b01e14698`. The values in the current
tested-head column supersede those earlier values for this verification
record without rewriting the historical record of what the earlier runs
reported.

The manifest-schema command reports the pinned-baseline counts shown above
while exiting `0`; this is not a claim that the reported baseline violation
counts are zero.

The hygiene comparison used base
`d73d52bd9cac91990bb803a6e28bbb81eef6e142` and tested head
`d9c803da12da218328c20e8a6e13a59b01e14698`. Its reported merge base was
`d73d52bd9cac91990bb803a6e28bbb81eef6e142`.

These are local operator-produced command outputs, not GitHub Actions
results. The tested-head GitHub Actions results are recorded separately
in the PR description. The documentation-only commit carrying this record
does not convert these outputs into a rerun on that later commit.
```

# Not claimed

No CI result, merge SHA, Owner acceptance or independent review of this
correction is asserted. `AID-2026-361` remains `BLOCKED`; signing the post-merge
disposition is not acceptance. The 171 base review-contract findings are carried
as a previously reported historical measurement and were not recomputed here.
