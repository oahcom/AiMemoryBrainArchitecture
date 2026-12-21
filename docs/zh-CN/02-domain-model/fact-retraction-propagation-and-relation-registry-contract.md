---
document_metadata:
  authority:
    canonical_conflict_status: None
    canonical_status: Non-Canonical
    normative_status: Informative
  bilingual_counterpart:
    source: 02-domain-model/fact-retraction-propagation-and-relation-registry-contract.md
  domain: domain-model
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      last_verified_date: null
      verification_status: Unverified
    modification_status: Modified
    usage_status: Active
  role: design-specification
  steward: "Architecture Governance"
---
# 事实撤回传播、关系词表注册表与实体重定向链契约
- 文档 ID：DOMAIN-RETRACTION-REGISTRY-001 ; 版本：1.0
- 源规范：[规范性原文](../../../02-domain-model/fact-retraction-propagation-and-relation-registry-contract.md)
- 源版本：eba7dcc4141b3360aa161b713a711c8a357d640e
- 对应英文：[Fact Retraction Propagation, Relation Vocabulary Registry, and Entity Redirect Chain Contract](../../en/02-domain-model/fact-retraction-propagation-and-relation-registry-contract.md) ; 状态：Draft（`#3389` / CM14-01 纯架构契约；待 Owner 评审） ; Owner：Owner B（主责：领域模型、事实/声明与溯源契约）；Owner D（实体合并/拆分、规范记忆与存储栅栏）；Owner I（背书者授权与类型化引用权威） ; 关联不变量：`I-04`、`I-05`、`I-13`、`I-14`、`I-23`、`I-24`（严格保持 24 条规范不变量 `I-01`–`I-24`；不新增任何不变量） ; 伴生规范：`02-domain-model/phase-2-domain-extension.md`、`02-domain-model/epistemic-and-temporal-semantics.md`
## 1. 目的、范围与零碰撞边界
本规范定义 Issue `#3389` 所要求的 Phase-2 领域模型契约，涵盖事实撤回传播（`B-P2-RET`）、版本化关系词表注册表（`B-P2-CDZ-01`）、实体重定向链与拆分消歧（`B-P2-XO-03`）以及跨层类型化引用（`B-P2-XO-01`）。 1. **职责划分**：Owner B 治理领域模型状态机、撤回策略与关系代数；Owner D 治理规范实体合并/拆分持久化、重定向 DAG 与物理存储栅栏；Owner I 治理背书者身份与授权注册表。Owner A–I 之外不存在第十 Owner。 2. **不变量守恒**：本文档所有契约均严格运行于 `I-01`–`I-24` 之内，不创建任何新架构不变量（`I-04`、`I-05`、`I-13`、`I-14`、`I-23`、`I-24`）。 3. **零碰撞伴生范围**：本次变更不修改既有总览文档（`02-domain-model/phase-2-domain-extension.md`、`02-domain-model/epistemic-and-temporal-semantics.md`）；其原位交叉链接更新记录于第 7 节待办清单。
## 2. 事实撤回传播（`RetractionPropagationPolicy`）
派生声明与高阶断言依赖于上游基础事实与证据项。当上游事实被撤回或失效时，下游认知状态必须 (MUST) 确定性传播，且不得抹除历史血缘（`I-04`、`I-05`）。 **2.1 `DependencyEvaluationMode`:** 每条派生声明都必须 (MUST) 绑定显式的 `RetractionPropagationPolicy`，并从以下三种 `DependencyEvaluationMode` 变体中择一：
| 模式 | 触发条件 | 下游效果 |
| :--- | :--- | :--- |
| `AllPinnedRequired` | 任一固定的上游支撑被撤回或吊销 | 派生声明按严重度立即转换至 `Degraded` 或 `Revoked` |
| `SupportSetDisjunction` | 评估最小辩护集（Doyle TMS / de Kleer ATMS） | 只要至少一个最小支撑集仍有效，派生声明保持 `Active`；当全部最小支撑集失效时降级或吊销 |
| `QuorumThreshold` | 要求 $n$ 个独立支撑中至少 $k$ 个有效 | 有效支撑 $\ge k$ 时保持 `Active`；有效支撑 $< k$ 时转换至 `Degraded` 或 `Revoked` |
**2.2 仅追加撤回状态机:** 1. **允许转换**：撤回治理下的认知声明生命周期必须 (MUST) 遵循仅追加状态机 `Active -> Degraded -> Revoked`（当发生完全失效时允许 `Active -> Revoked` 直接转换）。 2. **终态不可变性**：`Revoked` 为严格终态。处于 `Revoked` 状态的声明绝对不得 (MUST NOT) 回退至 `Active`（禁止 `Revoked -> Active`）。重新确立相似命题必须 (MUST) 创建具有独立身份与显式溯源的新声明记录（`I-04`）。 3. **禁止原位删除**：撤回操作绝对不得 (MUST NOT) 对被撤回事实、声明或辩护边执行原位物理删除或静默覆写（`I-05`）。 **2.3 `ReadPathDisposition`:** 运行时读路径必须 (MUST) 声明显式的 `ReadPathDisposition`： 1. **`DefaultActiveOnly`**：默认查询路径必须 (MUST) 查询 `ClaimRetractionTaintIndex`，将 `Degraded` 与 `Revoked` 声明排除在默认有效真值断言之外，除非调用方显式请求污点或历史视图。 2. **`AuditReplayAsOf`**：在不修改或抹除后续撤回记录的前提下，按 `(tx_time, valid_time)` 坐标重建时间点认知状态。 3. **`LineageInspect`**：面向审计与调试暴露完整的派生、支撑集与撤回溯源链（`I-05`、`I-13`）。
## 3. `RelationVocabularyRegistry`（`B-P2-CDZ-01`）
跨记忆声明使用的关系谓词在写入准入前必须 (MUST) 注册于 `RelationVocabularyRegistry`。 **3.1 版本化与生命周期:** 1. **SemVer 2.0.0**：每个关系定义都必须 (MUST) 携带语义化版本 2.0.0（`MAJOR.MINOR.PATCH`）标识符。 2. **生命周期状态**：关系版本遵循 `Active -> Deprecated -> Retired`。 3. **已发布版本不可变性**：关系版本一经发布，绝对不得 (MUST NOT) 对其代数属性或 SHACL 定义域/值域约束执行原位修改。任何破坏性代数或约束变更都必须 (MUST) 递增 `MAJOR` 版本号。 **3.2 OWL 2 代数属性与失效封闭冲突检测:** 每个关系版本可声明可选的 OWL 2 代数属性（`symmetric`、`asymmetric`、`transitive`、`functional`、`inverse_of`）与 SHACL 定义域/值域形状。 1. **矛盾声明**：注册表必须 (MUST) 拒绝包含相互矛盾代数公理的关系注册（例如同时声明 `symmetric: true` 与 `asymmetric: true`，或 `functional: true` 与不兼容的反函数声明配对）。 2. **未解析逆关系目标**：若声明的 `inverse_of` 指向未注册或处于 `Retired` 状态的关系版本，注册阶段必须 (MUST) 失效封闭（fail-closed）。 3. **写入期强制**：引用未注册或 `Retired` 关系版本的声明在准入阶段必须 (MUST) 失效封闭。
## 4. `EntityRedirectChain` 与拆分消歧（`B-P2-XO-03`）
Owner D 在实体合并与拆分过程中维护规范实体身份。 **4.1 合并重定向 DAG 与跳数上限:** 1. **严格 DAG 无环性**：合并重定向必须 (MUST) 构成严格有向无环图（DAG）。任何引入环路的写入都必须 (MUST) 失效封闭（`I-24`）。 2. **硬跳数限制**：重定向解析必须 (MUST) 强制执行 `MAX_REDIRECT_HOPS = 3 [TO_VALIDATE]`（与 `02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md` 对齐；旧值 `16` 与 `REDIRECT_HOP_LIMIT_EXCEEDED` 降级为弃用别名）。超过 `MAX_REDIRECT_HOPS` 的链条必须 (MUST) 以 `ERR_ENTITY_REDIRECT_DEPTH_EXCEEDED` 失效封闭，且绝对不得 (MUST NOT) 回退至部分或未经验证的解析。 **4.2 实体拆分消歧:** 当规范实体拆分为多个后继实体时，读取与解析调用方必须 (MUST) 指定拆分解析模式： 1. **`SnapshotPinned`**：按固定 `as_of` 坐标解析至拆分前的历史实体快照。 2. **`CurrentCanonical`**：仅当存在唯一确定性目标时，解析至当前规范后继实体。 3. **未决多目标拆分**：若 `CurrentCanonical` 遇到未决多目标拆分，解析器必须 (MUST) 以 `SPLIT_AMBIGUOUS` 失效封闭，且绝对不得 (MUST NOT) 静默任选其一（`I-14`、`I-24`）。
## 5. 跨层类型化引用（`IssuedTypedRef<S>`，`B-P2-XO-01`）
以强类型、Owner 作用域化的引用 `IssuedTypedRef<S>` 替换无类型占位符 `pending_i()` 与 `pending_d()`： 1. **Owner 参数化**：背书者与授权引用必须 (MUST) 使用 `IssuedTypedRef<OwnerI>`，规范实体、合并/拆分与栅栏引用必须 (MUST) 使用 `IssuedTypedRef<OwnerD>`。 2. **必需载荷**：每个 `IssuedTypedRef<S>` 都必须 (MUST) 携带 `(issuer_owner: S, ref_id, schema_version, issued_at, content_digest)`。 3. **解引用前验证**：消费方在解引用前必须 (MUST) 向签发 Owner 权威校验 `issuer_owner` 一致性与 `content_digest` 完整性；未经验证或跨 Owner 伪造的引用绝对不得 (MUST NOT) 被接受（`I-23`）。
## 6. 验收门禁（`GATE-DM2-RET-01` .. `GATE-DM2-RET-08`）
| 门禁 ID | 契约范围 | 通过标准 |
| :--- | :--- | :--- |
| `GATE-DM2-RET-01` | `DependencyEvaluationMode` | `AllPinnedRequired`、`SupportSetDisjunction` 与 `QuorumThreshold` 确定性评估支撑失效 |
| `GATE-DM2-RET-02` | 撤回状态机 | 强制 `Active -> Degraded -> Revoked`；拒绝 `Revoked -> Active` 与原位删除 |
| `GATE-DM2-RET-03` | `ReadPathDisposition` | `DefaultActiveOnly` 经由 `ClaimRetractionTaintIndex` 过滤；`AuditReplayAsOf` 与 `LineageInspect` 保留历史 |
| `GATE-DM2-RET-04` | 注册表版本化 | 强制 SemVer 2.0.0 与 `Active -> Deprecated -> Retired`；禁止原位代数修改 |
| `GATE-DM2-RET-05` | OWL 2 代数与 SHACL | 矛盾代数公理与未解析 `inverse_of` 失效封闭 |
| `GATE-DM2-RET-06` | `EntityRedirectChain` DAG | 环路写入失效封闭拒绝；强制执行 `MAX_REDIRECT_HOPS = 3 [TO_VALIDATE]`（`ERR_ENTITY_REDIRECT_DEPTH_EXCEEDED`） |
| `GATE-DM2-RET-07` | 实体拆分消歧 | 遵守 `SnapshotPinned` 与 `CurrentCanonical`；未决拆分返回 `SPLIT_AMBIGUOUS` |
| `GATE-DM2-RET-08` | `IssuedTypedRef<S>` | `IssuedTypedRef<OwnerI>` 与 `IssuedTypedRef<OwnerD>` 替换 `pending_i()` / `pending_d()` 并校验归属 |
## 7. 外部规范参考与延迟原位交叉链接待办
**7.1 外部规范参考:** - W3C PROV-DM（`https://www.w3.org/TR/prov-dm/`）、PROV-O（`https://www.w3.org/TR/prov-o/`）与 PROV-CONSTRAINTS（`https://www.w3.org/TR/prov-constraints/`） ; Jon Doyle，《A Truth Maintenance System》（Artificial Intelligence, 1979）；Johan de Kleer，《An Assumption-based TMS》（Artificial Intelligence, 1986） ; W3C OWL 2 Web Ontology Language Quick Reference Guide（`https://www.w3.org/TR/owl2-quick-reference/`） ; W3C Shapes Constraint Language (SHACL)（`https://www.w3.org/TR/shacl/`） ; Semantic Versioning 2.0.0（`https://semver.org/`） ; Wikidata 实体合并与拆分数据模型指南 ; W3C Verifiable Credentials Data Model v2.0（`https://www.w3.org/TR/vc-data-model-2.0/`） **7.2 延迟原位交叉链接待办:** 为保持与正在修改 `02-domain-model/` 的在途 PR 零碰撞隔离，以下原位交叉链接更新延迟至后续索引同步 PR 处理：
- 在 `02-domain-model/phase-2-domain-extension.md` 中链接本契约（`B-P2-RET`、`B-P2-CDZ-01`、`B-P2-XO-01`、`B-P2-XO-03`）。 ; 在 `02-domain-model/epistemic-and-temporal-semantics.md` 中链接 `ClaimRetractionTaintIndex` 与 `ReadPathDisposition`。
