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

- **Canonical 5-State Uppercase Alignment (`#4457`):** Aligned with `02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md` (`Gate-CM13-01-C`), the canonical `ConflictSet` state enum is `{OPEN, UNDER_REVIEW, RESOLVED, COEXISTENT_SCOPED, DISSOLVED}`. Legacy lowercase persistence tokens `{open, resolved, accepted_coexistence}` and `retired` are deprecated aliases mapping deterministically to `{OPEN, RESOLVED, COEXISTENT_SCOPED, DISSOLVED}`. To preserve the strict zero-out-edge terminal invariant of `RESOLVED` and `DISSOLVED` and the allowed transition matrix of `Gate-CM13-01-C`, post-Forget adjudication invalidation on terminal `RESOLVED` MUST perform zero outbound `lifecycle_state` transitions (marking the prior ruling superseded/inactive and minting a new-generation `ConflictSet` in state `OPEN` carrying `supersedes_conflict_set_id` when `>= 2` active members remain, or minting no new `ConflictSet` when `< 2` active members remain); non-terminal `{OPEN, UNDER_REVIEW, COEXISTENT_SCOPED}` sets transition to `DISSOLVED` when `< 2` active members remain, while invalidated `COEXISTENT_SCOPED` with `>= 2` active members transitions `COEXISTENT_SCOPED -> UNDER_REVIEW` (and `UNDER_REVIEW` remains `UNDER_REVIEW`, never `UNDER_REVIEW -> OPEN`).
- `open` (deprecated alias of `OPEN`): two or more active, non-forgotten conflicting claims/memories await adjudication.
- `resolved` (deprecated alias of `RESOLVED`): an authoritative adjudication selected a winning claim/lineage while superseding or demoting competing members.
- `accepted_coexistence` (deprecated alias of `COEXISTENT_SCOPED`): an authoritative adjudication explicitly allowed competing claims to coexist under bounded scope/context rules.
- `retired` (deprecated alias of `DISSOLVED`): terminal non-active state entered when active, non-forgotten member cardinality falls below 2 or upon explicit authoritative dissolution.

**Cross-layer authority boundary:** Owner B (`02-domain-model/relationships-and-provenance.md`) retains domain entity, relationship, and domain identity/state semantic authority, while Owner D (`03-memory-brain/canonical-memory-store.md`, `03-memory-brain/memory-lifecycle-manager.md`, and this contract) owns canonical memory lifecycle execution, Forget/Tombstone propagation, and Forget T1 idempotent re-entry semantics. Outstanding `Claim` identity/revision ADR items noted in `03-memory-brain/memory-lifecycle-manager.md` remain cleanly decoupled and MUST NOT reopen the canonical 5-state `{OPEN, UNDER_REVIEW, RESOLVED, COEXISTENT_SCOPED, DISSOLVED}` enum (with legacy lowercase tokens `{open, resolved, accepted_coexistence}` and `retired` retained strictly as deprecated aliases) or the Forget propagation and T1 re-entry invariants frozen here.

**Deterministic legacy-label mapping:** Divergent persistence-layer labels (such as `Open`, `Adjudicated`, or `Closed`) are non-authoritative and MUST NOT introduce independent semantic states. Every persistence adapter MUST apply the following deterministic mapping—strictly subordinate to the below-quorum retirement invariant and §3 item 3 post-Forget adjudication invalidation rules whenever any member has been forgotten—and MUST fail closed whenever required disambiguation evidence is absent or ambiguous:

