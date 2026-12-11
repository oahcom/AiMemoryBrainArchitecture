---
document_metadata:
  steward: "Architecture Governance"
  domain: "protocol"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Owner ruling #3324 defines an explicit normative subset; production implementation, durability, multi-replica linearizability and cross-owner acceptance are not claimed."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "H BMCP 幂等命名空间、请求去重、持久回执、线性化与重放边界"
    canonical_scope_id: "protocol/h-idempotency-replay-boundary"
    canonical_scope_keywords:
      - "bmcp"
      - "idempotency"
      - "namespace"
      - "replay"
      - "durable-receipt"
      - "linearization"
      - "unknown"
      - "attempt-identity"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
    en: "docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
    zh-CN: null
---

# H 幂等命名空间与重放边界合同

- 合同 ID：H-IDEMPOTENCY-REPLAY-001；版本 0.1.0。
- 状态：**Draft（全文审批待完成）；Owner 裁决 #3324 明确的规范子集为规范要求；实现与符合性未验证；非线缆/Schema 冻结。**
- 工作项：AID-2026-099（PROVISIONAL）。
- H 拥有 BMCP 请求身份、传输 Attempt、协议回执与重放披露。H 不拥有 C Provider Outcome 真值、G Applied、D ForgetFence、I 授权策略或 Storage 物理原子性。

## 1. 阅读规则与术语

本文全文审批状态仍为 Draft，且不构成实现证据。第 12 节由 Owner 裁决 #3324 明确列出的规范子集属于规范要求；该子集以外的 MUST/MUST NOT 表述仍属候选要求。DOCUMENTED_ONLY 检查文本是否定义规则；EVIDENCE_REQUIRED 必须提供精确版本实现、存储、符合性或 Owner 证据，不能仅凭文字通过。

第 12 节明确纳入规范子集的命名空间与重放要求，是**Issue #3324 的新增规范性设计约束**。不得将其表述为此前已经批准的 BMCP 1.2.17 要求；它们不改变历史 1.2.17 Schema 或线缆格式基线，也不构成实现完成证明。全文审批仍待完成；生产实现与采用仍须具备适用的 H/I 及跨 Owner 符合性证据并获得批准。

- **逻辑操作（Logical operation）：** 一次语义意图，在传输重试中保持稳定。
- **幂等键（Idempotency key）：** 调用方生成的稳定 Token，在明确的 authority/tenant/principal/tool/operation 命名空间内标识该逻辑操作。
- **命名空间元组（Namespace tuple）：** 用于查找与隔离的完整规范身份元组。
- **命名空间编码（Namespace encoding）：** 完整元组的确定性、带版本、长度分隔的字节表示。
- **Attempt ID：** 一次具体入口/传输执行。每次重试均为新 Attempt。
- **回执（Receipt）：** 对准入或终态结果的不可变证据；不证明 C Provider 成功或 G Applied。
- **Duplicate：** 请求处置分类，不是持久生命周期状态。
- **重放期限（Replay horizon）：** 从 H 持久准入后开始计算的最长策略授权时间区间，在该区间内，同一逻辑操作可以被解析为原始身份的重试。

## 2. 权限边界与精确源 pin

| 事项 | 权限归属 | H 边界 |
|---|---|---|
| BMCP 封套、请求/Key 绑定、传输 Attempt、协议回执和重放响应 | H | 本候选定义拟议 H 侧边界 |
| Provider handoff outcome 与不可变 CSubmitOutcome | C | H 解析/认证精确 C 记录；不得改写 C Outcome 或 SideEffectStatus |
| Applied 决策及 AppliedAttestation / DeliveryAttempt 关联 | G | H receipt/ACK 不等于 Applied；仅 G 拥有 Applied |
| ForgetOperation、Fence generation、目标 lineage 与 suppression | D | 重放披露前复核 D 当前性；H 不创建、推进或清除 Fence |
| 当前授权、PermissionEpoch、issuer/key 状态和重放授权 | I | H 调用 I 所有的当前授权；历史签名不足以授权 |
| 业务变更、幂等原子性、提交/恢复和物理存储 | Storage | H 消费 Storage 证据，不定义后端 Schema 或事务协议 |

从 main 基线 **d5107f68a7f1b61f5f2f7352fadf828aae06cf1c** 读取：

