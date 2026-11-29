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
        - "14-ai-development/work-items/AID-2026-382/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Every command output below was produced by the implementing session on 2026-11-29; no independent reproduction is claimed."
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
    canonical_scope: "Evidence for AID-2026-382: create-only claim refs, checker verdicts and the two-request race."
    canonical_scope_id: "ai-development/aid-2026-382-evidence"
    canonical_scope_keywords:
      - "AID-2026-382"
      - "evidence"
      - "aid-claims"
      - "race"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-382 evidence

Authority for the design: `reply-6b0a78a3-173051.md` (p76), sections 1-7.
This record does not restate the design; it records what was measured.

## 1. Baseline

| Item | Value |
|---|---|
| `origin/main` at first fetch | `f732d3a4cc91a2c9a1e24c5b104dc34768899af8` |
| `origin/main` at branch creation | `f3ecac630a13fbaae8bf4edddcd16167311f5dce` |
| Live branch protection `strict` | `true` (not `false`) |
| Merge queue | absent (HTTP 404 on `branches/main/merge-queue`) |
| `enforce_admins` | `true` |
| `allow_force_pushes` | `false` |
| Required contexts at measurement | 16 |

The p76 premise "may coexist with `strict=false`" holds either way: `strict`
governs base freshness, not the claim check. The live value is recorded here
because it differs from the assumption in the task text.

## 2. Existing implementation that this change does not replace

`scripts/ci/check_work_item_uniqueness.py` (518 lines) already contains a
ledger path:

| Lines | Symbol | Role |
|---|---|---|
| 137 | `record_identity` | reads `work_item_id` / `aid` / `work_item.proposed_id` |
| 200 | `build_id_map` | id -> manifest paths inside one tree |
| 260 | `load_claims` | reads a ledger YAML from the target tree |
| 311 | `load_authoritative_registry` | reads schema v1/v2 from `--registry-ref` |
| 393 | `is_own_claim` | exempts only a matching `CLAIMED` record |
| 409 | `check` | tree duplicates + claim blocking |

That ledger is a file (`14-ai-development/work-items/registry/work-item-claims.yaml`,
schema v2, 172 claims) on `refs/heads/work-item-claims`, consumed by
`.github/workflows/document-management.yml:49-90` under the job name
`GOV-DOC-002 metadata checks`.

p76 rejects a file ledger as the occupancy authority. This change adds the
create-only ref system beside it and does **not** edit the legacy path:
retiring it would change a required context that other open pull requests
depend on. The conflict is recorded as a follow-up, not silently resolved.

## 3. Incident evidence

### 3.1 AID-2026-327 / PR #1495

- `79b38c944` = `docs(AID-2026-327): record Owner D-10 cursor authority decision (#1495)`,
  merged 2026-11-28T03:11:54Z.
- `22f8d09d4` = `merge origin/main and renumber the work item to AID-2026-341 (327 was claimed by #1495)`.

Two branches held 327; the loser had to renumber. The scan-before-write rule
existed and still lost, because nothing made the write itself atomic.

### 3.2 AID-2026-292 / PR #1467

- `#1467` (closed, unmerged) head `df393073e` carries
  `14-ai-development/work-items/AID-2026-292/manifest.yaml`.
- `origin/main` also carries an `AID-2026-292` manifest (`id_status: ASSIGNED`,
  merged through `#1483`).

One merged work item and one abandoned branch used the same id. Under p76 this
is an `ABANDONED` tombstone for the losing allocation, and the id is never
reissued; `migrate_work_item_claims.py` classifies it and stops rather than
picking a winner.

### 3.3 The re-scan that mattered

The first scan (main `f732d3a4`) reported max `AID-2026-380` and 381 free.
Twenty minutes later, at `96e01d9d`, 381 existed on an origin ref. The claim
was therefore made for 382. This is the failure mode the scan rule exists for,
observed in this session.

## 4. Implementation

| File | Purpose |
|---|---|
| `scripts/ci/claim_work_item_id.py` | six-step writer; 201 only prints `CLAIMED` |
| `scripts/ci/check_work_item_claims.py` | tree-external checker; exit 0/1/2 |
| `scripts/ci/aid-claims/schema.yaml` | policy, statuses, tombstone rule |
| `scripts/ci/aid-claims/records/README.md` | record location and read rule |
| `scripts/ci/aid-claims/events/README.md` | event refs and event types |
| `.github/workflows/work-item-id-claim.yml` | job `Work item ID claim` |
| `scripts/ci/migrate_work_item_claims.py` | inventory/verify/plan/apply/verify-remote |
| `scripts/ci/test_claim_work_item_id.py` | 17 offline tests |
| `scripts/ci/test_aid_claim_race.ps1` | real two-request race |

