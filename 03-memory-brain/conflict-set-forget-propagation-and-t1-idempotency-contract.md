---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-brain"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: "2026-12-10"
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3248"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure logical architecture contract for ConflictSet/TypedSupersedes forget propagation and Forget T1 idempotent re-entry parity."
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Candidate"
    canonical_scope: "ConflictSet SSOT state enum, TypedSupersedes forget propagation, and Forget T1 idempotent re-entry parity"
    canonical_scope_id: "memory-brain/conflict-set-forget-propagation-and-t1-idempotency"
    canonical_scope_keywords:
      - "conflict-set"
      - "typed-supersedes"
      - "forget-propagation"
      - "t1-idempotency"
      - "vector-index-invalidation"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/03-memory-brain/conflict-set-forget-propagation-and-t1-idempotency-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/conflict-set-forget-propagation-and-t1-idempotency-contract.md"
---

# ConflictSet/TypedSupersedes Forget Propagation and Forget T1 Idempotent Re-entry Contract

- Document ID: BRAIN-CSFP-T1-001
- Version: 1.0
- Related issue: #3248
- Status: Normative design; Under-Review pending formal approval.
- Scope: Canonical `ConflictSet` state enum SSOT (including deterministic legacy-label mapping and cross-layer B/D authority boundaries), authoritative Forget/Tombstone propagation to `ConflictSet` and `TypedSupersedes`, fail-closed access and concurrency linearization gating, and Forget T1 idempotent re-entry parity.
- Non-claim: This document does not bind any storage engine, table schema, or runtime code, and does not assert implementation conformance.

## 1. `ConflictSet` state enum Single Source of Truth (SSOT) and authority boundary

Across `02-domain-model` and `03-memory-brain`, the sole authoritative logical lifecycle enum for `ConflictSet` is:

- `open`: two or more active, non-forgotten conflicting claims/memories await adjudication.
- `resolved`: an authoritative adjudication selected a winning claim/lineage while superseding or demoting competing members.
- `accepted_coexistence`: an authoritative adjudication explicitly allowed competing claims to coexist under bounded scope/context rules.

**Cross-layer authority boundary:** Owner B (`02-domain-model/relationships-and-provenance.md`) retains domain entity, relationship, and domain identity/state semantic authority, while Owner D (`03-memory-brain/canonical-memory-store.md`, `03-memory-brain/memory-lifecycle-manager.md`, and this contract) owns canonical memory lifecycle execution, Forget/Tombstone propagation, and Forget T1 idempotent re-entry semantics. Outstanding `Claim` identity/revision ADR items noted in `03-memory-brain/memory-lifecycle-manager.md` remain cleanly decoupled and MUST NOT reopen the frozen `{open, resolved, accepted_coexistence}` enum or the Forget propagation and T1 re-entry invariants frozen here.

**Deterministic legacy-label mapping:** Divergent persistence-layer labels (such as `Open`, `Adjudicated`, or `Closed`) are non-authoritative and MUST NOT introduce independent semantic states. Every persistence adapter MUST apply the following deterministic mapping and MUST fail closed whenever required disambiguation evidence is absent or ambiguous:

- `Open` maps to `open` (subject to active non-forgotten member cardinality `>= 2`; otherwise retired under the below-quorum retirement invariant, whose Forget-triggered case is §3 item 3).
- `Adjudicated` MUST be disambiguated strictly from recorded authoritative adjudication outcome evidence: a winner/supersession ruling maps to `resolved`; an explicit bounded-coexistence ruling maps to `accepted_coexistence`; records lacking authoritative outcome evidence MUST fail closed rather than guessing a state.
- `Closed` MUST be disambiguated strictly from authoritative lifecycle/adjudication evidence: post-forget or `< 2` active-member retirement maps to retired (excluded from active `ConflictSet` states); a completed winner ruling with authoritative evidence maps to `resolved`; ambiguous or unevidenced `Closed` records MUST fail closed.
- Any unrecognized state token MUST fail closed.

**Below-quorum retirement invariant (general):** Any `ConflictSet` whose active, non-forgotten member cardinality falls below 2 is retired and excluded from the active `{open, resolved, accepted_coexistence}` state set, regardless of whether the reduction was caused by an authoritative Forget/Tombstone (the case specified in §3 item 3) or by any other authoritative lifecycle event. Retirement never discloses a forgotten or retired member.