- 07-agent-integration/applied-evidence-contract.md — Blob **273efdd1b02bd9302fc968f07c6d094da2582a6e**：H receipt/ACK 不等于 Applied；重试保持逻辑 Delivery ID 并使用不同 Attempt ID；G 仅从已验证的不可变 C/H 证据投影 Applied。
- 06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md — Blob **833815e37ac8d7505d93a0a115421dafe3eb08ad**：G 拥有唯一持久的每请求 Applied 决策；H 证据只是多个谓词之一；适用 JF-10 时要求 Storage same-GID 终态解析及原子 VisibilityPointer/PublicationReceipt 或 non-publication 证明。
- 01-system-architecture/forget-fence-and-completion-contract.md — Blob **760a1d48011f2a66c23abcf825a3d067e79b8821**：D 拥有 ForgetOperation/Fence 和 canonical suppression；I 拥有授权、保留策略和全局完成；H 拥有 wire、Adapter 本地状态、重连及可信应用/清除确认。
- 08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md — Blob **331567bca23756a19e4266102855ff796083b3a2**：其 namespace 是 D 的 ProducerWork Registration Ledger namespace，不是 H 幂等命名空间；不得别名或复用。
- 02-domain-model/phase-1-storage-trait-contract.md — Blob **22ca7cd3777e0132e25f084084610f1e90b60d21**：候选 Storage seam 规定 immutable version、current-version CAS、idempotency record 和 canonical commit sequence 属于同一可恢复边界；同 key/同 digest 可返回原回执；同 key/不同 digest 是 IdempotencyConflict。形状测试不证明后端原子性/持久性。
- H Phase 3.8.25 — Blob **afa294bc42a8488e4569e6a8bdf5437c7a90e247**；H Phase 3.8.26 — Blob **7b73491c765091728af6f5306b9efd502cf7f30a**：重放披露前独立检查 I 当前授权和 D Fence，并精确关联 CSubmitOutcome record/sequence/payload-digest/final-boundary；resolver/verifier seam 尚未验证。

**Storage / AID-2026-098 依赖：** AID-2026-098 已随 PR #1283 合并进 main（merge commit cdba0b7360b81ba2693c57f0d89ad2e28832272c）；见 AID-2026-098。Storage 合同现有三份文件：10-storage-consistency/storage-physical-consistency-contract.md、docs/en/10-storage-consistency/storage-physical-consistency-contract.md、docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md。其 18 个检查点由 10 个 DOCUMENTED_ONLY 和 8 个 EVIDENCE_REQUIRED 组成；这是候选文档，不是实现或符合性证据。这只是纠正已过期的基线可得性表述，不改变 AID-2026-099 的任何规范结论；HIR-06 对 AID-2026-098 的引用仍然成立。本提案将 Storage 原子性与持久化细节留给 AID-2026-098，不臆造或重复定义。跨 Owner 冻结前，仍须 pin 其精确路径/版本/blob 并核验 H/Storage 映射。上述 Storage Trait 只是候选 seam，不能替代 AID-2026-098。<!-- corrected_by: AID-2026-108 -->

## 3. 幂等命名空间与 Key 所有权

### 3.1 规范查找身份

完整且唯一的查找身份为 HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)。authority/principal 到 owner 及 tool/scope 到 namespace 的确定性单射映射、隔离不变量与拒绝规则由 §3.5 规范定义。旧五字段或八字段元组均不得作为替代身份。

### 3.2 规范化与确定性元组编码

命名空间相等性 MUST 根据规范化后的组成部分计算，绝不能依赖展示字符串或临时拼接。

对每个文本组成部分：

1. 在构造元组前从权威来源解析其值。`authority_ref`、`tenant_ref`、`principal_ref` 和 `tool_ref` 必须是 authority 已解析的身份；`operation_kind` 和 `key_profile` 必须是已注册标识。
2. 要求输入为有效 Unicode，并将规范化后的值编码为 UTF-8。
3. 在校验和编码前执行 Unicode NFC 归一化。因此，规范等价的 Unicode 序列产生相同组成部分字节。
4. 不进行大小写折叠或小写化。NFC 归一化后的比较仍然区分大小写。协议拥有的固定标识必须使用其注册拼写。
5. 不得静默裁剪空白。前导或尾随 Unicode 空白均无效，MUST 拒绝。除非未来另一个经过独立审查的 profile 明确允许，否则身份组成部分不得包含空白或控制字符。内部空白不得折叠或改写。
6. 拒绝空值、无效 UTF-8、未配对 surrogate 输入、嵌入式 NUL、控制字符，以及无法解析为唯一权威身份的值。
7. 不透明 `idempotency_key` 按其声明的 `key_profile` 校验；H 不对其执行 Unicode 归一化、大小写折叠或其他改写。该 profile 必须定义其字节表示并拒绝格式错误的值。

命名空间编码 MUST 无歧义且带版本。本文定义的编码采用带标签、长度分隔的字段序列，严格按照以下元组顺序：

1. 固定的命名空间编码 discriminator，用于标识 H 幂等元组编码。
2. 编码版本标识。
3. 按 §3.1 所列顺序排列的每个元组组成部分，每个部分表示为固定字段 tag、无符号 32 位大端字节长度，以及精确的规范组成部分字节。

长度是 UTF-8 编码后的字节数，而不是 Unicode code point 或字符数量。禁止空组成部分，因此每个必填组成部分的编码长度必须大于零。无法在无符号 32 位长度字段内表示的组成部分必须拒绝。字段 tag 由编码定义固定，调用方不得自行提供或重新排序。

不需要分隔符转义，也不得以分隔符转义代替长度分隔。合法组成部分字节中出现的分隔符字符仍然只是普通数据，不能改变元组边界。实现 MUST NOT 使用 `:`、`/`、`|`、NUL、空白或其他分隔符拼接值来构造身份，即使某个部署认为这些字符不可能出现也不例外。

