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
      last_verification_note: "Document review of the frozen Phase 1 blockers at origin/main 46a1ffa1c3; no implementation, migration, test execution or Owner acceptance is claimed."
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
    canonical_scope: "Post-unfreeze implementation specifications for the three frozen Phase 1 blockers: fence sole issuer, outbox delivery semantics and FTS5 public port"
    canonical_scope_id: "consistency-recovery/phase1-unfreeze-implementation-specs"
    canonical_scope_keywords:
      - unfreeze-specification
      - fence-sole-issuer
      - outbox-delivery
      - fts5-port
      - milestone-slice
      - rollback
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Phase 1 Post-Unfreeze Implementation Specifications (Three Blockers)

**Status: CANDIDATE**

**Baseline:** this branch merge-base = `46a1ffa1c3` (draft-time measurement of `origin/main` was `97be964b33`). `origin/main` keeps advancing; acceptance must use the `origin/main` of that moment.

**Approval:** This document is a construction specification only. It is not an implementation, not Owner acceptance, and does not lift the freeze.

## 0. Document Position and Boundary

This document translates three Phase 1 blockers that are "approved in direction, not yet started" into "what happens on day one after unfreeze, in what order, and what the acceptance command is for each step":

| Item | Upstream design document | Branch tip | Current state |
|---|---|---|---|
| Item 1 Fence sole issuer | `10-storage-consistency/fence-authority-remediation-options.md`, `10-storage-consistency/fence-cursor-authority-matrix.md` | `5c06a4b527`, `2dbd29c12d` | Option C adopted; asymmetric signing scheduled late in Phase 1 |
| Item 2 Outbox delivery semantics | `10-storage-consistency/outbox-delivery-state-machine.md` | `bcf2e2ed2e` | 4 states / 7 transitions finalized, awaiting A1-A9 acceptance |
| Item 3 FTS5 public port | `10-storage-consistency/fts5-port-gap-and-design.md` | `0dd86f4262` | 19-row gap located; external-content shape does not meet admission |

**This document contains no pasteable Rust implementation**: only symbol names, contracts, steps, criteria and acceptance commands. The reason is the freeze order and the Owner ruling: design documents state "target shape / gap / criteria / symbols and semantics to add or change" only.

**Gate commands:**

```powershell
$env:BASE_SHA = "46a1ffa1c3"
$env:HEAD_SHA = (git rev-parse HEAD).Trim()
$env:PR_BODY = "BILINGUAL-MANIFEST: COMPLETE"
python -X utf8 scripts/check_bilingual_docs.py
python -X utf8 scripts/check_document_management.py --require-changed origin/main
```

The fixed `BASE_SHA` above applies only to local acceptance on this document's baseline; a real PR must use that PR's merge-base and full PR body.

---

## §A Construction Order After Unfreeze

### A.1 Overall Ruling

Recommended order: **Fence, then Outbox, then FTS5**.

The three items must not be unfrozen fully and simultaneously. The order is "establish the authority boundary first, then the delivery-acknowledgement boundary, then the retrieval derived-projection boundary".

| Order | Item | Implementation role | Why the predecessor is required |
|---|---|---|---|
| P1 | Fence sole issuer | Establishes the boundary between D authority issuance, Storage verification and local physical bookkeeping | Fixes the authority semantics of Forget, Fence and Cursor so that Outbox and FTS5 cannot mistake local sequences for D authority progress |
| P2 | Outbox delivery semantics | Establishes durable claim, lease, acknowledgement and compile-effect deduplication | Gives compile consumption a recoverable delivery ledger and states that Storage cannot advance the logical Fence-Cursor |
| P3 | FTS5 public port and external-content | Establishes an independent retrieval port and fixes index physical shape and the Forget deletion path | With the Fence authority boundary fixed, the derived retrieval index can correctly consume authority visibility changes |

This ordering is the **merge order of authority contracts and production paths**; it does not require every design and test preparation step to be serial.

### A.2 Dependencies

| Dependency | Fence | Outbox | FTS5 |
|---|---|---|---|
| D sole-issuer boundary | Established by this item | Must comply; must not self-issue or advance D cursors | Must consume authority Fence; local watermark must not substitute |
| Separation of Storage local physical sequence from logical sequence | Established by this item | Delivery bookkeeping must not become a logical sequence | Index watermark must not become a logical sequence |
| Durable compile-effect ledger | No direct dependency | Established by this item | No direct dependency |
| Forget physical deletion proof | Defines the authority source | Not responsible for FTS deletion | Established by this item |
| `MemorySearchPort` | No direct dependency | No direct dependency | Established by this item |
| `EventStore` delivery API | No dependency | Established by this item | No dependency |
| Asymmetric signing | Late Phase 1 | Must not implement a second issuance mechanism | Must not treat a string issuer check as signature verification |

Two concepts must be kept distinct:

1. Fence authority answers "who may produce logical Fence/Cursor, and how other components verify it".
2. Outbox delivery acknowledgement answers "whether the compile effect is durable, and whether a delivery record may be acknowledged".

The two must not be merged into one sequence or one state field. Outbox `delivered` does not mean the D Fence advanced; an FTS5 watermark that has caught up does not mean the D authority commit completed.

### A.3 Parallelism

**Partial parallelism is allowed; unbounded full parallelism is not.**

| Work pair | Parallel allowed | Parallel boundary |
|---|---|---|
| Fence + Outbox | Not recommended in full | Both touch event-store, compiler authority boundaries and recovery semantics |
| Fence + FTS5 | Preparation in parallel; production Forget integration must wait for the Fence contract | Fence owns authority fields; FTS5 owns the independent port, external-content schema and index-specific tests |
| Outbox + FTS5 | Partial parallelism allowed | Outbox owns event-store delivery bookkeeping and the effect ledger; FTS5 owns the memory-storage port and index shape; CLI consumer integration merges serially |

The two work streams recommended for actual parallelism are **the Outbox storage/ledger stream** and **the FTS5 port/schema stream**, but the Fence authority boundary ruling must be completed first and file ownership of both streams must be fixed.

### A.4 Parallel Conflict Inventory

| Contended resource | Outbox may touch | FTS5 may touch | Control |
|---|---|---|---|
| `crates/brain-cli/src/main.rs` | Compile consumer claim, renewal, ack integration | Search command and public port call integration | Two branches must not modify it concurrently; Outbox consumer and FTS5 CLI integration are separate commits |
| `crates/brain-cli/tests/` | Compile chain, delivery recovery tests | Retrieval call and visibility tests | Test files are assigned by function; no shared edits to one test |
| `crates/memory-storage-sqlite/src/fts5.rs` | No direct target | Schema, projection, rebuild, deletion path | FTS5 exclusive |
| `crates/memory-event-store-sqlite/src/` | Outbox schema, lease, ack, migration | No direct target | Outbox exclusive |
| `crates/memory-compiler/src/` | Compile effect commit and ledger | Retrieval calls must not add a compiler dependency | Outbox exclusive; FTS5 does not cross in |
| `crates/memory-storage/src/lib.rs` | Not modified | New public port and public types | FTS5 exclusive |
| `crates/memory-storage-sqlite/tests/` | No direct target | Forget erasure test basis changes | FTS5 exclusive |
| `crates/memory-event-store-sqlite/tests/` | Outbox tests | No direct target | Outbox exclusive |
| Global Cargo build directory | Concurrent builds | Concurrent builds | Transient failures of a shared build cache do not count as code failure |
| Bilingual and document-management gates | Document status changes | Document status changes | Each PR satisfies the gates independently; no PASS borrowing across PRs |

Three mandatory merge rules during parallelism:

- `brain-cli/src/main.rs` must not be held with unmerged changes by two branches.
- Outbox must not use `ProcessingState` in place of its own delivery ledger, and FTS5 must not use a local watermark in place of the D authority cursor.
- Each branch must present evidence with its own base SHA, HEAD SHA and full gate output; another branch's test PASS is not this branch's PASS.

### A.5 Unfreeze and Merge Gates

| State | Meaning | Allowed actions |
|---|---|---|
| FROZEN | Freeze order in force | Documents and read-only scripts not wired to CI |
| OWNER_AUTHORIZED | Owner granted written authorization for named paths and scope | Unfreeze within the authorized scope |
| IMPLEMENTING | Under construction | Modify authorized files only |
| EVIDENCE_READY | Tests and gate evidence complete | Submit PR |
| ACCEPTED | Owner accepted and merged | Proceed to the next stage |

