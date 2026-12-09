---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3091"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative Phase 1 physical-boundary contract; implementation, crash/power-loss, restore and production conformance are not asserted."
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
    canonical_status: Canonical
    canonical_scope: "Phase 1 SQLite physical persistence and EventStore storage boundary"
    canonical_scope_id: "consistency-recovery/phase-1-storage-eventstore-boundary"
    canonical_scope_keywords:
      - phase-1-sqlite
      - physical-persistence
      - eventstore
      - outbox-atomicity
      - commit-watermark
      - forget-projection
      - crash-recovery
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/10-storage-consistency/phase-1-storage-eventstore-boundary-contract.md"
    zh-CN: "docs/zh-CN/10-storage-consistency/phase-1-storage-eventstore-boundary-contract.md"
---

# Phase 1 Storage and EventStore Physical Boundary Contract

- Document ID: STOR-EVENT-BOUNDARY-001
- Version: 1.0
- Related issue: #3091
- Status: Normative design; Under-Review pending formal approval.
- Scope: Phase 1 Local-first, single-node SQLite physical persistence and the physical half of EventStore custody.
- Non-claim: This document does not assert implementation conformance, power-loss safety, media-level erasure, production readiness, or cross-host linearizability.

## 1. Purpose, authority, and precedence

This contract establishes one authoritative home for Phase 1 physical persistence obligations that were previously scattered across domain and compiler documents. It defines physical transaction, SQLite adapter, durable outbox, startup backfill, crash-recovery, commit-watermark handoff, and physical Forget/Tombstone projection requirements.

The authority split is mandatory:

1. 02-domain-model owns pure domain meaning, identity, invariants, and backend-neutral domain contracts. It does not own SQLite DDL or physical transaction mechanics.
2. 04-memory-compiler owns Event ingress meaning, Accepted semantics, processing lifecycle, state transitions, compiler intent, and business decisions. It does not own the physical SQLite implementation contract.
3. 10-storage-consistency, through this document, owns Phase 1 SQLite physical persistence and the physical realization of the EventStore durability boundary.
4. Memory Brain / Runtime orchestration owns application-level composition and the Memory Store facade boundary. A facade is not a second persistence authority.
5. The memory-store crate remains the L3 Port-composition facade recorded by the V3 dependency matrix; this document does not reassign crates or transfer physical SQLite ownership to that crate.

This document is authoritative only for the physical concerns listed above. The logical EventStore state machine remains in 04. The domain semantics remain in 02. A conflict between a physical implementation detail and an owning domain decision MUST be resolved in favor of the domain authority; physical storage MUST fail closed until the contract is reconciled.

## 2. Vocabulary and non-interchangeable state

| Term | Meaning | Must not be interpreted as |
|---|---|---|
| Accepted | 04 has durably accepted the immutable ingress envelope under its state machine | Compiled, verified, indexed, published, or canonical |
| Durable | The applicable physical transaction has crossed its declared commit boundary | Delivered, Applied, or globally replicated |
| Commit watermark | EventStore append-order position allocated by the successful append transaction | D CanonicalCommitCursor, F IndexWatermark, or Runtime DerivedIndexWatermark |
| Outbox intent | Durable record that work is required | A dispatched queue message or completed work |
| Unknown | Commit outcome cannot yet be established from authoritative durable evidence | Commit, abort, retry permission with a new identity, or absence |
| Forget projection | Physical representation of an authoritative Forget instruction | A new Forget authority or proof that physical media has been erased |

The states Accepted, Durable, Published, Applied, and Unknown MUST remain distinct in APIs, logs, metrics, receipts, and tests. No missing acknowledgement, process exit, timeout, absent cache entry, or local sequence may be used to infer a terminal state.

## 3. Phase 1 physical profile

The Phase 1 Local-first profile uses one physical SQLite database file, brain.sqlite, coordinated by one SqliteUnitOfWork. This is a bounded single-node profile, not a distributed transaction design.

For file-backed connections:

- Journal mode MUST be WAL.
- synchronous MUST be FULL on every opened connection.
- foreign_keys MUST be ON on every opened connection.
- busy_timeout MUST be bounded at 5 seconds.
- Write admission and the required write set MUST execute in one immediate SQLite write transaction.
- The transaction MUST contain no network call, remote coordinator wait, or unbounded external operation.
- The physical write set MUST commit completely or leave no partial externally visible effect.

