---
document_metadata:
  domain: consistency-recovery
  role: design-specification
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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Static source scan of origin/main 818b700c93204d2b46ff1e95c2aea1269d21cfef only; no runtime, migration, gate or test execution is claimed."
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
    canonical_status: Candidate
    canonical_scope: "Durable delivery state machine for the compile outbox: exclusive claim, lease recovery, idempotent acknowledgement, dead-letter handling and compile-effect idempotency"
    canonical_scope_id: "consistency-recovery/outbox-delivery-state-machine"
    canonical_scope_keywords:
      - compile-outbox
      - delivery-state-machine
      - lease
      - acknowledgement
      - idempotency
      - dead-letter
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Outbox Delivery State Machine

**Status: CANDIDATE**

**Baseline (audited):** `818b700c93204d2b46ff1e95c2aea1269d21cfef`; rebased onto `e02afb91defc192ee4f2382b6cf96aef575ee11b`, where the outbox code in `crates/memory-event-store-sqlite` and `crates/memory-compiler` is unchanged and `crates/brain-cli/src/main.rs` differs only inside its tests.

**Target:** `10-storage-consistency/outbox-delivery-state-machine.md`

**Approval:** Owner approval required before implementation.

## 1. Purpose and Scope

### 1.1 Purpose

This document proposes a durable delivery state machine for `compile_outbox`.

The existing implementation establishes atomic insertion of accepted events, payloads, and compile intents. However, the current outbox has no durable delivery status, exclusive claim, acknowledgement ledger, or lease-based crash recovery.

The proposed design introduces:

1. Exclusive claim ownership.
2. Durable lease expiration and reclamation.
3. Idempotent acknowledgement.
4. Retry scheduling and dead-letter handling.
5. Durable protection against duplicate compile effects across process crashes.
6. Explicit separation between Storage physical delivery bookkeeping and D-issued logical Fence/Cursor authority.

### 1.2 Scope

This proposal covers:

- `memory-event-store-sqlite` outbox schema.
- Outbox claim, renewal, acknowledgement, retry, and dead-letter semantics.
- `brain-cli compile` consumer integration.
- Durable compile-effect idempotency.
- Schema migration, verification, and rollback.
- Changes required in existing outbox atomicity tests.

This proposal does not authorize production implementation.

### 1.3 Existing architecture

The existing consumer is `brain-cli compile` itself.

The current execution sequence is:

1. `accept_with_payload` commits the accepted event, payload, and compile intent in one SQLite transaction.
2. `brain-cli` calls `pending_compile_intents()`.
3. It finds the intent associated with the accepted receipt.
4. It passes the intent to `run_compiler_stage`.
5. Compilation writes to the separate `--store` database and a per-run temporary admission database.

There is currently:

- No background worker.
- No independent drainer.
- No daemon.
- No durable claim operation.
- No acknowledgement operation.
- No lease recovery mechanism.

`pending_compile_intents()` remains a read-only snapshot API. It must not silently acquire consumption semantics.

## 2. Architectural Invariants

The proposed implementation MUST preserve the following invariants.

| ID | Invariant | Required behavior |
|---|---|---|
| O1 | Atomic enqueue | Event, payload, and initial outbox intent commit together |
| O2 | Exclusive claim | At most one active lease owns an intent |
| O3 | Idempotent acknowledgement | Repeated acknowledgement cannot create duplicate delivery effects |
| O4 | Crash recovery | Expired leases become eligible for reclamation |
| O5 | Monotonic physical ordering | Existing event_row/outbox_row ordering remains unchanged |
| O6 | Durable delivery | Failed compilation does not silently remove the intent |
| O7 | Integrity | Payload digest verification remains fail-closed |
| O8 | Logical authority | Storage does not issue or advance D logical Fence/Cursor values |
| O9 | Effect idempotency | A committed compile effect cannot be applied twice for the same event |
| O10 | State separation | Delivery status is not silently substituted for ProcessingState |

### 2.1 Delivery bookkeeping is not logical authority

The following fields are Storage-local physical delivery bookkeeping:

- `status`
- `lease_owner`
- `lease_token`
- `lease_expires_at_ns`
- `attempt_count`
- `next_attempt_at_ns`
- `last_error`
- `delivered_at_ns`

They MUST NOT be exposed as:

- Logical generation.
- Logical commit cursor.
- D-issued Fence.
- D-issued authoritative sequence.
- A replacement for an authoritative D cursor.

`outbox_row` remains a SQLite physical row identifier.

The local delivery ledger MUST NOT introduce an independent logical clock.

### 2.2 Time authority

All lease and retry timestamps MUST use the existing `SqliteEventStore::now()` time source.

The implementation may parse its existing nanosecond string into an integer representation for arithmetic.

It MUST NOT introduce:

- An external NTP authority.
- A separate timestamp service.
- A process-local monotonic counter used as a logical ordering authority.
- A second logical clock.

All timestamp comparisons are local delivery scheduling decisions, not logical event ordering decisions.

## 3. Minimum Delivery State Machine

### 3.1 State set

The proposed status set is:

| Status | Meaning |
|---|---|
| `pending` | Eligible for initial delivery or retry when its retry time is reached |
| `leased` | Exclusively claimed by one active consumer invocation |
| `delivered` | Durable compile effect confirmed and acknowledgement committed |
| `dead_letter` | Automatic retries exhausted; operator intervention required |

No additional `processing` status is introduced.

`leased` represents the ownership of a delivery attempt, not the business processing state.

### 3.2 Legal transitions

| From | To | Trigger | Required condition |
|---|---|---|---|
| `pending` | `leased` | `brain-cli compile` claim | Eligible retry time; atomic claim succeeds |
| `leased` | `leased` | Current lease owner renews | Matching lease token; lease not expired |
| `leased` | `pending` | Consumer reports retryable failure | Matching lease token |
| `leased` | `pending` | Lease recovery | Lease expiration reached |
| `leased` | `delivered` | Consumer acknowledges | Durable compile effect already committed |
| `leased` | `dead_letter` | Consumer reports terminal failure | Matching lease token; retry limit reached |
| `dead_letter` | `pending` | Authorized operator redrives | Explicit administrative action |

The following transitions are prohibited:

- `pending` → `delivered` without a successful durable compile effect.
- `pending` → `dead_letter` without a delivery attempt or explicit administrative decision.
- `delivered` → `pending`.
- `delivered` → `leased`.
- `dead_letter` → `delivered` without successful processing.
- Any transition using a stale or mismatched lease token.

### 3.3 Transition ownership

Only the SQLite event-store delivery API may modify delivery state.

The CLI is a caller of that API. It must not directly update delivery columns.

The API contract consists of:

- `claim_next_compile_intent`
- `renew_compile_intent_lease`
- `ack_compile_intent`
- `retry_compile_intent`
- `recover_expired_compile_leases`
- `redrive_dead_letter_compile_intent`

These are proposed interfaces, not existing APIs.

The existing `EventStore` trait does not currently provide these operations. This proposal does not assume that the existing trait already supports them.

### 3.4 Idempotency keys

Three distinct identities are required.

| Operation | Idempotency identity |
|---|---|
| Intent creation | `event_row` |
| Delivery ownership | `outbox_row + lease_token` |
| Compile effect | `event_row + payload_digest` |

`event_row` remains unique in `compile_outbox`.

A lease token is a random opaque ownership token. It is not a logical cursor, event sequence, or generation.

The compile-effect identity is stable across retries and process restarts.

### 3.5 Failure and retry policy

The automatic retry limit is **10 delivery attempts**.

The initial retry delay is 5 seconds.

Subsequent retry delays use exponential backoff:

`min(5 seconds × 2^(attempt_count - 1), 15 minutes)`

The actual scheduled timestamp is calculated using the existing `now()` time source.

| Failure | Action |
|---|---|
| Temporary compiler error | Return to `pending` with backoff |
| Temporary storage error | Return to `pending` with backoff |
| Process crash | Recover through lease expiration |
| Payload integrity mismatch | Fail closed; do not compile; require investigation |
| Retry limit exhausted | Transition to `dead_letter` |
| Duplicate successful compile effect | Skip duplicate effect and acknowledge |
| Invalid or stale lease token | Reject state mutation |

Payload integrity errors MUST NOT be converted into successful acknowledgements.

A terminal integrity error may be moved to `dead_letter` through an explicit failure transition, preserving its diagnostic information.

## 4. Schema Design

### 4.1 Migration strategy

The existing `initialize()` executes on every database open.

Consequently, adding unconditional `ALTER TABLE` statements to the existing initialization SQL is not acceptable.

