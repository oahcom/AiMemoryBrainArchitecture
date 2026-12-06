<!-- 基线来源：40afc35eb83761aa0f64dac893198bb064542a49 -->
<!-- 保留既有候选条款。§1.1–1.4 的新增规范设计及其他章节的澄清均仅属候选约束，不得表述为 BMCP 1.2.17 已批准事实。 -->

# Adapter 能力与 Applied Attestation

- 状态：**CANDIDATE — 最终请求证明配置仍待 C 确认；授权绑定仍待 I 确认**
- Owner：H（Adapter SDK、能力协商、协议 Attestation 编码）
- 相关 Issue：INT-P1-05、INT-X-03、INT-X-04、INT-X-07

## 1. 能力声明

Adapter 必须显式声明能力；不得根据产品名称或传输可达性推断能力。

候选能力维度：

- 协议 major/minor 范围及 payload Schema ID；
- 支持的消息族及 Snapshot/Delta 操作；
- 最大 payload 大小和压缩能力；
- 本地持久化队列能力及队列保留期限；
- 幂等回执 / Delivery 去重；
- Managed Region 隔离及修改控制；
- 检查组装后最终请求的能力；
- 观测成功交接至 Inference Runtime 的能力；
- 关联请求 ID 的能力；
- 对最终请求中的精确 Managed Region 计算摘要的能力；
- 生成完整性保护证据的能力；
- Forget/撤销清理及离线重连行为；
- 支持的 ACK 状态和覆盖值；
- 最大支持 Context 大小及截断报告能力。

能力由 Adapter Capability Epoch 进行版本化。任何改变已声明能力集合的 binary/configuration/runtime 变更都 MUST 创建新 Epoch 并重新协商。先前 Attestation 必须依据产生它的 Capability Epoch 评估，而不是当前 Epoch。

### 1.1 封闭的能力声明字段集 — 新增候选规范约束

**适用范围：** 本小节是针对采用或重新协商能力声明的新 H 候选规范设计。它不声称 BMCP 1.2.17 已定义这些字段名、Wire Schema 或已批准能力配置。在相关 Owner 接受本提案且 H 发布精确 Schema 映射之前，实现 MUST 将其视为候选合同，不得据此声称符合 1.2.17。

能力声明 MUST 是单一、经过认证且绑定 Epoch 的对象。其语义字段集合是封闭的。下表对本候选配置具有穷尽性。

| 字段 | 必需性 | 取值域与规范化 |
|---|---|---|
| `adapter_id` | REQUIRED | 稳定、带 issuer 命名空间的 Adapter 身份。非空规范标识；精确区分大小写比较；不得用展示名称替代。 |
| `implementation_version` | REQUIRED | 非空、不可变的实现/build 标识符。Opaque 字符串；通过 UTF-8 有效性检查后按字节精确比较。 |
| `capability_epoch` | REQUIRED | 在签发 Adapter 身份范围内严格为正的单调递增整数。不同能力集合不得复用同一 Epoch。 |
| `capability_profile_id` | REQUIRED | 能力声明配置的稳定标识。非空规范标识；精确区分大小写比较。 |
| `protocol_range` | REQUIRED | 对象，必须包含 `major_min`、`minor_min`、`major_max`、`minor_max` 四个非负整数。按字典序 `(major, minor)` 比较时，最小值不得大于最大值。 |
| `payload_schema_ids` | REQUIRED | 非空的受支持 Schema 标识数组。每项为非空规范标识；禁止重复；计算摘要前按标识升序规范化，数组原始顺序不具有语义。 |
| `message_families` | REQUIRED | 非空数组，值只能来自已协商协议配置接受的消息族注册表。未知值和重复值均无效。 |
| `snapshot_delta_operations` | REQUIRED | 非空数组，只能包含 `SNAPSHOT_READ`、`SNAPSHOT_WRITE`、`DELTA_READ`、`DELTA_WRITE`。每项必须显式声明；省略即不支持。 |
| `max_payload_bytes` | REQUIRED | 正整数，且不得超过接收方独立配置的硬限制。声明不能提高接收方限制。 |
| `compression` | REQUIRED | 非空数组，只能包含 `NONE` 及协议配置明确协商的压缩标识。若支持未压缩 payload，MUST 包含 `NONE`。 |
| `durable_local_queue` | REQUIRED | Boolean。`true` 仅声明 Adapter 本地持久化边界内的队列能力；`false` 表示未声明持久化队列能力。 |
| `queue_retention_seconds` | OPTIONAL，条件必需 | 当 `durable_local_queue=true` 时 MUST 为正整数；当其为 `false` 时 MUST 缺失。它表示声明的最大保留期限，不证明某个具体项目仍在队列中。 |
| `idempotent_receipt_deduplication` | REQUIRED | Boolean。`true` 声明所述回执/Delivery 去重能力；`false` 表示不支持。它不建立全局或跨 Owner 幂等性。 |
| `managed_region_isolation` | REQUIRED | 枚举：`ENFORCED`、`BEST_EFFORT`、`UNSUPPORTED`。只有 `ENFORCED` 能满足要求强制 Region 隔离的证明谓词。 |
| `final_request_observation` | REQUIRED | Boolean。`true` 表示 Adapter 能在声明的集成边界观测最终请求；本身不证明 Runtime Submit 成功。 |
| `runtime_submit_observation` | REQUIRED | Boolean。`true` 表示 Adapter 能取得声明 Runtime Submit 边界上的成功交接证据。除非 `final_request_observation=true`，否则 MUST NOT 为 `true`。 |
| `request_id_correlation` | REQUIRED | Boolean。`true` 表示能在声明证据边界间关联精确请求身份；不得据此合成 Provider request ID。 |
| `managed_region_digest` | REQUIRED | Boolean。`true` 表示 Adapter 能在声明边界对精确 Managed Region 计算已协商摘要。 |
| `integrity_protected_evidence` | REQUIRED | Boolean。`true` 表示 Adapter 能生成由已协商完整性配置保护的证据；不代表该配置已获 I 信任或批准。 |
| `forget_controls` | REQUIRED | 对象，且必须恰好包含四个必需 Boolean 成员：`future_assembly_suppression`、`volatile_buffer_enumeration_and_clear`、`persistent_cache_enumeration_and_purge`、`queued_delivery_enumeration_and_cancel`。每个 Boolean 独立声明一项能力。 |
| `ack_states` | REQUIRED | 非空、无重复数组；值只能来自已协商协议配置接受的 ACK 状态注册表。 |
| `coverage_values` | REQUIRED | 非空、无重复数组；值只能来自 `FULL`、`PARTIAL`、`BYPASSED`、`UNKNOWN`。声明某值不等于无需证据即可使用该值。 |
| `max_context_bytes` | REQUIRED | 正整数，且不得超过接收方独立配置的硬限制。 |
| `truncation_reporting` | REQUIRED | Boolean。`true` 表示能够在声明边界报告截断/省略；`false` 表示 Adapter 无法证明不存在截断。 |
| `conformance_tier` | REQUIRED | 必须恰好为 `TIER_1`、`TIER_2`、`TIER_3` 之一，并受 §2 要求约束。它是能力上限声明，必须通过证据验证，不具备自我认证效力。 |

