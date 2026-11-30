---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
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
      last_verified_date: "2026-11-30"
      last_verification_note: "Normalized coordination brief used as the executed-prompt snapshot; provenance and digest are not independently verified in this document."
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
    canonical_scope: "Normalized coordination prompt snapshot for AID-2026-450"
    canonical_scope_id: "ai-development/aid-2026-450-prompt"
    canonical_scope_keywords:
      - "coordination-brief"
      - "claim-ref-durability"
      - "work-item-uniqueness"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Executed prompt snapshot — AID-2026-450

## Role

Author the implementation and documentation artifacts for PR #1752 in
`oahcom/AiMemoryBrainArchitecture`. The user is the repository operator and
applies the authored output byte-for-byte. Do not claim to modify the
repository, execute local commands, push, or update the pull request.

## Repository facts

- Base branch: `main`.
- Base commit: `58668e08f`.
- Branch: `fix/aid-claim-ref-durability`.
- Supplied head: `be89a16f1f4efe00d182cbf499e3b1bada0048cb`.
- PR title: `feat(governance): keep AID occupancy durable when a claim ref is deleted`.
- Work Item ID: `AID-2026-450`.
- The supplied head contains `main` at `68ea15d87`.
- The PR has two red required checks and one content conflict.

## Required repository behavior

Preserve the actual repository gate contracts:

- The manifest must contain the required work-item fields and valid
  documentation and session-evidence structures.
- Session evidence must contain role, actual AI input, and AI-visible
  output sections.
- The PR body must declare AI-assisted work, a canonical session-evidence
  path, a real linked Issue, the Work Item ID, and a per-Issue mapping table.
- A pre-policy Issue without an AI-assisted-work declaration must be mapped
  as `LEGACY_UNDECLARED` with `N/A`.
- The session manifest entry for that Issue must use `issue_refs: []`.
- New Markdown must be placed inside a governed root or receive a justified
  reviewed exception.
- Do not weaken a validator, baseline, required check, or test.

## Conflict-resolution requirements

Resolve the three supplied conflict regions in
`scripts/ci/check_work_item_uniqueness.py`.

Preserve main's newer claim-ref machinery:

- `PERMANENT_STATUSES`
- `BLOCKING_STATUSES`
- `RELEASED_STATUSES`
- `list_aid_claim_refs`
- `fetch_aid_claim_refs`
- `read_aid_claim_records`
- `a_claim_authorises`

Also preserve this branch's historical snapshot mechanism:

- `CLAIM_SNAPSHOT`
- `load_claim_ref_history(base)`
- The `WORK_ITEM_ID_ALREADY_RESERVED` check for
  `introduced & claim_history`
- The summary counter for `claim_ref_history`

Keep both summary counters:

- `claim_refs`
- `claim_ref_history`

Retain minimal, alphabetically ordered imports and all existing exit codes
and message prefixes. Do not remove tests or alter baselines.

## Authority-document placement

Move `scripts/ci/aid-claims/AUTHORITY.md` to:

`14-ai-development/adr/aid-claim-ref-durability.md`

Update internal self-references to the destination. The destination is in
the governed root and pair-exempt ADR prefix. Do not add an unnecessary
bilingual exception.

## Linked-Issue attribution

Do not link PR #1733 as an Issue.

Use Issue #1741, titled "One entry point for both work-item claim
authorities (AID-2026-436)", as the related Issue. It predates the
2026-12-01T00:00:00Z policy effective instant and has no AI-assisted-work
declaration. The PR body must use `LEGACY_UNDECLARED` and `N/A` for its
mapping row. The manifest session entry must use an empty Issue list.

## Supplied technical facts

The supplied Git-only measurements dated 2026-11-30 establish:

- Live claim refs numbered 20 and then 21 twenty-one minutes later.
- AID-2026-438 appeared during that interval.
- `git fetch --prune` reported deleted tracking refs for
  AID-2026-420, 421, 422, 423, and 426.
- Twenty-two previously existing refs are now gone:
  034, 336, 382, 383, 387, 388, 396, 408, 410, 411, 413, 414, 415,
  416, 417, 418, 419, 420, 421, 422, 423, and 426.
- Nineteen of the twenty-two original commits are unreachable from every
  origin ref; 034 is reachable only through `aid-claim-candidates/`.
- No repository code deleting these refs was found by the supplied
  `.github` and `scripts` grep.
- Twenty-one of the twenty-two identifiers have merged PRs; 409 and 412
  also have merged PRs while their refs survive.
- The deletion actor is not identified.

The corrected model is A as allocation linearization authority and B/D
as durable occupancy records. A_ever records historical claim-ref
occupancy. Missing refs are not recreated.

The integrity detector reconciles A_now, A_ever, B, and D. Its violation
codes include `MISSING_A`, `CHANGED_SHA`, `UNREGISTERED_A`,
`A_ONLY_ALLOCATION`, `DUPLICATE_OCCUPANCY`, `MISSING_B`, `MISSING_D`,
and `STATE_MISMATCH`.

The supplied detector run reports:

- A_NOW_COUNT: 21
- A_EVER_COUNT: 52
- B_COUNT: 219
- D_COUNT: 217
- A_ONLY_ALLOCATION: AID-2026-424, AID-2026-425, AID-2026-428,
  and AID-2026-438

These are pre-existing findings, not permission to repair records or
suppress the detector.

## Deliberately prohibited actions

- Do not recreate deleted refs.
- Do not delete live refs.
- Do not rewrite ledger rows.
- Do not modify existing manifests.
- Do not change branch protection or rulesets.
- Do not identify an actor without audit evidence.
- Do not claim final-head CI success, independent review, merge, or Owner
  acceptance unless actual evidence is supplied.

## Required outputs

Produce:

1. Three complete conflict-region replacement blocks.
2. The chosen authority-document destination and complete document.
3. Complete manifest, evidence, session-evidence, and this prompt snapshot.
4. The AID-2026-450 INDEX row.
5. A complete PR body with corrected Issue attribution, technical facts,
   resolution description, and mandatory Session Evidence fields.

Use only explicitly permitted placeholders for session identity and
post-application prompt/head/base pins. The operator computes actual
digests, byte counts, blob SHAs, and final commit identities.
