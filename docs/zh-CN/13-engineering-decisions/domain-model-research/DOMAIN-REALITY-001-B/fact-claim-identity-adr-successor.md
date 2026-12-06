```yaml
---
document_metadata:
  steward: "B-DOMAIN-MODEL"
  domain: domain-model
  role: decision-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes:
        - "13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md"
      supersession_reason: "Successor decision package; the archived ADR stays byte-identical historical evidence."
      effective_date: "2026-12-06"
  authority:
    canonical_status: Candidate
    canonical_conflict_status: Under-Review
    normative_status: Informative
  bilingual_counterpart:
    source: "13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr-successor.md"
    en: "docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr-successor.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr-successor.md"
    mirrors:
      - "docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr-successor.md"
      - "docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr-successor.md"
---
```

# B ADR 后继文件 — Fact / Claim 身份与版本语义

- ADR：`B-ADR-FACT-CLAIM-001-SUCCESSOR`
- 被取代档案：`13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`
- 基线源提交：`27a68094ffd335951c325d8d721563135b0d2c9d`
- 本后继文件生效日期：`2026-12-06`
- 决策状态：OPEN
- 领域权威：B
- 必需决策权威：B、Architecture Governance
- 必需下游消费者：D、E、F、G、H、I、Storage、A
- 范围：仅涉及 Fact/Claim 身份、修订版本、快照、时间耦合及下游语义约束。
- 本文件是后继候选决议文件，不批准架构决策，不冻结 Schema、存储结构、API、Wire Contract 或实现行为。

## 1. 取代声明

本后继文件自 `2026-12-06` 起，取代下列结论作为当前 B 领域决策包的参考。取代仅限表中明确列出的范围；不删除、不改写，也不追溯性改变历史档案。

| 被取代的档案章节 | 被取代的结论或当前指导范围 | 采用后继文件的理由 |
|---|---|---|
| `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md` — `## 1. Decision boundary / 决策边界` | 将旧章节中把 Option A 表述为当前 B Owner 推荐方案的部分，替换为本后继文件汇总的候选边界和明确的 OPEN 决策边界。Claim 与 Fact 的区分继续保留。 | 后继文件在同一决策包中明确候选状态、权威边界和未获批准条件。 |
| 同一旧档案路径 — `## 2. Claim identity criterion / Claim 身份判据` | 旧档案中的 Claim 身份候选元组不再作为当前参考；由本后继文件 §2 的等价判据取代。 | 后继文件明确给出相等测试，以及身份相同/不同的判定结果。 |
| 同一旧档案路径 — `## 3. Fact identity criterion / Fact 身份判据` | 旧档案中的 Fact 身份候选元组不再作为当前参考；由本后继文件 §3 的等价判据取代。 | 后继文件将相等测试、仅改变修订版本的变化及改变身份的变化放在同一判据中。 |
| 同一旧档案路径 — `## 4. Change semantics / 变更语义` | 旧档案中的 Claim 和 Fact 变更表不再作为当前参考；由本后继文件 §4 的变更分类取代。 | 后继文件对每类变化分别说明实体身份、不可变修订版本及 MemoryVersion 快照的影响。 |
| 同一旧档案路径 — `## 5. MemoryVersion and temporal boundaries / MemoryVersion 与时间边界` | 旧档案中的 MemoryVersion 和时间耦合陈述不再作为当前参考；由本后继文件 §5 取代。 | 后继文件明确规定 MemoryVersion 及五个时间维度各自的耦合边界。 |
| 同一旧档案路径 — `## 6. Downstream constraints / 下游约束` | 旧档案中的消费者/对象约束不再作为当前参考；由本后继文件 §6 中按 Owner 列出的约束取代。 | 后继文件逐项列出 D、E、F、G、H、I、Storage 和 A，同时不转移其权威。 |
| 同一旧档案路径 — `## 7. Minimum acceptance facts / 最小验收事实` | 旧档案中的验收清单不再作为当前决策清单；由本后继文件 §7 取代。 | 后继文件汇总解决 OPEN 所需的最低决策权威、固定来源证据、消费者验收和批准记录。 |
| 同一旧档案路径 — `## 8. Decision status / 决策状态` | 旧档案中的 OPEN 状态说明仅在当前状态陈述层面由本后继文件 §8 取代；状态仍为 OPEN。 | 后继文件记录当前未批准边界，避免将后继文件发布误认为决策已获批准。 |