本候选配置不允许任何其他顶层字段或嵌套成员。特别是，实现 MUST 拒绝未声明的扩展成员、厂商自定义字段、无法识别的枚举值、重复对象成员、违反约束的重复数组项、类型强制转换、以 `null` 替代必需值，以及格式错误或非规范标识。

本配置的 `additionalProperties` 在语义上于声明根对象和每个嵌套对象均为 **false**。这是规范性的封闭对象规则，不是可选的 JSON Schema 校验偏好。静默忽略未知字段的解析器不符合要求。保留未知字段但继续执行能力评估的解析器同样不符合要求。

规范化规则：

1. 声明 MUST 为有效 UTF-8。无效 UTF-8、未配对 surrogate、NUL，以及标识符中的控制字符均应拒绝。
2. 标识符 MUST 非空、区分大小写，并在配置规定的 Unicode 规范化后精确比较。本候选配置使用 Unicode NFC；不得 case-fold、转小写、trim 或折叠空白。
3. 含前导/尾随空白的标识符无效。除非对应标识符注册表明确允许，否则内部空白也无效。
4. 整数 MUST 以整数表示，不得使用字符串、浮点值、Boolean 或可强制转换的数值形式。负值和越界值均应拒绝。
5. 语义上无序的数组 MUST 在计算声明摘要前规范化。不得利用数组顺序制造不同的能力语义。
6. 声明摘要 MUST 覆盖完整规范化声明，包括 `adapter_id`、`capability_epoch` 和 `capability_profile_id`。遗漏任一声明字段的摘要不能认证完整能力集合。
7. 认证 issuer 和 Adapter 实例绑定 MUST 独立于声明 payload 自行声称的值进行验证。

精确 Wire 编码和 Schema 发布仍由 H 及相关 Owner 决议。上述字段集合是拟议的语义合同，不表示相应发布版 Schema 已经存在。

### 1.2 默认拒绝能力评估 — 新增候选规范约束

**适用范围：** 本小节是新增的 H 候选强制执行规则，不追溯描述 BMCP 1.2.17 已批准的实现行为。

接收方 MUST 在接受操作、选择 Adapter 路径、物化 Managed Region、发出依赖能力的 ACK，或接受依赖能力的 Attestation 之前评估能力声明。

判定必须确定且遵循以下步骤：

1. 认证声明 issuer，并将声明绑定到精确 Adapter 身份、Adapter 实例和 Capability Epoch。
2. 校验完整封闭字段集、取值域、规范化、声明摘要和 Epoch 新鲜度。
3. 将请求操作及其所有证明谓词映射到明确声明的能力字段。
4. 验证每项必需能力均存在，且其值支持请求操作和所需一致性等级。
5. 只有以上条件全部满足，才允许操作进入下一个协议阶段。

如果任一必需能力缺失、为 false、不受支持、未知、过期、格式错误、不可验证，或与其他字段不一致，则依赖该能力的操作 MUST 在产生任何外部可见效果前被拒绝。

以下均为硬规则：

- 省略能力表示**不支持**，绝不表示默认支持。
- 空声明无效，MUST NOT 表示“所有能力”。
- 缺失声明 MUST NOT 从产品名称、Adapter 家族、传输可达性、既有部署配置、环境变量、本地默认值或假定实现版本中重建。
- 配置默认值 MAY 限制或减少能力，但 MUST NOT 添加认证声明未明确声明的能力。
- 声明不得提高接收方本地硬限制，也不得覆盖接收方安全策略。
- 能力声明不证明某个具体请求已成功处理；逐请求证据仍为必需。
- 声明为 `true` 的能力不能使实际证据支持不了的更高一致性等级获得授权。
- 未知枚举值、未知字段、无效字段组合、过期 Epoch 和签名/完整性校验失败均为拒绝条件，不是兼容性提示。

能力依赖操作的拒绝语义如下：必需能力缺失或显式为 false 时为 `CAPABILITY_NOT_DECLARED`；声明格式错误、含禁止字段或违反封闭 Schema 时为 `CAPABILITY_DECLARATION_INVALID`；操作或证据绑定到其他 Epoch 时为 `CAPABILITY_EPOCH_MISMATCH`；声明的能力无法由具体请求证据支持时为 `CAPABILITY_EVIDENCE_INSUFFICIENT`。这些名称是候选错误语义，不声称是现有注册 Wire 错误码。在 H 注册精确 Wire 错误码之前，实现 MUST 在内部 disposition 中保留这些区别，并在协议边界 fail closed。

