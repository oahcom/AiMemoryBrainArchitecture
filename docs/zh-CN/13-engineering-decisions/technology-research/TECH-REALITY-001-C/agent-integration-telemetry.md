# Agent 集成遥测

**状态：C 负责的遥测集成要求提案。隐私、保留和审计策略仍须由 I 批准。**

## 1. 目的与权威边界

本文定义四类遥测信号之间的边界：**Traces、Metrics、Logs 和 Audit**。

四类信号服务于不同目的，具有不同的完整性、基数、隐私、保留和权威要求。它们相互补充，任何一类都不能替代其他类别。

C 负责 Agent/Provider 集成遥测要求和跨边界关联要求。I 负责身份、授权、信任治理、隐私策略和审计权威。其他领域 Owner 仍然拥有各自操作和生命周期事实的权威。

Telemetry 提供运行可观测性。仅仅因为某事件出现在 Trace 或 Dashboard 中，并不会由此产生授权、确立规范事实、证明持久化 Brain Commit 或确立 G Applied。

## 2. 四类信号

### 2.1 Traces

**目的：** 表示跨越 Agent、Inference、Provider、Tool 和 Brain 边界的因果执行流程。

Trace 是由 Spans 及其因果关系构成的采样或其他形式的收集结果。它可以包含：

- Trace 和 Span 标识；
- Parent/Child 关系或 Span Link；
- 阶段名称和有界状态属性；
- 事件时间和持续时间；
- 经批准的 Request、Attempt 或 Operation 不透明引用；
- 错误分类和传播元数据。

Trace 可能不完整，原因包括 Sampling、Span 丢失、进程故障、Context 传播缺口、Exporter 故障或保留限制。Parent/Child 关系描述观察到的因果关系，不证明业务 Transaction 已提交。

Trace Context 是关联和传播元数据，不是经过认证的 Principal、授权决策、不可变证据账本或规范 Operation 身份。

### 2.2 Metrics

**目的：** 表示用于容量、健康度、延迟和运行趋势的有界聚合测量。

在已测量且获批的情况下，Metrics 可以包含：

- Request 和 Attempt 数量；
- 延迟 Histogram 和 Time-to-First-Token；
- 按 Provider/Model Family 聚合的延迟；
- 按有界 Tool Class 统计的 Tool 持续时间；
- 聚合的 Timeout、Retry、Cancellation 和 Failure 数量；
- Outcome 分布；
- Queue Depth、Backlog 和 Queue Age；
- 已报告的 Token/Usage 总量；
- 相关 Owner 暴露的 Brain Request/Commit 路径延迟。

Metrics 应使用有界、低基数维度。不得将原始 Prompt、模型输出、Memory 内容、任意 Tool 参数、用户标识、Tenant 标识、Session ID、Request ID、Operation ID 或 Principal 标识用作 Metric Label。

Metric 是聚合测量，不是逐 Operation 的证据记录。Counter 增量或 Histogram 观察不能证明某个特定 Request、Attempt、Tool Invocation 或 Brain Operation 已成功。

### 2.3 Logs

**目的：** 提供用于故障排查和运行分析的结构化诊断事件。

在获批策略允许的情况下，Logs 可以包含：

- 事件类型和有界生命周期阶段；
- 规范化错误类别；
- Provider/Tool Family；
- 获批的不透明非敏感引用；
- Attempt 序号和持续时间；
- Validator 身份/版本和有界验证结果；
- 运行状态转换和诊断上下文。

Logs 必须具有访问控制、脱敏和导出控制。数据离开受控日志边界前必须完成脱敏。不得记录原始 Secret、凭证、API Key、Bearer Token 或未获批的个人/敏感数据。

完整 Prompt、模型输出、Memory 内容、源文档和原始 Tool 参数不是普通诊断字段。只有存在 I 批准的明确目的、Scope 和处理策略时，才允许纳入；默认不得启用。