旧 ADR 的历史陈述、来源证据、时间戳、审查上下文和原始状态继续作为当时记录内容的证据。本后继文件不声称任何历史陈述曾经获批，也不追溯性宣告其无效。

**取代关系：** 本文件是上述结论的拟议当前后继决策包。它不改变旧 ADR 的字节、Git 状态、元数据或历史权威。后继文件通过 `lifecycle.supersession.supersedes` 字段记录前驱路径；不手工编写 `superseded_by` 字段。

**明确的不可变性声明：** 本文件不修改、不重写、不改变任何冻结档案的字节或状态。旧 ADR 和旧冲突登记簿继续作为不可变历史证据存在。

## 2. Claim 身份判据

Claim 表示具有归属关系的命题线程。两个 Claim 实例**当且仅当**以下规范化身份元组的每个组成部分全部相等时，具有相同 Claim 身份：

\[
ClaimIdentity =
(Subject,\ Predicate,\ Object,\ Polarity,\ MeaningQualifiers,\ ScopeAuthority,\ Modality,\ MeaningBearingTemporalQualification)
\]

组成部分定义如下：

1. `Subject`：命题主体的规范化身份。
2. `Predicate`：所声明关系或属性的规范化身份。
3. `Object`：对象的规范化身份，或类型化值相等。
4. `Polarity`：命题的肯定或否定极性。
5. `MeaningQualifiers`：所有会改变命题含义的限定条件。
6. `ScopeAuthority`：命题范围及适用的权威上下文。
7. `Modality`：命题属于实际、可能、意图、预测或条件状态，并且模态值必须精确相等。
8. `MeaningBearingTemporalQualification`：当声明的时间限定改变命题含义时，该时间限定必须相等。

**确定性判定规则：**

- 八个规范化组成部分全部相等：实例具有相同 `ClaimRef`。
- 至少一个身份组成部分不同：实例具有不同的 `ClaimRef`。
- 任一组成部分无法充分规范化或比较：身份保持未解决；不得自动合并或去重。
- 文本相似度、显示措辞、抽取位置、来源文档位置、置信度、Evidence 数量、认知状态和 `MemoryVersion` 编号均不独立决定 Claim 身份。

Claim 身份标识持续命题线程，而不是可变 Payload。Claim 修订版本由 `ClaimRevisionRef` 表示；MemoryVersion 中所包含的精确修订版本的不可变快照由 `ClaimSnapshot` 表示。

## 3. Fact 身份判据

Fact 表示独立可寻址的 Attestation 线程。对象被命名为 Fact，并不因此证明其所引用命题在客观上为真。

两个 Fact 实例**当且仅当**以下规范化身份元组的每个组成部分全部相等时，具有相同 Fact 身份：

\[
FactIdentity =
(AttestationSubject,\ Attestor,\ MethodVersion,\ ScopeAuthority,\ IdentityLineage)
\]

组成部分定义如下：

1. `AttestationSubject`：相同的 `ClaimRef`，以及完全相同的被鉴证 `ClaimRevisionRef` 集合。
2. `Attestor`：相同的负责鉴证主体身份。
3. `MethodVersion`：相同的鉴证方法身份及方法版本。
4. `ScopeAuthority`：相同的鉴证范围和权威上下文。
5. `IdentityLineage`：相同的鉴证身份谱系。

**确定性判定规则：**

- 五个规范化组成部分全部相等：实例具有相同 `FactRef`。
- 至少一个身份组成部分不同：实例具有不同的 `FactRef`；适用时必须记录显式谱系。
- 任一组成部分无法充分规范化或比较：身份保持未解决；不得自动合并。
- Fact 身份标识可归属的鉴证记录，不证明其 Claim 为真。