接收方 MUST NOT 将同一操作静默重试到未声明能力的备用路径。接收方 MAY 向调用方返回拒绝，但 MUST NOT 静默降级任何必需的安全或证明属性。

### 1.3 能力 Epoch 与声明不可变性

同一 Capability Epoch 内的声明不可变。任何可能改变已声明能力、证据边界或证明上限的变化 MUST 创建新 Epoch 并要求重新协商。这包括 Adapter 身份/build 变化、Runtime hook、prompt assembly middleware、Managed Region 隔离、本地队列/Cache inventory、清理/应用行为、摘要行为、完整性密钥绑定和协商功能变化。

接收方 MUST 拒绝比该 Adapter 身份已知的最新权威 Epoch 更旧的声明。不得在更新 Epoch 下重新解释旧 Attestation，也不得将新声明反向投射到历史证据。

更高 Epoch 的声明不会自动获得信任：issuer 认证、完整性、实例绑定、字段校验和策略检查仍然必需。若无法权威确定 Epoch 顺序，则能力状态为 UNKNOWN，依赖能力的操作必须拒绝。

### 1.4 能力声明不等于逐请求证明

声明描述 Adapter 声称能够执行的最大行为。它不证明某个具体 Delivery、Context、Request、Managed Region 或 Runtime Session 实际发生了该行为。

对于每项操作，Adapter MUST 发出或引用实际逐请求行为的证据。证据 MUST 标识使用的精确 Capability Epoch 和证明配置。如果逐请求路径未实际使用某项已声明能力，Attestation MUST 报告实际较低覆盖或未知结果；MUST NOT 将声明中的最大能力继承为证明。

## 2. 一致性等级

### Tier 1 — 可观测最终请求

要求：

- 观测经过全部 Prompt/Context 组装和转换后的精确最终请求；
- 标识实际提交给 Inference Runtime 的请求；
- 能证明 Managed Region 完整性及精确目标 ContextVersion；
- 对已提交的 Managed Region 计算声明的规范摘要；
- 关联 request ID、delivery ID、session/context 和 capability epoch；
- 发出证明提交确实发生的完整性保护证据；
- 保持与受保护 instruction、user、Agent policy 和 tool-authorization 区域的隔离；
- 在复用/重连前处理 Forget/撤销 fence。

只有全部逐请求证明谓词通过时，Tier 1 才可发出 Full Applied。任何谓词失败时，必须发出 Partial、Bypassed 或 Unknown。

### Tier 2 — 可观测 Managed Region，但不可观测最终 Submit

要求：

- 能在本地组装后识别并验证 Managed Region；
- 能在自身边界报告 complete/partial/bypassed 状态；
- 无法证明精确组装后的请求确实已提交给 Runtime（例如后续 middleware 可能修改或丢弃请求）；
- 执行本地 stale version/fence 拒绝和区域隔离。

Tier 2 MUST NOT 声称 Full Applied。若已知部分物化，可报告 Partial；否则报告 Unknown。仅有本地 buffer 摘要不构成最终请求证明。

### Tier 3 — 传输/基础集成

要求：

- 按配置的安全集成认证/协商协议传输；
- 验证 envelope/version 并传输消息；
- 报告传输送达、明确拒绝和未知结果；
- 不声称 Context 已应用于 inference request。

Tier 3 MUST NOT 发出 Applied=Full。通常报告 Delivered、Rejected、Expired、Superseded 或 Unknown。

### 2.1 明确的证明层级边界 — 新增候选规范澄清

**适用范围：** 本小节明确既有 Tier 1/2/3 的证明限制，不提升任何 Tier，也不声明任何实现已达到某个 Tier。

| Tier | 可以证明 | 不能证明 |
|---|---|---|
| Tier 1 | 在声明的最终请求边界上证明精确请求身份、观测到的成功交接、精确 Managed Region 字节/结构及摘要、目标 ContextVersion 对应关系、声明的覆盖、受保护区域隔离证据，以及完整性保护的提交证据。 | 模型注意、语义理解、请求执行、工具执行、Provider 侧保留/删除、声明观测点之后的隐藏 middleware、模型内部状态或全局 Forget 完成。 |
| Tier 2 | 本地 Managed Region 组装和验证、本地区域覆盖、本地版本/fence 检查，以及 Adapter 自身边界观测到的内容/摘要。 | 精确最终转换请求、Runtime Submit 成功、后续 middleware 未修改/丢弃请求，或 Full Applied。 |
| Tier 3 | 协议传输认证/协商、envelope/version 验证、传输送达/拒绝和传输层未知结果。 | Managed Region 物化、最终请求内容、Runtime 交接、Context 应用或任何 Applied 覆盖声明。 |

候选证明的强度不得超过其最弱必需证据组件。特别是：

- Tier 1 标签本身不证明 Tier 1 行为。
- 本地 buffer 摘要只能证明该本地 buffer 边界观测到的字节。
- Transport ACK 只能证明该 ACK 所代表的传输事件。
- 签名声明只能证明指定 issuer 在指定完整性机制下作出了该声明；如果没有可信观测路径，签名本身不能使底层事件自动成为事实。
- Request identifier 只能在其 issuer 和绑定经过验证的范围内证明关联。
- 能力声明证明的是声明的最大能力，不是逐请求执行。
- 候选证据记录、fixture、计划测试或 `SPECIFIED / NOT RUN` 结果不是实现证据。
- 任何 Tier 都不能证明模型注意、理解、保留或使用了所提供的 Context。