普通 Logs 是可变的运行记录。它们可能根据运行流程被采样、轮转、聚合、丢弃、重新索引或删除。单条 Log 不是不可变 Audit 记录。

### 2.4 Audit

**目的：** 根据明确批准的完整性和保留模型，保存由 I 治理的安全、身份、授权、策略和问责证据。

Audit 记录与诊断 Logs 和 Traces 不同。其治理必须定义：

- 权威事件生产者和事件语义；
- 经过认证的 Actor/Principal 和目标 Resource 引用；
- Action、Scope、Decision 和适用 Policy/Version；
- 事件时间和记录时间；
- 完整性、Append-Only/防篡改和 Anti-Rollback 要求；
- 访问控制、职责分离和导出权威；
- 保留、删除、Legal Hold 和隐私要求；
- 对账和更正流程。

I 负责批准 Audit 语义和治理。C Telemetry 事件、OTel Span、Dashboard、应用 Log 或导出 Metric，不会仅仅因为被保留或标记为安全相关就成为 Audit 证据。

Audit 实现、完整性保证和保留策略仍为 **OPEN**，等待 I 批准。

## 3. 标识符隔离

以下身份在语义上相互独立：

| 标识符 | 含义 | 权威/来源 |
|---|---|---|
| TraceId | 一个分布式 Trace Context | OTel Instrumentation |
| SpanId / ParentSpanId | 一个 Span 及其观察到的父级 | OTel Instrumentation |
| RequestId | 一个逻辑 Request | 请求权威方 |
| AttemptId | 一个 Request 的一次执行尝试 | C/Runtime Contract |
| OperationId | 一个 Brain/领域 Operation | Brain/D 权威 |
| Idempotency Key | 特定 Operation 的去重/重放 Scope | Operation 权威方 |
| Principal | 经过认证的 Actor 身份 | I 身份权威 |
| CorrelationId | 跨边界业务/工作流关联 | 已约定 Contract |
| ProviderOperationId | Provider 分配的 Operation 句柄 | Provider（如可用） |
| ToolInvocationId | 一次 Tool Invocation | Tool Runtime |
| SessionId | Runtime/Conversation Scope | 类型化身份权威 |

必须保持以下隔离：

**`TraceId ≠ RequestId ≠ OperationId ≠ Idempotency Key ≠ Principal`**

这些值不可互换，即使实现将它们存储为形状相似的字符串，或将多个值附加到同一个 Span。

TraceId 标识 Trace，不标识逻辑 Request。RequestId 标识 Request，不标识 Brain Operation。OperationId 标识 Operation，不标识其幂等 Scope。幂等 Key 标识去重 Scope，不标识经过认证的 Actor。Principal 标识经过认证的 Actor，不标识 Trace 或 Operation。

外部 Trace Header 和 Baggage 都是不可信输入。它们必须在信任边界处经过验证、限制、清理或重新建立。它们绝不能被接受为 Principal 身份或授权的证明。

## 4. Trace 传播与 OTel Context

OpenTelemetry Context 和 W3C Trace Context 支持传播 `traceparent`、`tracestate` 等因果 Trace 元数据。Baggage 可以携带任意跨服务值，因此需要更严格的白名单、大小和内容限制。

OTel Context 是 Instrumentation Context，不替代：

- I 的认证身份和 Principal 解析；
- I 针对 Actor/Action/Resource/Scope 的授权决策；
- I 的信任注册和 Policy Epoch；
- I 的审计权威或不可变审计证据；
- Request、Attempt、Operation 或幂等身份；
- D 生命周期/Forget 权威；
- Storage Commit 证据；
- G Applied 权威。

在策略允许的情况下，OTel Span 可以记录授权决策的引用，但它不能作出该决策、认证其主体或覆盖拒绝/撤销的决策。

默认不得将内部 Trace Context 和 Baggage 转发给不可信的外部 Provider。任何转发都必须具备明确白名单、数据最小化和获批的边界行为。Baggage 不得携带 Secret、凭证、敏感 Memory、未经批准的 Principal/Tenant 标识或原始 Prompt 内容。