查找 Key 是精确编码后的元组；如果存储索引要求固定宽度 Key，也可以使用这些精确字节的抗碰撞摘要。如果使用摘要，实现 MUST 在查找时保留或验证完整规范元组，确保摘要碰撞不会合并不同身份。编码版本和所有组成部分 tag 都属于身份。未来编码变更必须使用单独标识的 profile，不得静默重新解释已有记录。

### 3.3 生成与碰撞隔离

1. 发起操作的 Producer/Client 在首次发送前生成一个 opaque key，并在重试/重连中保留。
2. 不得仅因 timeout、ACK 丢失或 reconnect 由 H 生成新 Key。
3. 每次传输执行分配新的 H Attempt ID。
4. Key generation MUST 使用至少具有 128 位 CSPRNG 熵的无填充 Base64URL（或其他 PG6-03 允许的 >=128 位 CSPRNG 密钥配置）；明确拒绝仅有 122 位随机熵的原始 UUIDv4 与至多 74 位随机熵的原始 UUIDv7。JSON Schema 仅校验格式，不能证明熵来源。
5. Namespace 组件必须使用 §3.2 定义的规范、无歧义、带版本、长度分隔的元组编码。禁止有歧义的分隔符拼接。
6. 不同 authority、tenant/scope、principal、tool 或 operation kind 下相同裸 Key 是不同身份，并且 MUST NOT 解析到、披露或修改第一个身份的回执或操作。同一完整元组但 request digest 不同则是 Conflict，不是第二个操作。
7. Key 不得仅由可变 Session ID、Agent 展示名、时间戳、payload digest 或 Attempt ID 派生。
8. 重试 MUST 从已认证且权威的请求上下文重新解析所有命名空间维度。如果任一维度与原元组不同，该请求就不是原操作的重试。H MUST NOT 改写原元组以匹配新请求。
9. 无法确立原 principal 或 tool 身份的调用方 MUST fail-closed；不得跨 principal、tool、tenant 或 authority 搜索匹配的裸 Key。

**跨 tenant/scope 和跨 authority 隔离是硬性不变量。** 相同裸 Key、request digest、operation kind、principal 或 tool 均不能建立不同 `tenant_ref` 或 `authority_ref` 之间的身份关系。隔离判定在元组构造时进行，并且在权威 ledger 查找时再次执行；其位置必须早于 Duplicate 分类、回执检索、重放披露或任何操作副作用。`tenant_ref` 或 `authority_ref` 任一不匹配，都意味着不同命名空间，MUST NOT 被视为另一命名空间的 Duplicate、Conflict，也不得被当作检查另一命名空间回执的许可。Scope 别名必须先由责任 authority 解析为相同的规范 tenant/scope 身份；未经证明的别名不具有等价性。

### 3.4 Request digest 绑定

首次接受将完整 namespace 元组绑定到一个不可变 request digest 和精确 final request boundary。Digest 算法、规范序列化、volatile transport 字段处理和 profile 协商由适用 C/H 合同拥有，必须一致 pin；本文不创建竞争的 digest profile。重试必须复现相同语义 digest。语义 payload 变化必须创建新逻辑操作和新 Key。

权威 H ledger MUST 在确认完整元组精确相等之后才比较 request digest。同一完整元组下 digest 不匹配属于 §7 定义的 Conflict。不同元组下 digest 匹配不构成 Duplicate，也 MUST NOT 导致跨命名空间回执披露。


### 3.5 Owner 裁决：规范六字段身份与确定性隔离映射

H 层唯一规范查找主键为：

HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)。

此前五字段及八字段元组均已被取代。任何调用方、验证器、ledger、收据或重放路径均不得将其作为替代身份。

| 六元组字段 | 确定性来源映射 | 强制隔离属性 |
|---|---|---|
| tenant_id | 通过权威 tenant registry 将已认证 tenant reference 解析为规范、不可变 tenant ID。 | 不同租户必须产生不同 tenant_id；无法解析的别名 fail-closed。 |
| owner_id | 通过权威 owner registry 将 (tenant_id, authority_ref, principal_ref) 映射为一个稳定 owner ID。该映射对不同授权主体必须为单射。 | 同一租户内，不同 principal 或同一 principal 在不同 authority 下不得共享 owner_id。显示名称、agent 名称、session 或 tool 均不是 owner ID。 |
| namespace | 通过权威 namespace registry 将 (authority_ref, tool_ref, scope_ref) 映射为稳定 namespace ID。绑定必须包含 tool 与规范 scope；未经证明的 scope 别名不等价。 | 不同 tool 或 scope 不得别名映射，除非 registry 证明其在同一 authority 下属于同一规范 namespace。 |
| operation_type | 已解析 namespace 内，语义命令对应的已注册稳定 operation-kind 标识。 | 不同语义操作必须使用不同 operation type；未知或未注册值 fail-closed。 |
| idempotency_key | 调用方生成的不透明 token；采用至少 128 位密码学安全随机熵（CSPRNG）的无填充 URL-safe Base64 编码（明确拒绝 122 位随机熵的 UUIDv4 与 <=74 位随机熵的 UUIDv7）。 | 查找前必须校验 key 语法；原始 key 永远不是全局查找键。 |
| schema_major | 请求/收据契约的正整数主版本。 | 不同主版本属于不同身份；禁止隐式跨主版本重放。 |

