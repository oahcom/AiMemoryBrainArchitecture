---
document_metadata:
  domain: memory-context
  role: design-specification
  steward: "Owner G (Primary, Storage/Context); Owner D/F/H/I (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-460/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate architecture contract for Issue #3765 (CM19-05); Owner adjudication and runtime verification pending (Root blob 3db5dc71453e2105a164729282e9f71806325f80)."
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
    canonical_status: Non-Canonical
    canonical_scope: "context-reconciliation-saga-drift-classification-and-cvi-conformance-contract"
    canonical_scope_id: "memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract"
    canonical_scope_keywords:
      - "cm19-05"
      - "context-reconciliation"
      - "drift-matrix"
      - "cvi-01-08"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md"
    zh-CN: "docs/zh-CN/06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md"
---

# Context Reconciliation Resumable Saga, 11-Class Drift Matrix, G-CON-01..07 and CVI-01..08 Contract

- Source: [Normative source specification](../../../06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md)
- Source revision: 3db5dc71453e2105a164729282e9f71806325f80
- Owner: Owner G (Primary, Storage/Context); Owner D/F/H/I (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3765` (`CM19-05`); invariants `I-07`, `I-08`, `I-10`, `I-14`, `I-16`, `I-17`, `I-20`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `06-memory-context/context-reconciliation.md`, `06-memory-context/context-version-immutability-decision.md`.

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This Stage 1 pure-architecture contract closes the `CM19-05` normative gaps for Issue `#3765` on baseline `origin/release/2026-12-10 @ acf223d17` (invariants `I-07`, `I-08`, `I-10`, `I-14`, `I-16`, `I-17`, `I-20`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and does not modify runtime code (`rust-impl-out-of-scope`) or contested upstream files touched by concurrent open PRs.

- **Non-overlap boundary**: Does not duplicate CM16-04 (#3493 surgical compaction & NoOp algebra), CM17-05 (#3541 sub-mode coverage/budget), CM17-06 (#3542 watermark reconnect & scope proof), or CM18-05 (#3660 incremental retention & snapshot hashing). Focuses exclusively on the 11-class entry drift compensation matrix, resumable CAS-Rebase reconciliation Saga + G-CON-01..07 race linearizations, and declarative CVI-01..08 conformance test vectors.

### 1.1 Exact Baseline Gap Anchors

- `06-memory-context/context-reconciliation.md` §4 L50–L52 (11-class drift & CAS recompute prose only), §6 L86 (resumable Saga idempotency key lacks checkpoint envelope), §7 L96–L97 (`TO_VALIDATE` / `OPEN`), §9.3 L190–L209 (`G-CON-01..07` lack linearization-point predicates and error codes), §9.4 L211–L236 (`G-CF-01..20` `NOT RUN`).
- `06-memory-context/context-version-immutability-decision.md` L51–L94 (`CV-IMM-01` / `CVI-01..08` single-line review criteria only; `#1144` and `#1151` remain `OPEN`/`Unverified`).

## 2. Production Failure Modes Prevented

1. **FM-01 (Silent overwrite of `ConflictChanged` disputed claims)**: Reconciler replaces conflicting entries with a single preferred claim, erasing the disputed side and provenance or mutating Canonical winner (violates `I-14`/`I-07`).
2. **FM-02 (Saga crash retry resurrecting tombstoned entries)**: Crash after Step 3 tombstone write followed by recovery replaying stale input without reloading persisted tombstones and latest `D ForgetFenceCursor`/`I PermissionEpoch` resurrects tombstones (violates `I-16`/`I-20`).
3. **FM-03 (CAS Head race silently dropping concurrent Forget)**: Normal update and Forget race on `v7 -> v8`; blind rebase after CAS failure without re-passing `D` fence and `I` permission gate drops Forget (violates `I-17`/`I-20`/`G-CON-04..05`).
4. **FM-04 (In-place mutation of committed `ContextVersion` for delivery/`Applied` state)**: Corrupts snapshot digest consistency and conflates G versions with H/C delivery proofs (violates `CVI-01`/`CVI-05`/`I-10`/`I-17`).

## 3. Normative Field-Level Contracts

### 3.1 `EntryDriftClassificationAndCompensationTable`

Deterministic exclusive priority ranking (lowest `priority_rank` wins): `Forgotten`(1) > `PermissionRevoked`(2) > `ScopeMismatch`(3) > `Retracted`(4) > `Unknown`(5) > `Expired`(6) > `ConflictChanged`(7) > `SourceUnavailable`(8) > `Superseded`(9) > `StaleRevision`(10) > `Valid`(11).

`Forgotten`/`PermissionRevoked`/`ScopeMismatch`/`Retracted` MUST immediately write persistent `deny_tombstone`; `ConflictChanged` MUST execute `DEFER_AND_PRESERVE_DISPUTE` preserving all `competing_claim_refs[]` and provenance (single-side replacement MUST NOT occur, `I-14`); `Unknown` MUST execute `BLOCK_FAIL_CLOSED`; Context `REMOVE` MUST NOT trigger Canonical Forget (`I-07`/`I-08`).

### 3.2 `ResumableReconciliationSagaAndRaceLinearizationContract`

The checkpoint envelope MUST bind composite idempotency key `(trigger_id, scope_ref, target_watermark_vector, payload_hash)` (keeping each authoritative cursor namespace separate; folding into a single integer MUST NOT occur); `STAGE_3_TOMBSTONE_INSTALLED` MUST be an irreversible safety pivot; `max_cas_rebase_attempts` and backoff policy are marked `[TO_VALIDATE]` (`I-22`), transitioning to `BLOCKED_CAS_BUDGET_EXHAUSTED` upon exhaustion.

All 7 race classes `G-CON-01..07` MUST bind exact linearization points and winning predicates, ensuring Forget (`G-CON-05`) and Permission Revocation (`G-CON-06`) always win before visibility transition or final reasoning commit.

### 3.3 `CVI01To08ImmutabilityConformanceMatrix`

Declarative positive/negative test vectors MUST cover `CV-IMM-01` (`CVI-01..08`), strictly isolating immutable version cores from external mutable runtime state (`current_head_pointer`, delivery attempts, `Applied` proofs, health state, indexes/caches).

Any attempt to mutate a committed `ContextVersion` in place MUST 100% trigger `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` or `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED`.

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

- **Canonical error codes**: `ERR_CM19_FORGET_RESURRECTION_ATTEMPT`, `ERR_CM19_DISPUTED_CLAIM_SILENT_OVERWRITE`, `ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN`, `ERR_CM19_IDEMPOTENCY_KEY_REUSE`, `ERR_CM19_STALE_DELIVERY_TARGET`, `ERR_CM19_AUTH_EPOCH_STALE`, `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION`, `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED`

1. **`GATE-CM19-05-01`**: 11-class single-signal and multi-signal overlay tests 100% classify deterministically by priority table; zero silent overwrite on ConflictChanged; Unknown 100% fail-closed.
2. **`GATE-CM19-05-02`**: Crash/retry injected at any point in Steps 4..10 after Step 3 tombstone write produces zero resurrection of tombstoned entries.
3. **`GATE-CM19-05-03`**: Concurrent update vs Forget/Revocation racing Head CAS 100% rejects rebases without D-fence/I-auth revalidation; exceeding max_cas_rebase_attempts transitions to BLOCKED_CAS_BUDGET_EXHAUSTED.
4. **`GATE-CM19-05-04`**: All 7 race injection vectors G-CON-01..07 100% satisfy specified linearization winning predicates and rejection error codes.
5. **`GATE-CM19-05-05`**: CVI-01..08 positive/negative vectors 100% pass; any in-place mutation of committed version or embedded delivery/Applied state 100% fails.
6. **`GATE-CM19-05-06`**: Stage 1 spec & docs/{en,zh-CN}/ mirrors satisfy I-23/I-24; fanout/retry/reconnect parameters marked [TO_VALIDATE] per I-22.

## 5. External Authoritative References

- [Garcia-Molina & Salem, Sagas (SIGMOD 1987)](https://dl.acm.org/doi/10.1145/38713.38742)
- [Kubernetes Controllers](https://kubernetes.io/docs/concepts/architecture/controller/)
- [Kubernetes API Concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/)
- [Pat Helland, Idempotence Is Not a Medical Condition (ACM Queue 2012)](https://queue.acm.org/detail.cfm?id=2187821)
- [Temporal Durable Execution](https://docs.temporal.io/durable-execution)
- [D'Osualdo et al., POPL 2023](https://dl.acm.org/doi/pdf/10.1145/3571219)