An unfreeze authorization must contain eight items: the item and stage; the crates, directories and test files that may change; whether new integration test targets are allowed; whether database schema migration is allowed; whether public traits may change; the allowed branch and base SHA; the acceptance commands and the evidence that must be retained; the rollback owner and data-retention requirements.

An unfreeze never covers all of `crates/**/src` or `crates/**/tests` by default.

---

## §B Construction Cards

### B.1 Item 1: Fence Sole Issuer

#### B.1.1 Preconditions

| Precondition | What must be completed | Acceptance evidence |
|---|---|---|
| FENCE-OWNER-BOUNDARY | Owner confirms in writing whether a local physical sequence may auto-increment, whether `protocol_sequence` is D authority, and whether local-only values may enter cross-service authority protocols | Explicit authority-boundary ruling record |
| FENCE-FIELD-PROPAGATION | Full-repo propagation audit of the seven fields | Field propagation matrix covering Rust types/parameters, SQLite schema, BMCP wire, publication receipt, restore gate, cross-process and recovery replay |
| FENCE-LEGACY-COMPAT | Compatibility and rollback plan for unsigned historical data approved | legacy/local/unverified classification rules |
| FENCE-ROLLBACK | Retention policy confirmed for local records, D-issued records and historical recovery evidence | Data migration and rollback matrix |
| FENCE-2129-RECONCILIATION | Register the missing remote branch of PR `#2129` as outstanding historical work | PR history, reachable commits and a per-site mapping to the five violation sites |
| FENCE-Q1 | Asymmetric signing contract and trust-root boundary approved | Explicit ruling that D holds the private key and Storage/Compiler hold verification keys |

On PR `#2129`: it must be treated neither as merged nor as certainly unimplemented. The remote branch `fix/fence-close-local-issuance` does not exist, so the branch name alone cannot provide reviewable merge evidence. Before implementation, a per-site mapping between the five violation sites and the historical work must be built:

| Violation site | Check |
|---|---|
| `forget_memory` | Has logical sequence issuance been removed |
| `forget_version` | Has logical sequence issuance been removed |
| `record_forget` | Has it been declared local-only |
| `install_fence` | Has it been declared local-only/deprecated |
| `final_publication_gate` | Has self-generation of a D-authority `protocol_sequence` been prohibited |

Any site whose resolution cannot be proven from current main history is treated as in scope for this work; an identical historical PR title is not grounds to skip it.

#### B.1.2 Symbols and Semantics to Add or Change

**New symbols**

| Symbol | One-line contract |
|---|---|
| `LocalFenceRowId` | Storage local physical record identifier; carries no D logical authority meaning |
| `DLogicalFenceGeneration` | Logical Fence generation issued by D and verified through a trusted credential |
| `DLogicalCommitCursor` | Logical commit cursor issued by D and verified through a trusted credential |
| `FenceIssuer` | Defines the D authority issuance request and credential generation boundary |
| `IssuerTrustRegistry` | Manages trusted issuers and their public-key trust relations |
| `TrustedIssuer` | A registered, verifiable issuer identity |
| `TrustedKey` | A key usable for verification by a trusted issuer |
| `CredentialType` | Distinguishes the credential types that may be verified |
| `FenceCredential` | Carries issuer identity, key identifier, credential type and signature |
| `FenceVerificationResult` | States verified success, verified failure, or an unverified historical record |
| `LegacyFenceRecord` | Marks unsigned historical records and forbids automatic upgrade to D-issued records |
| `FenceOperationId` | Provides a unified idempotency identifier for D issuance requests |

**Signed payload fields**

| Field | Contract |
|---|---|
| `issuer_id` | Identifies the issuer |
| `key_id` | Identifies the key used to sign |
| `namespace_key` | Binds the credential to its namespace |
| `target_kind` | Binds the target kind |
| `target_id` | Binds the specific target |
| `d_fence_generation` | Binds the D logical Fence generation |
| `d_commit_cursor` | Binds the D logical commit cursor |
| `i_permission_epoch` | Binds the I permission epoch |
| `reason_digest` | Binds the operation reason digest |
| `operation_id` | Binds the idempotent operation identifier |
| `issued_at` / `expires_at` | Bind issuance time and validity; the validity policy must be approved separately |

**Existing symbols whose semantics change**

| Symbol | Semantic change |
|---|---|
| `forget_memory` | No longer uses a local auto-increment value to carry D logical Fence issuance |
| `forget_version` | No longer uses a local auto-increment value to carry D logical Fence issuance |
| `record_forget` | Restricted to a local-only physical bookkeeping entry point |
| `install_fence` | Restricted to local-only/deprecated; not a production D issuance entry point |
| `final_publication_gate` | Accepts only D-authority-verified logical fields; must not allocate an authority `protocol_sequence` itself |
| `apply_projection` | Verifies the D authority credential before writing; must not compare the issuer string only |
| `apply_target_projection` | Verifies the D authority credential before writing; must not accept unverified caller-provided authority fields |
| `forget_fence_generation_high_water` | Its source and authority type must be explicit; a local high-water mark must not impersonate the D high-water mark |
| `TrustedIssuer` | Raised from identity-string matching to a trusted issuer and trusted-key verification boundary |
| `IssuerTrustRegistry::register_issuer` | Defines key registration, rotation and old-key verification rules |
| `payload_binding.rs` issuer context binding | Context consistency check only; does not replace cryptographic signature verification |

#### B.1.3 Acceptance Commands

Commands run from the repository root. Test names that involve signing must be fixed at implementation time to the real names of the corresponding test targets; a test that only compares issuer strings is not an acceptable substitute.

**Authority boundary and type checks**

```bash
cargo test -p memory-authorization
cargo test -p memory-storage-sqlite
cargo test -p memory-event-store-sqlite
cargo test -p memory-compiler
cargo test -p memory-store
cargo test -p brain-cli
```

**Key symbol checks**

```bash
rg -n "LocalFenceRowId|DLogicalFenceGeneration|DLogicalCommitCursor" crates/
rg -n "FenceIssuer|FenceCredential|IssuerTrustRegistry|TrustedIssuer|TrustedKey" crates/
rg -n "forget_memory|forget_version|record_forget|install_fence|final_publication_gate" crates/
rg -n "authoritative_fence|fence_generation|protocol_sequence|commit_cursor" crates/
```

**Signing and historical-compatibility tests**

```bash
cargo test -p memory-authorization issuer_trust
cargo test -p memory-storage-sqlite authoritative_fence
cargo test -p memory-event-store-sqlite authoritative_fence
cargo test -p memory-compiler authoritative_fence
```

**Static quality checks**

```bash
cargo clippy -p memory-authorization --all-targets -- -D warnings
cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings
cargo clippy -p memory-event-store-sqlite --all-targets -- -D warnings
cargo clippy -p memory-compiler --all-targets -- -D warnings
cargo clippy -p memory-store --all-targets -- -D warnings
cargo clippy -p brain-cli --all-targets -- -D warnings
```

**Document gates**

```powershell
$env:BASE_SHA = "46a1ffa1c3"
$env:HEAD_SHA = (git rev-parse HEAD).Trim()
$env:PR_BODY = "BILINGUAL-MANIFEST: COMPLETE"
python -X utf8 scripts/check_bilingual_docs.py
python -X utf8 scripts/check_document_management.py --require-changed origin/main
```

**Pre-merge specific criteria**

- All five violation sites have before/after semantic evidence.
- The three UNVERIFIABLE entry points no longer pass verification on the `"D"` string alone.
- Unsigned historical records are never mistaken for signed records.
- `final_publication_gate` no longer self-produces a sequence interpretable as D authority.
- Restore, forget and publication paths each have positive and negative verification.

#### B.1.4 Maximum Diff Per Step

| Change type | Maximum diff lines | Rationale |
|---|---:|---|
| Authority boundary and type adjustment | 200 | Cross-crate type propagation; keeps one review scope bounded |
| Issuance/verification entry points | 200 | Signature verification must be reviewable on inputs, payload binding and failure paths alone |
| Historical compatibility and migration | 200 | Keeps data compatibility out of the same diff as business semantics |
| New or modified test files | 300 | Allows complete negative scenarios but requires splitting by trust boundary |
| Documents and audit matrices | 250 | Keeps field-propagation evidence independently checkable |

All values are **hard ceilings**, not expected diffs. New test files and `src` changes are counted separately and cannot offset each other. Exceeding a ceiling requires splitting the PR or the commit; the split criterion is whether a reviewer can independently judge one authority boundary, not file count.

