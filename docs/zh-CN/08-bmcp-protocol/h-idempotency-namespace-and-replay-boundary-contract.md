---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate only; implementation, production durability, multi-replica linearizability and cross-owner acceptance are not claimed."
    usage_status: Active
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
- Source: [`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`](../../../08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md)
- Source revision: 0246c2f4fbfca7a7322c09a063f0124a33aa9197


- 合同 ID：H-IDEMPOTENCY-REPLAY-001；版本 0.1.0。
- 状态：**仅作 Informative 参考**；现行规范性 SSOT 仍为 [`04-memory-compiler/accepted-receipt-and-idempotency-contract.md`]；所链接的 Layer-04 幂等命名空间与回执验证闭环契约仅是 Draft / Candidate companion，除非获得 Owner E 正式批准、Owner B/H/I 会签并完成整合与批准确认，否则不生效；详见 [Draft / Candidate 闭环 companion](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md)。
- 工作项：AID-2026-099（PROVISIONAL）。
- H 拥有 BMCP 请求身份、传输 Attempt、协议回执与重放披露。H 不拥有 C Provider Outcome 真值、G Applied、D ForgetFence、I 授权策略或 Storage 物理原子性。

## 1. 阅读规则与术语

本文是协议侧的 Informative 参考文档，而非规范性来源或实现证据。上述链接的 Layer-04 契约是 Draft / Candidate companion，仅提出命名空间、键、摘要、校验顺序、错误、保留期与回执验证条款；在 Owner E 正式批准、Owner B/H/I 会签并完成整合与批准确认之前，这些提案不是已生效的规范性要求，现行规范性 SSOT 仍为 `accepted-receipt-and-idempotency-contract.md`。DOCUMENTED_ONLY 检查点检验本参考是否指向对应规则；EVIDENCE_REQUIRED 检查点仍必须提供精确版本实现、存储、符合性或 Owner 证据，不能仅凭文字通过。

现行规范性命名空间与重放要求仍由既有 `accepted-receipt-and-idempotency-contract.md` SSOT 管辖；上述链接的 Layer-04 文档仅是 Draft / Candidate 提案，在满足前述正式批准、会签、整合与批准确认条件之前不生效。本 Informative 镜像不创建、不批准也不修订 BMCP 1.2.17 线缆/Schema 要求，且不构成实现证据。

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

