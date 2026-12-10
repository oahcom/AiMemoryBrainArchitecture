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
    en: "docs/en/06-memory-context/surgical-compaction-fidelity-and-context-writer-contention-contract.md"
    zh-CN: null
---
- 源规范：[`06-memory-context/surgical-compaction-fidelity-and-context-writer-contention-contract.md`](../../../06-memory-context/surgical-compaction-fidelity-and-context-writer-contention-contract.md)
- 源版本：af6fdf3d06c7fbb037c14fe55374a70459fe736e

# 外科手术式压缩保真度、NoOp/重复添加代数与上下文写入争用契约（`CM16-04`）

- **跟踪 Issue**：`#3493`（`CM16-04`）
- **Stage 1 零冲突交付**：独立内存上下文契约文件，闭合 `06-memory-context/context-edit-operations.md` 与 `06-memory-context/context-versioning.md` 中的压缩保真度、重复/自抵消编辑代数与 `§14.7.3` 单写者租约争用缺口（Stage 2 回链待重叠在途 PR 合入后执行）。
- **不变量**：`I-06`、`I-07`、`I-14`、`I-15`、`I-16`、`I-22`、`I-23`、`I-24`。
- **Owner 归属**：主责 `Owner G`；协审 `Owner D`、`Owner F`、`Owner H`。

## 1. `SurgicalCompactionFidelityContract`

- **强制 `preservation_envelope`（与建议性 `summary_text` 严格分离）**：
  - `source_canonical_version_refs[]`（`I-07` 非权威溯源）
  - `epistemic_class` 格：`HYPOTHESIS < PLAN < ASSERTION < VERIFIED_OUTCOME`，强制 `MIN_LATTICE` 不提级上限（`I-06`）
  - `conflict_sets[]`：MUST 完整保留所有活跃冲突分支（每组活跃冲突 `>= 2` 分支，`I-14`）
  - `valid_time_interval`、`event_time_bounds`、`record_time_watermark`（`I-15`）
  - `uncertainty_band`
- **确定性提交前校验器**：$O(|S|+|C|)$ 校验器 fail-closed 拒绝并返回 `COMPACTION_VALIDATION_FAILED`（`CONFLICT_BRANCH_DROPPED | EPISTEMIC_CLASS_PROMOTED | TEMPORAL_QUALIFIER_STRIPPED | UNCERTAINTY_BAND_COLLAPSED | PROVENANCE_REF_MISSING`）。

## 2. `NoOpAndDuplicateAddAlgebra`

- **规范等价键**：$K(e) = (\text{canonical\_ref}, \text{canonical\_version\_id}, \text{render\_profile\_id}, \text{scope\_projection\_digest})$。
- **零版本抖动幂等（`I-16`）**：批内去重、基态重复 `Add` 与自抵消 `Add+Remove` 批操作 MUST 返回 `NO_OP_UNCHANGED` 且 `delta_context_version == 0`，同时持久化 `(principal, context_id, operation_family, caller_key)` 幂等账本。

## 3. `ContextWriterContentionAndLeaseWaitContract`（`§14.7.3`）

- **优先级通道与防饥饿**：双优先级通道（`P0_RECONCILIATION` 遗忘/撤销对账 vs `P1_STANDARD`），受 `max_consecutive_p0_grants [TO_VALIDATE]` 与 `p1_aging_threshold_ms [TO_VALIDATE]` 约束（`I-22`）。
- **租约外重型 `COMPACT` 与乐观 CAS**：重型 `COMPACT` 严格在写租约外执行，通过乐观基线版本 CAS 提交；陈旧基线冲突必须干净中止且零部分变更。
- **有界 Full-Jitter 退避**：采用受有限 `max_wait_duration_ms [TO_VALIDATE]` 与 `retry_budget [TO_VALIDATE]` 约束的 Full-Jitter 指数退避；超时 fail-closed 返回 `LEASE_WAIT_TIMEOUT` 且 `idempotency_key_consumed: false`。

## 4. 可证伪符合性门禁（`GATE-CM16-04-01`..`06`）

1. **`GATE-CM16-04-01`**：压缩丢弃任一活跃冲突分支或将 `epistemic_class` 提级至 `MIN_LATTICE` 以上时，提交前校验必败（`I-06`、`I-14`）。
2. **`GATE-CM16-04-02`**：压缩剥离 `valid_time_interval`/`event_time_bounds`/`record_time_watermark` 或 `source_canonical_version_refs[]` 时，提交前校验必败（`I-07`、`I-15`）。
3. **`GATE-CM16-04-03`**：重复 `Add` 或自抵消 `Add+Remove` 返回 `NO_OP_UNCHANGED` 且 `delta_context_version == 0`，同时记录幂等账本（`I-16`）。
4. **`GATE-CM16-04-04`**：重型 `COMPACT` 在摘要期间持有写租约则不符合性失败；陈旧基线 CAS 冲突干净中止且无部分写入。
5. **`GATE-CM16-04-05`**：争用测试验证 `P0_RECONCILIATION` 可抢占 `P1_STANDARD` 且不致 `P1` 饥饿超 `p1_aging_threshold_ms`，`LEASE_WAIT_TIMEOUT` 必置 `idempotency_key_consumed: false`。
6. **`GATE-CM16-04-06`**：数值退避/老化上限均标 `[TO_VALIDATE]`（`I-22`），3 份双语文件 1:1 对等交付（`I-23`/`I-24`）。
