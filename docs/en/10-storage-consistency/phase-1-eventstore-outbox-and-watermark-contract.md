---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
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
      last_verification_note: "Pure logical Phase 1 EventStore durability, outbox atomicity, and commit-watermark contract."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Phase 1 EventStore durable write set, outbox atomicity, startup backfill, and commit-watermark handoff"
    canonical_scope_id: "consistency-recovery/phase-1-eventstore-outbox-and-watermark"
    canonical_scope_keywords:
      - eventstore-custody
      - outbox-atomicity
      - startup-backfill
      - commit-watermark
      - freshness-handoff
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/phase-1-eventstore-outbox-and-watermark-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/phase-1-eventstore-outbox-and-watermark-contract.md"
---

- Source: [Normative source specification](../../../10-storage-consistency/phase-1-eventstore-outbox-and-watermark-contract.md)
- Source revision: 5ebaa199bbec567e0a44f0e3714e97b9dd3b4ee4

# Phase 1 EventStore Durable Custody, Outbox Atomicity, and Watermark Handoff Contract

- Document ID: STOR-OUTBOX-WM-001
- Version: 1.0
- Related issue: #3091
- Status: Informative design proposal; Under-Review pending formal approval. This document is classified `Informative` and carries no binding force while `Candidate`; the obligations below become binding only when this contract is approved and promoted, at which point a separate governance update changes its classification to `Normative` and `Canonical`. Until then the existing normative documents named here remain controlling.
- Scope: Atomic EventStore append write set, durable compile-intent outbox, idempotent startup backfill, and commit-watermark visibility handoff.
- Non-claim: This document does not select a storage engine, define table schemas, or replace `04-memory-compiler` logical state-machine authority.

## 1. EventStore logical and durable custody split

`04-memory-compiler/phase-1-event-store-contract.md` remains the sole authority for the EventStore ingress lifecycle and its nine logical outcomes (`Received`, `Dedup Checked`, `Durably Appended`, `Receipt Issued`, `Duplicate Replayed`, `Idempotency Conflict`, `Append Failed`, `Idempotency Window Expired`, and `Forgotten Tombstone`).

The Phase 1 storage authority split that frames this contract is defined by `10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md` (`STOR-AUTH-BOUNDARY-001`). That document is the `Candidate` authority for the split; this contract elaborates its EventStore write-set obligations and MUST NOT be read as a second authority for the split itself. Where that document's §5 delegates a persistence mechanism to `10-storage-consistency`, this contract would state the EventStore write-set mechanism only on approval and only after a separate approved supersession decision; until then the existing documents control, a mechanism disagreement MUST fail closed to them, and this contract neither creates a second co-equal authority nor records anything in `lifecycle.supersession.supersedes`, which stays empty because no document is replaced or withdrawn. It does not supersede `02-domain-model/phase-1-sqlite-adapter-contract.md` or `04-memory-compiler/phase-1-event-store-contract.md`: the approved `02` decision remains in force, and `04` keeps its existing normative content until it is separately approved or revised.

`STOR-AUTH-BOUNDARY-001` is introduced by PR #3429 and is not yet present in the target branch. This contract therefore records a landing-order dependency, not a review gate: the text may be reviewed and approved as written, but it MUST NOT be merged ahead of PR #3429, MUST NOT be promoted to `Canonical` before that document exists in the target branch, and MUST fail closed if the reference cannot be resolved at merge time rather than infer the split.

On approval, this contract governs the durable realization of an accepted append. A successful new append MUST atomically persist, within one transactional commit unit:

- the immutable event envelope and its declared payload reference and digest;
- the authenticated idempotency identity and durable deduplication record;
- the initial `Pending` processing state;
- the deterministic `AcceptedReceipt` material;
- exactly one compile-intent outbox entry keyed by the immutable event identity;
- the append commit watermark and durable readback metadata.

The EventStore MUST NOT persist a partial subset as accepted. Scope authorization MUST precede idempotency lookup or replay. An authoritative Forget Tombstone takes precedence over duplicate replay and digest comparison. A different digest under the same active idempotency identity MUST reject without mutation, and retention-floor violations MUST reject without silent re-append.

