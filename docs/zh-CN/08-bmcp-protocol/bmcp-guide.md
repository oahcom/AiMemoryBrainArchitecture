# BMCP 协议架构指南

- 文档 ID：DOC-BMCP-001
- 版本：1.0
- Owner：H — BMCP Protocol
- 源规范：H Owner 分支中的 Protocol Overview 及 Adapter Capability/Applied Attestation 契约
- 对应英文：[BMCP Protocol Architecture Guide](../../en/08-bmcp-protocol/bmcp-guide.md)
- 状态：CANDIDATE 架构；依赖的 Wire/身份契约仍有 OPEN 或 ADR-BLOCKED 项

**契约优先级与适用范围：** 本指南是面向实现者的操作入口。详细契约定义了更严格规则时，以详细契约为准。特别适用 [H Idempotency Namespace and Replay Boundary Contract](h-idempotency-namespace-and-replay-boundary-contract.md)、[Owner Snapshot Namespace and Fence Currentness Contract](owner-snapshot-namespace-and-fence-currentness-contract.md) 和 [Adapter Capability and Applied Attestation Contract](adapter-capability-and-applied-attestation.md)。这些契约中明确标记为提案的新强制规则，仅在各自声明的适用范围内属于候选设计约束；不得将其冒充为此前已批准的 BMCP 1.2.17 事实，也不得将其作为实现完成的证明。

## 1. BMCP 做什么

Brain Memory Context Protocol（BMCP）是 Memory Brain 与 Agent Adapter 之间由 Brain 定义的契约。它传输结构化 Telemetry、Event Ingress 引用、Context Snapshot/Delta、Delivery 生命周期、Acknowledgement、Capability Negotiation，以及 Forget/Revocation 通知。

BMCP 传输领域引用和 Payload，不重新定义 Memory、Claim、Scope、Permission、ContextVersion 或 Forget 的含义。这些语义仍由 B/D/G/I 负责。H 拥有 Wire Encoding、协议版本、传输交互、Adapter 能力词汇以及 ACK/Attestation 编码。

执行实现决策时，首先确定权威归属和相应判定边界。不得根据传输响应或记录存在与否推断身份、当前性、授权、能力或成功应用。

## 2. 职责边界

| Owner | 权威职责 |
|---|---|
| B/D | 领域对象、规范身份、生命周期、Canonical Forget 状态 |
| C | Agent 集成语义、Telemetry 含义、Agent 侧推理边界要求 |
| G | Context 成员、ContextVersion、ChangeSet、Delivery Intent 语义 |
| H | BMCP Wire Envelope、版本、消息类型、传输和 ACK 编码 |
| I | Principal 信任、授权策略、Permission Epoch、全局 Forget 策略 |

Brain 不可用时，BMCP 不负责让 Agent 停止或继续其自身工作；Agent 仍负责自身运行和安全策略。BMCP 不能改写模型供应商隐藏 Prompt、供应商保留的请求副本、模型内部机制或模型注意力。

**判定规则：** 每项检查都必须交由其所属权威方。H 可以验证协议身份和传输证据，但不得替代 D 的 Fence 判定、I 的授权决策、G 的 Applied 决策或 Storage 的领域效果提交证据。

**失败表现形式：** 如果所属权威方无法提供所需的权威结果，不得用其他 Owner 的标识符、水位、缓存或断言替代。必须按照所属契约的失败分类，拒绝或暂停依赖该结果的操作。

## 3. 消息类型

| 类型 | 方向 | 目的 |
|---|---|---|
| Telemetry | Adapter → Brain | 结构化 Agent 观察、结果、意图、计划摘要、工具/环境事件 |
| Event Ingress | Producer → Brain | 提交带幂等和 Provenance 引用的类型化来源 Event |
| Context Snapshot | Brain → Adapter | 在目标版本替换完整受管 Context |
| Context Delta | Brain → Adapter | 从精确 base version 应用原子 ChangeSet |
| Delivery | Brain → Adapter | 将 Snapshot/Delta 绑定到接收者、Session 和投递生命周期 |
| Acknowledgement | Adapter → Brain | 报告生命周期状态和证据 |
| Capability Negotiation | 双向 | 协商协议版本、消息类型、限制和证明等级 |
| Forget / Revocation | Brain/I → Adapter | 使受管内容、Session、队列任务和离线旧状态失效 |
| Administrative Governance | I/控制面 → Adapter/Gateway | 携带 Policy Epoch、撤销、接收者 Scope 和管理指令 |