#### B.1.5 Rollback

| State | Action | Must be retained |
|---|---|---|
| Not merged | Close or withdraw the work branch; keep the audit matrix, the `#2129` mapping table and test evidence | Historical commit references, original evidence for the five violation sites, Owner ruling |
| Merged, unreleased | Prefer an application rollback; do not delete already-written authority or historical Fence records; when restoring the old path, state its temporary compatibility identity explicitly | Unsigned historical rows, signed credentials, public-key versions, key rotation records, operation IDs |
| Released | Do not auto-downgrade the database schema; prefer compatibility verification and forward fixes; repair misclassification through a controlled migration when necessary | All historical Fence records, signed payloads, old public keys, recovery evidence, legacy markers and original sequences |

**Prohibitions**

- Do not bulk-convert historical local sequences into D-issued sequences.
- Do not delete historical Forget records because verification failed.
- Do not revoke an old public key that is still needed to verify historical records immediately after rotation.
- Do not interpret a signature failure as proof that the target Memory was never forgotten.

---

### B.2 Item 2: Outbox Delivery Semantics

#### B.2.1 Preconditions

| Precondition | What must be completed | Acceptance evidence |
|---|---|---|
| OUTBOX-OWNER-A1-A9 | Owner approves in writing the four-state model, lease, retry ceiling, ledger, rollback and at-least-once delivery policy | A1-A9 acceptance record |
| OUTBOX-FENCE-BOUNDARY | Outbox records Storage local delivery state only | Explicit prohibition on advancing D Fence/Cursor |
| OUTBOX-LEDGER-BOUNDARY | The compile-effect ledger is confirmed to live in the authoritative `--store` database | Data ownership and transaction-boundary statement |
| OUTBOX-CONSUMER-BOUNDARY | `brain-cli compile` confirmed as the production consumer and `pending_compile_intents()` keeps read-only snapshot semantics | Call-graph audit |
| OUTBOX-MIGRATION-PLAN | Explicit schema-version migration and non-destructive rollback confirmed | Migration state table |
| OUTBOX-HOLD-RELEASE | `test/m20-outbox-atomicity` receives a separate written unfreeze authorization | Explicit authorization to add `outbox_atomicity.rs` |

Specific requirement: the in-flight branch's 446 lines and 5 passing tests are not evidence that the new state machine is accepted; they remain inside the frozen `crates/**/tests` scope.

#### B.2.2 Symbols and Semantics to Add or Change

**New symbols**

| Symbol | One-line contract |
|---|---|
| `CompileOutboxStatus` | Represents the four delivery states `pending`, `leased`, `delivered`, `dead_letter` |
| `CompileIntentLease` | Represents the unpredictable lease credential obtained by a successful claim |
| `CompileIntentClaim` | Returns the claimed intent together with its lease credential |
| `CompileEffectLedger` | Records committed compile effects and their payload digests |
| `CompileEffectDigest` | Identifies the durable compile-effect content of one event |
| `OutboxSchemaVersion` | Identifies the applied Outbox schema migration version |
| `OutboxRetryPolicy` | Defines retry intervals, the attempt ceiling and terminal-failure handling |
| `CompileIntentDeliveryError` | Classifies claim, lease, acknowledgement, redrive and transition failures |

**New APIs**

| API | One-line contract |
|---|---|
| `claim_next_compile_intent` | Claims the earliest eligible intent in an atomic transaction and returns a new lease token |
| `renew_compile_intent_lease` | Renews only a non-expired lease whose owner and token match exactly |
| `ack_compile_intent` | Acknowledges delivery only when the compile effect is durable and the digest matches |
| `retry_compile_intent` | Lets only a valid lease holder return a retryable failure to pending |
| `recover_expired_compile_leases` | Safely returns expired leases to a claimable state |
| `redrive_dead_letter_compile_intent` | Moves a dead-letter intent back to pending only through an explicit operator action |

**Existing symbols whose semantics change**

| Symbol | Semantic change |
|---|---|
| `accept_with_payload` | Keeps accepted event, payload and compile intent atomically enqueued; does not change event order |
| `pending_compile_intents` | Keeps read-only snapshot semantics; does not claim, exclude or advance state |
| `EventStore` | Extension requires a separate interface review; the first implementation does not force every backend to provide SQLite-specific capability |
| `SqliteEventStore::now()` | Becomes the only Outbox logical time source; no second logical clock |
| `initialize` | Applies only not-yet-applied version migrations; no unconditional `ALTER TABLE` on every initialization |
| `upsert`/backfill path | Keeps idempotent `INSERT OR IGNORE` backfill semantics; does not recreate `event_row`, reorder or reset delivery history |
| `brain-cli compile` | Moves from a read-only pending snapshot consumer to claiming, renewing, persisting effects and acknowledging through the delivery API |
| `ProcessingState` | Remains an independent compile processing state; no double-write with Outbox status |

**Database object contracts**

| Object | Contract |
|---|---|
| `outbox_schema_metadata` | Persists the applied schema version |
| `compile_outbox` | Continues to hold intent identity and local delivery state |
| `compile_outbox_pending_idx` | Supports claim queries by state, retry time and physical order |
| `compile_outbox_lease_expiry_idx` | Supports expired-lease lookup |
| `compile_effect_ledger` | Stores the payload digest and effect commit time keyed by `event_row` |
| Immutable-field protection | Protects only `outbox_row`, `event_row`, `intent_kind`, `created_at`; does not block legal transitions |

**Transaction boundaries that must hold**

| Operation | Transaction requirement |
|---|---|
| Enqueue | Accepted event, payload and intent commit atomically |
| Claim | Inside `BEGIN IMMEDIATE`: select, generate token, update lease, verify exactly one row was updated |
| Renew | owner/token/row match and not expired; state and lease fields update atomically |
| Retry | After token match, update state and the next attempt time |
| Compile effect | Effect writes and ledger insert in the same SQLite transaction in the authoritative `--store` |
| Ack | After the effect is committed, acknowledged independently by the event store; not part of the Storage effect transaction |
| Dead-letter redrive | Explicit operator action; atomically clears old lease fields and restores pending |

#### B.2.3 Acceptance Commands

**Test target that must be added**

`crates/memory-event-store-sqlite/tests/outbox_atomicity.rs`

**Test transformation map**

| Old test | New test |
|---|---|
| `outbox_enqueue_and_business_commit_are_atomic` | Retained |
| `outbox_claiming_is_not_exclusive_without_claim_state` | `outbox_claiming_is_exclusive_and_expired_leases_are_reclaimable` |
| `outbox_acknowledgement_idempotency_is_not_implemented` | `outbox_acknowledgement_is_idempotent_and_requires_durable_compile_effect` |
| `outbox_committed_intent_survives_process_crash` | Extended to crash recovery without duplicate effects |
| `outbox_order_and_cursor_are_monotonic_across_retries` | Retained and extended |

**Eight new specific tests**

| Test name | Acceptance target |
|---|---|
| `outbox_lease_renewal_rejects_expired_owner` | An expired owner cannot renew |
| `outbox_stale_owner_cannot_ack_reclaimed_intent` | After reclaim, the old token cannot acknowledge |
| `outbox_retry_backoff_is_enforced` | No claim before the retry time |
| `outbox_retry_limit_moves_intent_to_dead_letter` | Reaching the ceiling moves the intent to dead_letter |
| `outbox_dead_letter_redrive_requires_explicit_action` | No redrive without an operator action |
| `outbox_compile_effect_is_deduplicated_after_ack_crash` | A committed effect plus a crashed ack never produces a duplicate effect |
| `outbox_payload_digest_mismatch_fails_closed` | A digest mismatch refuses acknowledgement |
| `outbox_schema_migration_is_idempotent` | Repeated initialization does not repeat migration |

**Test commands**

```bash
cargo test -p memory-event-store-sqlite
cargo test -p memory-event-store-sqlite --test outbox_atomicity
cargo test -p memory-event-store-sqlite outbox_
cargo test -p memory-compiler
cargo test -p brain-cli
cargo test -p memory-storage
```

**Clippy**

```bash
cargo clippy -p memory-event-store-sqlite --all-targets -- -D warnings
cargo clippy -p memory-compiler --all-targets -- -D warnings
cargo clippy -p brain-cli --all-targets -- -D warnings
```

**Migration and stale-constraint checks**

