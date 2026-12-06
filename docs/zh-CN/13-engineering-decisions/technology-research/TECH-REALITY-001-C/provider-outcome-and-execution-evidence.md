# Provider Outcome 与执行证据

**状态：C 负责的集成要求提案。尚未完成跨 Owner Wire Freeze，不构成实现批准或生产部署证据。**

## 1. 目的与权威边界

本文定义请求经过 Agent、推理 Provider、Tool Runtime、Memory Brain 和 G Applied 边界时，各阶段必须能够独立观察和判定的要求。

本文细化 C 负责的集成要求，不替代其他 Owner 的规范权威：

- **C** 负责 Agent/Provider 集成、Request 和 Attempt 关联、Handoff 分类及集成边界证据要求。
- **B** 负责类型化领域含义和认识论区别。
- **D** 负责规范生命周期和 Forget 决策。
- **E** 负责派生记忆生产。
- **G** 负责 ContextVersion 和 Applied 判定。
- **H** 负责 BMCP Schema、Wire Protocol 和协议 ACK。
- **I** 负责身份、授权、信任治理和隐私策略。
- **Storage** 负责持久化 Commit 和可见性机制。
- **A** 负责系统集成和部署决策。

C 负责的观察不能确立其他权威所有者负责的结果。Provider 响应不能确立 Brain Commit 或 G Applied。

## 2. 九个不可合并阶段

完整生命周期为：

**Request → Attempt → Handoff → Provider Execution → Output Receipt → Validation → Tool Execution → Brain Commit → G Applied**

以上九个阶段必须保持独立。不得将它们合并为单一的 `success`、`completed` 或 `failed` 状态。每个阶段都有自己的身份或证据、Owner、结果和完成判据。只有在明确判定适用性后，某阶段才可以标记为不适用；不得从遥测缺失推断阶段不存在。

### 2.1 Request

Request 是上游调用者请求的逻辑推理或 Agent 操作。它表达调用者的意图和范围，不代表 Provider 已被调用。

Request 的身份必须独立于任何单次执行 Attempt。根据获批的数据策略，应记录：

- 稳定的 Request 身份；
- 由 I 确立的认证调用者/Principal 引用；
- 操作目的和声明的 Scope；
- 不可变逻辑输入引用或 Digest；
- 适用策略和授权上下文引用；
- 创建时间和负责该请求的权威方。

Request 可以存在而没有任何 Attempt。创建 Request 不证明已经联系 Provider。

**Request 判定：** `REQUEST_RECORDED` 表示逻辑请求已由其 Owner 权威记录或持久化，不表示执行已经开始。

### 2.2 Attempt

Attempt 是执行某个 Request 的一次独立、可识别尝试。一个 Request 可以有多个 Attempt，但每个 Attempt 都必须拥有自己的不可变身份和证据。

Attempt 应记录：

- Attempt 身份及其父 Request 身份；
- 本次 Attempt 选择的 Provider 和 Model 引用；
- Adapter/Runtime 版本；
- 精确 Request Digest 和不可变最终请求引用；
- Provider 幂等作用域和 Key 引用（如受支持）；
- 授权和策略决策引用；
- Attempt 创建时间及重试链路。

仅仅因为新尝试使用相同 Request，并不意味着它是旧 Attempt 的延续。重试资格必须根据权威证据确定，不能从客户端超时推断。

**Attempt 判定：** `ATTEMPT_CREATED` 表示独立 Attempt 记录已存在，不证明 Handoff 或 Provider Execution 已发生。

### 2.3 Handoff

Handoff 是 C 将精确的不可变最终请求提交给指定 Provider 时发生的边界跨越事件。Handoff 证据描述提交和接受情况，不描述模型执行。

历史 C Handoff Outcome 词汇如下：

