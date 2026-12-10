---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: design-specification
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
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/surgical-compaction-fidelity-and-context-writer-contention-contract.md"
    en: null
    zh-CN: "docs/zh-CN/06-memory-context/surgical-compaction-fidelity-and-context-writer-contention-contract.md"
---
- Source: [`06-memory-context/surgical-compaction-fidelity-and-context-writer-contention-contract.md`](../../../06-memory-context/surgical-compaction-fidelity-and-context-writer-contention-contract.md)
- Source revision: af6fdf3d06c7fbb037c14fe55374a70459fe736e

# Surgical Compaction Fidelity, NoOp/Duplicate-Add Algebra & Context-Writer Contention Contract (`CM16-04`)

- **Tracking Issue**: `#3493` (`CM16-04`)
- **Stage 1 Zero-Collision Delivery**: Standalone memory-context contract closing compaction fidelity, duplicate/self-canceling edit algebra, and `§14.7.3` single-writer lease contention gaps in `06-memory-context/context-edit-operations.md` and `06-memory-context/context-versioning.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Invariants**: `I-06`, `I-07`, `I-14`, `I-15`, `I-16`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner G`; Co-reviewers `Owner D`, `Owner F`, `Owner H`.

## 1. `SurgicalCompactionFidelityContract`

- **Mandatory `preservation_envelope` (Separate from Advisory `summary_text`)**:
  - `source_canonical_version_refs[]` (`I-07` non-authority provenance)
  - `epistemic_class` lattice: `HYPOTHESIS < PLAN < ASSERTION < VERIFIED_OUTCOME` with `MIN_LATTICE` non-promotion ceiling (`I-06`)
  - `conflict_sets[]`: MUST preserve all active branches (`>= 2` per active conflict, `I-14`)
  - `valid_time_interval`, `event_time_bounds`, `record_time_watermark` (`I-15`)
  - `uncertainty_band`
- **Deterministic Pre-Commit Validator**: $O(|S|+|C|)$ validator fails closed with `COMPACTION_VALIDATION_FAILED` (`CONFLICT_BRANCH_DROPPED | EPISTEMIC_CLASS_PROMOTED | TEMPORAL_QUALIFIER_STRIPPED | UNCERTAINTY_BAND_COLLAPSED | PROVENANCE_REF_MISSING`).

## 2. `NoOpAndDuplicateAddAlgebra`

- **Canonical Equivalence Key**: $K(e) = (\text{canonical\_ref}, \text{canonical\_version\_id}, \text{render\_profile\_id}, \text{scope\_projection\_digest})$.
- **Zero-Churn Idempotency (`I-16`)**: Intra-batch deduplication, base-state duplicate `Add`, and self-canceling `Add+Remove` batches MUST emit `NO_OP_UNCHANGED` with `delta_context_version == 0` while persisting the `(principal, context_id, operation_family, caller_key)` idempotency ledger.

## 3. `ContextWriterContentionAndLeaseWaitContract` (`§14.7.3`)

- **Priority Lanes & Anti-Starvation**: 2 priority lanes (`P0_RECONCILIATION` for `Forget`/revocation vs `P1_STANDARD`), bounded by `max_consecutive_p0_grants [TO_VALIDATE]` and `p1_aging_threshold_ms [TO_VALIDATE]` (`I-22`).
- **Off-Lease Heavy `COMPACT` with Optimistic CAS**: Heavy `COMPACT` executes strictly outside the writer lease and commits via optimistic base-version CAS; stale base versions abort cleanly with zero partial mutation.
- **Bounded Full-Jitter Backoff**: Full-Jitter exponential backoff bounded by finite `max_wait_duration_ms [TO_VALIDATE]` and `retry_budget [TO_VALIDATE]`; timeout fails closed with `LEASE_WAIT_TIMEOUT` and `idempotency_key_consumed: false`.

## 4. Falsifiable Conformance Gates (`GATE-CM16-04-01`..`06`)

1. **`GATE-CM16-04-01`**: Compaction dropping any active conflict branch or promoting `epistemic_class` above `MIN_LATTICE` fails pre-commit validation (`I-06`, `I-14`).
2. **`GATE-CM16-04-02`**: Compaction stripping `valid_time_interval`/`event_time_bounds`/`record_time_watermark` or `source_canonical_version_refs[]` fails pre-commit validation (`I-07`, `I-15`).
3. **`GATE-CM16-04-03`**: Duplicate `Add` or self-canceling `Add+Remove` returns `NO_OP_UNCHANGED` with `delta_context_version == 0` while persisting the idempotency ledger (`I-16`).
4. **`GATE-CM16-04-04`**: Heavy `COMPACT` holding a writer lease during summarization fails conformance; CAS conflict on stale base version aborts cleanly without partial mutation.
5. **`GATE-CM16-04-05`**: Contention tests verify `P0_RECONCILIATION` preempts `P1_STANDARD` without starving `P1` past `p1_aging_threshold_ms`, and `LEASE_WAIT_TIMEOUT` sets `idempotency_key_consumed: false`.
6. **`GATE-CM16-04-06`**: Numeric backoff/aging ceilings remain `[TO_VALIDATE]` (`I-22`) and all 3 bilingual files ship with 1:1 parity (`I-23`/`I-24`).