下列六字段身份是 companion `04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md` 中提出的 Draft / Candidate 身份（Draft / Candidate；`approver: null`），并非已经生效的 Layer-04 规范性 SSOT。在 Owner E 与 Owner B/H/I 正式会签、整合进 accepted-receipt 合同并完成批准确认之前，现有权威规范性 SSOT 仍为 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`：

`HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)`

本 08 文档仅为 Informative，不增加身份维度。特别是，`Principal`、`ProducerIdentity` 与已认证的类型化 `tool_ref` 作为子字段绑定在 `authority_ref` 内，不是第七/第八个独立元组字段。传输 `Session` 与 `Attempt ID` 永远不是命名空间字段。

### 3.1 六字段查找身份与 Layer-04 映射

| 元组字段 | Layer-04 源字段映射 | Informative 解释 |
|---|---|---|
| `protocol_domain` | 已认证 BMCP 协议区分符 | 固定协议域；不是调用方自由文本。 |
| `authority_ref` | `authenticated_issuer` + `Principal` + `ProducerIdentity` + 类型化 `tool_ref` + `security_domain` | 严格使用 `canonical_tuple(authenticated_issuer, Principal, ProducerIdentity, tool_ref, security_domain)`；所有带 Tag 的子组件均保留在这一个元组字段内。 |
| `tenant_or_scope_ref` | 可信 tenant 绑定 + 已验证 `ScopeContext` | 来自已认证授权上下文的 tenant 与规范作用域集合；绝非模型抽取散文。 |
| `operation_kind` | `operation_family` | 稳定的操作族标识。 |
| `key_profile` | 已注册 Key Profile 标识/版本 | 选择 Layer-04 冻结的 Key 编码和生成配置。 |
| `idempotency_key` | 精确 `caller_key` 字节 | 原样不透明字节；重试期间保持不变。 |

任何裸 Key、payload digest、session ID、attempt ID、principal 展示名称、tool 展示名称或 tenant 展示字符串都不是完整身份。相同裸 Key 若处于不同完整元组下，即属于不同逻辑命名空间，MUST NOT 披露或修改另一元组的回执。

`tool_ref` 是封装在 `authority_ref` 内、由已认证注册表签发的类型化 ToolRef；它 MUST 已经是规范 NFC UTF-8、长度为 1–256 字节、区分大小写、非空、不含控制字符及首尾空白，并符合带版本的 ToolRef 注册表语法且可解析。空值、格式错误、非 NFC、未知、未注册、有歧义或未经认证的引用均须拒绝；不得 trim、大小写折叠、使用别名或替换为展示名称。签名封套绑定精确 `tool_ref` 字节，并在访问 Ledger 前检查当前注册表/Principal 绑定。这是 HIR-01 与 HIR-03 要求的显式 Tool Identity，不是外层元组的第七字段。

**Informative 的 H 到 Event Store 投影（不新增身份字段）：** Phase-1 Event Store 哈希输入已有六个字符串位置，并无专用于 `protocol_domain`、`tool_ref` 或 `key_profile` 的独立槽位。为使其 `(producer_actor_ref, idempotency_key)` 键完整保留 H 六元组命名空间，同时不改变该六元素契约，已认证网关将规范 `protocol_domain`、精确规范 `ToolRef`、稳定操作族标识与获批 `key_profile` 映射为 `event_store_operation_family = "h2e-op:v2:" + BASE64URL_NOPAD(UTF8(canonical_protocol_domain)) + ":" + BASE64URL_NOPAD(UTF8(canonical_tool_ref)) + ":" + BASE64URL_NOPAD(UTF8(canonical_operation_family)) + ":" + BASE64URL_NOPAD(UTF8(canonical_key_profile))`。无填充 Base64url 对字节具有单射性；固定版本标签与 `:` 分隔符使四段复合值无歧义。该值占用 Phase-1 `[issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, operation_family]` 中现有的 `operation_family` 位置；网关 MUST 将完全相同的值绑定进提交证明。因此，在其他 Principal/Producer/Scope/Key 相同的情况下，`protocol_domain`、已认证 `tool_ref`、`operation_family` 或 `key_profile` 任一不同的请求均不可能具有相同的 Actor 哈希前像；在哈希抗碰撞假设下，其 32 字节 SHA-256 输出也应不同。这仅是投影规则：不增加 H 外层元组字段，不改变 Event Store Schema/键形状，也不使本文 Informative 文档成为第二份规范性 SSOT。

### 3.2 规范元组编码

命名空间相等性按上述精确元组顺序，对六个类型化规范值进行计算。每个字段具有固定 Tag、无符号长度前缀及其精确规范字节；`authority_ref` 作为一个元组分量编码，其内部类型化字段也采用无歧义编码。编码必须有版本且确定性。禁止分隔符拼接、省略/重排字段、比较展示名称或以 session/attempt 替代字段。`authority_ref` MUST 按顺序编码类型化组件 (authenticated_issuer, Principal, ProducerIdentity, tool_ref, security_domain)，每个组件使用不同的固定 Tag 和无符号长度前缀；精确规范 `tool_ref` 字节参与命名空间相等性判定。

精确验证规则、Key 字节约束与失败行为仍由当前生效的 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 管辖；链接的闭环 companion 仍为 Draft / Candidate。本 Informative 文档不创建另一套 Unicode 规范化规则、Key Profile 或命名空间编码。

### 3.3 重试与碰撞隔离

1. 发起 Producer/Client 在首次发送前创建一个 caller key，并在重试/重连期间保留完全相同的字节。
2. H MUST NOT 因超时、ACK 丢失、重连、Session 轮换或新传输 Attempt 而生成新 Key。
3. 每次传输执行都分配新的 H Attempt ID；Attempt ID 是单次尝试证据，绝不是六字段身份的一部分。
4. 重试 MUST 从已认证且权威的请求上下文重建全部六个字段。任何元组字段不同，都不再是原逻辑操作的重试。
5. 完整元组相同且语义 digest 相同，解析为原始回执；完整元组相同但 digest 不同则为 Conflict。不同 authority 或 tenant/scope 绑定下的相同裸 Key 属于不同命名空间，不能形成跨命名空间 Duplicate 或 Conflict。
6. caller key MUST 满足现有权威规范性 SSOT `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 定义的字节字符集、长度和 CSPRNG 熵要求；闭环 companion 的任何新增配置在 Owner E 与 Owner B/H/I 正式会签、整合和批准确认之前仍为 Draft / Candidate。本 08 参考不定义第二套 Key Profile。
7. 相同已认证 `Principal`、相同精确 `idempotency_key`、不同已注册 `tool_ref` 必须属于独立命名空间；双方 MUST NOT 冲突、重放、披露或修改对方回执。

### 3.4 Request digest 绑定

