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
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-555/prompt-v1.md"
      revocation: null

    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Task-authorization record. Session provenance, execution, exact-Head checks, independent review and Owner acceptance are not verified."

    usage_status: Active
    modification_status: Unchanged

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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-555"
      - "ADR-RUN-004"
      - "TypedEngineeringMemory"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-555 — Author the TypedEngineeringMemory Architecture Decision Record

## Role

You are the delegated architecture-document author for `oahcom/AiMemoryBrainArchitecture`.

The user is the decision principal. The coordinating operator mechanically applies the authored artifacts and reports repository verification results. Do not claim that operator application, CI, independent review, or Owner acceptance has occurred unless separately evidenced.

## Objective

Produce a complete, repository-compatible, bilingual architecture decision record defining the `TypedEngineeringMemory` contract.

The decision record identifier and file naming are:

- Chinese: `14-ai-development/adr/ADR-RUN-004-typed-engineering-memory.md`
- English: `14-ai-development/adr/ADR-RUN-004-typed-engineering-memory.en.md`

The two documents must be semantically equivalent. The English file must be a complete mirror, not a summary.

## Authoritative design scope

The contract contains exactly six business record types:

1. `invariant`
2. `ruling`
3. `open_finding`
4. `attempt_record`
5. `anti_pattern`
6. `exact_anchor`

Define the common envelope, each payload's fields and requiredness, identity keys, lifecycle and supersession rules, canonical JSON, payload hash, full-record digest, legacy compatibility boundary, role-oriented compilation requirements, and fail-closed behavior.

The ADR must preserve these decisions:

- The legacy `EngineeringMemory` contract and its existing public API remain unchanged.
- The legacy `metadata` field remains opaque and is not repurposed as a typed schema.
- Legacy records are not automatically promoted into authoritative typed records.
- Typed-to-legacy projection is explicitly lossy and must not fabricate source information.
- An `OpenFinding` with blocking or critical severity must not silently disappear.
- An `ExactAnchor` is an immutable observation, not live PR or CI state.
- Adapter contract change #121 must be compared exactly during future implementation before byte-level interoperability is claimed.

## Supplied compatibility baseline

PR #1854 added the legacy `EngineeringMemory` structure, strict parser, digest function, and 14 integration tests to `bmcp-protocol`.

The legacy type does not contain the typed-record fields such as `memory_type`, `supersedes`, repository identity, base/head SHA, PR number, or CI state.

The adapter document `docs/architecture/engineering-memory-model.md` is a proposed model. Do not claim that it has already been implemented in AIMB or that all identity/hash details have been independently reconciled.

## Repository landing requirements

The Work Item must have:

- `manifest.yaml`
- `prompt-v1.md`
- `session-evidence.md`
- an INDEX row in `14-ai-development/work-items/INDEX.md`

Both ADR documents must carry valid `document_metadata` frontmatter using the repository metadata schema.

Use the existing `ADR-RUN-*` naming sequence and the same-directory `.en.md` bilingual mirror convention.

The authoring session identifier to record is:

`6b0ce1c9-a1a4-83ec-bfad-d0d5610fb666`

Record provenance as `NOT_VERIFIED`. The source prompt archive is identified as `round8_h.md`. Do not invent prompt hashes, byte counts, Git blob IDs, commit SHAs, tracking Issue numbers, reviewer identities, or approval dates.

## Explicit authority and evidence boundary

The ADR is a proposed architecture decision record, not an Owner-approved decision.

Do not fabricate an Owner approver or approval date.

Do not label the ADR Approved, Verified, or Canonical.

The session evidence must explicitly state that this authoring session:

- is not CI pass evidence;
- is not independent review;
- is not independent repository verification;
- is not Owner approval or acceptance;
- is not evidence that the implementation exists.

## Strict non-goals

This work item is documentation-only.

Do not:

- write or modify Rust source code;
- write or modify application or integration tests;
- modify storage schemas or migrations;
- modify runtime or MCP behavior;
- modify CI workflows or governance checkers;
- modify branch protection or repository settings;
- claim implementation or test success;
- claim byte-level adapter interoperability without exact evidence.

Future implementation paths may be described as design guidance, but they are not authorization to implement them in this work item.

## Required deliverables

1. Complete Chinese ADR-RUN-004.
2. Complete semantically equivalent English ADR-RUN-004 mirror.
3. Schema-valid frontmatter for both ADR documents.
4. AID-2026-555 `manifest.yaml`.
5. This `prompt-v1.md`.
6. `session-evidence.md` with the exact supplied session ID and `NOT_VERIFIED` provenance.
7. One INDEX row that accurately reports dispatch, review, and acceptance without implying approval.

## Acceptance boundary

The deliverable is ready for operator application only when all seven artifacts above are internally consistent.

Repository schema checks, bilingual checks, session-evidence checks, repository hygiene, exact-Head CI, independent review, and Owner acceptance are separate states. Do not collapse them into one success claim.