- `Open` maps to `OPEN` (deprecated alias `open`; subject to active non-forgotten member cardinality `>= 2`; otherwise transitions to `DISSOLVED` / deprecated alias `retired` under the below-quorum retirement invariant, whose Forget-triggered case is §3 item 3).
- `Adjudicated` MUST be disambiguated strictly from recorded authoritative adjudication outcome evidence (subject to active non-forgotten member cardinality `>= 2` and, whenever any member was forgotten, full satisfaction of all three §3 item 3 non-decisiveness evidence conditions): a qualifying winner/supersession ruling maps to `RESOLVED` (deprecated alias `resolved`); a qualifying explicit bounded-coexistence ruling maps to `COEXISTENT_SCOPED` (deprecated alias `accepted_coexistence`); post-Forget records lacking all three §3 item 3 non-decisiveness conditions MUST invalidate the prior ruling per §3 item 3 (for `COEXISTENT_SCOPED`: transition `COEXISTENT_SCOPED -> UNDER_REVIEW` if `>= 2` active members remain, or `COEXISTENT_SCOPED -> DISSOLVED` if `< 2`; for terminal `RESOLVED`: perform zero outbound `lifecycle_state` transitions, mark the prior ruling superseded/inactive, and mint a new-generation `ConflictSet` in state `OPEN` carrying `supersedes_conflict_set_id` if `>= 2` active members remain or mint no new `ConflictSet` if `< 2`); records lacking authoritative outcome evidence MUST fail closed rather than guessing a state.
- `Closed` MUST be disambiguated strictly from authoritative lifecycle/adjudication evidence: explicit authoritative retirement/dissolution or `< 2` active non-forgotten member cardinality (whether caused by Forget/Tombstone under §3 item 3 or another authoritative lifecycle event) maps to `DISSOLVED` (deprecated alias `retired`, excluded from active `ConflictSet` states) — a post-Forget event alone MUST NOT imply `DISSOLVED` when `>= 2` active non-forgotten members remain (which MUST follow §3 item 3: invalidate the prior ruling and mint a new-generation `OPEN` `ConflictSet` carrying `supersedes_conflict_set_id`, or retain `RESOLVED`/`COEXISTENT_SCOPED` only when surviving authoritative evidence satisfies all three §3 item 3 non-decisiveness conditions); a completed winner ruling with authoritative evidence, `>= 2` active non-forgotten members, and (if any member was forgotten) full satisfaction of all three §3 item 3 non-decisiveness conditions maps to `RESOLVED`; ambiguous or unevidenced `Closed` records MUST fail closed.
- Any unrecognized state token MUST fail closed.

**Below-quorum retirement invariant (general):** Any non-terminal `ConflictSet` (`{OPEN, UNDER_REVIEW, COEXISTENT_SCOPED}`) whose active, non-forgotten member cardinality falls below 2 transitions to `DISSOLVED` (deprecated alias `retired`) and is excluded from active states, regardless of whether the reduction was caused by an authoritative Forget/Tombstone (the case specified in §3 item 3) or by any other authoritative lifecycle event. A terminal `RESOLVED` `ConflictSet` MUST perform zero outbound `lifecycle_state` transitions per `02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md` §4 (`Gate-CM13-01-C`): when its active, non-forgotten member cardinality falls below 2, its prior ruling is marked superseded/invalidated without mutating `lifecycle_state` and no new `ConflictSet` is minted. Dissolution/retirement or terminal invalidation never discloses a forgotten or retired member.

**Active non-forgotten member cardinality (counting rule):** For every cardinality test in this contract, an *active non-forgotten member* is a member still present in the `ConflictSet` and not covered by an authoritative `ForgetFence`/Tombstone. The adjudication outcome MUST NOT change the count: a member that a ruling superseded, demoted, or marked as losing remains present and continues to count, and a member leaves the count only by authoritative forgetting or by explicit retirement. A legitimate two-member `RESOLVED` set therefore stays at cardinality 2 and MUST NOT transition to `DISSOLVED` merely because the ruling demoted one of its members.

## 2. Fail-closed gating and concurrency linearization on `ConflictSet` and `TypedSupersedes`

Conflict structures and supersession edges carry derived references to protected claims and MUST obey the same authority and linearization gates as canonical memory records:

1. Every read, write, adjudication, or projection over `ConflictSet` or `TypedSupersedes` MUST enforce active Owner D `ForgetFence`, Owner I `PermissionEpoch`, and `RestoreFenced` gates before returning or mutating state.
2. When `ForgetFence`, `PermissionEpoch`, or restore-anchor authority is missing, stale, or unverifiable, access to affected `ConflictSet` and `TypedSupersedes` records MUST fail closed.
3. Persistence layers MUST NOT expose a forgotten member's payload, summary, provenance excerpt, or existence metadata through conflict aggregates or supersession edges.
4. **Concurrency linearization and commit-time revalidation:** Every `ConflictSet` adjudication, state mutation, and `TypedSupersedes` edge mutation MUST serialize against authoritative `ForgetFence` installation (or execute under an equivalent atomic fence-revalidation protocol) and revalidate current `ForgetFence`, `PermissionEpoch`, and `RestoreFenced` authority at the commit/visibility boundary. Any in-flight adjudication or mutation computed against a pre-fence observation MUST be rejected or retried fail-closed and MUST NOT commit after a covering `ForgetFence` becomes authoritative. Concurrent retrieval and lineage traversal MUST observe an atomic post-T1 visibility boundary and MUST NOT expose stale conflict projections or invalidated edges once a `ForgetFence` is authoritative.

## 3. Authoritative Forget/Tombstone propagation rules

When any `Claim`/`Memory` referenced by a `ConflictSet` or serving as an endpoint of a `TypedSupersedes` edge is covered by an authoritative `ForgetFence`/Tombstone:

1. **Aggregate payload erasure**: within the T1 synchronous invalidation boundary, the forgotten member's content, summary, excerpt, and identifying metadata MUST become irretrievable through every governed read path from the `ConflictSet` aggregate, and a durable per-resource invalidation obligation for it MUST be committed together with the T1 fence; the invalidation record itself is written after the linearization point under §4.2. Physical removal of the underlying durable payload follows the logical/physical separation in §4.1 and MUST NOT be assumed atomic across stores.
2. **`TypedSupersedes` edge invalidation**: any `TypedSupersedes` edge whose source or target is covered by an authoritative Forget Tombstone MUST be invalidated and excluded from lineage traversal, retrieval, and conflict resolution.
3. **Deterministic adjudication invalidation and state transition (all prior states)**:
   - **Fewer than 2 active non-forgotten members remain**:
     - From any **non-terminal** prior state (`OPEN`, `UNDER_REVIEW`, or `COEXISTENT_SCOPED`, including an initially `OPEN` two-member set reduced to a singleton): any prior adjudication MUST be invalidated and the `ConflictSet` MUST transition to `DISSOLVED` (deprecated alias `retired`) without disclosing the forgotten member (`OPEN -> DISSOLVED`, `UNDER_REVIEW -> DISSOLVED`, `COEXISTENT_SCOPED -> DISSOLVED` per `Gate-CM13-01-C`).
     - From **terminal `RESOLVED`**: `RESOLVED` is a zero-out-edge terminal state per `02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md` §4 (`Gate-CM13-01-C`) and MUST NOT transition to `DISSOLVED` or `OPEN`; instead, the prior ruling MUST be marked superseded/invalidated on the terminal `RESOLVED` record without mutating its `lifecycle_state` or disclosing the forgotten member, and no new `ConflictSet` is minted (since `< 2` active members cannot form a `ConflictSet`).
   - **2+ active non-forgotten members remain and prior state was `OPEN`/`UNDER_REVIEW`, OR prior state was `RESOLVED`/`COEXISTENT_SCOPED` and the prior adjudication is invalidated** (because the forgotten member was decisive, or authoritative evidence does not explicitly establish continued validity): the invalidated adjudication MUST NOT be retained as an active `RESOLVED` or `COEXISTENT_SCOPED` ruling; an `OPEN` set remains `OPEN` for fresh adjudication; an `UNDER_REVIEW` set remains `UNDER_REVIEW` with triage context refreshed against the remaining active members (MUST NOT execute disallowed `UNDER_REVIEW -> OPEN` per `Gate-CM13-01-C`); an invalidated `COEXISTENT_SCOPED` set MUST transition via the allowed `COEXISTENT_SCOPED -> UNDER_REVIEW` edge for fresh adjudication; and an invalidated terminal `RESOLVED` set MUST retain its terminal `RESOLVED` `lifecycle_state` (zero outbound transition), mark the prior ruling superseded/inactive, and mint a new-generation `ConflictSet` in state `OPEN` carrying `supersedes_conflict_set_id`.
   - **2+ active non-forgotten members remain and prior state was `RESOLVED` or `COEXISTENT_SCOPED` with explicit authoritative non-decisiveness evidence**: the prior `RESOLVED` or `COEXISTENT_SCOPED` state MAY be retained solely when authoritative adjudication evidence explicitly establishes that the forgotten member was non-decisive and the ruling remains valid after purging all forgotten-member data; missing or ambiguous evidence MUST fail closed by invalidating the ruling (for `COEXISTENT_SCOPED`, transitioning `COEXISTENT_SCOPED -> UNDER_REVIEW`; for terminal `RESOLVED`, performing zero outbound `lifecycle_state` transitions, marking the prior ruling superseded/inactive, and minting a new-generation `ConflictSet` in state `OPEN` carrying `supersedes_conflict_set_id`).