| Outcome | 含义 | 必须采用的解释 |
|---|---|---|
| `HANDOFF_ACCEPTED` | 证据证明 Provider 接受了已提交的 Attempt | 仅代表 Handoff 事实被接受；Provider Execution Completion 仍是独立阶段 |
| `HANDOFF_REJECTED` | 权威 Provider 拒绝证据证明该 Attempt 未被接受 | 不代表其他 Attempt 的结果 |
| `NOT_INVOKED` | 正向证据证明该 Attempt 未跨越 Provider Egress 边界 | 必须有明确的未发生 Handoff 证据 |
| `UNKNOWN` | 无法确定是否跨越边界或无法确定其权威结果 | 保留不确定性并进行对账 |
| `IN_DOUBT` | Handoff 或外部副作用可能已发生，但无法取得权威结果 | 对账前不得自动过期；抑制不安全的新 Attempt |

`HANDOFF_ACCEPTED` **不等于** `Inference Completed`。它不能证明生成已经开始、已经完成、产生了完整响应或通过了验证。

超时、ACK 丢失、Socket 关闭、进程崩溃、队列为空、本地记录缺失或 Provider 查询不可用，都不是证明 `NOT_INVOKED` 或 `HANDOFF_REJECTED` 的正向证据。

**Handoff 判定：** 只有根据 C 负责的 Handoff 边界证据才能分类 Handoff Outcome。Provider Execution 状态必须单独记录。

### 2.4 Provider Execution

Provider Execution 是 Provider 侧针对已接受或可能已接受的 Attempt 所经历的执行生命周期。

存在权威 Provider/Runtime 证据时，应独立记录观察到的生命周期：

- `EXECUTION_NOT_REPORTED`；
- `EXECUTION_STARTED`；
- `EXECUTION_RUNNING`；
- `EXECUTION_COMPLETED`；
- `EXECUTION_FAILED`；
- `EXECUTION_CANCELLED`；
- `EXECUTION_UNKNOWN`。

这些是证据状态，不得从 Handoff 状态推定。如果 Provider 不暴露执行生命周期，必须明确记录这一限制。不得根据 HTTP 响应、提交接受、经过时间或客户端 Stream 关闭来伪造开始或完成事件。

Provider 可以报告执行完成，但调用者仍可能没有收到完整输出。反过来，收到输出也不能独立证明 Provider 内部执行生命周期已完全明确。

**Provider Execution 判定：** 只有符合 Provider 声明语义的权威执行完成证据才能确立完成。如果证据不可用，应使用 `UNKNOWN` 或 `NOT_REPORTED`，不得虚构终态。

### 2.5 Output Receipt

Output Receipt 是接收边界观察到字节、结构化输出或 Stream 内容到达的事件。

Output Receipt 与 Provider Execution 分离，也与 Validation 分离。

应按适用情况记录：

- 原始 Attempt 身份；
- Provider Operation/引用（如可用）；
- Receipt 事件身份和来源时间戳；
- 接收系统记录的接收时间；
- Stream 或响应完整性；
- 内容引用和完整性 Digest；
- Transport 和 Framing 元数据；
- 明确的 Partial、Missing、Malformed 或 Unavailable 状态。

Receipt 状态应区分 `OUTPUT_COMPLETE`、`OUTPUT_PARTIAL`、`OUTPUT_MISSING`、`OUTPUT_INVALID_FRAMING` 和 `OUTPUT_NOT_REPORTED`。

Partial Stream 不等于完整响应。Transport Envelope 成功解析不证明内容有效或可信。

**Output Receipt 判定：** 只有满足声明的响应/Stream 完成条件，且收到的内容绑定到原始 Attempt，才能判定 Receipt 完整。

### 2.6 Validation

Validation 用于确定接收的输出是否满足声明的结构、领域、安全和来源要求。它不能由 Receipt 或 Provider Execution Completion 推定。

Validation 证据必须标识：

- 正在验证的精确输出引用和 Digest；
- Schema/Parser 及 Validator 身份和版本；
- 验证策略和规则集版本；
- 验证时间和验证权威；
- 各项检查结果或稳定结果引用；
- 明确的拒绝、部分验证或未运行状态。

至少应区分：