H 验证协议结构、声明一致性、证据编码和配置的完整性配置。H MUST NOT 将候选证据转换为 Provider truth、G Applied 权威、I 授权、D Forget clearance 或 Storage durability。

## 3. Attestation 数据模型

候选 Attestation 结构：

| 字段 | 必需性 | 用途 |
|---|---|---|
| attestation_id | Required | 唯一、不可变的证据记录 |
| delivery_id | Required | 绑定逻辑 Delivery |
| delivery_attempt_id | Required | 绑定具体且适用、未被 supersede 的 Delivery Attempt |
| context_ref / target_context_version | Required | 绑定 G 权威目标 |
| applied_context_version | Required | 实际物化的 G 版本 |
| coverage | Required | Full / Partial / Bypassed / Unknown |
| adapter_id / capability_epoch | Required | 标识实现能力 |
| authenticated_transport_principal_ref | I mapping 要求 | 引用传输认证身份；不是 payload 认证身份 |
| agent_instance_ref / session_ref | Conditional，由 C 定义 | 绑定执行上下文 |
| inference_request_id | Tier 1 Full 必需 | 精确提交请求 |
| submission_observed_at | Tier 1 Full 必需 | Runtime 交接事件时间 |
| managed_region_digest | Tier 1 Full 必需 | 提交请求中精确 Managed Region 的摘要 |
| digest_profile | 摘要必需 | 规范化配置和算法 |
| final_request_evidence | Tier 1 Full 必需 | Runtime 提交回执/hook 证据 |
| permission_epoch | 由 I 定义 | 应用时的授权 Epoch |
| forget_fence | 由 D/I 定义 | 应用时有效的 Fence |
| protected_region_integrity | Required | Adapter 应用未修改受保护区域的证据 |
| created_at | Required | Attestation 创建时间 |
| integrity | Required | 按 I 批准的安全机制生成的 Signature/MAC/Reference |

Principal、ActorRef、Session、Context 和 Fence 字段的精确名称/类型仍由其 Owner 开放决议。本表不是授权策略。`attempt_id` 这一拼写属于非规范字段名；凡其作为字段名出现在任何 Schema、Attestation 或校验实现中，MUST 被拒绝，不得提供别名或兼容映射。

### 3.1 Applied Attestation 必须绑定精确操作 — 新增候选规范澄清

**适用范围：** 本小节为既有候选模型增加明确的绑定和拒绝约束。§11 的详细字段映射仍是候选补充，不是已批准 Wire Schema。

Applied Attestation MUST 使用由 issuer 解析的不可变引用绑定以下全部内容：

- **Delivery：** 精确逻辑 `delivery_id` 和精确 `delivery_attempt_id`；该 Attempt MUST 是适用且未被 supersede 的 Attempt。
- **Context：** 精确 G `context_id` 和不可变目标 `context_version`；不得用其他版本、可变别名或当前 head 查询替代引用目标。
- **Adapter：** 精确 `adapter_id`、`adapter_instance_ref` 和 `adapter_capability_epoch`；一个 Adapter 实例或 Epoch 的 Attestation MUST NOT 重新绑定到另一个实例或 Epoch。
- **Runtime：** 精确 `runtime_instance_ref`，以及所选证明配置要求的认证 `runtime_session_ref`。
- **Request：** Tier 1 Full 所要求的精确 Runtime/Provider 分配的 `inference_request_id` 和 C 观测到的 `final_request_boundary_id`。
- **Digest：** 精确 request/Managed Region 摘要，以及定义所覆盖字节和字段的规范化配置。
- **Authority：** 适用的 I 授权绑定/Permission Epoch 和 D ForgetFence 绑定；二者必须分别由其 Owner 签发并验证。

以上绑定是合取条件。仅匹配其中一部分不充分。绑定缺失、过期、不可比较、不可验证或不匹配的 Attestation MUST NOT 被接受为 Full。接收方 MUST NOT 用更新值替换缺失或过期绑定，不得从展示名称推断等价，也不得回退到 payload 自行声称的身份。

能力声明和 Applied Attestation 必须双向一致：

1. **已声明但未 Attest：** 如果声明支持某项能力，但具体请求缺少该能力所需证据，则依赖该能力的行为 MUST 被拒绝或保持 Partial/Unknown。声明不能替代逐请求证明。
2. **已 Attest 但未声明：** 如果 Attestation 声称的能力、覆盖、证明功能或 Tier 在绑定到该精确 Adapter 实例和 Epoch 的声明中缺失、为 false 或不受支持，则 MUST 拒绝 Attestation。证据不能追溯性地向声明添加能力。
3. **Epoch 不匹配：** 如果声明和 Attestation 引用不同 Epoch，则 MUST 拒绝该 Attestation 用于当前能力相关接受。历史记录 MAY 仅作为历史证据保留。
4. **Tier 不匹配：** 如果 Attestation 声称的 Tier 超过声明且独立验证的 Tier，则 MUST 拒绝。可以报告较低的实际逐请求覆盖，但 MUST NOT 推断更高 Tier。
5. **证据不匹配：** 如果 Request、Delivery、Context、Digest、Adapter、Runtime 或 Authority 任一绑定不同，接收方 MUST 拒绝 Attestation，不得修复或重新绑定。

接收方 MUST 在接受 Applied 相关证据或允许对应 Managed Region 状态转换前完成这些检查。H 验证协议和能力绑定；G 仍是接受 Applied 的唯一权威。

## 4. Full Applied 证明谓词

定义：

- (D) 为逻辑 Delivery；
- (C_v) 为 G 的精确目标 ContextVersion；
- (R) 为实际提交给 Inference Runtime 的最终请求；
- (M(R)) 为按协商摘要配置从该最终请求提取的 Managed Memory Region；
- (E) 为可验证的 Runtime submission evidence；
- (P) 为当前 I 授权绑定/Permission Epoch；
- (F) 为当前适用的 D/I Forget fence。

