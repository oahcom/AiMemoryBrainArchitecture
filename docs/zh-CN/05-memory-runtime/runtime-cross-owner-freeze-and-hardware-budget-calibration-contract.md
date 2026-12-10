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

# 运行时跨 Owner 冻结与硬件性能预算校准契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/runtime-cross-owner-freeze-and-hardware-budget-calibration-contract.md](../../../05-memory-runtime/runtime-cross-owner-freeze-and-hardware-budget-calibration-contract.md)
- Source revision: 14020ac12747a1c0c44ff0188d0ec14b1eeee3e1

## 1. 范围与规范性权威

本规范契约用于闭环 `SR21-03`（`I-13`、`I-20`、`I-22`、`I-23`、`I-24`），通过机器可校验的硬件/语料基准清单、强类型 `F <-> D/E/G/I` 跨 Owner 边界矩阵与 5-Owner 同 SHA 冻结协议，以及 `MR-OPEN-01..05` 1-to-1 退出判据，闭合 `MO-3`、`MO-5` 与 `MR-OPEN-01..05`。计划在 Stage-2 回链的锚点：`05-memory-runtime/runtime-overview.md`（L62、L129、L267-275、L321、L323）与 `05-memory-runtime/README.md`（L114-118）。

## 2. `DeclaredHardwareAndCorpusBenchmarkProfile`（闭合 `MO-3`，守 `I-22`）

1. 严格区分 **A 类 `NORMATIVE_METHODOLOGY`**（服务化档位强制开环到达调度、HdrHistogram `significant_value_digits >= 3` + 协同遗漏校正、严禁跨试验平均分位数、`>= 5` 轮随机化独立试验）与 **B 类 `TO_VALIDATE`**（所有依赖硬件/语料的 `p50/p95/p99_ms`、`target_qps`、`peak_vram_utilization_cap_pct`、`recall_at_k_max_delta`、`cross_trial_cv_max_pct`）。
2. 每次基准测试 MUST 声明 `hardware.gpu_envelope`（本地参考档 `LOCAL_12_16GB_VRAM`：`12 <= vram_gib <= 16`）、`storage_tier`、`dataset_sha256` 与 `container_image_digest`，并覆盖三档语料（`SMALL_LOCAL`、`MEDIUM_WORKSPACE`、`LARGE_MULTI_TENANT`）。
3. 在 `CLOSED_REFERENCE` 下从 `TO_VALIDATE -> DECIDED` 晋升 MUST 具备完整硬件/语料声明且满足 `0` 条 `I-13`/`I-20` 违例。

## 3. `CrossOwnerRuntimeBoundaryMatrix`（闭合 `MO-5`）与 5-Owner 同 SHA 冻结

全部跨 Owner 调用共用 `BoundaryHeader`（`contract_version`、`trace_id`、`tenant_id`、`scope_id`、`caller_owner`、`callee_owner`、`deadline_ms`、`idempotency_key`）：

| 边界 | 操作接口 | 规范性强制约束 |
| :--- | :--- | :--- |
| `F <-> D`（Brain） | `D.AcquireForgetFenceSnapshot`、`D.VerifyCanonicalItemStates` | 签发 `brain_commit_lsn` 与 `forget_fence_epoch`，严禁降级。 |
| `F <-> E`（Compiler） | `E.EmitProjectionDeltaBatch`、`F.AcknowledgeProjectionWatermark`、`E.GetCompiledArtifactManifest` | 严格界定 Owner E 为异步投影增量馈送方（非在线检索服务）；当 `compiled_forget_fence_epoch < required_forget_fence_epoch` 时强制回查 `D.VerifyCanonicalItemStates`；版本不兼容返回 `ERR_F_ARTIFACT_VERSION_MISMATCH`。 |
| `F <-> G`（Storage/Context） | 3a：`G.ReadPhysicalSegments`、`G.VerifyStorageCheckpoint`；3b：`F.ProduceRuntimeContextProposal -> G.AcknowledgeContextProposal` | `CORRUPT`/`MISSING`/跨 scope 强制中止；过期 `bound_permission_epoch`/`bound_forget_fence_epoch` 强制返回 `REJECTED`。 |
| `F <-> I`（Security） | `I.VerifyScopeAndPermissionEpoch` | 超时/`DENY` 严格 Fail-Closed；`REVOKE_AND_PURGE_CACHE` 立即驱逐工作集缓存。 |

- **5-Owner 同 SHA 原子冻结**：`PENDING -> ACCEPTED` 须满足 `D/E/F/G/I` 5-of-5 绑定完全一致的 `(freeze_commit_sha, contract_bundle_sha256)` 并由 `Owner A` 联签；任何契约变更自动重置回 `PENDING`。

## 4. `MROpenTraceabilityClosureSpec`（`MR-OPEN-01..05`）

`MR-OPEN-01..05` 逐项 1-to-1 映射至纯架构可验证退出判据：`MR-OPEN-01`（硬件/语料基准清单）、`MR-OPEN-02`（`F <-> E` 异步水位与 Owner D 回查）、`MR-OPEN-03`（`F <-> G/I` Fail-Closed 与存储段完整性）、`MR-OPEN-04`（`MO-5` 5-Owner 同 SHA 冻结法定人数）与 `MR-OPEN-05`（零 `I-13`/`I-20` 违例的 `TO_VALIDATE -> DECIDED` 晋升台账）。

## 5. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR21-03-01` | `I-22` 硬件/语料清单完整性与 `TO_VALIDATE` 诚实隔离校验（`MO-3`）。 |
| `GATE-SR21-03-02` | 开环调度、HdrHistogram 协同遗漏校正、`>= 5` 轮随机化与 `I-13`/`I-20` 零违例校验（`MO-3`）。 |
| `GATE-SR21-03-03` | 编译器投影水位滞后强制回查 Owner D 与 `Owner E` 非在线检索角色约束（`MR-OPEN-02`）。 |
| `GATE-SR21-03-04` | `F <-> G/I` 作用域隔离、存储段完整性校验、Fail-Closed 与过期纪元拒收（`MR-OPEN-03`）。 |
| `GATE-SR21-03-05` | 5-Owner（`D/E/F/G/I`）+ `Owner A` 同 `(freeze_commit_sha, contract_bundle_sha256)` 原子法定人数校验（`MO-5`）。 |
| `GATE-SR21-03-06` | 纯架构边界与 `I-23`/`I-24` 双语镜像对等通过。 |