```bash
rg -n "outbox_schema_metadata|compile_outbox_pending_idx|compile_outbox_lease_expiry_idx" crates/
rg -n "compile_effect_ledger|payload_digest|committed_at_ns" crates/
rg -n "compile_outbox_no_update" crates/
rg -n "pending_compile_intents|claim_next_compile_intent|renew_compile_intent_lease|ack_compile_intent" crates/
```

The last check must confirm that neither the production schema nor the test fixtures still rely on the table-wide no-UPDATE assumption.

**Document gates**

```powershell
$env:BASE_SHA = "46a1ffa1c3"
$env:HEAD_SHA = (git rev-parse HEAD).Trim()
$env:PR_BODY = "BILINGUAL-MANIFEST: COMPLETE"
python -X utf8 scripts/check_bilingual_docs.py
python -X utf8 scripts/check_document_management.py --require-changed origin/main
```

**Key acceptance criteria**

- All 13 scenarios in `outbox_atomicity.rs` have reviewable results (5 transformed, 8 new).
- Claim order is always `event_row ASC, outbox_row ASC`.
- One valid lease is never held by two consumers.
- An old token cannot change state after a reclaim.
- Compile effects and the ledger never diverge across transactions.
- Ack is never based on the consumer's own success report alone.
- Repeated ack is idempotently successful; an expired token is refused.
- `pending_compile_intents()` keeps its existing read-only semantics.

#### B.2.4 Maximum Diff Per Step

| Change type | Maximum diff lines | Rationale |
|---|---:|---|
| Schema migration and constraints | 200 | Migration, version record, indexes and state constraints need separate review |
| Claim/lease/retry API | 200 | Every transition involves the token fence and atomicity |
| Effect ledger and ack | 200 | The effect transaction and the delivery transaction boundary must be reviewed independently |
| CLI consumer integration | 200 | Allows independent checking of effect-then-ack ordering |
| `outbox_atomicity.rs` | 400 | Covers full fault injection and concurrency; the single file needs extra review time |

Test files and production `src` changes are counted separately. A new test file must not move production logic into fixtures to dodge the production diff ceiling. All values are hard ceilings, not estimates; exceeding one requires splitting by migration, transition, effect commit and consumer integration.

#### B.2.5 Rollback

| State | Action | Must be retained |
|---|---|---|
| Not merged | Withdraw the work branch; keep the HOLD branch and its 446-line, 5-passing original evidence without merging it by mistake | Original `outbox_atomicity.rs`, Owner A1-A9 ruling, test results |
| Merged, unreleased | Prefer an application rollback; if new code already wrote delivery state, no destructive schema rollback | schema version, all lease states, attempt_count, retry times, dead_letter, ledger |
| Released | No auto-downgrade on database open; old consumers may temporarily stop claiming but must not discard committed effects or the ledger | All event/outbox identity fields, acknowledged records, compile-effect ledger, payload digests, migration version |

Specific limits:

1. With `leased`, `delivered` or `dead_letter` records present, destructive deletion of the new schema is prohibited.
2. A ledger still needed for deduplication must not be deleted.
3. A record whose effect is committed but not yet acknowledged must remain recoverable for acknowledgement.
4. Rollback must not be implemented by resetting all states to `pending`.
5. `ProcessingState` must not be written back as `delivered`.

---

### B.3 Item 3: FTS5 Public Port and external-content

#### B.3.1 Preconditions

| Precondition | What must be completed | Acceptance evidence |
|---|---|---|
| FTS-PORT-ACCEPTANCE | Owner approves an independent `MemorySearchPort` and does not expand `MemoryStorage`'s mandatory capability | Public interface review record |
| FTS-EXTERNAL-CONTENT | Canonical content table, stable rowid and external-content binding approved | Schema design and content-truth matrix |
| FTS-FORGET-BOUNDARY | Forget authority input and index-deletion semantics defined | Mapping to Fence authority records |
| FTS-WATERMARK-BOUNDARY | Index watermark defined as local derived-projection progress | Prohibition on treating a SQLite auto-increment sequence as a D cursor |
| FTS-ERASURE-TEST-PLAN | Assertion basis of the existing 27 unit tests and two specific integration tests re-confirmed | Test migration matrix |
| FTS-CLI-CONSUMER | CLI confirmed as the only known consumer; other crates must not assume the new port is consumed | Consumer call-graph audit |

external-content is the admission hard condition of this item, not an optimization. If duplicate content storage cannot be eliminated during implementation, the index must be explicitly downgraded to a non-authoritative derived copy, and the external-content ruling must not be claimed as satisfied.

#### B.3.2 Symbols and Semantics to Add or Change

**New symbols**

| Symbol | One-line contract |
|---|---|
| `MemorySearchPort` | Independent public retrieval port; does not require every `MemoryStorage` backend to provide SQLite FTS5 capability |
| `SearchIndexWatermark` | Per-partition generation, canonical cursor, lifecycle cursor and schema version |
| `SearchConsistencyMode` | Strict or NonStrict retrieval consistency requirement |
| `SearchCompleteness` | Complete or Partial result completeness |
| `MemorySearchRequest` | Describes query, scope, consistency and limit |
| `MemorySearchHit` | A retrieval hit and its canonical content association |
| `MemorySearchResponse` | Returns hits, completeness and the corresponding watermark |
| `SearchProjectionChange` | An incremental change to apply to the derived retrieval projection |
| `SearchRebuildRequest` | Rebuild scope and consistency requirement |
| `SearchIndexStatus` | Distinguishes missing, lagging, schema-incompatible and serviceable states |

**New methods**

| Method | One-line contract |
|---|---|
| `initialize_search_index` | Idempotently initializes the retrieval schema; does not modify authority data and does not declare the watermark caught up |
| `apply_search_projection` | Applies changes and advances the watermark inside one Immediate transaction; rolls back entirely on failure |
| `rebuild_search_index` | Rebuilds from a consistent snapshot and publishes safely; exposes no partial index and never overwrites a newer watermark |
| `read_search_watermark` | Reads the projection position for a partition; returns None when absent |
| `advance_search_watermark` | Rejects generation, canonical-cursor and lifecycle-cursor regression and unverified schema changes |
| `search_memories` | Applies Scope filtering before SQL LIMIT and performs both Memory and Version Fence checks |
| `delete_search_projection` | Deletes one retrieval projection on the authority Forget event; idempotent and never re-exposes content |
| `search_index_status` | Explicitly distinguishes missing, lagging, schema-incompatible and serviceable index states |

**Existing symbols whose semantics change**

| Symbol | Semantic change |
|---|---|
| `init_fts5_schema` | Becomes the initialization entry point conforming to the external-content schema contract |
| `upsert_fts5_entry` | No longer implies UPSERT by name; the new projection entry point owns INSERT/UPDATE/DELETE consistency |
| `rebuild_fts5_index` | Raised from whole-table DELETE plus scan to a rebuild with consistent snapshot and atomic watermark publication |
| `fts5_watermark` | Local index application progress only; not a D authority cursor |
| `advance_fts5_watermark` | Advanced only by verified projection transactions; never independently fabricated |
| FTS5 search SQL | Must read truth from canonical content; no reliance on claims JSON in FTS-owned content |
| Forget deletion path | Adds a single-row index deletion proof; hiding by retrieval predicate is insufficient |
| `SqliteMemoryStorage` | Remains the SQLite concrete implementation; public retrieval is exposed through `MemorySearchPort` |

**Error mapping contract (no new `StorageError` variants in phase one)**

| Semantics | Error mapping |
|---|---|
| Not visible | `NotFoundOrNotVisible` |
| generation regression | `StaleVersion` |
| schema incompatible | `InvalidSchema` |
| Scope mismatch | `ScopeMismatch` |
| Insufficient permission | `PermissionDenied` |
| Operation after Forget | `Forgotten` |
| Transaction unavailable | `TransactionUnavailable` |
| watermark conflict | `PublicationStateConflict` or `StaleVersion`, chosen by actual semantics |
| Replay conflict | `IdempotencyConflict` |
| NonStrict partial result | `Partial`, not an error |

**external-content physical contract**

| Item | State that must be reached |
|---|---|
| FTS5 content source | Bound to the canonical content table |
| rowid | Bound to a stable canonical rowid |
| Content truth | claims JSON is not duplicated into FTS-owned content storage |
| canonical INSERT | FTS maintained in sync |
| canonical UPDATE | FTS maintained in sync |
| canonical DELETE | Corresponding FTS content deleted |
| Forget | Old tokens unsearchable after single-row index deletion |
| Rebuild | Forgotten content is never restored |
| Scope | Filtered before SQL LIMIT |
| Fence | Both Memory and Version layers checked |
| NonStrict | Explicitly marked Partial |
| Strict | Fails closed when the watermark is missing, stale or schema-incompatible |