规范身份投影：authority_ref 与 principal_ref 是经过认证的授权输入，并以单射方式映射到 owner_id；tool_ref 与 scope_ref 是经过认证/授权的 namespace 输入，并映射到 namespace；operation registry 将语义命令映射到 operation_type。映射必须确定性、稳定覆盖整个重放期限、由 registry 权威提供，并在首次 ledger 查找前完成。映射材料缺失、歧义、未授权、过期或不可用时，必须以 UNKNOWN 或 INVALID 拒绝 admission；禁止默认值或有损回退。

隔离不变量：（1）不同 tenant_id 永不碰撞；（2）不同授权 owner principal 必须映射到不同 owner_id，包括跨 authority；（3）不同 tool/scope namespace 必须保持隔离；（4）只有六个规范字段全部精确相等后才能判定碰撞或重复；（5）任一字段不匹配均为独立 namespace，不得披露、修改或与另一元组的收据进行分类比较。H ledger 必须在 admission 与 replay lookup 时原子执行相同的完整元组比较。

protocol-domain discriminator 由 BMCP 契约族固定，key-profile 是校验配置而非额外元组维度。二者均不得用于重新引入竞争元组。规范元组编码必须版本化、长度分隔且无歧义；禁止使用存在歧义的分隔符拼接。

### 3.6 Key、冲突、墓碑与收据签名配置

H key 必须采用 ASCII 长度 22–128 且至少具有 128 位 CSPRNG 熵的无填充 URL-safe Base64（或其他 PG6-03 允许的 >=128 位 CSPRNG 密钥配置），并明确拒绝原始 UUIDv4（122 位随机熵）与 UUIDv7（<=74 位随机熵）。六元组相同且 request_digest_sha256 相同，必须解析到原收据；六元组相同但 digest 不同，必须返回 IDEMPOTENCY_PAYLOAD_CONFLICT（HTTP 422 或等价 BMCP 错误），不得修改原收据。六元组不同属于隔离的独立身份，不得与另一元组发生冲突比较。

重放墓碑到期时间相对于 admission 计算且不可变。收据必须包含 receipt_id、request_digest_sha256、tombstone_expires_at_utc、issuer_authority_id、issuer_key_id 与 signature_b64u。收据签名必须采用共享 PG1-04 配置：RFC 8785 JCS 规范化与 Ed25519；H 不得定义私有签名封装或替代算法。每次签发及受保护的重放披露均须检查 I 权威的 key/authority 状态。签名验证仅认证不可变收据字节，不替代当前授权或 D Fence 当前性检查。


机器可读回执 Schema（`H_IDEMPOTENCY_RECEIPT`，`bmcp.h-idempotency-receipt-1.0.0.schema.json`）：已明确延后至 Rust 实施阶段，将随 `bmcp-protocol` 消息类型清单测试同步合入。


## 4. 去重窗口与持久化

重放期限从同一身份首次成功完成 H admission 时开始计算，而不是从请求创建、首次网络发送、最后一次重试、回执检索或终态完成时开始。

- **窗口起点：** 权威 H replay ledger 为完整命名空间元组持久提交唯一 reservation，并绑定 request digest 和首个 Attempt ID 的时刻。这就是 §5 的 H admission 线性化点。持久化的 `admitted_at` 时间戳记录该时刻。
- **窗口键：** §3.1–§3.2 定义的完整规范 `HIdempotencyIdentity` 编码及其不可变 request digest。裸 `idempotency_key` 永远不是重放窗口键。
- **窗口时长：** owning policy 为该完整身份/profile 明确声明的最大 retry/recovery/replay 时间区间。策略必须在 admission 前定义有限且可执行的时长及其时间基准。H MUST NOT 臆造默认时长，也不得从 cache TTL、transport timeout、回执正文保留时间或实现偶然的存储生命周期推导。
- **窗口内边界：** 只有当权威 admission-relative 时间严格早于 `admitted_at + replay_horizon` 时，重试才属于重放期限内。在该时刻或之后即属于超窗。比较必须使用权威 ledger 的时间基准，而不是调用方提供的时间戳。
- **窗口内语义：** 完整元组精确匹配且 digest 相同的请求解析到既有逻辑操作和回执。MUST NOT 创建第二个逻辑操作或重复业务副作用。
- **超窗语义：** 在达到或超过期限后，携带相同完整元组和裸 Key 的请求 MUST 被拒绝，原因是幂等身份已过期。MUST NOT 将其视为新事件、新 reservation、可披露结果的 Duplicate，或重复副作用的授权。新逻辑操作必须使用新的幂等 Key 和新的逻辑操作身份。不得通过更改 digest 使过期身份重新生效。
- **期限未定义或不可用：** 如果 owning policy 在 admission 前未定义有限且安全的期限、无法验证其值，或无法建立权威时间基准，H MUST fail-closed 并拒绝 admission。如果 admission 后期限或其执行机制不可用，H MUST NOT 假设已经过期，也不得使用相同元组/Key 接纳新事件；必须保留 reservation/tombstone，并返回不披露信息的 Unknown/Pending 或 policy-unavailable 结果，直到能够进行权威解析。

