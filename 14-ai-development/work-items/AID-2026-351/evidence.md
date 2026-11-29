---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-351/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Figures in this record were produced by operator-run commands on 2026-11-29; no independent reproduction is claimed."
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
    canonical_scope: "Record for AID-2026-351; this record does not establish normative requirements or acceptance."
    canonical_scope_id: "ai-development/aid-2026-351-record"
    canonical_scope_keywords:
      - "AID-2026-351"
      - "markdown link integrity"
      - "ratchet"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-351 — Evidence

## E1 — the corrected measurement

```
md files            1549
path-shaped links    792
dangling              20
```

Extraction: fenced blocks and inline code spans are blanked first; then `](target)` and
`[label]: target`; `scheme:` / `#anchor` / `<template>` / `{placeholder}` targets are skipped;
relative targets resolve against the referencing file's directory.

## E2 — why the earlier figure was wrong

The earlier record said 1167 files, 21982 references and 2320 dangling. It resolved every
relative target from the repository root, so a correct `../../governance/x.md` inside
`docs/en/.../` was reported as dangling. Re-running with per-file resolution gives 20.

## E3 — the gate refuses to grow

```
$ python scripts/ci/check_markdown_link_integrity.py --tree HEAD
::error::baseline entry is no longer dangling; remove it from the baseline: 14-ai-development/work-items/AID-2026-321/session-evidence.md -> AID-2026-321/manifest.yaml
```

That entry was the single disagreement between the operator's generator and the checker. The
baseline was then regenerated with the checker's own `--write-baseline`, which shrank it from 21
to 20 entries:

```
$ python scripts/ci/check_markdown_link_integrity.py --tree HEAD --write-baseline
baseline written: 20 entries
$ python scripts/ci/check_markdown_link_integrity.py --tree HEAD
Markdown link integrity: PASS (20 pre-existing dangling references)
```

## E4 — the tests found two implementation bugs

The first generated implementation (a) extracted `<template>` as the target `template` instead
of dropping it, and (b) the generated test asserted that `a/b/source.md` + `../../outside.md`
normalises to `../outside.md`, which is arithmetically wrong (`a/b/../../` is the repository
root, so the result is `outside.md`). The first was fixed in the implementation; the second was
fixed in the test by using `../../../outside.md`.

## E5 — test reachability

`check_test_reachability.py` fails a new `test_*.py` that no workflow executes. The first push
of AID-2026-347 failed `Repository hygiene (hard gate)` for exactly this reason. Both new
self-tests are now wired:

```
$ python scripts/ci/check_test_reachability.py
Test reachability: 89 test files, 89 reachable, 0 unreachable
```

## E6 — gate results

```
python -m unittest scripts.ci.test_check_markdown_link_integrity   15 tests, OK
check_markdown_link_integrity.py --tree HEAD                       PASS (20 pre-existing)
check_test_reachability.py                                         89/89 reachable
check_repository_hygiene.py --base origin/main --head HEAD          exit 0
```

## E7 — what is not claimed

No CI run, review verdict or acceptance decision is claimed. None of the 20 pre-existing
dangling references is fixed here.

## E8 — three corrections the gate found in itself

Landing the ratchet exposed three problems, all fixed before the pull request went
green. None of them changed the ratchet's semantics: it still only adds failures.

**E8.1 — a prose example was read as a link.** `AID-2026-349/prompt-v1.md:100`
describes a wording as `[原文件名](documentation-gaps 里)`. The extractor accepted
any trailing text before the closing parenthesis as a title, so it read
`documentation-gaps` as a target. CommonMark allows a title only when it is
quoted or parenthesised; the regex now requires that, and the phrase is literal
text again. One test covers it.

**E8.2 — the baseline had to shrink, not grow.** After merging `main`, two entries
(`05-memory-runtime/retrieval-engine.md` and `working-set-and-cache.md` →
`phase-3.5-forget-suppression-and-cursor-consumption.md`) stopped dangling, because
AID-2026-349 replaced those links with a disclosure. The checker refused to write
a baseline that added the E8.1 entry, which is the ratchet working as designed. The
baseline was regenerated by the checker itself and went from 20 to 18 entries.

```
$ python scripts/ci/check_markdown_link_integrity.py --tree HEAD --write-baseline
baseline written: 18 entries
$ python scripts/ci/check_markdown_link_integrity.py --tree HEAD
Markdown link integrity: PASS (18 pre-existing dangling references)
```

**E8.3 — one work item, two session records.** `Session Evidence` rejects two
manifest entries that share one `session_evidence_ref`. The corrective round is
recorded separately in `session-evidence-2.md`.

## E9 — the review contract arrived after this branch started

`Repository hygiene` began requiring the nine-key `review:` block on every new
work-item manifest (#1500). The first push of this branch used the older
`status`/`note` shape and was rejected as `REVIEW_CONTRACT_INVALID`. The manifest
now declares:

```yaml
review:
  required: true
  status: PENDING
  implementation_identity: "user-authorized operator (delegated by account owner)"
  reviewer_identity: NOT_AVAILABLE
  evidence_refs: []
  blocker_reason: null
  exception_ref: null
  reviewed_base_sha: null
  reviewed_head_sha: null
```

`PENDING` is the honest value: no independent reviewer has been assigned, and this
record does not claim one.
