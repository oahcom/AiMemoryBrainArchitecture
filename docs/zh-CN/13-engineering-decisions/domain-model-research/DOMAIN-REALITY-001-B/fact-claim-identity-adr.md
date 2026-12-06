- Mirror of: 13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md
- Mirror language: zh-CN
- Mirror baseline commit: 27a68094ffd335951c325d8d721563135b0d2c9d

# B ADR — Fact / Claim 身份与版本语义

- ADR: B-ADR-FACT-CLAIM-001
- Decision status: OPEN
- Domain authority: B
- Required decision authorities: B, Architecture Governance
- Required downstream consumers: D, E, F, G, H, I, Storage, A
- Baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Supersedes: 将早期 C2/I1 建议措辞替代为当前建议；但不替代当前有效的 B Owner 候选方案，也不构成对该候选方案的批准。
- Scope: 仅限领域身份语义。本 ADR 不冻结 Schema、存储结构、API、Wire Contract 或实现行为。

## 1. 决策边界

本 ADR 处理两个独立的身份问题：

1. Claim 身份：两个命题实例在什么条件下代表同一个持续命题。
2. Fact 身份：两个鉴证实例在什么条件下代表同一个持续鉴证记录。

Claim 与 Fact 不是可以互换的身份类型。

当前 B Owner 分支推荐 Option A：

- Claim 是具有归属关系的命题线程，包含不可变 ClaimRevision。
- Fact 是独立可寻址、由 Evidence 支持的 Attestation/Adjudication 对象，包含 FactRevision 和精确 ClaimRevision 引用。

这是 B Owner 候选方案，不是已经批准的架构决策。不得静默削弱或以早期 C2 建议替代 I-04/P-04 要求的概念区分。

## 2. Claim 身份判据

**拟议的确定性判据：**

两个 Claim 实例当且仅当以下规范化语义组成部分全部相等时，具有相同 Claim 身份：

1. Subject 身份。
2. Predicate 身份。
3. Object 身份或类型化值。
4. Polarity。
5. 会改变命题含义的 Qualifiers。
6. Scope 和适用的权威上下文。
7. Modality，包括实际、可能、意图、预测或条件状态。
8. 当其改变命题含义时，命题声明的时间限定。

显示文本、措辞、抽取位置、来源文档位置、置信度、Evidence 数量、认知状态和 MemoryVersion 编号均不是独立的 Claim 身份键。

**拟议身份规则：**

- 规范化命题组成部分相等：相同 ClaimRef。
- 任一身份组成部分不同：不同 ClaimRef。
- 不得仅因为自然语言措辞相似就合并不同命题。
- 身份比较不确定时必须保持未解决，不得自动去重。

## 3. Fact 身份判据

**拟议的确定性判据：**

Fact 表示独立可寻址的 Attestation 线程，而不是因为对象被命名为 Fact 就自动代表命题为真。

两个 Fact 实例当且仅当以下各项全部相等时，具有相同 Fact 身份：

1. 精确的 Attestation 对象：相同 ClaimRef 和精确的 ClaimRevisionRef 集合。
2. 负责 Attestation 的主体身份。
3. Attestation 方法身份及方法版本。
4. Attestation Scope 和权威上下文。
5. Attestation 身份谱系。

在上述五项身份组成部分保持不变时，以下内容属于 Revision 内容，而不是独立 Fact 身份键：

- Attestation 结果或状态。
- Evidence 成员集合。
- 决策说明。
- Recorded 元数据。
- 不改变 Attestation Scope 的有效性细节。

Attestation 对象、Attestor、Method/Version 或 Scope 发生变化时，必须创建不同的 Fact 身份，并在适用时建立显式谱系。

Fact 身份不证明被引用 Claim 在客观上为真。它标识一个可归属的 Attestation 记录，其权威、方法、证据和范围必须能够独立检查。

## 4. 变更语义

### 4.1 Claim 变更

