---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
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
    source: "09-security-governance/silent-reinstatement-prevention-and-provenance-independence-contract.md"
    en: "docs/en/09-security-governance/silent-reinstatement-prevention-and-provenance-independence-contract.md"
    zh-CN: null
---

- Source: [Normative source specification](../../../09-security-governance/silent-reinstatement-prevention-and-provenance-independence-contract.md)
- Source revision: 46570dc9aabcc20f5e8d8690d9a9cf81b67bedf5

# 静默恢复防线与溯源独立性契约（SEC19-06）

## 1. 范围、权威性与零重叠边界
- **闭环目标**：本文件为 Stage 1 零碰撞规范契约，用于收敛 `DG-OPEN-02`、`TM-08` 与 `ADV-11`（阻断 `MO-2`），建立密码学溯源独立性与防静默恢复裁决机制，严格区分合法独立重新引入（`id_2 != id_1`）与静默恢复。
- **延后 Stage 2 回链**：合并后索引回链将对接 `09-security-governance/README.md`（`DG-OPEN-02` 章节）、`09-security-governance/threat-model-and-adversarial-test-plan.md`（`TM-08`、`ADV-11`）及 `09-security-governance/scope-and-revocation-policy.md`。
- **零重叠委托**：部分作用域防预言机与通用对抗测试框架委托给 `SEC17-05`（`#3500`）；域内回音室与信源信任评分委托给 `CM17-02`（`#3538`）。
- **责任人**：**Owner I**（主责）；会签方：**Owner D**、**Owner B**、**Owner E**、**Owner F**、**Owner G**、**Owner H**、**Owner A**。
- **不变量**：`I-04`、`I-05`、`I-13`、`I-15`、`I-16`、`I-20`、`I-22`（未校准阈值统一标注 `[TO_VALIDATE]`）、`I-23`、`I-24`。

## 2. 四类威胁面与覆盖执行路径
- **覆盖路径**：凡进入 `execution_path ∈ { LIVE_WRITE, BULK_IMPORT, SYNC_REPLAY, COMPILER_CONSOLIDATION }` 的写入，在持久化或索引可见前均 MUST 通过防静默恢复裁决。
- **四类威胁面**：
  - **T1（旧 ID 覆写 / 槽位复用）**：复用已墓碑化 `id_1` 或已吊销 `source_id`（`ERR_REINSTATE_ID_REUSE`）。
  - **T2（离线客户端重放与历史导出重导入 / 僵尸复活）**：重放过期客户端日志或重新导入遗忘前快照（`ERR_REINSTATE_STALE_REPLAY`、`ERR_REINSTATE_SNAPSHOT_ZOMBIE`）。
  - **T3（多跳溯源洗白）**：通过间接派生链（`id_1 -> mid_1 -> mid_2 -> id_2`）或成环图洗白污染祖先（`ERR_REINSTATE_TAINTED_ANCESTRY`、`ERR_REINSTATE_PROVENANCE_CYCLE`、`ERR_REINSTATE_UNVERIFIED_CHAIN`）。
  - **T4（改写 / 摘要编译器合并绕过）**：编译器或摘要器跨越推进中的 `ForgetFence` 写入改写记忆，或在命中抑制指纹时缺少新鲜独立证明（`ERR_REINSTATE_COMPILER_FENCE_BREACH`、`ERR_REINSTATE_FINGERPRINT_NO_PROOF`）。

## 3. `TombstoneNonReinstatementRecordV1`
- **必选字段**：`tombstone_id`、`tombstoned_memory_id`（`id_1` 永久禁止复用）、`tombstoned_source_ids[]`、`tenant_id`、`scope_id`、`forget_request_id`、`forget_committed_at`、单调 `forget_fence_epoch`、`fingerprint_suite: "KMAC256_TUPLEHASH_V1"`、`kms_key_version`、`salt_record_b64`（`256-bit [TO_VALIDATE]`）、`exact_canonical_fp`、可选 `structural_shingle_fps`（上限 `16 [TO_VALIDATE]`）、`retention_policy: "PERMANENT_SUPPRESSION"` 与 `record_mac`。
- **零明文与保留保证（`I-16`）**：记录内 MUST 不含任何明文字节或可逆嵌入向量；`PERMANENT_SUPPRESSION` 使其豁免常规存储压缩清理。

