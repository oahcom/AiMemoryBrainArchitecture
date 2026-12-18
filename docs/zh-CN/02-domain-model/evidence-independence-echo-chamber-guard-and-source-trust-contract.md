---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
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
    source: "02-domain-model/evidence-independence-echo-chamber-guard-and-source-trust-contract.md"
    en: "docs/en/02-domain-model/evidence-independence-echo-chamber-guard-and-source-trust-contract.md"
    zh-CN: null
---
- 源规范：[`02-domain-model/evidence-independence-echo-chamber-guard-and-source-trust-contract.md`](../../../02-domain-model/evidence-independence-echo-chamber-guard-and-source-trust-contract.md)
- 源版本：b9b21b833a577d841802758c43b78b149c19d7f4

# 证据独立性、回音室反膨胀守卫与信源信任衰减契约（`CM17-02`）

- **跟踪 Issue**：`#3538`（`CM17-02`，闭合 `13-engineering-decisions/decision-register.md` 中的 `B-DEC-005`）
- **Stage 1 零冲突交付**：独立领域模型契约文件，闭合 `02-domain-model/relationships-and-provenance.md`、`02-domain-model/epistemic-and-temporal-semantics.md` 与 `13-engineering-decisions/decision-register.md` 中的 `B-DEC-005` 及 `TO_VALIDATE` 缺口（Stage 2 回链待重叠在途 PR 合入后执行）。
- **零重叠边界**：溯源 DAG 环检测、拓扑排序与谱系压缩严格委托给 `CM15-02 (#3418)`。
- **不变量**：`I-04`、`I-05`、`I-20`、`I-22`、`I-23`、`I-24`。
- **Owner 归属**：主责 `Owner B`；会签 `Owner D`、`Owner E`、`Owner F`、`Owner I`。

## 1. `SourceEvidenceEdgeIdentityGranularityContract`（`B-DEC-005`）

定义三类独立一等身份类型，强制采用 UUIDv7 主 ID 与确定性 SHA256 去重键：

- **`SourceRef`**：`source_id`（UUIDv7）、`source_origin_class`（`EXTERNAL_HUMAN | EXTERNAL_SYSTEM | INTERNAL_AGENT_RECALL | DERIVED_COMPILER`）、`source_dedup_key`（SHA256）。
- **`EvidenceRecordRef`**：`evidence_record_id`（UUIDv7）、`bound_source_id`、`evidence_dedup_key`（SHA256）、`captured_at_utc`。
- **`ProvenanceEdgeRef`**：`provenance_edge_id`（UUIDv7）、`from_node_id`、`to_node_id`、`activity_id`、`edge_dedup_key`（SHA256）、`upstream_dag_policy_ref: "CM15-02 (#3418)"`。

## 2. `EvidenceIndependenceAndEchoChamberAntiInflationContract`

- **三类独立性分类法**：`INDEPENDENT_EXTERNAL_SOURCE | CORRELATED_SAME_ORIGIN | SELF_ECHO_DERIVED`。
- **根簇去重聚合**：佐证权重按共祖 `root_cluster_id` 聚合而非原始证据条数；受 `correlated_cluster_discount_alpha [TO_VALIDATE]`、`max_cluster_cumulative_weight [TO_VALIDATE]` 与 `min_independent_clusters_for_verified [TO_VALIDATE]` 约束。
- **硬自回音守卫与 `UNKNOWN` 谱系 Fail-Closed（继承 `relationships-and-provenance.md`）**：任何归类为 `SELF_ECHO_DERIVED`（如回溯至断言自身谱系的 `INTERNAL_AGENT_RECALL` 或 `DERIVED_COMPILER`）的证据，MUST 输出 `effective_confidence_delta == 0.0` 与 `echo_guard_verdict == BLOCK_SELF_ECHO_INFLATION`。继承 `02-domain-model/relationships-and-provenance.md` 规范，凡不可验证或断裂的谱系 MUST Fail-Closed 判定为 `UNKNOWN`（`effective_confidence_delta == 0.0`，严禁晋升为独立支持）。

## 3. `SourceTrustDecayAndRubricCalibrationContract`

> **边界对齐（`02-domain-model/relationships-and-provenance.md:55`）**：`02-domain-model` 仅定义规范领域模型载体、字段不变量与撤销/量表元数据模式；运行时信任评分计算、指数衰减求值与校准权重执行均委托下游评分层完成。

- **半衰期指数信任衰减（下游参考公式与领域元数据）**：
  领域模型承载 `(T_base, T_floor, H(s), derivation_hop_discount)` 元数据字段（全部标注 `[TO_VALIDATE]`），供下游评分层求值：
  $$T_{\text{eff}}(s, t) = T_{\text{floor}} + (T_{\text{base}} - T_{\text{floor}}) \cdot 2^{-\Delta t / H(s)}$$
  并叠加多跳派生折减。
- **即时撤销与失陷降级**：Owner I 保留 `REVOKED` 或 `COMPROMISED` 来源撤销事件的唯一决策权威（`revocation_authority_event_id` 严格由 Owner I 签发，对齐 `02-domain-model/relationships-and-provenance.md:330` 与 `02-domain-model/core-entities.md:444-446`）；Owner D 消费并执行该事件，使下游有效信任立即归零并将单源支撑断言降级为 `UNVERIFIED_NEEDS_RECORROBORATION`。
- **四维证据强度量表载体**：领域模型承载 `(capture_fidelity_tier, freshness, effective_source_trust, independence_class)` 元数据字段，并将量表评分求值委托下游层执行，全部校准权重显式标注 `[TO_VALIDATE]`（`I-22`）。

## 4. 可证伪验收门禁（`GATE-CM17-02-01`..`06`）

1. **`GATE-CM17-02-01`**：`SourceRef`、`EvidenceRecordRef` 与 `ProvenanceEdgeRef` 强制使用独立 UUIDv7 ID 与确定性 SHA256 去重键（`B-DEC-005`）。
2. **`GATE-CM17-02-02`**：在递归召回/重提取循环中，`SELF_ECHO_DERIVED` 输入恒产生 `effective_confidence_delta == 0.0` 与 `BLOCK_SELF_ECHO_INFLATION`。
3. **`GATE-CM17-02-03`**：同源相关证据受 `max_cluster_cumulative_weight` 上限约束，单独无法满足 `min_independent_clusters_for_verified`。
4. **`GATE-CM17-02-04`**：由 Owner I 签发 `revocation_authority_event_id` 并由 Owner D 消费执行的 `REVOKED`/`COMPROMISED` 来源事件立即将下游有效信任归零，并将单源断言降级为 `UNVERIFIED_NEEDS_RECORROBORATION`。
5. **`GATE-CM17-02-05`**：与 `CM15-02 (#3418)` DAG 环检测/压缩逻辑零重叠；所有数值阈值标注 `[TO_VALIDATE]`（`I-22`）。
6. **`GATE-CM17-02-06`**：`docs/en/` 与 `docs/zh-CN/` 双语对等（`I-23`/`I-24`）及 Stage 1 零碰撞独立创建 100% 通过。
