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

# Exact-head verification

All commands below were run against exact PR head
`6578b9ec7fdc67a0869b9b3189b6fdb3b191a46b`.

The earlier values retained in the preceding historical test record were
produced on an earlier tree and are not the results for this exact head.
The current exact-head measurements supersede those earlier measurements
for the current verification record; they do not rewrite the historical
fact that the earlier commands produced their earlier outputs.

## Current exact-head command results

```text
$ python scripts/check_traceability.py --index-only
PASS TRACEABILITY: 0 requirements / 186 work items / 0 errors / 141 warnings
exit=0

$ python scripts/ci/check_manifest_blob_pins.py --commit HEAD
main=6578b9ec7fdc67a0869b9b3189b6fdb3b191a46b manifests=187 pins=356 ok=356 mismatch=0 path_missing=0 incomplete=0 unbound=0
ledger_records=2
exit=0

$ python scripts/ci/check_repository_hygiene.py --base 349e840281b2af99b944bac6e9a5eea738ab0040 --head 6578b9ec7fdc67a0869b9b3189b6fdb3b191a46b
review_contract_violation_count=0
Work-item manifest consistency version=2026-11-29.1 manifests=186 in_scope=171 excluded_by_record_type=5 unrecognized=10 violations=0
Repository new-file admission passed: 6 new path(s) checked.
merge_base=f31cd40ec597606d7a9a7fc6812ea821f3b0d45a
exit=0

$ python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json
AC4 violations: 36 manifest(s)
Other schema violations: 119 manifest(s)
exit=0

$ python scripts/ci/check_line_endings.py
Line-ending check: 2263 files inspected, 0 binary skipped, 0 violations.
exit=0

$ python scripts/ci/check_session_identity.py
SESSION IDENTITY: 89 violations, 89 baselined, 0 new
SESSION IDENTITY INVENTORY: no_evidence_section=33
exit=0

$ python scripts/check_document_management.py --require-changed origin/main
PASS (incremental): no GOV-DOC-002 violations; 992 classified, 365 unclassified
exit=0
```

## Reconciliation with earlier recorded values

| Check | Earlier recorded value | Earlier source / status | Current exact-head value |
|---|---|---|---|
| Traceability warnings | `138 warnings` | Earlier `evidence.md` test output, produced on an earlier head with an earlier work-item inventory | `141 warnings`; 186 work items; 0 errors; exit 0 |
| Manifest inventory in blob-pin check | `manifests=181` | Earlier `evidence.md` validation, produced before the current tree and inventory | `manifests=187`; 356 pins; exit 0 |
| Blob-pin result | `pins=332 ok=330 path_missing=2`, exit 1 | Earlier `evidence.md` validation; the two missing paths were reported as pre-existing at that earlier base | `pins=356 ok=356 path_missing=0 mismatch=0 incomplete=0 unbound=0`, exit 0 |
| Hygiene manifest inventory | `manifests=180` | Earlier `evidence.md` test output, using an earlier base/head comparison | `manifests=186`; 0 violations; 6 new paths admitted; exit 0 |

The earlier blob-pin failure (`path_missing=2`, exit 1) and the earlier
traceability count (`138 warnings`) are historical outputs from an earlier
head. They must not be represented as results from
`6578b9ec7fdc67a0869b9b3189b6fdb3b191a46b`. The current exact-head blob-pin
run reports all 356 pins valid and no missing paths. The current traceability
run reports 141 warnings, not 138.

The manifest-schema command exits 0 under the supplied pinned baseline while
reporting 36 AC4 violations and 119 other schema violations. Exit 0 is the
observed command result; it is not a claim that those reported baseline
violations are zero.

The hygiene comparison used base
`349e840281b2af99b944bac6e9a5eea738ab0040` and exact head
`6578b9ec7fdc67a0869b9b3189b6fdb3b191a46b`. Its reported merge base was
`f31cd40ec597606d7a9a7fc6812ea821f3b0d45a`.

These are operator-produced local command outputs preserved in this record.
They are not GitHub Actions results, and they do not substitute for
successful exact-head CI. The `Session Evidence` CI failure caused by the
formatted PR-body field is tracked separately in the PR body and must be
rerun after that field is corrected.

# Not claimed

No CI result, merge SHA, Owner acceptance or independent review of this
correction is asserted. `AID-2026-361` remains `BLOCKED`; signing the post-merge
disposition is not acceptance. The 171 base review-contract findings are carried
as a previously reported historical measurement and were not recomputed here.