- 结构解析；
- 声明格式/Schema 验证；
- 相关领域权威负责的领域验证；
- 安全与策略验证；
- Provenance 和源完整性检查。

Parser 成功只能证明输入符合该 Parser 接受的结构，不能证明事实正确、授权有效或符合规范记忆资格。

模型自我批评、模型置信度、Provider 元数据，以及同一输出的重复副本，都不构成独立验证。

**Validation 判定：** `VALIDATED` 仅适用于精确的输出 Digest 和声明的验证 Scope。输出一旦改变，就必须产生新的验证事件。

### 2.7 Tool Execution

Tool Execution 是经过独立授权并留有独立证据的操作。模型生成的 ToolCallProposal 不等于 Tool Invocation，推理验证通过也不代表 Tool 已获授权。

执行前：

- I 授权必须确立认证 Principal、Action、Resource、Scope 和适用策略；
- Tool Runtime 必须为该 Invocation/Execution 分配自己的身份；
- 精确参数或不可变参数引用必须绑定到该 Invocation；
- 必须检查适用的 D 生命周期和 Forget 限制；
- 必须明确副作用和幂等语义。

执行期间及之后，必须将 Invocation、Authorization、Start、Completion、Failure、Cancellation 和 Result 证据作为独立观察保存。

Tool Outcome 至少必须区分：

- `TOOL_NOT_INVOKED`；
- `TOOL_AUTHORIZATION_DENIED`；
- `TOOL_EXECUTION_STARTED`；
- `TOOL_EXECUTION_SUCCEEDED`；
- `TOOL_EXECUTION_FAILED`；
- `TOOL_EXECUTION_UNKNOWN`；
- `TOOL_EXECUTION_IN_DOUBT`；
- `TOOL_EXECUTION_CANCELLED`。

Tool Result 是关于 Tool 操作的证据，不会自动成为已验证事实、Brain Commit 或 G Applied 事件。

**Tool Execution 判定：** 只有 Tool Runtime 的权威完成证据才能证明成功。如果副作用可能已经发生但无法确定，应保留 `IN_DOUBT` 并进行对账，不得盲目重试。

### 2.8 Brain Commit

Brain Commit 是相关 Brain、D、Storage 和 I 权威下的规范写入/提交决策及持久状态转换。

C 可以提交候选内容或集成请求，但这不会赋予 C、Agent、Provider 或 Tool 提交规范 Memory 的权威。

Brain Commit 决策必须标识：

- 规范 Operation 及其负责的权威方；
- 精确候选/输入引用和 Digest；
- 相关授权决策和 Principal；
- D 生命周期/Forget 决策及当前 Fence/Version；
- 适用的 Storage Transaction 或 Commit 引用；
- Commit 结果和持久可见性证据；
- 权威事件时间和记录时间。

Commit Preparation、Validation 或 Queue Admission 都不是 Commit。Provider 响应成功或 Tool 执行成功也不是 Commit。

#### 提交边界内重新验证

所有写操作依赖的 CAS、Lease、Version、Fencing、Lifecycle、Authorization 和其他权威前置条件，都必须在实际 Commit 边界重新验证。

仅在准备阶段执行检查是不充分的。并发 Writer、Lease 到期、撤权、Forget、策略变化、重试或恢复，都可能导致准备与提交之间的状态发生变化。

因此，Commit 操作必须在其线性化/提交边界确立所依赖的条件仍然有效。如果某项条件无法与 Commit 原子地重新验证，则写入路径必须采用 Owner 批准的串行化或 Fencing 机制，提供等效保证。过期的预检查结果不得授权写入。

CAS 失败、Lease 过期、Fence 变化、授权撤销或生命周期条件变化，都必须阻止 Commit，并产生明确的冲突/拒绝/需要重试结果。重试必须由相关权威重新评估。

**Brain Commit 判定：** `COMMITTED` 必须有权威持久化 Commit 证据。`PREPARED`、`ACCEPTED`、`QUEUED` 或 `VALIDATED` 不得报告为已提交。

### 2.9 G Applied