The proposed migration uses an explicit schema-version gate.

The implementation MUST:

1. Create the schema-version table if absent.
2. Read the current schema version.
3. Execute each pending migration exactly once.
4. Perform the migration inside a write transaction.
5. Record the completed version in the same transaction.
6. Preserve the existing idempotent historical outbox backfill.

The existing `INSERT OR IGNORE` backfill MUST remain operational after the migration.

### 4.2 Proposed migration DDL

The following DDL is the proposed versioned migration for an existing database.

```sql
BEGIN IMMEDIATE;

ALTER TABLE compile_outbox
    ADD COLUMN status TEXT NOT NULL DEFAULT 'pending'
    CHECK (
        status IN ('pending', 'leased', 'delivered', 'dead_letter')
    );

ALTER TABLE compile_outbox
    ADD COLUMN lease_owner TEXT;

ALTER TABLE compile_outbox
    ADD COLUMN lease_token TEXT;

ALTER TABLE compile_outbox
    ADD COLUMN lease_expires_at_ns INTEGER;

ALTER TABLE compile_outbox
    ADD COLUMN attempt_count INTEGER NOT NULL DEFAULT 0
    CHECK (attempt_count >= 0);

ALTER TABLE compile_outbox
    ADD COLUMN next_attempt_at_ns INTEGER NOT NULL DEFAULT 0;

ALTER TABLE compile_outbox
    ADD COLUMN last_error TEXT;

ALTER TABLE compile_outbox
    ADD COLUMN delivered_at_ns INTEGER;

ALTER TABLE compile_outbox
    ADD COLUMN updated_at_ns INTEGER NOT NULL DEFAULT 0;

CREATE INDEX compile_outbox_pending_idx
    ON compile_outbox (
        status,
        next_attempt_at_ns,
        event_row,
        outbox_row
    );

CREATE INDEX compile_outbox_lease_expiry_idx
    ON compile_outbox (
        status,
        lease_expires_at_ns
    );

CREATE TABLE IF NOT EXISTS outbox_schema_metadata (
    schema_version INTEGER NOT NULL
);

INSERT INTO outbox_schema_metadata (schema_version)
SELECT 1
WHERE NOT EXISTS (
    SELECT 1 FROM outbox_schema_metadata
);

COMMIT;
```

**Migration execution requirement:** this DDL is executed only when the schema-version gate determines that version 1 has not yet been applied. It MUST NOT be executed unconditionally on every open.

For a new database, the canonical `CREATE TABLE compile_outbox` definition should contain the same columns and constraints, so that a fresh installation does not require an artificial version-0 upgrade.

### 4.3 State consistency constraints

The following invariants must be enforced by the delivery API and, where practical, by database constraints or triggers:

| State | Lease owner | Lease token | Expiry | Delivered timestamp |
|---|---|---|---|---|
| pending | NULL | NULL | NULL | NULL |
| leased | NOT NULL | NOT NULL | NOT NULL | NULL |
| delivered | NULL | NULL | NULL | NOT NULL |
| dead_letter | NULL | NULL | NULL | NULL |

A transition must update all associated fields atomically.

For example, releasing a lease MUST clear its owner, token, and expiry in the same transaction that changes its status.

### 4.4 Historical backfill

Existing rows are migrated as follows:

| Existing condition | New state |
|---|---|
| Existing compile intent without delivery metadata | `pending` |
| Existing accepted event with no outbox intent | Created by existing backfill |
| Existing event already represented in outbox | No duplicate intent |
| Existing event with no payload | Remains subject to existing join and integrity behavior |

The existing backfill MUST remain:

```sql
INSERT OR IGNORE INTO compile_outbox (
    event_row,
    intent_kind,
    created_at
)
SELECT
    event_row,
    'compile',
    accepted_at
FROM accepted_events;
```

The backfill MUST NOT:

- Generate new event_row values.
- Reorder existing events.
- Reset delivered states.
- Reset attempt counters.
- Create duplicate intents.
- Infer delivery completion from ProcessingState.

For existing databases, newly added columns receive their migration defaults. No historical intent may be assumed delivered merely because it was previously read or compiled.

### 4.5 Append-only protection

A blanket `compile_outbox_no_update` trigger is not appropriate for this design.

The new delivery state machine requires controlled updates to delivery metadata. A blanket UPDATE prohibition would prevent claims, renewals, retries, and acknowledgements.