**判定规则：** Dispatch 前，确定消息类型、方向、负责的权威方，以及所需的身份或能力检查。不得仅因 Envelope 可以解析就继续操作。

**失败表现形式：** 在协议边界拒绝不支持的操作或不兼容的消息类型。保留所属契约定义的拒绝原因；不得将未知或不支持的操作解释为成功的空操作。

## 4. Delivery 状态不能混为一谈

- Prepared：Adapter 已校验并暂存投递，尚未确认传输成功。
- Delivered：传输端点已为目标 Adapter 接收投递。
- Applied：Adapter 对推理边界上的明确应用覆盖范围作出证明。
- Rejected：接收方以分类原因明确拒绝。
- Expired：有效期结束，未能有效完成。
- Superseded：更新的 Context 目标或治理 Epoch 已使该操作过时。
- Unknown：无法确认结果，例如超时、进程丢失或离线。

没有明确状态转换和证据时，一个状态不能推导出另一个状态。Delivered 绝不能解释为 Applied。Applied 不能解释为模型已经关注或使用。

**判定点：** 记录或消费状态转换前，必须验证该转换所需的证据。尤其是 ACK Receipt 本身不是 Applied 证据，H Admission Receipt 本身也不是 Storage 业务提交的证明。

**失败表现形式：** 如果状态转换证据缺失、矛盾或不可用，不得推进状态。按适用契约记录 Rejected 或 Unknown；相关契约要求协调处理时则保留 Pending。不得因为超时已过或传输连接恢复就将 Unknown 转成成功。

## 5. Adapter 能力等级

### Tier 1 — 可观察最终请求

Adapter 能观察全部组装和转换后的精确最终请求，识别实际提交给推理运行时的请求，证明受管区域完整且对应精确目标 ContextVersion，对该区域计算声明过的摘要，关联 Request/Delivery/Session/Context/Capability 身份，并输出具备完整性保护的证据。

只有 Tier 1 可以发出 Full Applied，而且必须满足每个 Request 的全部证明条件。否则必须报告 Partial、Bypassed 或 Unknown。

### Tier 2 — 可观察受管区域，但无法观察最终提交

Adapter 可以校验本地受管区域，但无法证明精确最终请求确实提交给推理运行时；后续 Middleware 可能修改或丢弃它。本地 Buffer Digest 不是最终请求证明。Tier 2 禁止声称 Full Applied。

### Tier 3 — 基础传输集成

Adapter 校验协议 Envelope/Version 并传输消息，报告传输成功、拒绝和未知结果。它不证明 Context 已应用到推理请求，禁止发出 Applied=Full。

**Tier 判定规则：**

1. 选择执行路径之前，确定该 Adapter 已认证且当前有效的能力声明及其 Conformance Tier。
2. 若要声明 Full Applied，必须具备 Tier 1，并满足全部逐请求证明条件。不得根据产品名称、传输成功、本地 Buffer Digest 或 Adapter 未经证明的断言推断 Tier 1。
3. 如果 Adapter 只能证明本地受管区域组装，则归为 Tier 2。已知发生部分物化时可以报告 Partial；否则报告 Unknown。不得声称 Full Applied。
4. 如果 Adapter 只能证明协议传输和 Envelope 处理，则归为 Tier 3。只报告传输生命周期结果，不得声称 Context 已应用。

**失败表现形式：** 无法证明所请求操作的 Tier 意味着证据不足，而不是可以静默降低证明要求。如果 Full Applied 的证明条件不满足，拒绝 Full Applied 声明；仅在观察证据支持时报告 Partial 或 Unknown。

关于封闭能力声明、默认拒绝评估、Epoch 绑定，以及 Declaration/Attestation 双向检查，遵循 [Adapter Capability and Applied Attestation Contract](adapter-capability-and-applied-attestation.md)，特别是 §§1–3。以下是面向实现者的判定摘要。

### 5.1 Capability 声明判定

**适用范围：** 所链接 Adapter 契约中的封闭语义字段集合和默认拒绝检查，是该契约明确适用范围内的 H 候选规范设计约束。这不表示现有 BMCP Wire Schema 或 BMCP 1.2.17 实现已经包含这些字段或行为。