**永久不可复用索引：** 权威 H ledger MUST 为每个已准入的完整 `HIdempotencyIdentity` 维护持久、线性化、不可驱逐的身份占用条目。该条目 MUST 保留精确规范元组编码（或抗碰撞索引值，并且每次命中时强制验证完整元组），以及不可变 admission identity 和 `replay_expires_at`。仅保存无法验证完整元组的 digest 索引不合格。该条目不是有 TTL 的缓存。

完整回执及其重放保护墓碑 MUST 至少保留整个声明的重放期限。期限结束后，H MAY 将完整回执/墓碑压缩为永久不可复用索引，但 MUST NOT 删除身份占用条目。压缩 MUST 按照先持久化永久索引、后删除完整墓碑或回执的顺序执行。如果存储系统不能原子完成迁移，安全顺序是：先持久写入并验证永久索引条目，再删除较大的记录。如果任一步骤结果未知，必须保留较大的记录并 fail-closed；绝不能根据记录缺失推断迁移已成功。

每次 admission 和 recovery lookup MUST 在创建 reservation 前查询权威索引。若完整元组精确匹配且 `replay_expires_at` 已到达或已超过，则无论 request digest 是否相同、完整回执是否仍然存在，都 MUST 拒绝该过期身份。若精确匹配但尚未到期，只能解析到原 reservation/回执，不能创建第二个操作。非匹配元组依照 §3 属于独立身份，MUST NOT 披露其他条目的信息。

永久索引条目 MUST 跨越重启、副本替换、备份/恢复、ledger 迁移和策略变更而保留。不得将其作为存储优化而驱逐、过期、重置、按分区裁剪或删除。索引规模随历史上准入的不同身份数量增长；本文不声称存在有限的全局存储上界。实现 MAY 使用更紧凑的表示，但 MUST 保留精确身份匹配和永久不可复用语义。如果配额、容量、损坏、复制滞后或索引不可用导致无法可靠查询或持久插入，H MUST fail-closed 并拒绝新 admission，或返回不披露信息的 Unknown/Pending；MUST NOT 驱逐旧条目，也 MUST NOT 将未登记身份视为新身份。

**候选容量与持续运行策略（提案；不代表已有实现）：** H 运维方 MUST 持续暴露并留存至少以下指标：永久索引条目数、在明确测量区间内的条目增长率、索引可用容量，以及预计容量耗尽时间。这些指标 MUST 作为运维指标持续监控；当预计耗尽时间不大于实测容量供给提前期加上运维方定义的安全余量时，MUST 发出告警。MUST 在容量耗尽前完成扩容；不得通过驱逐、过期、按分区裁剪或删除旧身份条目来管理容量或实现扩容。容量耗尽时，H MUST 对新 admission fail-closed，并发出明确、可操作的容量耗尽健康/告警信号，同时保留既有条目，并在适用时维持不披露信息的 Unknown/Pending 行为。只有在扩容完成，或迁移到更紧凑且等价的表示后，才可恢复 admission；该表示 MUST 保留持久化的精确身份匹配和永久不可复用语义，并且在恢复 admission 前 MUST 验证迁移后的索引完整、持久且可供权威查询。这些仅为拟议的运维约束，不声称当前已经实现指标、告警、自动扩容或恢复流程。

响应正文、telemetry、payload material 或其他非身份数据过期，不允许复用 Key。完整回执的删除或压缩 MUST NOT 移除将过期身份视为新事件的保护。完整回执或墓碑缺失绝不构成身份可复用的证据；永久索引才是既有未过期 reservation 与过期身份的必要正向证据。

本节明确规定的 admission-relative 期限、边界比较、过期 Key 拒绝、永久不可复用索引以及未定义期限时 fail-closed 行为，是本文新增的规范性设计约束。本节不声称 BMCP 1.2.17 此前已经固定重放时长或编码过期状态。

- H 协议回执/重放元数据保存在 H 所有的持久 ledger。业务变更、immutable domain version、CAS、idempotency record 和 canonical commit sequence 由 Storage 所有，并遵循 AID-2026-098。
- H admission receipt 不证明 Storage 业务提交。Storage prepared receipt 本身也不是 G Applied。
- 若 H 与 Storage ledger 无法按适用 Storage/COC 合同原子更新，操作保持 Pending/Unknown，直到 reconciliation 证明终态。

## 5. 线性化点

存在两个不同的点：

1. **H admission 线性化：** 权威 H replay ledger 提交完整元组、request digest、logical operation 引用和首个 Attempt ID 的唯一 reservation，并生成持久 admission receipt 的时刻。并发竞争必须串行化为一个赢家。此前请求未被持久接受；此后重试解析到同一逻辑操作。
2. **Domain-effect 线性化：** Storage AID-2026-098 定义的业务变更及其 idempotency receipt/canonical commit sequence 作为一个可恢复边界提交的时刻。H 不定义该事务，H admission 不意味着该点已发生。

