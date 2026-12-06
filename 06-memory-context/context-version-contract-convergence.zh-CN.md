---
document_metadata:
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅完成规范架构收敛；不声称已验证实现。"
    usage_status: Active
    modification_status: New
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
  steward: "Architecture Governance"
---

# Context 版本契约收敛

**范围：** #1870、#961、#1120、#1121、#1142、#1143、#2621。

**权威边界：** G 负责 ContextVersion、ContextEntryVersion 和
ChangeSet 语义。I 负责授权决策。D 负责规范版本解析和 Forget
当前性。Storage 负责持久化。

**文件关系：** 本文补充 `context-versioning.md` 和
`context-version-immutability-decision.md`。
对于下文明确列出的不变量和历史覆盖矩阵条目，本文是具有约束力的
规范澄清。本文不替代上述文件中的其他无关要求。

## 1. 规范状态词汇

以下状态词汇适用于本次收敛涉及的架构覆盖声明：

| 状态 | 含义 |
|---|---|
| SPEC-DEFINED | 规范要求及其验收判定条件已经定义。该状态不证明实现状态。 |
| IMPL-VERIFIED | 已通过可复现证据独立验证实现行为符合指定判定条件。本文不为任何要求赋予此状态。 |
| SUPERSEDED | 历史声明已被明确标识的现行要求替代。原始证据仍须可追溯。 |

不得根据文档批准、Issue 关闭、类型声明或历史测试名称推断架构要求
已经实现。

## 2. 精确 revision 血缘

### 2.1 引用身份要求

每个已提交的 ContextVersion 和每个 ContextEntryVersion
都必须保留其内容及语义所依赖的精确、不可变来源版本与证据版本。

受保护引用至少必须标识：

- 权威域及引用类型；
- 稳定的源对象身份；
- 精确的不可变 revision 身份；
- 对应的 ContextEntry 身份；
- 依赖角色（source 或 evidence）；
- 必要时适用的 ForgetFence 身份。

逻辑引用集合至少必须区分：

- ClaimRevisionRef；
- FactRevisionRef；
- MemoryVersionRef；
- DerivedArtifactRevisionRef。

未带类型的 opaque ID、可变对象 ID、current-head 引用，
以及没有规范 revision 依赖的渲染文本，均不属于精确 revision 引用。

### 2.2 Entry 血缘必填

每个已提交的 ContextEntryVersion 都必须包含至少一个格式正确的
source lineage 引用。

每个提供的 source_refs 和 evidence_refs 成员都必须标识其声明类型
对应的精确不可变 revision。

ContextVersion 的依赖闭包必须能够从已提交的 entry 集合重建。
独立 FactRevision 即使未嵌入 MemoryVersion，也必须被明确纳入。

以下条件均为强制要求：

1. 不得提交 source lineage 为空的 entry。
2. 不得以当前 Claim 或 Fact head 替代固定的 revision。
3. 不得静默接受未解析的引用。
4. 不得将 source 或 evidence 引用重新解释为其他类型。
5. 序列化、重放及投递必须保留精确 revision 身份。

### 2.3 权威边界

**D 负责解析。** D 负责根据权威规范状态解析 canonical
revision 引用，包括适用的 Forget 和当前性要求。

**G 负责存在性和形状。** G 必须要求 lineage 存在，验证声明引用的
形状和类型，保留完整依赖闭包，并拒绝缺失或结构不一致的引用。

G 不得自行创建 canonical revision，不得以可变 head 代替固定 revision，
也不得声称结构校验已经证明 D 的 canonical currentness 决策。

### 2.4 拒绝语义

以下情况必须拒绝所提议的提交：

| 条件 | 必须采用的处置 |
|---|---|
| source lineage 为空 | MISSING_ENTRY_LINEAGE |
| 缺少 revision 身份 | MISSING_REVISION_ID |
| 引用未声明类型或格式错误 | INVALID_LINEAGE_REFERENCE |
| canonical revision 无法解析 | SOURCE_REVISION_UNRESOLVED |
| 引用与 Context 依赖绑定不一致 | LINEAGE_BINDING_CONFLICT |
| 当前性或 Forget 决策不可用 | AUTHORITY_STATE_UNKNOWN |

拒绝必须保证已提交的 ContextVersion、Context head 和持久化幂等结果
均不发生变化。

### 2.5 受治理的不可用处置

普通 source-reference 要求唯一允许的例外，是明确、带类型且经过治理
授权的 unavailable disposition。

该处置必须包含不可变的权威决策引用、理由、受影响的 entry 及例外适用范围。
必须由相应责任权威批准。