**Minimum verifiable non-decisiveness evidence:** retaining a ruling under the previous branch requires a recorded authoritative adjudication outcome that (i) names the forgotten member, (ii) records that member as non-decisive to the outcome, and (iii) remains independently verifiable after the forgotten member's payload is purged. A ruling whose surviving record lacks any of the three, or whose evidence cannot be revalidated post-purge, is ambiguous and MUST be invalidated per §3 item 3 above (transitioning `COEXISTENT_SCOPED -> UNDER_REVIEW` if `>= 2` active or `-> DISSOLVED` if `< 2`; or for terminal `RESOLVED`, performing zero outbound `lifecycle_state` transitions, marking the prior ruling superseded/inactive, and minting a new-generation `ConflictSet` in state `OPEN` carrying `supersedes_conflict_set_id` if `>= 2` active or minting no new `ConflictSet` if `< 2`).

## 4. Forget T1 synchronous invalidation and idempotent re-entry parity

Forget T1 defines one complete logical synchronous invalidation set whose logical outcomes — `(a)`, `(b)`, and `(d)` — MUST execute atomically within the T1 commit boundary, which for `(b)` means suppression plus the committed per-resource invalidation obligation (§4.2); the cross-resource physical erasure in `(c)` is explicitly outside that atomic boundary and is governed by §4.1:

- (a) forgotten lifecycle projection for the covered target(s); this projection establishes logical invisibility and fence suppression only and MUST NOT prematurely drive the canonical `Memory` into the terminal `Forgotten` state during T1 — the terminal transition is executed independently only after the Owner I global completion criteria are met (`09-security-governance/global-forget-target-inventory-and-completion-evidence.md`, global completion evidence vector);
- (b) read-suppression state and the durable per-resource invalidation obligation for every affected logical resource — `ConflictSet` member/aggregate, `TypedSupersedes` edges, primary records, and derived vector and search index entries. At the linearization point the atomic outcome is unreadability: the covering `ForgetFence` is authoritative, so each of those resources is suppressed for every governed read from the T1 commit boundary onward, and the obligation to record its invalidation is committed with the fence. The per-resource invalidation records themselves are written after the linearization point under §4.2 and MUST be durable, monotonic, idempotent and replayable; their completion is erasure progress evidence and never the visibility mechanism a reader depends on;
- (c) physical erasure of those resources, which MUST NOT be claimed as part of the T1 atomic boundary: it executes under explicit per-resource transaction boundaries with idempotent replay, failure recovery, and verifiable completion, and MUST NOT assume a single cross-store transaction over independent stores (§4.1; `10-storage-consistency/storage-physical-consistency-contract.md` SC-17);
- (d) durable enqueueing of asynchronous downstream cleanup intent.