#### B.3.3 Acceptance Commands

**Public port checks**

```bash
rg -n "pub trait (MemoryStorage|MemorySearchPort)" crates/memory-storage/src
rg -n "SearchIndexWatermark|SearchConsistencyMode|SearchCompleteness|MemorySearchRequest|MemorySearchHit|MemorySearchResponse" crates/
rg -n "SearchProjectionChange|SearchRebuildRequest|SearchIndexStatus" crates/
```

**external-content schema checks**

```bash
rg -n -A12 "CREATE VIRTUAL TABLE.*memories_fts" crates/memory-storage-sqlite/src/fts5.rs
rg -n "content=|content_rowid=" crates/memory-storage-sqlite/src/
```

**Legacy path and Forget checks**

```bash
rg -n "upsert_fts5_entry|rebuild_fts5_index|fts5_watermark|advance_fts5_watermark" crates/
rg -n "documents_fts|memories_fts|'delete'|DELETE FROM memories_fts|forget_memory|forget_version|VACUUM" crates/memory-storage-sqlite/src/fts5.rs
```

**Test targets that must be covered**

- `crates/memory-storage-sqlite/tests/fts5_erasure_consistency.rs`
- `crates/memory-storage-sqlite/tests/sc_fts5_erasure.rs`

The 27 existing `fts5.rs` internal unit tests must be migrated one by one or given redefined assertions; deleting tests to avoid failures is not allowed.

**Test commands**

```bash
cargo test -p memory-storage
cargo test -p memory-storage-sqlite
cargo test -p memory-storage-sqlite fts5
cargo test -p memory-storage-sqlite --test fts5_erasure_consistency
cargo test -p memory-storage-sqlite --test sc_fts5_erasure
cargo test -p brain-cli
```

**Clippy**

```bash
cargo clippy -p memory-storage --all-targets -- -D warnings
cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings
cargo clippy -p brain-cli --all-targets -- -D warnings
```

**Forget acceptance sequence (14 steps, not splittable)**

| Step | Operation | Result that must be observed |
|---:|---|---|
| 1 | Write a Memory | Canonical content exists |
| 2 | Search for that Memory | The original content is hit |
| 3 | Execute Forget | A valid authority Forget result is obtained |
| 4 | Search again | The old Memory is not visible |
| 5 | FTS5 MATCH the original content | The old content is not matched |
| 6 | Search an unrelated Memory | The unrelated Memory is still hit |
| 7 | Repeat Forget | Idempotently successful |
| 8 | Inject a fault before commit | The transaction rolls back |
| 9 | Check post-rollback consistency | Canonical and FTS states agree |
| 10 | Inject a crash after commit | No window in which content becomes visible again |
| 11 | Search after restart | The old content is still unsearchable |
| 12 | Index integrity check | No structural inconsistency |
| 13 | Perform a full rebuild | Rebuild completes with a legal watermark |
| 14 | Search after rebuild | The old content is still unsearchable |

**SC/TAB promotion checks**

```bash
rg -n "SC-04|SC-05|SC-06|SC-07|SC-08|SC-09|SC-10|SC-11|SC-12|SC-13|SC-14|SC-15|SC-16|SC-17|SC-18" .
rg -n "TAB-G1|TAB-G2|TAB-G3|TAB-G4|TAB-G5|FORGET_ERASURE_PASS" .
```

Promotion requires all three: SC-04..18 all PASS, TAB-G1..G5 all PASS, FORGET_ERASURE_PASS. SC-04/05/06/09/10/12/13/15/17/18 must supply whole-backend evidence again; SC-08/11/14/16 specific evidence must not silently change backend records; SC-07's historical CLOSED is not inherited; the existing TAB-G1..G5 PASS/CLOSED does not mean the new port is accepted.

**Document gates**

```powershell
$env:BASE_SHA = "46a1ffa1c3"
$env:HEAD_SHA = (git rev-parse HEAD).Trim()
$env:PR_BODY = "BILINGUAL-MANIFEST: COMPLETE"
python -X utf8 scripts/check_bilingual_docs.py
python -X utf8 scripts/check_document_management.py --require-changed origin/main
```

#### B.3.4 Maximum Diff Per Step

| Change type | Maximum diff lines | Rationale |
|---|---:|---|
| `memory-storage` public port and types | 200 | A public interface must be reviewable as a whole |
| SQLite external-content schema | 200 | Canonical binding and synchronization mechanism reviewed independently |
| Incremental projection and watermark | 200 | Transaction and anti-regression checked separately |
| Full rebuild | 200 | Consistent snapshot and concurrent overwrite checked separately |
| Forget single-row deletion path | 200 | Physical erasure and recovery behavior checked separately |
| `fts5.rs` internal tests | 400 | The 27 existing unit tests must be re-evaluated |
| The two erasure integration tests | 300 per file | Each must cover transaction faults and rebuild recovery |

All values are hard ceilings; test files and production `src` are counted separately. Exceeding a ceiling requires splitting by the six review boundaries: public interface, schema, projection, rebuild, Forget, tests.

#### B.3.5 Rollback

| State | Action | Must be retained |
|---|---|---|
| Not merged | Revert the work branch; keep the existing standalone FTS schema and original test evidence | Original FTS database, historical results of the 27 tests, Forget-specific test evidence |
| Merged, unreleased | Prefer an application rollback; do not switch back to the old index shape without data reconciliation | Canonical content, stable rowid mapping, Forget records, watermark, schema version |
| Released | No auto-downgrade of the external-content schema; recover the index through a controlled rebuild when necessary | Canonical content table, Forget authority records, index rebuild evidence, watermark and migration version |

Specific limits:

1. Forgotten content must never become searchable again because of a rollback.
2. FTS-owned content must not be restored as canonical truth.
3. A failed rebuild must leave the index unserviceable or Partial; Complete must not be claimed falsely.
4. A generation regression must not be "fixed" by deleting the watermark.
5. A successful full rebuild is not a substitute proof that historical Forget physically deleted content.

---

## §C Three-Person-Day Milestone Slices

Milestones are organized for independent acceptance, not by percentage of work done. All person-day ranges are plan estimates that must be calibrated once the actual files, tests, call relations and fault-injection complexity are known.

### C.1 Fence Sole Issuer

| Milestone | Deliverable | Deliverable evidence | Person-days |
|---|---|---|---|
| F1 Authority boundary ruling | Owner completes the seven-field authority attribution ruling and the local-only boundary | Owner ruling record; seven-field propagation matrix; list of the five violation sites | 1-2 person-days [pending measurement calibration] |
| F2 Type boundary | The three logical/physical identifier kinds are distinguished by type | Type definition review; repo-wide reference check; build result | 2-3 person-days [pending measurement calibration] |
| F3 Issuance path convergence | `forget_memory`, `forget_version`, `record_forget`, `install_fence`, `final_publication_gate` converge per Option C | Per-site mapping table; publication-gate negative tests; local-only call-relation check | 2-3 person-days [pending measurement calibration] |
| F4 Credential verification | D private-key issuance and Storage/Compiler public-key verification paths built | `issuer_trust` tests; wrong signature refused; wrong namespace refused; wrong target refused; unknown `key_id` refused | 3-5 person-days [pending measurement calibration] |
| F5 Historical compatibility and recovery | Unsigned historical records classified; old-key verification and recovery path accepted | legacy/unverified tests; restore/forget tests; key rotation tests; rollback drill record | 2-4 person-days [pending measurement calibration] |

**Independent acceptance criteria**

- F1: without the Owner's written authority-boundary confirmation, F2 must not start.
- F3: all five violation sites need their own conclusion; the inheriting `memory-store` site must show whether it exposes a local physical record or a D logical authority value, not merely that it does not allocate a sequence directly.
- F4: at least six negative proofs: modified signed content refused; issuer string matching but invalid signature refused; unregistered `key_id` refused; substituted target or namespace refused; expired credential refused under the finally approved validity policy; Storage cannot produce a D authority signature.
- F5: old records must still participate in the necessary Forgotten and recovery decisions without ever being upgraded to signed D authority records.

### C.2 Outbox Delivery Semantics

