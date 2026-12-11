---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: "Owner B (Primary, Domain Model); Owner D/I (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-1066/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate architecture contract for Issue #1167; Owner B/D/I adjudication pending."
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
    canonical_status: Candidate
    canonical_scope: "entity-identity-status-transitions-and-historical-reference-resolution-contract"
    canonical_scope_id: "domain-model/entity-identity-status-transitions-and-historical-reference-resolution-contract"
    canonical_scope_keywords:
      - "entity-identity-status"
      - "status-transitions"
      - "historical-reference-resolution"
      - "issue-1167"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/entity-identity-status-transitions-and-historical-reference-resolution-contract.md"
    zh-CN: "docs/zh-CN/02-domain-model/entity-identity-status-transitions-and-historical-reference-resolution-contract.md"
---

# Entity Identity Status Transitions and Historical Reference Resolution Contract

> Source: `02-domain-model/entity-identity-status-transitions-and-historical-reference-resolution-contract.md` · Source revision: `deacfe10b849b710b814c1e3f0e2074bb0eab5d4`

- Owner: Owner B (Primary, Domain Model); Owner D (Memory Brain Canonical Commit) & Owner I (AuthZ & Scope) Co-Review.
- Status: **CANDIDATE (Stage 1 Pure-Architecture Contract)** — Tracks Issue `#1167`; invariants `I-04`, `I-05`, `I-13`, `I-14`, `I-16`, `I-23`, `I-24`.
- Baseline anchors: `02-domain-model/core-entities.md` (§6), `02-domain-model/phase-2-domain-extension.md` (§3.3), `02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md` (`CM19-02`), `02-domain-model/resolution-lifecycle-and-typed-identity-contract.md` (`CM15-01`).

## 1. Scope, Reconciliation, and Authority Boundaries

This Stage 1 contract closes Issue `#1167` by defining the normative state machine, transition guards, serving semantics, reinstatement rule, and historical-versus-current reference resolution for `Entity.identity_status` (`provisional`, `resolved`, `merged`, `split`, `retired`). It reconciles Owner B's Entity model and related identity issues (`#1108` split allocation, `#1112` base Entity extension binding, `#1115` alias Scope/time semantics, `#1116` identity evidence and profile-version binding) with `CM19-02` redirect lineage and `CM15-01` `TypedObjectRef` / `ResolutionRecord` without duplicating them or modifying runtime code (`rust-impl-out-of-scope`).

- **Authority split**: Owner B owns the state taxonomy, transition invariants, and serving semantics; Owner D owns canonical commit execution, redirect/partition record persistence, and reference migration coordination; Owner I owns Scope/Permission authorization proofs (`I-13`).

## 2. Allowed and Forbidden `identity_status` Transitions

Every `Entity` MUST hold exactly one `identity_status` from `{provisional, resolved, merged, split, retired}`. State transitions MUST be append-only and recorded via immutable transition/lineage records; in-place status overwrite or silent rollback MUST NOT occur (`I-04`, `I-14`).

| From Status | Allowed To Status | Required Guards & Evidence | Forbidden Targets |
| --- | --- | --- | --- |
| `provisional` | `resolved`, `retired` | `identity_evidence_refs` (non-empty), `reason_code`, `decided_by_actor`, Owner I `AuthorizationDecisionRef`, `ResolutionRecord` (`ACCEPTED`) for `resolved` | `merged`, `split` (MUST resolve before merge/split) |
| `resolved` | `merged`, `split`, `retired` | `identity_evidence_refs`, `reason_code`, `decided_by_actor`, Owner I `AuthorizationDecisionRef` (dual-side for cross-scope), Owner D `EntityRedirectRecord` / split partition record | `provisional` (no downgrade) |
| `merged` | None (terminal) | Terminal source identity; target resolution follows `EntityRedirectRecord` | `provisional`, `resolved`, `split`, `retired` |
| `split` | None (terminal) | Terminal predecessor identity; successor identities recorded in split partition manifest (`#1108`) | `provisional`, `resolved`, `merged`, `retired` |
| `retired` | None (terminal) | Terminal retired identity; preserved for audit and historical lookup | `provisional`, `resolved`, `merged`, `split` |

