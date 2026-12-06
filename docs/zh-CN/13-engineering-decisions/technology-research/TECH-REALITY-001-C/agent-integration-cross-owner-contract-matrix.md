# Agent Integration 跨 Owner 契约矩阵

**文档：** `TECH-REALITY-001-C`  
**状态：** 跨 Owner 接口约束与对账参考；不是 Owner 批准，也不是架构冻结。  
**范围：** Agent Integration（C）及其与 H、B、I、D、G 和 Storage 的接口。  
**目的：** 明确权威边界、证据范围和未解决的跨 Owner 决策，防止将 C 集成行为误认为其他权威负责的证明。

## 1. 阅读规则与权威模型

本矩阵描述从 C 集成边界可见的接口约束。它不向 C 转移权威，不批准其他 Owner 的提案，也不宣称跨 Owner 契约已经冻结。

以下 Owner 列标明相关语义决策的权威归属：

| Owner | 权威边界 |
|---|---|
| **C — Agent Integration** | Agent 编排、逻辑 Request/Attempt 协调、Handoff 报告和集成侧证据采集。C 不拥有 Provider 执行真实性或下游规范状态。 |
| **H — Provider / Inference** | 面向 Provider 的执行与推理证据、Provider/Runtime Delivery 语义，以及 H 所有的 Wire/Adapter 契约。 |
| **B — Domain / Contract** | 规范领域概念、类型化领域引用和领域层契约语义。 |
| **I — Identity / Authorization / Audit** | Principal 与 Delegation Trust、Authorization 决策和证据、Policy、Revocation，以及 I 治理的 Audit/Identity 语义。 |
| **D — Forget / Lifecycle** | 规范 Forget 语义、Lifecycle Transition、Forget Fence，以及 D 所有的 Suppression/Lineage 规则。 |
| **G — Applied / Publication** | Context Publication 与 Applied 语义，包括权威 Applied Predicate 和 Record。 |
| **Storage** | 持久化、Commit/Visibility、Transaction/Recovery 语义，以及 Storage 所有的证据持久性。 |

### 1.1 状态词汇

每个矩阵行只有一个文档状态：

- `CONSTRAINT_ONLY` — 本文规定 C 必须遵守的边界，但不代表跨 Owner 实现或契约已经被接受。
- `REFERENCE` — 本文记录现有参考规则或已观察到的区分，不构成批准、生产保证或联合冻结。
- `OPEN` — 接口或跨 Owner 决策仍未解决。该行指出必须作出决定的 Owner。

`OPEN` 单元格是有意保留的未决项。不得通过编造默认值、别名、推断权威或方便实现的假设来填补。

### 1.2 证据范围

本矩阵能够确立本文声明的边界和非等价关系。它不能独立证明其他 Owner 的实现已经部署、某个候选 Schema 已被接受、Provider 实际完成了推理，或持久状态转换已经发生。

如果无法取得 Owner 的确切契约、证据载体或消费者接受记录，正确状态仍然是 `OPEN` 或 `NOT VERIFIED`。引用候选文档或测试不等于接受决策。

## 2. 跨 Owner 契约矩阵

以下单元格中：

- **Owns** 表示相关权威归属。
- **C constraint** 表示 C 必须执行或不得声称的事项。
- **OPEN** 表示仍需作出的 Owner 决策。
- **N/A** 表示该行没有将相应语义权威分配给该 Owner；不表示该 Owner 在其他领域没有职责。

