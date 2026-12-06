# C 规范 Agent 集成合同

**文档 ID：** TECH-REALITY-001-C-CANONICAL  
**Owner：** C — Agent Integration  
**状态：** C 自有语义要求提案；尚未冻结为跨 Owner Wire Contract。  
**规范范围：** Agent 集成、推理 Request/Attempt 语义、Provider Handoff 证据、Tool 集成证据要求及遥测关联要求。  
**架构依据：** `13-engineering-decisions/architecture-freeze-v3-contract.md`  
**兼容性：** 本文件不修改、批准或冻结任何历史或候选协议。

---

## 1. 目的与规范权威

本文件定义 C 负责的 Agent、推理 Provider、Tool 与 Memory Brain 集成语义要求。

本文件规定 C 控制的集成组件必须满足的要求，同时保持 V3 架构合同规定的权威边界。

本文件属于 C 自有规范提案。它不独立批准跨 Owner 接口、Schema、Wire Format、持久化语义、授权策略或部署决策。

### 1.1 规范用语

MUST、MUST NOT、SHOULD、SHOULD NOT 和 MAY 表示本文件明确授权范围内的要求。

使用 MUST 或 MUST NOT 的要求，只有在 C 自有职责范围内，或者要求 C 保留并遵守明确指定的外部 Owner 决策时，才具有可执行性。

C 不得通过本文件向其他 Owner 强加新的实现义务。

### 1.2 权威依据

以下 V3 章节是控制性架构依据：

| 依据 | 相关权威 |
|---|---|
| V3 §1.2 — 权威与依赖原则 | 单一权威、Evidence 信任、受控依赖 |
| V3 §1.3 — 适用阶段 | Phase 1 与 Phase 2 分离 |
| V3 §1.4 — 冻结与验收区别 | 批准不等于实现或验证 |
| V3 §2.5 — OD-04 | Phase 1 最小时间语义和只读 BMCP |
| V3 §3.1 — #2180 | Workspace DAG、`agent-integration` 依赖边界 |
| V3 §3.2 — #2181 | D Authority、防伪 Evidence、Watermark 边界 |
| V3 §3.4 — #2183 | Semantic Regions、Provider Wire Adapter、ToolCall/ToolResult 配对、CacheBreakpoint |
| V3 §3.6 — #2185 | 时间语义、Revision 分离、提交时 CAS/Lease 重新验证 |
| V3 §3.7 — #2186 | BMCP 调用方认证、Phase 边界、连续 Taint、Tool Catalog |
| V3 附录 A BR-02 | 防伪 Evidence |
| V3 附录 A BR-05 | 可信调用方认证 |
| V3 附录 A BR-05b | Verified Read 不建立 Content Trust |
| V3 附录 B NT-03 | 结构化 CacheBreakpoint 元数据 |
| V3 附录 B NT-07 / NT-08 | 单一事实来源 Tool Catalog 和 Catalog/Runtime 一致性 |

当本文件与 V3 合同出现不一致时，除非授权 Owner 明确批准后续变更，否则以 V3 架构决策为准。

C 自有要求不得仅仅因为使用了 MUST，就覆盖其他 Owner 的权威。

---

## 2. 所有权与职责边界

### 2.1 C 自有职责

C 负责以下集成语义：

1. Agent 与 Agent Runtime 集成边界。
2. Inference Request 和 Attempt 身份要求。
3. Provider Handoff 与响应观察语义。
4. C 集成边界内的 Provider Outcome 证据要求。
5. Tool 集成和副作用观察要求。
6. Inference、Provider、Tool 和 Agent 执行观察之间的关联。
7. C 自有编排的失败分类和恢复要求。
8. 保留外部授权、信任、生命周期、Commit 和 Applied 决策。
9. 不重新定义外部领域语义或 Wire Contract 的 Provider Adapter 要求。

### 2.2 外部权威

以下权威始终属于 C 以外的 Owner：

