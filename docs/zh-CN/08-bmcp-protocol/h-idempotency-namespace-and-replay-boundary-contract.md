---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "fcdd8b55ee42d0c556e938e6fa8cde63663705f3bd71df2019f9f09742455834"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-09"
      last_verification_note: "已于 2026-12-09 在 Issue #3119 下收敛为 Approved / Non-Canonical / Informative 指针文档；唯一规范权威归属 04-memory-compiler/accepted-receipt-and-idempotency-contract.md。"
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "H BMCP 幂等命名空间、请求去重、持久回执、线性化与重放边界"
    canonical_scope_id: "protocol/h-idempotency-replay-boundary"
    canonical_scope_keywords:
      - bmcp
      - idempotency
      - namespace
      - replay
      - durable-receipt
      - linearization
      - unknown
      - attempt-identity
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
    en: "docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
---

# H 幂等命名空间与重放边界合同

- 合同 ID：H-IDEMPOTENCY-REPLAY-001；版本 0.1.0。
- 状态：Approved / Non-Canonical / Informative（指向 04-memory-compiler SSOT 的指针文档）；非规范性、非线缆/Schema 冻结。
- 工作项：AID-2026-099（PROVISIONAL）。
- H 拥有 BMCP 请求身份、传输 Attempt、协议回执与重放披露。H 不拥有 C Provider Outcome 真值、G Applied、D ForgetFence、I 授权策略或 Storage 物理原子性。

## 1. 阅读规则与术语

本文是候选提案，不是实现证据。下文 MUST/MUST NOT 是拟议合同要求，不代表当前已批准规范。DOCUMENTED_ONLY 检查文本是否定义规则；EVIDENCE_REQUIRED 必须提供精确版本实现、存储、符合性或 Owner 证据，不能仅凭文字通过。

本次修订新增的命名空间与重放要求是**由本文记录的信息性设计说明（唯一规范权威依 `#3119` 归属 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`）**。不得将其表述为此前已经批准的 BMCP 1.2.17 要求，也不得将其视为 1.2.17 Schema 或线缆格式变更的证据。它们必须经过适用的 H/I 及跨 Owner 审查和批准，才能作为已接受的实现合同。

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

### 3.1 拟议查找身份

查找身份是完整元组，不是裸 Key。

本文定义的命名空间为：

**HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_ref, principal_ref, tool_ref, operation_kind, key_profile, idempotency_key)**

各组成部分定义如下：

- `protocol_domain`：固定的 H/BMCP 域标识和合同族。它是协议拥有的常量，不是调用方可自行选择的 tenant 或 tool 值。
- `authority_ref`：拥有并解析此操作命名空间的 authority 的稳定规范身份。它不是展示名称，也不是未经验证的调用方声明。
- `tenant_ref`：由责任 authority 解析的稳定规范 tenant 身份。如果操作属于 scope 而非 tenant，则 authority 必须通过此字段提供其规范 scope 身份。缺失、未解析或存在歧义的 tenant/scope 身份必须拒绝。
- `principal_ref`：发起逻辑操作的已认证 principal 在该 authority 身份域内的稳定规范身份。它不是展示名称、session 标识或调用方自行提供的未验证字符串。
- `tool_ref`：被调用的已注册 BMCP tool 或 operation provider 的稳定规范身份。它不是展示标签、adapter 实例名称或可能在重试期间改变的传输端点。
- `operation_kind`：语义操作的稳定规范标识。即使调用同一个 tool，语义不同的操作也必须使用不同值。
- `key_profile`：约定的 opaque-key 编码/profile 标识及版本。它属于身份的一部分，因此不同 profile 管理的 Key 不得互相别名。
- `idempotency_key`：不透明的调用方生成值，在同一逻辑操作的所有重试中保持不变。

全部八个组成部分均为必填项。任何组成部分缺失、为空、无法解析、格式错误或未经授权，都 MUST 在 H admission 前导致 fail-closed 拒绝。H MUST NOT 使用默认 tenant、principal、tool、operation 或 authority；MUST NOT 从可变 session 推断缺失组成部分；也 MUST NOT 静默退回此前的六维元组。

**Principal 和 tool 是命名空间维度，而不仅仅是描述性请求属性。** Principal 标识其逻辑操作由谁进行去重；tool 标识哪个已注册操作目标拥有该语义调用。因此，同一 tenant/authority/operation 空间内两个 principal 使用相同裸 Key，是不同身份；同一 principal 使用相同裸 Key 调用两个不同 tool，也属于两个不同身份。

这明确改变了早期候选文本中的定义：早期文本将 Agent 和 Session 视为请求绑定/授权属性，并使用 `(protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)` 作为完整查找元组。该旧表述没有将 principal 或 tool 设为独立去重维度。本次修订不对其进行静默重新解释，而是明确在本文适用范围内以本节定义取代此前的候选查找身份。改变的理由是防止共享 tenant/authority/operation 空间中的不同 principal 或 tool 发生碰撞，或接收彼此的回执，同时保留传输/session 变化不应创建新逻辑操作的原则。这是一项需要 H/I 和跨 Owner 审查的新设计约束，不声称它是已经批准的 BMCP 1.2.17 规则。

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
4. Key profile 必须提供适合部署环境的抗碰撞唯一性。熵与编码规则由 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`（#3119）规范性定义。
5. Namespace 组件必须使用 §3.2 定义的规范、无歧义、带版本、长度分隔的元组编码。禁止有歧义的分隔符拼接。
6. 不同 authority、tenant/scope、principal、tool 或 operation kind 下相同裸 Key 是不同身份，并且 MUST NOT 解析到、披露或修改第一个身份的回执或操作。同一完整元组但 request digest 不同则是 Conflict，不是第二个操作。
7. Key 不得仅由可变 Session ID、Agent 展示名、时间戳、payload digest 或 Attempt ID 派生。
8. 重试 MUST 从已认证且权威的请求上下文重新解析所有命名空间维度。如果任一维度与原元组不同，该请求就不是原操作的重试。H MUST NOT 改写原元组以匹配新请求。
9. 无法确立原 principal 或 tool 身份的调用方 MUST fail-closed；不得跨 principal、tool、tenant 或 authority 搜索匹配的裸 Key。