**Full-Parity Re-entry Invariant:** An idempotent re-entry into Forget T1 under an already-recorded `ForgetFence` MUST replay the identical atomic logical set `(a)`, `(b)`, and `(d)` that a first-time T1 execution performs, and MUST independently re-drive the physical erasure path `(c)` under §4.1 until every affected resource holds a terminal record. A re-entry path MUST NOT skip the logical invalidation of vector/derived index entries, `ConflictSet` members, or `TypedSupersedes` edges, MUST NOT skip re-driving unfinished physical deletion, and MUST NOT treat `(c)` as part of the T1 atomic transaction.

### 4.1 Logical invisibility versus cross-resource physical deletion

T1's atomic guarantee covers exactly three outcomes: logical invisibility, `ForgetFence`/`RestoreFenced` read suppression, and durable cleanup-intent enqueueing, together with the atomic outcome of `(b)` — read suppression for every affected resource plus the committed per-resource invalidation obligation. It does not cover the cross-resource synchronous writing of the invalidation records themselves: §4.2 requires those records to be written after the linearization point, durably, monotonically, idempotently and replayably. It does not assert a cross-store single-transaction commit over independent stores either: `10-storage-consistency/storage-physical-consistency-contract.md` SC-17 still records the cross-resource GID/COC coordination protocol as not frozen and not proven, and this contract MUST NOT assume that protocol or any equivalent implicit atomicity.

Physical deletion of `ConflictSet` aggregate payload, `TypedSupersedes` edges, primary records, and vector/search index entries therefore MUST execute under explicit per-resource transaction boundaries and MUST satisfy, for each affected resource: stable participant identity, durable prepare and terminal records, deterministic replay, and a single accepted terminal-decision authority for that resource. That authority is Owner I: under §1 and `03-memory-brain/memory-lifecycle-manager.md` §10, Owner I owns permission, retention policy, physical erasure, backup and external-boundary decisions, and Owner D owns canonical memory lifecycle execution, `ForgetFence`, and Forget/Tombstone propagation. This contract does not assign physical-erasure execution to any owner. Whatever executes a per-resource deletion MUST expose a queryable prepare/terminal record and target status for it, and Owner D MUST supply the dependency graph and per-target status (`03-memory-brain/memory-lifecycle-manager.md` §10); neither duty transfers Owner I's physical-erasure authority. A per-resource irreversible deletion MUST be authorised before execution by a verifiable Owner I erasure decision or an applicable Owner I retention/erasure policy bound to the covering `ForgetFence` and the current `PermissionEpoch`; Owner I's later acceptance of the terminal record is a separate act and MUST NOT be the only Owner I involvement in that resource's erasure. An Owner D `CanonicalSuppressionComplete` record is not physical-erasure proof, not Owner I's acceptance, and not global Forget completion. Owner I MAY declare global forget completion only when every affected resource exposes a terminal record it has accepted, and per-resource execution MUST NOT be aggregated into a global completion claim without that Owner I verdict. When any of these is missing, unverifiable, or the resource cannot be reached, that resource MUST remain logically suppressed and MUST be reported as incomplete rather than as completed. Verifiable completion means every affected resource exposes a queryable terminal record that Owner I has accepted; partial execution MUST NOT be represented as successful completion, consistent with the Owner I global completion evidence contract.

### 4.2 T1 linearization point and crash recovery

T1's logical atomicity is a fence-mediated visibility guarantee, not a multi-store physical transaction. Its single linearization point is the authoritative `ForgetFence` installation, which is committed with the durable cleanup intent before any governed operation can observe the post-fence state:

1. **Before the linearization point**, a governed read, write, adjudication, or traversal MAY observe the pre-fence state; every such operation MUST revalidate at its own commit/visibility boundary and MUST NOT commit after the fence becomes authoritative (`CSFP-I07`).
2. **At and after the linearization point**, every governed read path MUST resolve the covering `ForgetFence` and the suppression state for the affected resources before returning state, so no reader can observe a covered member, aggregate payload, edge, or index entry between the fence installation and the completion of its per-resource invalidation record. A resource whose invalidation record or suppression state cannot be read MUST fail closed, never expose pre-fence data.
3. **The per-resource invalidation records of `(b)` and the physical deletion of `(c)` are written post-fence, durably, monotonically and idempotently.** Their completion order across independent stores is unconstrained, and a crash part-way through leaves the fence authoritative with the cleanup intent durable, so recovery MUST replay the outstanding records and deletions to terminal records without reverting completed ones. Record completion is erasure-progress evidence only; visibility for every reader was already decided at the linearization point by the fence and suppression resolution in step 2.
4. **No governed read may depend on a cross-store transaction.** The atomicity a reader relies on is the fence plus suppression resolution in step 2; the physical records in step 3 are evidence of erasure progress, not a visibility mechanism.

A T1 execution that crashes before the linearization point MUST leave no post-fence observation, and one that crashes after it MUST leave the target logically suppressed and reported as incomplete until every resource holds a terminal record.

## 5. Normative invariants (`CSFP-I01`–`CSFP-I07`) and negative vectors

- `CSFP-I01`: `{OPEN, UNDER_REVIEW, RESOLVED, COEXISTENT_SCOPED, DISSOLVED}` is the sole authoritative `ConflictSet` state enum (with legacy lowercase tokens `{open, resolved, accepted_coexistence, retired}` retained strictly as deprecated aliases); legacy labels map strictly via authoritative evidence or fail closed.
- `CSFP-I02`: All `ConflictSet` and `TypedSupersedes` operations enforce `ForgetFence`, `PermissionEpoch`, and `RestoreFenced` fail-closed, with commit-time revalidation linearized against `ForgetFence` installation.
- `CSFP-I03`: Forgotten members leave zero recoverable payload, summary, or metadata reachable through any governed read path from the T1 boundary; completed physical erasure is evidenced by a per-resource terminal record Owner I has accepted (§4.1, SC-17) and is never inferred from a cross-store transaction.
- `CSFP-I04`: Any `TypedSupersedes` edge touching a forgotten endpoint is invalidated and excluded from traversal.
- `CSFP-I05`: Forgetting a decisive member invalidates prior `RESOLVED`/`COEXISTENT_SCOPED` adjudications in strict conformance with `Gate-CM13-01-C`: when `>= 2` active members remain, `COEXISTENT_SCOPED` transitions `COEXISTENT_SCOPED -> UNDER_REVIEW`, `UNDER_REVIEW` remains `UNDER_REVIEW` (never `UNDER_REVIEW -> OPEN`), `OPEN` remains `OPEN`, and terminal `RESOLVED` performs zero outbound `lifecycle_state` transitions while marking its prior ruling superseded/inactive and minting a new-generation `OPEN` `ConflictSet` carrying `supersedes_conflict_set_id`; when `< 2` active non-forgotten members remain, any non-terminal `ConflictSet` (`OPEN`, `UNDER_REVIEW`, or `COEXISTENT_SCOPED`) transitions to `DISSOLVED` (deprecated alias `retired`) without leakage, while terminal `RESOLVED` performs zero outbound transitions, marks its prior ruling superseded/invalidated without leakage, and mints no new `ConflictSet`.
- `CSFP-I06`: Forget T1 idempotent re-entry executes the full synchronous invalidation set, including vector/derived index invalidation, with zero skipped steps.
- `CSFP-I07`: Pre-fence in-flight adjudications or mutations MUST NOT commit after an authoritative `ForgetFence` is installed, and concurrent reads observe an atomic post-T1 boundary.