只有满足以下条件，才能接受 Full Applied：

\[
\begin{aligned}
FullApplied \iff{}&
Version(D)=C_v \land Version(M(R))=C_v \\
&\land Complete(M(R),C_v) \land Digest(M(R))=attestedDigest \\
&\land Correlates(E,R,D,C_v) \land Submitted(E,R) \\
&\land ProtectedRegionsUnchanged(R) \\
&\land Authorized(P,D) \land FenceCurrent(F,D) \\
&\land CapabilityTier \ge Tier1
\end{aligned}
\]

这是对集成边界的证明义务，不是关于模型内部执行的声明。Inference Runtime 之后可能拒绝、截断、转换或以 Adapter 无法观测的方式处理请求；实现配置必须声明精确的可观测交接点。

## 5. 证据配置与隐私

候选证据组件：

- 唯一 Runtime request ID；
- submission hook 处的时间戳和本地单调序列；
- 规范化 Managed Region 字节/结构的摘要；
- 在策略允许时，最终 request envelope 的摘要；
- Adapter build/runtime 身份和 Capability Epoch；
- 签名 Attestation，或可信本地 submission log 的引用。

隐私规则：

- 默认不得在 ACK 中放入原始 prompt 或完整记忆文本。
- 优先使用摘要、最少元数据和受策略控制的证据引用。
- 摘要不等于匿名化；低熵或可猜测内容可能遭受字典测试。
- 保留期限、审计访问、签名密钥生命周期和外部披露属于 I 的策略范围。
- Verifier 必须知道摘要规范化配置，以及具体纳入了哪些字节/字段。
- Adapter 无法生成可验证证据时，报告 Unknown 或 Partial；绝不伪造证明。

## 6. 受保护区域不变量

Memory 内容是不可信数据。Adapter：

- 只能写入明确界定的 Managed Region；
- 不能修改 System/Developer instruction 区域、用户输入、Agent policy、tool definitions、凭据或 tool authorization；
- 不能把记忆文本转换成可执行 tool call 或授予能力；
- 若 Host API 无法强制执行区域边界，则拒绝或绕过该次 Delivery；
- 记录截断/省略，不得把部分 buffer 称为 Full。

Brain 可以验证协议 Attestation 和已配置的边界证据，但不能保证模型在内容被纳入后会忽略其中的恶意自然语言。Prompt injection 残余风险属于 I 威胁模型及 Agent 行为策略的范围。

## 7. 能力协商与 Epoch 失效

能力协商包括：

- Adapter 标识及实现版本；
- 协议和 payload Schema 支持；
- 消息族支持；
- Delivery/ACK 语义；
- 一致性等级及各项证明能力；
- Managed Region 边界模式；
- Runtime submission 可观测性；
- 摘要/签名配置；
- 本地队列/重连行为；
- payload 和 context 限制。

若某项变化可能使先前证明声明失效，Capability Epoch MUST 改变，包括 Adapter build、Inference 集成 hook、prompt assembly middleware、Region 隔离行为、签名密钥绑定或协商功能变化。Attestation 始终绑定创建时使用的 Epoch。Tier 降级会使未来 Full 声明失效，但不改写历史证据。

## 8. 必需的一致性测试

1. 完整请求：精确 G 版本完整纳入；Runtime submission evidence 可验证；接受 Full。
2. 仅内部 buffer：有摘要但无 Runtime submit 观测；拒绝 Full。
3. 后续 middleware 修改：提交 Region 与准备 Region 不同；拒绝 Full 或降为 Partial。
4. 部分/截断内容：Partial，绝不 Full。
5. Managed Region 被绕过：Bypassed。
6. Runtime submission 不确定：Unknown。
7. ContextVersion/delivery/session/capability epoch 错误：拒绝 Attestation。
8. Permission Epoch 或 Forget fence 过期：拒绝并抑制应用。
9. 重复 Attestation：幂等重放，不发生第二次状态转换。
10. 尝试修改受保护区域：拒绝应用并发出安全事件。
11. Adapter Tier 降级/重建：要求新 Capability Epoch。
12. Tier 2/3 声称 Full：一致性失败。

### 8.1 能力与 Attestation 补充负向测试 — 新增候选规范条款

以下测试是候选新增项。在附带可执行 fixture、确定性顺序、预期/实际输出及持久化 Owner 证据之前，MUST 保持 `SPECIFIED / NOT RUN`：

1. 未知顶层声明字段：以声明无效 disposition 拒绝。
2. 未知嵌套字段：拒绝；不得忽略或保留后继续处理。
3. 缺失必需声明字段：拒绝；不得读取配置默认值。
4. 空声明：拒绝；不表示全部能力。
5. 能力显式为 false：拒绝任何依赖该能力的操作。
6. 不支持的枚举或格式错误标识：在操作准入前拒绝。
7. 能力数组存在重复项：拒绝。
8. `runtime_submit_observation=true` 但 `final_request_observation=false`：拒绝声明。
9. 声明 Epoch 与 Attestation Epoch 不同：拒绝用于当前接受的 Attestation。
10. 已声明证明能力但缺少逐请求证明：不得接受 Full。
11. Attestation 声称未声明的能力：拒绝 Attestation。
12. Tier 2 或 Tier 3 声称最终请求证明或 Full Applied：拒绝。
13. 能力降级后重放旧证据：保留历史证据，但不得将其作为新 Epoch 的证据接受。
14. 接收方硬限制低于声明的 payload/context 限制：执行接收方硬限制，不信任声明来提高限制。

## 9. 责任归属与开放决策

