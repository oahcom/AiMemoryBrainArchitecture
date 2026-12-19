---
document_metadata:
  domain: memory-brain
  role: design-specification
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-146/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate architecture contract for Issue #3406; Owner D/E/I adjudication and runtime verification pending."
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
    canonical_scope: "compile-outbox-forget-race-and-crash-window-contract"
    canonical_scope_id: "memory-brain/compile-outbox-forget-race-and-crash-window-contract"
    canonical_scope_keywords:
      - "compile-outbox"
      - "forget-fence-race"
      - "crash-window-atomicity"
      - "dlq-replay"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md"
---
# Compile Outbox vs. Forget Fence Race, 5 Crash-Window Atomic Commit, and Authoritative DLQ Replay Contract

- Source: [Normative source specification](../../../03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md)
- Source revision: d5836391b95fc44c88227f19bc20623f3a984c15
- Owner: Owner D (Primary: authoritative publication & atomic transaction boundary); Owner E (Compile Outbox lease & backoff); Owner I (final publication & DLQ real-time authorization).
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3406` (`SEC14-03`); umbrella `#1872`; invariants `I-16`, `I-20`, `I-23`, `I-24`.
- Baseline anchor: closes all 7 `UNRESOLVED — E/D/I` gaps in `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` (§2.5 `Proposed State Model`, `Required Durability and Recovery Properties`, and `UNRESOLVED — E/D/I Owner Decisions Required`).

## 1. Scope and Phase 1 Authority Boundary
This contract defines the normative architecture boundary closing all 7 `UNRESOLVED — E/D/I` compile-outbox gaps: monotonic lease fencing, bounded renewal, error classification and retry backoff, single-`AtomicWriteUnitOfWork` exclusive write-transaction 5-step atomic commit across crash windows `$C_1..C_5$`, strict `$T_{forget}/T_{pub}$` serialization, Draft 2020-12 `PublicationCompletionEvidence`, and authoritative DLQ replay. It does not freeze concrete Rust structs, abstract persistence schemas, or runtime implementation details (`rust-impl-out-of-scope`).

## 2. State Machine and Monotonic Lease Fencing
The compile-outbox state machine aligns candidate names from `phase-3.8.1` (`Pending`=`PENDING`, `Processing`=`IN_FLIGHT`, `Compiled`=`PUBLISHED`, `Suppressed`=`SupersededByForget`, `DeadLetter`=`DEAD_LETTERED`) and adds permanent rejection terminals `RejectedSchemaInvalid` and `RejectedAuthzRevoked`.
1. Every claim or preemption MUST strictly increment `lease_fence_token: u64`, and the authoritative commit gate MUST verify `incoming.lease_fence_token == current_outbox.lease_fence_token` before writing any state (`I-16`).
2. Bounded lease parameters MUST enforce `lease_ttl_ms = 30_000`, `max_renewals = 3`, and `max_total_lease_duration_ms = 120_000`; reaching any limit MUST auto-expire and release the lease without indefinite lock retention.
3. Terminal states `PUBLISHED`, `SupersededByForget`, `RejectedSchemaInvalid`, and `RejectedAuthzRevoked` MUST be irreversible, and ordinary pending queries MUST exclude all terminal states and `DEAD_LETTERED`.

## 3. 2xN Error Taxonomy and Single-Layer Full Jitter Backoff
| Class | Error codes / triggers | Disposition & fail-closed rule |
|---|---|---|
| Permanent (Forget) | `ERR_FORGET_FENCE_SUPERSEDED` | MUST transition directly to `SupersededByForget`; MUST NOT retry and MUST NOT enter `DEAD_LETTERED`. |
| Permanent (Reject) | `ERR_SCHEMA_INVALID`, `ERR_AUTHZ_REVOKED` | MUST transition directly to `RejectedSchemaInvalid` or `RejectedAuthzRevoked`; MUST NOT retry and MUST NOT enter `DEAD_LETTERED`. |
| Retryable | Transient lock/IO/downstream faults | MUST apply single-layer Full Jitter backoff (`base = 1s`, `cap = 60s`, `max_attempts = 5`) with a 10% retry token-bucket budget; MUST enter `DEAD_LETTERED` only after exhausting all 5 attempts. |

