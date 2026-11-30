---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-439/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring record; repository application, local tests, CI, independent review and Owner acceptance are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-439"
      - "Issue #1702"
      - "DUAL-AUTHORITY A-to-B projection registration"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Evidence — AID-2026-439

Work item: AID-2026-439
Pull request: #1733 (`feat/dual-authority-linkage`)
Tracking Issue: #1702
Registered against head: d88fd250ca41c41197d7a7713b00bfe74fa91780
Base used for `base_commit_sha`: origin/main `3c948e2d42fa20f88dff81ec1c8a3206d76259c8` (fetched at registration time)

## Why this work item exists

The required context `Session Evidence` failed twice on PR #1733 with a single
validator message:

```
MISSING: Issue #1685: reference does not resolve to an Issue
```

`#1685` is a pull request, not an Issue (`GET /issues/1685` returns a
`pull_request` object), so the PR body's `Related issue(s)` field did not
resolve. After that reference is corrected the validator proceeds to the next
missing body field (`PR: missing AI-assisted work declaration`).

`AI-assisted work: YES` obliges a `Work Item ID` and therefore a manifest with
a canonical `session_evidence` entry; no work item covered PR #1733, so this one
was created. The validator was not changed.

## Allocation

Command (single controlled writer, A create-only then B projection):

```
python scripts/ci/claim_work_item.py --id AID-2026-439 --pull-request 1733 \
  --repository oahcom/AiMemoryBrainArchitecture \
  --source-branch feat/dual-authority-linkage
```

Output:

```
CLAIMED AID-2026-439; A authority; B projection updated
```

Exit code 0 (CLAIMED: A and B both verified).

- A ref: `refs/heads/aid-claims/AID-2026-439` = `5ae9671416ea4596c903b46ff8112208d15af75f`
  ("claim(AID-2026-439): create-only claim record", 2026-11-30T06:39:07Z).
- `AID-2026-428` was the first candidate and was refused
  (`CLAIM REFUSED: AID-2026-428 is already held by A`, claimed
  2026-11-30T03:37:10Z before this work); the number was not reused and the
  refused id was not substituted silently.

## Files added by this work item

- 14-ai-development/work-items/AID-2026-439/manifest.yaml
- 14-ai-development/work-items/AID-2026-439/session-evidence.md
- 14-ai-development/work-items/AID-2026-439/prompt-v1.md
- 14-ai-development/work-items/AID-2026-439/evidence.md
- 14-ai-development/work-items/INDEX.md (one registration row)

No source file, test, workflow, validator, branch-protection setting or
required-context list is modified by this registration.

## Prompt snapshot

`prompt-v1.md` is a RECONSTRUCTED SNAPSHOT (original execution prompt
NOT_RETRIEVED, provenance NOT_VERIFIED). Its pins:

- bytes: 4364
- SHA-256: ed24fead2b184b4afafc864a8d817fdd12c9355c33176491f6bb915b53ab61e2
- git blob SHA: c42a3382056d8bf2b14a0e999c9b64e2da5237d8

## Local verification at registration time

```
python scripts/ci/test_work_item_claims.py      -> Ran 24 tests ... OK
python scripts/ci/test_work_item_uniqueness.py  -> OK
python scripts/ci/test_claim_work_item_id.py    -> exit 0
```

`test_claim_work_item_id.py` prints `VIOLATION:` lines by design; those are
fixture expectations, and its process exits 0.

These are local measurements on the recorded head. They are not a GitHub
Actions result. No CI pass, merge, independent review or Owner acceptance is
asserted.