## 4. `IndependentReintroductionProofV1`
- **必选字段**：`candidate_memory_id`（`id_2 != id_1`）、未吊销 `new_source_event_id`、`acquisition_channel ∈ { LIVE_USER_INPUT, AUTHORIZED_LIVE_API, VERIFIED_EXTERNAL_WEBHOOK }`（严禁历史导出与无见证重放）、因果偏序（`reintroduction_observed_at > forget_committed_at` 且 `reintroduction_fence_epoch > forget_fence_epoch`）、`provenance_dag_ref`（`root_activity_id`、`root_agent_id`、`ancestor_node_ids[]`、`claimed_disjoint_from_tombstones: true`）以及 SLSA 风格 `attestation_envelope`（`attester_id`、`payload_digest_sha256`、短新鲜度窗口 `<= 300s [TO_VALIDATE]`、非对称签名）。
- **缺失或无效证明**：任何命中抑制指纹或缺少有效新鲜证明的候选写入均须失败关闭，返回 `ERR_REINSTATE_PROOF_MISSING_OR_INVALID` 或 `ERR_REINSTATE_FINGERPRINT_NO_PROOF`。

## 5. `ProvenanceGraphIndependenceVerdictV1` 与失败关闭裁决
- **裁决契约**：输出 `execution_path`、`decision ∈ { ALLOW_INDEPENDENT_REINTRODUCTION, DENY_SILENT_REINSTATEMENT }`（默认 `DENY_SILENT_REINSTATEMENT`）、有界 DAG 遍历（`max_dag_depth: 32 [TO_VALIDATE]`、`max_traversed_nodes: 1024 [TO_VALIDATE]`；越界或成环即失败关闭）以及精确错误码分类：`ERR_REINSTATE_ID_REUSE`、`ERR_REINSTATE_STALE_REPLAY`、`ERR_REINSTATE_SNAPSHOT_ZOMBIE`、`ERR_REINSTATE_TAINTED_ANCESTRY`、`ERR_REINSTATE_PROVENANCE_CYCLE`、`ERR_REINSTATE_UNVERIFIED_CHAIN`、`ERR_REINSTATE_PROOF_MISSING_OR_INVALID`、`ERR_REINSTATE_COMPILER_FENCE_BREACH`、`ERR_REINSTATE_FINGERPRINT_NO_PROOF`、`ERR_REINSTATE_DEPENDENCY_FAIL_CLOSED`。
- **依赖失败关闭（`I-13`、`I-20`）**：KMS、验签服务或抑制存储发生故障时，MUST 返回 `DENY_SILENT_REINSTATEMENT` 与 `ERR_REINSTATE_DEPENDENCY_FAIL_CLOSED`。

## 6. 可证伪验证门禁
- `GATE-SEC19-06-01`：T1 旧 ID 或已吊销 `source_id` 写入被拒绝并返回 `ERR_REINSTATE_ID_REUSE`。
- `GATE-SEC19-06-02`：T2 离线重放与遗忘前导出重导入被拒绝并返回 `ERR_REINSTATE_STALE_REPLAY` / `ERR_REINSTATE_SNAPSHOT_ZOMBIE`。
- `GATE-SEC19-06-03`：T3 3+ 跳溯源洗白链或成环 DAG 被拒绝并返回 `ERR_REINSTATE_TAINTED_ANCESTRY` / `ERR_REINSTATE_PROVENANCE_CYCLE`。
- `GATE-SEC19-06-04`：T4 合并中途围栏推进或无证明改写被拒绝并返回 `ERR_REINSTATE_COMPILER_FENCE_BREACH` / `ERR_REINSTATE_FINGERPRINT_NO_PROOF`。
- `GATE-SEC19-06-05`：携带有效 `IndependentReintroductionProofV1` 且 `id_2 != id_1` 的合法 `LIVE_USER_INPUT` 返回 `ALLOW_INDEPENDENT_REINTRODUCTION`，且 `TombstoneNonReinstatementRecordV1` 明文字节数为 `0`。
- `GATE-SEC19-06-06`：KMS 或抑制存储中断返回 `ERR_REINSTATE_DEPENDENCY_FAIL_CLOSED`，且中英双语一致（`I-23`/`I-24`）通过。
