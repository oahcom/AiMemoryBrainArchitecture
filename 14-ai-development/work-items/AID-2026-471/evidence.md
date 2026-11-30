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
        - "14-ai-development/work-items/AID-2026-471/manifest.yaml"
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
    canonical_scope: "Implementation evidence for AID-2026-471: post-merge ownership handling in the work-item uniqueness gate."
    canonical_scope_id: "ai-development/aid-2026-450-implementation-evidence"
    canonical_scope_keywords:
      - "AID-2026-471"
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

# AID-2026-471 — Implementation evidence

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

### 8.1 Pre-patch regression: RED

The new authoritative-ledger integration regression failed before the production patch was applied. The failure occurred at `self.assertPass(push_result)`:

```text
AssertionError: 1 != 0 : VIOLATION: AID-2026-450 is already CLAIMED in the claim ledger by pull request 42 (oahcom/AiMemoryBrainArchitecture)
WORK-ITEM UNIQUENESS: VIOLATION (base=81b3607c13c7785e619d42535a0216f5e25f994e head=798d63834a7d9c6567914d01455ef1bc8b59d933 candidate_ids=1 target_ids=0 introduced=1 shared=0 duplicate_declarations=0 claim_refs=1 registry=refs/remotes/origin/work-item-claims (436e6c0e68d393deef585c0137221cb2b6342c35) historical_reserved=0)
FAILED (failures=1)
```

The quoted output retains `AID-2026-450` because that was the fixture ID at the time of the captured pre-patch run; the work item was subsequently renumbered to `AID-2026-471`.

### 8.2 Post-patch authoritative-ledger regression: GREEN

The regression was rerun against the corrected implementation. Its three ownership cases produced:

1. Authoritative registry, identity-free post-merge push: PASS.
2. Authoritative registry, exact owning PR and repository: PASS.
3. Authoritative registry, same PR number but a foreign repository: VIOLATION.

The regression continues to exercise authoritative ledger loading and A-claim ref validation. It does not bypass or remove the authoritative projection.

### 8.3 Full uniqueness test suite: GREEN

Command:

```text
python -X utf8 scripts\ci\test_work_item_uniqueness.py
```

Recorded result:

```text
Ran 29 tests in 48.201s

OK
```

### 8.4 Same-commits real-history reproduction: GREEN

The patched checker was run against the same base and head commits that had produced the recorded CI push failure:

```text
python -X utf8 scripts/ci/check_work_item_uniqueness.py --base 58668e08f --head 9546e86ae --registry-ref refs/remotes/origin/work-item-claims --remote origin
```

Recorded output:

```text
NOTE: HISTORICAL_RESERVED AID-2026-438 holds a ledger reservation but no A projection; it stays permanently reserved and its original evidence is not rewritten
WORK-ITEM UNIQUENESS: PASS (base=58668e08f967b5a3190786e3840f5c9d3c1c5159 head=9546e86ae8fc5b6f85c57b3dda90ffcd0c6527d1 candidate_ids=225 target_ids=224 introduced=1 shared=224 duplicate_declarations=0 claim_refs=34 registry=refs/remotes/origin/work-item-claims (ff85551dc4a6393ae1962e5329b15f2d5a6cf100) historical_reserved=1)
exit=0
```

The unpatched checker returned the recorded ownership VIOLATION for this same command and these same commits. The patched checker returns PASS, with `introduced=1`, `claim_refs=34`, and the authoritative registry still loaded.

### 8.5 Base-tree ownership protections: GREEN

The two existing tests that failed under the earlier, over-broad patch both pass with the corrected implementation:

- `test_abandoned_claim_blocks_forever`
- `test_id_claimed_by_another_pull_request_is_rejected`

Those invocations do not supply `registry_ref`; they exercise base-tree ledger mode. The exemption is therefore not applied to them. An invocation without authoritative-registry identity-free post-merge context still cannot establish ownership from a missing PR identity, and blocking base-tree claims remain blocking.

### 8.6 PR #1809 exact-head CI

PENDING. The exact-head CI result for PR #1809 has not yet been read and is not claimed as passing.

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

`#1809`

Base:

`267733e311cff37c1c852d49343bdabfa1c1b0b0`

Head:

`NOT_YET_RECORDED`

Independent reviewer:

`NOT_ASSIGNED`

Owner acceptance:

`NOT_RECORDED`

Final verification:

`NOT_YET_RECORDED`