The chosen approach is to protect the immutable identity and intent fields while allowing state-machine-controlled updates.

Proposed trigger:

```sql
CREATE TRIGGER IF NOT EXISTS
    compile_outbox_immutable_fields
BEFORE UPDATE OF
    outbox_row,
    event_row,
    intent_kind,
    created_at
ON compile_outbox
BEGIN
    SELECT RAISE(
        ABORT,
        'compile_outbox immutable fields cannot be updated'
    );
END;
```

This trigger does not prohibit legitimate delivery-state transitions.

It also does not claim that SQLite itself can authenticate which caller is authorized to perform a state transition. That authorization remains part of the delivery API contract.

The obsolete test-only:

```sql
DROP TRIGGER IF EXISTS compile_outbox_no_update;
```

MUST be removed when the associated fixture is updated.

Comments claiming that `compile_outbox_no_update` already exists MUST also be corrected.

## 5. Lease Semantics

### 5.1 Lease duration

The initial lease duration is **5 minutes**.

A running compile operation renews its lease every **60 seconds**.

These values are initial operational defaults, not logical protocol constants.

They may later be changed through an explicitly approved configuration policy.

### 5.2 Atomic claim

Claiming MUST occur inside `BEGIN IMMEDIATE`.

The operation:

1. Reads the current timestamp from the existing event-store clock.
2. Finds the earliest eligible intent.
3. Selects an intent in `pending` state whose retry time has arrived, or an expired `leased` intent.
4. Generates a new opaque lease token.
5. Updates the intent to `leased`.
6. Increments the attempt count.
7. Records the lease expiration.
8. Commits the transaction.
9. Returns the claimed intent and lease token.

The claim selection order is:

```sql
ORDER BY event_row ASC, outbox_row ASC
```

The timestamp `created_at` is not a sorting authority.

### 5.3 Claim SQL

The following illustrates the required transaction behavior:

```sql
BEGIN IMMEDIATE;

SELECT outbox_row, event_row
FROM compile_outbox
WHERE
    (
        status = 'pending'
        AND next_attempt_at_ns <= :now_ns
    )
    OR
    (
        status = 'leased'
        AND lease_expires_at_ns <= :now_ns
    )
ORDER BY event_row ASC, outbox_row ASC
LIMIT 1;
```

After selecting the row, the same transaction performs:

```sql
UPDATE compile_outbox
SET
    status = 'leased',
    lease_owner = :lease_owner,
    lease_token = :lease_token,
    lease_expires_at_ns = :lease_expires_at_ns,
    attempt_count = attempt_count + 1,
    next_attempt_at_ns = 0,
    last_error = NULL,
    delivered_at_ns = NULL,
    updated_at_ns = :now_ns
WHERE
    outbox_row = :outbox_row
    AND (
        (
            status = 'pending'
            AND next_attempt_at_ns <= :now_ns
        )
        OR
        (
            status = 'leased'
            AND lease_expires_at_ns <= :now_ns
        )
    );
```

The caller MUST verify that exactly one row was updated before committing.

If no row was updated, the claim is unsuccessful.

```sql
COMMIT;
```

The actual implementation must also load the corresponding event, envelope, and payload and perform the existing digest verification before passing the intent to the compiler.

A failed integrity check must not result in a successful delivery.

### 5.4 Lease renewal

Renewal requires:

- Matching `outbox_row`.
- Matching `lease_owner`.
- Matching `lease_token`.
- Current state `leased`.
- Lease not already expired.

The renewal extends the expiry to five minutes after the current timestamp.

A stale owner cannot renew a lease reclaimed by another process.

### 5.5 Lease expiration and crash recovery

A crashed process leaves its row in `leased`.

The next claimant can reclaim it when:

```sql
lease_expires_at_ns <= :now_ns
```

Reclamation is performed as part of the atomic claim transaction.

No background worker is required.

The next invocation of `brain-cli compile` can recover expired leases.

An expired lease does not imply that the previous compilation failed. The previous process may have committed its compile effect immediately before crashing.

Therefore, every reclaimed event MUST pass through the compile-effect idempotency check before new compile effects are applied.

### 5.6 Lease token fencing

Every state mutation originating from a consumer must include the lease token.

A consumer with an expired or replaced token cannot:

- Renew.
- Retry.
- Acknowledge.
- Move an event to dead-letter.

This prevents a stale process from modifying a delivery now owned by another invocation.

## 6. Consumer Contract

### 6.1 Consumer identity

The consumer remains:

`brain-cli compile`

This proposal does not introduce a daemon, worker process, or independent drainer.

The consumer owns one delivery attempt at a time.

### 6.2 Proposed execution sequence

The new sequence is:

1. Accept the event using the existing atomic acceptance operation.
2. Claim the corresponding compile intent.
3. Verify the payload digest and envelope integrity.
4. Check the durable compile-effect ledger.
5. If an effect already exists with the same event identity and digest, skip duplicate effect application.
6. Otherwise, execute the compiler stage.
7. Commit the durable compile effect and its idempotency record atomically in the authoritative storage database.
8. Acknowledge the outbox intent using its current lease token.
9. Return the compile result.

The existing receipt visibility check is not a substitute for claim.

### 6.3 Compile transaction boundary

The following databases remain distinct:

| Database | Responsibility |
|---|---|
| Event-store SQLite | Accepted event, payload, outbox, delivery state |
| `--store` SQLite | Durable compiled storage effects |
| Temporary admission SQLite | Per-run admission decisions and temporary state |

The outbox acknowledgement MUST occur only after durable compile effects have committed.

It MUST NOT occur before compiler execution.

It MUST NOT be treated as part of the same transaction as the storage database commit.

### 6.4 Durable compile-effect ledger

A crash can occur between:

1. The storage database committing its compile effects.
2. The event-store database committing its acknowledgement.

The next invocation will reclaim the intent.

Without a separate durable idempotency record coupled to the compile effects, this sequence can duplicate compilation.

The proposal therefore requires a durable ledger in the authoritative `--store` database.

Proposed DDL:

```sql
CREATE TABLE IF NOT EXISTS compile_effect_ledger (
    event_row INTEGER PRIMARY KEY,
    payload_digest TEXT NOT NULL,
    committed_at_ns INTEGER NOT NULL
);
```

The primary key is the stable event identity.

The compiler integration MUST ensure that insertion into this ledger and the durable compile effects are committed in the same SQLite transaction.

The transaction contract is:

```sql
BEGIN IMMEDIATE;

-- Verify whether the event already has a durable compile effect.
SELECT event_row, payload_digest
FROM compile_effect_ledger
WHERE event_row = :event_row;

-- If absent:
--   Perform the durable compile writes.
--   Insert the compile-effect ledger record.

INSERT INTO compile_effect_ledger (
    event_row,
    payload_digest,
    committed_at_ns
)
VALUES (
    :event_row,
    :payload_digest,
    :now_ns
);

COMMIT;
```

The above is a transaction contract, not a claim that the existing `prepare_version` implementation already supports this integration.

The implementation must provide a single atomic transaction boundary around all durable compile effects represented by the ledger.

If an existing event identity is found:

- Matching payload digest means the durable effect already exists.
- Different payload digest is an integrity conflict and MUST fail closed.

The implementation MUST NOT insert a second effect for the same event.

### 6.5 Admission database behavior

The existing per-run temporary admission database remains temporary.

This proposal does not make it durable.

A retry may re-evaluate admission, consistent with the existing rationale for not retaining the temporary database across compile invocations.

However, the durable storage effect must remain protected by the compile-effect ledger.

If admission re-evaluation produces a result incompatible with an already committed effect, the compiler must not silently overwrite the existing effect. It must recognize the existing durable event identity and return the previously committed outcome or fail closed.

### 6.6 Acknowledgement contract

The acknowledgement operation is:

`ack_compile_intent(outbox_row, lease_token)`

Its conditions are:

- Current status is `leased`.
- Lease token matches.
- Durable compile effect exists.
- Compile-effect payload digest matches the accepted event.

Successful acknowledgement:

- Changes status to `delivered`.
- Clears lease owner.
- Clears lease token.
- Clears lease expiry.
- Records `delivered_at_ns`.
- Updates `updated_at_ns`.

All changes occur in one event-store SQLite transaction.

Acknowledgement is idempotent.

A repeated acknowledgement for an already delivered row is accepted as an idempotent success only when the request identifies the same event and the durable effect has been verified.

A stale token for a non-delivered row is rejected.

### 6.7 Delivery guarantee

The resulting guarantee is:

