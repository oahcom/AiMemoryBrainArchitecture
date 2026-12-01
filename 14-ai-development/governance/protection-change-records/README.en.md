---
document_metadata:
  domain: ai-development
  role: reference
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Branch protection change records

Append-only record of every known change to the `main` branch protection
configuration, plus the authority under which the approved baseline was
changed.

## What this mechanism can and cannot do

The repository is owned by a personal account. `GET /orgs/oahcom/audit-log`
returns `404`, and no other actor-level source exists, so **the identity of the
person or token that mutated branch protection cannot be established**. That gap
is structural, not a defect in this directory.

> This mechanism provides continuous state-drift detection and traceable baseline governance. It does not provide complete actor-level auditability or guarantee detection of transient changes that occur and revert between observations.

Concretely:

- A periodic snapshot detects drift that persists between samples. It cannot see
  a change that was made and reverted between two samples.
- A record must never name the detector as the mutator. When the actor is
  unknown, `attribution.status` is `unattributable` and `attribution.actor` is
  `null`.
- `change.changed_at` carries the mutation time only when evidence proves it.
  Otherwise it is `null` with `changed_at_status: unknown`. A PR merge time is
  **not** evidence of a protection mutation time: a baseline-sync PR merges
  after the fact.
- `change.observed_interval` bounds the window in which the change is known to
  have happened, when the exact time is unknown.

## Three separate objects

| Object | Answers |
|---|---|
| `scripts/ci/baselines/protection-fingerprint.json` | what the repository has **approved** |
| `records/PCR-*.yaml` | what was **observed** to change, and whether it can be attributed |
| `scripts/ci/check_protection_change_records.py` | whether the record set is **complete, append-only and truthful** |

None substitutes for another. A live configuration is not an approval, and an
approval is not a substitute for live observation.

## Rules enforced by `check_protection_change_records.py`

1. Every record validates against `schema.json`, and the file name equals
   `record_id`.
2. `record_id` is unique.
3. Records present on the base ref are immutable: no edit, no deletion.
4. A new record must cite an `AID` whose
   `14-ai-development/work-items/<AID>/manifest.yaml` exists.
5. A change to `fingerprint` in `scripts/ci/baselines/protection-fingerprint.json`
   requires a new record whose `change.after.contexts_count` equals the new
   baseline context count. Editing the JSON number alone is not an approval,
   even when the live platform already reports that number.
6. An `unattributable` record may not name an actor and may not assert
   `changed_at`.
7. A record marked `retrospective_unattributed` must be unattributable; an
   `approved_with_aid` record must cite an AID.
8. `completeness: partial` may not carry a `fingerprint` payload. Partial
   recovery is recorded as partial; it is never dressed up as a full
   observation.

## Adding a record

1. Claim a real work item (`scripts/ci/claim_work_item_id.py`) — never invent an
   AID.
2. Copy the current baseline fingerprint, apply the change, and record
   `before` / `after` / `diff` from real observations.
3. Add `records/PCR-<year>-<nnn>.yaml`. Never edit an existing file.
4. If the baseline changes, the same PR must contain the record: the two are a
   single unit of approval.

## History

`records/` carries the retrospective backfill of the drift that was found but
never recorded while the repository had no such mechanism:

| Record | Change | Attribution |
|---|---|---|
| `PCR-2026-001` | `strict` true → false → true | unattributable |
| `PCR-2026-002` | contexts 16 → 19 | unattributable |
| `PCR-2026-003` | contexts 19 → 22 | unattributable |
| `PCR-2026-004` | contexts 22 → 23 | unattributable |

Backfilled records are marked `retrospective_unattributed`. They do not assert
that the change was approved when it happened; they assert that it happened, was
found, and cannot be attributed.
