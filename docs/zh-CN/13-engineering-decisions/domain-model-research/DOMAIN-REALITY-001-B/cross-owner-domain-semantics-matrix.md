---
document_metadata:
  steward: "B-DOMAIN-MODEL"
  domain: domain-model
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
  authority:
    canonical_status: Candidate
    canonical_conflict_status: Under-Review
    normative_status: Informative
  bilingual_counterpart:
    source: "13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-domain-semantics-matrix.md"
    en: "docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-domain-semantics-matrix.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-domain-semantics-matrix.md"
    mirrors:
      - "docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-domain-semantics-matrix.md"
      - "docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-domain-semantics-matrix.md"
---

# 跨 Owner 领域语义矩阵

- 文档编号：`B-XOWN-DOMAIN-002`
- 基线仓库：`oahcom/AiMemoryBrainArchitecture`
- 基线分支：`docs/pure-arch-m07-domain-reality-001b`
- 基线提交：`27a68094ffd335951c325d8d721563135b0d2c9d`
- 角色：由 B 负责的、信息性跨 Owner 语义协调参考。
- 覆盖范围：B、D、E、F、G、H、I、Storage、A。
- 证据边界：本矩阵总结指定基线提交中的五份文件。不声称已独立重新获取或验收其中引用的实时 Owner 分支、后续工件、实现或批准。

## 1. 目的与解释

本矩阵记录 B 领域模型词汇与其他 Owner 语义职责之间的关系。本文件是跨 Owner 参考，不是新的 Owner 契约、Schema、状态机、架构决策或批准。

本矩阵保留每个 Owner 对其自身语义决策和执行边界的权威。对应关系表示概念可以关联，同时仍保持各自不同的含义；它不转移所有权，也不建立验收结论。

当固定来源指出定义不兼容、权威边界未决、消费者映射不完整或证据不足时，本矩阵会明确引用相应的 `B-CONFLICT-0xx` 条目，不会静默选择任何一方。除非满足冲突登记簿的关闭标准，否则候选方案、委派复审、本地测试或综合意见均不能关闭冲突。

**冻结档案规则：** 本矩阵不改写、修订、替换或以其他方式修改任何冻结档案。冻结档案内容以其原始字节为准。本矩阵仅作为额外的 B 维护参考文件。

## 2. 固定 Owner 矩阵