C final request boundary、CSubmitOutcome 和 G Applied 线性化仍由 C/G 独立治理。H 线性化不意味着 Provider handoff、Adapter application 或 G Applied。

## 6. 持久回执与不可变性

候选回执最小字段（仅字段词汇，不是冻结 Schema）：

~~~yaml
receipt_schema: bmcp.h-idempotency-receipt/1.0.0
receipt_id: <stable opaque ID>
tenant_id: <canonical tenant ID>
owner_id: <injectively mapped authorized owner ID>
namespace: <authority/tool/scope registry namespace ID>
operation_type: <registered semantic operation type>
idempotency_key: <unpadded >=128-bit CSPRNG Base64URL token (UUIDv4/UUIDv7 rejected)>
schema_major: <positive integer>
request_digest_sha256: <64 lowercase hexadecimal characters>
tombstone_expires_at_utc: <immutable admission-relative UTC timestamp>
issuer_authority_id: <PG1-04 authorized issuer Authority ID>
issuer_key_id: <PG1-04 Ed25519 signing key ID>
signature_profile: PG1-04
canonicalization_profile: RFC8785-JCS
signature_algorithm: Ed25519
signature_b64u: <86-character unpadded Base64URL Ed25519 signature>
~~~

回执还绑定经认证 caller/principal 和 I 授权决策引用，但二者不能替代重放时的当前授权。命名空间中的 `principal_ref` 是规范的发起 principal 身份；回执中的 caller/authentication 证据记录用于确立该身份的已认证证据。回执不复制敏感 payload 明文。

- admission 后 receipt_id、namespace 元组、logical operation ID、request digest、final boundary 和 first Attempt ID 不可变。
- 回执记录该身份使用的 replay policy 引用及 admission-relative expiry。这些字段不可变；策略变化不得静默改写既有 admission 的重放期限。
- 重试创建新 Attempt ID 和 append-only observation，不覆盖回执或旧 Attempt 证据。
- 状态变化通过 append-only transition/evidence record 表示。可缓存可变 latest-status 投影，但它不是审计源。
- 终态回执不得从 SUCCEEDED 改写为 FAILED 或反向改写。更正需新建关联记录，明确 issuer/reason，原记录保留。
- Receipt digest/signature 认证精确不可变字段和证据引用。收据签名固定采用 PG1-04：RFC 8785 JCS 与 Ed25519；签发 Authority/Key 状态必须在签发和重放披露时校验。

## 7. 失败与重复语义

| 状态/处置 | 含义 | 规则 |
|---|---|---|
| Unknown | 无法确认权威持久 reservation/终态记录，或 lookup/recovery authority 不可用。是认知状态，不证明没有副作用。 | 仅当能够确认重放期限仍未关闭时，才使用相同元组/key/digest 和全新 Attempt ID 重试；查询/协调权威 ledger。不得声称成功或可安全创建新 Key。 |
| Pending | H durable reservation 已存在，尚无权威 domain 终态。 | 窗口内同 key/同 digest 重试返回 Pending/既有回执；协调 Storage/C 证据；不得执行第二个逻辑操作。 |
| Failed | 权威持久终态失败已记录。 | 窗口内同 Key 返回同一终态失败。终态失败后的新语义尝试是新逻辑操作，使用新 Key 和显式 successor link。 |
| Duplicate | 当前请求在重放期限内匹配既有完整元组/key/digest。是响应处置，不是持久状态。 | 返回既有 receipt/state，不重复副作用。披露受保护结果前重新检查 I 授权和 D Fence。 |
| Conflict | 相同完整元组/key 对应不同 request digest。 | 拒绝为 IdempotencyConflict；不修改旧回执，不创建另一操作。 |
| Expired identity | 完整元组/Key 已达到或超过其重放期限边界。 | 拒绝复用；不得在该身份下创建新事件，也不得仅因请求匹配而披露旧结果。新逻辑操作必须使用新 Key。 |

Timeout、连接丢失、崩溃、ACK 缺失、ledger 不可用、签名不可验证或恢复不完整均为 Unknown/Pending，不是 Failed。Failed 必须有权威终态失败证据。H admission 前的验证/授权拒绝是 non-accepted，不得误报为持久操作失败。如果无法确立重放期限，H MUST NOT 将请求分类为新事件，也不得允许 Key 复用。

Conflict 判定在权威 H ledger 执行，必须先完成规范命名空间构造和完整元组精确相等性确认，且必须发生在修改既有回执或创建新操作之前。判定条件如下：

- 完整规范元组相同且 request digest 相同：在重放期限及当前披露检查通过的前提下，为 Duplicate。
- 完整规范元组相同且 request digest 不同：为 Conflict（`IdempotencyConflict`）。
- authority、tenant/scope、principal、tool 或 operation 任一组成部分不同：属于不同命名空间。MUST NOT 与另一命名空间比较并判为 Duplicate 或 Conflict，也不得披露另一命名空间的回执或操作信息。
- 相同完整元组达到或超过 expiry 边界：属于 Expired identity；无论 digest 是否相同，都必须拒绝复用。