G Applied 是独立判定：相关已提交状态是否已根据 G 的权威应用到适用的 ContextVersion 或上下文纳入边界。

它不能由以下事件推定：

- Request 创建；
- Attempt 创建；
- `HANDOFF_ACCEPTED`；
- Provider Execution 完成；
- Output Receipt；
- Validation；
- Tool Execution 成功；
- Brain Commit；
- 非 G Owner 的 API 成功响应或 ACK。

G Applied 证据必须绑定相关规范 Operation/Commit 引用、适用 ContextVersion，以及 G 负责的 Applied 决策或 Receipt。

如果 G 尚未提供权威证据，应根据情况标记为 `NOT_YET_APPLIED`、`UNKNOWN` 或 `NOT_REPORTED`。C 不得根据上游事件伪造 Applied 结果。

**G Applied 判定：** 只有 G 能确立 Applied 判定。Brain Commit 和 G Applied 必须保持为两个独立结果。

## 3. 跨阶段证据与身份

证据图必须保留各身份之间的关系，不得将不同身份合并。

| 证据/身份 | 用途 | 权威方 |
|---|---|---|
| RequestId / RequestRef | 逻辑请求身份 | 请求权威方 |
| AttemptId / AttemptRef | 一次执行尝试 | C/Runtime 合同 |
| ProviderRef / ModelRef | 配置的 Provider 和 Model 身份 | 集成配置 |
| ProviderOperationRef | Provider 分配的执行句柄 | Provider（如可用） |
| HandoffEvidenceRef | C Handoff 边界证据 | C |
| OutputRef / OutputDigest | 接收内容和完整性引用 | 接收边界 |
| ValidationRef | 验证事件和 Scope | 声明的 Validator/Owner |
| ToolInvocationId | 一次 Tool Invocation | Tool Runtime |
| OperationId | 一个 Brain 领域 Operation | Brain/D 权威 |
| CommitRef | 规范持久化 Commit | Storage/Brain 权威 |
| ContextVersion | 正在评估的 Context 版本 | G |
| AppliedEvidenceRef | G Applied 决策证据 | G |
| TraceId / CorrelationRef | 因果追踪或跨边界关联 | Instrumentation/Contract |

RequestId、AttemptId、OperationId、ProviderOperationRef、ToolInvocationId、TraceId、CorrelationRef、幂等 Key 和 Principal 都是不同标识。任何一个都不得替代另一个。

### 3.1 最小证据记录

证据记录应在适用时包含：

- 事件身份和事件类型；
- 阶段身份和父阶段引用；
- 来源/Owner 权威；
- 来源事件时间与本地 `recorded_at`，分别保存；
- 不可变载荷引用和 Digest，而非不受限制的原始内容；
- Outcome 以及明确的不确定/缺失数据状态；
- Schema、Validator、Adapter 或 Policy 版本；
- Authorization、Lifecycle、Fencing 和 Commit 引用；
- 重试链路和幂等 Scope；
- Provenance 和 Reconciliation 引用。

在可用且安全的情况下，应保留 Provider 原生元数据。缺失值必须使用明确语义：

| 状态 | 含义 |
|---|---|
| `UNAVAILABLE` | 来源或能力无法提供该字段 |
| `NOT_REPORTED` | 支持该字段，但本次观察中未提供 |
| `UNKNOWN` | 系统无法确定该值 |
| `NOT_APPLICABLE` | 该字段不适用于此事件 |

不得用零、空字符串、伪造时间戳或猜测的 Provider 标识替代缺失证据。

## 4. 重试、幂等与对账

重试是一次新的执行决策，不是超时的自动后果。

重试决策必须考虑：

1. Attempt 的当前权威状态；
2. 先前 Handoff 是否跨越 Egress 边界；
3. Provider 幂等和查询保证；
4. 可能存在的外部副作用；
5. 当前 I 授权；
6. 当前 D 生命周期/Forget 限制；
7. 当前 Request、Policy 和 Lease/Fence 条件。