| Owner | 专属或控制性职责 | C 的义务 |
|---|---|---|
| A | 系统集成、架构组合、部署决策 | 遵守已批准的系统拓扑和部署边界 |
| B | 类型化领域含义和规范领域语义 | 保留领域含义，不创建竞争类型或认识论权威 |
| D | 规范生命周期、Forget 权威及相关生命周期决策 | 遵守生命周期失效和 Forget 决策 |
| E | 派生记忆生产 | 不声明派生记忆权威 |
| F | 检索和激活 | 遵守检索和激活合同 |
| G | ContextVersion 和 Applied 判定 | 保留交付证据，永不决定 Applied |
| H | BMCP Schema、Wire Contract、ACK 和协议验收 | 只消费明确接受的 H 合同 |
| I | 身份、认证、授权、信任和隐私治理 | 获取并保留 I 控制的授权与信任决策 |
| Storage | 持久化 Commit、存储可见性和持久化机制 | 不建立独立规范持久化路径 |

**C-MUSTNOT-01.** C 不得重新定义此表中的任何职责。

**C-MUSTNOT-02.** C 不得根据 Schema、测试夹具、分支快照、讨论记录或成功的集成实验，宣称已经获得其他 Owner 的批准。

### 2.3 V3 依赖边界

V3 §3.1 #2180 的依赖决策控制 `agent-integration`。

架构合同规定 `agent-integration` 是集成层组件，其依赖包括：

- `memory-domain`
- `memory-runtime`

在已批准架构允许的范围内，可以使用来自 `memory-context` 的已验证上下文边界。

**C-MUSTNOT-03.** C 不得引入绕过已批准架构的依赖或集成路径。

特别是，C 不得引入直接 SQLite 访问、独立规范存储实现或替代 Forget 权威。

**C-MUSTNOT-04.** C 不得在 Agent 集成中引入直接 SQLite 访问。

**C-MUSTNOT-05.** C 不得引入独立规范存储实现或替代 Forget 权威。

具体依赖图由 V3 及其实现级架构控制，不由 C 自行编造依赖矩阵。

---

## 3. 概念与身份分离

### 3.1 不同概念

在 C 自有集成语义中，以下概念 MUST 保持独立：

- Agent
- Agent Runtime
- Model
- Provider
- Tool
- Session
- Principal
- Inference Request
- Inference Attempt
- Operation
- Provider Response
- Tool Execution
- Brain Candidate
- Canonical Commit
- ContextVersion
- G Applied

**C-MUST-01.** C 必须将 Agent、Agent Runtime、Model、Provider、Tool、Session、Principal、Inference Request、Inference Attempt、Operation、Provider Response、Tool Execution、Brain Candidate、Canonical Commit、ContextVersion 和 G Applied 保持为不同概念。

**C-MUSTNOT-06.** C 不得将这些概念合并为单一通用执行状态或身份。

### 3.2 标识符分离

以下标识符 MUST NOT 相互替代：

- Trace ID
- Correlation ID
- Request ID
- Attempt ID
- Operation ID
- Session ID
- Principal ID
- Tool Execution ID
- Provider-specific request ID
- Idempotency Key

**C-MUSTNOT-07.** C 不得使用 Trace ID 替代 Correlation ID、Request ID、Attempt ID、Operation ID、Session ID、Principal ID、Tool Execution ID、Provider-specific request ID 或 Idempotency Key。

**C-MUST-02.** C 必须保留标识符的来源权威和作用域。

标识符存在不代表身份已认证、授权已完成、所有权已确定、执行已成功或提交已持久化。

### 3.3 Principal 身份

**C-MUST-03.** C 必须仅通过经过批准的 I 控制认证和授权边界，消费已经认证的 Principal 身份。

**C-MUSTNOT-08.** C 不得将 Agent 提供的身份字段作为 Principal 已认证的证明。

**C-MUSTNOT-09.** C 不得根据 Provider 输出、Tool 参数、Session 元数据或客户端控制的上下文创建、提升或静默替换 Principal 权限。