首次接受请求时，将完整六字段元组绑定到一个不可变语义请求 digest 和精确 final request boundary。当前生效的语义摘要要求仍由现有权威规范性 SSOT `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 管辖；链接的 Draft / Candidate companion 仅提议额外的 digest 覆盖、规范字节绑定、排除的 attempt 局部字段及错误行为，须待 Owner E 与 Owner B/H/I 正式会签、整合和批准确认后才可能生效。重试必须复现相同语义 digest；语义 payload 变化必须使用新的逻辑操作和 caller key。本 Informative 文档不定义竞争的 digest profile。

## 4. 去重窗口与持久化

本节仅以 Informative 方式概述尚未批准的候选概念（重放期限、边界比较、过期 Key 拒绝、永久不可复用索引、有序压缩、未定义期限时的 Fail-Closed 处理以及拟议容量与持续运行策略）。链接的 Layer-04 Draft / Candidate 闭环契约在 §4 概述了 Stage-4 已清理 Key 墓碑与保留下界优先级（其余重放期限、永久不可复用索引、压缩与容量条款仍属待 Layer-04 正式整合的未批准提案）；在 Owner E 正式批准、Owner B/H/I 会签并完成整合与批准确认之前，上述候选条款均不是已生效的规范性定义。在此之前，当前生效的 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 仍为唯一规范性 SSOT（且将具体保留期限保持为 OPEN）。详见 [Layer-04 幂等命名空间与回执验证闭环契约](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md) §4。本节不创设、修改或拥有任何规范性约束，也不声称 BMCP 1.2.17 或当前生效的 Layer-04 SSOT 已经批准固定重放时长、过期状态或永久索引策略。

未批准候选条款的 Informative 摘要（尚未被当前生效的 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 批准）：

- 重放期限采用准入相对时间（基于权威 ledger 时间基准的 `admitted_at + replay_horizon`），绑定完整规范 `HIdempotencyIdentity` 与不可变 payload digest，且在期限未定义或不可用时 Fail-Closed。
- 完整回执与重放保护墓碑至少保留至已发布期限结束，并由持久、不可驱逐的永久不可复用索引、有序压缩及容量耗尽 Fail-Closed 行为提供支撑；过期身份一律拒绝，不得作为新操作准入。
- H 协议回执/重放元数据保存在 H 所有的持久 ledger，而业务变更、immutable domain version、CAS、idempotency record 和 canonical commit sequence 由 Storage 依 AID-2026-098 拥有。H admission receipt 不证明 Storage 业务提交，Storage prepared receipt 本身也不是 G Applied；若 H 与 Storage ledger 无法按适用 Storage/COC 合同原子更新，操作保持 Pending/Unknown，直到 reconciliation 证明终态。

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
  authority_ref: {authenticated_issuer: <issuer>, principal: <Principal>, producer_identity: <ProducerIdentity>, tool_ref: <ToolRef>, security_domain: <security domain>}
  tenant_or_scope_ref: <validated tenant and canonical ScopeContext>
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

回执还在单一 `authority_ref` 元组分量内绑定已认证 issuer、Principal、ProducerIdentity、tool_ref、security_domain 及 I 授权决策证据，但历史证据不能替代重放时的当前授权。回执不复制敏感 payload 明文。

- admission 后 receipt_id、namespace 元组、logical operation ID、request digest、final boundary 和 first Attempt ID 不可变。
- 回执记录该身份使用的 replay policy 引用及 admission-relative expiry。这些字段不可变；策略变化不得静默改写既有 admission 的重放期限。
- 重试创建新 Attempt ID 和 append-only observation，不覆盖回执或旧 Attempt 证据。
- 状态变化通过 append-only transition/evidence record 表示。可缓存可变 latest-status 投影，但它不是审计源。
- 终态回执不得从 SUCCEEDED 改写为 FAILED 或反向改写。更正需新建关联记录，明确 issuer/reason，原记录保留。
- Receipt digest/signature 认证精确不可变字段和证据引用。验证 MUST 通过 Layer-09 Issue `#2915` 的解析器契约消费 `crypto_profile_id`，包括必需的 `kid` 绑定、规范字节序列化及生命周期状态解析。Layer-04 仅定义有序的消费者侧门禁：Profile/密钥未定义、未注册、不可解析、不可用、状态未知或已撤销时 MUST Fail-Closed 拒绝；Layer-04 不定义也不拥有密码策略。`crypto_profile_id` 的上游规范注册与定义仍是等待 Issue `#2915` 闭环的外部前置条件。本 08 文档始终仅为 Informative。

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