在上述五项身份组成部分保持不变时，以下内容属于 Fact 修订版本内容，而不是独立的 Fact 身份键：

- Attestation 结果或状态。
- Evidence 成员集合。
- 决策说明。
- Recorded 元数据。
- 不改变 Attestation Scope 的有效性细节。

Fact 修订版本由 `FactRevisionRef` 表示。Fact 修订版本绝不得覆盖此前已经持久化的 Fact 修订版本。

## 4. 变更语义

以下表格是候选分类规则。在本 ADR 仍为 OPEN 时，它不授权 Schema 或实现变更。

### 4.1 Claim 变更

| 变更 | Claim 实体身份 | 修订版本影响 | 快照影响 |
|---|---|---|---|
| 仅显示标签或措辞变化 | 延续；相同 `ClaimRef` | 如果持久化，则创建新的不可变 `ClaimRevisionRef` | 包含新修订版本的 MemoryVersion 保留该精确修订版本 |
| 新增支持性 Evidence，命题不变 | 延续；相同 `ClaimRef` | 新的不可变 Claim 修订版本 | 仅捕获该新修订版本的 MemoryVersion 创建新快照/引用 |
| Reported → Verified | 延续；相同 `ClaimRef` | 新的不可变 Claim 修订版本 | 既有快照保持不变 |
| Disputed → Retracted | 延续；相同 `ClaimRef` | 追加可归属的不可变 Claim 修订版本/状态转换 | 既有快照保持不变 |
| 置信度或相关性变化 | 延续；相同 `ClaimRef` | 如果持久化，则创建新的不可变 Claim 修订版本 | 只有新的 MemoryVersion 捕获该版本时，快照引用才变化 |
| Subject 变化 | 新 Claim 身份 | 新 `ClaimRef` 和显式谱系 | 为新身份创建新的快照/引用 |
| Predicate 变化 | 新 Claim 身份 | 新 `ClaimRef` 和显式谱系 | 为新身份创建新的快照/引用 |
| Object 或类型化值变化 | 新 Claim 身份 | 新 `ClaimRef` 和显式谱系 | 为新身份创建新的快照/引用 |
| Polarity 变化 | 新 Claim 身份 | 新 `ClaimRef` 和显式谱系 | 为新身份创建新的快照/引用 |
| 具有语义意义的 Qualifier 变化 | 新 Claim 身份 | 新 `ClaimRef` 和显式谱系 | 为新身份创建新的快照/引用 |
| Scope 或适用权威上下文变化 | 新 Claim 身份 | 新 `ClaimRef` 和显式谱系 | 为新身份创建新的快照/引用 |
| Modality 变化 | 新 Claim 身份 | 新 `ClaimRef` 和显式谱系 | 为新身份创建新的快照/引用 |
| 具有语义意义的 Valid Time 限定变化 | 新 Claim 身份 | 新 `ClaimRef` 和显式谱系 | 为新身份创建新的快照/引用 |

### 4.2 Fact 变更

| 变更 | Fact 实体身份 | 修订版本影响 | 快照影响 |
|---|---|---|---|
| 新增支持性 Evidence，鉴证对象和权威不变 | 延续；相同 `FactRef` | 新的不可变 `FactRevisionRef` | 仅捕获新修订版本的 MemoryVersion 创建新快照/引用 |
| 解释变化，但鉴证对象不变 | 延续；相同 `FactRef` | 新的不可变 Fact 修订版本 | 既有快照保持不变 |
| Attestation 状态变化 | 延续；相同 `FactRef` | 新的不可变 Fact 修订版本 | 既有快照保持不变 |
| 更正 Attestation 结果，原始鉴证身份不变 | 延续；相同 `FactRef` | 创建保留先前结果的不可变 Fact 修订版本 | 既有快照保持不变 |
| Attestor 变化 | 新 Fact 身份 | 新 `FactRef` 和显式谱系 | 为新身份创建新的快照/引用 |
| Method 或方法版本变化 | 新 Fact 身份 | 新 `FactRef` 和显式谱系 | 为新身份创建新的快照/引用 |
| 鉴证对象的精确 ClaimRevisionRef 集合变化 | 新 Fact 身份 | 新 `FactRef` 和显式谱系 | 为新身份创建新的快照/引用 |
| Attestation Scope 或权威上下文变化 | 新 Fact 身份 | 新 `FactRef` 和显式谱系 | 为新身份创建新的快照/引用 |
| Attestation 身份谱系变化 | 新 Fact 身份 | 新 `FactRef` 和显式谱系 | 为新身份创建新的快照/引用 |

