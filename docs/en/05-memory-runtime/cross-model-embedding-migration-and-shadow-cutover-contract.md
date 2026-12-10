---
document_metadata:
  steward: "F — Memory Runtime"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: cross-model-embedding-migration-and-shadow-cutover-contract"
    canonical_scope_id: "memory-runtime/cross-model-embedding-migration-and-shadow-cutover-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "cross-model-embedding-migration-and-shadow-cutover-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/cross-model-embedding-migration-and-shadow-cutover-contract.md"
---

# Cross-Model Embedding Migration and Shadow Cutover Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/cross-model-embedding-migration-and-shadow-cutover-contract.md](../../../05-memory-runtime/cross-model-embedding-migration-and-shadow-cutover-contract.md)
- Source revision: 1165f42c0b0e5f8ca07e4382993a9b223bfae3e9

## 1. Scope and Normative Authority

This normative contract resolves `SR18-03` by defining immutable vector space identity, five-phase shadow backfill and cutover orchestration, dual-index forget penetration fencing, and golden-set validation/rollback gates. Planned Stage-2 back-link anchor: `05-memory-runtime/retrieval-engine.md` (L55, L62, L73).

## 2. Immutable Embedding Space Identity

1. Every vector index and vector record MUST bind to an immutable 5-tuple:
   `EmbeddingSpaceIdentity = (model_id, model_version_digest, dimension, distance_metric, quantization_profile)`.
2. Mixing vectors with different `EmbeddingSpaceIdentity` tuples inside the same index partition is strictly prohibited.
3. Direct raw similarity score comparison or cross-space ranking fusion across distinct `EmbeddingSpaceIdentity` spaces is strictly prohibited.

## 3. Five-Phase Migration State Machine (`I-01`, `I-16`)

Migration MUST proceed strictly through the five-state `EmbeddingMigrationState` machine with persistent `backfill_cursor`, bounded `resource_quota`, and `canonical_version` CAS guarding every shadow write:

1. `PREPARING_SHADOW`: Provision isolated shadow index bound to target `EmbeddingSpaceIdentity`; initialize `backfill_cursor` and `shadow_forget_watermark`.
2. `DUAL_WRITE_BACKFILL`: Route new canonical writes to both active and shadow spaces while background backfill scans historical canonical records under `resource_quota` without starving online recall; stale backfill versions MUST lose to newer `canonical_version` via CAS.
3. `SHADOW_VALIDATION`: Evaluate golden query suite against shadow index before any live traffic switch.
4. `ATOMIC_ALIAS_CUTOVER`: Atomically swap active read alias to the validated shadow space and start Reverse Dual-Write for rollback safety.
5. `DRAIN_AND_RETIRE_OLD`: Maintain the retired space during `rollback_grace_window_hours` (`24h-72h`) with Reverse Dual-Write active, then drain and reclaim storage after grace expiry.

## 4. Dual-Index Forget Penetration Fence (`I-13`, `I-20`)

1. All forget, tombstone, and scope revocation operations MUST dual-write to both active and shadow indexes under `ForgetPenetrationFence`.
2. Backfill workers MUST enforce 100% anti-resurrection skipping: any record covered by a forget tombstone or revoked scope MUST never be inserted into the shadow index.
3. Hard cutover precondition: `ATOMIC_ALIAS_CUTOVER` is blocked fail-closed unless `shadow_forget_watermark >= active_forget_watermark`.

## 5. Golden Validation, Quantization Regression, and Rollback (`I-22`)

1. `SHADOW_VALIDATION` MUST verify golden-set `Recall@10`, `nDCG@10`, and P99 query latency—explicitly catching `halfvec` or quantization profile regressions before cutover.
2. Cutover is executed strictly via atomic alias swap; partial uncoordinated index mixing is prohibited.
3. During `rollback_grace_window_hours` (`24h-72h`), Reverse Dual-Write MUST keep the prior space synchronized (including all new forgets) so emergency rollback restores service without resurrection or data loss.

## 6. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR-EMB-01` | Index admission rejects any vector whose 5-tuple `EmbeddingSpaceIdentity` mismatches index metadata and blocks raw cross-space similarity comparisons. |
| `GATE-SR-EMB-02` | `EmbeddingMigrationState` transitions strictly follow the 5-phase sequence with resumable `backfill_cursor` and `canonical_version` CAS. |
| `GATE-SR-EMB-03` | `ForgetPenetrationFence` dual-writes all forgets/revocations with 0% resurrection during `DUAL_WRITE_BACKFILL`. |
| `GATE-SR-EMB-04` | `ATOMIC_ALIAS_CUTOVER` fails closed whenever `shadow_forget_watermark < active_forget_watermark`. |
| `GATE-SR-EMB-05` | `SHADOW_VALIDATION` blocks cutover on `Recall@10`, `nDCG@10`, or P99 latency regression (including `halfvec`/quantization shifts). |
| `GATE-SR-EMB-06` | `DRAIN_AND_RETIRE_OLD` preserves `24h-72h` `rollback_grace_window_hours` with active Reverse Dual-Write and verified rollback safety. |