V3 §3.7 #2186 和附录 A BR-05 的 BMCP 可信调用方身份规则继续具有控制性。

---

## 4. Inference Request 与 Attempt 语义

### 4.1 Request 身份

**C-MUST-04.** 每个由 C 管理的逻辑 Inference Request 必须具有稳定的 Request 身份。

**C-MUST-05.** Request 身份必须将逻辑请求与单独的执行尝试区分开。

### 4.2 Attempt 身份

**C-MUST-06.** 每次执行 Attempt 必须具有独立且稳定的 Attempt 身份。

**C-MUST-07.** Attempt 必须关联其父 Request。

**C-MUST-08.** Attempt 必须保留适用的 Provider 身份、提交边界、幂等作用域及可观察生命周期证据。

### 4.3 幂等性

**C-MUST-09.** C 必须为其控制的每种操作定义幂等作用域。

**C-MUSTNOT-10.** C 不得仅因为两个请求的载荷相同，就假定它们具有幂等性。

**C-MUSTNOT-11.** C 不得假定 Provider Request ID 具有全局唯一性，或可以替代 C 自有 Attempt 身份。

### 4.4 Attempt 创建

**C-MUSTNOT-12.** 不得仅因为 ACK 丢失或发生超时就创建新的 Attempt。

**C-MUST-10.** 当 Handoff 可能已经发生时，C 必须先对原 Attempt 及其适用的 Provider 幂等证据进行对账，再决定是否允许另一个 Attempt。

此要求约束 C 自有重试编排，不构成对 Provider 端恰好一次执行的保证。

---

## 5. Provider Handoff 与 Outcome 语义

### 5.1 独立执行阶段

**C-MUST-11.** C 必须将以下阶段保留为独立观察：

1. Request 创建。
2. Attempt 创建。
3. Request 转换。
4. 提交准备。
5. Provider Handoff。
6. Provider 执行观察。
7. Response 接收。
8. Response 解析。
9. Response 验证。
10. Tool 调用（如适用）。
11. Tool Outcome 观察。
12. Brain Candidate 提交（如适用）。
13. 外部规范 Commit 决策。
14. 外部 ContextVersion 和 Applied 决策。

**C-MUSTNOT-13.** 不得将这些阶段合并为单一成功指标。

### 5.2 Handoff 不等于执行完成

**C-MUSTNOT-14.** 不得将成功的传输 Handoff 或 Provider 接受解释为推理执行已完成的证明。

**C-MUSTNOT-15.** 不得将 Provider ACK 解释为已经生成可用响应的证明。

**C-MUSTNOT-16.** 不得将收到 Response 解释为 Response 已通过验证的证明。

**C-MUSTNOT-17.** 不得将完成解析解释为下游操作已成功的证明。

### 5.3 Provider 原生元数据

**C-SHOULD-01.** 当 Provider 原生响应元数据存在且与 C 自有证据边界相关时，C 应保留这些元数据及其原有含义。

元数据缺失时，C 必须保留以下状态之间的明确区别：

- Unavailable
- Not Reported
- Unknown
- Not Applicable

**C-MUST-12.** Provider 元数据缺失时，C 必须保留 Unavailable、Not Reported、Unknown 和 Not Applicable 之间的区别。

**C-MUSTNOT-18.** C 不得静默合成缺失的 Provider 事实。

### 5.4 最终请求证据

**C-MUST-13.** C 自有最终请求证据必须绑定经过所有适用转换后的实际不可变请求。

**C-MUST-14.** 最终请求证据必须标识真实提交边界，而不只是较早的草稿或逻辑请求。

此要求不证明 Provider 已接受、Provider 执行已完成或外部 Commit 已发生。

### 5.5 历史与候选 Outcome 合同

历史 `CSubmitOutcome 1.0.1` 和 H Unified `1.2.15` 产物继续属于历史或候选产物，除非各自 Owner 明确接受后继合同。

本文件不得：