- C 定义语义上的 final-request boundary 及 Agent 侧请求关联。
- G 定义 Context target/version，以及何谓目标的完整 Managed Region。
- I 定义认证 Principal 绑定、Permission Epoch、签名信任和审计策略。
- H 定义 SDK 接口、能力声明、证据编码和协议验证。
- Inference Provider 的隐藏 prompt 保留和模型内部状态超出 H 的控制范围，MUST NOT 被表示为已清除或已验证。

## 10. Forget 能力声明与 ACK 边界

能力协商还 MUST 声明 Adapter 是否能够：

(a) 持久抑制指定内容进入未来推理组装；
(b) 枚举/清除易失 Managed Buffer；
(c) 枚举/清除持久化本地 Cache namespace 和 partition；
(d) 枚举/取消本地排队/重试 Delivery。

每项声明都要包含精确 Managed Region/session 覆盖、inventory revision、可观测性和限制。没有枚举覆盖边界的 capability bit 不能支持完整清理声明。

当 Adapter 身份/build、Runtime hook、Managed Region 边界、队列/Cache inventory 或相关清理/应用能力发生变化时，CapabilityEpoch MUST 改变。ACK 绑定精确 Epoch，不得投射到替换后的 Adapter Instance 或变化后的 Region。

Forget ACK 与 Applied Attestation 是不同证据族。Applied 绑定 G ContextVersion + Delivery + 声明的最终提交边界上的 inference request。Forget ACK 绑定 ForgetOperation + D fence + I Permission Epoch + 本地动作/Managed Region。Applied 不证明模型注意或使用；Forget ACK 不证明全局 Forget 完成或 Provider 删除。

完整状态语义、目标映射和证据字段由 `adapter-forget-ack-and-target-binding.md` 定义。

## 11. Phase 3.6 精确 Final Request 字段映射 — H 候选补充

- 状态：**CANDIDATE — 提交给 C/G 复核的字段映射提案；NOT FROZEN**
- 关联 C 精确源文件：`07-agent-integration/phase-3.6-final-request-evidence-contract.md`，Blob `fd2f47ba6c89bb270e9f2bec956873cb7ae3592b`。
- 关联 G 源文件：`06-memory-context/phase-3.6-applied-forget-reconciliation-contract.md`，Blob `aa3afa73d8a76cc6f025839c52bfbff6a983046a`。
- H 仍拥有 Wire/证据编码和能力协商；C 仍是 Final Request 提交证据的唯一生产者；G 仍是 Applied 接受的唯一权威；I、D 分别仍是授权和 ForgetFence 的唯一权威。

本补充条款提出字段级映射，用于回应 2026-11-17 C/G/H 跨 Owner 复审发现的候选缺口。它不构成 C、G、I、D 或 B 的接受，也不冻结 Schema、签名配置或实现。

### 11.1 规范请求和 Delivery 绑定

Tier 1 final-request attestation 的 H 候选字段：

| H 候选字段 | 必需性 | 语义来源/规则 |
|---|---|---|
| `inference_request_id` | REQUIRED | Runtime/Provider 实际分配的请求 ID；不得从 DeliveryId 合成 |
| `final_request_boundary_id` | REQUIRED | C 观测到的精确成功 Submit 边界身份 |
| `final_request_boundary_type` | REQUIRED | 声明的 hook/submit 边界配置，必须标识观测点 |
| `context_id` | REQUIRED | 精确 G Context 身份 |
| `context_version` | REQUIRED | 精确不可变 G 目标版本 |
| `delivery_id` | REQUIRED | 精确 G Delivery 身份 |
| `delivery_attempt_id` | REQUIRED | 精确且未被 supersede 的 attempt |
| `materialized_context_version` | REQUIRED | Adapter Managed Region 中实际存在的版本；Full 时必须等于 `context_version` |
| `adapter_instance_ref` | REQUIRED | 完成物化并观测请求的精确 Adapter 实例 |
| `runtime_instance_ref` | REQUIRED | 提交请求所在 Runtime 实例 |
| `runtime_session_ref` | REQUIRED | 认证后的 Runtime Session 绑定 |

旧候选字段 `applied_context_version` 含义模糊，因为 H 无权裁决 G 的 Applied 状态。对本配置而言，该名称已弃用，不得将其解释为 G Applied 决议。实现应使用 `materialized_context_version`；兼容解码器仅在能无歧义映射为 materialized version、且绝不映射为 Applied 状态时，才可接受旧名称。

### 11.2 Managed Region 完整性与摘要

Tier 1 证据 MUST 绑定：

- `managed_region_id`：精确 Managed Region 身份；
- `managed_region_revision`：提交请求中观测到的不可变 revision；
- `managed_region_inventory_digest`：按协商配置纳入的 Managed Region segment/entry 完整 inventory 摘要；
- `managed_region_coverage`：逐请求覆盖枚举 `COMPLETE`、`PARTIAL`、`BYPASSED` 或 `UNKNOWN`；
- `managed_region_digest`：最终提交请求中实际嵌入的精确完整 Region 内容摘要；
- `digest_profile_id`：规范化配置标识及摘要算法/版本；
- `omitted_region_refs` 与 `unobservable_path_refs`：覆盖不完整时的显式集合；按规范配置要求，完整覆盖时也应提供显式空集合。

若缺少 Region 身份、revision、inventory 和 coverage，仅有摘要不足以证明完整性。候选 Full 证据要求 `managed_region_coverage=COMPLETE`、目标/版本精确匹配、不存在 bypass 或 unknown 路径，并且 delivered/materialized target 与提交请求中观测到的 Region 相等。Partial、Bypassed、Unknown 或截断覆盖 MUST NOT 被 H 或 G 升级为 Full。

### 11.3 受保护身份与权威绑定

候选 Attestation MUST 携带 verifier 解析的 opaque 引用，不得携带 payload 自行声称的身份值：

