---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative source; owner ratification and implementation conformance are separate evidence gates."
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_scope: "Idempotency Namespace and Receipt Verification Closure Contract"
    canonical_scope_id: "memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract"
    canonical_scope_keywords:
      - "idempotency-namespace-and-receipt-verification-closure-contract"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md"
    en: "docs/en/04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md"
    zh-CN: null
---
# 幂等命名空间与回执验证闭环契约
- Source: [`04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md`](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md)
- Source revision: da6dff0e0e63cf6508dc8f1135444da677eb792a


- 契约 ID：H-IDEMPOTENCY-SSOT-001；版本：1.0.0。
- 权威：B/E/H/I 幂等身份、Key Profile、回执验证、Ledger 准入、重放、保留与 Forget 后行为的唯一 Layer-04 Normative SSOT。
- 边界：H 负责协议幂等身份与重放处置；E 负责编译/Accepted Receipt 证据；B 负责类型化作用域语义；I 负责身份、授权、保留和全局 Forget 策略；Storage 负责持久原子性。
- 密码学边界：Layer-04 仅作为消费者，要求通过 `crypto_profile_id` 解析接口取得 key ID/版本、algorithm ID/版本、`kid` 绑定及密钥生命周期状态；未定义、不可解析、不可用或已撤销的 Profile/密钥必须 Fail-Closed 拒绝。Layer-04 不复制、不拥有 Layer-09 密码策略；上游 `crypto_profile_id` 的规范注册与定义是依赖 Layer-09 Issue `#2915` 闭环的外部前置条件。

## 1. 权威与优先级

### 规范性取代与优先级条款（Normative Supersession & Precedence Clause）

`H-IDEMPOTENCY-SSOT-001` 正式取代并关闭 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md:196,292,301` 中待定/OPEN 的幂等条款。它是 Layer-04 关于幂等命名空间身份、caller-key 作用域、类型化身份序列化、Key Profile、payload digest 绑定、回执验证、重放、保留及 Forget 后 tombstone 行为的唯一现行 Normative SSOT。由于旧文件被在途 provenance PR #3047 和 #3246 占用，且本工作严格遵守零重叠原则，因此未原地修改旧文件；其独立的入口/编译回执生命周期保持不变。任何与上述历史待定/OPEN 文本冲突之处，均由 `H-IDEMPOTENCY-SSOT-001` 绝对优先裁决。本优先级不代表 Storage 持久性或 Runtime 符合性已获证明；相应独立证据门禁仍然有效。

### 1.1 Layer-09 `crypto_profile_id` 消费者依赖边界

Layer-04 仅作为消费者声明必需的解析接口契约：解析已注册 `crypto_profile_id`，并取得 key ID/版本、algorithm ID/版本、`kid` 与所选 Profile/密钥集合的绑定，以及密钥生命周期状态。若 `crypto_profile_id` 尚未定义、未注册、不可解析或解析服务不可用，必须 Fail-Closed 拒绝（`CRYPTO_PROFILE_UNAVAILABLE`）；若 `kid` 缺失/不匹配、生命周期状态未知或密钥已撤销/不可用，必须 Fail-Closed 拒绝（`SIGNATURE_INVALID`），且阶段 1 不得打开 Ledger 进行写入。

Layer-04 不复制、不拥有、不选择也不修订 Layer-09 密码策略、算法、信任根、密钥管理、轮换或 `RETIRING` 接受窗口。所有策略语义及其权威状态均由 Layer-09 定义。上游 `crypto_profile_id` 的规范注册、标识符定义及解析数据契约尚未由 Layer-09 正式落地；其完成是依赖 Layer-09 Issue `#2915` 闭环的外部前置条件。在该前置条件正式闭环前，消费者不得推断、内置或回退到本地 Profile 定义，必须按上述规则拒绝无法解析的输入。