In-memory SQLite is a test fixture only. It MUST NOT be represented as durable custody or evidence for the file-backed profile.

The current profile records the previously decided Phase 1 settings; it does not broaden the existing test evidence. Same-process races across independent SQLite Connection objects do not establish multi-process, multi-host, kernel-crash, power-loss, controller-cache, media-corruption, backup/restore, or production durability guarantees.

## 4. Physical adapter and Storage Trait boundary

The Storage Trait remains a backend-neutral port. Its operation names, resolved-Scope requirement, identity checks, expected-version compare-and-swap, and idempotency meaning remain part of the domain/application contract.

This document owns the obligations imposed on a physical adapter implementing that port:

1. A physical adapter MUST persist the immutable version, current-version pointer update, idempotency result, and Owner-issued commit sequence reference as one recoverable write set where the owning contract requires them to be atomic.
2. The adapter MUST authorize the resolved Scope before returning an idempotency receipt or reading protected state.
3. The adapter MUST NOT mint a D CanonicalCommitCursor, ForgetFence, PermissionEpoch, or other Owner-issued authority value.
4. The adapter MUST NOT promote a stale projection to canonical state.
5. A repeated idempotency key with the same request digest MAY return the original durable receipt; the same key with a different digest MUST reject with IdempotencyConflict and zero mutation.
6. A failed compare-and-swap MUST leave no partial version, pointer, commit-log, idempotency, receipt, or outbox effect.
7. A physical adapter MUST expose an indeterminate commit as Unknown and MUST reconcile using the original operation identity and digest.

The adapter does not own domain identity semantics, policy decisions, compiler lifecycle, or the Memory Store facade's application orchestration.

## 5. EventStore custody: logical and physical halves

04-memory-compiler/phase-1-event-store-contract.md remains the authority for the EventStore ingress lifecycle and its nine states/outcomes. It defines Received, Dedup Checked, Durably Appended, Receipt Issued, Duplicate Replayed, Idempotency Conflict, Append Failed, Idempotency Window Expired, and Forgotten Tombstone, together with their logical transition rules.

This document owns only the physical realization of those decisions. A successful new append MUST atomically persist, within the same physical transaction:

- the immutable event envelope and its declared payload reference and digest;
- the authenticated idempotency identity and durable deduplication record;
- the initial Pending processing state;
- the deterministic AcceptedReceipt material;
- exactly one compile-intent outbox row keyed by the immutable event identity;
- the append commit watermark and any physical metadata required to read back the committed result.

The EventStore MUST NOT persist a partial subset as accepted. A successful physical commit is necessary for Accepted but does not imply compilation, verification, indexing, publication, or canonical Memory mutation.

Scope authorization MUST precede idempotency replay. An authoritative Forget Tombstone takes precedence over duplicate replay and digest comparison. A different digest under the same active idempotency identity MUST reject without mutation. Retention-floor violations MUST reject without silently re-appending.

## 6. Outbox atomicity and startup backfill

The compile-intent outbox is a durable intent ledger, not a queue-delivery acknowledgement.

- A newly accepted event and its compile-intent outbox row MUST commit in the same physical transaction.
- The outbox row MUST be keyed by the original immutable event identity.
- An append rollback MUST leave neither a visible accepted event nor an outbox row.
- Dispatch, worker lease, compiler processing, and terminal compiler state remain owned by their respective contracts; none is inferred from row existence.

Startup initialization MUST perform a bounded, idempotent reconciliation of legacy accepted events that lack their required compile-intent outbox row. Backfill MUST preserve the original event identity, payload digest, accepted_at, and receipt identity. It MUST NOT create a replacement event or rewrite the original acceptance time.

If an existing outbox row conflicts with the accepted event identity or digest, if required source evidence is missing, or if the backfill transaction cannot be proven atomic, startup MUST fail closed for the affected store. It MUST NOT guess, silently skip, create a second intent, or expose an incomplete accepted record as ready.

## 7. Commit-watermark allocation and visibility handoff

The EventStore commit watermark is an append-order coordinate. It is not a domain-issued D cursor and is not an F index watermark.

1. A new successful append MUST allocate exactly one strictly increasing watermark at the successful physical commit linearization point.
2. A rolled-back, rejected, expired, forgotten, or failed append MUST NOT consume or advance the watermark.
3. A duplicate replay MUST return the original watermark and MUST NOT allocate another one.
4. A watermark MUST NOT be published to readers before the transaction commits.
5. A gap, duplicate allocation, regression, missing commit record, or mismatch between the event, receipt, and outbox MUST block freshness-sensitive visibility and require reconciliation.
6. The downstream consumer MUST distinguish append progress from derived-index progress. An index watermark cannot prove EventStore durability, and an EventStore watermark cannot prove index catch-up.