## 8. 重放与崩溃恢复

1. 同一逻辑操作重试复用完整元组、Key、logical operation ID 和 request digest。
2. 每次传输执行使用新 Attempt ID；Attempt 证据按 logical operation + Attempt ID 追加保存。
3. 恢复先解析既有 H receipt，再解析 Storage AID-2026-098 transaction/receipt。stale replica 中缺少记录或 timeout 不证明“未提交”。
4. Storage 报告已提交时，H 仅在当前 replay authorization、Fence 检查通过且确认重放期限尚未过期后返回不可变结果引用。持久终态 abort/failure 仅在适用重放披露边界内返回为终态。Storage 未解决则保持 Pending/Unknown 并 reconciliation，不重复业务副作用。
5. H reservation 后、domain commit 前崩溃，reservation 保持 Pending 并协调。domain commit 后、H terminal projection 前崩溃，恢复读取 Storage commit receipt 并追加 H terminal observation，不得再次执行变更。
6. 新逻辑操作、语义 payload 变化或终态后的显式 successor 使用新 Key 和 logical operation ID。可关联前序操作，但不复用 receipt identity。
7. 在达到或超过重放期限边界时，恢复 MUST NOT 将旧 tuple/key 转换为新的 reservation。必须保留 §4 和 §7 定义的过期身份拒绝语义。

### 8.1 C/G Applied 关联

- H receipt/delivery ACK 仅证明 H 协议/传输事实。
- H 证据按 record ref、sequence、payload digest、final request boundary 精确关联不可变 CSubmitOutcome；若 C 提供 ActualInferenceRequestId，必须等于 H inference request ID。
- C 独自拥有 Outcome 和 SideEffectStatus。H 不得从 transport ACK 推断 Provider 成功或改写 C outcome。
- G 独自拥有持久 Applied。G 消费认证后的 H 证据、C outcome、COC/Storage same-GID 终态证明、I 授权、D Fence lineage 和 G 自身谓词。
- 按 AID-2026-091 AP-02/AP-09，逻辑 Delivery ID 在重试中保持稳定，每次重试使用不同 DeliveryAttempt ID。H Attempt ID 必须明确映射到该身份。重试回执不得覆盖旧 AppliedAttestation。ACK 丢失仍为 Unknown/Pending，绝非 Applied。

## 9. Fence 与重放披露

历史上有效的 receipt 不构成永久披露许可。返回既有结果或受保护回执字段前，H 独立重新检查：

- I 当前授权、PermissionEpoch、issuer/key 状态、principal/delegation、audience 和 scope；
- D 当前 ForgetOperation/Fence/lineage 适用性与当前性；
- 精确完整命名空间元组的权威重放期限边界。

所有检查均 fail-closed：任一 False/denied 则不披露受保护结果；任一 Unknown/unavailable/exception 则不披露并返回不含受保护结果的 Unknown/authorization-pending；重放期限已过期或无法验证时，不披露并拒绝过期身份。只有所有适用检查均当前有效时，H 才可披露获准的 receipt/result 引用。D 拥有 Fence generation/lineage/suppression。I 拥有授权/撤销及全局 Forget policy。H 不清除 Fence，也不把 replay 当成重新物化已遗忘内容的许可。历史回执不可变，即使当前使用/披露资格被撤销。

## 10. 非目标与未决事项

本文不定义 Storage schema、数据库事务、WAL/fsync profile、COC same-GID 协议、VisibilityPointer 或 PublicationReceipt；这些属于 Storage/AID-2026-098。本文不定义 CSubmitOutcome 或 G Applied 语义、D namespace canonicalization/Fence generation、I policy、密码 Key/签名/hash/canonical JSON/entropy profile，也不设固定去重 TTL。不声称生产多副本线性化、持久重放、崩溃恢复或 runtime conformance。

命名空间编码、principal/tool 命名空间维度、admission-relative 重放期限、永久不可复用索引及过期 Key 拒绝规则，是 Owner 裁决 #3324 为本 Issue 确立的规范性架构约束。它们不修改，也不声称这些要求此前已属于 BMCP 1.2.17 线缆/Schema 基线。全文审批、生产实现及跨 Owner 符合性仍待完成；本文不声称其中任何一项已经完成。

未决事项：H/I 接受 Key/receipt profile；AID-2026-098 精确 Storage pin 和保留映射；H Attempt ID ↔ C/G DeliveryAttempt 映射；C/G/H 接受 digest/final-boundary join；D/I replay callback 证据；Owner 接受 H admission 线性化；永久索引 Schema、精确匹配查找、原子压缩、不可驱逐、容量/背压和备份/恢复行为；永久不可复用不变量跨副本与恢复持续成立的证据；接受新的命名空间编码及重放期限约束。

## 11. 审查检查点

PASS/FAIL 必须针对精确文档版本和证据记录。DOCUMENTED_ONLY 可通过文本检查；EVIDENCE_REQUIRED 不能仅凭 prose 或本地形状测试通过。