**跨 tenant/scope 和跨 authority 隔离是硬性不变量。** 相同裸 Key、request digest、operation kind、principal 或 tool 均不能建立不同 `tenant_ref` 或 `authority_ref` 之间的身份关系。隔离判定在元组构造时进行，并且在权威 ledger 查找时再次执行；其位置必须早于 Duplicate 分类、回执检索、重放披露或任何操作副作用。`tenant_ref` 或 `authority_ref` 任一不匹配，都意味着不同命名空间，MUST NOT 被视为另一命名空间的 Duplicate、Conflict，也不得被当作检查另一命名空间回执的许可。Scope 别名必须先由责任 authority 解析为相同的规范 tenant/scope 身份；未经证明的别名不具有等价性。

### 3.4 Request digest 绑定

首次接受将完整 namespace 元组绑定到一个不可变 request digest 和精确 final request boundary。Digest 算法、规范序列化、volatile transport 字段处理和 profile 协商由适用 C/H 合同拥有，必须一致 pin；本文不创建竞争的 digest profile。重试必须复现相同语义 digest。语义 payload 变化必须创建新逻辑操作和新 Key。

权威 H ledger MUST 在确认完整元组精确相等之后才比较 request digest。同一完整元组下 digest 不匹配属于 §7 定义的 Conflict。不同元组下 digest 匹配不构成 Duplicate，也 MUST NOT 导致跨命名空间回执披露。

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

本节明确规定的 admission-relative 期限、边界比较、过期 Key 拒绝、永久不可复用索引以及未定义期限时 fail-closed 行为，是本文记录的信息性设计参考（唯一规范权威依 `#3119` 归属 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`）。本节不声称 BMCP 1.2.17 此前已经固定重放时长或编码过期状态。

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
receipt_schema: h-idempotency-receipt/0.1
receipt_id: <stable opaque ID>
protocol_domain: <H/BMCP domain>
namespace:
  authority_ref: <authority>
  tenant_ref: <resolved tenant or canonical scope>
  principal_ref: <authenticated canonical principal>
  tool_ref: <registered canonical tool>
  operation_kind: <operation>
  key_profile: <profile version>
  idempotency_key: <opaque key>
logical_operation_id: <stable logical operation ID>
request_digest: {profile: <pinned profile>, value: <digest>}
final_request_boundary_ref: <immutable boundary ref>
first_attempt_id: <H attempt ID>
observed_attempt_id: <current/retry attempt ID>
receipt_state: <PENDING | SUCCEEDED | FAILED>
disposition: <NEW | DUPLICATE | CONFLICT>
admitted_at: <authoritative UTC timestamp>
replay_horizon_ref: <owning policy and immutable policy version>
replay_expires_at: <authoritative admission-relative expiry instant>
terminal_at: <UTC timestamp or null>
domain_commit_ref: <Storage-owned ref or null>
c_outcome_ref: <C-owned immutable ref or null>
applied_attestation_ref: <evidence ref consumed by G or null>
issuer: {authority_ref: <H authority>, key_ref: <verification key ref>}
integrity: {profile: <pinned profile>, digest: <receipt digest>, proof_ref: <signature or immutable proof>}
~~~

回执还绑定经认证 caller/principal 和 I 授权决策引用，但二者不能替代重放时的当前授权。命名空间中的 `principal_ref` 是规范的发起 principal 身份；回执中的 caller/authentication 证据记录用于确立该身份的已认证证据。回执不复制敏感 payload 明文。

- admission 后 receipt_id、namespace 元组、logical operation ID、request digest、final boundary 和 first Attempt ID 不可变。
- 回执记录该身份使用的 replay policy 引用及 admission-relative expiry。这些字段不可变；策略变化不得静默改写既有 admission 的重放期限。
- 重试创建新 Attempt ID 和 append-only observation，不覆盖回执或旧 Attempt 证据。
- 状态变化通过 append-only transition/evidence record 表示。可缓存可变 latest-status 投影，但它不是审计源。
- 终态回执不得从 SUCCEEDED 改写为 FAILED 或反向改写。更正需新建关联记录，明确 issuer/reason，原记录保留。
- Receipt digest/signature 认证精确不可变字段和证据引用。密码配置（crypto profile）与密钥轮换（`ACTIVE`/`RETIRING`/`REVOKED`）依据 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`（#3119）经由 `#2915` 消费。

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