- **C-MUSTNOT-19.** 修改其 Schema。
- **C-MUSTNOT-20.** 批准其字段。
- **C-MUSTNOT-21.** 修改其签名配置。
- **C-MUSTNOT-22.** 修改其 Wire Version。
- **C-MUSTNOT-23.** 声称其已获得跨 Owner 接受。
- **C-MUSTNOT-24.** 声称其已经生产部署。
- **C-MUSTNOT-25.** 根据 Schema 存在推断 H 或 I 已注册。

任何规范性字段级变更都必须由相关 Owner 审查，并明确标识不可变的后继版本。

---

## 6. Model Output、Evidence 与信任边界

### 6.1 Model Output

Model 生成内容在通过适用的外部验证和接受边界之前，均属于不可信输出。

**C-MUSTNOT-26.** C 不得仅因为 Model 或 Provider 返回内容，就将 Model Output 升级为 Verified Claim、Canonical Memory 或权威领域事实。

### 6.2 Evidence 来源

**C-MUST-15.** C 必须保留其传递的 Evidence 来源及其原始权威。

**C-MUSTNOT-27.** C 不得伪造外部授权证据、Verified Read 证据、Commit 证据或 Applied 证据。

**C-MUSTNOT-28.** C 不得将 Agent 声明、Provider 签名、Tool 响应、Trace 或普通应用日志当成相应决策权威的替代品。

### 6.3 Verified Read 与 Content Trust

C 必须保留 V3 §3.7 #2186 和附录 A BR-05b 确立的区别：

- Verified Read 建立适用的读取授权和验证结果。
- Verified Read 本身不能独立证明返回内容可信。

**C-MUSTNOT-29.** C 不得将授权成功等同于内容可信。

**C-MUST-16.** C 必须在 Agent、Provider、Tool、压缩、投影和上下文转换过程中保留适用的信任及 Taint 信息。

详细验证和信任语义仍由相关 V3 和 Owner 合同控制。

### 6.4 Taint 保留

**C-MUSTNOT-30.** C 不得在集成转换过程中静默移除、降低或替换已有 Taint 状态。

**C-MUST-17.** C 必须保留内容与其适用来源及信任元数据之间的关联。

**C-MUSTNOT-31.** C 不得将成功解析、序列化、压缩、缓存或 Provider Handoff 视为内容已经可信的证据。

### 6.5 Forget 与撤权

**C-MUST-18.** C 必须遵守外部 Forget、生命周期失效和授权撤销决策。

**C-MUSTNOT-32.** 适用失效已经生效后，C 不得继续使用过期 Context 或 Memory Reference。

**C-MUSTNOT-33.** C 不得建立独立 Forget 实现或自行决定权威生命周期状态。

---

## 7. Tool 集成与副作用

### 7.1 Tool 身份与能力

**C-MUST-19.** C 必须将 Tool 身份与 Agent、Provider、Principal 和 Session 身份保持分离。

已声明的 Tool Capability 描述可用操作，不会独立授予授权。

**C-MUSTNOT-34.** C 不得根据 Tool 注册、Tool 可见性、Agent 配置或先前成功调用推断授权。

### 7.2 授权边界

**C-MUST-20.** Tool 调用必须遵守已批准的 I 控制认证和授权边界。

对于 BMCP，调用方身份必须来源于 V3 §3.7 #2186 和附录 A BR-05 指定的可信传输边界。

**C-MUSTNOT-35.** C 不得将客户端提供的 `principal_id`、namespace 或等价身份参数视为已认证调用方证据。

### 7.3 Tool Catalog

C 必须使用已批准的 Tool Catalog 和 Dispatch 语义。

**C-MUST-21.** C 必须使用已批准的 Tool Catalog 和 Dispatch 语义。

**C-MUSTNOT-36.** C 不得引入独立竞争 Catalog，作为 BMCP Tool 注册或授权的替代权威。

单一事实来源 Tool Catalog 和 Catalog/Runtime 一致性要求继续由 V3 §3.7 #2186 及附录 B NT-07 / NT-08 控制。