| Milestone | Deliverable | Deliverable evidence | Person-days |
|---|---|---|---|
| O1 Migration baseline | Old schema, backfill behavior and old test baseline recorded; A1-A9 accepted | Schema before/after comparison; `git grep compile_outbox`; migration version test | 1-2 person-days [pending measurement calibration] |
| O2 Four states and migration | Four states, field-consistency constraints, two indexes and version gating | `outbox_schema_migration_is_idempotent`; legacy backfill test; state-field consistency test | 2-3 person-days [pending measurement calibration] |
| O3 Claim and lease | Atomic claim, token fence, renewal, expiry recovery | `outbox_claiming_is_exclusive_and_expired_leases_are_reclaimable`; `outbox_lease_renewal_rejects_expired_owner`; concurrency test log | 2-3 person-days [pending measurement calibration] |
| O4 Effect ledger and ack | Durable effects and digest deduplication; independent ack | `outbox_acknowledgement_is_idempotent_and_requires_durable_compile_effect`; `outbox_compile_effect_is_deduplicated_after_ack_crash`; digest mismatch negative test | 2-4 person-days [pending measurement calibration] |
| O5 Consumer and recovery acceptance | CLI integration, retry, dead-letter, redrive and crash recovery | `cargo test -p brain-cli`; the other six specific tests; eight-scenario run record | 2-4 person-days [pending measurement calibration] |

**Independent acceptance criteria**

