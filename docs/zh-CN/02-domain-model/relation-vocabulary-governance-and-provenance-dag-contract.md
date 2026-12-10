---
document_metadata:
  steward: "Owner B"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md"
    en: "docs/en/02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md"
    zh-CN: null
---
# 关系词表治理与溯源 DAG 契约（CM18-01）

- 源规范：[`02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md`](../../../02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md)
- 源版本：c323a2fde81c64916512b3fbe94da3cd5db85ec6

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3655`（`CM18-01`、`INT-P1-06`，Owner B）。
- **Stage 1 范围**：定义关系词表注册治理、规范有向边存储与查询期逆向派生、以及溯源 DAG 无环性 fail-closed 强制执行的独立规范契约。
- **显式非重叠边界**：`B-DEC-005` 证据独立性、回音室反放大与佐证图加权归口 `CM17-02 (#3538)`。
- **约束不变量**：`I-04`、`I-05`、`I-13`、`I-14`、`I-20`、`I-22`、`I-23`、`I-24`。
- **校准规则**：所有未校准数值上限与时间窗口均标注 `[TO_VALIDATE]`。

## 2. RelationVocabularyRegistryContractV1
1. **版本与谓词语法**：
   - 词表模式遵循 SemVer `2.0.0`。
   - `predicate_id` 必须匹配 `^(core|ext\.[a-z0-9_]+):[a-z][a-z0-9_]{1,62}$`。
   - `graph_layer` 必须显式分类为 `PROVENANCE_LINEAGE` 或 `DOMAIN_RELATION`。
2. **生命周期与作用域隔离**：
   - 状态机：`CANDIDATE -> ACTIVE -> DEPRECATED -> RETIRED`。
   - 使用 `RETIRED` 或未注册谓词的写入必须 fail-closed 拒绝。`RETIRED` 谓词严禁重新激活或重新绑定到其他标识元组，同时历史边必须通过其不可变标识映射保持只读兼容可解析。
   - `cross_scope_policy` 默认为 `DENY_CROSS_SCOPE`（默认拒绝；跨租户边一律无条件禁止）。同租户跨 Scope 关系仅在谓词显式选择 `EXPLICIT_SHARED_AUTH_ONLY` 且携带显式共享授权凭证（`explicit_sharing_grant_ref`）与可验证双端授权证明时允许；授权缺失、过期或不可验证均须 fail-closed。
   - 互斥领域谓词声明共享的 `conflict_group_id`。
3. **治理上限**：
   - `min_deprecation_window_days`：`90 [TO_VALIDATE]`（`DEPRECATED -> RETIRED` 最短窗口）。
   - `max_extension_predicates_per_namespace`：`128 [TO_VALIDATE]`。

4. **规范身份兼容性**：
   - 既有不可变身份元组 `(registry_id, namespace, relation_type, semver)` 及两级命名空间 `aimba.core.rel/*` / `ext.<org>.<pack>/*` 继续作为权威身份。`registry_version` 仅版本化词表快照，不得替代每个关系自身的 `semver`。
   - `predicate_id` 必须符合 Issue 给定语法 `^(core|ext\.[a-z0-9_]+):[a-z][a-z0-9_]{1,62}$`。它是在固定词表快照中与完整身份元组一对一绑定的稳定查找键，不是替代身份，也不得通过有损命名空间规范化重建。扩展别名到 `ext.<org>.<pack>` 的绑定必须在快照中显式且不可变；缺失、歧义或冲突均须 fail-closed。
5. **方向与代数语义**：
   - `canonical_direction` 必须声明非空的 `source_types`、`target_types` 和 `forward_label`；写入前及逆向投影前均须校验实际两端节点类型。
   - `algebraic_properties` 必须声明 `symmetric`、`irreflexive`、`transitive` 和 `functional`。`PROVENANCE_LINEAGE` 强制 `symmetric=false`、`irreflexive=true`。`DOMAIN_RELATION` 可在其注册语义允许时形成环路。
   - 当 `symmetric=true` 时，`source_types` 与 `target_types` 必须是相等集合。`functional=true` 表示在相同 Scope 与重叠有效时间区间内，每个规范 source 至多对应一个 target；它不隐含逆向函数性。`transitive=true` 仅声明查询期逻辑蕴含，不得静默物化传递闭包边。
   - `conflict_group_id` 用于分组互斥谓词。冲突检测必须联合注册分组、规范端点身份、Scope 与重叠有效时间区间；冲突写入必须产生可审计结果，不得静默覆盖既有关系。

## 3. CanonicalDirectedEdgeAndInversePolicyV1
1. **规范单边存储**：
   - 默认模式为 `CANONICAL_SINGLE_EDGE`；反向查询通过逆向索引投影执行 `DERIVED_AT_QUERY_TIME`。
   - 对称谓词必须按 `source_ref.node_id < target_ref.node_id` 规范化方向。
2. **白名单物化边对**：
   - `PAIRED_MATERIALIZED_EDGE` 仅允许词表白名单谓词，且必须绑定同一 `atomic_tx_group_id` 与 `forget_cascade_coupled: true`，确保遗忘或墓碑化原子删除双向边。
   - 未经白名单批准的逆向边物化必须 fail-closed 拒绝。
3. **扇出上限**：
   - `max_derived_inverse_fanout`：`500 [TO_VALIDATE]`（单跳查询）。
4. **端点授权与 Scope 证明**：
   - 正向或逆向遍历前，读取方都必须同时获得两个端点引用及固定词表条目的授权。授权检查必须先于结果计数、扇出披露以及节点/边存在性差异的暴露。
   - 每次校验、写入或遍历操作都必须显式传入目标操作的 `predicate_id`（严禁省略）并与 `scope_isolation_proof.predicate_id` 无条件比对；`scope_isolation_proof` 必须绑定该精确 `predicate_id`、两个端点的租户与 Scope 引用，并携带双端授权决策的 `authorization_decision_ref`；逐谓词 `cross_scope_policy` 仅针对该绑定词表条目判定，严禁跨谓词继承或串用。跨租户边一律无条件拒绝。在默认 `DENY_CROSS_SCOPE` 下拒绝跨 Scope 关系边；在 `EXPLICIT_SHARED_AUTH_ONLY` 下，同租户跨 Scope 边还必须同时提供 `cross_scope_authorized: true`、`explicit_sharing_grant_ref` 以及受信任策略边界出具的 `explicit_sharing_grant_verification` 记录，显式绑定 `grant_ref`、`predicate_id`、`source_tenant_ref`、`target_tenant_ref`、`source_scope_ref`、`target_scope_ref`、受信任白名单签发方（`issuer_ref`）、当前调用主体（`principal_ref`）、`permitted_operation`、有效期（`issued_at_epoch_ms <= now < expires_at_epoch_ms`）、未吊销（`revocation_checked: true`、`revoked: false`）、决策新鲜度（`decision_freshness_verified: true`）以及覆盖上述全部绑定字段的可验证密码学证明（`attestation_mac`），确保授权记录无法被伪造或跨谓词、跨端点、跨主体重放。仅凭调用方提供的字符串引用与布尔值绝不构成自证授权。调用方拥有一端访问权不代表拥有另一端访问权；证明缺失、过期、已吊销或不可验证时，必须以 `ERR_REL_PROV_CROSS_TENANT_OR_SCOPE_DENIED` fail-closed。
   - **密码学证明协议（`cm18-grant-hmac-sha256-v1`）与签发方密钥生命周期**：`attestation_mac` 必须是对 `explicit_sharing_grant_verification` 除 `attestation_mac` 之外全部绑定字段（`attestation_protocol_version`、`decision_freshness_verified`、`expires_at_epoch_ms`、`grant_ref`、`issued_at_epoch_ms`、`issuer_ref`、`key_id`、`max_revocation_staleness_ms`、`permitted_operation`、`predicate_id`、`principal_ref`、`revocation_checked`、`revocation_checked_at_epoch_ms`、`revoked`、`source_scope_ref`、`source_tenant_ref`、`target_scope_ref`、`target_tenant_ref`）按 UTF-8 规范紧凑 JSON（`separators=(",", ":")`、`sort_keys=True`、`ensure_ascii=True`）序列化后计算的 64 位小写十六进制 `HMAC-SHA256` 摘要，并采用常量时间比较（`hmac.compare_digest`）校验。每个白名单 `issuer_ref` 严格绑定其专属的活跃 `key_id -> key_material` 集合（严禁跨签发方混用密钥）；生产密钥必须通过 KMS/密钥管理系统下发与轮换（生产环境严禁硬编码），已吊销或泄露的 `key_id` 必须立即 fail-closed 拒绝。
   - **吊销新鲜度与签发后吊销强制校验**：仅凭签发时的签名声明不足以证明使用期仍然有效。每次校验必须同时强制：（a）有界吊销新鲜度窗口（`issued_at_epoch_ms <= revocation_checked_at_epoch_ms <= now_epoch_ms` 且 `now_epoch_ms - revocation_checked_at_epoch_ms <= max_revocation_staleness_ms`，其中 `max_revocation_staleness_ms <= 60000`）；以及（b）使用期权威吊销状态实时内省（`grant_ref` 不得出现在权威已吊销授权集合中）；任何签发后被吊销的授权或过期陈旧的吊销检查均必须以 `ERR_REL_PROV_CROSS_TENANT_OR_SCOPE_DENIED` fail-closed。
   - 逆向视图是同一规范边的查询投影，不是第二个谓词或可独立变更的事实。对称边只存储一次，按字典序较小的 `node_id` 作为 source；当 `irreflexive=true` 时拒绝自环。

## 4. ProvenanceDagAcyclicityAndCycleGuardV1
1. **写时无环性（`STRICT_FAIL_CLOSED`）**：
   - 所有 `PROVENANCE_LINEAGE` 边在提交前必须满足 `parent.causal_epoch < child.causal_epoch` 并通过有界祖先可达性检查。
   - `max_provenance_dag_depth`：`32 [TO_VALIDATE]`。
   - `max_write_check_visited_nodes`：`10000 [TO_VALIDATE]`。
2. **读时与级联预算**：
   - `max_domain_traversal_depth`：`6 [TO_VALIDATE]`。
   - `max_forget_cascade_nodes`：`50000 [TO_VALIDATE]`。
3. **损坏环路隔离**：
   - 若在持久化溯源存储中观测到环路，遍历必须执行 `HALT_TRAVERSAL_AND_QUARANTINE_SUBGRAPH` 并返回 fail-closed 隔离错误，严禁静默截断。
4. **图层隔离与 Forget**：
   - `PROVENANCE_LINEAGE` 是有向无环图；`DOMAIN_RELATION` 环路不属于溯源环路。每个谓词或边必须且只能属于一个图层，禁止混合图层遍历。
   - Forget 依赖发现只能遍历有界的 `PROVENANCE_LINEAGE` 闭包，不得把 `DOMAIN_RELATION` 边当作因果血缘遍历。每次遍历都必须携带 `visited_set`；深度、访问节点数和级联预算均为硬上限，耗尽时必须 fail-closed，不得返回静默截断的闭包。
5. **并发写入线性化**：
   - 环路校验与边插入必须共享同一串行化边界（例如可串行化事务或图分区 CAS/epoch）。祖先可达性检查必须针对提交所扩展的同一线性化图状态；多个单独合法的并发写入不得共同形成环路。
   - 目标修订与所需溯源边集合必须原子提交，或通过事务 outbox 与明确的未发布/不完整状态提交。所需血缘缺失时，不得报告派生目标已完成。

## 5. 规范错误码
- `ERR_REL_PROV_UNREGISTERED_PREDICATE`：谓词 ID 未注册或格式非法。
- `ERR_REL_PROV_RETIRED_PREDICATE_WRITE`：尝试写入 `RETIRED` 谓词。
- `ERR_REL_PROV_DIRECTION_OR_TYPE_MISMATCH`：端点节点类型或对称规范序违规。
- `ERR_REL_PROV_UNAPPROVED_INVERSE_MATERIALIZATION`：白名单外尝试物化逆向边。
- `ERR_REL_PROV_PAIRED_EDGE_TX_MISMATCH`：成对物化边缺少一致 `atomic_tx_group_id` 或 `forget_cascade_coupled: true`。
- `ERR_REL_PROV_PROVENANCE_CYCLE_DETECTED`：写入违反 `parent.causal_epoch < child.causal_epoch` 或引入环路。
- `ERR_REL_PROV_DAG_DEPTH_OR_BUDGET_EXCEEDED`：超出深度、访问节点、扇出或遗忘级联预算。
- `ERR_REL_PROV_CROSS_TENANT_OR_SCOPE_DENIED`：边跨越租户或作用域边界（`DENY_CROSS_SCOPE`）。
- `ERR_REL_PROV_CORRUPTED_CYCLE_QUARANTINED`：检测到持久化溯源环路，子图已隔离。

## 6. 验证门禁
- `GATE-CM18-01-01`：词表 Schema 校验精确 `predicate_id` 语法、不可变身份绑定、SemVer 快照版本、生命周期枚举及 `DENY_CROSS_SCOPE`；未注册与 `RETIRED` 写入必须在词表语义边界 fail-closed。
- `GATE-CM18-01-02`：规范单边序（`source_ref.node_id < target_ref.node_id`）与查询期逆向派生测试。
- `GATE-CM18-01-03`：仅显式批准的谓词可使用 `PAIRED_MATERIALIZED_EDGE`；双向写入与 Forget 删除共享 `atomic_tx_group_id` 和 `forget_cascade_coupled=true`。
- `GATE-CM18-01-04`：溯源写时 `STRICT_FAIL_CLOSED`、无自环/祖先环检查、`causal_epoch` 单调性、图层隔离及并发写入线性化。
- `GATE-CM18-01-05`：双端租户/Scope 授权以及深度/访问节点/扇出/Forget 预算均 fail-closed；所有未校准数值继续标记 `[TO_VALIDATE]`。
- `GATE-CM18-01-06`：持久化溯源环路必须停止遍历并隔离受影响子图；禁止静默截断或在 Forget 中混合图层遍历。

## 7. 机器可读 Schema 与测试边界
- 规范 Schema：`02-domain-model/schemas/relation-vocabulary-registry-v1.schema.json`（JSON Schema Draft 2020-12）。它校验词表条目结构、身份字段、图层/代数约束、规范边策略、成对边事务封套、溯源 DAG 策略、预算标记及错误码词汇。
- Schema 一致性测试：`python -m pytest -q scripts/test_relation_vocabulary_contract.py`。
- JSON Schema 本身不能证明词表快照成员关系、跨记录身份唯一性、授权、事务原子性、并发可达性或运行时隔离。这些仍是强制的语义/运行时执行义务；不得将本 Stage 1 的纯 Schema 产物描述为已实现这些运行时能力。
- 所有数值上限和弃用窗口继续标记 `[TO_VALIDATE]`；本契约不引入 `I-25`，也不授权修改 `crates/**`。