### 7.4 副作用证据

**C-MUST-22.** C 必须区分：

- Invocation requested。
- Invocation authorized。
- Invocation dispatched。
- Execution observed。
- Side effect observed。
- Outcome acknowledged。
- Outcome reconciled。

**C-MUSTNOT-37.** Tool 响应成功不得自动证明真实外部副作用已经发生，也不得自动证明规范 Memory 操作成功。

### 7.5 取消

**C-MUSTNOT-38.** 不得将取消解释为回滚。

**C-MUST-23.** 当取消与 Dispatch、执行或外部副作用发生竞争时，C 必须保留不确定性。

### 7.6 重试

**C-MUSTNOT-39.** C 不得盲目重试非幂等副作用。

当副作用结果不明确时，C 必须在再次发出操作前，对适用的执行证据和幂等作用域进行对账。

**C-MUST-24.** 当副作用结果不明确时，C 必须在再次发出操作前，对适用的执行证据和幂等作用域进行对账。

**C-MUSTNOT-40.** C 不得在没有明确且经过验证的外部保证时声称 Tool 执行恰好一次。

### 7.7 Phase 1 BMCP 限制

**C-MUST-25.** C 必须遵守 V3 §2.5 和 §3.7 #2186 的 Phase 1 只读 BMCP 限制。

**C-MUSTNOT-41.** C 不得通过 Phase 1 注册、Dispatch、配置或回退行为暴露或启用 Phase 2 BMCP 写操作。

Phase 2 能力必须使用其指定的架构边界和授权控制。

---

## 8. 失败与恢复语义

### 8.1 未知结果

**C-MUST-26.** 当现有证据无法确定某个边界是否已经跨越时，C 必须保留 UNKNOWN 或等价的不确定状态。

**C-MUSTNOT-42.** 超时、连接重置、ACK 丢失、进程中断或响应缺失，不得单独证明操作从未被调用。

### 8.2 Handoff 不确定性

**C-MUST-27.** 当 Provider Handoff 状态不明确时，C 必须保留原 Attempt 并先对账其证据，再创建替代 Attempt。

### 8.3 迟到结果

**C-MUST-28.** 迟到结果必须关联原始 Request 和 Attempt。

**C-MUSTNOT-43.** C 不得使用迟到响应静默覆盖先前观察。

**C-MUST-29.** 当存在相互矛盾的观察时，C 必须保留冲突并进入对账。

### 8.4 重复结果

**C-MUSTNOT-44.** C 不得仅因为结果被接收多次，就将重复结果解释为独立成功的业务操作。

**C-MUST-30.** C 必须保留适用的幂等性和对账上下文。

### 8.5 部分执行

**C-MUST-31.** C 必须明确表示部分完成和不确定副作用。

**C-MUSTNOT-45.** C 不得通过通用成功状态将部分执行转换为完全成功。

### 8.6 Commit 边界

**C-MUSTNOT-46.** C 不得假定先前有效的授权、生命周期检查、Revision 或 Lease 在 Commit 时仍然有效。

当 C 提交 Candidate 或写操作时，适用的权威 Runtime 和生命周期边界必须执行必要的当前状态验证。

**C-MUST-32.** 当 C 提交 Candidate 或写操作时，适用的权威 Runtime 和生命周期边界必须执行必要的当前状态验证。

相关 CAS/Lease 和提交时重新验证要求由 V3 §3.6 #2185 控制。

**C-MUSTNOT-47.** C 不得实现平行 Commit 权威。

---

## 9. 时间与顺序语义

C 必须保留 V3 §3.6 #2185 批准的时间和顺序区别。

至少，C 集成证据不得混淆：

- Event Time。
- Recorded Time。
- Logical Commit Order。

**C-MUST-33.** C 必须保留 V3 §3.6 #2185 批准的时间和顺序区别。

**C-MUSTNOT-48.** C 不得混淆 Event Time、Recorded Time 和 Logical Commit Order。