不得利用该处置掩盖实际存在但尚未解析的 revision、遗漏的 source 引用、
授权失败或 Forget 检查失败。

不存在调用方自行控制的绕过通道、隐式 latest-reference 回退，
或提交后的修补例外。

**状态：SPEC-DEFINED。** 本节解决 #1120 和 #1121。

## 3. I-07——已提交版本不可变与 entry 血缘完整

I-07 是对 `context-version-immutability-decision.md` 的组合不变量补充。
本条不削弱 CVI-01 至 CVI-08。

### I-07.1 已提交版本不可变

已提交的 ContextVersion 在身份、序列号、父版本关系、有序 entries、
entry revisions、内容、source/evidence 引用、snapshot 引用、
snapshot digest 和提交归属方面必须保持不可变。

任何原地修改尝试都必须以 CONTEXT_VERSION_IMMUTABLE 拒绝。

### I-07.2 Entry 血缘强制要求

已提交 ContextVersion 中的每个 entry 都必须满足第 2.1 和 2.2 节，
或者满足第 2.5 节规定的严格受治理不可用处置。

血缘缺失或格式错误必须拒绝整个待提交 ChangeSet。
禁止部分接受一个本身无效的 entry 集合。

### I-07.3 仅允许后继版本修正

修正、替换、移除、source revision 变更及 Forget 失效，
必须创建新的、经过授权的 ChangeSet 和后继 ContextVersion。

不得重写已提交版本，也不得追溯替换其 source 引用。

### I-07.4 确定性审查判据

I-07 PASS 必须同时满足：

1. 每个已提交版本均不可变。
2. 每个已提交 entry 均具有完整的带类型 source lineage。
3. 每个提供的 evidence 引用均标识精确 revision。
4. 每个引用始终绑定其声明的 source 身份。
5. 必需证据缺失或无法解析时，整个提交被拒绝。
6. 任何修正均遵循仅创建后继版本的路径。

任意一项不满足，即为 I-07 FAIL。

受治理的 unavailable disposition 是唯一严格限定的 lineage 例外；
它绝不授权修改现有版本。

**状态：SPEC-DEFINED。**

## 4. I 授权与 actor 绑定

### 4.1 授权凭证

每个提交 ContextChangeSet 都必须携带 I 签发的授权决策引用或凭证。

该授权决策必须绑定：

- 已认证的 Principal/workload；
- 获授权的 Actor；
- 目标 Context ID；
- 适用 Scope；
- 被允许的操作；
- 规范化 ChangeSet payload digest；
- 当前 policy epoch。

调用方自行提供的 policy epoch 或相互匹配的整数值不构成授权证据。

### 4.2 Actor 一致性

Prepared ChangeSet 中记录的 actor 必须与已提交 ContextVersion
元数据中记录的 actor 相同：

`ChangeSet.actor_ref == VersionMetadata.actor_ref`

任何不一致都必须以 ACTOR_ATTRIBUTION_MISMATCH 拒绝。
不得静默地将已提交 actor 替换为另一个 actor。

### 4.3 责任归属

I 授权凭证的签发及密码学验签，包括权威有效性和撤销判定，
属于 I/D 边界。

G 负责必需字段形状、存在性、绑定一致性及 actor 相等性拒绝判定。
G 不得声称自身的形状校验等同于成功完成 I 签名验签。

授权证据缺失、格式错误、过期或未经验证时，不得产生已提交的
ContextVersion。

**状态：SPEC-DEFINED。** 本节解决 #1142。

## 5. Context 范围内的幂等性

### 5.1 Key 命名空间

ChangeSet 的逻辑幂等键必须包含：

- 已认证的 Principal 或获授权的 Actor 身份；
- 精确的 context_id；
- 操作族；
- 调用方幂等键；
- 适用的保留窗口。

Context 身份是强制组成部分。仅使用 Principal 和调用方 key 不充分。

### 5.2 Replay 判定

幂等命中时必须验证：

1. 已存 context_id 等于本次请求的 context_id；
2. 已认证 actor/principal 绑定一致；
3. 操作族一致；
4. 规范化 payload digest 一致；
5. 已存结果指向原始已提交 ChangeSet 及其精确结果 ContextVersion。

只有全部判据通过，才允许重放原始结果。

如果已存 context_id 与请求 context_id 不同，必须返回
IDEMPOTENCY_CONTEXT_CONFLICT。
不得把另一个 Context 的版本或 entries 作为成功重放结果返回。

相同 Context、相同身份和 digest：幂等。
相同 Context、不同 digest：IDEMPOTENCY_KEY_REUSE。
不同 Context：始终冲突，不得重放。