如果 Handoff 可能已经发生，创建新 Attempt 前必须先使用同一个 Attempt 和 Provider 幂等 Key 进行对账。如果 Provider 无法权威地识别或对账同一操作，应保留 `IN_DOUBT`；不得声称实现 Exactly-Once。

Provider 幂等和 Brain 幂等属于不同命名空间和权威。两者都不能推导出跨外部副作用的 Exactly-Once 执行。

迟到结果必须作为新不可变观察追加，并关联原 Attempt。相同结果的重复观察可以引用原 Digest。冲突结果必须同时保留并标记为需要对账；Last-Write-Wins 不是可接受的证据策略。

Cancellation 是停止请求。它不能证明 Provider Execution 已停止、Tool 副作用已回滚，或 Brain Operation 在 Commit 前已取消。

## 5. 历史证据与当前状态

历史 H 1.2.15 材料包括有界的本地 Validator 和 CI 证据。这些材料仅作为历史工程证据。

这些历史证据不能证明：

- 当前生产环境部署了 H 1.2.15；
- 当前 H Wire 已冻结或 C/H 已联合接受；
- 生产 Issuer Authentication 或 Key 注册/托管；
- 实时 Gateway 强制执行；
- 生产 Replay/Anti-Rollback 保证；
- 与 I、D 或 Storage 的已部署集成；
- Provider 到 Brain 再到 G Applied 的端到端完成。

因此，H 1.2.15 必须描述为历史候选/测试参考，不得描述为当前生产部署的权威。当前部署和跨 Owner 接受状态：**NOT YET MEASURED**。

除非有独立、精确、当前且由 Owner 授权的证据支持，否则以下事项仍未得到证明：

- 生产 Provider Handoff 和 Execution 集成；
- 端到端阶段证据连续性；
- 已部署 Brain/Storage 路径中的提交边界原子重新验证；
- 端到端 G Applied 证据；
- 生产 Exactly-Once 外部副作用行为。

## 6. 规范要求

以下要求是本文提出的 C 负责集成要求。它们本身不冻结其他 Owner 的 Schema、Wire Contract、授权策略、生命周期语义或实现。

### MUST