## 5. 隐私与内容最小化

Telemetry 应优先使用有界元数据、不透明引用和 Digest，而不是原始用户或模型内容。

以下内容默认不得进入普通 Logs 或不受限制的 Traces：

- 包含用户内容的完整 Prompt 或 Prompt Template；
- 模型生成的输出或隐藏推理；
- Memory 内容、Memory 候选或检索出的 Memory 片段；
- 源文档或任意外部记录；
- 包含敏感数据的原始 Tool 参数或 Tool 结果；
- 凭证、API Key、Bearer Token、Secret 或私钥；
- 未获批准的 Principal、Tenant 或个人标识。

内容引用或 Digest 仍可能成为可关联数据。必须根据同一获批隐私和访问策略评估；用 Digest 替代内容并不会自动使数据匿名或不受限制。

Sampling 和 Redaction 不得悄然禁用独立要求的安全或审计义务。如果无法发出必需的 Audit 事件，系统必须遵循 I 批准的失败策略，而不是将普通 Logs 或 Traces 当作替代品。

## 6. 基数、采样与保留

Metrics 应保持低基数和聚合性质。Request、用户或内容特定的值不得作为 Metric Label。

Trace Sampling 是可观测性优化。它可能降低诊断覆盖率，不得用于推断未观察到的阶段没有发生。Sampling 策略不得用于丢弃 I 单独要求的 Audit 证据。

Log Rotation、Trace Retention、Metric Aggregation 和 Audit Retention 属于不同策略。不得悄然将它们混为一个 Telemetry TTL。

在 I 批准前，以下策略决策仍为 **OPEN**：

- 收集目的和合法/获批范围；
- 允许的内容和属性白名单；
- 访问角色和导出目的地；
- 保留和删除期限；
- Legal Hold 和例外处理；
- 跨区域/数据驻留要求；
- 用户访问、更正或删除请求的处理；
- Audit 完整性和 Anti-Rollback 要求。

本文不声称任何保留期限、数据驻留保证或隐私批准。视情况，这些仍为 **NOT YET MEASURED** 或 **OPEN**。

## 7. 实现候选

以下是实现候选，不是强制架构决策：

- 用于 Instrumentation 和 W3C Trace Context 传播的 OpenTelemetry API/SDK；
- OTel Collector 或等效的受控 Telemetry Pipeline；
- 结构化且经过脱敏的应用 Logs；
- Prometheus 兼容的聚合 Metrics；
- 由 I 权威单独治理的 Audit Store 或 Ledger。

Collector、Exporter、Backend、Dashboard 和 Storage 的选择必须根据数据最小化、信任边界、访问控制、失败行为、数据驻留和 I 批准的保留策略进行评估。

包括 GenAI 专用规范在内的 OTel Semantic Conventions 都是有版本的依赖。实现应固定并记录所采用的精确 Convention/SDK 版本。某项 Convention 的存在不代表项目特定的数据收集或隐私策略已获批准。

精确 SDK/Exporter 版本、已部署拓扑、生产覆盖率、数据驻留和保留设置：**NOT YET MEASURED**。

## 8. 规范要求

以下要求定义 C 负责的集成约束。I 仍保留身份、授权、信任、隐私和审计策略的权威。

### MUST

