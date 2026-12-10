# 关系词表治理与溯源 DAG 契约（CM18-01）

- 源规范：[`02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md`](../../../02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md)
- 源版本：9953c7798df36f21b8c00d932121de092bbf43a0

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
   - 使用 `RETIRED` 或未注册谓词的写入必须 fail-closed 拒绝。
   - `cross_scope_policy` 固定为 `DENY_CROSS_SCOPE`（禁止跨租户或跨作用域建边）。
   - 互斥领域谓词声明共享的 `conflict_group_id`。
3. **治理上限**：
   - `min_deprecation_window_days`：`90 [TO_VALIDATE]`（`DEPRECATED -> RETIRED` 最短窗口）。
   - `max_extension_predicates_per_namespace`：`128 [TO_VALIDATE]`。

## 3. CanonicalDirectedEdgeAndInversePolicyV1
1. **规范单边存储**：
   - 默认模式为 `CANONICAL_SINGLE_EDGE`；反向查询通过逆向索引投影执行 `DERIVED_AT_QUERY_TIME`。
   - 对称谓词必须按 `source_ref.node_id < target_ref.node_id` 规范化方向。
2. **白名单物化边对**：
   - `PAIRED_MATERIALIZED_EDGE` 仅允许词表白名单谓词，且必须绑定同一 `atomic_tx_group_id` 与 `forget_cascade_coupled: true`，确保遗忘或墓碑化原子删除双向边。
   - 未经白名单批准的逆向边物化必须 fail-closed 拒绝。
3. **扇出上限**：
   - `max_derived_inverse_fanout`：`500 [TO_VALIDATE]`（单跳查询）。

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
- `GATE-CM18-01-01`：词表正则、SemVer `2.0.0`、`CANDIDATE -> ACTIVE -> DEPRECATED -> RETIRED` 与 `DENY_CROSS_SCOPE` 拒绝测试。
- `GATE-CM18-01-02`：规范单边序（`source_ref.node_id < target_ref.node_id`）与查询期逆向派生测试。
- `GATE-CM18-01-03`：白名单 `PAIRED_MATERIALIZED_EDGE` 原子 `atomic_tx_group_id` 与 `forget_cascade_coupled` 测试。
- `GATE-CM18-01-04`：溯源写时 `STRICT_FAIL_CLOSED` 环检测与 `causal_epoch` 单调性测试。
- `GATE-CM18-01-05`：深度/访问节点/扇出/遗忘级联预算与 `[TO_VALIDATE]` 覆盖测试。
- `GATE-CM18-01-06`：损坏持久化环路 `HALT_TRAVERSAL_AND_QUARANTINE_SUBGRAPH` fail-closed 测试。