本文仅为 Informative 参考，不定义 物理存储布局、持久化事务机制或耐久度 Profile、COC same-GID 协议、VisibilityPointer 或 PublicationReceipt；这些仍归 Storage 所有。本文不定义 CSubmitOutcome 或 G Applied 语义、D Forget Fence 生成、I 授权/保留策略，也不定义 Layer-09 密码算法/信任根。现有 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 仍是当前生效的命名空间、Key、digest、验证顺序、重放错误和保留要求的权威规范性 SSOT。链接的 `04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md` 仅是 Draft / Candidate 提案，并非 Layer-04 规范性 SSOT；在 Owner E 与 Owner B/H/I 正式会签、整合进 accepted-receipt 合同并完成批准确认之前，不具有生效的规范效力。本文不声称生产级多副本线性化、持久重放、崩溃恢复或 Runtime 符合性。

## 11. 审查检查点

PASS/FAIL 必须针对精确文档版本和证据记录。DOCUMENTED_ONLY 可通过文本检查；EVIDENCE_REQUIRED 不能仅凭 prose 或本地形状测试通过。

| ID | PASS 条件 | FAIL 条件 | 证据 |
|---|---|---|---|
| HIR-01 | 完整元组包含 protocol domain、authority、tenant/scope、Principal、已认证类型化 `tool_ref`、operation kind、key profile 和 opaque key；全部存在、具有权威来源且已绑定 | 仅裸 Key、`tool_ref` 缺失/未验证、维度缺失、身份有歧义或组成部分未经验证 | DOCUMENTED_ONLY |
| HIR-02 | Producer 每个逻辑操作生成一个 Key，并在重试中保留 | timeout/reconnect 轮换 Key | DOCUMENTED_ONLY |
| HIR-03 | Principal 与类型化 `tool_ref` 是六字段身份中的显式命名空间维度（`tool_ref` 位于 `authority_ref` 内）；Session 和 Attempt 不属于命名空间；每次传输执行拥有独立 Attempt | Principal/tool 缺失、`tool_ref` 未认证或被别名替代，或 Session/Attempt 将同一逻辑操作拆分 | DOCUMENTED_ONLY |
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

### Layer-04 优先级参考说明

**仅作 Informative 指向：** `H-IDEMPOTENCY-SSOT-001` 是 Draft / Candidate 闭环提案，不取代或覆盖现行规范性 SSOT `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`。除非并直到 Owner E 正式批准、Owner B/H/I 会签，并完成整合与批准确认，否则它不具有已生效的优先权；过渡期间仍以既有 SSOT 为准。该提案见 [Layer-04 幂等命名空间与回执验证闭环契约](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md) §1；该处仅描述尚未生效的候选条款。本 Layer-08 文档严格保持 Informative，自身不宣称或承载任何规范性取代权威，并遵循现行规范性 `accepted-receipt-and-idempotency-contract.md`；`H-IDEMPOTENCY-SSOT-001` 在正式批准并完成批准确认前仍仅为 Draft / Candidate 提案。

**仅作 Informative 参考。** 六字段命名空间、Layer-04 字段映射、Key 编码/熵配置、规范摘要覆盖、串行验证顺序、错误映射、保留下界、永久不可重用标记及 Forget tombstone 优先级等设计层要求，目前仅由 §13 链接的 Layer-04 Draft / Candidate companion 提出；在 Owner E 正式批准、Owner B/H/I 会签并完成整合与批准确认之前，不构成已生效的规范性定义。本文此前三个 OPEN 设计问题由该提案作出回应，但仍须正式批准与批准确认；这不代表实现符合性已经得到证明。

实现证据仍为 EVIDENCE_REQUIRED：跨 Owner 接受、精确 AID-2026-098 Storage pin、原子预留、持久且不可驱逐的身份索引、压缩、容量/背压、复制、备份/恢复及崩溃恢复。本文不修改 Runtime、validator、Schema、workflow、部署或 Issue 状态。

## 13. Layer-04 Draft 闭环提案参考（Informative）

本文件仅作协议侧 Informative 导航。链接的 Layer-04 Draft / Candidate companion 提出六字段 `HIdempotencyIdentity`、Layer-04 字段映射、四阶段串行验证、阶段 1–3 零 Ledger 写入、六个错误码、payload digest 覆盖、保留下界及 Forget tombstone 行为的拟议定义；在 Owner E 正式批准、Owner B/H/I 会签并完成整合与批准确认之前，这些提案不是已生效的规范性定义，过渡期间仍以既有 `accepted-receipt-and-idempotency-contract.md` 为规范性 SSOT。详见 [Draft / Candidate 闭环 companion](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md)。Layer-09 密码学配置仍由 [Issue #2915](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/2915) 管辖。本文不建立第二套命名空间、Key Profile、Digest Profile 或密码学权威。