## 4. `AtomicWriteUnitOfWork` 5-Step Atomic Commit (`$C_1..C_5$`), Rank 0 Lock-Free Authz, and `$T_{forget}/T_{pub}$` Barrier (Issue #4245)
In **Phase 1 Mode A** (single-file `brain.sqlite` under `SQLiteDurabilityProfile-V1`, `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md`; Phase 2+ cross-store Mode B / XA / COC is `PHASE2_DEFERRED` per `03-memory-brain/forget-fence-operation-and-publication-gate.md` §7.1), all write paths MUST strictly obey **Rank 0 (Lock-Free I/O Iron Law)** (`10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` §3): **synchronous external RPCs or remote Owner I authorization waits inside an open SQLite `BEGIN IMMEDIATE` exclusive write transaction are strictly prohibited** (`ERR_LOCK_HOLD_VIOLATION`). To preserve both zero lock-held I/O and atomic `$C_1..C_5$` commit, publication splits into two short `BEGIN IMMEDIATE` transactions (`max_write_txn_ms = 50 ms`) separated by Rank 0 lock-free authorization:
- **Pre-Commit Phase A (Txn 1 — Prepare Hidden Intent, Short `BEGIN IMMEDIATE`):** Persist/verify the durable `intent_id` in hidden `LEASED` state with an immutable 1:1 foreign-key binding `compile_outbox.compile_intent_id == storage_write_intents.intent_id` (`NOT NULL UNIQUE REFERENCES storage_write_intents(intent_id)`) and monotonic `lease_epoch == lease_fence_token`, then `COMMIT` immediately without holding locks across I/O.
- **Pre-Commit Phase B (Rank 0 Lock-Free Owner I Authorization & Atomic Credential Issuance):** Outside all SQLite locks and write transactions, synchronously obtain Owner I's real-time signed `permission_attestation` (`{ policy_domain_id, permission_epoch_opaque, attested_revocation_epoch, authz_fence_token, decision_ref, decision_nonce, valid_at_intent_id, boot_id, clock_epoch, lease_epoch, expires_at_mono_ms, attestation_mode }` per `forget-fence-operation-and-publication-gate.md` §7.1) explicitly bound to `(intent_id, boot_id, clock_epoch, lease_epoch)` under one of two explicitly closed freshness modes (per `09-security-governance/principal-actor-and-authorization-contract.md` §5 & §12 and `forget-fence-operation-and-publication-gate.md` Phase 3.6 §2 & §4): (a) **`CONTIGUOUS_WATERMARK`**, backed by a gap-free contiguous revocation-order watermark (`revocation_seq_watermark`) from Owner I's authoritative invalidation stream within Owner I's bounded freshness window whose latest epoch is materialized into the shared `brain.sqlite` `authz_revocation_fence` row; or (b) **`SYNC_REVALIDATION_CREDENTIAL`**, used whenever local stream continuity has any gap, lag, disconnect, or expired freshness window, where Owner I synchronously revalidates at Rank 0 and issues a short-lived `intent_id`-bound revalidation credential pinning `attested_revocation_epoch`, `authz_fence_token`, `(boot_id, clock_epoch, lease_epoch)`, and bounded monotonic expiry `expires_at_mono_ms` (without requiring a contiguous local invalidation stream).
- **Final Commit Phase C (Txn 2 — Single-Store `AtomicWriteUnitOfWork` Short `BEGIN IMMEDIATE`):** Execute all authoritative publication and outbox terminalization inside one short single-store `AtomicWriteUnitOfWork` exclusive write transaction (zero outbound RPCs), eliminating crash windows `$C_1..C_5$` (pre-fence check, post-fence read, pre-derived write, post-derived/pre-outbox write, pre-commit durable log flush) and prohibiting independent transaction coordinators. Owner D's `InstallForgetFence` and this `AtomicWriteUnitOfWork` final publication transaction MUST share the same `brain.sqlite` serialization/linearization boundary, establishing a bilateral `$T_{forget}/T_{pub}$` total order so that exactly two outcomes are legal: publish-first (inventoried in the pre-fence barrier) or fence-first (publication rejected):
1. Verify exact 1:1 cross-record identity, immutable outbox/payload binding, and lease equality: `incoming.compile_intent_id == current_outbox.compile_intent_id == current_intent.intent_id == permission_attestation.valid_at_intent_id`, immutable outbox primary key and payload digest binding (`incoming.outbox_id == current_outbox.outbox_id` and `incoming.payload_digest == current_outbox.payload_digest`), `current_intent.state == LEASED`, `current_outbox.state == IN_FLIGHT`, and `incoming.lease_fence_token == current_outbox.lease_fence_token == current_intent.lease_epoch` (enforcing the atomic 1:1 cross-record identity, payload-digest, and lease binding between `compile_outbox` and `storage_write_intents` in `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md` §2; because `lease_epoch` is not assumed globally unique across distinct intents, numeric lease equality alone is insufficient—any `incoming` cross-intent mismatch, `outbox_id`/payload-digest mismatch, state mismatch, divergence, or stale holder MUST immediately fail closed and reject with `LEASE_EPOCH_STALE`, blocking zombie workers and preserving `I-16`).
2. **Txn 2 Closed Authorization Linearization & Atomic CAS Contract (Zero TOCTOU, Zero In-Txn RPC):** Under the shared `brain.sqlite` `BEGIN IMMEDIATE` linearization boundary (`InstallForgetFence`, `AtomicWriteUnitOfWork`, and the authoritative per-domain `authz_revocation_fence(policy_domain_id PK, current_revocation_epoch, current_authz_fence_token)` row), read the latest local durable `ForgetFence` epoch to verify target records and ancestors are not covered by Forget, and execute `PublishDerivedIfFenceCurrent` with **zero synchronous external RPC inside the write lock**. **A local `PermissionEpoch` high-water mark alone MUST NOT be treated as proof of Owner I's latest authoritative state.** Because every Owner I revocation for `policy_domain_id` in Phase 1 Mode A MUST atomically advance `authz_revocation_fence.current_revocation_epoch` and rotate `current_authz_fence_token` in `brain.sqlite` as its revocation commit point, Txn 2 closes the Rank 0-to-Txn 2 TOCTOU window by atomically validating: (i) cryptographic signature, `valid_at_intent_id == intent_id`, exact clock-domain and lease-epoch equality (`permission_attestation.boot_id == storage_clock_domain.current_boot_id`, `permission_attestation.clock_epoch == storage_clock_domain.clock_epoch`, and `permission_attestation.lease_epoch == current_intent.lease_epoch == current_outbox.lease_fence_token` per the atomic 1:1 binding in `sqlite-durability-profile-v1-intent-lease-fencing-contract.md` §2), and unexpired monotonic bound (`now_mono_ms <= expires_at_mono_ms` strictly within that verified `(boot_id, clock_epoch)` domain) on `permission_attestation`—any restart or lease renewal/re-lease invalidates prior attestations and forces fresh Rank 0 re-authorization; (ii) **mode-specific freshness check**—if `attestation_mode == CONTIGUOUS_WATERMARK`, verify zero stream gap/lag/disconnect/expiry on `revocation_seq_watermark`; if `attestation_mode == SYNC_REVALIDATION_CREDENTIAL`, validate the short-lived Rank 0 revalidation credential directly without requiring a contiguous local stream; (iii) **shared atomic CAS assertion in Txn 2**: `authz_revocation_fence.current_revocation_epoch <= permission_attestation.attested_revocation_epoch` AND `authz_revocation_fence.current_authz_fence_token == permission_attestation.authz_fence_token` (plus non-superseded local durable `PermissionEpoch`; MUST NOT numerically compare `PermissionEpoch` or `revocation_epoch` with `ForgetFence` generation); and (iv) local durable `RegistrationReceipt` and complete `DependencyRegistrationReceipt` prerequisites (preserves `I-20`). §5 DLQ pre-replay checks MUST NOT substitute for this final publication gate.
3. If covered by Forget, atomically set outbox state to `SupersededByForget` and `COMMIT` with zero derived writes; if Owner I `permission_attestation` records revocation/denial, atomically set outbox state to `RejectedAuthzRevoked` and `COMMIT` with zero derived writes; if the Txn 2 atomic CAS fails (`current_revocation_epoch > attested_revocation_epoch` or `current_authz_fence_token != authz_fence_token`), or `permission_attestation` is expired/invalid/indeterminate, or (under `CONTIGUOUS_WATERMARK`) the stream has a gap/lag/disconnect, or if fence state or any required `RegistrationReceipt`/`DependencyRegistrationReceipt` is `UNKNOWN`, unavailable, or incomplete, Txn 2 MUST abort **fail-closed** and keep the staged artifact and intent **hidden** (`LEASED` / `PREPARED_HIDDEN`, zero derived visibility, MUST NOT publish) until Rank 0 lock-free authoritative revalidation issues a fresh credential matching the current `authz_revocation_fence`.
4. Otherwise atomically write the authoritative derived version, `PublicationGateCommitProof` (§7.1), and `PublicationCompletionEvidence` validated against JSON Schema Draft 2020-12 (`$schema: https://json-schema.org/draft/2020-12/schema`, `additionalProperties: false`, required fields: `event_id`, `compile_intent_id`, `work_item_id`, `attempt_id`, `lease_fence_token`, `published_version_id`, `forget_fence_epoch`, `canonical_commit_cursor`, `committed_at_utc`).
5. In the same transaction, set outbox state to `PUBLISHED` and `COMMIT`; crash recovery after any `$C_1..C_5$` MUST converge idempotently from durable write-ahead transaction log state and MUST NOT rely on process-local memory.

