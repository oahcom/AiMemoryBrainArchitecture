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
- 源版本：b18c8451691032abc05dadd310ecdc4f2239dc04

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
- 规范 Schema：内嵌于下文第 7.1 节的 JSON Schema Draft 2020-12。它校验词表条目结构、身份字段、图层/代数约束、规范边策略、成对边事务封套、溯源 DAG 策略、预算标记及错误码词汇。
- Schema 一致性测试：`python3 -m unittest discover -s 08-bmcp-protocol/tests/conformance -p test_relation_vocabulary_contract.py -v`。
- JSON Schema 本身不能证明词表快照成员关系、跨记录身份唯一性、授权、事务原子性、并发可达性或运行时隔离。这些仍是强制的语义/运行时执行义务；不得将本 Stage 1 的纯 Schema 产物描述为已实现这些运行时能力。
- 所有数值上限和弃用窗口继续标记 `[TO_VALIDATE]`；本契约不引入超出 `I-01..I-24` 的新不变量，也不授权修改 `crates/**`。

### 7.1 机器可读 JSON Schema（Draft 2020-12）

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.aimemorybrainarchitecture.invalid/domain-model/relation-vocabulary-registry-v1",
  "title": "Relation Vocabulary Registry and Graph Policy Contract V1",
  "description": "Normative architecture schema for CM18-01. JSON Schema validates shape and local constraints; registry snapshot uniqueness, authorization, graph reachability, transactional atomicity and quarantine remain mandatory semantic enforcement responsibilities.",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "registry_version",
    "lifecycle_policy",
    "governance_caps",
    "entries",
    "edge_policy",
    "provenance_policy",
    "error_codes"
  ],
  "properties": {
    "registry_version": {
      "$ref": "#/$defs/semver",
      "description": "Immutable registry snapshot version; distinct from each relation identity's semver."
    },
    "lifecycle_policy": {
      "$ref": "#/$defs/lifecyclePolicy"
    },
    "entries": {
      "type": "array",
      "minItems": 1,
      "items": {
        "$ref": "#/$defs/relationVocabularyEntry"
      }
    },
    "edge_policy": {
      "$ref": "#/$defs/edgePolicy"
    },
    "provenance_policy": {
      "$ref": "#/$defs/provenancePolicy"
    },
    "error_codes": {
      "type": "array",
      "minItems": 9,
      "maxItems": 9,
      "uniqueItems": true,
      "items": {
        "$ref": "#/$defs/errorCode"
      }
    },
    "governance_caps": {
      "$ref": "#/$defs/governanceCaps"
    }
  },
  "$defs": {
    "lifecyclePolicy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "allowed_transitions",
        "retired_write_allowed",
        "retired_historical_read_allowed",
        "retired_reactivation_or_rebind_allowed"
      ],
      "properties": {
        "allowed_transitions": {
          "const": [
            [
              "CANDIDATE",
              "ACTIVE"
            ],
            [
              "ACTIVE",
              "DEPRECATED"
            ],
            [
              "DEPRECATED",
              "RETIRED"
            ]
          ]
        },
        "retired_write_allowed": {
          "const": false
        },
        "retired_historical_read_allowed": {
          "const": true,
          "description": "Historical edges referencing RETIRED predicates MUST remain resolvable in read-only compatibility mode via their immutable identity mapping."
        },
        "retired_reactivation_or_rebind_allowed": {
          "const": false,
          "description": "RETIRED predicates MUST NOT be reactivated or rebound to a different canonical identity tuple."
        }
      }
    },
    "semver": {
      "type": "string",
      "pattern": "^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)(?:-(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)(?:\\.(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*)?(?:\\+[0-9A-Za-z-]+(?:\\.[0-9A-Za-z-]+)*)?$"
    },
    "predicateId": {
      "type": "string",
      "pattern": "^(core|ext\\.[a-z0-9_]+):[a-z][a-z0-9_]{1,62}$"
    },
    "relationVocabularyEntry": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "predicate_id",
        "registry_identity",
        "graph_layer",
        "lifecycle_state",
        "canonical_direction",
        "algebraic_properties",
        "cross_scope_policy",
        "allow_explicit_materialization"
      ],
      "properties": {
        "predicate_id": {
          "$ref": "#/$defs/predicateId",
          "description": "Stable lookup key. It MUST map one-to-one to registry_identity in this immutable snapshot; it does not replace or rewrite the canonical identity tuple."
        },
        "registry_identity": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "registry_id",
            "namespace",
            "relation_type",
            "semver"
          ],
          "properties": {
            "registry_id": {
              "type": "string",
              "minLength": 1
            },
            "namespace": {
              "type": "string",
              "pattern": "^(aimba\\.core\\.rel|ext\\.[a-z0-9_-]+\\.[a-z0-9_-]+)$"
            },
            "relation_type": {
              "type": "string",
              "pattern": "^[a-z][a-z0-9_-]{0,62}$"
            },
            "semver": {
              "$ref": "#/$defs/semver"
            }
          }
        },
        "graph_layer": {
          "enum": [
            "PROVENANCE_LINEAGE",
            "DOMAIN_RELATION"
          ]
        },
        "lifecycle_state": {
          "enum": [
            "CANDIDATE",
            "ACTIVE",
            "DEPRECATED",
            "RETIRED"
          ]
        },
        "canonical_direction": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "source_types",
            "target_types",
            "forward_label"
          ],
          "properties": {
            "source_types": {
              "type": "array",
              "minItems": 1,
              "uniqueItems": true,
              "items": {
                "type": "string",
                "minLength": 1
              }
            },
            "target_types": {
              "type": "array",
              "minItems": 1,
              "uniqueItems": true,
              "items": {
                "type": "string",
                "minLength": 1
              }
            },
            "forward_label": {
              "type": "string",
              "minLength": 1
            }
          }
        },
        "algebraic_properties": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "symmetric",
            "irreflexive",
            "transitive",
            "functional"
          ],
          "properties": {
            "symmetric": {
              "type": "boolean"
            },
            "irreflexive": {
              "type": "boolean"
            },
            "transitive": {
              "type": "boolean"
            },
            "functional": {
              "type": "boolean"
            }
          }
        },
        "cross_scope_policy": {
          "type": "string",
          "enum": [
            "DENY_CROSS_SCOPE",
            "EXPLICIT_SHARED_AUTH_ONLY"
          ],
          "default": "DENY_CROSS_SCOPE",
          "description": "Default-deny cross-scope policy. Cross-tenant edges are unconditionally denied; EXPLICIT_SHARED_AUTH_ONLY allows same-tenant cross-scope edges only with explicit sharing authorization and dual-endpoint proof."
        },
        "conflict_group_id": {
          "type": "string",
          "minLength": 1
        },
        "allow_explicit_materialization": {
          "type": "boolean",
          "default": false
        }
      },
      "allOf": [
        {
          "if": {
            "properties": {
              "graph_layer": {
                "const": "PROVENANCE_LINEAGE"
              }
            },
            "required": [
              "graph_layer"
            ]
          },
          "then": {
            "properties": {
              "algebraic_properties": {
                "properties": {
                  "symmetric": {
                    "const": false
                  },
                  "irreflexive": {
                    "const": true
                  }
                }
              }
            }
          }
        },
        {
          "if": {
            "properties": {
              "algebraic_properties": {
                "properties": {
                  "symmetric": {
                    "const": true
                  }
                }
              }
            },
            "required": [
              "algebraic_properties"
            ]
          },
          "then": {
            "properties": {
              "canonical_direction": {
                "properties": {
                  "source_types": {
                    "minItems": 1
                  },
                  "target_types": {
                    "minItems": 1
                  }
                }
              }
            }
          }
        }
      ]
    },
    "scopeIsolationProof": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "predicate_id",
        "source_tenant_ref",
        "target_tenant_ref",
        "source_scope_ref",
        "target_scope_ref",
        "authorization_decision_ref"
      ],
      "properties": {
        "predicate_id": {
          "$ref": "#/$defs/predicateId"
        },
        "source_tenant_ref": {
          "type": "string",
          "minLength": 1
        },
        "target_tenant_ref": {
          "type": "string",
          "minLength": 1
        },
        "source_scope_ref": {
          "type": "string",
          "minLength": 1
        },
        "target_scope_ref": {
          "type": "string",
          "minLength": 1
        },
        "authorization_decision_ref": {
          "type": "string",
          "minLength": 1
        },
        "cross_scope_authorized": {
          "type": "boolean",
          "default": false
        },
        "explicit_sharing_grant_ref": {
          "type": "string",
          "minLength": 1
        },
        "explicit_sharing_grant_verification": {
          "$ref": "#/$defs/explicitSharingGrantVerification"
        }
      },
      "allOf": [
        {
          "if": {
            "properties": {
              "cross_scope_authorized": {
                "const": true
              }
            },
            "required": [
              "cross_scope_authorized"
            ]
          },
          "then": {
            "required": [
              "explicit_sharing_grant_ref",
              "explicit_sharing_grant_verification"
            ]
          }
        }
      ],
      "description": "Dual-endpoint scope isolation proof bound to the exact operation predicate_id. Validators MUST require the caller's actual operation predicate_id and unconditionally compare it against predicate_id. Caller-provided grant references and booleans are never self-authorizing without trusted-boundary explicit_sharing_grant_verification."
    },
    "pairedEdgeTxInvariant": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "atomic_tx_group_id",
        "forget_cascade_coupled"
      ],
      "properties": {
        "atomic_tx_group_id": {
          "type": "string",
          "minLength": 1
        },
        "forget_cascade_coupled": {
          "const": true
        }
      }
    },
    "edgePolicy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "default_storage_mode",
        "inverse_traversal_mode",
        "max_derived_inverse_fanout",
        "scope_isolation_proof",
        "materialized_predicates"
      ],
      "properties": {
        "inverse_traversal_mode": {
          "const": "DERIVED_AT_QUERY_TIME"
        },
        "max_derived_inverse_fanout": {
          "type": "integer",
          "minimum": 1,
          "x-calibration-status": "TO_VALIDATE"
        },
        "scope_isolation_proof": {
          "$ref": "#/$defs/scopeIsolationProof"
        },
        "default_storage_mode": {
          "const": "CANONICAL_SINGLE_EDGE"
        },
        "materialized_predicates": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "type": "object",
            "additionalProperties": false,
            "required": [
              "predicate_id",
              "storage_mode",
              "paired_edge_tx_invariant"
            ],
            "properties": {
              "predicate_id": {
                "$ref": "#/$defs/predicateId"
              },
              "storage_mode": {
                "const": "PAIRED_MATERIALIZED_EDGE"
              },
              "paired_edge_tx_invariant": {
                "$ref": "#/$defs/pairedEdgeTxInvariant"
              }
            }
          }
        }
      }
    },
    "provenancePolicy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "graph_layer_isolation",
        "write_time_cycle_check",
        "causal_epoch_order",
        "max_provenance_dag_depth",
        "max_write_check_visited_nodes",
        "max_domain_traversal_depth",
        "max_forget_cascade_nodes",
        "corrupted_cycle_quarantine_action"
      ],
      "properties": {
        "graph_layer_isolation": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "provenance_layer_acyclic",
            "domain_layer_cycles_allowed",
            "mixed_layer_traversal_prohibited_in_forget"
          ],
          "properties": {
            "provenance_layer_acyclic": {
              "const": true
            },
            "domain_layer_cycles_allowed": {
              "const": true
            },
            "mixed_layer_traversal_prohibited_in_forget": {
              "const": true
            }
          }
        },
        "write_time_cycle_check": {
          "const": "STRICT_FAIL_CLOSED"
        },
        "causal_epoch_order": {
          "const": "parent.causal_epoch < child.causal_epoch"
        },
        "max_provenance_dag_depth": {
          "type": "integer",
          "minimum": 1,
          "x-calibration-status": "TO_VALIDATE"
        },
        "max_write_check_visited_nodes": {
          "type": "integer",
          "minimum": 1,
          "x-calibration-status": "TO_VALIDATE"
        },
        "max_domain_traversal_depth": {
          "type": "integer",
          "minimum": 1,
          "x-calibration-status": "TO_VALIDATE"
        },
        "max_forget_cascade_nodes": {
          "type": "integer",
          "minimum": 1,
          "x-calibration-status": "TO_VALIDATE"
        },
        "corrupted_cycle_quarantine_action": {
          "const": "HALT_TRAVERSAL_AND_QUARANTINE_SUBGRAPH"
        }
      }
    },
    "errorCode": {
      "enum": [
        "ERR_REL_PROV_UNREGISTERED_PREDICATE",
        "ERR_REL_PROV_RETIRED_PREDICATE_WRITE",
        "ERR_REL_PROV_DIRECTION_OR_TYPE_MISMATCH",
        "ERR_REL_PROV_UNAPPROVED_INVERSE_MATERIALIZATION",
        "ERR_REL_PROV_PAIRED_EDGE_TX_MISMATCH",
        "ERR_REL_PROV_PROVENANCE_CYCLE_DETECTED",
        "ERR_REL_PROV_DAG_DEPTH_OR_BUDGET_EXCEEDED",
        "ERR_REL_PROV_CROSS_TENANT_OR_SCOPE_DENIED",
        "ERR_REL_PROV_CORRUPTED_CYCLE_QUARANTINED"
      ]
    },
    "governanceCaps": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "min_deprecation_window_days",
        "max_extension_predicates_per_namespace"
      ],
      "properties": {
        "min_deprecation_window_days": {
          "type": "integer",
          "minimum": 0,
          "x-calibration-status": "TO_VALIDATE"
        },
        "max_extension_predicates_per_namespace": {
          "type": "integer",
          "minimum": 1,
          "x-calibration-status": "TO_VALIDATE"
        }
      }
    },
    "explicitSharingGrantVerification": {
      "type": "object",
      "additionalProperties": false,
      "description": "Trusted policy-engine verification record for same-tenant cross-scope sharing grants. Explicitly binds attestation_protocol_version (cm18-grant-hmac-sha256-v1), grant_ref, predicate_id, endpoint tenants/scopes, trusted issuer_ref and issuer-bound key_id, caller principal_ref, permitted_operation, validity window, bounded revocation freshness (revocation_checked_at_epoch_ms / max_revocation_staleness_ms <= 60000ms) plus live authoritative revocation introspection, decision freshness, and constant-time HMAC-SHA256 attestation_mac over UTF-8 compact sorted JSON.",
      "required": [
        "attestation_protocol_version",
        "grant_ref",
        "issuer_ref",
        "key_id",
        "principal_ref",
        "predicate_id",
        "source_tenant_ref",
        "target_tenant_ref",
        "source_scope_ref",
        "target_scope_ref",
        "permitted_operation",
        "issued_at_epoch_ms",
        "expires_at_epoch_ms",
        "revocation_checked_at_epoch_ms",
        "max_revocation_staleness_ms",
        "decision_freshness_verified",
        "revocation_checked",
        "revoked",
        "attestation_mac"
      ],
      "properties": {
        "attestation_protocol_version": {
          "const": "cm18-grant-hmac-sha256-v1"
        },
        "grant_ref": {
          "type": "string",
          "minLength": 1
        },
        "issuer_ref": {
          "type": "string",
          "minLength": 1
        },
        "key_id": {
          "type": "string",
          "pattern": "^[a-z0-9][a-z0-9._-]{2,63}$"
        },
        "principal_ref": {
          "type": "string",
          "minLength": 1
        },
        "predicate_id": {
          "$ref": "#/$defs/predicateId"
        },
        "source_tenant_ref": {
          "type": "string",
          "minLength": 1
        },
        "target_tenant_ref": {
          "type": "string",
          "minLength": 1
        },
        "source_scope_ref": {
          "type": "string",
          "minLength": 1
        },
        "target_scope_ref": {
          "type": "string",
          "minLength": 1
        },
        "permitted_operation": {
          "type": "string",
          "enum": [
            "READ",
            "WRITE",
            "TRAVERSE"
          ]
        },
        "issued_at_epoch_ms": {
          "type": "integer",
          "minimum": 0
        },
        "expires_at_epoch_ms": {
          "type": "integer",
          "minimum": 1
        },
        "revocation_checked_at_epoch_ms": {
          "type": "integer",
          "minimum": 0
        },
        "max_revocation_staleness_ms": {
          "type": "integer",
          "minimum": 0,
          "maximum": 60000
        },
        "decision_freshness_verified": {
          "const": true
        },
        "revocation_checked": {
          "const": true
        },
        "revoked": {
          "const": false
        },
        "attestation_mac": {
          "type": "string",
          "pattern": "^[0-9a-f]{64}$"
        }
      }
    }
  }
}
```