| 变更 | Claim 身份 | Revision/Snapshot |
|---|---|---|
| 仅显示标签或措辞变化 | 延续 | 如果持久化，则创建新的不可变修订版本 |
| 新增 Evidence，命题不变 | 延续 | 新的不可变修订版本 |
| Reported → Verified | 延续 | 新的不可变修订版本 |
| Disputed → Retracted | 延续 | 新的不可变修订版本 |
| 置信度或相关性变化 | 延续 | 如果持久化，则创建新的不可变修订版本 |
| Subject 变化 | 新身份 | 新 ClaimRef 和显式谱系 |
| Predicate 变化 | 新身份 | 新 ClaimRef 和显式谱系 |
| Object 变化 | 新身份 | 新 ClaimRef 和显式谱系 |
| Polarity 变化 | 新身份 | 新 ClaimRef 和显式谱系 |
| 具有语义意义的 Scope 或 Modality 变化 | 新身份 | 新 ClaimRef 和显式谱系 |
| 具有语义意义的 Valid Time 限定变化 | 新身份 | 新 ClaimRef 和显式谱系 |

ClaimRef 标识持续命题线程，不标识可变 Payload。

ClaimRevisionRef 标识该线程的一个不可变修订版本。

ClaimSnapshot 是 MemoryVersion 所包含的精确修订版本的不可变表示。

### 4.2 Fact 变更

| 变更 | Fact 身份 | Revision/Snapshot |
|---|---|---|
| 新增支持性 Evidence，Attestation 对象和权威不变 | 延续 | 新 FactRevision |
| 解释变化，但 Attestation 对象不变 | 延续 | 新 FactRevision |
| Attestation 状态变化 | 延续 | 新 FactRevision |
| 更正 Attestation 结果 | 仅当原始 Attestation 身份保持不变时延续 | 创建保留历史的新 FactRevision |
| Attestor 变化 | 新身份 | 新 FactRef 和显式谱系 |
| Method/Version 变化 | 新身份 | 新 FactRef 和显式谱系 |
| Attestation 对象的 ClaimRevisionRef 变化 | 新身份 | 新 FactRef 和显式谱系 |
| Attestation Scope 变化 | 新身份 | 新 FactRef 和显式谱系 |

FactRevision 绝不得覆盖此前已经持久化的 FactRevision。

### 4.3 变更语义

ClaimRef 标识持续命题线程，不标识可变 Payload。

ClaimRevisionRef 标识该线程的一个不可变修订版本。

ClaimSnapshot 是 MemoryVersion 所包含的精确 Revision 的不可变表示。

FactRef 标识持续 Attestation 线程；FactRevisionRef 标识该线程的不可变修订版本。

FactRevision 不得覆盖此前已经持久化的 FactRevision。

上面两张变更表具有规范判定效力，但在本 ADR 正式批准前仅属于候选规则，不得作为已冻结的 Schema 契约。

## 5. MemoryVersion 与时间边界

### 5.1 MemoryVersion

1. MemoryVersion 身份独立于 ClaimRef 和 FactRef。
2. MemoryVersion 不因嵌入 Snapshot 就创建 Claim 或 Fact 身份。
3. 同一个 ClaimRevisionRef 可以被多个 MemoryVersion 引用，而不改变其身份。
4. 每个 MemoryVersion 必须保留自己的不可变 Snapshot/Reference 状态。
5. 创建新的 MemoryVersion 不意味着创建新的 Claim 身份。
6. 创建新的 Claim 身份不意味着可以改写旧 MemoryVersion。
7. 下游需要 Revision 级可重现性时，必须使用精确 Revision 引用。

### 5.2 时间维度

| 时间维度 | 含义 | 身份关联 |
|---|---|---|
| Occurred Time | 所表示事件发生的时间 | 不是独立身份键；当其明确属于所声明事件时，可能构成命题含义的一部分 |
| Observed Time | Actor 或系统观察到事件/声明的时间 | 无直接身份关联 |
| Recorded Time | 声明或修订版本被记录的时间 | 无直接身份关联 |
| Valid Time | 命题或鉴证适用的时间 | 仅当其改变命题的语义时间限定或鉴证范围时，才具有身份意义 |
| Transaction Time | 存储事务提交记录的时间 | 无直接身份关联 |

Observed Time、Recorded Time 或 Transaction Time 的更正本身不会创建新的 ClaimRef 或 FactRef。

只有当 Valid Time 属于命题含义且其更正改变该含义时，Valid Time 的变化才会创建新的 Claim 身份。

只有当 Fact 有效性变化改变 Attestation Scope 时，才会创建新的 Fact 身份。否则，该变化应表示为不可变 FactRevision。

任何时间字段都不得相互替代。Transaction Time 不得视为 Recorded Time，Recorded Time 也不得视为 Valid Time。

### 5.3 MemoryVersion 与时间边界