The exact mapping from EventStore append progress to the Runtime/Index consumer's freshness proof MUST remain explicit and auditable. No max(), default, or inferred contiguous prefix may conceal a gap.

## 8. Forget Fence and Tombstone physical projection

D remains the sole issuer of logical ForgetFence and canonical cursor authority. I remains the independent authorization and anti-rollback authority. Storage persists and validates their authoritative references and maintains physical projections; Storage MUST NOT mint, advance, repair, or independently adjudicate D or I authority.

Physical requirements:

- Every append and replay path MUST check the current authoritative Forget/Tombstone state after Scope authorization and before returning a receipt or exposing payload metadata.
- A covered event or idempotency identity MUST reject as Forgotten Tombstone; no event, receipt, outbox, cache, index, or payload metadata may be resurrected or leaked.
- A local fence table is a projection only. A locally larger sequence or self-consistent database is not proof of current D/I authority.
- Startup, restore, and rebuild MUST reconcile the physical projection against current authoritative D and I anchors before affected reads, writes, publication, indexing, or delivery are enabled.
- Missing, stale, conflicting, rolled-back, or unverifiable authority evidence MUST leave affected operations fenced and fail closed.
- Tombstone retention MUST cover the applicable replay and backup horizon. Pruning MUST NOT remove a marker still required to prevent resurrection.
- Logical suppression, index purge, backup purge, and media-level irrecoverability are distinct outcomes. No one outcome may be claimed from another.

## 9. Crash recovery and Unknown

Recovery MUST reuse the original event identity, idempotency identity, request digest, and operation identity.

| Crash cut | Required recovery |
|---|---|
| Before transaction commit | Roll back all writes; no receipt, outbox intent, or watermark advance |
| After commit, before receipt reaches caller | Resolve the original idempotency identity and return the byte-equivalent original receipt; do not append again |
| During startup backfill | Re-run idempotently or remain not-ready; never expose a partial backfill |
| During outbox dispatch | Preserve durable intent and use the owning dispatcher's idempotent delivery/retry contract |
| During watermark readback | Treat missing or inconsistent evidence as Unknown/stale; block freshness-sensitive use |
| During Forget projection or restore | Keep affected targets fenced until D/I authority and projection coverage are independently verified |

Unknown MUST remain Unknown until durable evidence resolves the same operation. Timeout, process death, lease expiry, missing acknowledgement, or absence from an in-memory cache MUST NOT be treated as abort or commit. A retry MUST NOT mint a new event ID, idempotency key, or digest.

## 10. Fail-closed error and disposition matrix

The following matrix defines physical disposition. Existing owner-defined error codes remain authoritative; this document does not invent new public wire codes.

| Condition | Required disposition | Forbidden fallback |
|---|---|---|
| Scope authorization fails | Reject before dedup lookup or receipt replay | Reveal whether an event or key exists |
| Same idempotency key, different digest | IdempotencyConflict; zero mutation | Replace payload or issue a new receipt |
| Key or timestamp below retention floor | IdempotencyWindowExpired; no append | Reissue with fresh timestamp or new event ID |
| Authoritative Forget Tombstone covers event/key | ForgottenTombstone; suppress and reject | Replay, resurrect, or disclose payload metadata |
| Write admission exceeds 5 seconds | AppendFailed / STORAGE_BUSY_RETRYABLE; rollback | Partial commit or watermark advance |
| Commit outcome cannot be read back | Preserve Unknown; reconcile original operation | Infer commit/abort from timeout or process exit |
| Outbox backfill source/target mismatch | Keep store not-ready; require authoritative repair | Skip, duplicate, or rewrite accepted event |
| Watermark gap or event/receipt/outbox mismatch | Block freshness-sensitive visibility | Fill gap with a synthetic or maximum value |
| D or I authority unavailable or unverifiable | Keep affected operations fenced | Trust local projection or backup-local sequence |
| Restore artifact, path, lineage, or anchor mismatch | Reject activation and remain inactive | Activate partially or repair from local maximum |

## 11. Supersession and authority mapping