### 4.3 不可变修订版本和快照规则

1. 实体身份（`ClaimRef` 或 `FactRef`）标识持续语义线程，而不是可变 Payload。
2. 修订版本引用（`ClaimRevisionRef` 或 `FactRevisionRef`）标识该线程的一个不可变修订版本。
3. 快照保留其所属 MemoryVersion 捕获的精确修订版本内容和精确修订版本引用。
4. 新修订版本不修改旧修订版本。
5. 新 MemoryVersion 不修改旧 MemoryVersion，也不修改其包含的任何快照。
6. 被判定为新实体身份的变化，不得仅通过递增旧实体的修订版本来表示。
7. 身份比较不确定时必须保持未解决，不得自动合并。

## 5. MemoryVersion 与时间边界

### 5.1 MemoryVersion 耦合

1. `MemoryVersion` 身份独立于 `ClaimRef` 和 `FactRef`。
2. 将 Claim 或 Fact 快照嵌入 MemoryVersion，不会创建或改变 Claim 或 Fact 身份。
3. 同一个 `ClaimRevisionRef` 可以被多个 MemoryVersion 引用，而不改变其身份。
4. 每个 MemoryVersion 都保留自己的不可变快照/引用状态。
5. 创建新的 MemoryVersion 不意味着创建新的 Claim 或 Fact 身份。
6. 创建新的 Claim 或 Fact 身份不授权改写旧 MemoryVersion。
7. 需要 Revision 级可重现性的消费者必须使用精确修订版本引用，而不能只使用实体引用或显示文本。

### 5.2 五个时间维度

| 时间维度 | 耦合边界 |
|---|---|
| Occurred Time | Occurred Time 记录所表示事件发生的时间；它不是独立身份键，但当它明确属于被声明事件或命题的语义组成部分时，会参与 Claim 身份判定。 |
| Observed Time | Observed Time 记录 Actor 或系统观察到事件或声明的时间；仅修改该时间不会创建新的 ClaimRef 或 FactRef。 |
| Recorded Time | Recorded Time 记录声明或修订版本被记录的时间；仅修改该时间不会创建新的 ClaimRef 或 FactRef，且不得将其替代为 Valid Time。 |
| Valid Time | Valid Time 记录命题或鉴证适用的时间；只有当其改变具有语义意义的命题时间限定时才改变 Claim 身份，只有当其改变 Attestation Scope 时才改变 Fact 身份。 |
| Transaction Time | Transaction Time 记录存储事务提交记录的时间；仅修改该时间不会创建新的 ClaimRef 或 FactRef，且不得将其视为 Recorded Time。 |

任何时间维度都不得相互替代。仅更正 Observed Time、Recorded Time 或 Transaction Time 属于修订/记录元数据，不会独立创建新的 Claim 或 Fact 身份。若 Fact 有效时间变化没有改变 Attestation Scope，则应表示为新的不可变 Fact 修订版本。

## 6. 下游约束与 Owner 边界

以下约束是候选语义要求。它们不在 Owner 之间转移权威，也不代表消费者已经验收。