**判定点：** 在接受操作、选择 Adapter 路径、物化受管区域、发出依赖能力的 ACK，或接受依赖能力的 Attestation 证据之前：

1. 认证声明签发方，并将声明绑定到精确的 Adapter 身份、Adapter 实例和 Capability Epoch。
2. 校验完整封闭声明，包括必需字段、值域、规范化、Digest 和 Epoch 新鲜性。
3. 将请求操作及其每项证明条件映射到显式声明的能力。
4. 确认每项必需能力都存在，并且在要求的 Tier 上支持该操作。
5. 只有全部检查通过后，才能继续。

未提供的能力表示不支持。空声明或缺失声明不表示支持全部能力。不得根据产品名称、Adapter 系列、传输可达性、环境变量、本地默认值、先前部署配置或假设的实现版本推断能力。配置可以限制已声明能力，但不得增加未声明能力。

**失败表现形式：**

- 必需能力缺失或显式为 false：以 `CAPABILITY_NOT_DECLARED` 拒绝。
- 声明格式错误、包含未知/禁止字段，或违反封闭语义字段集合：以 `CAPABILITY_DECLARATION_INVALID` 拒绝。
- 操作或证据绑定到其他 Epoch：以 `CAPABILITY_EPOCH_MISMATCH` 拒绝。
- 声明存在，但无法为特定请求提供证明：以 `CAPABILITY_EVIDENCE_INSUFFICIENT` 拒绝，或不接受依赖该能力的成功声明。

这些名称是候选错误语义，并不表示它们已经注册为 Wire Error Code。必须在内部保留这些区别，并在协议边界 Fail Closed。不得通过未声明的能力路径重试同一操作。

### 5.2 声明与 Attestation 必须双向对应

**判定点：** 在接受 Applied 相关证据或允许相应受管区域状态转换之前，将 Attestation 与绑定到精确 Adapter 实例及 Capability Epoch 的声明进行比较。必须检查完整的相关绑定，而不是只检查匹配的子集。

**失败表现形式：**

- **已声明但未证明：** 声明本身不能证明特定 Request 实际使用了该能力。如果缺少必需的逐请求证据，则拒绝依赖该能力的成功声明，或保留 Partial/Unknown。
- **已证明但未声明：** 如果 Attestation 声称的能力、Coverage、Proof Feature 或 Tier 未出现在绑定声明中，或其值为 false/不支持，则拒绝 Attestation。
- **Epoch 不匹配：** 拒绝该 Attestation 的当前验收。可以将其保留为历史证据，但不得在另一个 Epoch 下重新解释。
- **Tier 不匹配：** 如果声明的 Tier 高于已声明且独立验证的 Tier，则拒绝该 Tier 声明。可以报告实际观察到的较低 Coverage，但不得推断更高 Tier。
- **绑定不匹配：** 如果 Request、Delivery、Context、Digest、Adapter、Runtime 或 Authority 绑定不同，则拒绝 Attestation，不得修复或重新绑定。

H 验证协议和能力绑定。G 仍然是唯一有权接受 Applied 的 Owner。

## 6. Capability Epoch 与 Attestation

能力必须显式、版本化声明，不能根据产品名称或传输是否可达来推断。能力项可包括协议/Schema 版本、消息类型、Snapshot/Delta 操作、Payload 限制、持久化队列、幂等、受管区域隔离、最终请求可见性、Runtime Handoff 观察、Request 关联、Digest/Evidence 能力、Forget 清理/重连能力、ACK 覆盖范围和 Context 大小限制。

如果二进制、配置或运行时变化导致能力集合变化，就必须创建新的 Adapter Capability Epoch 并重新协商。Attestation 必须按生成它的 Epoch 评估，不能使用之后的当前能力集合追溯替代。

**判定点：** 针对精确 Adapter 身份和实例，解析最新的权威 Epoch。使用声明前，验证签发方认证、完整性、实例绑定、声明有效性和 Epoch 新鲜性。每份逐请求 Attestation 都必须绑定到该 Request 实际使用的精确 Epoch 和 Proof Profile。

**失败表现形式：** 如果 Epoch 早于该 Adapter 身份已知的最新权威 Epoch，则拒绝。如果无法权威确定 Epoch 顺序，能力状态为 Unknown，依赖能力的操作必须拒绝。更高 Epoch 不会自动获得信任。不得将新声明追溯应用于历史证据，也不得在更新的 Epoch 下重新解释旧 Attestation。