| 接口领域 | C — Agent Integration | H — Provider / Inference | B — Domain / Contract | I — Identity / Authorization / Audit | D — Forget / Lifecycle | G — Applied / Publication | Storage | 本文件能证明什么 | 本文件不能证明什么 | 文档状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| **1. Request、Attempt 与领域身份** | C 协调逻辑 Request 和 Attempt；必须保留不同的不透明引用，不得自行编造规范领域类型。 | H 在可用时提供 Provider/Runtime Identifier；不能因此推定 B 的领域身份。 | **Owns** 规范领域概念和类型化领域引用。必须决定规范类型及其领域语义。 | 拥有 Principal Identity 和 Trust，不拥有 C Request Identity。 | 拥有 Lifecycle Identity 和 Forget 专用引用。 | 拥有 Applied Identity 及其绑定规则。 | 拥有 Storage/Transaction Participant Identity 和 Durable Record Identity。 | 可以要求身份分离，并指出哪些引用需要 Owner 批准的类型。 | 不能证明 C 生成的字符串是 B 批准的类型化引用、两个不同名称的 ID 是别名，或 Trace/Correlation ID 能认证 Principal。 | `CONSTRAINT_ONLY` |
| **2. Handoff 与 Provider 执行** | C 拥有是否由其确切 Final Request 跨越 Handoff Boundary 的分类，以及 C 所有的 Handoff Outcome Evidence。 | **Owns** Provider/Runtime 执行真实性，以及执行开始、完成、失败或未知状态的权威证据。 | 定义推理结果的领域解释，不拥有 Provider 执行真实性。 | 治理受保护操作的调用授权；不制造 Provider 执行证据。 | 可以约束迟到工作在当前 Lifecycle/Forget 状态下是否仍可接受。 | 可以消费符合条件的证据作出 Applied 决策；不决定 Provider Completion。 | 按自身契约持久化证据；持久化不会创造 Provider 执行真实性。 | 可以保留 C Handoff Outcome 与 H 所有的执行证据之间的区别。 | 不能证明被接受的 Handoff 已开始或完成推理，也不能证明 Provider 终态已被持久记录。权威执行证据契约必须由 H 决定。 | `OPEN` |
| **3. Output 接收与验证** | C 可以记录 Response Bytes/Event 已接收，也可以调用明确规定的 Validator。接收必须与验证分开。 | **Owns** Provider 来源的 Response 和 Execution Evidence，包括可用时的 Provider Native Terminal/Error Metadata。 | **Owns** Domain Contract 含义和领域层有效性标准。 | 拥有受保护使用 Output 所需的 Trust 和 Authorization 要求。 | 拥有 Output 影响 Lifecycle State 之前的 Lifecycle/Forget 可采纳性检查。 | 拥有 Output 用于 Applied Context 时的接受标准。 | 拥有已存储 Output/Evidence 的持久化与检索保证。 | 可以说明 Output Receipt、Parsing 和指定 Validation Step 是不同事件。 | 不能仅因接收或解析了 Bytes，就证明内容真实、领域正确、已授权、符合 Lifecycle 条件、已 Applied 或已规范持久化。B/H 和相关下游 Owner 必须分别决定其标准。 | `OPEN` |
| **4. Authorization 与 Identity Evidence** | C 通过批准的接口消费 Authorization Decision/Evidence；不得自行签发或伪造 Authorization Evidence。 | H 可以在 H 契约内执行或报告 Provider Credential 和 Transport Authentication；这些不能替代 I Authorization。 | B 定义 Domain Principal/Reference 类型，但须服从 I 的 Identity Authority。 | **Owns** Authorization Evidence、Principal/Delegation Trust、Policy、PermissionEpoch、Revocation 和 Authorization 语义。 | D 可以要求 Forget 相关转换具备当前 Authorization Evidence；D 不签发 I Evidence。 | G 可以要求 Applied/Publication 满足 Authorization Predicate；G 不签发 I Evidence。 | Storage 按自身契约持久化 Evidence；持久化不能认证其签发者。 | 可以要求 C 在相关受保护边界携带并重新验证 I 治理的 Evidence。 | 不能证明 Principal 可信、Permission 当前有效、Revocation 未获胜，或 Authorization Receipt 有效。I 必须定义并批准 Evidence 与 Verification Contract。 | `OPEN` |
| **5. Forget 与 Lifecycle 可采纳性** | C 必须将 Forget/Lifecycle State 视为外部权威 Predicate，并在 D 指定的边界重新检查。C 不得定义 Forget 语义。 | H 执行或 Provider 迟到结果不能覆盖当前 Forget Fence。 | B 拥有 Lifecycle Record 使用的领域类型和含义。 | I 拥有 Authorization，以及 I 治理的 Global/Physical Completion Evidence；不能由 D 或 C 替代。 | **Owns** Forget 语义、规范 Lifecycle Transition、Forget Fence，以及 D 所有的 Suppression/Lineage 规则。 | 如果相关 D-owned Admissibility Predicate 未满足，G 不得将结果视为 Applied。 | Storage 按适用的 D/Storage Contract 拥有持久执行与 Commit 机制。 | 可以说明候选提交和迟到结果本身不会执行 Forget Transition，也不会清除 Forget Fence。 | 不能证明目标已 Forgotten、已物理擦除、已全局完成或可安全恢复。D 决定 Forget 语义；I 决定 I 所有的 Authorization/Completion Evidence；Storage 决定其持久执行方式。 | `OPEN` |
| **6. Canonical Commit 与持久可见性** | C 可以报告 Submission 和集成观察结果。C 不得将这些观察标记为 Canonical Commit。 | H Provider Completion 或 Delivery Evidence 不等于 Brain Commit。 | **Owns** 已提交 Operation 的规范领域/契约含义和被接受的状态转换。 | 拥有受保护 Commit Path 所需的 Authorization Evidence。 | 拥有可能阻止或限制 Commit 的 Forget/Lifecycle Predicate。 | G 拥有 Applied/Publication，且其状态与 Commit 分离。 | **Owns** Storage Contract 范围内的 Durable Commit、Transaction、Visibility 和 Recovery 语义。 | 可以保留 Provider Outcome、Canonical Operation Acceptance、Commit 和 Visibility 之间的区别。 | 不能仅凭 H Response、C Ledger Entry、ACK、Trace 或 Tool Call Success 证明 Canonical State 已提交或可见。B/Storage 必须决定并提供权威 Commit Evidence。 | `OPEN` |
| **7. G Applied 与 Publication** | C 只提供已接受接口要求的 C-owned Final Request/Handoff Evidence。C 不得声称 Operation 已 Applied。 | H 提供 H-owned Delivery/Execution Evidence；不决定 G 的 Applied Predicate。 | B 提供 G 所需的规范领域含义和类型化引用。 | I 提供适用的 Authorization/Trust Evidence；C 不能替代它。 | D 在需要时提供 Forget/Lifecycle Admissibility Evidence。 | **Owns** Applied 语义、Full Applied Predicate、Applied Identity 和权威 Applied Record。 | Storage 可以按自身契约提供持久化支持；这不会使 Storage 成为 G Applied Authority。 | 可以识别独立的 Evidence 输入，并保留 Submission 与 Applied 的边界。 | 不能从 Delivery、Materialization、Submission、Execution Start 或 Provider Completion 证明 Applied。只有 G 能决定 Applied Predicate 是否满足，以及 Applied Record 是否存在。 | `OPEN` |
| **8. Tool 执行与副作用** | C 可以编排 Tool Request 并记录集成侧 Outcome。必须区分 Proposal、Authorization、Dispatch、Execution 和已观察到的 Side Effect。 | H/Provider 可以提出 Tool Call 或报告 Provider Execution Detail；Proposal 不是 Tool Execution Receipt。 | B 定义 Operation 及其 Result 的 Domain Contract。 | **Owns** 受保护 Tool Operation 的 Authorization 和 Permission。 | D 拥有会影响 Lifecycle-managed Data 的 Operation 所受的 Forget/Lifecycle 约束。 | G 拥有后续 Applied/Publication 决策。 | Storage 拥有 Storage-backed Effect 的 Durable Commit Evidence。 | 可以要求每个阶段分别具有对应 Evidence 和 Authority。 | 不能证明 Tool 已获授权或执行、外部副作用恰好发生一次，或该副作用已提交到 Brain State。Tool Success 不等于 Brain Commit。 | `CONSTRAINT_ONLY` |
| **9. Retry、Idempotency 与迟到结果** | C 协调逻辑 Attempt，必须保留不可变 Attempt Identity、歧义状态和 Reconciliation 状态。不得把 Timeout 或缺失 ACK 转换成未调用证明。 | H/Provider 在提供相关能力时定义 Provider-side Idempotency、Operation Lookup 和 Provider Execution Evidence。 | B 决定 Contract 使用的 Domain-level Operation Identity 和语义。 | I 决定 Retry/Recovery Attempt 的 Authorization 是否仍然有效。 | D 决定迟到结果在当前 Forget/Lifecycle 状态下是否仍可采纳。 | G 决定恢复结果是否满足 Applied Contract。 | Storage 决定其契约范围内的 Durable Receipt、Commit、Replay 和 Recovery 行为。 | 可以说明 Client Retry、Provider Retry、Brain Idempotency 和外部 Exactly-once Effect 是不同问题。 | 不能保证 Exactly-once Effect，不能从 Request-shape Compatibility 推断 Provider Idempotency，也不能决定跨 Owner Retry Safety。C/H/I/D/Storage 必须先解决各自 Predicate，才能声称存在联合 Retry Policy。 | `OPEN` |
| **10. Identifier 与 Time 分离** | C 保留 Correlation、Request/Attempt Reference 的区分。C 将 Local Receipt Time 与 Source Time 分开记录。 | H 仅在实际可用且已报告时提供 Provider Event Time 和 Provider-issued Identifier。 | B 决定 Typed Domain Reference 和 Domain Event-time 语义。 | I 决定 Identity 和 Authorization Reference 语义。 | D 决定 Lifecycle Event 与 Forget 相关时间语义。 | G 决定 Applied Identity 和 Applied Event/Record Time 语义。 | Storage 决定 Durable Receipt/Commit Time 和 Ordering Evidence。 | 可以要求不透明 Identifier 与不同时间来源保持区分，并禁止用 Local Receipt Time 填补缺失的 Source Time。 | 不能证明两个 ID 等价、认证一个类型化引用，或重建未报告的 Source Timestamp。 | `REFERENCE` |
| **11. Trace、Telemetry 与 Audit Evidence** | C 可以生成集成 Trace/Telemetry，用于可观察性，并明确其来源和声明范围。 | H 可以提供 Provider/Runtime Observation 和 Identifier；这些仍然是 H 来源的 Evidence。 | B 在 Canonical Contract 使用时拥有 Domain Provenance 语义。 | I 拥有 I 治理的 Audit 和 Authorization Evidence 要求。 | D 拥有 Lifecycle/Forget Evidence 要求。 | G 拥有 Applied Evidence 和 Record。 | Storage 拥有已存储 Evidence 的 Durability/Retention 语义。 | 可以区分 Trace/Correlation Observation 与 Owner-issued Evidence，并指出每类 Record 应由哪个 Authority 提供。 | 不能仅凭 Trace 存在或 Telemetry Event 已发出，就证明存在不可变 Audit Trail、持久 Retention、Issuer Authenticity 或 Canonical State Transition。 | `REFERENCE` |
| **12. BMCP Phase 1 只读边界** | C 集成不得将本矩阵当作写入 Canonical Memory 或绕过适用只读边界的授权。 | H Provider Execution 不授予 BMCP 写权限。 | B Domain Contract 不因本研究而被修改。 | I Authorization 不会因 Tool Discovery 或成功调用而自动授予。 | D Lifecycle/Forget Authority 不会委托给 C。 | G Applied Authority 不会委托给 C。 | Storage Write/Commit Authority 不由本文授予。 | 可以明确保留已声明的 Phase 1 BMCP Read-only 约束。 | 不能授权 Write Path、建立新的例外或批准生产 Mutation Workflow。任何变更都需要相关 Owner 的决策和批准。 | `CONSTRAINT_ONLY` |