## 5. Authoritative DLQ Replay (`CompileOutboxReplayOperator`)
1. `CompileOutboxReplayOperator` MAY initiate replay only for `DEAD_LETTERED` entries and MUST mint a fresh UUIDv7 `AttemptId` while preserving `origin_attempt_id` and prior attempt failure evidence.
2. Before requeueing (executed strictly lock-free at Rank 0 before acquiring any SQLite write transaction), replay MUST synchronously pass Owner I real-time authorization and Owner D real-time `ForgetFence` re-verification; if either check fails, the entry MUST transition to `RejectedAuthzRevoked` or `SupersededByForget` and MUST NOT perform blind redrive.

## 6. Falsifiable Red-Team Gates (`GATE-SEC-OBX-01..06`) and Fail-Closed Counter-Examples
| Gate | Fail-closed counter-example & verification criterion |
|---|---|
| `GATE-SEC-OBX-01` | Stale worker with superseded `lease_fence_token` submits after preemption; MUST reject 100% with zero derived or outbox side effects. |
| `GATE-SEC-OBX-02` | High-concurrency `$T_{forget}/T_{pub}$` race across `InstallForgetFence` and `AtomicWriteUnitOfWork`; once Forget commits first, Publish MUST land in `SupersededByForget` with zero resurrected records, and any `UNKNOWN` fence/authz/receipt state MUST fail closed with zero visibility. |
| `GATE-SEC-OBX-03` | Process crash injected at each `$C_1..C_5$` boundary with durable log recovery; restart MUST converge idempotently with zero duplicate versions or ghost publications. |
| `GATE-SEC-OBX-04` | `ERR_FORGET_FENCE_SUPERSEDED` triggered during processing; MUST terminalize as `SupersededByForget` with DLQ count strictly `0`. |
| `GATE-SEC-OBX-05` | `CompileOutboxReplayOperator` replays a forgotten or revoked DLQ entry; MUST intercept 100% via real-time Owner I + Owner D dual checks. |
| `GATE-SEC-OBX-06` | `PublicationCompletionEvidence` Draft 2020-12 schema validation and `docs/{en,zh-CN}` mirror parity MUST pass 100% (`I-23`/`I-24`). |

## 7. Authoritative References
- Martin Kleppmann, [How to do distributed locking (Fencing Tokens)](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html); Microservices.io, [Transactional Outbox Pattern](https://microservices.io/patterns/data/transactional-outbox.html).
- AWS Builders' Library, [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/); Stripe, [Idempotent Requests](https://docs.stripe.com/api/idempotent_requests); AWS SQS, [Dead-Letter Queue Redrive](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-configure-dead-letter-queue-redrive.html).
<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