| Owner | Semantic commitment | Correspondence to B | Conflict id | Status |
|---|---|---|---|---|
| B | B 定义 Memory、Claim、Fact、Entity、Relation、Source、Evidence、Provenance、类型化引用、身份稳定性、时间语义和生命周期术语的领域词汇及语义区分。领域身份是不透明且稳定的；不可变版本具有各自身份。Claim 认知地位与 Memory 生命周期分离。Evidence 不等于 Source、Claim 或 Confidence。B 当前优先的 Fact/Claim Option A 仍是候选：Claim 命题线程与可独立寻址的 Fact Attestation 对象。 | B 是本矩阵的领域语义词汇和类型边界 Owner。其概念为 D/E/F/G 提供领域侧含义，并供 C/H/I/Storage 引用。B 不代替 D 分配或提交规范身份，不代替 I/H 认证 Principal，也不批准下游 Owner 契约。 | `B-CONFLICT-001`、`005`、`006`、`007`、`008`、`009`、`010`、`011`、`014` | 候选语义；B2 仍为 IN PROGRESS / NOT PASSED。Fact/Claim ADR 和 Claim 身份仍受阻。类型化引用映射不代表 Scope 分类体系完整或治理批准已完成。 |
| D | D 负责规范 Memory 生命周期执行、ForgetOperation 和 ForgetFence 语义、规范 Commit Cursor 语义、Producer Registration 与 Barrier 行为、规范持久化/提交机制以及依赖谱系。D 的 Memory 生命周期包括 Candidate、Consolidated、Active、Superseded、Archived 和 Forgotten。ForgetOperation 阶段是独立状态维度；“Forgetting”不是 Memory 状态。D 的规范 Cursor 不得与领域时间或其他 Owner 的 Epoch/Cursor 互换。 | B 定义 Memory、MemoryVersion、Claim、生命周期术语和时间维度的领域含义及不等价规则。D 拥有实现这些含义的规范 Memory 生命周期和提交执行权。B 的候选 ClaimRef/ClaimRevisionRef 提案不授权 D 冻结 Schema；D 自身的 Claim 身份和 ConflictSet 机制仍取决于 Fact/Claim 决策。 | `B-CONFLICT-002`、`003`、`004`、`006`、`007`、`009`、`011`、`014` | D 的语义所有权已有记录；跨 Owner 实现及若干精确契约仍开放。Forget 抑制不等于 Global Forget 完成或物理 Purge。Claim 身份及依赖 Schema 尚未冻结。 |
| E | E 负责 Compiler Ingress、Compiler 工作与 Attempt 状态、提取/规范化、派生、Producer 侧准入及输出暂存。`ExtractionIR` 和 `CandidateProposition` 是规范化前表示；E 不创建规范 Fact/Claim 身份，也不裁决真值。派生产物必须具有来源/版本谱系及方法 Provenance。E 不能仅凭 Compiler 局部状态或暂存字节宣称 Artifact 已 Published。 | B 定义规范领域对象、Evidence、Provenance 和 Claim 认知地位的含义。E 产生候选输入和派生产物，之后可能通过 D 所有的规范边界准入。E 必须保留 B/D 身份和 Provenance 引用，不得将规范化前的提取输出转换成规范真值。 | `B-CONFLICT-001`、`006`、`007`、`009`、`010`、`011`、`014` | 规范化前边界已有记录；下游 Schema、最终 Evidence/Provenance 契约、Storage 发布和精确消费者验收仍开放或附带条件。 |
| F | F 负责 Retrieval、Ranking、Index、Cache、Working Set 以及运行时检索/最终抑制行为。F 消费规范精确引用并保留 Revision/Currentness 约束；不裁决争议 Claim、不修改规范 Memory，也不拥有 G 的 Applied 状态。F 的 Working Set 是运行时检索构造，不是规范 Memory 或 G ContextVersion。 | B 定义 Memory、MemoryVersion、Claim、Entity、Relation、Evidence 和类型化引用的身份及含义。F 通过精确引用消费这些领域对象，并执行检索策略，不改变其规范身份或认知状态。F Working Set 必须与 G ContextVersion 和 E Compiler Input Bundle 保持区分。 | `B-CONFLICT-002`、`004`、`008`、`011`、`014` | 消费者边界已有描述，但精确 Revision/Currentness 和 Context 映射仍需 Owner 固定版本的验收。不得将 Retrieval/Index/Cache 状态提升为规范领域状态。 |
| G | G 负责期望 Context、ContextVersion、ChangeSet、ContextEntry 语义、Applied 记录、Delivery 协调和当前使用投影。ContextVersion 和 ChangeSet 是 G 所有的身份。ContextEntry 固定精确 MemoryVersion。历史 Applied 与当前使用资格彼此不同。完整 Applied 谓词由 G 负责，并要求 Owner 定义的证据链；单独的 Adapter 或 Transport ACK 不充分。 | B 定义共享领域身份和不等价约束。G 将 Context 结构绑定到精确 B/D MemoryVersion 引用，但不会把 ContextVersion 变成 MemoryVersion，也不会创建规范 Claim/Fact 身份。G 的 Applied 记录是独立操作事实，不是新的认知状态，也不声称模型理解了交付内容。 | `B-CONFLICT-002`、`005`、`008`、`011`、`015` | Context 语义边界的所有权已明确；精确 Schema、持久 Applied 保存/恢复、消费者验收及完整执行证据仍开放或未验证。 |
| H | H 负责 BMCP Wire 表示、传输及认证传输集成、ACK 类别、Capability、Reconnect 行为，以及 Wire/Session 绑定。ACK 仅证明其 ACK 类别声明的有界后置条件；不能独立证明 Applied、Provider Submit、Authorization 或 Storage Publication。H Wire 身份与验证不同于 C Origin Signing 语义和 I Trust 注册。 | B 定义类型化引用区分，包括 RuntimeSessionRef、ActorRef、PrincipalRef 和 ScopeRef。H 在其协议边界内传输和绑定引用，但不重新定义领域含义、不创建规范领域身份，也不替代 I 的 Principal/Trust 决策。H ACK 证据是 G Applied 谓词的输入之一，而不是其替代物。 | `B-CONFLICT-002`、`008`、`013`、`015` | Wire/Reference 候选和有界本地验证已经存在，但生产 Issuer/Signature Verification、I Trust 注册、Durable Replay 和完整 Applied 证明仍开放或未验证。 |
| I | I 负责 Issuer Trust、Principal 注册与解析、Delegation、Authorization、Revocation、PermissionEpoch、Retention Policy，以及 Global Forget 政策/完成标准。Authentication、Reference Resolution 和 Authorization 是不同决策。I 的 COMMIT_WON 是授权顺序决策，不是 Storage Publication 的证明。I 控制 Global Forget 标准，但本身不提供 Storage 物理擦除证据。 | B 定义 I 政策所消费的语义类型和区分，包括 PrincipalRef、ActorRef、ScopeRef、EnvironmentRef，以及 PermissionEpoch 不等于 D Fence 或 Storage Revision。I 提供安全与治理决策；B 不得从类型提案、Schema Review 或委派验收推断 I 已批准。 | `B-CONFLICT-003`、`004`、`005`、`013`、`015` | Trust 和 Authorization 所有权已有定义；完整分类体系、生产 Trust 注册、精确 Profile/Key 生命周期、Global Forget Inventory/批准及跨 Owner 证据仍开放或附带条件。 |
| Storage | Storage 负责持久物理事务、事务恢复、Visibility Pointer、Publication Receipt、物理存储能力，以及按目标限定的持久化/擦除证据。`COMMIT_WON` 不等于 Published。Published 要求 Storage 所有的 Visibility Transaction 和权威 Receipt/Pointer 回读。暂存字节、Outbox 通知或 Owner 局部状态不能建立 Reader Visibility。Per-authority Serialization Anchor 是实现/序列化原语，不是 B 规范领域实体或通用计数器。 | B 定义领域身份和时间语义；Storage 提供物理持久化及 Transaction Time 证据，但不重新定义 B 的领域时间戳或身份。Storage 序列化标识符、事务 ID、Revision 和 Anchor 不得与 BrainAuthorityRef、D Fence Generation、I PermissionEpoch、C Sequence 或 COC Position 混同。Storage Manifest 一致性发现的范围有限，不意味着 L4 实现或全局验收。 | `B-CONFLICT-003`、`004`、`007`、`009`、`013`、`014`、`017` | Storage 拓扑/Manifest 证据仍是带有明确阻塞项的候选。`B-CONFLICT-017` 仅在 Manifest 一致性层面为 MITIGATED。生产 Durable Ingress、Same-GID Recovery、物理 Purge 证明及 L4 实现仍未验证/开放。 |
| A | A 负责跨模块集成、契约注册、系统级依赖协调和集成复审。A 不能仅凭综合意见批准其他 Owner 的语义决策。A 的集成包和复审必须固定精确版本并保留 Owner 本地权威。A 的协调职责包括识别实现/一致性责任归属并要求独立证据。 | B 为集成提供领域语义；A 将这些语义映射到跨 Owner 契约和 Gate。A 复审可以在声明范围内确认精确候选包的一致性，但不能替代 B/D/E/F/G/H/I/Storage 批准、Architecture Governance 批准、独立 QA 或生产证据。 | `B-CONFLICT-001`、`002`、`003`、`004`、`005`、`006`、`008`、`012`、`013`、`015`、`016`、`017` | 集成综合不等于全局验收。实现/一致性权威及双语语义对等仍未解决；委派精确版本复审不能转化为独立人类 Owner 批准。 |