## 3. 强制语义分离

以下状态彼此不同。不得将它们合并成一个 Success Flag，也不得从其中一个状态推断另一个状态：

`HANDOFF_ACCEPTED ≠ Inference Completed ≠ Output Received ≠ Validated ≠ Brain Commit ≠ G Applied`

具体区分如下：

1. **`HANDOFF_ACCEPTED`** — C 有证据表明确切 Handoff 在相关边界被接受。它不能证明 Inference 已开始或完成。
2. **`Inference Completed`** — 必须根据 H-owned Contract 取得权威 H/Provider Execution Evidence。C 不能仅凭 Handoff Success 决定此状态。
3. **`Output Received`** — 记录 Response Content 或 Stream Event 已到达接收端。Receipt 不证明内容完整、有效或可信。
4. **`Validated`** — 表示指定 Validation Process 已按其明确契约完成。仅完成结构解析不能证明领域正确性或内容可信。
5. **`Brain Commit`** — 必须具备 B 和 Storage 定义的 Canonical Commit/Visibility Evidence。Provider Completion 和 Tool Success 都不充分。
6. **`G Applied`** — 必须满足 G 的权威 Applied Predicate 并具备相应 Record。C、H、B、I、D 和 Storage 均不能单独声明该状态。

另外两项非等价关系同样具有强制性：