## 3. Serving Semantics, Historical vs. Current Resolution, and Reinstatement

1. **Serving isolation**: Consumers MUST NOT silently treat `merged`, `split`, or `retired` identities as ordinary `resolved` identities. Queries for canonical current entities MUST exclude `provisional` entities unless the caller explicitly sets `include_provisional: true` and handles unverified identity risk.
2. **Historical references (immutable)**: Historical `ClaimRevisionRef` and `TypedObjectRef` records referencing a `provisional`, `merged`, `split`, or `retired` `entity_id` MUST remain byte-immutable and MUST NOT be rewritten in place (`I-04`, `I-05`). Point-in-time historical queries MUST return the exact referenced identity state as of the query cut.
3. **Current-identity resolution**:
   - For `merged`, current-identity resolution MUST follow the append-only `EntityRedirectRecord` chain (bounded by `max_redirect_hops`, cycle-free per `CM19-02`) and return both the resolved current target `TypedObjectRef` and the audited redirect lineage.
   - For `split`, current-identity resolution MUST NOT heuristically pick a successor or silently reallocate dependent references (`#1108`); it MUST return `SPLIT_PARTITIONED` with the explicit successor `TypedObjectRef[]` list and governed allocation references.
   - For `retired`, current-identity resolution MUST return `RETIRED_TERMINAL` with retirement metadata and MUST NOT silently substitute another entity.
4. **Reinstatement**: In-place reversal from `merged`, `split`, or `retired` back to `resolved` or `provisional` MUST be rejected (`ERR_IDENTITY_TERMINAL_REVERSAL_FORBIDDEN`). Policy-approved reinstatement MUST create a new successor `Entity` (`TypedObjectRef`) carrying `reinstated_from_entity_ref`, fresh `identity_evidence_refs`, `profile_version` (`#1116`), and Owner I authorization.

## 4. Concurrency, Idempotency, and Verification Gates (`GATE-ID-TR-01..06`)

Concurrent transitions on the same `entity_id` MUST execute via Owner D atomic compare-and-append keyed on `(scope_id, entity_id, expected_version_id, transition_idempotency_key)`: identical replays MUST return the committed transition record idempotently, while conflicting concurrent transitions MUST fail closed with `ERR_IDENTITY_TRANSITION_CONFLICT` without partial reference migration.

| Gate ID | Verification Target | Pass Criterion (Deterministic Positive & Negative Vectors) |
| --- | --- | --- |
| `GATE-ID-TR-01` | Exhaustive 5-state FSM | Every status has explicit allowed/forbidden transitions; `provisional -> merged/split` and `resolved -> provisional` hard-reject. |
| `GATE-ID-TR-02` | Terminal immutability & reinstatement | In-place reversal from `merged`/`split`/`retired` returns `ERR_IDENTITY_TERMINAL_REVERSAL_FORBIDDEN`; reinstatement creates a new successor `TypedObjectRef`. |
| `GATE-ID-TR-03` | Serving isolation | Default canonical serving excludes `provisional` and never presents `merged`/`split`/`retired` as ordinary `resolved`. |
| `GATE-ID-TR-04` | Historical vs. current resolution | Historical `ClaimRevisionRef` stays unchanged; `merged` follows bounded redirect lineage; `split` returns `SPLIT_PARTITIONED` without silent reallocation. |
| `GATE-ID-TR-05` | Authority, evidence & concurrency | Missing `identity_evidence_refs` or Owner I auth proof fails closed; conflicting concurrent transitions return `ERR_IDENTITY_TRANSITION_CONFLICT`. |
| `GATE-ID-TR-06` | Bilingual & RFC 2119 parity (`I-23`/`I-24`) | 100% normative verb, enum, and error-code parity across root, `docs/en/`, and `docs/zh-CN/`. |
