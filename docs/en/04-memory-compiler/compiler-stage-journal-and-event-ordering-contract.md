---
document_metadata:
  domain: "memory-compiler"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3659 (CM18-04): English mirror of compiler stage journal and event ordering contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3659 (CM18-04); runtime verification remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Per-source event ordering, five-stage durable compiler journal, and acceptance-to-publication linearization"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "04-memory-compiler/compiler-stage-journal-and-event-ordering-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/compiler-stage-journal-and-event-ordering-contract.md"
  steward: "Owner E (Primary: Memory Compiler), Owner A, Owner D, Owner F, Owner G, Owner I"
---
# Compiler Stage Journal and Event Ordering Contract (CM18-04)
- Source: [Normative Root Specification](../../../04-memory-compiler/compiler-stage-journal-and-event-ordering-contract.md)
- Source revision: dc7700073ec3994ef861daf817404875727be596
- Chinese counterpart: [编译器阶段日志与事件定序契约](../../zh-CN/04-memory-compiler/compiler-stage-journal-and-event-ordering-contract.md)
## 1. Scope, Non-Overlap, and Invariants
- **Issue / Ownership**: `#3659` (`CM18-04`, closing `DF-01`, `E-OPEN-02`, `E-OPEN-07`, `OPEN-REC-01`); Primary `Owner E`, co-signers `Owner A, D, F, G, I`. Stage 1 standalone contract; `0 crates/**`, no new global invariants. Stage 2 deferred backlinks: `04-memory-compiler/README.md` (`E-OPEN-02`, `E-OPEN-07`), `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` (`OPEN-REC-01`), `04-memory-compiler/compiler-overview.md`, `01-system-architecture/data-flows.md` (`DF-01`).
- **Non-Overlap & Invariants**: Delegates recompile child-work/TTL to `CM16-03 (#3492)` and BMCP JCS/Ed25519 crypto to `PG6-03 (#3630)`. Binds `I-05, I-13, I-14, I-15, I-16, I-20, I-22 ([TO_VALIDATE]), I-23/I-24`.
## 2. PerSourceEventOrderingAndLateDataContractV1
Closes `DF-01` (`I-15`, `I-14`). Ordering is guaranteed strictly per `(tenant_id, source_stream_id)`; compiler MUST NOT fabricate cross-source global total order (use explicit `causality_parent_refs`). Every observation MUST preserve distinct `event_time_utc` and `recorded_at_utc` separate from valid intervals (`I-15`). `lww_overwrite_prohibited: true` is mandatory: late historical events with newer `recorded_at_utc` MUST NEVER overwrite newer `event_time_utc` effective state (`I-14`). Bounds: `allowed_lateness_window_ms: 300000 [TO_VALIDATE]`, `max_future_clock_skew_ms: 5000 [TO_VALIDATE]`. Four-state deterministic disposition (silent drop forbidden):
1. `IN_ORDER_APPLY`: `event_time_utc` advances/matches watermark within `max_future_clock_skew_ms` and `causality_parent_refs` satisfied.
2. `LATE_WITHIN_WINDOW_RECONCILE`: trails watermark within `allowed_lateness_window_ms`; non-destructive bitemporal/conflict reconciliation.
3. `BEYOND_WINDOW_QUARANTINE_AUDIT`: trails watermark beyond `allowed_lateness_window_ms`; persisted to quarantine ledger with `ERR_COMP_JRNL_LATE_BEYOND_WINDOW`.
4. `REJECT_FAIL_CLOSED`: exceeds `recorded_at_utc + max_future_clock_skew_ms` or violates sequence/`causality_parent_refs` -> `ERR_COMP_JRNL_OUT_OF_ORDER_REJECT`.
## 3. FiveStageDurableJournalCheckpointV1
Closes `E-OPEN-02`, `E-OPEN-07` (`I-16`, `I-20`, `I-13`). Stages: `S1_INGEST_NORMALIZE -> S2_SEGMENT_EXTRACT -> S3_RESOLVE_RECONCILE -> S4_POLICY_FENCE_GATE -> S5_COMMIT_PUBLISH`. `stage_idempotency_key = hash(tenant_id, compile_job_id, stage_id, schema_version)` with `input_digest` stored as a bound verification attribute on the journal entry (reusing `stage_idempotency_key` with a differing `input_digest`/payload MUST fail closed with `ERR_COMP_JRNL_IDEMPOTENCY_CONFLICT`). Monotonic `writer_lease_epoch`: `writer_lease_epoch < active_lease_epoch` MUST reject with `ERR_COMP_JRNL_STALE_LEASE_EPOCH`. Internal per-stage checkpoint sub-states (scoped strictly to this journal and non-competing with the canonical producer lifecycle state machine in `04-memory-compiler/compiler-state-and-producer-admission.md`): `PENDING -> IN_PROGRESS -> COMMITTED | FENCE_INVALIDATED | FAILED_TERMINAL`.
- **Replay Security Guard (`replay_security_guard`)**: Before crash-recovery resume and `S5_COMMIT_PUBLISH`, `replay_security_guard` MUST live-reverify `ForgetFence` (Owner D) and `PermissionEpoch` (Owner I) (cached pre-crash evaluations forbidden); advance/revocation/unreachable MUST transition to `FENCE_INVALIDATED` and abort fail-closed (`ERR_COMP_JRNL_FENCE_EPOCH_ADVANCE` / `ERR_COMP_JRNL_PERM_EPOCH_REVOKED`). Bounds: `max_stage_retry_attempts: 5 [TO_VALIDATE]`, `journal_retention_max_entries: 10000 [TO_VALIDATE]`, `stage_lease_timeout_ms: 30000 [TO_VALIDATE]`.
## 4. AcceptanceToPublicationLinearizationBoundaryV1
Closes `OPEN-REC-01` (`I-16`, `I-05`).
- **Stage 1 (`AcceptedReceipt`)**: Emitted ONLY after a single local ACID transaction atomically commits `{accepted_receipt_row, immutable_payload_ref, idempotency_dedup_row, compile_intent_outbox_row}`; partial/rollback MUST trigger `ERR_COMP_JRNL_OUTBOX_ATOMIC_VIOLATION`. Proves intake/queued intent ONLY, MUST NOT imply compiled/recall-visible (`outbox_relay_max_lag_ms: 2000 [TO_VALIDATE]`).
- **Stage 2 (`ProducerRegistrationReceipt`)**: Binds `writer_lease_epoch` and initializes five-stage journal; still not recall-visible.
- **Stage 3 (`PublicationReceipt`)**: Emitted ONLY after `S1..S4` are `COMMITTED` and `S5_COMMIT_PUBLISH` validates live `ForgetFence`, `PermissionEpoch`, `writer_lease_epoch`; outputs `published_snapshot_epoch`. Premature visibility claims MUST fail closed with `ERR_COMP_JRNL_PREMATURE_VISIBILITY_CLAIM`.
## 5. Normative Fail-Closed Error Codes (`ERR_COMP_JRNL_*`)
| Error Code | Trigger Condition | Required Disposition | Invariant |
| --- | --- | --- | --- |
| `ERR_COMP_JRNL_OUT_OF_ORDER_REJECT` | Violates per-`(tenant_id, source_stream_id)` sequence, `causality_parent_refs`, or `max_future_clock_skew_ms` | `REJECT_FAIL_CLOSED` | `I-15` |
| `ERR_COMP_JRNL_LATE_BEYOND_WINDOW` | `event_time_utc` trails watermark beyond `allowed_lateness_window_ms` | `BEYOND_WINDOW_QUARANTINE_AUDIT` | `I-14`, `I-15` |
| `ERR_COMP_JRNL_OUTBOX_ATOMIC_VIOLATION` | Four-record local ACID acceptance transaction incomplete/split/rolled back | Abort receipt fail-closed | `I-16` |
| `ERR_COMP_JRNL_STALE_LEASE_EPOCH` | Non-monotonic or superseded `writer_lease_epoch` | Fence stale writer fail-closed | `I-16` |
| `ERR_COMP_JRNL_IDEMPOTENCY_CONFLICT` | Reused `stage_idempotency_key` collides with differing `input_digest`/payload | Reject mutation fail-closed | `I-16`, `I-05` |
| `ERR_COMP_JRNL_FENCE_EPOCH_ADVANCE` | Live `ForgetFence` (Owner D) advanced or unreachable during replay/`S5` | `FENCE_INVALIDATED`, abort fail-closed | `I-20` |
| `ERR_COMP_JRNL_PERM_EPOCH_REVOKED` | Live `PermissionEpoch` (Owner I) revoked or unreachable during replay/`S5` | `FENCE_INVALIDATED`, abort fail-closed | `I-13` |
| `ERR_COMP_JRNL_PREMATURE_VISIBILITY_CLAIM` | Recall/compiled visibility asserted prior to `PublicationReceipt` (`published_snapshot_epoch`) | Reject visibility fail-closed | `I-05`, `I-16` |
## 6. Falsifiable Verification Gates (`GATE-CM18-04-01..06`)
- `GATE-CM18-04-01`: Dual-timeline (`event_time_utc`/`recorded_at_utc`) isolation, `lww_overwrite_prohibited: true`, late events cannot overwrite newer state, beyond-window enters `BEYOND_WINDOW_QUARANTINE_AUDIT` (`I-15`, `I-14`).
- `GATE-CM18-04-02`: `AcceptedReceipt` 4-record single local ACID atomicity; rollback prohibits receipt emission (`OPEN-REC-01`, `I-16`).
- `GATE-CM18-04-03`: 5-stage `stage_idempotency_key` verification and monotonic `writer_lease_epoch` fencing (`ERR_COMP_JRNL_STALE_LEASE_EPOCH`, `I-16`).
- `GATE-CM18-04-04`: `replay_security_guard` live `ForgetFence`/`PermissionEpoch` check on replay/`S5`; advance/revocation/unreachable -> `FENCE_INVALIDATED` (`I-13`, `I-20`).
- `GATE-CM18-04-05`: Decoupling of `AcceptedReceipt`, `ProducerRegistrationReceipt`, `PublicationReceipt` (`published_snapshot_epoch`), `ERR_COMP_JRNL_PREMATURE_VISIBILITY_CLAIM`, delegation to `CM16-03`/`PG6-03`.
- `GATE-CM18-04-06`: No new global invariants, `0 crates/**`, `[TO_VALIDATE]` on uncalibrated bounds (`I-22`), 1:1 `docs/{en,zh-CN}/` (`I-23`, `I-24`).
## 7. External Primary Standard References
- [Akidau et al. (VLDB 2015) — The Dataflow Model](https://research.google/pubs/the-dataflow-model-a-practical-approach-to-balancing-correctness-latency-and-cost-in-massive-scale-unbounded-out-of-order-data-processing/) | [Apache Beam — Basics](https://beam.apache.org/documentation/basics/) | [Temporal — Event History](https://docs.temporal.io/workflow-execution/event) | [Restate — Durable Execution](https://restate.dev/what-is-durable-execution) | [Transactional Outbox Pattern](https://microservices.io/patterns/data/transactional-outbox.html) | [Kafka Producer Configs](https://kafka.apache.org/44/configuration/producer-configs/)