## 2. Outbox atomicity and idempotent startup backfill

The compile-intent outbox is a durable intent ledger, not a delivery acknowledgement or completion proof:

- A newly accepted event and its compile-intent outbox entry MUST commit in the same atomic transaction.
- The outbox entry MUST be keyed by the original immutable event identity.
- An append rollback MUST leave neither a visible accepted event nor an outbox entry.
- Dispatch, worker leases, compiler execution, and terminal compiler outcomes remain owned by their respective contracts; none may be inferred from outbox existence.

Startup initialization MUST perform a bounded, idempotent reconciliation of legacy accepted events missing their required compile-intent outbox entry. Backfill MUST preserve the original event identity, payload digest, `accepted_at`, and receipt identity, and MUST NOT synthesize a replacement event or rewrite acceptance time.

If an existing outbox entry conflicts with the accepted event identity or digest, if required source evidence is missing, or if backfill atomicity cannot be established, startup MUST fail closed for the affected store and MUST NOT skip, duplicate, or expose an incomplete record as ready.

## 3. Commit-watermark allocation and visibility handoff

The EventStore commit watermark is an append-order coordinate; it is not Domain D `CanonicalCommitCursor`, Owner F `IndexWatermark`, or Runtime `DerivedIndexWatermark`:

1. Each new committed append MUST allocate exactly one strictly increasing watermark at the commit linearization point.
2. A rolled-back, rejected, expired, forgotten, or failed append MUST NOT consume or advance the watermark.
3. A duplicate replay MUST return the original watermark and MUST NOT allocate a new one.
4. A watermark MUST NOT be exposed to readers before the transaction commits durably.
5. Any gap, duplicate allocation, regression, missing commit record, or event/receipt/outbox mismatch MUST block freshness-sensitive visibility until reconciled.
6. Downstream consumers MUST distinguish append progress from derived-index progress; no `max()`, default, or inferred contiguous prefix may conceal a gap.

## 4. Normative invariants (`STOR-I01`–`STOR-I06`)

- `STOR-I01`: One accepted append has one atomic durable write set.
- `STOR-I02`: A compile-intent outbox entry and its accepted event commit together.
- `STOR-I03`: Startup backfill is idempotent and preserves original event identity and `accepted_at`.
- `STOR-I04`: Failed or rolled-back writes consume zero commit watermark values.
- `STOR-I05`: Duplicate replay returns the original receipt and watermark.
- `STOR-I06`: EventStore commit watermark, Domain D `CanonicalCommitCursor`, Owner F `IndexWatermark`, and Runtime `DerivedIndexWatermark` are strictly non-interchangeable.

## 5. Acceptance and negative/recovery vectors

| Vector | Input / fault | Required result |
|---|---|---|
| `STOR-NEG-01` | Crash before commit after partial writes | No partial event, receipt, outbox entry, or watermark is visible |
| `STOR-NEG-02` | Retry same identity and digest after durable commit | Exact original receipt and watermark; one event and one outbox entry |
| `STOR-NEG-03` | Retry same idempotency identity with a different digest | `IdempotencyConflict`; zero mutation |
| `STOR-NEG-04` | Retry below either retention coordinate | `IdempotencyWindowExpired`; no silent re-append |
| `STOR-REC-07` | Startup finds accepted event without outbox entry | Atomic idempotent backfill preserving event ID and `accepted_at` |
| `STOR-NEG-08` | Backfill entry conflicts with event identity or digest | Store remains not-ready; no guessed repair |
| `STOR-NEG-09` | Watermark gap, regression, or cross-coordinate substitution | Block freshness-sensitive visibility; require reconciliation |
| `STOR-NEG-12` | Attempt to promote `Accepted` directly to `Compiled`/`Published`/`Applied` | Reject promotion; require owning lifecycle transition |

## 6. Change control

Any normative change to the EventStore atomic write set, backfill rules, or watermark handoff MUST ship with synchronized English and Chinese mirrors.