1. MemoryVersion 身份独立于 ClaimRef 和 FactRef。
2. MemoryVersion 不因嵌入 Snapshot 就创建 Claim 或 Fact 身份。
3. 同一个 ClaimRevisionRef 可以被多个 MemoryVersion 引用，而不改变其身份。
4. 每个 MemoryVersion 必须保留自己的不可变 Snapshot/Reference 状态。
5. 创建新的 MemoryVersion 不意味着创建新的 Claim 身份。
6. 创建新的 Claim 身份不意味着可以改写旧 MemoryVersion。
7. 下游需要 Revision 级可重现性时，必须使用精确 Revision 引用。

Occurred、Observed、Recorded、Valid 和 Transaction Time 必须保持不同语义，不得互相替代。

Observed Time、Recorded Time 或 Transaction Time 的更正本身不创建新 ClaimRef 或 FactRef。

Valid Time 只有在属于命题语义且更正改变命题含义时，才改变 Claim 身份。

Fact 的有效时间只有在改变 Attestation Scope 时才改变 Fact 身份；否则应表现为新的不可变 FactRevision。

## 6. 下游约束

本 ADR 的候选身份边界适用于以下对象及操作：

| 消费者/对象 | 约束 |
|---|---|
| ClaimRef | 标识命题线程，绝不标识可变 Payload |
| ClaimRevisionRef | 标识一个不可变 Claim 修订版本 |
| FactRef | 标识可独立寻址的鉴证线程 |
| FactRevisionRef | 标识一个不可变鉴证修订版本 |
| MemoryVersion | 必须保留精确、不可变的 Claim/Fact Snapshot 引用 |
| ClaimSnapshot | 必须保留精确 ClaimRevisionRef 和修订内容 |
| FactSnapshot | 必须保留精确 FactRevisionRef 和修订内容 |
| EvidenceRef | 必须附加到其所支持的精确 ClaimRevisionRef 或 FactRevisionRef |
| Provenance | 必须保留精确修订版本的来源和派生谱系 |
| Relation | 必须标识其精确 Claim/Fact 端点引用及适用的修订语义 |
| ConflictSet | 必须对精确的不兼容 ClaimRevisionRef 值分组；不得静默合并 Claim 身份 |
| ContextEntry | 必须保留精确 MemoryVersion 引用，不得创建 Claim/Fact 身份 |
| ContextVersion | 不得将 ClaimRef 或 FactRef 静默升级为独立批准的身份 |
| CandidateProposition | 保持在规范化之前；不能创建规范 ClaimRef 或 FactRef |
| ExtractionIR | 必须保留候选来源谱系，但不得决定规范身份 |
| Retrieval 和去重 | 不得仅凭文本相似性进行合并 |
| 冲突检测 | 必须区分命题身份与认知层面的分歧 |
| Correction | 必须保留历史修订版本和显式谱系 |
| Retraction | 必须追加可归属的修订/状态转换；绝不得隐式擦除历史身份 |
| Supersession | 必须保留前驱/后继引用 |
| Forget | 必须遵循 D/I/Storage 权威，不得利用共享身份保留可重建已遗忘内容的信息 |
| 持久化和 ID 分配 | 批准后由 D 负责规范身份分配、持久化和修订提交 |
| Compiler 派生 | E 不得独立创建规范身份 |
| Runtime Retrieval | F 不得独立判断有争议 Claim 的真伪或规范身份 |
| Context 引用处理 | G 不得创建规范 Claim/Fact 身份 |
| Wire 表示 | H 拥有其 Wire Contract；本 ADR 不冻结 Wire 字段 |
| Trust 和鉴证权威 | I 拥有适用的 Trust、Issuer 和授权决策 |
| 不可变持久化 | Storage 拥有物理事务和持久化语义 |
| Contract Registry | A 记录精确接受的版本和门禁状态 |

### 6.1 下游约束

本 ADR 的候选身份边界适用于上表列出的所有对象及操作。

所有消费者必须保留精确 Revision 身份，不得自行创建规范身份、推断事实真伪或通过文本相似性执行合并。

各 Owner 继续拥有自己的规范权威。本 ADR 不转移 D、E、F、G、H、I、Storage 或 A 的决策权限。

## 7. 最小验收事实

本 ADR 从 OPEN 转为其他状态之前，必须取得以下事实：

