---
document_metadata:
  steward: "Architecture Governance"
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
    canonical_scope: "Memory Runtime normative contract: runtime-cross-owner-freeze-and-hardware-budget-calibration-contract"
    canonical_scope_id: "memory-runtime/runtime-cross-owner-freeze-and-hardware-budget-calibration-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "runtime-cross-owner-freeze-and-hardware-budget-calibration-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/runtime-cross-owner-freeze-and-hardware-budget-calibration-contract.md"
---

# Runtime Cross-Owner Freeze and Hardware Performance Budget Calibration Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/runtime-cross-owner-freeze-and-hardware-budget-calibration-contract.md](../../../05-memory-runtime/runtime-cross-owner-freeze-and-hardware-budget-calibration-contract.md)
- Source revision: 58503d4258ab44df9b25c4de0f7b67bf9abc1b54

## 1. Scope and Normative Authority

This normative contract resolves `SR21-03` (`I-13`, `I-20`, `I-22`, `I-23`, `I-24`) by closing `MO-3`, `MO-5`, and `MR-OPEN-01..05` via a machine-verifiable hardware/corpus benchmark profile, a typed `F <-> D/E/G/I` cross-owner boundary matrix with 5-Owner atomic SHA freeze, and 1-to-1 `MR-OPEN` exit criteria. Planned Stage-2 back-link anchors: `05-memory-runtime/runtime-overview.md` (runtime freeze & hardware budget sections) and `05-memory-runtime/README.md` (index anchor).

## 2. `DeclaredHardwareAndCorpusBenchmarkProfile` (`MO-3`, `I-22`)

1. Strictly separate **Class A `NORMATIVE_METHODOLOGY`** (open-loop arrival scheduling for serving tiers, HdrHistogram `significant_value_digits >= 3` with coordinated-omission correction, ban averaging percentiles across trials, `>= 5` randomized independent trials) from **Class B `TO_VALIDATE`** (hardware/corpus-dependent `p50/p95/p99_ms`, `target_qps`, `peak_vram_utilization_cap_pct`, `recall_at_k_max_delta`, `cross_trial_cv_max_pct`).
2. Every benchmark run MUST declare `hardware.gpu_envelope` (local reference `LOCAL_12_16GB_VRAM`: `12 <= vram_gib <= 16`), `storage_tier`, `dataset_sha256`, and `container_image_digest` across three corpus tiers (`SMALL_LOCAL`, `MEDIUM_WORKSPACE`, `LARGE_MULTI_TENANT`).
3. Promoting `TO_VALIDATE -> DECIDED` under `CLOSED_REFERENCE` requires complete hardware/corpus declarations and `0` `I-13`/`I-20` violations.

## 3. `CrossOwnerRuntimeBoundaryMatrix` (`MO-5`) and 5-Owner SHA Freeze

All cross-owner calls share `BoundaryHeader` (`contract_version`, `trace_id`, `tenant_id`, `scope_id`, `caller_owner`, `callee_owner`, `deadline_ms`, `idempotency_key`):

| Boundary | Operations | Normative Enforcement |
| :--- | :--- | :--- |
| `F <-> D` (Brain) | `D.AcquireForgetFenceSnapshot`, `D.VerifyCanonicalItemStates` | Issues `brain_commit_lsn` and `forget_fence_epoch`; never downgraded. |
| `F <-> E` (Compiler) | `E.EmitProjectionDeltaBatch`, `F.AcknowledgeProjectionWatermark`, `E.GetCompiledArtifactManifest` | Owner E is strictly async projection feeder (never online retrieval service); lag `compiled_forget_fence_epoch < required_forget_fence_epoch` forces `D.VerifyCanonicalItemStates`; mismatch returns `ERR_F_ARTIFACT_VERSION_MISMATCH`. |
| `F <-> G` (Storage/Context) | 3a: `G.ReadPhysicalSegments`, `G.VerifyStorageCheckpoint`; 3b: `F.ProduceRuntimeContextProposal -> G.AcknowledgeContextProposal` | `CORRUPT`/`MISSING`/cross-scope aborts; stale `bound_permission_epoch`/`bound_forget_fence_epoch` returns `REJECTED`. |
| `F <-> I` (Security) | `I.VerifyScopeAndPermissionEpoch` | Timeout/`DENY` fails closed; `REVOKE_AND_PURGE_CACHE` immediately evicts working set. |

- **5-Owner Atomic Freeze**: `PENDING -> ACCEPTED` requires 5-of-5 (`D/E/F/G/I`) signatures bound to identical `(freeze_commit_sha, contract_bundle_sha256)` plus `Owner A` co-sign; any contract edit resets status to `PENDING`.

## 4. `MROpenTraceabilityClosureSpec` (`MR-OPEN-01..05`)

Each `MR-OPEN-01..05` item maps 1-to-1 to verifiable pure-architecture exit criteria: `MR-OPEN-01` (hardware/corpus benchmark profile), `MR-OPEN-02` (`F <-> E` async watermark & Owner D recheck), `MR-OPEN-03` (`F <-> G/I` fail-closed & segment integrity), `MR-OPEN-04` (`MO-5` 5-Owner same-SHA freeze quorum), and `MR-OPEN-05` (`TO_VALIDATE -> DECIDED` promotion ledger with 0 `I-13`/`I-20` violations).

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR21-03-01` | `I-22` hardware/corpus manifest completeness and honest `TO_VALIDATE` separation (`MO-3`). |
| `GATE-SR21-03-02` | Open-loop scheduling, HdrHistogram coordinated-omission correction, `>= 5` randomized trials, and `0` `I-13`/`I-20` violations (`MO-3`). |
| `GATE-SR21-03-03` | Compiler projection watermark lag forces Owner D recheck and enforces Owner E non-online-retrieval role (`MR-OPEN-02`). |
| `GATE-SR21-03-04` | `F <-> G/I` scope isolation, segment integrity verification, fail-closed auth, and stale-epoch rejection (`MR-OPEN-03`). |
| `GATE-SR21-03-05` | 5-Owner (`D/E/F/G/I`) + `Owner A` identical `(freeze_commit_sha, contract_bundle_sha256)` atomic quorum (`MO-5`). |
| `GATE-SR21-03-06` | Pure-architecture boundary and `I-23`/`I-24` bilingual parity pass. |