This section maps five existing specifications without editing or deleting them. Historical files remain immutable unless a separately authorized change explicitly says otherwise.

| Existing specification | Retained authority | Supersession by this document |
|---|---|---|
| 02-domain-model/phase-1-sqlite-adapter-contract.md | Historical Phase 1 decision and bounded evidence record | This document is the sole current authority for SQLite physical profile, adapter write-set, and recovery obligations. The historical file is a compatibility/evidence pointer, not a competing physical contract. |
| 02-domain-model/phase-1-storage-trait-contract.md | Backend-neutral Storage port operations, Scope semantics, identity/CAS/idempotency meaning | Physical adapter realization, transaction durability, SQLite settings, and physical recovery are governed here; the port contract is not moved wholesale. |
| 02-domain-model/phase-1-memory-store.md | Application facade purpose, domain validation, Scope propagation, and orchestration semantics | The facade does not own DDL, physical transactions, outbox persistence, or SQLite recovery. Its implementation boundary remains Brain/Runtime orchestration and Port composition. |
| 04-memory-compiler/phase-1-event-store-contract.md | Event ingress semantics, nine-state lifecycle, Accepted meaning, retention policy semantics, and compiler intent | Physical transaction, SQLite outbox persistence, startup backfill mechanics, and physical crash recovery are governed here. 04 remains the logical state-machine authority. |
| 10-storage-consistency/storage-physical-consistency-contract.md | Broader candidate treatment of multi-resource consistency, visibility, restore, and cross-authority recovery | This document is the specific Phase 1 SQLite/EventStore physical authority. The broader candidate remains non-canonical and does not override this narrower Phase 1 contract; no general Phase 2 topology is selected here. |

02-domain-model/domain-model-overview.md remains the pure-domain scope boundary. 01-system-architecture/system-boundaries.md remains the cross-layer authority boundary; its system-level policy is not copied or edited here. Physical implementation detail is owned by this document.

### 11.1 Section-by-section authority and supersession mapping for `01-system-architecture/system-boundaries.md` (§14–§16)

To eliminate cross-document ambiguity without editing `01-system-architecture/system-boundaries.md` while it is held by in-flight OPEN PRs (`#3046`, `#3246`), the table below defines the exact section-by-section authority split across `01`, Domain D normative contracts, and this `10` Phase 1 physical contract:

| `01` section | Cross-layer boundary retained in `01` | Logical authority in Domain D / owning domain | Phase 1 SQLite physical execution constraints governed by `10` (this document) |
|---|---|---|---|
| `01 §14` (Forget Fence authority boundary) | Cross-layer boundary ruling that D's canonical contract is the sole logical Forget authority, local suppression is not Global Forget Completion, and unreadable D authority fails closed | Domain D (`01-system-architecture/forget-fence-and-completion-contract.md`) and Owner I control-plane contracts own logical `ForgetOperation` / `ForgetFence` target, lineage, and authorization semantics | Physical SQLite projection of authoritative Forget/Tombstone records, fail-closed `ForgottenTombstone` rejection preventing replay/resurrection/metadata disclosure, and startup/restore anchor checks; Storage never mints independent D Fence/Cursor or I authority |
| `01 §15` (Canonical commit cursor authority, §§15.1–15.8) | Cross-layer partition/authority boundary (single logical Brain authority, per-tenant/shard partition scope, no cross-partition total order, cross-authority/partition comparison rejection, `max_snapshot_assembly_wait` budget boundary, and non-goals) | Domain D owns logical `CanonicalCommitCursor` `(authority_identity, epoch_or_incarnation, partition_identity, sequence)`, `MemoryVersion` lineage/cursor binding, atomic `commit_identity` envelope, multi-partition cut proof, and logical `Committed` / `Aborted/Failed` / `Unknown` semantics | Phase 1 SQLite physical append watermark and durable receipt handoff, atomic event+outbox write set, strict non-substitution between EventStore physical append watermark and D `CanonicalCommitCursor` (STOR-I06), gap detection without synthetic fill, and physical crash-recovery preservation of `Unknown` until durable reconciliation |
| `01 §16` (Local-first consistency budgets B1–B5 & Fail-closed gates FC-01–FC-07, §§16.1–16.6) | Architecture-level B1–B5 budgets, FC-01–FC-07 fail-closed gates, Owner A–I final adjudication (A4-2 no tenth Owner, A4-3 component/Owner decoupling), one-way `IndexWatermark` dependency (A4-4), and Bug-04/Bug-07/Bug-08 downstream split | Existing Owners A–I retain sole final logical adjudication per budget (B1/B2 Owner D, B3 Owner F referencing Owner D's canonical cursor, B4 Owner I, B5 Owner A readiness coordination); no Storage tenth Owner is created | Phase 1 SQLite physical execution and evidence obligations backing B1–B5: B1 durable write confirmation and SQLite WAL/synchronous profile; B2 fail-closed cut/anchor enforcement without partial views; B3 EventStore physical watermark isolation from F `IndexWatermark`; B4 physical Forget/Tombstone suppression and restore anti-rollback rejection; B5 idempotent startup outbox backfill, crash-recovery reconciliation, and keeping affected scope non-`READY` while `Unknown` or evidence is incomplete |

**Deferred deduplication of `01 §14–§16`:** `01-system-architecture/system-boundaries.md` is intentionally untouched in this PR to preserve zero file overlap with OPEN PRs `#3046` and `#3246`. Body deduplication and trimming of `01 §14–§16` will be landed in a dedicated non-colliding follow-up PR after `#3046` merges and releases `01-system-architecture/system-boundaries.md`.

## 12. Normative invariants

- STOR-I01: One accepted append has one atomic physical write set.
- STOR-I02: An outbox intent and its accepted event commit together.
- STOR-I03: Startup backfill is idempotent and preserves original event identity and accepted_at.
- STOR-I04: Failed or rolled-back writes consume no commit watermark.
- STOR-I05: Duplicate replay returns the original receipt and watermark.
- STOR-I06: EventStore watermark, D CanonicalCommitCursor, F IndexWatermark, and Runtime DerivedIndexWatermark are not interchangeable.
- STOR-I07: Storage never mints D Fence/Cursor or I authorization authority.
- STOR-I08: Forget Tombstones prevent replay, resurrection, and metadata disclosure.
- STOR-I09: Unknown remains unresolved until the same operation is reconciled from durable evidence.
- STOR-I10: In-memory SQLite and local tests do not prove power-loss, media, restore, multi-host, or production conformance.

## 13. Acceptance and negative/recovery vectors

A conforming design and implementation review MUST address every vector. A passing document checker is not implementation evidence.

| Vector | Input / fault | Required result |
|---|---|---|
| STOR-NEG-01 | Crash before physical commit after partial statements | No partial event, receipt, outbox, or watermark is visible |
| STOR-NEG-02 | Retry same identity and digest after durable commit | Exact original receipt and watermark; one event and one outbox row |
| STOR-NEG-03 | Retry same idempotency identity with a different digest | IdempotencyConflict; zero mutation |
| STOR-NEG-04 | Retry below either retention coordinate | IdempotencyWindowExpired; no silent re-append |
| STOR-NEG-05 | Forget Tombstone covers an append or replay | ForgottenTombstone; zero resurrection and metadata leak |
| STOR-REC-06 | Crash after commit before receipt transmission | Resolve original commit; return original receipt; no second append |
| STOR-REC-07 | Startup finds accepted event without outbox row | Atomic idempotent backfill; preserve event ID and accepted_at |
| STOR-NEG-08 | Backfill row conflicts with event identity or digest | Store remains not-ready; no guessed repair |
| STOR-NEG-09 | Watermark gap, regression, or cross-coordinate substitution | Block freshness-sensitive visibility; require reconciliation |
| STOR-NEG-10 | D/I anchor missing, stale, or unverifiable at startup/restore | Keep affected target fenced and reject activation |
| STOR-NEG-11 | Commit readback is unavailable after timeout | Preserve Unknown; reconcile same operation; no replacement identity |
| STOR-NEG-12 | Attempt to treat Accepted as Compiled, Published, or Applied | Reject the state promotion; require the owning lifecycle transition |

## 14. Change control and explicit non-goals

Any change to this authority split, SQLite profile, EventStore transaction write set, Forget/Tombstone precedence, or error disposition requires an explicit normative revision and synchronized English/Chinese mirrors with a complete bilingual manifest.

This document does not authorize changes to crates/**, scripts/ci/**, 14-ai-development/work-items/INDEX.md, system-boundaries.md, or any file owned by an OPEN PR. It does not specify Rust APIs, DDL migrations, runtime algorithms beyond the physical obligations above, distributed 2PC, multi-host consensus, media-level cryptographic erasure, or production SLOs.
