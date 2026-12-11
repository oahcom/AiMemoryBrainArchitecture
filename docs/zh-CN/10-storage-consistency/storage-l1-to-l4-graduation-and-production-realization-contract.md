---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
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
    source: "10-storage-consistency/storage-l1-to-l4-graduation-and-production-realization-contract.md"
    en: "docs/en/10-storage-consistency/storage-l1-to-l4-graduation-and-production-realization-contract.md"
    zh-CN: null
---
- 源规范：[`10-storage-consistency/storage-l1-to-l4-graduation-and-production-realization-contract.md`](../../../10-storage-consistency/storage-l1-to-l4-graduation-and-production-realization-contract.md)
- 源版本：068551802244a8fafd38919508a75857decb6b3a

# 存储引擎 L1→L4 毕业证据包与 `B-DEC-011` 跨 Owner 签核门禁契约（`SR22-06`）

- **跟踪 Issue**：`#3529`（`SR22-06`）
- **Stage 1 零冲突交付**：独立存储一致性契约文件，闭合 `03-memory-brain/memory-brain-overview.md` 与 `13-engineering-decisions/decision-register.md` 中的 L1/L4 能力分界与 `B-DEC-011` 毕业门禁缺口（Stage 2 回链待重叠在途 PR 合入后执行）。
- **不变量与决策**：`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`；`B-DEC-011`。
- **Owner 归属**：主责 `Owner G`；联合会签 `Owner D`、`Owner B`、`Owner I`、`Owner A`（严格使用规范 `Owner A`–`I`，严禁虚构第 10 个 `Storage` Owner）。

## 1. `L1ToL4CapabilityGapMatrix`（8 维诚实分界）

Phase 1 单机参考实现（嵌入式事务存储）在全部 8 个生产维度均显式标注为 `PROVEN_LOCAL_ONLY`，对 L4 生产承诺默认标注 `UNVERIFIED_FOR_L4`：

1. `production_g_linearization`（`PROVEN_LOCAL_ONLY` / `UNVERIFIED_FOR_L4`）
2. `distributed_restore_fencing`（`PROVEN_LOCAL_ONLY` / `UNVERIFIED_FOR_L4`）
3. `live_owner_authority_resolution`（`PROVEN_LOCAL_ONLY` / `UNVERIFIED_FOR_L4`）
4. `cryptographic_trust_roots`（`PROVEN_LOCAL_ONLY` / `UNVERIFIED_FOR_L4`）
5. `provider_evidence_truth`（`PROVEN_LOCAL_ONLY` / `UNVERIFIED_FOR_L4`）
6. `coc_quorum_durability`（`PROVEN_LOCAL_ONLY` / `UNVERIFIED_FOR_L4`）
7. `same_gid_crash_recovery`（`PROVEN_LOCAL_ONLY` / `UNVERIFIED_FOR_L4`）
8. `idempotent_at_least_once_vs_exactly_once_honesty`（`PROVEN_LOCAL_ONLY` / `UNVERIFIED_FOR_L4`；杜绝伪 Exactly-Once 宣称）

## 2. `L4GraduationEvidenceBundle`（机器可验 Schema）

- **必填字段**：
  - `bundle_id`、`target_commit_sha`、`l4_engine_profile`、`schema_hash`、`fencing_impl_hash`
  - **4 项独立证明摘要（`*_sha256`）**：
    1. `linearizability_fault_injection_proof_sha256`
    2. `distributed_restore_fencing_proof_sha256`
    3. `quorum_durability_crash_recovery_proof_sha256`
    4. `cryptographic_trust_root_provider_evidence_proof_sha256`
  - `dimension_verdicts`：覆盖第 1 节全部 8 维的逐项裁决字典（`PASS | FAIL | UNVERIFIED_FOR_L4`）
  - `status`：`L1_REFERENCE_ONLY | L4_CANDIDATE_UNDER_AUDIT | L4_GRADUATED_APPROVED`
- **失败封闭准入**：缺失任一 `*_sha256` 证明摘要或任一维度裁决非 `PASS` 时，MUST 阻断进入 `L4_GRADUATED_APPROVED`。

## 3. `BDec011CrossOwnerGraduationGate` 与自动漂移降级

- **五方原子联合签核**：强制要求 `Owner G`、`Owner D`、`Owner B`、`Owner I`、`Owner A` 五方原子会签，且满足 `distinct(signer_id) == 5` 防自批约束。
- **规范 Owner 上限**：存储职责归属 `Owner G`，严禁出现第 10 个 `Storage` Owner。
- **漂移自动降级**：`l4_engine_profile`、`schema_hash` 或 `fencing_impl_hash` 任一发生漂移时，`status` MUST 自动回落为 `L1_REFERENCE_ONLY`，直至重新完成证据包签核。

## 4. 可证伪验收门禁（`GATE-SR22-06-01`..`06`）

1. **`GATE-SR22-06-01`**：8 维能力矩阵逐项区隔 `PROVEN_LOCAL_ONLY` 与 `UNVERIFIED_FOR_L4`，杜绝伪 Exactly-Once 宣称。
2. **`GATE-SR22-06-02`**：`L4GraduationEvidenceBundle` 缺失任一 `*_sha256` 证明摘要或任一维度非 `PASS` 时禁止进入 `L4_GRADUATED_APPROVED`。
3. **`GATE-SR22-06-03`**：五方签核不满足 `Owner {G, D, B, I, A}` 且 `distinct(signer_id) == 5` 时 fail-closed 拒绝。
4. **`GATE-SR22-06-04`**：契约中零非规范 Owner 名称（严格 `Owner A`–`I`）。
5. **`GATE-SR22-06-05`**：引擎、Schema 或围栏哈希漂移注入必触发自动降级至 `L1_REFERENCE_ONLY`。
6. **`GATE-SR22-06-06`**：英文/中文双语镜像与 Stage 1 零写冲突检查 100% 通过（`I-23`/`I-24`）。
