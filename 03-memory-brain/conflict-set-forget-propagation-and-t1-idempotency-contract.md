---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-brain"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "Architecture Governance"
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
    canonical_status: "Canonical"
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
- Scope: Canonical `ConflictSet` state enum SSOT, authoritative Forget/Tombstone propagation to `ConflictSet` and `TypedSupersedes`, fail-closed access gating, and Forget T1 idempotent re-entry parity.
- Non-claim: This document does not bind any storage engine, table schema, or runtime code, and does not assert implementation conformance.

## 1. `ConflictSet` state enum Single Source of Truth (SSOT)

Across `02-domain-model` and `03-memory-brain`, the sole authoritative logical lifecycle enum for `ConflictSet` is:

- `open`: two or more active, non-forgotten conflicting claims/memories await adjudication.
- `resolved`: an authoritative adjudication selected a winning claim/lineage while superseding or demoting competing members.
- `accepted_coexistence`: an authoritative adjudication explicitly allowed competing claims to coexist under bounded scope/context rules.

Divergent persistence-layer labels (such as `Adjudicated` or `Closed`) are non-authoritative and MUST NOT introduce independent semantic states. Every persistence adapter MUST map stored representations losslessly onto `{open, resolved, accepted_coexistence}` and MUST fail closed on any unrecognized state token.

## 2. Fail-closed gating on `ConflictSet` and `TypedSupersedes`

Conflict structures and supersession edges carry derived references to protected claims and MUST obey the same authority gates as canonical memory records:

1. Every read, write, adjudication, or projection over `ConflictSet` or `TypedSupersedes` MUST enforce active Domain D `ForgetFence`, Owner I `PermissionEpoch`, and `RestoreFenced` gates before returning or mutating state.
2. When `ForgetFence`, `PermissionEpoch`, or restore-anchor authority is missing, stale, or unverifiable, access to affected `ConflictSet` and `TypedSupersedes` records MUST fail closed.
3. Persistence layers MUST NOT expose a forgotten member's payload, summary, provenance excerpt, or existence metadata through conflict aggregates or supersession edges.

## 3. Authoritative Forget/Tombstone propagation rules

When any `Claim`/`Memory` referenced by a `ConflictSet` or serving as an endpoint of a `TypedSupersedes` edge is covered by an authoritative `ForgetFence`/Tombstone:

1. **Aggregate payload erasure**: within the T1 synchronous invalidation boundary, the forgotten member's content, summary, excerpt, and identifying metadata MUST be purged from the `ConflictSet` aggregate.
2. **`TypedSupersedes` edge invalidation**: any `TypedSupersedes` edge whose source or target is covered by an authoritative Forget Tombstone MUST be invalidated and excluded from lineage traversal, retrieval, and conflict resolution.
3. **Adjudication invalidation and recomputation**: if the affected `ConflictSet` was in `resolved` or `accepted_coexistence` and the forgotten member was decisive to the ruling or reduces remaining active non-forgotten members below two, the prior adjudication MUST be invalidated and MUST NOT remain authoritative. If two or more conflicting active members remain, the set MUST transition back to `open` for fresh adjudication; if fewer than two active members remain, the conflict set MUST be retired without disclosing the forgotten member.

## 4. Forget T1 synchronous invalidation and idempotent re-entry parity

Forget T1 defines one complete logical synchronous invalidation set that MUST execute atomically within the T1 commit boundary:

- (a) forgotten lifecycle projection for the covered target(s);
- (b) synchronous purge of primary and derived persistence artifacts, including `ConflictSet` member/aggregate erasure and `TypedSupersedes` edge invalidation;
- (c) synchronous invalidation of derived vector and search index entries covering the forgotten target(s);
- (d) durable enqueueing of asynchronous downstream cleanup intent.

**Full-Parity Re-entry Invariant:** An idempotent re-entry into Forget T1 under an already-recorded `ForgetFence` MUST execute the exact same complete synchronous invalidation set `(a)–(d)` as a first-time T1 execution. A re-entry path MUST NOT skip synchronous vector/derived index invalidation or `ConflictSet`/`TypedSupersedes` erasure on the assumption that an earlier execution already completed them.

## 5. Normative invariants (`CSFP-I01`–`CSFP-I06`) and negative vectors

- `CSFP-I01`: `{open, resolved, accepted_coexistence}` is the sole authoritative `ConflictSet` state enum.
- `CSFP-I02`: All `ConflictSet` and `TypedSupersedes` operations enforce `ForgetFence`, `PermissionEpoch`, and `RestoreFenced` fail-closed.
- `CSFP-I03`: Forgotten members leave zero recoverable payload, summary, or metadata in `ConflictSet` aggregates.
- `CSFP-I04`: Any `TypedSupersedes` edge touching a forgotten endpoint is invalidated and excluded from traversal.
- `CSFP-I05`: Forgetting a decisive member invalidates prior `resolved`/`accepted_coexistence` adjudications.
- `CSFP-I06`: Forget T1 idempotent re-entry executes the full synchronous invalidation set, including vector/derived index invalidation, with zero skipped steps.

| Vector | Input / fault | Required result |
|---|---|---|
| `CSFP-NEG-01` | Persistence layer emits unrecognized or divergent state (`Adjudicated`/`Closed`) | Fail closed; reject unmapped state token |
| `CSFP-NEG-02` | Read/write `ConflictSet` while `RestoreFenced` or `ForgetFence` authority is missing | Fail closed; zero read or mutation |
| `CSFP-NEG-03` | Forget covers a member of a `resolved` `ConflictSet` | Purge aggregate payload, invalidate prior ruling, re-open or retire without leaking forgotten member |
| `CSFP-NEG-04` | Forget covers source or target of `TypedSupersedes` | Invalidate edge and exclude from lineage/retrieval |
| `CSFP-NEG-05` | Forget T1 idempotent re-entry with residual out-of-band vector index entry | Execute full `(a)–(d)` set and synchronously invalidate residual vector index entry |
| `CSFP-NEG-06` | Re-entry path attempts to skip index invalidation because fence already exists | Rejected as contract violation (`CSFP-I06`) |

## 6. Change control and non-goals

Any normative revision to this contract MUST ship with synchronized English and Chinese mirrors. This document does not modify implementation code, CI scripts, work-item indexes, or existing in-flight PR files.