| 必需决策 | 负责权威 | 最低来源证据 |
|---|---|---|
| 确认 Claim 与 Fact 的独立身份边界 | B 和 Architecture Governance | 精确版本的已批准 B ADR，以及明确的 Architecture Governance 批准记录 |
| 确认 Claim 身份分配和修订提交 | D | 精确版本的规范存储和 Memory Versioning 契约 |
| 确认编译器中立性和修订来源谱系 | E | 精确版本的抽取及 Evidence/Provenance 契约 |
| 确认 Retrieval 和 ConflictSet 消费方式 | F | 精确版本的 Retrieval 契约及修订分组验收 |
| 确认 Context 引用行为 | G | 精确版本的 Context Schema 和消费者验收 |
| 确认鉴证 Trust 和 Issuer 权威 | I | 精确版本的 Trust/Issuer/Authorization Policy |
| 确认持久化和原子性边界 | Storage | 精确版本的持久化契约和事务验收 |
| 确认是否存在 Wire 影响 | H | 精确版本的 Wire Contract 审查 |
| 记录精确接受的 Pin 和门禁影响 | A | 带来源 Pin 的更新版 Contract Registry |

### 7.1 未决事项

<badge color="warning">OPEN</badge>

以下事项仍未解决：

1. 拟议的 FactRef 身份元组是否被接受为规范 Fact 身份规则。
2. 拟议的 Claim 身份元组是否被接受，且无需增加 Owner 特定例外。
3. ClaimRevisionRef 和 FactRevisionRef 的分配及持久化是否被 D 接受。
4. E 和 I 是否接受精确 Revision 级 Evidence 和 Provenance 附加方式。
5. F 是否接受 ConflictSet 分组语义。
6. 根据 G 的契约，Fact 和 Claim 引用是否可以直接出现在 ContextEntry 中，还是只能通过精确 MemoryVersion 引用出现。
7. I 是否要求对 Attestation 方法/版本及权威元组增加约束。
8. D 和 Storage 是否接受拟议的时间/身份边界。

**解决 OPEN 所需的最低事实：**

- **谁：** B Owner 和正式指定的 Architecture Governance 决策人；D、E、F、G、I 和 Storage 分别负责其消费者契约。
- **哪些文档：** B 的详细规范 ADR `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md`；B 的摘要 ADR `02-domain-model/ADR-001-fact-claim-semantics.md`；B 的消费者映射 `02-domain-model/fact-claim-consumer-mapping.md`；D 的规范存储和 Memory Versioning 契约；E 的 Extraction 和 Evidence/Provenance 契约；F 的 Retrieval 契约；G 的 Context 契约；I 的 Trust/Issuer Policy；Storage 持久化契约。
- **哪些精确行：** 定义 ClaimRef、ClaimRevisionRef、FactRef、FactRevisionRef、身份变更更新、Attestation 对象、修订分配、精确 Revision 级 Evidence 绑定和批准权威的决策条款。检索到相应 Pin 的 Owner 工件后，必须记录精确行范围。
- **批准证据：** 具名决策权威、选定方案、精确工件版本/Blob SHA、批准时间戳和明确列出的例外。

不得把候选意见、角色模拟、Owner 沉默或历史建议视为批准。

## 8. 决策状态

**Decision status: OPEN**

依据：

1. 当前 B Owner 分支将 Option A 标记为优先候选，而非已批准决策。
2. B Owner 详细 ADR 仍为 ADR-BLOCKED。
3. 当前来源没有记录具名 Architecture Governance 决策人、获批方案及批准时间。
4. 尚未建立 D/E/F/G/I/Storage 完整的精确版本消费者验收集合。
5. 当前架构文档仍存在尚未解决的 Fact/Claim 语义不一致。

本 ADR 状态为 **OPEN**。

依据：

1. 当前 B Owner 分支将 Option A 标记为优先候选，而非已批准决策。
2. B Owner 详细 ADR 仍为 ADR-BLOCKED。
3. 当前来源没有记录具名 Architecture Governance 决策人、获批方案及批准时间。
4. 尚未建立 D/E/F/G/I/Storage 完整的精确版本消费者验收集合。
5. 当前架构文档仍存在尚未解决的 Fact/Claim 语义不一致。

在这些事实取得之前，本 ADR 中的全部身份规则仍属于候选约束。不得根据本文件推断 Schema、DDL、API、Wire Contract、实现授权或架构冻结已经获批。