## 3. 跨 Owner 不变量

解释本矩阵时必须保留以下区分。这些规则综合了固定版本的 B 身份、状态、时间/Evidence 语义，以及跨 Owner 矩阵和冲突登记簿中记录的 Owner 边界。

1. **身份不等于认证或权限。** Domain Identity、Typed Reference、Identity Claim、Authentication Credential、Authenticated Principal、ActorRef 和 Permission 是不同概念。序列化标识符不能证明呈现者身份、注册状态或权限。
2. **Owner 权威不可互相替代。** B 定义领域引用类型；I 解析 Trust 和 Authorization；H 绑定认证传输；C 拥有 Provider Submit 真值；D 拥有规范生命周期/Fence/Cursor 语义；E 拥有 Compiler 工作；F 拥有 Retrieval；G 拥有 Context 和 Applied；Storage 拥有持久发布；A 负责集成。
3. **不存在通用 Status 字段。** 状态属于类型明确的主体和命名状态机。Claim 认知状态、Memory 生命周期、Evidence 可用性、ForgetOperation 阶段、Compiler 工作状态、Context 状态、Protocol ACK、Authorization 决策、Storage 结果和治理决策必须分开。
4. **Recorded、Applied、Committed、Visible、Published 和 Acknowledged 不是同义词。** 它们的顺序取决于操作和权威。Transport ACK 不能提升为 Applied；Authorization 决策不能提升为 Storage Publication。
5. **领域时间与操作时间必须分离。** Occurred At、Observed At、Recorded At、Valid Time、Transaction Time、Created At、Updated At、Superseded At、Expired At、Forgotten At、Deleted At 和 Purged At 回答不同问题。未知或近似时间不得规范化成虚假的精确时间。
6. **Source、Evidence 和 Provenance 必须区分。** Source 是来源；Evidence 是用于支持/反驳/限定命题的可寻址材料或观察；Provenance 记录派生谱系。单独的可变 URL 不是持久 Evidence，派生元数据也不证明正确性。
7. **Forget 不等于物理 Purge。** D 拥有规范抑制/生命周期执行；I 拥有政策、Inventory、例外和 Global Completion 标准；Storage/备份操作方提供物理擦除证据。审计元数据保留另行治理。
8. **版本命名空间不得合并。** MemoryVersion、ContextVersion、F Working Set、E Compiler Input Bundle、D Commit Cursor、I PermissionEpoch、C Sequence、Storage SerializationRevision 和事务标识符彼此不可互换。
9. **候选证据不等于批准。** 本地 Validator、确定性 Callback Double、委派复审、候选 Manifest 和架构综合都有其证据边界。它们不能证明生产认证、Durable Replay、全局验收或物理擦除。