- `Verified Read ≠ Content Trusted` — Read Success 只能证明相关读取操作成功，不能证明返回内容可信或可采纳。
- `Tool Success ≠ Brain Commit` — Tool 返回成功不能证明对应 Canonical Brain Operation 已提交或可见。

## 4. 未解决的跨 Owner 决策

在指定权威发布或接受确切契约之前，以下项目必须保持开放。本列表记录决策依赖，不要求任何 Owner 采用特定设计。

| 未决项 | 所需决策 Owner | 必须解决的内容 | C 不得假设的内容 |
|---|---|---|---|
| Request/Attempt 领域类型 | B，C 作为消费者 | 规范类型化引用及其领域语义。 | C-local Identifier 自动成为规范领域身份。 |
| Provider Execution Evidence | H | 权威执行生命周期 Evidence、Issuer、Evidence Carrier、Terminal-state 语义，以及不可用/未知状态处理。 | Handoff Acceptance、Transport Success 或 Response Fragment 表示 Inference Completed。 |
| Output Validity 与 Admissibility | B 和 H；适用时包括 I/D/G | Provider Evidence Provenance、Domain Validation Contract、Trust Requirement 和下游 Acceptance Condition。 | Parsing 或 Schema Conformance 本身使内容可信或可采纳。 |
| Authorization Evidence | I | Evidence Format、Issuer/Trust、Currentness、Revocation 和 Protected-boundary Verification。 | C 可以创建 Authorization Receipt，或 Provider Credential 等价于 I Authorization。 |
| Forget 与迟到结果处理 | D；I 和 Storage 负责各自权威边界 | D-owned Forget Semantics/Fence、I-owned Authorization/Completion Evidence，以及 Storage-owned Durable Enforcement。 | 迟到结果、成功读取或 C-side Status 可以清除 Forget Fence。 |
| Canonical Commit | B 和 Storage | Domain Acceptance Semantics、Durable Commit Evidence、Visibility 和 Recovery。 | Provider Execution、C Outcome Recording、ACK 或 Tool Success 就是 Commit。 |
| G Applied | G，以及相关 Evidence Consumer | Applied Predicate、所需 Evidence Binding、Authoritative Identity 和 Applied Record。 | Submission、Delivery、Materialization 或 Execution Start 就是 Applied。 |
| Retry 与 Recovery | C、H、I、D、Storage，各自在其权责范围内 | Attempt Identity、Provider Idempotency Evidence、Current Authorization、Lifecycle Admissibility 和 Durable Reconciliation。 | Timeout 证明 NOT_INVOKED、Retry 必然安全，或 Exactly-once Effect 已得到保证。 |
| Evidence Retention 与 Audit | I 和 Storage，以及各 Evidence Producer Owner | Issuer Authenticity、Retention、Immutability、Access 和 Durability 要求。 | Trace 或 Telemetry Record 自动成为不可变 Audit Record。 |
| 跨 Owner Wire Mapping | 所有字段或语义参与映射的 Owner | 确切字段含义、Identity Binding、Provenance、Version Compatibility 和明确的 Consumer Acceptance。 | 名称相似的字段就是别名，或一个 Schema Family 可以替代另一个。 |