## 2. Fail-closed gating and concurrency linearization on `ConflictSet` and `TypedSupersedes`

Conflict structures and supersession edges carry derived references to protected claims and MUST obey the same authority and linearization gates as canonical memory records:

1. Every read, write, adjudication, or projection over `ConflictSet` or `TypedSupersedes` MUST enforce active Owner D `ForgetFence`, Owner I `PermissionEpoch`, and `RestoreFenced` gates before returning or mutating state.
2. When `ForgetFence`, `PermissionEpoch`, or restore-anchor authority is missing, stale, or unverifiable, access to affected `ConflictSet` and `TypedSupersedes` records MUST fail closed.
3. Persistence layers MUST NOT expose a forgotten member's payload, summary, provenance excerpt, or existence metadata through conflict aggregates or supersession edges.
4. **Concurrency linearization and commit-time revalidation:** Every `ConflictSet` adjudication, state mutation, and `TypedSupersedes` edge mutation MUST serialize against authoritative `ForgetFence` installation (or execute under an equivalent atomic fence-revalidation protocol) and revalidate current `ForgetFence`, `PermissionEpoch`, and `RestoreFenced` authority at the commit/visibility boundary. Any in-flight adjudication or mutation computed against a pre-fence observation MUST be rejected or retried fail-closed and MUST NOT commit after a covering `ForgetFence` becomes authoritative. Concurrent retrieval and lineage traversal MUST observe an atomic post-T1 visibility boundary and MUST NOT expose stale conflict projections or invalidated edges once a `ForgetFence` is authoritative.

## 3. Authoritative Forget/Tombstone propagation rules

When any `Claim`/`Memory` referenced by a `ConflictSet` or serving as an endpoint of a `TypedSupersedes` edge is covered by an authoritative `ForgetFence`/Tombstone:

1. **Aggregate payload erasure**: within the T1 synchronous invalidation boundary, the forgotten member's content, summary, excerpt, and identifying metadata MUST be purged from the `ConflictSet` aggregate.
2. **`TypedSupersedes` edge invalidation**: any `TypedSupersedes` edge whose source or target is covered by an authoritative Forget Tombstone MUST be invalidated and excluded from lineage traversal, retrieval, and conflict resolution.
3. **Deterministic adjudication invalidation and state transition (all prior states)**:
   - **Fewer than 2 active non-forgotten members remain** (from any prior state `open`, `resolved`, or `accepted_coexistence`, including an initially `open` two-member set reduced to a singleton): any prior adjudication MUST be invalidated and the `ConflictSet` MUST be retired without disclosing the forgotten member.
   - **2+ active non-forgotten members remain and prior state was `open`, OR prior state was `resolved`/`accepted_coexistence` and the prior adjudication is invalidated** (because the forgotten member was decisive, or authoritative evidence does not explicitly establish continued validity): the invalidated adjudication MUST NOT be retained as `resolved` or `accepted_coexistence`, and the set MUST remain in or transition to `open` for fresh adjudication.
   - **2+ active non-forgotten members remain and prior state was `resolved` or `accepted_coexistence` with explicit authoritative non-decisiveness evidence**: the prior `resolved` or `accepted_coexistence` state MAY be retained solely when authoritative adjudication evidence explicitly establishes that the forgotten member was non-decisive and the ruling remains valid after purging all forgotten-member data; missing or ambiguous evidence MUST fail closed by invalidating the ruling and transitioning to `open`.

**Minimum verifiable non-decisiveness evidence:** retaining a ruling under the previous branch requires a recorded authoritative adjudication outcome that (i) names the forgotten member, (ii) records that member as non-decisive to the outcome, and (iii) remains independently verifiable after the forgotten member's payload is purged. A ruling whose surviving record lacks any of the three, or whose evidence cannot be revalidated post-purge, is ambiguous and MUST be invalidated with the set transitioning to `open` (or retired under the below-quorum invariant).

## 4. Forget T1 synchronous invalidation and idempotent re-entry parity

Forget T1 defines one complete logical synchronous invalidation set that MUST execute atomically within the T1 commit boundary:

- (a) forgotten lifecycle projection for the covered target(s); this projection establishes logical invisibility and fence suppression only and MUST NOT prematurely drive the canonical `Memory` into the terminal `Forgotten` state during T1 — the terminal transition is executed independently only after the Owner I global completion criteria are met (`09-security-governance/global-forget-target-inventory-and-completion-evidence.md`, global completion evidence vector);
- (b) synchronous purge of primary and derived persistence artifacts, including `ConflictSet` member/aggregate erasure and `TypedSupersedes` edge invalidation;
- (c) synchronous invalidation of derived vector and search index entries covering the forgotten target(s);
- (d) durable enqueueing of asynchronous downstream cleanup intent.

**Full-Parity Re-entry Invariant:** An idempotent re-entry into Forget T1 under an already-recorded `ForgetFence` MUST execute the exact same complete synchronous invalidation set `(a)–(d)` as a first-time T1 execution. A re-entry path MUST NOT skip synchronous vector/derived index invalidation or `ConflictSet`/`TypedSupersedes` erasure on the assumption that an earlier execution already completed them.

## 5. Normative invariants (`CSFP-I01`–`CSFP-I07`) and negative vectors

- `CSFP-I01`: `{open, resolved, accepted_coexistence}` is the sole authoritative `ConflictSet` state enum; legacy labels map strictly via authoritative evidence or fail closed.
- `CSFP-I02`: All `ConflictSet` and `TypedSupersedes` operations enforce `ForgetFence`, `PermissionEpoch`, and `RestoreFenced` fail-closed, with commit-time revalidation linearized against `ForgetFence` installation.
- `CSFP-I03`: Forgotten members leave zero recoverable payload, summary, or metadata in `ConflictSet` aggregates.
- `CSFP-I04`: Any `TypedSupersedes` edge touching a forgotten endpoint is invalidated and excluded from traversal.
- `CSFP-I05`: Forgetting a decisive member invalidates prior `resolved`/`accepted_coexistence` adjudications; any affected `ConflictSet` (whether `open`, `resolved`, or `accepted_coexistence`) with fewer than two remaining active non-forgotten members is retired without leakage.
- `CSFP-I06`: Forget T1 idempotent re-entry executes the full synchronous invalidation set, including vector/derived index invalidation, with zero skipped steps.
- `CSFP-I07`: Pre-fence in-flight adjudications or mutations MUST NOT commit after an authoritative `ForgetFence` is installed, and concurrent reads observe an atomic post-T1 boundary.

| Vector | Input / fault | Required result |
|---|---|---|
| `CSFP-NEG-01` | Persistence layer emits unrecognized token or ambiguous `Adjudicated`/`Closed` record lacking authoritative disambiguation evidence | Fail closed; reject unmapped or ambiguous state token |
| `CSFP-NEG-02` | Read/write `ConflictSet` while `RestoreFenced` or `ForgetFence` authority is missing | Fail closed; zero read or mutation |
| `CSFP-NEG-03` | Forget covers a decisive (or unevidenced non-decisive) member of a `resolved` or `accepted_coexistence` `ConflictSet` | Purge aggregate payload, invalidate prior ruling (MUST NOT retain `resolved`/`accepted_coexistence`), transition to `open` (`>= 2` active) or retire (`< 2` active) without leaking forgotten member |
| `CSFP-NEG-04` | Forget covers source or target of `TypedSupersedes` | Invalidate edge and exclude from lineage/retrieval |
| `CSFP-NEG-05` | Forget T1 idempotent re-entry with residual out-of-band vector index entry | Execute full `(a)–(d)` set and synchronously invalidate residual vector index entry |
| `CSFP-NEG-06` | Re-entry path attempts to skip index invalidation because fence already exists | Rejected as contract violation (`CSFP-I06`) |
| `CSFP-NEG-07` | Forget covers one member of an initially `open` two-member `ConflictSet` | Purge aggregate payload and retire the resulting singleton set without leaking forgotten member (`CSFP-I05`) |
| `CSFP-NEG-08` | Concurrent adjudication computed on pre-fence snapshot races with authoritative `ForgetFence` installation | Reject or retry fail-closed at commit-time revalidation; zero post-fence commit (`CSFP-I02`, `CSFP-I07`) |

## 6. Change control and non-goals

Any normative revision to this contract MUST ship with synchronized English and Chinese mirrors. Backlink cross-references in `02-domain-model/relationships-and-provenance.md` and `03-memory-brain/memory-lifecycle-manager.md` are deferred to non-colliding follow-up PRs to avoid concurrent write conflicts. This document does not modify implementation code, CI scripts, work-item indexes, or existing in-flight PR files.
