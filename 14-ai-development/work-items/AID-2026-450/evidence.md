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
        - "14-ai-development/work-items/AID-2026-450/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Initial reproductions, CI identifiers and source-code measurements are operator-supplied; the regression test and post-patch CI evidence remain pending independent reproduction and review."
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
    canonical_scope: "Implementation evidence for AID-2026-450: post-merge ownership handling in the work-item uniqueness gate."
    canonical_scope_id: "ai-development/aid-2026-450-implementation-evidence"
    canonical_scope_keywords:
      - "AID-2026-450"
      - "check_work_item_uniqueness.py"
      - "post-merge ownership"
      - "A/B/D allocation projection"
      - "GOV-DOC-002"
      - "Work-item claim uniqueness"
      - "issue tracking"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-450 — Implementation evidence

## 1. Defect statement

The work-item uniqueness checker incorrectly rejects a post-merge push
when the candidate introduces a newly allocated work-item ID whose
authoritative claim belongs to the pull request that produced the merge.

The defect is the asymmetry between the A-claim authority path and the
B-ledger authority path.

An identity-free push is post-merge. Ownership has already been decided
by the pull-request-time atomic claim. The push must retain allocation
and projection validation but must not re-evaluate ownership against an
unidentified pull request.

## 2. First measured reproduction: PR #1756

Measured locally at commit:

`9546e86ae`

The commit is the squash merge of PR #1756, which introduced
`AID-2026-438`.

The authoritative claim branch was fetched at:

`bd8ebd3f5`

Command:

```powershell
python -X utf8 scripts\ci\check_work_item_uniqueness.py `
    --base 58668e08f `
    --head 9546e86ae `
    --registry-ref refs/remotes/origin/work-item-claims `
    --remote origin
```

Observed:

```text
NOTE: HISTORICAL_RESERVED AID-2026-438 holds a ledger reservation but no A projection; ...
VIOLATION: AID-2026-438 is already CLAIMED in the claim ledger by pull request 1756 (oahcom/AiMemoryBrainArchitecture)
WORK-ITEM UNIQUENESS: VIOLATION (base=58668e08f... head=9546e86ae... candidate_ids=225
target_ids=224 introduced=1 shared=224 duplicate_declarations=0 claim_refs=30
registry=refs/remotes/origin/work-item-claims (bd8ebd3f5...) historical_reserved=1)
```

Control command, using the identical base and candidate but without
authoritative-ledger arguments:

```powershell
python -X utf8 scripts\ci\check_work_item_uniqueness.py `
    --base 58668e08f `
    --head 9546e86ae
```

Observed:

```text
WORK-ITEM UNIQUENESS: PASS (base=58668e08f... head=9546e86ae... introduced=1 shared=224
duplicate_declarations=0 claim_refs=0 registry=absent (no ledger in either tree))
```

The difference is the authoritative-ledger path, not the candidate tree.

## 3. Second measured reproduction: PR #1733

The same failure was measured at commit:

`58668e08f`

This is the squash merge of PR #1733, which introduced
`AID-2026-439`.

With the authoritative ledger:

```text
VIOLATION: AID-2026-439 is already CLAIMED in the claim ledger by pull request 1733
```

Without the authoritative ledger:

```text
WORK-ITEM UNIQUENESS: PASS (... introduced=1 ...)
```

## 4. Negative control: merge introducing no new ID

Measured at:

`f21a82040`

Command:

```powershell
python -X utf8 scripts\ci\check_work_item_uniqueness.py `
    --base 9546e86ae `
    --head f21a82040 `
    --registry-ref refs/remotes/origin/work-item-claims `
    --remote origin
```

Observed:

```text
WORK-ITEM UNIQUENESS: PASS (... introduced=0 ...)
```

This isolates the failure to newly introduced identifiers.

## 5. CI evidence

GitHub workflow run:

`46383408129`

Workflow:

`Architecture document management gate`

Event:

`push`

Commit:

`9546e86ae`

Two required contexts failed.

### 5.1 GOV-DOC-002 metadata checks

Job:

`GOV-DOC-002 metadata checks`

Failing step:

7 — `Enforce work-item uniqueness against the current target base`

Independent document-management check:

```text
python -X utf8 scripts\check_document_management.py --require-changed 58668e08f

PASS (incremental): no GOV-DOC-002 violations; 1114 classified, 365 unclassified
```

The document-management checker does not reference the claim ledger.
The uniqueness step is the cause of the combined job failure.

### 5.2 Work-item claim uniqueness

Job:

`Work-item claim uniqueness`

Failing step:

4 — `Enforce work-item claim uniqueness`

Both failures originate in the same uniqueness checker and occur on
the push event.

## 6. Source-code contradiction

The workflow comment at lines 140–143 states:

```bash
# A push to main is post-merge: the atomic claim already decided
# ownership before the merge. The push run keeps the tree rule and
# does not re-evaluate claim ownership against a pull request that
# the event does not carry.
```