## 5. 证据与变更控制要求

在跨 Owner 接口被描述为已接受或已冻结之前，其 Evidence Record 应标明：

- Owner-authoritative Contract 及确切版本或不可变 Artifact Reference。
- Producing Owner 和 Consuming Owner。
- 交换字段及其确切语义。
- Issuer、Identity、Provenance 和 Validation 职责。
- 缺失值处理，包括适用时的 `UNKNOWN`、`UNAVAILABLE` 和 `NOT_REPORTED`。
- Consumer 对确切 Contract Version 的明确接受。
- 适用于被测试版本、配置和条件的 Conformance Evidence。
- 对 I Authorization、D Lifecycle/Forget、G Applied、B Domain Semantics 或 Storage Durability 的未解决依赖。

本地测试、源码级比较、Schema Validator、Candidate Decision 或通过的有限 CI Run，只能支持其实际测试的范围。它们均不能独立确立联合 Owner Acceptance 或生产行为。

对 Owner-owned Field、Status、Lifecycle Predicate、Authorization Rule、Applied Condition 或 Durable Commit Contract 的变更，必须由相应 Owner 决定。C 可以报告不兼容或请求澄清；C 不得静默重新定义字段或提供替代语义。

## 6. 规范性约束

- **TR1C-001 — 权威归属：** 每项语义决策 **MUST** 由指定 Owner 负责。C **不得** 声称拥有 H 推理真实性、I Authorization Evidence、D Forget 语义、G Applied 或 B/Storage Canonical Commit 的权威。  
  中文：每项语义决策 **MUST** 由指定 Owner 负责。C **不得** 声称拥有 H 推理真实性、I Authorization Evidence、D Forget 语义、G Applied 或 B/Storage Canonical Commit 的权威。