| ID | PASS 条件 | FAIL 条件 | 证据 |
|---|---|---|---|
| HIR-01 | 唯一查找身份是 §3.1 定义的精确六字段 `HIdempotencyIdentity`；已认证 tenant、authority/principal、tool/scope 与 operation registry 输入必须在查找前由权威映射到六个字段；protocol discriminator 与 key profile 属于编码/校验元数据，不是额外元组字段 | 仅按裸 Key 查找、使用其他五/八字段元组、映射缺失或歧义，或组成部分未经验证 | DOCUMENTED_ONLY |
| HIR-02 | Producer 每个逻辑操作生成一个 Key，并在重试中保留 | timeout/reconnect 轮换 Key | DOCUMENTED_ONLY |
| HIR-03 | Principal 和 tool 是明确的命名空间维度；Session 和 Attempt 不属于命名空间；每次传输执行拥有独立 Attempt | principal/tool 缺失，或 Session/Attempt 将同一逻辑操作拆分 | DOCUMENTED_ONLY |
| HIR-04 | NFC、大小写敏感的组成部分规则以及带版本、tag 和长度分隔的编码防止拼接歧义；tenant 和 authority 隔离得到执行 | 有歧义拼接、静默规范化、跨 scope 别名或跨 authority 查找 | DOCUMENTED_ONLY |
| HIR-05 | 去重从 H durable reservation 开始；重放期限以 admission 为起点；完整墓碑保留整个期限；压缩后由永久、精确匹配、不可驱逐的身份占用索引拒绝所有过期身份，并在恢复后保留 | 仅内存去重、将未定义期限视为有限期限、期限内删除墓碑、索引条目被驱逐/丢失/无法验证，或过期身份被接纳为新事件 | EVIDENCE_REQUIRED |
| HIR-06 | Storage mutation、version/CAS、idempotency receipt、commit sequence 遵循 AID-2026-098 原子边界 | H 自创 Storage 原子性或部分写被视为提交 | EVIDENCE_REQUIRED |
| HIR-07 | H admission LP 是持久唯一 reservation；domain-effect LP 归 Storage | admission 与业务提交混淆 | DOCUMENTED_ONLY |
| HIR-08 | 并发相同身份的竞争只产生一个逻辑操作和持久回执 | 双赢家或无可恢复赢家 | EVIDENCE_REQUIRED |
| HIR-09 | Receipt 绑定完整 namespace、digest、logical operation、first/current Attempt、boundary、issuer、proof refs | 身份/来源缺失或可变 | DOCUMENTED_ONLY |
| HIR-10 | Receipt identity 不可变；转换 append-only | 重试覆盖 receipt/终态 | DOCUMENTED_ONLY |
| HIR-11 | timeout/crash/resolver 不可用/证据不可验证保持 Unknown/Pending | 将不确定性推断为成功或终态失败 | DOCUMENTED_ONLY |
| HIR-12 | Pending duplicate 返回既有 receipt，不执行第二逻辑操作 | Pending duplicate 启动另一副作用 | EVIDENCE_REQUIRED |
| HIR-13 | Failed 需要持久权威终态失败 | 临时/模糊错误成为终态 Failed | DOCUMENTED_ONLY |
| HIR-14 | 同一完整 tuple/key 且 digest 相同是在期限内的 Duplicate；digest 不同是 Conflict；跨命名空间请求绝不互通 | mismatch 返回旧成功、修改旧 receipt 或跨越命名空间边界 | EVIDENCE_REQUIRED |
| HIR-15 | 同逻辑重试复用 Key/logical ID；每次传输重试新 Attempt ID | 复用 Attempt 或普通重试换 Key | DOCUMENTED_ONLY |
| HIR-16 | Storage commit 前后崩溃均可协调且不重复副作用 | 恢复丢失已提交结果或重复 mutation | EVIDENCE_REQUIRED |
| HIR-17 | H Attempt 映射到不同 C/G DeliveryAttempt；G Applied 需自身完整证据 | H ACK/receipt 升级 Applied 或覆盖证据 | EVIDENCE_REQUIRED |
| HIR-18 | 重放披露独立复核 I 授权与 D Fence，并 fail-closed | 历史 receipt/signature 绕过当前 I/D | EVIDENCE_REQUIRED |

## 12. 当前处置

**Owner 裁决 #3324——规范子集。** 第 3.5–3.6 节定义 H 唯一六字段身份、确定性隔离映射、Key 语法/熵下限、PG1-04 收据签名、不可变墓碑及同 Key 不同 digest 冲突语义；这些要求属于规范要求，并取代此前所有竞争元组/签名配置。第 3.2 节的 NFC 与大小写敏感组成部分规则、带标签长度分隔编码，以及第 4 节的 admission-relative 重放期限、永久不可驱逐身份占用索引、墓碑压缩顺序、过期身份拒绝和未定义期限时 fail-closed 行为，也属于本 Issue 的规范要求。剩余 EVIDENCE_REQUIRED 检查点仅涉及生产实现与跨 Owner 符合性；本文不声称生产 signer、I issuer 状态执行、D currentness 执行、Storage 保留/压缩或跨 Owner 接受已完成。这些是 #3324 新增的架构要求，不表示它们此前已属于 BMCP 1.2.17 基线。