本文是 B/E/H/I 幂等命名空间和回执验证边界的唯一规范性来源。既有 Accepted Receipt 契约继续负责其独立的入口/编译回执生命周期；但任何与命名空间、caller key、回执验证或重放规则重叠的内容均从属于本文。08 H 文档仅为 Informative，MUST 链接本文，不得建立第二套权威。Layer-09 密码算法与信任根仍完全归属于 [Issue #2915](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/2915)。

## 2. 唯一六字段身份

完整查找身份严格为：

`HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)`

任何原始 key、payload hash、session ID、attempt ID、调用方展示名称或租户展示字符串都不是完整身份。每个元组字段都必须是必需、类型化、规范化的，并在访问 Ledger 前完成绑定。

| 元组字段 | Layer-04 源字段映射 | 绑定规则 |
|---|---|---|
| `protocol_domain` | 已认证 BMCP 协议区分符/端点契约族 | 固定的已注册域值；绝非调用方自由文本。 |
| `authority_ref` | `authenticated_issuer` + 已认证 `Principal` + `ProducerIdentity` + 类型化 `tool_ref` + `security_domain` | 严格使用 `canonical_tuple(authenticated_issuer, Principal, ProducerIdentity, tool_ref, security_domain)`；每个带 Tag 的组件均保留在有版本、长度分隔的编码中。 |
| `tenant_or_scope_ref` | 已认证 tenant 绑定 + 已验证 `ScopeContext` | 租户与规范类型化作用域集合必须来自可信授权上下文，不能来自抽取文本。 |
| `operation_kind` | `operation_family` | 稳定的操作族枚举；语义不同的操作不得共享命名空间。 |
| `key_profile` | 已批准 Key Profile 标识/版本 | 绑定允许的字节编码、熵生成配置和生命周期策略。 |
| `idempotency_key` | 原样 `caller_key` 字节 | 保留精确字节；不得 trim、大小写折叠、截断、Unicode 规范化或重新编码。 |

该元组是查找、唯一性、回执绑定、冲突检测与重放使用的唯一命名空间身份。此映射在契约边界上是一一对应：上述每个 Layer-04 输入恰好映射到一个元组分量，或映射到 `authority_ref` 中一个显式类型化子分量；不得有未绑定身份输入影响 Ledger 键。

`authority_ref` MUST 严格等于 `canonical_tuple(authenticated_issuer, Principal, ProducerIdentity, tool_ref, security_domain)`。`tool_ref` 是经过认证、由注册表签发的类型化 `ToolRef`，不是展示名称或调用方自报声明。其规范表示 MUST 已经是 NFC UTF-8、长度为 1–256 字节、区分大小写、非空、不含控制字符及首尾空白，并符合带版本的已注册 `ToolRef` 标识语法。精确规范字节 MUST 能解析到有效注册工具，并绑定已认证 issuer 与 `Principal`。空值、格式错误、非 NFC、未知、未注册、有歧义或未经认证的 `tool_ref` MUST 被拒绝；实现 MUST NOT 静默 trim、规范化、大小写折叠、使用别名或替换为展示名称。签名规范封套 MUST 覆盖 `tool_ref`；阶段 3 MUST 验证其注册表与 Principal 绑定。阶段 1 或阶段 3 的任何失败均发生在访问 Ledger 之前，因此保证零 Ledger 状态写入。这明确满足 Layer-08 检查点 HIR-01 与 HIR-03：tool identity 在 `authority_ref` 内具有权威性且显式存在，同时外层六字段元组保持不变。

## 3. Key 编码与熵配置

1. 调用方 key 长度 MUST 为 22 至 128 字节（含边界；在 65 字符的 `[A-Za-z0-9._-]` 字符集下，承载至少 128 bits 生成熵的数学最小长度为 $\lceil 128 / \log_2(65) \rceil = 22$ 字节；21 字节及以下 MUST 拒绝，22 至 128 字节（含边界）方具备准入资格）。
2. 每个字节 MUST 为 `[A-Za-z0-9._-]` 中的 ASCII 字符；不接受空白、Unicode、控制字符或其他编码。
3. Key 生成 MUST 使用密码学安全随机数生成器（CSPRNG），且生成熵至少为 128 bits。长度本身不是熵的证据。
4. 已注册 `key_profile` MUST 标识生成器/安全配置及其版本。验证方无法仅凭任意调用方字符串的外观推断熵；若生成配置或其来源不可信，必须拒绝，不能把长度当作证明。
5. 长度、字符集、编码或不可信生成配置不合格时返回 `IDEMPOTENCY_KEY_INVALID`。
6. 非法 key MUST 按收到的原始字节拒绝。禁止静默截断、填充、归一化、去空白、大小写转换或替换字符。

## 4. 强制串行验证顺序

以下四阶段 MUST 严格按此顺序串行执行。不得投机绕过或重排。阶段 1–3 必须在任何幂等 Ledger 读取或写入前完成。阶段 1–3 的任何失败都保证 **Ledger 状态写入为零**。

### 阶段 1 — Auth 与签名验证

- 从 Layer-09 `#2915` 解析已注册 `crypto_profile_id`。未知或不可用的 Profile 返回 `CRYPTO_PROFILE_UNAVAILABLE`。
- 对完整已认证 Envelope 及所有身份字段的规范字节序列化结果验签。规范化必须有版本并采用长度分隔；禁止含糊的 JSON/文本重新序列化。
- `kid` MUST 存在，并绑定到所选 `crypto_profile_id` 的密钥集合。来自其他 Profile 的密钥、缺失 `kid`、`kid` 不匹配或未注册密钥均不接受。
- 强制密钥生命周期：`ACTIVE` 在有效期内接受；`RETIRING` 仅在 `#2915` 授权的精确重叠/新鲜度窗口内接受；`REVOKED` 一律拒绝。生命周期未知、撤销状态过期、信任数据不可用、签名无效或证据时间戳过期/超前，均以 `SIGNATURE_INVALID` 失败闭锁（Profile 查找失败仍返回 `CRYPTO_PROFILE_UNAVAILABLE`）。
- 有效签名只证明 Envelope 来源真实性；它本身不授予当前操作或作用域授权。

### 阶段 2 — Key 编码与熵预检

依据 §3 对精确 caller-key 字节和可信 Key Profile 生成策略进行验证。失败返回 `IDEMPOTENCY_KEY_INVALID`。此阶段通过前禁止读取或写入 Ledger。

### 阶段 3 — Tenant 与 ScopeContext 命名空间绑定

将已认证 issuer、Principal、ProducerIdentity、类型化 `tool_ref`、security_domain、tenant、operation_family 和已验证 `ScopeContext` 绑定到六字段元组。规范作用域引用 MUST 类型化、已验证、去重并确定性排序。tenant/scope 缺失或含糊、`ScopeContext` 不可信、身份/权威不匹配时，必须使用已注册作用域/授权拒绝码（`SCOPE_INVALID` 或 `SCOPE_DENIED`）失败闭锁。不得从模型抽取内容、请求散文或调用方展示标签推断作用域。此阶段通过前禁止读取或写入 Ledger。

### 阶段 4 — 幂等 Ledger 读写

只有阶段 1–3 全部通过后，才能访问权威 Ledger。完整六字段元组是唯一键，payload digest 对该键不可变。首次预留/回执是一个原子线性化点。并发的相同完整元组请求 MUST 归并到唯一原始回执，不得重复产生副作用。

| Ledger 观察 | 结果 | 状态变更 |
|---|---|---|
| 无记录、无 tombstone，且处于允许窗口 | 原子预留元组 + digest 并签发首个回执 | 一次原子 insert/receipt commit。 |
| 已有元组 + digest 相同 | 返回原始回执和当前策略允许披露的状态 | 只读；不创建新回执或副作用。 |
| 已有元组 + digest 不同 | `IDEMPOTENCY_CONFLICT` | 只读；原记录不变。 |
| 已有记录超出保留下界 | `IDEMPOTENCY_WINDOW_EXPIRED` | 只读；不得静默重新追加为新操作。 |
| Forget tombstone 匹配该身份 | `FORGOTTEN_TOMBSTONE` | 只读；不得重建载荷或回执内容。 |

## 5. Payload Digest 覆盖范围

不可变 payload digest MUST 覆盖所有会改变语义操作或其授权边界的字段：

- 协议域与操作类型；
- 规范权威和 tenant/scope 命名空间引用；
- 规范目标/资源标识与操作方法；
- 规范语义请求体，包括所有影响效果的字段；
- 会改变解释方式的 Schema/API 版本与 Content-Type；
- 语义前置条件，例如 expected revision、条件版本或 compare-and-set 值；
- 会改变请求效果的策略相关选项；
- 已注册规范化/digest 配置标识及版本。

Digest MUST 排除不改变逻辑操作的纯传输或 attempt 局部字段：Attempt ID、重试次数、连接/session ID、trace/span ID、到达时间戳、网络地址、Header 顺序和传输 framing。排除字段不得用于区分新逻辑操作。规范字节表示与 digest 配置 MUST 固定版本；语义载荷变更必须使用新的 caller key。

## 6. 回执、重放、保留与 Forget

回执绑定精确六字段身份、不可变 payload digest、回执 ID、首次 attempt 引用、准入结果以及用于验证的权威/Profile 证据。回执身份和原始 digest 不可变。重试可以追加新的 attempt 观察，但 MUST NOT 替换原回执或改写终态结果。

保留下界 MUST 覆盖最大声明的 retry、lease/recovery、operator replay 和 receipt audit 窗口。有效下界是这些策略窗口的最大值；必须由所属保留策略显式发布，H 或 E 不得猜测。完整回执和载荷材料 MUST 至少保留至已发布窗口结束。独立的紧凑、仅含身份的不可重用索引/tombstone MUST 在载荷过期后继续持久存在且不可驱逐，以确保过期元组不能作为新操作准入。它 MUST 跨重启、副本替换、备份/恢复、Ledger 迁移和策略变更存活；MUST NOT 作为存储优化被驱逐、过期、重置、按分区裁剪或删除。容量不足、损坏、复制延迟或索引不可用时 MUST 失败闭锁；绝不可将未索引身份视为新身份。下界过期后，重放返回 `IDEMPOTENCY_WINDOW_EXPIRED`，MUST NOT 静默创建新操作。该规则与 [Issue #3120](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3120) 冻结的保留下界和重放结果对齐。

披露任何既有回执、状态、结果引用或受保护元数据之前，重放 MUST 重新评估当前授权、当前 issuer/key 状态、当前 tenant/scope 权限及适用的当前 Forget Fence。历史有效签名或回执不构成永久授权。当前授权或 Fence 状态被拒绝、过期、未知或不可用时，MUST NOT 披露受保护回执内容。

Forget 后，仅保留阻止复活和未授权 key 重用所需的最小非重构 tombstone。匹配的重放返回 `FORGOTTEN_TOMBSTONE`，不返回载荷字节或受保护回执细节，不续期保留期，也不创建新 Ledger 记录。Tombstone 保留遵循 I 所有的 Forget/保留策略；物理擦除证明仍属于独立 Storage/Forget 责任。

## 7. 确定性错误映射

| 错误码 | 触发条件 | 必须行为 |
|---|---|---|
| `CRYPTO_PROFILE_UNAVAILABLE` | `crypto_profile_id` 未知、未注册或 Profile 服务不可用 | 阶段 1 失败闭锁；Ledger 写入为零。 |
| `SIGNATURE_INVALID` | 签名无效、`kid` 缺失/不匹配、密钥撤销/过期、新鲜度或信任状态无效 | 阶段 1 失败闭锁；Ledger 写入为零。 |
| `IDEMPOTENCY_KEY_INVALID` | Key 长度/字符集/Profile/熵生成策略无效 | 阶段 2 失败闭锁；Ledger 写入为零。 |
| `IDEMPOTENCY_CONFLICT` | 已存在的完整元组对应不同不可变 payload digest | 拒绝；保留原回执，Ledger 写入为零。 |
| `IDEMPOTENCY_WINDOW_EXPIRED` | 重放超出已发布的保留下界 | 拒绝；不得重新追加，Ledger 写入为零。 |
| `FORGOTTEN_TOMBSTONE` | 匹配的幂等身份存在 Forget tombstone | 非披露性拒绝；不得复活，Ledger 写入为零。 |

其他未列出的授权/作用域失败仍须按已注册的 Layer-B/I 错误词汇失败闭锁；MUST NOT 映射为成功或当作空命名空间处理。

## 8. 六组负向 Fail-closed 测试向量

每个向量都必须断言精确错误码，且 Ledger 写入计数保持不变。对于阶段 1–3，还必须断言 Ledger 从未以可变更方式打开。

| ID | 对抗输入 | 预期结果 | 零写入断言 |
|---|---|---|---|
| N-01 | 未知 `crypto_profile_id` 或 Layer-09 Profile 解析服务不可用 | `CRYPTO_PROFILE_UNAVAILABLE` | 阶段 1 拒绝；Ledger 写入数 = 0。 |
| N-02 | 签名无效、缺失/不匹配 `kid` 或密钥状态为 `REVOKED` | `SIGNATURE_INVALID` | 阶段 1 拒绝；Ledger 写入数 = 0。 |
| N-03 | Key 少于 22 字节（如 21 字节）、超过 128 字节、字符集非法或生成 Profile 不可信/非 CSPRNG | `IDEMPOTENCY_KEY_INVALID` | 阶段 2 拒绝；Ledger 写入数 = 0。 |
| N-04 | 已有相同六字段元组，但语义载荷摘要不同 | `IDEMPOTENCY_CONFLICT` | 阶段 4 只读冲突；无 update/insert。 |
| N-05 | 在已发布保留下界之后重放，且无有效活动记录 | `IDEMPOTENCY_WINDOW_EXPIRED` | 阶段 4 只读拒绝；不重新追加。 |
| N-06 | 重放匹配已遗忘身份/tombstone | `FORGOTTEN_TOMBSTONE` | 阶段 4 只读、非披露性拒绝；不复活。 |

## 9. 正向、竞态与恢复检查

- 相同已认证 `Principal`、相同精确 `idempotency_key`、不同已注册 `tool_ref` 必须解析为两个独立完整命名空间；双方不得与另一工具的回执冲突、重放、披露或相互修改。
- 同一元组 + 同一 digest 返回原始回执，不重复执行效果。
- 不同 authority、tenant/scope、operation kind 或 key profile 下的相同原始 caller key，属于不同六字段身份。
- 并发相同元组/相同 digest 请求只产生一次预留和一个稳定回执；失败竞争者读取胜出回执。
- 并发相同元组/不同 digest 请求只允许一个胜者，另一个确定性返回 `IDEMPOTENCY_CONFLICT`。
- `ACTIVE` 和符合策略的 `RETIRING` 密钥遵循精确 #2915 Profile；`REVOKED` 永不成功。
- 即使原签名和回执在历史上有效，权限变更或 Forget Fence 前移后的重放也不得披露内容。
- 过期记录或 Forget tombstone 不得通过重试、重新编译、新 Attempt ID 或 session 轮换变成新插入。

## 10. Informative 08 边界与七问工程门禁

`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` 保持 Informative。它仅通过引用摘要六字段身份与验证顺序。它 MUST NOT 定义第二套命名空间、digest 配置、密码学权威、保留期限或回执 Schema。Layer-09 `#2915` 仍是唯一密码学权威；Layer-04 只消费其 Profile 标识和验证结果。

验收前必须回答七问：

1. **身份：** 精确六字段元组是否完整绑定全部八个 Layer-04 源输入，没有遗漏？
2. **信任：** issuer、Principal、ProducerIdentity、tool_ref、security_domain、tenant 和 ScopeContext 是否在访问 Ledger 前完成认证/验证？
3. **顺序：** 四阶段是否严格串行，阶段 4 前无 Ledger 状态变更？
4. **Fail-closed：** 六个错误向量是否返回精确错误码且 Ledger 写入为零？
5. **完整性：** payload digest 是否覆盖所有语义效果字段，并排除 attempt 噪声？
6. **生命周期：** 回执重放、保留期过期、当前授权、Forget Fence 和 tombstone 是否一致且不可重构？
7. **净复杂度：** 一个元组和一条有序流水线是否替代分散 key 比较、重复密码学策略和独立重放规则？

## 11. 非目标与验收

非目标：选择密码算法或信任根；实现密钥轮换；定义 Storage DDL/WAL/复制；修改 09-security-governance；修改 Rust 源码；将 Layer-08 改成规范性权威；或改变独立编译状态机。

验收要求精确元组映射、Key 约束、严格四阶段顺序、所有 Ledger 前失败均零写入、六项错误映射/向量、payload digest 覆盖、保留下界、Forget 后 tombstone 规则、双语语义一致、相对链接有效，以及 `crates/**`、`scripts/ci/**` 和已占用文件零修改。