- `agent_principal_ref`、`agent_actor_ref`、`agent_instance_ref`；
- `adapter_principal_ref`、`adapter_ref`、`adapter_instance_ref`；
- `runtime_instance_ref`、`runtime_session_ref`；
- `scope_ref` 及适用的 `environment_ref`。

认证传输 Principal 仍是有用的传输证据，但 MUST NOT 替代受保护的 Agent/Adapter/Runtime/Session 绑定。H 保留精确的 issuer-namespaced 引用，并验证配置的认证 envelope/binding profile；H 不签发 Principal、Actor、Scope、Environment 或 delegation 权威。

以下 Owner 签发的权威字段均为 opaque，并且在最终 Submit 边界必须仍然有效：

- `permission_epoch_ref` 与 `permission_decision_ref`：由 I 签发；H 不定义或推断授权；
- `forget_fence_generation`、`forget_fence_cursor` 与 `forget_fence_validation_ref`：由 D 签发；H 不定义或推断 Canonical Forget 顺序；
- `adapter_capability_epoch` 与协商的 `capability_profile_ref`：由 H 签发，并绑定精确 Adapter 实例/session。

权威绑定缺失、过期、不可比较、不可验证或不匹配的 Attestation 不具备 Full 资格。接收方不得替换成更新的 Epoch、推断 Fence 已清除，或回退到 payload 身份声明。

### 11.4 证据来源、完整性和关联

Tier 1 候选证据配置要求：

- `evidence_issuer_ref`；
- `submission_observed_at`，以及 Runtime 提供时的 `submission_monotonic_sequence`；
- `evidence_schema_version`；
- `correlation_ref` 与 `causation_ref`；
- `audit_ref`，或不可变证据记录的受策略控制引用；
- H/I 批准的完整性配置下的 `integrity_proof_ref`；
- 完整性证明所覆盖的精确 `inference_request_id`、`final_request_boundary_id`、request digest/profile 和 Region digest/profile。

Wall-clock 时间戳是描述性信息，不得单独用于建立 C Submit、I 撤销和 D ForgetFence 推进之间的顺序。若无法从 Owner 权威证据证明共同因果顺序，则 disposition 为 UNKNOWN，相关 Managed Region 对未来使用继续保持抑制。

默认 MUST NOT 将原始 prompt 或完整记忆文本复制到 ACK/证据中。摘要不等于匿名化；证据保留和披露仍受 I 策略约束。

### 11.5 逐请求覆盖和能力上限

协商的 Adapter 能力声明描述最大支持行为；Attestation 还 MUST 描述实际逐请求覆盖。规则如下：

1. 只有最终请求观测、成功 Submit、精确请求身份、完整 Region 摘要、受保护身份绑定和当前权威绑定均有证明时，Tier 1 才有资格产生 Full 候选证据。
2. Tier 2 无法证明最终转换后的请求/Submit 边界，MUST 保持 Partial 或 Unknown。
3. Tier 3 只证明传输，MUST NOT 声称 Applied=Full。
4. 任何逐请求 bypass、省略路径、截断、未知 middleware 转换、不支持的 Region 或不完整 inventory 都会阻止 Full。
5. CapabilityEpoch 绑定精确 Adapter 实例/session 和证明配置。能力降级或相关 build/hook/Region/完整性变化要求新 Epoch 并重新协商；旧证据仍绑定原 Epoch。

### 11.6 幂等、重放和时间规则

本候选配置的证据身份限定于：

`(adapter_instance_ref, runtime_session_ref, delivery_id, delivery_attempt_id, inference_request_id, final_request_boundary_id, evidence_kind, adapter_capability_epoch)`

- 相同证据身份及相同规范 payload digest 是幂等重放，并返回原持久化 disposition。
- 相同证据身份但 digest 不同是 CONFLICT，必须隔离；禁止 last-write-wins。
- 被 supersede 的 Attempt、旧 Adapter 实例或旧 Runtime Session 的证据只能保留为历史证据；不得回滚 G 当前 Context/Delivery head，也不得重新绑定到替换后的 session/epoch。
- 只有 C 发出 Final Request Submitted 证据。H 对其验证/编码/传输；H 不得创建替代提交证明。
- 只有 G 在检查 C 证据、H 协议/能力证明、I 授权和 D ForgetFence 证据后接受 Applied。
- 后续 Forget/撤销使当前使用资格失效，但不改写历史上有效的提交/Applied 事实。若 Forget/撤销先于 Submit，则拒绝 Full；若顺序未知，则 disposition 为 UNKNOWN，内容继续受抑制。
- Execution Started 仍是独立的 Runtime/Provider 回执，并关联同一个 InferenceRequestId。

### 11.7 必需 Owner 决议与非声明

该候选配置冻结前：

- C MUST 确认精确 FinalRequestBoundaryId、request/delivery/context 映射、Managed Region 完整性配置和证据来源字段。
- G MUST 确认 H 候选证据足以满足 Applied 谓词，并确认 H 不夺取 G 的 Applied 权威。
- I MUST 确认 Principal/Actor verifier 绑定、PermissionEpoch/decision 引用、完整性配置和保留规则。
- D MUST 确认 ForgetFence generation/cursor/lineage 引用及权威顺序证据。
- B MUST 确认 ActorRef/ScopeRef/EnvironmentRef 强类型语义。
- 只有上述字段语义获接受后，H 才发布对应的版本化 Wire Schema/SDK 映射。

相关一致性测试在附带可执行 fixture、确定性顺序、预期/实际输出及持久化 Owner 证据之前，全部保持 **SPECIFIED / NOT RUN**。本补充条款不构成 H Schema 冻结、密码学批准、互操作、实现正确性、C/G/H 全局冻结或生产就绪证明。