### 5.3 持久化边界

Storage 负责幂等 ledger 的持久化、事务性、崩溃恢复和唯一性约束。

G 仅定义逻辑 key 结构、replay 判据和冲突语义。
内存 map 或进程内重试成功不构成持久化幂等的证明。

**状态：SPEC-DEFINED。** 本节解决 #1143。

## 6. #961——选择、byte-budget 与 coverage 权威口径

### 6.1 不同判定维度

以下是相互独立的规范关注点：

1. Candidate eligibility 和权威准入。
2. Candidate 排名与选择。
3. Entry-count budget。
4. Rendered-byte budget。
5. Selection omission 报告。
6. Sufficiency 与 coverage 报告。

通过其中一项，不得被解释为通过其他项。

### 6.2 排名之前的准入

Candidate 在被视为具有排名资格之前，必须具备必要的授权、Scope、
Forget、时间有效性、环境及证据决策。

各责任权威提供自己的决策。G 验证必需决策的存在、绑定和准入条件；
G 不会因执行选择而取得 I 的授权权威或 D 的 Forget 权威。

缺失或未知的强制准入证据不得视为批准。

### 6.3 选择与遗漏

Selection 必须同时产生：

- 有序的 selected candidate 集合；
- 每个被遗漏 candidate 均有确定性理由的 omission 集合。

禁止静默丢弃 Candidate。
遗漏记录至少必须区分硬约束拒绝、entry-budget 排除、
byte-budget 排除和零边际收益。

### 6.4 Byte-budget 语义

Rendered-byte 上限是所选结果的独立硬约束。

Selection 必须同时考虑 entry-count 和 rendered-byte 上限。
符合 entry-count 但超过 byte 上限的结果，不属于有效选择结果。

本规范不声称现有实现已经完成这种联合选择，只定义必须达到的结果。

### 6.5 Coverage 权威

Coverage matrix 是信息性证据索引，不是实现权威，也不能替代可执行证据。

只有可独立复现的实现证据才允许赋予 IMPL-VERIFIED。
本次收敛只赋予 SPEC-DEFINED。

### 6.6 历史替代登记

以下来源行作为实现状态声明已被替代。原始文本和历史证据仍须保留：

| 历史来源 | 状态 | 现行替代条款 |
|---|---|---|
| `context-implementation-coverage.md:91`——budget 实现声明 | SUPERSEDED | 第 6.1 和 6.4 节：byte accounting 与 byte-constrained selection 是不同判据；实现未经验证。 |
| `context-implementation-coverage.md:94`——`select_candidates` / `selector.rs` 硬约束实现声明 | SUPERSEDED | 第 6.2 和 6.3 节：权威准入、选择和遗漏报告是独立要求；已删除符号不构成实现证据。 |

必须保留历史行引用的可追溯性。替代声明不得引用已删除的函数或测试
作为当前实现证据。

规范要求的状态是 SPEC-DEFINED，即使其实现尚未验证亦然。

**状态：SPEC-DEFINED。** 本节解决 #961。

## 7. 一致性与非声明

以下是必须满足的架构一致性判据：

- 精确 revision 引用在 Context commit 和 replay 中保持不变；
- 每个已提交 entry 都具有强制 source lineage；
- 已提交 ContextVersion 数据不得被修改；
- 必须提供 I 授权证据且 actor 归属一致；
- 幂等 replay 必须限定于精确 Context 身份；
- byte 和 entry budget 必须作为独立判据纳入选择契约；
- selection omission 必须明确记录且可审计。

本文不声称：

- Rust 实现或测试已经满足这些判据；
- I 凭证签发或签名验签已经交付；
- D canonical revision 解析或 Forget currentness 已经交付；
- Storage 持久化 ledger 或原子恢复已经交付；
- 任何生产 Context 或 Adapter 激活已获授权。

实现证据状态仍为 Unverified。

## 8. Issue 闭合映射

| Issue | 本文规范闭合范围 |
|---|---|
| #961 | 第 6.1–6.6 节；明确区分选择、预算、遗漏与 coverage 权威 |
| #1120 | 第 2.1–2.4 节；精确 ClaimRevision/FactRevision 血缘及 D/G 边界 |
| #1121 | 第 2.2、2.4、2.5 和第 3 节；entry source lineage 必填 |
| #1142 | 第 4 节；I 签发授权证据及 actor 一致性 |
| #1143 | 第 5 节；Context 范围幂等性及跨 Context 冲突 |

#1870 仍是 umbrella tracking issue；本文不声称其余 consolidated
子项已经闭合。