The push invocation at line 352 is:

```bash
run_checker "$PUSH_BEFORE" "$CANDIDATE_SHA"
```

The helper still supplies:

```bash
--registry-ref refs/remotes/origin/work-item-claims
--remote origin
```

It supplies no `--pull-request` or `--repository`.

The A-claim implementation already has the required identity-free
post-merge exemption:

```python
def a_claim_authorises(record: dict, pull_request: int | None) -> bool:
    if record.get("status") != "CLAIMED":
        return False
    if pull_request is None:
        return True
```

The B-ledger implementation does not:

```python
def is_own_claim(claim: dict, pull_request: int | None, repository: str | None) -> bool:
    return (
        claim.get("status") == "CLAIMED"
        and pull_request is not None
        and repository is not None
        and claim.get("pull_request") == pull_request
        and claim.get("repository") == repository
    )
```

The ledger conflict loop invokes this function for every
blocking claim, even when the candidate is a post-merge push.

Consequently, an identity-free push treats the originating PR's own
claim as a conflicting claim.

The defect is the difference in post-merge handling between the
two authorities.

## 7. Chosen repair

Checker-level only.

The B-ledger ownership-conflict map is constructed only when
`pull_request is not None`.

The patch does not change:

- Ledger loading.
- Authoritative registry selection.
- Remote A-claim enumeration.
- A-claim record validation.
- Duplicate declaration detection.
- A∪B∪D allocation.
- WORK_ITEM_ID_ALREADY_RESERVED.
- WORK_ITEM_PROJECTION_INCOMPLETE.
- WORK_ITEM_ID_UNALLOCATED.
- A_B_PROJECTION_MISMATCH.
- HISTORICAL_RESERVED.
- Pull-request-time identity enforcement.

The workflow continues supplying the authoritative ledger and remote
on push.

## 8. Regression evidence

The authoritative-ledger regression uses a real bare Git remote.

It creates:

- A candidate introducing one work-item ID;
- an A claim ref and corresponding A record;
- a B ledger row projecting that exact A commit;
- a push-shaped checker invocation without PR identity;
- a positive control using the exact PR and repository;
- a negative control using the same PR number in another repository.

### 8.1 Pre-patch red

Status: PENDING OPERATOR EXECUTION.

Expected result:

```text
FAIL: test_post_merge_push_skips_ownership_but_keeps_authoritative_projection
```

Expected first execution:

```text
VIOLATION: AID-2026-450 is already CLAIMED in the claim ledger by pull request 42 (oahcom/AiMemoryBrainArchitecture)
WORK-ITEM UNIQUENESS: VIOLATION (... introduced=1 ... claim_refs=1 ...)
```

Actual red run ID:

`<RED_TEST_RUN_ID>`

Actual captured output:

`<OPERATOR_TO_INSERT_VERBATIM>`

### 8.2 Post-patch green

Status: PENDING OPERATOR EXECUTION.

Expected result:

```text
test_post_merge_push_skips_ownership_but_keeps_authoritative_projection ... ok

Ran 1 test

OK
```

The push execution must PASS.

The exact PR execution must PASS.

The foreign-repository execution must VIOLATE.

Actual green run ID:

`<GREEN_TEST_RUN_ID>`

Actual captured output:

`<OPERATOR_TO_INSERT_VERBATIM>`

### 8.3 Full test suite

Command:

```powershell
python -X utf8 scripts\ci\test_work_item_uniqueness.py
```

Status: PENDING.

Result:

`<OPERATOR_TO_INSERT_VERBATIM>`

### 8.4 Full CI

Implementation PR:

`NOT_YET_OPENED`

Head:

`NOT_YET_RECORDED`

Workflow run:

`<FULL_CI_RUN_ID>`

Required contexts:

- `GOV-DOC-002 metadata checks`
- `Work-item claim uniqueness`

Expected result: both PASS.

No CI success, independent review, merge, or Owner acceptance is asserted
until the corresponding evidence is supplied.

## 9. Competing PR #1780

PR #1780:

`fix/work-item-uniqueness-claim-identity-20261130`

Supplied head:

`6918da9c`

Supplied base:

`e7ecf40dc`

Supplied mergeable state:

`dirty`

Its pull-request identity changes are already present on main.

Its push change removes the authoritative-ledger and remote arguments.

That change is rejected because it disables A∪B∪D validation.

The selected repair changes only the checker and preserves both
authoritative sources.

## 10. Remaining disposition

Tracking issue:

`#1796`

Implementation PR:

`NOT_YET_OPENED`

Base:

`267733e311cff37c1c852d49343bdabfa1c1b0b0`

Head:

`NOT_YET_RECORDED`

Independent reviewer:

`NOT_ASSIGNED`

Owner acceptance:

`NOT_RECORDED`

Final verification:

`<VERIFICATION_TIMESTAMP_UTC>`