- At-least-once intent delivery.
- Exclusive active lease ownership.
- Durable compile-effect deduplication.
- Idempotent acknowledgement.
- Crash recovery through lease expiration.

This is not a claim of distributed exactly-once transaction processing across the event-store and storage databases.

The compile-effect ledger provides the durable idempotency boundary that makes repeated delivery safe.

## 7. ProcessingState Relationship

The existing enum is:

```rust
pub enum ProcessingState {
    Pending,
    Suppressed,
    Processing,
    Compiled,
    DeadLetter,
}
```

It is stored in:

`accepted_events.processing_state_json`

The current acceptance path writes `Pending`.

The observed implementation does not provide a write path that advances it to the other states.

### 7.1 Chosen policy: independent delivery state

`ProcessingState` and outbox `status` MUST remain separate.

There MUST NOT be dual writes that attempt to keep the two state machines synchronized.

The responsibilities are:

| Field | Responsibility |
|---|---|
| `accepted_events.processing_state_json` | Existing business processing state |
| `compile_outbox.status` | Durable delivery ownership and acknowledgement |
| `compile_effect_ledger` | Durable compile-effect idempotency |

The delivery state machine MUST NOT silently reinterpret `ProcessingState::Pending` as proof that an outbox intent is claimable.

Likewise, `ProcessingState::Compiled` must not be inferred merely from `status = 'delivered'`.

Any future reconciliation between business processing state and delivery state requires a separate explicit design and approval.

## 8. Event-Store API Boundary

The current `EventStore` trait contains:

- `accept`
- `status`
- `replay`

The following proposed operations initially belong to the SQLite implementation:

| Operation | Responsibility |
|---|---|
| `claim_next_compile_intent` | Exclusive claim and lease creation |
| `renew_compile_intent_lease` | Lease renewal |
| `ack_compile_intent` | Idempotent acknowledgement |
| `retry_compile_intent` | Retry scheduling |
| `recover_expired_compile_leases` | Expired lease recovery |
| `redrive_dead_letter_compile_intent` | Explicit operator redrive |

The existing `pending_compile_intents()` MUST remain a read-only snapshot API for compatibility.

It MUST NOT acquire hidden claim or acknowledgement behavior.

A future change to the `EventStore` trait requires a separate interface review. This proposal does not silently expand the trait.

## 9. Migration Plan

Migration MUST be staged.

Production code changes are outside this document's scope.

### Phase 0 — Baseline preservation

Record the baseline:

```bash
git rev-parse origin/main
```

Expected:

```text
818b700c93204d2b46ff1e95c2aea1269d21cfef
```

Inspect the current schema and existing tests:

```bash
git grep -n "compile_outbox" -- crates
git grep -n "pending_compile_intents" -- crates
git grep -n "compile_outbox_no_update" -- .
```

Acceptance:

- Existing three-write atomicity behavior is understood.
- Existing read-only snapshot behavior is preserved.
- No production implementation is changed in this phase.

### Phase 1 — Schema migration

Introduce the versioned migration.

Acceptance commands:

```bash
cargo test -p memory-event-store-sqlite
```

Additional required migration tests:

1. Fresh database initialization.
2. Existing database migration.
3. Repeated initialization.
4. Historical accepted-event backfill.
5. No duplicate outbox rows.
6. Existing outbox ordering preservation.
7. Immutable identity trigger enforcement.
8. Delivery-state constraint enforcement.

The migration must be tested against a database containing existing events and outbox intents.

Failure handling:

- Stop migration.
- Preserve the original database.
- Do not manually delete or rewrite historical outbox rows.
- Restore the pre-migration database backup if rollback is required.

### Phase 2 — Claim and lease operations

Implement the delivery API and exclusive claim behavior.

Acceptance:

- Two independent connections cannot simultaneously own the same active lease.
- An active lease cannot be stolen before expiration.
- An expired lease can be reclaimed.
- A stale token cannot renew or acknowledge.
- Event ordering remains deterministic.

Run:

```bash
cargo test -p memory-event-store-sqlite --test outbox_atomicity
```

Failure handling:

- Stop enabling the new consumer path.
- Preserve pending intents.
- Do not acknowledge unverified deliveries.

### Phase 3 — Compile-effect idempotency

Introduce the storage-side compile-effect ledger.

Acceptance:

- A new event produces one durable compile effect.
- Reprocessing the same event and digest does not duplicate the effect.
- Reprocessing the same event with a different digest fails closed.
- A process crash after storage commit but before acknowledgement does not duplicate the durable compile effect.
- Temporary admission state remains per-run.

This phase requires a dedicated crash-injection test around the storage-commit/acknowledgement boundary.

The phase MUST NOT be considered complete merely because an ACK test passes.

### Phase 4 — Consumer integration

Change the `brain-cli compile` path to use claim, renewal, and acknowledgement.

Acceptance:

- The compile command claims its intent.
- The compiler receives the verified claimed intent.
- Successful durable compilation is acknowledged.
- Failed compilation is retried.
- Crashed compilation is recoverable.
- Already committed compile effects are recognized before re-execution.

Run:

```bash
cargo test -p memory-event-store-sqlite --test outbox_atomicity
cargo test -p memory-compiler
cargo test -p brain-cli
```

### Phase 5 — Operational verification

Test the following scenarios:

| Scenario | Expected result |
|---|---|
| Two concurrent compile invocations | One active lease |
| Consumer exits before compilation | Lease eventually reclaimed |
| Consumer exits during compilation before storage commit | Retry can compile |
| Consumer exits after storage commit before ACK | Retry detects existing effect and ACKs |
| ACK submitted twice | Idempotent success |
| Stale ACK submitted after reclamation | Rejected |
| Ten unsuccessful attempts | Dead-letter |
| Explicit dead-letter redrive | Returns to pending |
| Payload digest mismatch | Fail closed |

Only after these tests pass and the Owner approves the resulting implementation may the document be reconsidered for a different lifecycle status.

## 10. Rollback Strategy

Rollback is divided into application rollback and schema rollback.

### 10.1 Application rollback

The consumer must be switched back to the previous read-only snapshot path before any new state-machine API is removed.

However, the previous consumer is not a safe replacement for already delivered intents unless duplicate compilation is independently prevented.

Therefore:

- Existing pending intents may remain available to the previous snapshot reader.
- Delivered intents must not be blindly replayed.
- New claim operations must stop before removing the claim API.
- The compile-effect ledger must remain available until replay safety is established.

### 10.2 Schema rollback

The preferred rollback is application rollback while retaining the additive schema.

This is safer than dropping delivery columns or deleting the compile-effect ledger.

A destructive schema rollback is prohibited while any of the following remain:

- Leased intents.
- Delivered intents.
- Dead-letter intents.
- Compile-effect ledger records required for deduplication.

If a complete rollback is explicitly authorized, it requires:

1. Stop all compile consumers.
2. Back up all three relevant databases.
3. Reconcile all leased intents.
4. Preserve the compile-effect ledger.
5. Confirm no delivered intent can be replayed through the old consumer.
6. Only then perform a separately reviewed schema downgrade.

The versioned migration must not automatically downgrade on database open.

## 11. Existing Test Changes

The existing test file is:

`crates/memory-event-store-sqlite/tests/outbox_atomicity.rs`

The following five test names define the current test surface.

### 11.1 Existing test 1

`outbox_enqueue_and_business_commit_are_atomic`

Keep this test.

Required assertions:

- Injected `BEFORE INSERT` failure aborts the transaction.
- `accepted_events`, `event_payloads`, and `compile_outbox` remain `(0, 0, 0)`.
- Successful acceptance produces all three records.
- Repeated idempotency-key acceptance does not produce a duplicate outbox row.

### 11.2 Existing test 2

`outbox_claiming_is_not_exclusive_without_claim_state`

Replace its current negative assertion with positive exclusivity assertions.

Required assertions:

- First consumer successfully claims an intent.
- Second consumer cannot claim the same active intent.
- First consumer can renew its matching lease.
- Second consumer cannot renew using the first consumer's token.
- A stale token cannot mutate the intent.
- The intent becomes reclaimable after expiration.

The test name should become:

`outbox_claiming_is_exclusive_and_expired_leases_are_reclaimable`

### 11.3 Existing test 3

`outbox_acknowledgement_idempotency_is_not_implemented`

Replace the current absence assertion with positive ACK assertions.

Required assertions:

- ACK without a durable compile effect fails.
- ACK with a valid lease token and durable effect succeeds.
- Repeated ACK for the same already delivered event succeeds idempotently.
- Repeated ACK does not create another delivery record or compile effect.
- ACK with a stale token cannot acknowledge a newly claimed intent.