- **TR1C-002 — Handoff 边界：** `HANDOFF_ACCEPTED` **不得** 被视为 `Inference Completed`。C **MUST** 报告 Handoff Evidence，但不得将其升级为 H 所有的 Execution Truth。  
  中文：`HANDOFF_ACCEPTED` **不得** 被视为 `Inference Completed`。C **MUST** 报告 Handoff Evidence，但不得将其升级为 H 所有的 Execution Truth。

- **TR1C-003 — Output 边界：** `Output Received` **MUST** 与 `Validated` 保持区分；接收或解析 **不得** 被视为内容可信或符合领域语义的证明。  
  中文：`Output Received` **MUST** 与 `Validated` 保持区分；接收或解析 **不得** 被视为内容可信或符合领域语义的证明。

- **TR1C-004 — Authorization：** Authorization Evidence **MUST** 由 I 签发并治理。C **不得** 自行创建、伪造或替代 Authorization Evidence。  
  中文：Authorization Evidence **MUST** 由 I 签发并治理。C **不得** 自行创建、伪造或替代 Authorization Evidence。

- **TR1C-005 — Forget：** Forget 语义和规范 Lifecycle Transition **MUST** 由 D 负责。C **不得** 定义、覆盖或清除 D 所有的 Forget State。  
  中文：Forget 语义和规范 Lifecycle Transition **MUST** 由 D 负责。C **不得** 定义、覆盖或清除 D 所有的 Forget State。