## 7. Applied 证据

Applied Attestation 必须按照正式批准的契约，将 Delivery Attempt 绑定到目标 Context/Version、实际应用版本、Coverage、Adapter 身份和 Capability Epoch、认证 Transport Principal、Inference Request/Final Request 身份或摘要、相关 Scope/PermissionEpoch，以及适用的当前 Forget Fence Generation。

Receipt ACK 或本地 Buffer Hash 单独都不充分。Applied 只能证明 Adapter 声明的边界操作，不能证明模型理解或行为遵循。

**判定点：** 接受 Applied 相关证据之前，必须根据各自权威来源和精确 Adapter 实例及 Epoch 的声明，验证每一项必需绑定。评估所有适用的授权和 Forget Fence 条件。之后将证据交给 G 作出 Applied 决策；不得让 H 或 Adapter ACK 代替 G 作出该决定。

**失败表现形式：** 任何缺失、过期、不可比较、无法验证或不匹配的必需绑定，都会阻止 Full 验收。拒绝 Attestation，不得从更新的声明、显示名称、缓存身份或 Payload 断言中补齐缺失值。如果特定 Request 未实际使用所声明的能力，则报告实际较低 Coverage 或 Unknown；不得将声明中的最大能力直接当作证明。

参见 [Adapter Capability and Applied Attestation Contract](adapter-capability-and-applied-attestation.md) §§2–4，了解 Tier 边界、候选 Attestation 模型、双向匹配和 Full Applied 证明谓词。

## 8. Forget、Revocation 和重连

Forget/Revocation 通知必须使受管区域和过期队列 Delivery 失效。离线 Adapter 重连后，在复用本地内容之前，必须协调当前 Context 目标、授权 Epoch 和 Forget Fence。目标不支持或不可达时应保持 UNKNOWN/UNSUPPORTED，除非 I 批准了明确的残留例外；不得静默算作成功。

### 8.1 Owner Snapshot 与 Fence 当前性判定

**适用范围：** 所链接 Owner Snapshot 契约中的原子捕获/发布及 Fail Closed 消费者要求，是明确限定适用范围的候选设计提案，不表示这些机制此前已获 BMCP 1.2.17 批准。必须遵循该契约中现有的 D 所有者命名空间和 Fence 规则，不得把新的 Owner Snapshot 提案解释成已部署机制。

**判定点 — Snapshot 发布：** 只有在一次成功的持久化原子提交中，同时发布完整不可变 Snapshot 记录及其关联的已安装 high-water advancement 后，候选 Owner Snapshot 才可用。Participant Set、Manifest、Digest、Signature、Capture Boundary 和 Installed High-Water 必须全部属于同一个捕获/发布窗口。消费者不得接受内存中的候选对象、部分发布的字段组合，或无法将 Installed High-Water 关联到正在评估的 Snapshot。

**失败表现形式 — 发布：** 如果 Commit 前 Participant 或权威 Manifest 输入发生变化，则中止并重试整个捕获过程；不得只修补某个阶段，也不得发布半新半旧的 Snapshot。如果无法确定原子 Commit 的结果，则将候选结果分类为 Unknown，不得将其暴露为可用 Snapshot。如果权威证据证明候选 Snapshot 的 Manifest、Digest、Signature、Capture Boundary 或 Installed High-Water 不属于同一次原子发布，则分类为 Invalid 并拒绝。

**判定点 — 消费者使用：** 每次使用时，都必须权威解析 Owner/Authority 身份和 Owner Snapshot Namespace；验证完整发布绑定和权威 Installed High-Water。还必须单独使用一次权威状态版本读取来评估 D 的 Forget Fence Proof，包括撤销/替换状态和签发方授权。不得在不同操作之间复用缓存的 Valid 判定。

**失败表现形式 — 当前性状态：**

