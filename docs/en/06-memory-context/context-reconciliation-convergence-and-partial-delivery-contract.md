---
document_metadata:
  domain: memory-context
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - 'Issue #3394 (CM14-05); base revision release/2026-12-11 @ 88ec0983d2d39b085fe346dda07566c610d26a84; candidate zero-collision contract; no normative approval asserted'
    evidence_verification:
      verification_status: Unverified
      last_verification_note: Candidate pure-architecture contract aligned to release/2026-12-11; Owner ratification and crate implementation verification remain pending.
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: context-reconciliation-convergence-and-partial-delivery-contract
    canonical_scope_id: memory-context/context-reconciliation-convergence-and-partial-delivery-contract
    canonical_scope_keywords:
      - context-reconciliation
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: 06-memory-context/context-reconciliation-convergence-and-partial-delivery-contract.md
---
# Context Reconciliation Convergence, Multi-Partition Watermark Vector, and Partial Delivery Isolation Contract (`CM14-05`)
- Source: [06-memory-context/context-reconciliation-convergence-and-partial-delivery-contract.md](../../../06-memory-context/context-reconciliation-convergence-and-partial-delivery-contract.md)
- Source revision: 3ad4e0077d396c54c5a9535910cebb246c14e027
> **Tracked Issue:** `#3394` (`CM14-05`, resolving `MG-OPEN-02`, `G-CF-08`, `G35-O-06`, `G35-O-10`) > **Base Revision:** `release/2026-12-11` @ `88ec0983d2d39b085fe346dda07566c610d26a84` > **Invariant Anchors:** `I-09`, `I-10`, `I-11`, `I-17`, `I-18`, `I-20`, `I-23`, `I-24` (strictly preserves the 24 frozen invariants; no new invariant is introduced)
## 1. Purpose, Owner Boundaries, and Zero-Collision Deferral
This specification defines the normative convergence state machine for push invalidation and bounded watermark sweeps (`MG-OPEN-02`), the four-stage disconnection/reconnection convergence protocol (`G-CF-08`), the multi-partition `IndexWatermarkVector` enforcing Absence-Is-Not-Deletion (`G35-O-06`), and atomic vs. explicit partial delivery isolation (`G35-O-10`).
- **Owner G (Memory Context):** Primary owner of the reconciliation convergence state machine, `IndexWatermarkVector` evaluation, and delivery state isolation. ; **Owner D (Canonical Memory):** Provides canonical snapshot versions, monotonic forget-fence watermarks (`I-20`), and direct authority verification.
- **Owner F (Memory Runtime):** Reports per-partition `partition.applied_seq` watermarks without asserting canonical deletion. ; **Owner C / H (Agent Integration / BMCP Protocol):** Emits adapter `Applied` attestations (`I-18`) and disconnection/reconnection boundary signals (`I-10`).
- **Zero-Collision Deferral:** Cross-references inside `06-memory-context/context-reconciliation.md` are deferred until open PRs `#3363`/`#3242` settle; this PR modifies zero existing shared files and zero `crates/**` files.
## 2. Push Invalidation and Bounded Watermark Sweep (`MG-OPEN-02`)
Reconciliation MUST maintain a single authoritative context sequence per Context (`I-09`) protected by monotonic `reconcile_epoch` and a 64-bit `lease_token` fencing token (`I-17`):
- **Fenced Writer Admission:** Every reconciliation write MUST carry `(reconcile_epoch, lease_token)`; any write with a stale `reconcile_epoch` or mismatched 64-bit `lease_token` MUST be rejected fail-closed (`I-17`). ; **Bounded Invalidation Lag SLA:** Push invalidation lag MUST satisfy `max_invalidation_lag_ms <= 2000`. Whenever observed push-invalidation lag exceeds `2000` ms or a `heartbeat_bookmark_seq` window expires without confirmation, the reconciler MUST automatically trigger a Bounded Watermark Sweep and emit an auditable sweep receipt.
- **Bookmark Continuity:** Periodic `heartbeat_bookmark_seq` checkpoints MUST advance monotonically only after all preceding canonical mutations and forget fences (`I-20`) are persisted.
## 3. Four-Stage Disconnection/Reconnection Convergence (`G-CF-08`)
On any transport disconnect, adapter restart, or stream sequence gap, the reconciler MUST execute the following four ordered stages and MUST NOT apply incremental deltas out of order:
- `SUPPRESSED_RECONCILING`: Immediately suppress incremental delta delivery to the affected target while retaining active `I-20` deny/tombstone barriers. ; `QUERY_LATEST_AUTHORITY`: Query Owner D for the latest canonical snapshot version and authoritative forget watermark (`I-20`).
- `FULL_SNAPSHOT_REBUILD`: Stream a complete, `I-20`-filtered snapshot baseline at the resolved authority version. ; `initial_events_end` Barrier: Only after receiving the explicit `initial_events_end` barrier MUST incremental delta consumption resume; incremental events prior to `initial_events_end` MUST NOT be applied directly (`I-09`, `I-17`).
## 4. Multi-Partition `IndexWatermarkVector` and Absence-Is-Not-Deletion (`G35-O-06`)
Owner F exposes per-partition progress as `IndexWatermarkVector = { partition_id -> applied_seq }`, where every `partition.applied_seq` and `required_canonical_seq` share the same Owner D monotonic canonical commit sequence domain, yielding a well-ordered `global_safe_watermark = min(partition.applied_seq)`.
- **Absence-Is-Not-Deletion Rule:** An empty or absent index lookup result MUST NOT be interpreted as canonical deletion whenever any partition's `applied_seq` trails the requested canonical baseline (`global_safe_watermark < required_canonical_seq`). ; **Mandatory Fallback:** When `global_safe_watermark < required_canonical_seq`, the reconciler MUST switch to `DEGRADED_DIRECT_AUTHORITY_VERIFY` (verifying directly against Owner D) or fail closed with `STALE_RECONCILE_REQUIRED`; it MUST NOT emit a deletion tombstone from index absence alone (`I-20`).
## 5. Atomic All-or-Nothing vs. Explicit Partial Delivery (`G35-O-10`)
- **Default Mode:** Delivery mode MUST default to `ATOMIC_ALL_OR_NOTHING`, where any failed or unauthorized slice aborts the delivery batch without partial promotion (`I-11`). ; **Explicit Partial Mode:** Only when the caller and adapter explicitly negotiate `PARTIAL_SAFE_SLICE` MAY a verified safe subset be delivered. Such delivery MUST transition only to `PartialApplied` with `promotion_locked = true`.
- **No Implicit Promotion:** `PartialApplied` MUST NOT be promoted or coalesced into `FullApplied` (`I-10`). Adapter `Applied` attestation MUST remain strictly distinct from model comprehension (`I-18`).
## 6. Falsifiable Acceptance Gates (`GATE-CTX-REC-01..06`)
- Gate ID=`GATE-CTX-REC-01` | Target Requirement=`MG-OPEN-02` (`I-17`) | Falsifiable Acceptance Criterion=Any reconciliation write carrying a stale `reconcile_epoch` or invalid 64-bit `lease_token` MUST be rejected fail-closed. ; Gate ID=`GATE-CTX-REC-02` | Target Requirement=`MG-OPEN-02` (`I-09`) | Falsifiable Acceptance Criterion=Push invalidation lag exceeding `max_invalidation_lag_ms <= 2000` MUST automatically trigger Bounded Watermark Sweep and record an audit receipt. ; Gate ID=`GATE-CTX-REC-03` | Target Requirement=`G-CF-08` (`I-20`) | Falsifiable Acceptance Criterion=During reconnect, incremental delta application MUST NOT open before the `initial_events_end` barrier and MUST align with Owner D's latest `I-20` forget watermark. ; Gate ID=`GATE-CTX-REC-04` | Target Requirement=`G35-O-06` | Falsifiable Acceptance Criterion=When any partition in `IndexWatermarkVector` lags behind the requested baseline, index absence MUST NOT be treated as deletion and MUST route to `DEGRADED_DIRECT_AUTHORITY_VERIFY` or `STALE_RECONCILE_REQUIRED`. ; Gate ID=`GATE-CTX-REC-05` | Target Requirement=`G35-O-10` (`I-10`/`I-18`) | Falsifiable Acceptance Criterion=`PartialApplied` MUST enforce `promotion_locked = true` and MUST NOT transition to `FullApplied`; `Applied` remains distinct from comprehension. ; Gate ID=`GATE-CTX-REC-06` | Target Requirement=`I-23`/`I-24` Parity | Falsifiable Acceptance Criterion=Preserves `I-09/I-10/I-11/I-17/I-18/I-20` verbatim with 1:1 EN/ZH mirror parity, zero `crates/**` changes, and zero new invariants.