- **TR1C-POE-MUST-01** — Request、Attempt、Handoff、Provider Execution、Output Receipt、Validation、Tool Execution、Brain Commit 和 G Applied 九个生命周期阶段必须保持独立可识别、独立可判定。
- **TR1C-POE-MUST-02** — Request 必须拥有独立于所有 Attempt 和 Provider Operation 的逻辑身份。
- **TR1C-POE-MUST-03** — 每个 Attempt 必须拥有自己的不可变身份、父 Request 引用和 Outcome 证据。
- **TR1C-POE-MUST-04** — Handoff 分类必须基于 C 负责的 Egress 边界证据，不得仅根据下游输出或超时推断。
- **TR1C-POE-MUST-05** — `HANDOFF_ACCEPTED` 必须仅表示 Handoff 事实被接受，不得解释为 Inference Completed。
- **TR1C-POE-MUST-06** — Provider Execution 生命周期必须与 Handoff 分开记录；缺少权威生命周期证据时，必须使用明确的 Unknown/Not Reported 状态。
- **TR1C-POE-MUST-07** — Output Receipt 必须与 Provider Execution 分开记录，并保留 Partial、Missing 和 Complete 响应之间的区别。
- **TR1C-POE-MUST-08** — Validation 必须绑定精确的接收输出引用/Digest，并标识验证 Scope、规则和结果。
- **TR1C-POE-MUST-09** — Tool Authorization、Invocation、Execution 和副作用 Outcome 必须独立标识并留证。
- **TR1C-POE-MUST-10** — Brain Commit 只能由相关规范权威和持久化 Commit 证据确立。
- **TR1C-POE-MUST-11** — G Applied 只能由 G 负责的证据确立，并且必须与 Brain Commit 保持独立。
- **TR1C-POE-MUST-12** — 阶段转换及迟到/重复观察必须保留不可变 Provenance，并分别保留来源时间戳和记录时间戳。
- **TR1C-POE-MUST-13** — 缺失的 Provider 或 Runtime 元数据必须使用明确的 `UNAVAILABLE`、`NOT_REPORTED`、`UNKNOWN` 或 `NOT_APPLICABLE` 语义。
- **TR1C-POE-MUST-14** — 对于不明确的 Handoff，在考虑新 Attempt 前，必须针对同一 Attempt 和 Provider 幂等身份进行对账。
- **TR1C-POE-MUST-15** — Provider 幂等、Brain 幂等和 Tool 幂等必须保持为不同 Scope 和权威。
- **TR1C-POE-MUST-16** — 迟到和重复 Outcome 必须作为观察追加；冲突 Outcome 必须保留以供对账。
- **TR1C-POE-MUST-17** — 写操作依赖的每一项 CAS、Lease、Fence、Version、Lifecycle、Authorization 和其他权威前置条件，都必须在实际 Commit 边界重新验证。
- **TR1C-POE-MUST-18** — 如果无法原子地执行提交边界重新验证，写入路径必须使用 Owner 批准且具有等效保证的串行化或 Fencing 机制。
- **TR1C-POE-MUST-19** — Commit 前置条件失败或过期时必须阻止 Commit；重试必须取得新的权威决策。
- **TR1C-POE-MUST-20** — C 必须保留权威边界：可以报告集成证据，但不得宣告 B 领域事实、D 生命周期接受、Storage Commit 或 G Applied。
- **TR1C-POE-MUST-21** — 历史 H 1.2.15 Validator/CI 结果必须标记为有界历史证据，不得作为当前生产部署或信任证明。
- **TR1C-POE-MUST-22** — Cancellation 必须记录为取消请求/结果，不得视为执行已停止或副作用已回滚的证明。
- **TR1C-POE-MUST-23** — 面向用户的交付必须与 Provider Execution、Output Receipt、Validation、Tool Execution、Brain Commit 和 G Applied 保持独立。

### MUST NOT

- **TR1C-POE-MUSTNOT-01** — 系统不得将相邻生命周期阶段合并为单一成功/失败状态。
- **TR1C-POE-MUSTNOT-02** — 系统不得将 HTTP 成功、Provider 接受、Provider Execution 完成、Output Receipt 或 Parse 成功等同于规范操作成功。
- **TR1C-POE-MUSTNOT-03** — 系统不得仅凭超时、ACK 丢失、Socket 关闭、进程崩溃、队列为空或查询不可用推断 `NOT_INVOKED` 或 `HANDOFF_REJECTED`。
- **TR1C-POE-MUSTNOT-04** — 如果 CAS、Lease、Authorization、Lifecycle 或 Fence 条件可能在提交前变化，写操作不得仅依赖准备阶段执行的检查。
- **TR1C-POE-MUSTNOT-05** — 系统不得使用迟到、重复或冲突结果覆盖先前 Outcome 证据。
- **TR1C-POE-MUSTNOT-06** — 不得将历史 H 1.2.15 测试证据描述为当前生产部署、生产 Trust 注册或端到端 Applied 行为的证明。

## 7. 待验证状态

| 领域 | 状态 |
|---|---|
| 九阶段语义分离 | 已定义为 C 负责的提案 |
| Handoff Outcome 词汇 | 历史 C 语义提案；当前联合绑定 OPEN |
| Provider Execution 生命周期证据 | Provider 级支持情况 NOT YET MEASURED |
| Output Receipt 完整性证据 | 端到端集成 NOT YET MEASURED |
| 独立 Validation 实现 | NOT YET MEASURED |
| Tool 授权和副作用集成 | 跨 Owner 实现 NOT YET MEASURED |
| Commit 边界 CAS/Lease/Fence 重新验证 | 已部署路径 NOT YET MEASURED |
| G Applied 证据连续性 | 端到端集成 NOT YET MEASURED |
| 当前 H 1.2.15 生产部署 | NOT YET MEASURED；仅有历史证据 |