| 判定 | 含义 | 必须采取的处理 |
|---|---|---|
| `VALID` | 必需 Proof 完整、绑定正确、已成功安装、当前有效且未撤销 | 只有其他约束也全部通过时才继续 |
| `STALE` | 权威证据证明曾经有效的身份、Proof 或 Generation 已不再当前有效 | 拒绝依赖该结果的操作；在适用时获取新的当前 Proof/Snapshot |
| `INVALID` | 证据证明身份格式错误、缺少必需字段、存在显式绑定冲突、High-Water 无效、明确撤销，或存在其他已定义的无效条件 | 拒绝；不得通过宽松解析或字段替换进行修复 |
| `UNKNOWN` | 必需的权威状态或证据不可用、不完整、矛盾，或不足以确定有效性 | 拒绝或暂停依赖该结果的操作；不得将 Unknown 当作 Valid |

对于 Fence 当前性，状态版本不匹配为 `STALE`；Fence 明确撤销为 `INVALID`；Fence 被更新的 Fence 替换但没有明确撤销旧 Fence 时为 `STALE`；无法获取权威状态版本时为 `UNKNOWN`。版本比较和撤销/替换检查必须使用同一次权威状态版本读取。本地时钟、缓存时间戳和 Proof 文件时间戳均不能替代该读取。

Owner Snapshot Namespace、H Idempotency Namespace 和 D ProducerWork Registration Ledger Namespace 相互独立。特别是，D ProducerWork Registration Ledger Namespace 不是 Owner Snapshot Namespace，也不是 Forget Fence Namespace。不得用一个命名空间替代另一个，也不得根据另一个命名空间的标识符、Digest、Key、Generation 或查询结果推断本命名空间。Owner Snapshot 契约定义了 D 命名空间的四段结构；不得将该结构挪作 Owner Snapshot Namespace 的定义。

参见 [Owner Snapshot Namespace and Fence Currentness Contract](owner-snapshot-namespace-and-fence-currentness-contract.md)，特别是 §§2.1、3.1、6、6.1 和 8。

## 9. 兼容性和故障处理

- 必须显式协商版本；不兼容的主版本必须 Fail Closed。
- 未知必需字段或不支持的操作必须拒绝，或遵循明确声明的前向兼容规则。
- 状态变更消息重复发送时，必须在规定幂等范围内保持幂等。
- 部分传输或部分应用必须如实报告。
- 超时和进程丢失时，除非有更强证据，否则结果为 Unknown。
- Capability 降级不得继续沿用 Full Applied 声明。

### 9.1 幂等命名空间判定

**适用范围：** 以下完整命名空间和 Replay Horizon 要求，是对 [H Idempotency Namespace and Replay Boundary Contract](h-idempotency-namespace-and-replay-boundary-contract.md) 中候选规则的操作性摘要。这不表示 BMCP 1.2.17 此前已固定该 Tuple、编码方式或 Replay Duration。

**判定点 — 身份构造：** H Admission 之前，解析并验证完整身份 Tuple：

`HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_ref, principal_ref, tool_ref, operation_kind, key_profile, idempotency_key)`

八个组成部分全部必需。Authority、Tenant/Scope、Principal 和 Tool 必须从其权威身份来源解析；Operation Kind 和 Key Profile 必须是已注册标识符。Raw Idempotency Key 本身绝不是完整查询身份。

按照 H 契约规范化 Tuple。文本身份组成部分必须是有效 Unicode，先规范化为 NFC，按大小写敏感方式比较，并拒绝空值、空白/控制字符、无效 UTF-8、嵌入 NUL、未配对代理项，以及无法解析或存在歧义的身份。不得静默裁剪或进行大小写折叠。Opaque Idempotency Key 必须按照其声明的 Key Profile 验证；不得改写。使用契约定义的带版本、带 Tag、长度限定编码来编码完整 Tuple。不得通过分隔符拼接组成部分。

**失败表现形式 — 身份：** 如果任何组成部分缺失、为空、格式错误、无法解析、存在歧义或未经授权，则必须在 H Admission 之前拒绝。不得替换默认 Tenant、Principal、Tool、Operation 或 Authority；不得从可变 Session 推断缺失组成部分；不得回退到更短的 Tuple。如果相同 Raw Key 出现在另一个 Authority、Tenant/Scope、Principal、Tool 或 Operation Kind 下，则它属于不同身份，不得披露或修改第一个操作的 Receipt。

**判定点 — Replay 查询：** Replay Horizon 从完整身份首次成功 H Admission 时开始计算，即持久化 Reservation Commit 同时绑定 Tuple、Request Digest 和第一个 Attempt ID 的时刻。所属策略必须在 Admission 之前定义有限且可执行的 Horizon 和权威时间基准。使用权威的 Admission-relative 时间，与 `admitted_at + replay_horizon` 比较。