- **TR1C-006 — Applied：** 只有 G 能决定其 Applied Predicate 和权威 Applied Record 是否满足。C **不得** 根据 Submission、Delivery 或 Execution Evidence 声称 `G Applied`。  
  中文：只有 G 能决定其 Applied Predicate 和权威 Applied Record 是否满足。C **不得** 根据 Submission、Delivery 或 Execution Evidence 声称 `G Applied`。

- **TR1C-007 — Canonical Commit：** Canonical Commit 语义以及 Durable Commit/Visibility Evidence **MUST** 由 B/Storage 在各自权威范围内决定。C **不得** 从 Provider Outcome 或 Tool Success 推断已经提交。  
  中文：Canonical Commit 语义以及 Durable Commit/Visibility Evidence **MUST** 由 B/Storage 在各自权威范围内决定。C **不得** 从 Provider Outcome 或 Tool Success 推断已经提交。

- **TR1C-008 — Trust：** `Verified Read` **不得** 被视为 `Content Trusted`。Trust 和 Admissibility **MUST** 遵循适用的 Owner 治理检查。  
  中文：`Verified Read` **不得** 被视为 `Content Trusted`。Trust 和 Admissibility **MUST** 遵循适用的 Owner 治理检查。

- **TR1C-009 — Tool Effects：** 除非相关 Authority 提供相应 Evidence，否则 `Tool Success` **不得** 被视为 `Brain Commit`、Exactly-once Execution 或外部副作用已经发生的证明。  
  中文：除非相关 Authority 提供相应 Evidence，否则 `Tool Success` **不得** 被视为 `Brain Commit`、Exactly-once Execution 或外部副作用已经发生的证明。

- **TR1C-010 — Identity 与 Time：** C **MUST** 保持不透明 Identifier 之间的区分及 Source-time Provenance。C **不得** 混用 Identifier 或编造缺失的 Source Timestamp。  
  中文：C **MUST** 保持不透明 Identifier 之间的区分及 Source-time Provenance。C **不得** 混用 Identifier 或编造缺失的 Source Timestamp。

- **TR1C-011 — 未决决策：** 任何尚未解决的跨 Owner Mapping **MUST** 保持 `OPEN`，直到相关 Owner 明确决策且 Consumer 接受确切 Contract。C **不得** 用假定默认值填补未解决的单元格。  
  中文：任何尚未解决的跨 Owner Mapping **MUST** 保持 `OPEN`，直到相关 Owner 明确决策且 Consumer 接受确切 Contract。C **不得** 用假定默认值填补未解决的单元格。

- **TR1C-012 — 不转移权威：** 本矩阵 **不得** 冻结其他 Owner 的决策、授予生产权限，或将 Phase 1 BMCP 扩展为只读之外的行为。  
  中文：本矩阵 **不得** 冻结其他 Owner 的决策、授予生产权限，或将 Phase 1 BMCP 扩展为只读之外的行为。

## 7. 结论

本矩阵建立的是边界纪律，而不是统一的跨 Owner 实现契约。C 负责准确报告集成侧 Request、Attempt、Handoff 和 Observation。H 仍是 Provider/Inference Execution Truth 的权威；B 负责 Domain Contract；I 负责 Authorization Evidence；D 负责 Forget/Lifecycle Semantics；G 负责 Applied；B/Storage 则在各自范围内负责 Canonical Commit 和 Durable Visibility。

未决行必须保持开放，直到指定 Owner 决定确切语义且消费者接受相应版本。不得从 Handoff Success、Output Receipt、Validation Step、Tool Response、Trace 或 Local Test 推断另一个 Authority 所有的 Evidence。