**C-MUSTNOT-49.** C 不得仅根据墙上时钟时间戳推断规范顺序。

**C-MUSTNOT-50.** C 不得使用 Provider Response 时间替代规范 Commit 顺序。

**C-MUST-34.** 在适用时，C 必须保留来源时区和不确定性信息。

完整 `valid-time` 和 `system-time` 双时态查询语义仍属于 V3 §2.5 和 §3.6 #2185 规定的 Phase 2 能力。

**C-MUSTNOT-51.** C 不得静默引入完整双时态语义作为 Phase 1 要求，也不得声称 Phase 2 能力已经实现。

---

## 10. 遥测与关联

### 10.1 标识符完整性

**C-MUST-35.** C 必须保留 Trace、Correlation、Request、Attempt、Operation、Session 和 Principal 标识符各自不同的含义。

**C-MUSTNOT-52.** C 不得仅因为这些标识符可以在相同遥测上下文中传播，就使用一个标识符替代另一个。

### 10.2 遥测数据最小化

**C-MUST-36.** C 必须最小化普通遥测中的敏感内容。

**C-MUSTNOT-53.** C 不得假定 Prompt、Model Output、Tool Payload、Memory 内容或 Principal 属性可以不受限制地记录。

### 10.3 审计边界

**C-MUSTNOT-54.** 普通应用日志、Metrics 和分布式 Trace 不得被描述为不可变审计证明。

**C-MUSTNOT-55.** 除非 I 明确批准相应用途，否则 C 不得声称可观测性后端提供 I 控制的审计保证。

### 10.4 隐私治理

**C-MUST-37.** C 必须遵守 I 所有的隐私和数据保留要求。

**C-MUSTNOT-56.** C 不得自行确定保留期限、数据导出权限、身份披露规则或生产审计保证。

当适用的 I 决策不可获得时，C 必须保留 OPEN 状态，并且不得声称已经获得批准。

**C-MUST-38.** 当适用的 I 决策不可获得时，C 必须保留 OPEN 状态。

**C-MUSTNOT-57.** 当适用的 I 决策不可获得时，C 不得声称已经获得批准。

---

## 11. 兼容性与变更控制

### 11.1 外部合同

**C-MUST-39.** C 必须保留外部合同的版本和接受状态。

**C-MUSTNOT-58.** C 不得静默重新解释 H Schema、B 领域类型、I 授权产物、D 生命周期合同、G Applied 合同或 Storage 持久化合同。

### 11.2 候选兼容性

候选接口不等于冻结接口。

**C-MUSTNOT-59.** 本地测试成功、Schema Validator 成功、Mock Callback、分支级 CI 结果或研究审查，不得独立证明跨 Owner 接受。

### 11.3 后继版本

影响其他 Owner 字段、语义、接受条件或兼容要求的变更必须由该 Owner 审查。

**C-MUST-40.** 影响其他 Owner 字段、语义、接受条件或兼容要求的变更必须由该 Owner 审查。

**C-MUST-41.** 规范性变更必须标识适用的后继版本，并将此前版本保留为历史证据。

### 11.4 冲突解决

当 C 研究与已批准的外部合同冲突时：

1. 保留冲突观察。
2. 识别控制该事项的 Owner。
3. 将 C 提议行为标记为 BLOCKED 或 OPEN。
4. 请求明确的 Owner 决策。
5. 仅在决策可验证后更新 C 文档。

**C-MUSTNOT-60.** C 不得单方面解决其他 Owner 的冲突。

---

## 12. 接受与验证状态

本文件定义拟议的规范集成要求，不声称这些要求已经实现或测试。

以下状态必须保持区分：

| 状态 | 含义 |
|---|---|
| PROPOSED | C 已记录要求或候选方案 |
| OWNER REVIEW PENDING | 等待外部 Owner 决策 |
| OWNER ACCEPTED | 相关 Owner 已明确接受合同 |
| IMPLEMENTED | 对应实现已经存在 |
| TESTED | 所需测试已经实际执行 |
| VERIFIED | 所需证据已经独立核验 |
| FROZEN | 授权决策及版本已明确冻结 |