- O1: the original HOLD branch must be related to the new work branch by evidence, and the Owner must explicitly authorize the new test file.
- O2: repeated initialization must not repeat migration; legacy intent backfill must not create duplicates; existing delivered or attempt information must not be reset by backfill.
- O3: two consumers claiming the same pending batch concurrently must not obtain the same valid lease.
- O4: both crash windows must be covered - a crash before the effect transaction commits, and a crash after it commits but before ack. The second must prove no duplicate compile effect after recovery.
- O5: provide a complete eight-scenario run record (two consumers claim concurrently and exclude each other; lease expiry is reclaimable; an old token's ack is refused; a legal owner can renew; retry backoff blocks early claim; retry limit moves to dead_letter; a crash after ack produces no duplicate effect; dead-letter redrive happens only through an explicit operator action).

### C.3 FTS5 Public Port and external-content

| Milestone | Deliverable | Deliverable evidence | Person-days |
|---|---|---|---|
| S1 Port contract | Nine public value types and eight methods pass interface review | `pub trait MemorySearchPort` check; public type check; interface review record | 1-2 person-days [pending measurement calibration] |
| S2 External-content schema | Canonical table binding, stable rowid, synchronization mechanism and schema migration complete | `content=` and `content_rowid=` checks; INSERT/UPDATE/DELETE synchronization tests | 2-4 person-days [pending measurement calibration] |
| S3 Incremental projection and watermark | Projection changes and watermark advance atomically | generation regression test; partition isolation test; Strict/NonStrict tests | 2-3 person-days [pending measurement calibration] |
| S4 Forget erasure | Single-row deletion, transaction fault injection, recovery and rebuild consistency complete | The two erasure integration tests; 14-step acceptance log | 3-4 person-days [pending measurement calibration] |
| S5 CLI and backend evidence | CLI uses the new port; SC/TAB evidence completed | CLI tests; SC-04..18 evidence matrix; TAB-G1..G5 evidence matrix | 2-4 person-days [pending measurement calibration] |

**Independent acceptance criteria**

- S1: `MemorySearchPort` is independent of `MemoryStorage`, and the public contract contains no SQLite FTS5-specific types.
- S2: the index no longer stores claims JSON in FTS-owned content; the index stays in sync when canonical content changes.
- S3: watermark advancement and projection changes are atomic; Strict fails when the watermark is missing or stale; NonStrict returns Partial.
- S4: all 14 Forget steps pass, including pre-commit rollback, post-commit crash, restart and rebuild.
- S5: SQLite-internal tests alone are insufficient. Every SC that requires whole-backend proof must present full backend evidence; a successful CLI search is not backend authority proof.

### C.4 Milestone Merge Gates

| Gate | Evidence required |
|---|---|
| M1 | Owner's written authorization for the corresponding stage |
| M2 | Independent milestone tests PASS |
| M3 | Clippy PASS for the affected crate |
| M4 | Changed paths stay within the authorized scope |
| M5 | Bilingual and document-management gates PASS |
| M6 | Rollback data list and migration state recorded |

Dependencies of milestones not yet accepted must not be merged into main ahead of time.

---

## §D Risk Register

### D.1 Fence Sole Issuer

| ID | Risk | How it breaks | Countermeasure |
|---|---|---|---|
| F-R1 | Incomplete historical work from PR `#2129` | The old branch no longer exists remotely, so the branch name cannot prove the five sites were handled; reimplementation may create duplicate types, duplicate APIs or opposite semantics | Build a per-site mapping and use current main measurements as the implementation baseline; only reviewable merged evidence offsets work |
| F-R2 | Incomplete seven-field propagation | Rust types are distinguished but SQLite schema or BMCP wire still uses a generic integer of the same name, re-merging logical and local sequences across processes | The seven-field matrix must cover types, parameters, schema, wire, receipts, restore and replay |
| F-R3 | Unsigned historical records rejected | After signing is added, old restore or Forget read paths fail closed for lack of a credential, so historical data cannot be recovered and Forgotten decisions cannot continue | Use legacy/unverified classification; define separate policies for historical visibility and new authority writes; never auto-upgrade historical records |
| F-R4 | Signature confused with context binding | Code compares only `issuer_id == "D"`, or relies only on `payload_binding.rs` context binding, and claims signature verification passed | Require cryptographic verification of the canonical payload; context binding is an additional check only |
| F-R5 | Key rotation breaks historical verification | A new key replaces the old one and historical credentials can no longer be verified, breaking recovery or audit | Retain old-key verification; rotation requires `key_id`, validity and historical verification rules |
| F-R6 | Authority paths diverge | `final_publication_gate` uses the new issuance mechanism while Forget or restore still uses the old local logical sequence | Audit the production call graph site by site; run negative tests on every authority consumption entry point |
| F-R7 | D issued but Storage commit failed | D signed a credential and Storage did not persist it; a retry creates a second logical operation or a duplicate effect | Unify `operation_id`; define credential lookup, idempotent replay and commit recovery protocol |
| F-R8 | Validity policy undefined | Clock skew and recovery windows for `issued_at` and `expires_at` are unregulated, so legal credentials are wrongly rejected | Owner must approve validity, tolerance window and recovery verification rules before F4 |

Highest priority: F-R1, F-R3, F-R7 (duplicate work, unusable historical data, unreliable authority-operation recovery).

### D.2 Outbox Delivery Semantics

| ID | Risk | How it breaks | Countermeasure |
|---|---|---|---|
| O-R1 | HOLD branch mistaken for mergeable | `test/m20-outbox-atomicity` already has 446 lines and 5 passing tests but still violates the freeze order; merging it directly modifies the test tree without authorization | Obtain an explicit unfreeze authorization first; keep the original branch as historical evidence and do not treat its PASS as state-machine acceptance |
| O-R2 | Five legacy tests assert the opposite | Legacy tests assume non-exclusivity and unimplemented ack; changing only the implementation keeps protecting the wrong behavior | Rename and update assertions per the mapping table; keep no misleading test names |
| O-R3 | Cross-database exactly-once does not hold | event-store, the authoritative `--store` and the temporary admission database do not share one SQLite transaction; a cross-database crash can commit one side and not the other | State at-least-once delivery explicitly; rely on `compile_effect_ledger` in the authoritative store for deduplication |
| O-R4 | Ack before effect commit | A consumer acknowledges then persists the compile result; after a crash the intent is delivered but the effect does not exist | The ack API requires the effect ledger entry and a matching digest; the effect transaction commits first, ack second |
| O-R5 | `ProcessingState` double-write | Two state systems are both treated as delivery-complete flags; one succeeds and one fails, leaving an undecidable combination after recovery | Outbox records delivery state only; `ProcessingState` stays independent; never infer delivered from it |
| O-R6 | Expired token still acknowledges | An old consumer keeps running after its lease was reclaimed and wrongly acknowledges the intent a new consumer is processing | Every state change carries a token; renew, retry and ack all verify token and expiry |
| O-R7 | Table-wide no-update trigger remains | Test fixtures or the production schema still carry `compile_outbox_no_update`, so legal claim and ack cannot write | Protect immutable identity fields only; search production schema and fixtures and remove the stale assumption at each site |
| O-R8 | Migration repeats | Unconditional `ALTER` on every `initialize()` causes startup failure or version drift | Explicit schema version, migrate inside a transaction and record the version; add an idempotent migration test |
| O-R9 | Backfill resets delivery history | `INSERT OR IGNORE` is replaced or migration logic overwrites delivered and attempt_count | Keep append-style backfill and test that existing records are not reset |
| O-R10 | Time source splits | Lease uses system time and retry uses another logical clock, producing wrong expiry decisions | Use the existing `SqliteEventStore::now()` everywhere |
| O-R11 | Dead-letter implicitly restored | Ordinary claim or automatic recovery returns dead_letter to pending | Redrive requires an explicit operator API and a separate audit record |
| O-R12 | Order drift under concurrency | Claim orders by `created_at` or by a non-authoritative rowid meaning, changing the existing physical order | Fix the order to `event_row ASC, outbox_row ASC`; cover it with concurrency and retry tests |

Highest priority: O-R3, O-R4, O-R5, O-R6. O-R3 cannot be solved with more retries; the ledger must establish the effect deduplication boundary.

### D.3 FTS5 Public Port

| ID | Risk | How it breaks | Countermeasure |
|---|---|---|---|
| S-R1 | The 27 internal tests break | After `fts5.rs` becomes external-content, the tests' assumptions about FTS-owned content storage, insertion and deletion no longer hold | Review all 27 tests one by one and separate behaviors to keep from physical-implementation assertions to rewrite |
| S-R2 | Both erasure integration tests change basis | `fts5_erasure_consistency.rs` and `sc_fts5_erasure.rs` may treat old FTS-owned content rows or old deletion behavior as erasure proof | Redefine the acceptance object: canonical content, external-content index, MATCH results and post-rebuild results |
| S-R3 | external-content changes schema only | The virtual table has `content=` but canonical UPDATE/DELETE have no complete synchronization, so index and truth diverge | Accept INSERT/UPDATE/DELETE synchronization as a whole in S2; a DDL string check is insufficient |
| S-R4 | Forget hides rather than deletes | SQL predicates exclude Forgotten Memories but old tokens inside FTS5 still MATCH | Run the 14-step sequence, especially raw MATCH, restart and post-rebuild checks |
| S-R5 | Concurrent rebuild overwrites a newer projection | A projection or Forget occurs during the rebuild scan and the stale rebuild result overwrites the newer watermark | Consistent snapshot, same-transaction publish, or shadow-index switch in one transaction; refuse older-generation overwrite |
| S-R6 | Watermark mistaken for a D cursor | A SQLite auto-increment rowid or local generation impersonates D logical commit progress | Separate types and naming; watermark is derived-projection progress only |
| S-R7 | Port pollutes `MemoryStorage` backwards | FTS5 retrieval methods are added directly to `MemoryStorage`, forcing every backend to implement SQLite-specific capability | Define `MemorySearchPort` separately with its own backend capability and error contract |
| S-R8 | Scope filtered after LIMIT | LIMIT rows are fetched first and filtered afterwards, dropping legal results or making counts unstable | Filter Scope before SQL LIMIT and re-check in the application layer |
| S-R9 | Missing two-layer Fence filtering | Only the Memory layer is checked, so Fence-suppressed old versions remain visible | Keep both Fence layers and add targeted tests |
| S-R10 | Error variants break compatibility | A new `StorageError` variant forces every exhaustive match and serialization consumer to upgrade | Reuse the existing 13 variants in phase one; propose a version-compatibility review if a new one is truly needed |
| S-R11 | Partial treated as failure | NonStrict returns partial results but the caller treats them as complete | `SearchCompleteness` distinguishes Complete from Partial |
| S-R12 | Historical SC/TAB state inherited | The new port has specific tests but old backend SC/TAB records are still marked PASS | Re-supply whole-backend evidence; old CLOSED is not inherited |

Highest priority: S-R1, S-R2, S-R4, S-R5. In particular, creating an external-content schema never proves that Forget physically erased content.

### D.4 Cross-Item Risks

| ID | Risk | How it breaks | Countermeasure |
|---|---|---|---|
| X-R1 | Parallel branches modify `brain-cli/src/main.rs` | Outbox compile and FTS5 search edit the CLI entry point concurrently, causing conflicts or one integration silently lost | Fix file ownership; serialize the CLI integration stage |
| X-R2 | Three progress fields mixed again | D commit cursor, Outbox event/outbox row and the FTS5 watermark share one generic field in logs or APIs | Distinguish types and field names; never expose a local physical row number as a logical authority cursor |
| X-R3 | Cross-item evidence borrowing | An Outbox compile success is treated as an FTS projection catch-up, or an FTS search success as Forget authority verification | Three independent acceptance matrices; a test PASS counts only for its own item and milestone |
| X-R4 | Wrong gate baseline | A PR uses a wrong base SHA, so document-check results do not match the real merge diff | Each PR records the real merge-base, base SHA, HEAD SHA and gate output |
| X-R5 | Unfreeze scope creep | An Owner authorization for one item is read as unfreezing all of `crates/**/src` or `tests` | Authorize per directory and file; compare PR changed paths against the authorization list |

---

## §E Unfreeze Request List

### E.1 If Only One Item Can Be Unfrozen First

First choice: **Fence sole issuer**.

Reason: Fence is the logical authority boundary. While it is unstable, Outbox effect acknowledgement and FTS5 Forget deletion both tend to mistake local state for authority state.

### E.2 Unfreeze Ranking

| Rank | Item | Reason to unfreeze | Unfreeze scope |
|---:|---|---|---|
| 1 | Fence sole issuer | Blocks the other two items from correctly consuming authority Fence/Cursor; also touches historical data recovery, so risk is highest | Authorization paths and matching tests in `memory-authorization`, `memory-storage-sqlite`, `memory-event-store-sqlite`, `memory-compiler`, `memory-store` |
| 2 | Outbox delivery semantics | Has an explicit state machine and independent SQLite transaction boundaries and can be accepted alone; relatively independent of the FTS5 public interface | Matching paths in `memory-event-store-sqlite`, `memory-compiler`, `brain-cli` plus the new `outbox_atomicity.rs` |
| 3 | FTS5 index shape | Largest impact on the existing physical schema, the 27 internal tests and the Forget proof; depends on a stable authority Forget boundary | `memory-storage`, `memory-storage-sqlite`, the two erasure integration tests and CLI retrieval integration |

Three factors drive the ranking:

| Factor | Fence | Outbox | FTS5 |
|---|---|---|---|
| Degree of blocking other items | High | Low | Low |
| Implementation risk | High | High | High |
| Independent acceptance ability | High | High | Medium-high |

Risk ranking is not effort ranking. Fence needs more cross-component contracts first, but its acceptance directly removes the authority-semantics uncertainty of the other two items.

### E.3 Authorization Clauses Each Request Should Carry

**Request one: Fence**

- Scope: Option C.
- Explicit permission to modify the five violation sites.
- Explicit permission for the seven-field propagation audit.
- Explicit permission to integrate `IssuerTrustRegistry` and asymmetric signing.
- Compatibility policy for unsigned historical records.
- Whether migration is allowed.
- No authorization to upgrade historical local sequences into D authority values.

**Request two: Outbox**

- Scope: four-state machine, schema migration, claim/lease/ack/retry/redrive.
- Explicit permission to add `outbox_atomicity.rs`.
- Explicit permission to modify `memory-event-store-sqlite`, `memory-compiler` and `brain-cli`.
- The A1-A9 acceptance result.
- Ownership of the authoritative database for `compile_effect_ledger`.
- No authorization to modify D Fence/Cursor issuance logic.

**Request three: FTS5**

- Scope: independent public port, external-content, watermark, incremental projection, rebuild and Forget deletion.
- Explicit permission to modify the 27 internal tests.
- Explicit permission to modify the two erasure integration tests.
- The canonical content table and stable rowid.
- Whether index schema migration is allowed.
- No authorization to modify D issuance rules.

### E.4 Items That Belong in No Unfreeze Request

| Item | Reason |
|---|---|
| Unfreezing all of `crates/**/src` | Exceeds what any single item needs |
| Unfreezing all of `crates/**/tests` | Authorization cannot be mapped to test changes |
| Auto-unfreezing `08-bmcp-protocol/schemas/*.json` | None of the three designs proves a BMCP schema change is needed |
| Unfreezing `benches/` | Acceptance of the three items does not depend on performance benchmarks |
| Merging `ProcessingState` into Outbox | Destroys the independence of the two state domains |
| Turning the FTS5 watermark into a D cursor | Destroys the derived-projection/logical-authority boundary |
| Upgrading local-only Fence records into signed records | Destroys historical truthfulness |

---

## §F `[Pending Measurement Calibration]` List

### F.1 Person-Day Estimates

| Item | Milestone | Estimated range | Measured data needed to calibrate |
|---|---|---:|---|
| Fence | F1 authority boundary | 1-2 person-days [pending measurement calibration] | Owner ruling rounds; actual seven-field propagation audit effort |
| Fence | F2 type boundary | 2-3 person-days [pending measurement calibration] | Actual crates, types, call sites and compatibility conversions |
| Fence | F3 issuance path | 2-3 person-days [pending measurement calibration] | Real call graphs of the five sites; number of production call sites |
| Fence | F4 signature verification | 3-5 person-days [pending measurement calibration] | Registry reuse level, payload design, Storage/Compiler integration extent |
| Fence | F5 historical compatibility | 2-4 person-days [pending measurement calibration] | Historical data samples, restore/forget compatibility paths, rotation test count |
| Outbox | O1 migration baseline | 1-2 person-days [pending measurement calibration] | Original schema, backfill behavior, HOLD branch differences |
| Outbox | O2 four states and migration | 2-3 person-days [pending measurement calibration] | Actual migration count, legacy data distribution, constraint coverage |
| Outbox | O3 claim and lease | 2-3 person-days [pending measurement calibration] | Concurrency model, SQLite locking behavior, lease fault-injection count |
| Outbox | O4 ledger and ack | 2-4 person-days [pending measurement calibration] | Authoritative store commit path, digest computation, cross-database recovery path |
| Outbox | O5 consumer and recovery | 2-4 person-days [pending measurement calibration] | Real CLI call chain, concurrent consumers, eight-scenario test complexity |
| FTS5 | S1 port contract | 1-2 person-days [pending measurement calibration] | Public type dependencies, error-type compatibility, interface review rounds |
| FTS5 | S2 external-content | 2-4 person-days [pending measurement calibration] | Canonical table, rowid, synchronization mechanism and actual schema migration delta |
| FTS5 | S3 projection and watermark | 2-3 person-days [pending measurement calibration] | Actual propagation range of generation, partition and lifecycle cursor |
| FTS5 | S4 Forget erasure | 3-4 person-days [pending measurement calibration] | Number of the 27 tests to rewrite, fault-injection complexity, rebuild duration |
| FTS5 | S5 CLI and evidence | 2-4 person-days [pending measurement calibration] | CLI call chain, number of missing SC/TAB evidence items |

Sum of the current milestone estimates:

| Item | Person-day range |
|---|---:|
| Fence | 10-17 person-days [pending measurement calibration] |
| Outbox | 9-16 person-days [pending measurement calibration] |
| FTS5 | 10-17 person-days [pending measurement calibration] |
| Total | 29-50 person-days [pending measurement calibration] |

The total sums milestone ranges; it excludes parallel gains and Owner waiting time.

### F.2 Diff Size and Review Ceilings

The per-step maximum diffs above are hard ceilings, not estimates, so they need no calibration marker.

| Item | Change type | Hard ceiling | Data needed to calibrate |
|---|---|---:|---|
| Fence | Authority types | 200 lines | Actual type propagation delta |
| Fence | Issuance/verification | 200 lines | Signature entry points and verification call sites |
| Fence | Historical compatibility | 200 lines | Actual migration and compatibility paths |
| Fence | Single test file | 300 lines | Test scenarios and fixture reuse |
| Fence | Documents | 250 lines | Actual authority-matrix change |
| Outbox | Schema | 200 lines | Actual migration and constraint delta |
| Outbox | Claim/lease/retry | 200 lines | API and transition split |
| Outbox | Ledger/ack | 200 lines | Effect transaction and acknowledgement boundary |
| Outbox | CLI | 200 lines | Actual consumer call-chain change |
| Outbox | Test file | 400 lines | Actual fault-injection and concurrency complexity |
| FTS5 | Public port | 200 lines | Actual public types and methods |
| FTS5 | External-content | 200 lines | Schema and synchronization delta |
| FTS5 | Incremental projection | 200 lines | Watermark and transaction path delta |
| FTS5 | Full rebuild | 200 lines | Snapshot and concurrency-control change |
| FTS5 | Forget deletion | 200 lines | Deletion and recovery path change |
| FTS5 | Internal tests | 400 lines | Actual delta after test migration |
| FTS5 | Single erasure integration test | 300 lines | Assertion change per test |

Review-cost calibration: for each merged milestone record actual added lines, deleted lines, file count, independent commit count, review rounds, number of splits caused by a ceiling, and test rework count. What gets adjusted later is split granularity, never a raised ceiling to reduce review.

### F.3 File Size Estimates

This document makes no invented prediction of the final changed-file count. Before implementation, actual diffs must be counted by category:

| Item | File categories to count | Data needed to calibrate |
|---|---|---|
| Fence | authorization, storage, event-store, compiler, store, CLI, tests and related documents | Files actually modified and referenced per violation site |
| Outbox | event-store SQLite, compiler, brain-cli, migration, integration tests and fixtures | Production consumer call graph, test fixtures, schema dependencies |
| FTS5 | memory-storage, memory-storage-sqlite, CLI, internal tests, the two erasure tests | Port call relations, per-test disposition of the 27 internal tests |

Counting must separate production source files, integration test files, source files that host internal unit tests, database migration and fixture files, and document files. The number of test files is not the number of independent test targets.

### F.4 Test Scale Calibration

| Item | Known count now | Planned additions or changes | Data needed to calibrate |
|---|---:|---|---|
| Fence | 5 violation sites and 3 UNVERIFIABLE sites located | Positive, negative and historical-compatibility verification per site | Actual test coverage per production entry point |
| Outbox | 5 tests already on the HOLD branch | 5 legacy tests transformed, 8 specific tests added | Fault-injection coverage, concurrency coverage and actual results per test |
| FTS5 | 27 `#[test]` items already in `fts5.rs` | Migrate one by one or redefine assertions | Keep/rewrite/replace mapping for the 27 tests |
| FTS5 | 2 related erasure integration tests already exist | Both need a redefined assertion basis | Coverage delta for canonical tables, index deletion and rebuild |
| FTS5 | Forget acceptance defines 14 steps | Execute the whole sequence | Logs for each fault-injection, restart and rebuild stage |

Keep the distinctions clear: the Outbox 13 test scenarios are 5 legacy plus 8 new; the 27 internal tests are a current fact, not a mandate to delete or rewrite all of them; the 14 Forget steps are an acceptance sequence, not 14 separate test functions; the 5 violation sites and 3 UNVERIFIABLE sites are audit objects, not a final test count.

### F.5 Risk Probability and Rework Scale Calibration

| Item | Risk to calibrate first | Measured data |
|---|---|---|
| Fence | `#2129` duplicate work | Per-site differences between current main call sites and reviewable historical commits |
| Fence | Unsigned historical data compatibility | Actual historical record samples, restore and forget read paths |
| Fence | Key rotation | Current Registry key-lifecycle and historical-verification capability |
| Outbox | Cross-database duplicate effects | Actual transaction boundaries of event-store, `--store` and admission |
| Outbox | Two state sources | Read/write call sites of `ProcessingState` and `compile_outbox.status` across the repo |
| Outbox | HOLD branch conflict | Actual differences among current branch commits, test files and the new design |
| FTS5 | Test assertion invalidation | Assertion dependencies of the 27 internal tests and the 2 integration tests |
| FTS5 | Forget physical erasure | Actual results for canonical content, FTS content, MATCH and rebuild |
| FTS5 | Concurrent rebuild | Interleaved execution results of inserts, updates and Forget during rebuild |

### F.6 Required Final Calibration Output

Each item must produce a calibration record when it finishes, with fields: `base_sha`, `head_sha`, `files_changed`, `src_diff_lines`, `test_diff_lines`, `tests_passed`, `tests_failed`, `clippy_result`, `migration_version`, `rollback_verified`, `owner_acceptance`, `estimated_person_days`, `actual_person_days`, `calibration_delta`.

Final compliance requires three independent conditions, all satisfied:

1. **Implementation correctness**: tests, transactions, recovery, error handling and boundary constraints all hold.
2. **Authority correctness**: no semantic mixing among D authority, Storage local records, the Outbox delivery ledger and the FTS5 derived projection.
3. **Governance correctness**: every change has its matching unfreeze authorization, document gates pass, and historical data plus rollback evidence are retained.

A PASS on any one condition never substitutes for the other two.