| Vector | Input / fault | Required result |
|---|---|---|
| `CSFP-NEG-01` | Persistence layer emits unrecognized token or ambiguous `Adjudicated`/`Closed` record lacking authoritative disambiguation evidence | Fail closed; reject unmapped or ambiguous state token |
| `CSFP-NEG-02` | Read/write `ConflictSet` while `RestoreFenced` or `ForgetFence` authority is missing | Fail closed; zero read or mutation |
| `CSFP-NEG-03` | Forget covers a decisive (or unevidenced non-decisive) member of a `RESOLVED` or `COEXISTENT_SCOPED` `ConflictSet` | Make the aggregate payload irretrievable at T1, invalidate the prior ruling (MUST NOT retain an active `RESOLVED`/`COEXISTENT_SCOPED` ruling): for `COEXISTENT_SCOPED`, transition `COEXISTENT_SCOPED -> UNDER_REVIEW` (`>= 2` active) or `COEXISTENT_SCOPED -> DISSOLVED` (`< 2` active); for terminal `RESOLVED`, perform zero outbound `lifecycle_state` transitions per `Gate-CM13-01-C`, mark the prior ruling superseded/inactive, and mint a new-generation `OPEN` `ConflictSet` carrying `supersedes_conflict_set_id` (`>= 2` active) or mint no new `ConflictSet` (`< 2` active), all without leaking the forgotten member, and complete physical purge under §4.1 |
| `CSFP-NEG-04` | Forget covers source or target of `TypedSupersedes` | Invalidate edge and exclude from lineage/retrieval |
| `CSFP-NEG-05` | Forget T1 idempotent re-entry with residual out-of-band vector index entry | Replay the atomic logical set `(a)`, `(b)`, `(d)`, logically suppress the residual vector index entry at T1, and re-drive its physical deletion under §4.1 to a terminal record |
| `CSFP-NEG-06` | Re-entry path attempts to skip logical index invalidation or physical-deletion re-drive because the fence already exists | Rejected as contract violation (`CSFP-I06`) |
| `CSFP-NEG-07` | Forget covers one member of an initially `OPEN` two-member `ConflictSet` | Make the aggregate payload irretrievable at T1, transition the resulting singleton set to `DISSOLVED` without leaking the forgotten member (`CSFP-I05`), and complete physical purge under §4.1 |
| `CSFP-NEG-08` | Concurrent adjudication computed on pre-fence snapshot races with authoritative `ForgetFence` installation | Reject or retry fail-closed at commit-time revalidation; zero post-fence commit (`CSFP-I02`, `CSFP-I07`) |
| `CSFP-NEG-09` | Implementation reports global forget completion while a per-resource physical deletion is missing, failed, lacks a terminal record, or holds a terminal record Owner I has not accepted | Reject as false completion; the resource stays logically suppressed and the outcome is incomplete (`CSFP-I03`, §4.1, SC-17) |
| `CSFP-POS-01` | Forget covers one member of a `>= 3`-member `RESOLVED` or `COEXISTENT_SCOPED` `ConflictSet` (`>= 2` active non-forgotten members remain), and the surviving authoritative adjudication record satisfies all three non-decisiveness conditions (i)–(iii) in §3 after payload purge | Make the forgotten member's payload irretrievable at T1, complete physical purge under §4.1, and MAY retain the prior `RESOLVED` or `COEXISTENT_SCOPED` state without leaking the forgotten member (§3 item 3) |

## 6. Change control and non-goals

Any normative revision to this contract MUST ship with synchronized English and Chinese mirrors. Backlink cross-references in `02-domain-model/relationships-and-provenance.md` and `03-memory-brain/memory-lifecycle-manager.md` are deferred to non-colliding follow-up PRs to avoid concurrent write conflicts. This document does not modify implementation code, CI scripts, work-item indexes, or existing in-flight PR files.