| Owner | 所属边界 | 必须遵守的下游约束 |
|---|---|---|
| D | 规范身份分配、持久化和修订版本提交 | D 拥有规范 `ClaimRef` 和 `FactRef` 分配，并在必要决策获批后提交不可变 Claim/Fact 修订版本。其他 Owner 不得独立创建规范 Claim 或 Fact 身份。 |
| E | Compiler 派生和抽取 | E 保留候选命题来源谱系以及精确修订版本级 Evidence/Provenance 绑定；E 不独立决定或创建规范 Claim/Fact 身份。 |
| F | Runtime Retrieval、冲突检测和 ConflictSet 消费 | F 保留精确修订版本引用，在需要时对精确不兼容的 `ClaimRevisionRef` 分组，区分身份与认知分歧，并且不得推断有争议 Claim 的真伪或仅凭文本相似性合并。 |
| G | Context 和 ContextVersion 消费 | G 保留精确 MemoryVersion 和快照引用；G 不创建规范 Claim/Fact 身份，也不得静默将候选身份升级为已批准身份。 |
| H | Wire 表示和 Wire Contract | H 拥有 Wire 字段、编码和兼容性。本 ADR 不冻结 Wire 字段，也不授权 Wire Contract 变更。 |
| I | Trust、Issuer、鉴证权威和授权 | I 拥有适用的 Trust、Issuer、方法权威及授权决策。Fact 身份不能替代 I 的 Trust 或授权决策。 |
| Storage | 物理持久化和事务语义 | Storage 拥有物理持久化、原子性、持久性、恢复和 Transaction Time 语义。逻辑身份规则不代表物理实现已经验收。 |
| A | Contract Registry 和架构 Gate 记录 | A 记录精确验收工件版本、来源 Pin、批准证据和 Gate 状态。Registry 条目或 Gate 结果不能替代决策权威的批准。 |

以下对象级约束适用于上述 Owner：

- `ClaimRef` 标识命题线程，绝不标识可变 Payload。
- `ClaimRevisionRef` 标识一个不可变 Claim 修订版本。
- `FactRef` 标识可独立寻址的鉴证线程。
- `FactRevisionRef` 标识一个不可变鉴证修订版本。
- `MemoryVersion` 保留精确、不可变的 Claim/Fact 快照引用。
- `ClaimSnapshot` 保留精确 `ClaimRevisionRef` 和修订内容。
- `FactSnapshot` 保留精确 `FactRevisionRef` 和修订内容。
- `EvidenceRef` 附加到其所支持的精确 Claim 或 Fact 修订版本。
- `Provenance` 保留精确修订版本的来源和派生谱系。
- `Relation` 标识精确 Claim/Fact 端点引用及适用的修订版本语义。
- `ConflictSet` 对精确不兼容的 Claim 修订版本引用分组，不得静默合并 Claim 身份。
- `ContextEntry` 保留精确 MemoryVersion 引用，不创建 Claim/Fact 身份。
- `ContextVersion` 不得静默将 ClaimRef 或 FactRef 升级为独立批准的身份。
- `CandidateProposition` 保持在规范化之前，不能创建规范 ClaimRef 或 FactRef。
- `ExtractionIR` 保留候选来源谱系，但不决定规范身份。
- Retrieval 和去重不得仅凭文本相似性合并实例。
- 冲突检测必须区分命题身份与认知层面的分歧。
- Correction 必须保留历史修订版本和显式谱系。
- Retraction 必须追加可归属的修订/状态转换，不得隐式擦除历史身份。
- Supersession 必须保留前驱/后继引用。
- Forget 必须遵循 D/I/Storage 权威，不得利用共享身份保留可重建已遗忘内容的信息。

## 7. 决策所需最小事实

本 ADR 从 OPEN 转为已批准决策状态之前，必须取得以下事实。