- 在 Horizon 边界之前，完整 Tuple 相同且 Digest 相同的 Retry 必须解析到已有 Logical Operation 和 Receipt。不得创建第二个 Logical Operation，也不得重复业务副作用。每次传输 Retry 都必须获得新的 Attempt ID。
- 到达或超过 Horizon 边界时，相同完整 Tuple 和 Key 已超出 Replay Horizon。
- 如果 Admission 前没有定义 Horizon、无法验证 Horizon，或没有权威时间基准，则拒绝 Admission。

**失败表现形式 — Replay Horizon：**

- 到期时，必须将请求作为过期 Idempotency Identity 拒绝。不得将其视为新 Event、新 Reservation、可以披露结果的 Duplicate，或重复副作用的授权。新的 Logical Operation 必须使用新的 Idempotency Key 和新的 Logical Operation Identity。
- 修改 Request Digest 不能使已过期身份恢复有效。对于 Horizon 内已有身份，相同 Key 但不同 Digest 属于 Conflict，不是第二个操作。
- 如果 Admission 后 Horizon 执行机制或权威时间不可用，则保留 Reservation/Tombstone，并返回不披露信息的 Unknown/Pending 或策略不可用结果，直到能够权威解析。不得假设已经到期，不得在相同 Tuple/Key 下接受新 Event，也不得推断 Receipt 缺失意味着 Key 可以复用。
- Replay Protection Tombstone 至少保留完整声明 Horizon 所需的信息。Response Body 或 Payload 数据到期或删除，不授权复用该身份。

### 9.2 失败分类与权威边界

| 条件 | 判定点 | 失败表现形式 |
|---|---|---|
| Idempotency Identity 组成部分缺失或无效 | H Admission 之前 | Fail-Closed 拒绝；不创建 Reservation |
| Horizon 内完整身份和 Digest 相同 | H 权威 Replay 查询 | 解析已有 Operation/Receipt；不得重复副作用 |
| 完整身份相同但 Digest 不同 | H Replay 查询 | Conflict；不得创建第二个 Operation |
| 相同身份已到达或超过 Replay Horizon | H Replay 查询 | 拒绝过期身份；新的 Logical Operation 必须使用新 Key |
| Admission 后 Horizon 或权威时间不可用 | H Replay 解析 | 保留 Tombstone；返回不披露信息的 Unknown/Pending 或策略不可用结果 |
| Owner Snapshot 不完整，或无法证明其原子发布 | Snapshot 发布或消费者验证 | 拒绝；无法确定结果/证据时为 Unknown |
| Fence Proof 为 Stale、Invalid 或 Unknown | 每次使用时的权威 Fence 验证 | 拒绝依赖该 Proof 的操作；绝不能映射为 Valid |
| Capability 缺失，或 Attestation 与声明不匹配 | 能力依赖操作之前或 Applied 证据验收之前 | 使用相应 Capability Disposition 拒绝 |
| 超时或进程丢失且没有更强证据 | 相关生命周期/协调边界 | Unknown；不得声称成功或可以安全重试 |

H 协议 Admission 和 Replay 解析不能证明 Provider 成功、Storage 领域效果已提交或 G Applied。按照 H Idempotency 契约的要求，在披露受保护的 Replay 结果之前，必须重新评估当前 I 授权和 D Fence 条件。Storage 拥有业务变更原子性和提交证据；只有 G 拥有 Applied 决策权。

## 10. 未决依赖与验证

- 最终请求 Applied 证明需要 C/G/H/I 联合确认。
- Principal/ActorRef/ScopeRef 和认证 Transport Binding 仍依赖 B/I/H 决议。
- Forget ACK Class 必须映射到 I 的逐目标完成向量。
- 跨语言 Schema 和签名规范化需要 Conformance Vector。
- 重连、Replay、重复投递、Capability 降级和最终请求被修改都需要故障测试。

本指南中的操作检查本身不构成实现或符合性证明。对于每条提案规则，必须区分文档化决策与实现证据。特别是，不得仅因本指南描述了如何评估，就声称候选 Namespace、Owner Snapshot 发布机制、Capability Declaration、Replay Horizon 或 Applied Proof 已经实现。
