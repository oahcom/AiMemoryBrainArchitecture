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
was independently landed by upstream PR #1619 (commit `695040001`). The
AID-2026-268 manifest is byte-identical between the upstream main tree and
this branch's pre-correction tree, and it is absent from this PR's diff.
Accordingly, AID-2026-268 is not listed in this work item's
`implementation.files_changed` and is not claimed as an action performed by
AID-2026-383.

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

# Test output

```
$ python scripts/ci/check_work_item_registry.py --tree HEAD
{"check": "registry.scan", "code": "REGISTRY_SCAN_COMPLETE", "parsed": 0, "registry_files": 0, "status": "PASS", ...}
{"duplicate_ids": 0, "exit_code": 0, "incomplete": 0, "overall": "PASS", "violations": 0, ...}
exit=0

$ python scripts/check_traceability.py --index-only
PASS TRACEABILITY: 0 requirements / 180 work items / 0 errors / 138 warnings
exit=0

$ python scripts/ci/check_line_endings.py
Line-ending check: 2213 files inspected, 0 binary skipped, 0 violations.
exit=0

$ python scripts/ci/check_repository_hygiene.py --base a4db2520... --head <this head>
Review contract ... review_contract_violation_count=0 baseline_source=base
Work-item index membership ... directories=191 linked=191
Work-item manifest consistency ... manifests=180 in_scope=165 ... violations=0
Repository new-file admission passed: 6 new path(s) checked.
exit=0
```

# Validation run in this working tree

| Command | Result |
|---|---|
| `python scripts/ci/check_work_item_registry.py --tree HEAD` | `overall: PASS`, `violations: 0`, exit 0 (registry file set is empty in this tree) |
| `python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json` | `Manifest schema v2: total=181 compliant=62`; exit 0 under the pinned baseline; `AID-2026-383` is not listed among the violations |
| `python scripts/check_traceability.py --index-only` | `PASS TRACEABILITY: 0 requirements / 180 work items / 0 errors / 138 warnings`, exit 0 |
| `python scripts/ci/check_line_endings.py` | 2213 files inspected, 0 violations, exit 0 |
| `python scripts/ci/check_repository_hygiene.py --base a4db2520... --head <this head>` | exit 0; `review_contract_violation_count=0`, `baseline_source=base`, `directories=191 linked=191`, `manifests=180 violations=0`, 6 new paths admitted |
| `python scripts/ci/check_manifest_blob_pins.py --commit HEAD` | `manifests=181 pins=332 ok=330 mismatch=0 path_missing=2 incomplete=0 unbound=0`; exit 1 only because of the two pre-existing `PATH_MISSING` entries for `AID-2026-261/prompt-v1.md`, which are also present at the base commit |

All commands were run in this working tree at the commit that contains this
file. The exact head SHA is recorded on the pull request; no CI result is
claimed here.


# Not claimed

No CI result, merge SHA, Owner acceptance or independent review of this
correction is asserted. `AID-2026-361` remains `BLOCKED`; signing the post-merge
disposition is not acceptance. The 171 base review-contract findings are carried
as a previously reported historical measurement and were not recomputed here.