本次修订定义的命名空间编码、principal/tool 命名空间维度、admission-relative 重放期限、永久不可复用索引及过期 Key 拒绝规则，均是本文提出的新设计约束。它们不修改也不声称已获批准的 BMCP 1.2.17 线缆/Schema 基线。采用这些约束需要适用的 H/I 和跨 Owner 审查及批准。

未决事项：H/I 接受 Key/receipt profile；AID-2026-098 精确 Storage pin 和保留映射；H Attempt ID ↔ C/G DeliveryAttempt 映射；C/G/H 接受 digest/final-boundary join；D/I replay callback 证据；Owner 接受 H admission 线性化；永久索引 Schema、精确匹配查找、原子压缩、不可驱逐、容量/背压和备份/恢复行为；永久不可复用不变量跨副本与恢复持续成立的证据；接受新的命名空间编码及重放期限约束。

## 11. 审查检查点

PASS/FAIL 必须针对精确文档版本和证据记录。DOCUMENTED_ONLY 可通过文本检查；EVIDENCE_REQUIRED 不能仅凭 prose 或本地形状测试通过。

| ID | PASS 条件 | FAIL 条件 | 证据 |
|---|---|---|---|
| HIR-01 | 完整元组包含 protocol domain、authority、tenant/scope、principal、tool、operation kind、key profile 和 opaque key；所有必填组成部分均存在且具有权威来源 | 仅裸 Key、维度缺失、身份有歧义或组成部分未经验证 | DOCUMENTED_ONLY |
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

**仅为已文档化候选。** 本提案分离 H 幂等、C outcome、G Applied、D Fence、I 授权和 Storage 原子性边界；不证明跨 Owner 接受、不证明 AID-2026-098 已可用/pin，也不证明实现符合。所有 EVIDENCE_REQUIRED 检查点保持 OPEN。永久不可复用索引及其保留、查找、压缩、容量和恢复行为同样属于 EVIDENCE_REQUIRED，仍保持 OPEN。本文件不修改 runtime、validator、schema、workflow、部署或 Issue 状态。

本次修订提出的命名空间组成与规范编码、principal/tool 身份维度、admission-relative 重放期限、永久不可复用索引、过期身份拒绝及未定义期限时 fail-closed 行为，均仅为本文记录的信息性设计参考；唯一规范权威依 `#3119` 归属 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`，本文不定义独立规范性规则。不得将其表述为此前已经批准的 BMCP 1.2.17 事实或已批准的线缆/Schema 变更。

<!-- BEGIN #3119 INFORMATIVE SYNC -->
## #3119 信息性同步：B/E/H/I 幂等命名空间与回执验证指针

> **信息性声明（对齐 `#3080`）：** 本文档严格为 **Informative**（`normative_status: Informative`，`canonical_status: Non-Canonical`）。本文不就幂等键、熵阈值、密钥轮换或错误码定义独立的规范性规则，也不修改 `#3122`（`bmcp://` URI 语法与 MCP Streamable HTTP 传输）。

- **唯一规范性 SSOT：** 全部规范性要求——包括 4 步入账前执行顺序（`1. 认证与 #2915 签名校验 -> 2. 键编码与熵预检 -> 3. Tenant/ScopeContext 命名空间绑定 -> 4. 幂等账本读/写`）、`16..128` 字节 / `>= 128 bits` `[A-Za-z0-9._-]` 键规则、`payload_hash` 覆盖范围、`IDEMPOTENCY_CONFLICT` / `IDEMPOTENCY_WINDOW_EXPIRED` / `FORGOTTEN_TOMBSTONE`，以及三级错误脱敏顺序（`AUTH_FAILED -> NOT_FOUND_OR_DENIED -> 业务错误码`）——均由 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 独占治理。
- **密码配置指针（闭合 `08:178`）：** `crypto_profile_id`、`kid` 与 `ACTIVE`/`RETIRING`/`REVOKED` 密钥轮换语义依据 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 的引用，独占通过 `#2915` 消费。
- **熵与编码指针（闭合 `08:115`）：** 全部熵阈值与线缆编码约束均由 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 治理（严禁静默截断或规范化改写）。
<!-- END #3119 INFORMATIVE SYNC -->