One implementation decision p76 leaves open: a record cannot contain the SHA of
the commit that contains it. `provenance.claim_commit` therefore carries the
literal `SELF`, and the checker resolves it to the ref's object SHA and rejects
any other literal that does not equal it.

## 5. Test output

```
python scripts/ci/test_claim_work_item_id.py
...
Ran 17 tests in 16.271s
OK
```

Covered: 201/409/422 classification; record shape and UTC RFC 3339; happy path
plus candidate cleanup; `ALREADY_CLAIMED` is read-only; two-thread race has one
winner and a third attempt cannot move the ref; principal mismatch rejected
before any write; invalid id and manifest path rejected; valid claim passes;
unclaimed id fails; `ABANDONED`/`EXPIRED`/`MERGED` are not reusable; record id
mismatch; manifest path mismatch; PR binding mismatch; missing record on the
claim commit; unreadable ledger exits 2; `--verify-all`; workflow wiring.

## 6. Real concurrency experiment

Disposable private repository `oahcom/aimb-claim-race-lab`, two candidate
commits `8c3d964e23c995091c8691ebbc24df7c47179e8c` (principal `race-a`) and
`7ccf585ae7620e6488b590108cb24cc489978e03` (principal `race-b`), both pushed
before the race. Two `POST /git/refs` requests are issued before either
response is awaited.

### Trial 1 — AID-2099-001

```
A status=422 sha=8c3d964e23c995091c8691ebbc24df7c47179e8c
A body={"message":"Reference already exists","documentation_url":"https://docs.github.com/rest/git/refs#create-a-reference","status":"422"}
B status=201 sha=7ccf585ae7620e6488b590108cb24cc489978e03
B body={"ref":"refs/heads/aid-claims/AID-2099-001",...,"object":{"sha":"7ccf585ae7620e6488b590108cb24cc489978e03","type":"commit",...}}
final sha=7ccf585ae7620e6488b590108cb24cc489978e03
repost status=422 final_after_repost=7ccf585ae7620e6488b590108cb24cc489978e03
PASS: exactly one create succeeded; final ref=7ccf585ae7620e6488b590108cb24cc489978e03
```

### Trial 2 — AID-2099-002, candidate order swapped

```
A status=201 sha=7ccf585ae7620e6488b590108cb24cc489978e03
A body={"ref":"refs/heads/aid-claims/AID-2099-002",...,"object":{"sha":"7ccf585ae7620e6488b590108cb24cc489978e03","type":"commit",...}}
B status=422 sha=8c3d964e23c995091c8691ebbc24df7c47179e8c
B body={"message":"Reference already exists","documentation_url":"https://docs.github.com/rest/git/refs#create-a-reference","status":"422"}
final sha=7ccf585ae7620e6488b590108cb24cc489978e03
repost status=422 final_after_repost=7ccf585ae7620e6488b590108cb24cc489978e03
PASS: exactly one create succeeded; final ref=7ccf585ae7620e6488b590108cb24cc489978e03
```

### Assertions

| Assertion | Trial 1 | Trial 2 |
|---|---|---|
| exactly one `201` | PASS (B) | PASS (A) |
| the other is `409`/`422` | PASS (422) | PASS (422) |
| final SHA is one of the two candidates | PASS (`7ccf585a`) | PASS (`7ccf585a`) |
| re-POST with the other SHA cannot move the ref | PASS (422, unchanged) | PASS (422, unchanged) |

The disposable repository could not be deleted with the available token
(no `delete_repo` scope); it is private and holds only the two test
tombstones. This is recorded rather than hidden.

## 7. Claim

```
python scripts/ci/claim_work_item_id.py claim --work-item-id AID-2026-382 --issue 1532 \
  --source-branch fix/2026-11-29-aid-claim-create-only-refs
CLAIMED AID-2026-382
claim_ref: refs/heads/aid-claims/AID-2026-382
create_status: 201
claim_commit: aca8d9991f1a26f744563cfc149bbb3196453cd3
expires_at: 2026-12-13T03:44:34Z
candidate_cleanup_status: 204
```

## 8. Limits

- The race proves this GitHub environment's observed behaviour. GitHub publishes
  no linearizability guarantee for ref creation; that evidence boundary stays.
- `Work item ID claim` is not added to required checks in this change. Until it
  is, the scheme is collaborative occupancy, not a closed gate.
- The legacy `work-item-claims` file ledger still exists and still decides
  `GOV-DOC-002 metadata checks`. Two authorities coexist until the legacy path
  is retired.