| 必需决策 | 负责权威 | 最低所需证据 |
|---|---|---|
| 批准或否决 Claim 与 Fact 的独立身份边界 | B 和 Architecture Governance | 精确版本的 B ADR，以及来自授权 Architecture Governance 决策人的明确批准记录 |
| 批准或否决 Claim 身份元组及身份变化规则 | B 和 Architecture Governance；D 负责身份分配 | 精确版本的身份条款，以及 D 的规范身份分配/修订提交契约 |
| 批准或否决 Fact 身份元组及鉴证谱系规则 | B 和 Architecture Governance；I 负责 Trust 权威；D 负责身份分配 | 精确版本的 Attestation Subject、Attestor、Method/Version、Scope 和 Lineage 条款；I 的 Trust/Issuer/Authorization Policy；D 的分配契约 |
| 确认 Compiler 中立性和精确修订版本来源谱系 | E | 精确版本的抽取和 Evidence/Provenance 契约，明确规定修订版本绑定 |
| 确认 Retrieval 和 ConflictSet 消费方式 | F | 精确版本的 Retrieval 契约，以及对精确修订版本分组语义的验收 |
| 确认 Context 引用行为 | G | 精确版本的 Context Schema 和消费者验收，明确直接引用与精确 MemoryVersion 引用的选择 |
| 确认 Wire 影响或明确无 Wire 影响 | H | 精确版本的 Wire Contract 审查，并给出明确结论 |
| 确认持久化、原子性和时间存储边界 | Storage | 精确版本的持久化契约及事务/恢复验收 |
| 记录精确验收 Pin 和 Gate 影响 | A | 更新后的 Contract Registry，包含来源 Pin、验收版本、决策状态和 Gate 影响 |

### 7.1 必需的决策证据

最低决策包必须包含以下全部内容：

1. **决策权威：** 具名 B Owner 决策人和正式指定的 Architecture Governance 决策人；以及 D、E、F、G、H、I、Storage 各自契约的具名负责权威。
2. **B 来源工件：** 精确版本的 B 规范详细 ADR `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md`；精确版本的摘要 ADR `02-domain-model/ADR-001-fact-claim-semantics.md`；以及精确版本的消费者映射 `02-domain-model/fact-claim-consumer-mapping.md`。
3. **消费者工件：** 精确版本的 D 规范存储和 Memory Versioning 契约；E 抽取和 Evidence/Provenance 契约；F Retrieval 契约；G Context 契约；H Wire Contract；I Trust/Issuer/Authorization Policy；以及 Storage 持久化契约。
4. **精确决策条款：** 定义 `ClaimRef`、`ClaimRevisionRef`、`FactRef`、`FactRevisionRef`、身份变化更新、Attestation Subject、修订版本分配、精确修订版本 Evidence 绑定、时间语义和批准权威的条款。每项条款必须通过 Repository、Ref、Path、Blob SHA 和精确行范围固定。
5. **批准证据：** 具名决策权威、选定方案、精确工件版本和 Blob SHA、批准时间戳、决策范围及明确列出的例外。
6. **A 登记：** 由 A 记录精确验收版本、证据 Pin、决策状态和受影响 Gate 状态。

Owner 工件的精确行范围必须在对应 Pin 工件取回后记录；不得猜测，也不得从本后继文件推断。

候选意见、角色模拟、Owner 沉默、未经审查的镜像、成功的文档检查或历史建议均不构成批准。

## 8. 决策状态

**Decision status: OPEN**

状态保持 OPEN，原因如下：

1. Option A 被记录为 B Owner 候选方案，而不是已批准的架构决策。
2. 来源证据记录的 B Owner 详细 ADR 仍为 ADR-BLOCKED。
3. 来源证据未能证明存在具名 Architecture Governance 决策人、获批方案和批准时间戳。
4. 尚未建立 D、E、F、G、H、I 和 Storage 的完整精确版本消费者验收。
5. 尚未将所有受影响 Owner 契约的精确版本证据和行范围汇总为已批准的决策包。
6. 当前架构证据仍存在尚未解决的 Fact/Claim 语义不一致。

在 §7 所列最低事实齐备且所需权威明确批准决策之前，本文件中的全部身份规则仍属于拟议约束。

不得根据本文件推断 Schema、DDL、API、Wire Contract、实现授权、生产授权或架构冻结已经获批。

**档案保护：** 本文件不修改、不重写、不改变任何冻结档案的字节或状态。旧 `fact-claim-identity-adr.md` 和旧 `domain-semantics-conflict-register.md` 继续作为不可变历史证据。其原始内容和 Git 历史保持完整。