**C-MUST-42.** PROPOSED、OWNER REVIEW PENDING、OWNER ACCEPTED、IMPLEMENTED、TESTED、VERIFIED 和 FROZEN 状态必须保持区分。

**C-MUSTNOT-61.** 不得仅凭文档完整性推断任何状态。

**C-MUSTNOT-62.** 不得将测试计划描述为测试结果。

**C-MUSTNOT-63.** 不得将本地测试描述为跨 Owner 接受。

**C-MUSTNOT-64.** 不得将分支级 CI 结果描述为生产部署证据。

**C-MUSTNOT-65.** 不得将 Provider 或 Tool 响应成功描述为规范 Memory 成功。

**C-MUSTNOT-66.** 任何 C 文档都不得声明 G Applied。

### 12.1 当前 C 合同状态

**C 自有语义要求提案；尚未冻结为跨 Owner Wire Contract。**

历史 C Provider Outcome 和 H BMCP 产物仍受各自 Owner 接受及兼容性边界约束。

当前 Gate 状态记录在本研究包 README 中，不因本合同修订而升级。

---

## 13. 明确禁止事项汇总

以下禁止事项在 C 的权威和集成行为范围内均为强制要求：

1. **C-MUSTNOT-67.** C 不得声称拥有 B、D、E、F、G、H、I、Storage 或 A 的权威。
2. **C-MUSTNOT-68.** C 不得创建竞争性的规范 Memory 或生命周期权威。
3. **C-MUSTNOT-69.** C 不得在 Agent 集成中引入直接 SQLite 访问。
4. **C-MUSTNOT-70.** C 不得接受 Agent 控制的身份作为已认证 Principal 证据。
5. **C-MUSTNOT-71.** C 不得将 Tool Capability 声明或可见性视为授权。
6. **C-MUSTNOT-72.** C 不得通过 Phase 1 暴露 Phase 2 BMCP 写操作。
7. **C-MUSTNOT-73.** C 不得将 Provider Handoff 等同于推理完成。
8. **C-MUSTNOT-74.** C 不得将 HTTP 成功、Provider 接受、响应解析或 Tool 成功等同于规范操作成功。
9. **C-MUSTNOT-75.** C 不得仅凭超时或 ACK 丢失认定 NOT_INVOKED。
10. **C-MUSTNOT-76.** C 不得盲目重试非幂等副作用。
11. **C-MUSTNOT-77.** C 不得直接将 Model Output 升级为 Verified Claim 或 Canonical Memory。
12. **C-MUSTNOT-78.** C 不得将 Verified Read 视为 Content Trust 的证明。
13. **C-MUSTNOT-79.** C 不得丢弃或降低适用的 Taint 信息。
14. **C-MUSTNOT-80.** Forget 或撤权后，C 不得复用已失效的 Context 或 Memory Reference。
15. **C-MUSTNOT-81.** C 不得根据 C 自有观察声称规范 Commit 或 G Applied。
16. **C-MUSTNOT-82.** C 不得互换 Trace、Correlation、Request、Attempt、Operation、Session 或 Principal 标识符。
17. **C-MUSTNOT-83.** C 不得将普通遥测视为不可变审计证明。
18. **C-MUSTNOT-84.** C 不得编造 Provider 元数据、执行事实、授权证据、Commit 证据或验证结果。
19. **C-MUSTNOT-85.** C 不得在没有明确且经过验证的外部保证时声称恰好一次执行。
20. **C-MUSTNOT-86.** C 不得将候选 Schema、测试夹具或历史 CI 结果转化为已冻结的跨 Owner 合同。
21. **C-MUSTNOT-87.** C 不得将未经测量的运行时阈值或性能保证作为已验证常量。
22. **C-MUSTNOT-88.** C 不得为优化延迟、缓存行为或 Provider 兼容性而削弱授权、Forget、规范数据或信任不变量。