- **TR1C-TEL-MUST-01** — Traces、Metrics、Logs 和 Audit 必须保持为四类不同信号，分别具有独立目的和处理规则。
- **TR1C-TEL-MUST-02** — Traces 必须表示观察到的因果执行关系，不得作为完整业务 Transaction 记录。
- **TR1C-TEL-MUST-03** — Metrics 必须表示有界聚合测量，并必须使用低基数维度。
- **TR1C-TEL-MUST-04** — Logs 必须是结构化诊断记录，并受脱敏、访问控制和导出控制约束。
- **TR1C-TEL-MUST-05** — Audit 必须采用由 I 治理的事件语义、身份/授权权威、完整性控制和保留策略。
- **TR1C-TEL-MUST-06** — `TraceId`、`RequestId`、`OperationId`、`Idempotency Key` 和 `Principal` 必须保持独立，不得相互替代。
- **TR1C-TEL-MUST-07** — SpanId、ParentSpanId、CorrelationId、AttemptId、ProviderOperationId、ToolInvocationId 和 SessionId 必须保留各自定义的含义和权威。
- **TR1C-TEL-MUST-08** — 外部 Trace Header 和 Baggage 必须作为不可信输入处理，并在信任边界处验证/清理或重新建立。
- **TR1C-TEL-MUST-09** — OTel Context 必须仅用于 Instrumentation/传播，不得替代 I 的身份、授权、信任或审计权威。
- **TR1C-TEL-MUST-10** — 普通 Logs 和 Traces 不得被描述为不可变审计证据，即使它们已被保留或导出。
- **TR1C-TEL-MUST-11** — 完整 Prompt、模型输出、Memory 内容和原始 Tool 参数默认不得进入普通 Logs。
- **TR1C-TEL-MUST-12** — Secret、凭证、API Key、Bearer Token 和私钥必须排除在普通 Telemetry 之外。
- **TR1C-TEL-MUST-13** — Metric Label 不得包含原始 Prompt、模型输出、Memory 内容、任意 Tool 参数、Principal 标识、Tenant 标识、Session ID、Request ID 或 Operation ID。
- **TR1C-TEL-MUST-14** — 向不可信外部 Provider 转发 Trace/Baggage 必须要求明确白名单和获批的边界行为。
- **TR1C-TEL-MUST-15** — Digest 或不透明内容引用仍必须根据获批的隐私/访问策略评估，不得假定其为匿名数据。
- **TR1C-TEL-MUST-16** — Sampling、Redaction、Rotation 和 Aggregation 不得悄然替代或抑制独立要求的 Audit 义务。
- **TR1C-TEL-MUST-17** — 保留、删除、访问、导出和 Legal Hold 行为必须遵循 I 批准的策略；批准前，隐私和保留策略必须保持 `OPEN`。

### MUST NOT

- **TR1C-TEL-MUSTNOT-01** — 系统不得仅凭 Trace Span 缺失或事件被 Sampling 排除，就推断某个执行阶段缺失或业务失败。
- **TR1C-TEL-MUSTNOT-02** — 系统不得将 TraceId 用作 RequestId、OperationId、Idempotency Key 或 Principal。
- **TR1C-TEL-MUSTNOT-03** — 系统不得将 OTel Context、Baggage 或外部 Trace Header 视为身份、授权或信任的证明。
- **TR1C-TEL-MUSTNOT-04** — 系统不得将普通 Logs、Traces、Dashboard、Metrics 或导出的 Telemetry 视为不可变 Audit 证据。
- **TR1C-TEL-MUSTNOT-05** — I 尚未批准适用策略前，系统不得声称隐私/保留策略已获批准或存在固定保留期限。

## 9. 待批准与测量状态

| 领域 | 状态 |
|---|---|
| 四类信号边界 | 已定义为 C 负责的提案 |
| 标识符隔离 | 已定义为 C 负责的集成约束 |
| OTel Context 与 I 权威的区别 | 边界已定义；I 权威不变 |
| 普通 Logs/Traces 作为 Audit 证据 | 明确不接受 |
| Prompt/模型输出/Memory 默认日志记录 | 本提案禁止 |
| 隐私策略批准 | OPEN，等待 I |
| 保留/删除策略批准 | OPEN，等待 I |
| Audit 完整性和 Anti-Rollback 设计 | OPEN，等待 I |
| 精确 SDK/Exporter 版本 | NOT YET MEASURED |
| 生产 Telemetry 拓扑和覆盖率 | NOT YET MEASURED |
| 数据驻留和已部署保留配置 | NOT YET MEASURED |
