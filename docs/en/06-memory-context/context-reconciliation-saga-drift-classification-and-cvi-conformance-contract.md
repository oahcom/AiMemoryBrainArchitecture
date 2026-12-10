# Context Reconciliation Resumable Saga, 11-Class Drift Matrix, G-CON-01..07, and CVI-01..08 Contract (CM19-05)

- Source: [`06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md`](../../../06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md)
- Source revision: 8287fd4a84ef53cd553b434f277f328f31a9feaf

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3765` (`CM19-05`, Owner G; co-sign Owners D/F/H/I).
- **Stage 1 Scope**: Formalizes the 11-class entry drift compensation matrix, resumable CAS-rebase reconciliation Saga with `G-CON-01..07` race linearization, and `CVI-01..08` declarative immutability conformance vectors.
- **Explicit Non-Overlap**: Does not duplicate `CM16-04` (`#3493`), `CM17-05` (`#3541`), `CM17-06` (`#3542`), or `CM18-05` (`#3660`). Stage 2 back-links update `06-memory-context/context-reconciliation.md` and `06-memory-context/context-version-immutability-decision.md`.
- **Governing Invariants**: `I-07`, `I-08`, `I-10`, `I-14`, `I-16`, `I-17`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: `max_cas_rebase_attempts`, backoff policy, fanout, and reconnect convergence bounds are tagged `[TO_VALIDATE]` (`I-22`).

## 2. `EntryDriftClassificationAndCompensationTable`
1. **Strict Total-Order Precedence (Lowest `priority_rank` Wins)**:
   - `Forgotten`(1) > `PermissionRevoked`(2) > `ScopeMismatch`(3) > `Retracted`(4) > `Unknown`(5) > `Expired`(6) > `ConflictChanged`(7) > `SourceUnavailable`(8) > `Superseded`(9) > `StaleRevision`(10) > `Valid`(11).
2. **Mandatory Compensation Semantics**:
   - `Forgotten`, `PermissionRevoked`, `ScopeMismatch`, and `Retracted` immediately write persistent `deny_tombstone`.
   - `ConflictChanged` enforces `DEFER_AND_PRESERVE_DISPUTE`, preserving all `competing_claim_refs[]` and provenance (silent single-winner overwrite forbidden, `I-14`).
   - `Unknown` enforces `BLOCK_FAIL_CLOSED`; Context `REMOVE` MUST NEVER trigger Canonical Forget (`I-07`/`I-08`).

## 3. `ResumableReconciliationSagaAndRaceLinearizationContract`
1. **Checkpoint Envelope & Irreversible Pivot**:
   - Binds composite idempotency key `(trigger_id, scope_ref, target_watermark_vector, payload_hash)` with strictly typed authority cursors (never collapsed into a single integer).
   - `STAGE_3_TOMBSTONE_INSTALLED` is an irreversible forward-only pivot barrier: crash recovery in Steps 4..10 MUST reload persisted tombstones plus latest `D ForgetFenceCursor` and `I PermissionEpoch` and MUST NEVER resurrect tombstoned entries.
   - Rebase retries are bounded by `max_cas_rebase_attempts [TO_VALIDATE]` and `cas_backoff_policy [TO_VALIDATE]`; exhaustion transitions to `BLOCKED_CAS_BUDGET_EXHAUSTED`.
2. **`G-CON-01..07` Race Linearization**:
   - Binds exact linearization points and winner predicates for all 7 races (`G-CON-01..07`); Forget (`G-CON-05`) and Permission Revocation (`G-CON-06`) strictly prevail before visibility transition or final commit, and CAS-failed rebases MUST re-pass D fence and I permission gates (`I-17`/`I-20`).

## 4. `CVI01To08ImmutabilityConformanceMatrix`
- Provides positive/negative declarative conformance vectors for `CV-IMM-01` (`CVI-01..08`), strictly isolating the immutable `ContextVersion` core from external mutable runtime state (`current_head_pointer`, delivery attempts, `Applied` proofs, health state, indexes/caches).
- Any in-place mutation of a committed `ContextVersion` or embedding of mutable delivery/`Applied` state fails closed with `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` / `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED`.

## 5. Fail-Closed Error Codes and Falsifiable Gates
- **Error Codes**: `ERR_CM19_FORGET_RESURRECTION_ATTEMPT`, `ERR_CM19_DISPUTED_CLAIM_SILENT_OVERWRITE`, `ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN`, `ERR_CM19_IDEMPOTENCY_KEY_REUSE`, `ERR_CM19_STALE_DELIVERY_TARGET`, `ERR_CM19_AUTH_EPOCH_STALE`, `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION`, `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED`.
- **Gates**:
  - `GATE-CM19-05-01`: Single- and multi-signal 11-class drift tests classify 100% by precedence table; zero silent `ConflictChanged` overwrite; `Unknown` 100% fail-closed.
  - `GATE-CM19-05-02`: Crash injection at any Step 4..10 after Step 3 tombstone installation produces zero tombstone resurrections.
  - `GATE-CM19-05-03`: Head CAS rebase bypassing D fence / I permission 100% rejected; exceeding `max_cas_rebase_attempts` transitions to `BLOCKED_CAS_BUDGET_EXHAUSTED`.
  - `GATE-CM19-05-04`: All 7 `G-CON-01..07` race vectors satisfy specified linearization winner predicates and error codes 100%.
  - `GATE-CM19-05-05`: `CVI-01..08` positive/negative vectors pass 100%; in-place version mutation or embedded delivery/`Applied` state 100% rejected.
  - `GATE-CM19-05-06`: Bilingual `docs/{en,zh-CN}/` mirror parity (`I-23`/`I-24`) and `[TO_VALIDATE]` fanout/retry/convergence parameters (`I-22`).