## 7. `05 -> 06` Freshness Lag & `CP-6` Handoff Wiring (`#4463`)

- **Mandatory `SR24-03` Joint Dual-Lag & Watermark-Basis Guard (`I-15`):** Owner G reconciliation and context assembly MUST consume Owner F's `cursor_lag_commits`, `estimated_lag_ms` (wall-clock estimate only; MUST NOT substitute for logical commit ordering), and `watermark_lag_basis` (`CONTIGUOUS_PREFIX_EXACT | UNVERIFIED_NON_CONTIGUOUS`). Whenever **`cursor_lag_commits > 0` OR `watermark_lag_basis != CONTIGUOUS_PREFIX_EXACT`** (including `UNVERIFIED_NON_CONTIGUOUS` even when `cursor_lag_commits == 0`), emitting or promoting `completeness_verdict = COMPLETE` is **STRICTLY FORBIDDEN**: absent a higher-severity `STRICT`/`P0` fail-closed error, the verdict MUST emit **`PARTIAL_STALE_WATERMARK`** (routing fail-closed to `DEGRADED_DIRECT_AUTHORITY_VERIFY` or `STALE_RECONCILE_REQUIRED` with `promotion_locked = true` when mapped to `PartialApplied`), and any internal attempt to emit `COMPLETE` under either condition MUST fail closed with `ERR_RT_ENVELOPE_INVARIANT_VIOLATION`.
- **`CP-6` `VerifiedHandoffReceipt` (`SR20-03`):** Context reconciliation MUST verify `CP-6` `VerifiedHandoffReceipt` bound to the active `CheckpointAuthorityEnvelope` before advancing sufficiency or admitting retrieved candidates into an authoritative `ContextVersion`.