The test name should become:

`outbox_acknowledgement_is_idempotent_and_requires_durable_compile_effect`

### 11.4 Existing test 4

`outbox_committed_intent_survives_process_crash`

Retain the durability assertion and extend it.

Required assertions:

- A committed intent survives process termination.
- A claim survives process termination as a durable leased state.
- An expired lease becomes reclaimable.
- A reclaimed intent retains its original `event_row` and `outbox_row`.
- A compile effect committed before process termination is recognized on retry.
- Recovery does not create duplicate compile effects.

The test name should become:

`outbox_committed_intent_survives_crash_and_recovers_without_duplicate_effect`

### 11.5 Existing test 5

`outbox_order_and_cursor_are_monotonic_across_retries`

Keep the existing physical ordering assertions.

Extend them to verify:

- Claiming does not modify `event_row`.
- Claiming does not modify `outbox_row`.
- Retry does not create another intent.
- Reclamation does not create another event.
- Delivery metadata does not become a logical cursor.
- Ordering remains `event_row ASC, outbox_row ASC`.

### 11.6 Additional required tests

The following tests are also required:

| Test | Purpose |
|---|---|
| `outbox_lease_renewal_rejects_expired_owner` | Reject renewal after expiry |
| `outbox_stale_owner_cannot_ack_reclaimed_intent` | Verify lease-token fencing |
| `outbox_retry_backoff_is_enforced` | Verify retry scheduling |
| `outbox_retry_limit_moves_intent_to_dead_letter` | Verify retry exhaustion |
| `outbox_dead_letter_redrive_requires_explicit_action` | Verify administrative redrive |
| `outbox_compile_effect_is_deduplicated_after_ack_crash` | Verify cross-database crash recovery |
| `outbox_payload_digest_mismatch_fails_closed` | Preserve integrity guarantees |
| `outbox_schema_migration_is_idempotent` | Verify repeated initialization |

## 12. Explicit Non-Goals and Preservation List

This proposal does not change the following existing architecture.

| Existing mechanism | Decision |
|---|---|
| R14 `WAL LSN` | Not modified |
| R14 `backend_epoch` | Not modified |
| `PreparedHidden` | Not modified |
| Dual `watermark` | Not modified |
| `Snapshot+Delta` | Not modified |

Additionally, this proposal does not:

- Introduce a second logical Fence/Cursor issuer.
- Introduce a Storage-local logical generation counter.
- Replace D-issued logical cursor values with SQLite row identifiers.
- Turn `created_at` into an ordering authority.
- Introduce a daemon or independent background worker.
- Make the temporary admission database durable.
- Change the existing payload digest verification policy.
- Remove the existing unique constraint on `compile_outbox.event_row`.
- Remove the existing `ON DELETE RESTRICT` relationship.
- Change the business semantics of `ProcessingState`.
- Claim distributed exactly-once transactions across independent SQLite databases.

## 13. Acceptance Criteria for Owner Review

The design is ready for implementation review only when the following conditions are satisfied:

| ID | Review condition |
|---|---|
| A1 | Owner accepts the four-state delivery model |
| A2 | Owner accepts a five-minute lease and 60-second renewal interval |
| A3 | Owner accepts the ten-attempt retry limit |
| A4 | Owner accepts Storage-local delivery bookkeeping |
| A5 | Owner accepts the durable compile-effect ledger |
| A6 | Owner accepts the independent ProcessingState policy |
| A7 | Owner accepts the removal of the obsolete blanket no-update trigger assumption |
| A8 | Owner accepts the staged migration and rollback procedure |
| A9 | Owner accepts at-least-once delivery with durable effect deduplication |

### 13.1 Critical implementation gate

The most important implementation gate is the atomicity of the compile-effect ledger relative to durable compiler writes.

If the ledger can commit independently from the compile effects, the design does not provide the required duplicate-effect protection.

If the compile effects can commit independently from the ledger, the design does not provide the required duplicate-effect protection.

This boundary MUST be demonstrated with a crash-injection test before the new consumer is considered safe.

### 13.2 Lifecycle

**Status: CANDIDATE**

This document describes a proposed design only.

No implementation completion, migration execution, test success, or Owner approval is asserted here.

The design requires explicit Owner approval before production implementation.