## 4. 冲突引用映射

以下编号引用基线提交中的冻结冲突登记簿。本矩阵不改变这些条目的处置状态。

| Conflict id | Subject | Matrix interpretation |
|---|---|---|
| `B-CONFLICT-001` | Fact / Claim conceptual identity | 根领域总览与治理来源仍不一致；B 优先的 Option A 仍 ADR-BLOCKED，尚未批准。 |
| `B-CONFLICT-002` | Applied authority and evidence | G 拥有 Applied；C Final Submit 证据、H Transport/ACK、I Authorization、D Fence 和 Storage 持久化是独立要求。 |
| `B-CONFLICT-003` | Authorization commit versus Storage publication | I `COMMIT_WON` 不证明 Storage `Published`；必须具有 Storage Visibility 和 Receipt 回读。 |
| `B-CONFLICT-004` | Canonical suppression versus global Forget | D Suppression 不证明 I Global Completion 或 Storage/备份 Physical Purge。 |
| `B-CONFLICT-005` | Typed identity and scope hierarchy | 名义引用区分不代表完整 Scope 分类体系、Registry 所有权或 I 治理批准已经建立。 |
| `B-CONFLICT-006` | Claim identity across MemoryVersions | 稳定 Claim 身份和不可变 Revision 语义仍是候选，并取决于 B 治理和 D 持久化决策。 |
| `B-CONFLICT-007` | Domain time versus transaction time | 领域时间维度、D Commit Cursor、Storage Transaction Time 和模糊时间表示尚未完整绑定。 |
| `B-CONFLICT-008` | Session and Conversation identity | RuntimeSessionRef、Session ScopeRef、Conversation、Agent 和 Adapter/Runtime Instance 必须区分；精确映射仍不完整。 |
| `B-CONFLICT-009` | Provenance lineage and retention | Derivation Edge 身份、图循环策略、压缩和 Forget 后元数据保留仍未解决。 |
| `B-CONFLICT-010` | MemorySource entity versus association | 类型化关联/值对象是候选默认方案；尚未建立通用规范 Source Entity 的必要性。 |
| `B-CONFLICT-011` | ContextVersion, Working Set and compiler input | G ContextVersion、F Working Set、E Compiler Input 和 MemoryVersion 彼此不同；精确 ContextEntry/ChangeSet 映射仍开放。 |
| `B-CONFLICT-012` | Runtime implementation and conformance authority | 实现仓库、负责的 Engineering Owner 和测试权威仍需治理指定。 |
| `B-CONFLICT-013` | Authenticated ingress and replay | C Origin Signing、H Wire Verification、I Trust Registration 和 Storage Durable Ingress/Replay 必须形成完整的精确版本边界。 |
| `B-CONFLICT-014` | Physical serialization anchor | B 的名义类型边界复审不证明 Storage 物理实现、L4 完成或联合验收。 |
| `B-CONFLICT-015` | Applied predicate versus Adapter ACK | ACK 可能是必要条件但不充分；G 完整 Applied 谓词仍具有权威，且需要 A 澄清。 |
| `B-CONFLICT-016` | Bilingual semantic parity | 受影响英文/中文文件的语义对等和精确版本验证仍是必要条件。 |
| `B-CONFLICT-017` | Storage manifest consistency | 仅对已记录的 Manifest 一致性修正为 MITIGATED；不代表全局架构验收、Storage 联合验收、L4 完成或生产授权。 |