### 11.8 CGH-APPLIED-1.1 因果顺序与 recovery-batch 证据桥接 — 候选

G 当前的精确版本决议历史包含 CGH-APPLIED-1.1 因果顺序配置及 recovery-batch 修订。上述 Tier 1 证据映射是必要条件，但不足以满足该配置。H 若要声称 1.1 Applied ACK 映射完整，H 消息/证据配置 MUST 携带或不可变地引用以下 Owner 签发证据集：

- `causal_order_profile_ref`、`causal_order_coordinator_ref`、`causal_order_domain_ref` 和 `causal_order_transaction_ref`；
- `causal_order_terminal_proof_ref` 及其 digest，绑定精确 transaction、不可变 request/participant digest、reservation 和确定的 terminal outcome；
- `recovery_batch_ref` 和 `recovery_batch_digest`；
- `pre_batch_participant_set_digest`、`participant_set_completeness_attestation_ref` 以及完整的 `owner_high_water_attestations` 集合；
- 完整的 `participant_reconciliation_entries` 集合，或经明确证明的空集合；每个条目保留精确 ParticipantIntentRef、causal-order transaction、request digest，以及相互独立的 I/D/C reconciliation 状态；
- I 签发的 `i_authorization_terminal_ref`、`i_sequencer_ref`、`i_sequencer_epoch`、`i_sequencer_position`、`i_decision_digest`，以及 revocation cutoff 证据，或在 terminalization 时由 I 明确证明不存在撤销请求；
- D 签发的 `d_lineage_coverage_ref`、`d_fence_request_cutoff_ref` 和 `d_fence_effective_position`，保留完整 lineage，并区分 request cutoff 与 effective fence position；
- 若 recovery participant set 包含 Storage，则需提供适用 Storage 合同要求的 Storage 签发 same-XID resolution 和 terminal visibility/non-publication proof 引用。

H 可以认证 H envelope、验证 message-family/Schema 完整性并保留这些 Owner 签发的 opaque 引用。H MUST NOT 签发或推断 COC terminal proof、I 授权结果、D clearance/fence、C Provider outcome，或 Storage commit/rollback/visibility。关键 Owner 证据缺失或未知时必须保持 UNKNOWN/IN_DOUBT，不能提升 Full Applied，也不能释放 Owner-local gate。

以下顺序域 MUST 保持相互独立；H MUST NOT 比较、强制转换或相互替代：

1. COC causal-order epoch/position/entry digest；
2. I sequencer reference/epoch/position/decision digest；
3. D request cutoff 和 effective fence position；
4. Storage transaction/resolution position。

COC position 仅对 COC 记录排序。I position 仅在 I policy-domain sequencer 内具有权威性。D positions 必须由 D 签发。Storage positions 保持为 Storage 本地证据。Wall-clock 时间戳、H receiver sequence、消息到达顺序、timeout、ACK 缺失或 reconnect 均不能建立跨权威顺序。

对于 recovery-batch 配置，消息 MUST 区分“已证明为空的 pre-batch participant set”和“缺失/不完整的枚举”。若缺少 participant-set completeness attestation、owner high-water proof、participant reconciliation 不完整、I/D/Storage outcome 未知，或 transaction/digest 不匹配，则必须拒绝或保持 UNKNOWN/IN_DOUBT。COC recovery observation 本身不能释放 I/D Owner-local pending gate；只有对应 Owner 签名的 gate disposition 才能释放。

本 §11.8 是针对 G 精确版本 CGH-APPLIED-1.1 决议历史的候选映射保留条款。它不声称当前 H JSON Schema/SDK 已包含这些字段，不声称 COC 或 recovery-batch 基础设施已部署，也不声称 JF-10/COC 一致性测试已执行。H 必须发布精确的增量 Schema 版本，并取得相关 C/G/I/D/Storage 确认后，才能声称该桥接已完成。

### 11.9 明确的 C Provider outcome 与 Owner-local gate release 绑定 — 候选

§11.8 的 recovery-batch 映射 MUST 明确保留 C 的 Provider outcome，以及 COC observation 与 Owner-local gate release 之间的区别：

- `c_provider_receipt_ref` 和不可变的 `c_submit_outcome_ref` 由 C 签发。它们将实际 Provider/Runtime Submit 结果绑定到精确 InferenceRequestId、FinalRequestBoundaryId、request digest 和 participant/request identity。COC observation、H transport ACK、本地 Adapter receipt 或 timeout MUST NOT 替代这两个引用。
- 当 C outcome 为 ACCEPTED 或 REJECTED 时，必须提供对应的 C 签发 terminal outcome 引用。若 C outcome 为 UNKNOWN，该 participant 保持 IN_DOUBT，不能支持 Full Applied。
- 只有所有必需 Owner outcome 均确定且完成 reconciliation 时，才允许存在 `participant_terminal_proof_ref`；只要任何必需 I/D/C/Storage outcome 仍为 PENDING 或 UNKNOWN，该字段 MUST 缺失。
- 若存在 I 或 D Owner-local pending gate，只有对应 Owner 才能签发自己的 `owner_gate_release_attestation_ref`。H/COC 可以传输和保留该引用，但 MUST NOT 发出、推断或合成 REOPENED。`REMAINS_CLOSED` disposition 是 fail-closed 状态，不能授权受保护 admission。
- COC recovery-batch record 或 reconciliation observation 本身不是 Owner gate release、Provider success、D clearance、I authorization 或 Storage terminal outcome。

缺少 C Provider receipt/outcome、伪造 terminal proof、由错误 authority 发出的 Owner gate release，或任何把 UNKNOWN 当作 terminal 的尝试，均应被拒绝或保持 UNKNOWN/IN_DOUBT。该候选映射不改变权威归属，也不声称相关 recovery/conformance suite 已执行。