## 5. 状态与覆盖计数

本矩阵覆盖 **9 个 Owner**：B、D、E、F、G、H、I、Storage 和 A。

九个 Owner 块引用的冲突编号清单：

`B-CONFLICT-001`、`B-CONFLICT-002`、`B-CONFLICT-003`、`B-CONFLICT-004`、`B-CONFLICT-005`、`B-CONFLICT-006`、`B-CONFLICT-007`、`B-CONFLICT-008`、`B-CONFLICT-009`、`B-CONFLICT-010`、`B-CONFLICT-011`、`B-CONFLICT-012`、`B-CONFLICT-013`、`B-CONFLICT-014`、`B-CONFLICT-015`、`B-CONFLICT-016` 和 `B-CONFLICT-017`。

冻结登记簿共包含 17 个冲突条目。本矩阵不新增冲突编号，也不改变任何既有处置。特别是，`B-CONFLICT-017` 仍仅在 Manifest 一致性层面为 MITIGATED；其余 16 项仍为 PENDING。

本矩阵的性质为 Informative、Draft、Unverified 和 Candidate。它不代表 B2/B3 通过，不冻结 Schema 或跨 Owner 契约，不批准 Fact/Claim ADR，不建立生产就绪状态，也不授权修改任何其他 Owner 的规范工件。
