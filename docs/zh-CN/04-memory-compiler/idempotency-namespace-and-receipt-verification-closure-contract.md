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
    canonical_status: Candidate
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
- Source revision: 9a52199934d6751e5d0f2aa23bac2bac98b32daf


- 契约 ID：H-IDEMPOTENCY-SSOT-001；版本：1.0.0。
- 权威：针对 Issue `#3119` 提出闭环条款的 Draft / Candidate companion；当前不具有规范性权威，除非并直到 Owner E 正式批准、Owner B/H/I 会签，并完成整合与批准确认，否则不得取代或覆盖 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`。
- 边界：H 负责协议幂等身份与重放处置；E 负责编译/Accepted Receipt 证据；B 负责类型化作用域语义；I 负责身份、授权、保留和全局 Forget 策略；Storage 负责持久原子性。
- 密码学边界：Layer-04 仅作为消费者，要求通过 `crypto_profile_id` 解析接口取得 key ID/版本、algorithm ID/版本、`kid` 绑定及密钥生命周期状态；未定义、不可解析、不可用或已撤销的 Profile/密钥必须 Fail-Closed 拒绝。Layer-04 不复制、不拥有 Layer-09 密码策略；上游 `crypto_profile_id` 的规范注册与定义是依赖 Layer-09 Issue `#2915` 闭环的外部前置条件。

## 1. 权威与优先级

### Draft 闭环提案（尚未生效）

`04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 仍是现行 Layer-04 规范性 SSOT，其幂等条款由 Owner E 负责并要求 B/H/I 会签。`H-IDEMPOTENCY-SSOT-001` 目前仅是针对 Issue `#3119` 提出补充闭环条款的 Draft / Candidate companion；在 `decision_status: Draft` 且 `approver: null` 期间，它不取代、不覆盖、不关闭既有 SSOT，也不具有优先权。任何拟议重叠或冲突仍由既有 Accepted Receipt 契约管辖，除非并直到本 companion 获得 Owner E 正式批准及 Owner B/H/I 会签，并依适用决策流程完成整合与批准确认。既有契约保持不变。本文 Draft 中的每项 MUST/SHOULD 均仅为拟议闭环要求；只有满足上述正式批准、会签、整合与批准确认条件后才可能生效。本提案不声称 Storage 持久性或 Runtime 符合性已获证明；这些仍属于独立证据门禁。

### 1.1 Layer-09 `crypto_profile_id` 消费者依赖边界

Layer-04 仅作为消费者声明必需的解析接口契约：解析已注册 `crypto_profile_id`，并取得 key ID/版本、algorithm ID/版本、`kid` 与所选 Profile/密钥集合的绑定，以及密钥生命周期状态。若 `crypto_profile_id` 尚未定义、未注册、不可解析或解析服务不可用，必须 Fail-Closed 拒绝（`CRYPTO_PROFILE_UNAVAILABLE`）；若 `kid` 缺失/不匹配、生命周期状态未知或密钥已撤销/不可用，必须 Fail-Closed 拒绝（`SIGNATURE_INVALID`），且阶段 1 不得打开 Ledger 进行写入。

Layer-04 不复制、不拥有、不选择也不修订 Layer-09 密码策略、算法、信任根、密钥管理、轮换或 `RETIRING` 接受窗口。所有策略语义及其权威状态均由 Layer-09 定义。上游 `crypto_profile_id` 的规范注册、标识符定义及解析数据契约尚未由 Layer-09 正式落地；其完成是依赖 Layer-09 Issue `#2915` 闭环的外部前置条件。在该前置条件正式闭环前，消费者不得推断、内置或回退到本地 Profile 定义，必须按上述规则拒绝无法解析的输入。

本 Draft / Candidate companion 提出 B/E/H/I 幂等命名空间与回执验证边界的闭环条款，但当前不创设任何已生效的规范性规则。在本 companion 获得 Owner E 正式批准、Owner B/H/I 会签并完成整合与批准确认之前，既有 `accepted-receipt-and-idempotency-contract.md` 仍是重叠幂等与回执条款的规范性 SSOT。08 H 文档仅为 Informative，MUST 将本文标示为 Draft 提案，而非已生效权威。Layer-09 密码算法与信任根仍完全归属于 [Issue #2915](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/2915)。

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

每次 H-to-E 交接 MUST 应用 §6.2.1 中的单射、域分离物理键投影；禁止将未经作用域限定的原始客户端 Key 直接转发给 Event Store。

`authority_ref` MUST 严格等于 `canonical_tuple(authenticated_issuer, Principal, ProducerIdentity, tool_ref, security_domain)`。`tool_ref` 是经过认证、由注册表签发的类型化 `ToolRef`，不是展示名称或调用方自报声明。其规范表示 MUST 已经是 NFC UTF-8、长度为 1–256 字节、区分大小写、非空、不含控制字符及首尾空白，并符合带版本的已注册 `ToolRef` 标识语法。精确规范字节 MUST 能解析到有效注册工具，并绑定已认证 issuer 与 `Principal`。空值、格式错误、非 NFC、未知、未注册、有歧义或未经认证的 `tool_ref` MUST 被拒绝；实现 MUST NOT 静默 trim、规范化、大小写折叠、使用别名或替换为展示名称。签名规范封套 MUST 覆盖 `tool_ref`；阶段 3 MUST 验证其注册表与 Principal 绑定。阶段 1 或阶段 3 的任何失败均发生在访问 Ledger 之前，因此保证零 Ledger 状态写入。这明确满足 Layer-08 检查点 HIR-01 与 HIR-03：tool identity 在 `authority_ref` 内具有权威性且显式存在，同时外层六字段元组保持不变。

## 3. Key 编码与熵配置

1. 调用方 key 长度 MUST 为 22 至 128 字节（含边界；在 65 字符的 `[A-Za-z0-9._-]` 字符集下，承载至少 128 bits 生成熵的数学最小长度为 $\lceil 128 / \log_2(65) \rceil = 22$ 字节；21 字节及以下 MUST 拒绝，22 至 128 字节（含边界）方具备准入资格）。
2. 每个字节 MUST 为 `[A-Za-z0-9._-]` 中的 ASCII 字符；不接受空白、Unicode、控制字符或其他编码。
3. Key 生成 MUST 使用密码学安全随机数生成器（CSPRNG），且生成熵至少为 128 bits。长度本身不是熵的证据。
4. 已注册 `key_profile` MUST 标识生成器/安全配置及其版本。验证方无法仅凭任意调用方字符串的外观推断熵；若生成配置或其来源不可信，必须拒绝，不能把长度当作证明。
5. 长度、字符集、编码或不可信生成配置不合格时返回 `IDEMPOTENCY_KEY_INVALID`。
6. 非法 key MUST 按收到的原始字节拒绝。禁止静默截断、填充、归一化、去空白、大小写转换或替换字符。

### 3.1 16–21 字节历史 Key 兼容性与迁移边界

1. **入口 Fail-Closed 拒绝：** 任何携带 16–21 字节 caller key 的新请求（包括依据早期草案 16–128 字节下界实现的调用方）MUST 在阶段 2 以 `IDEMPOTENCY_KEY_INVALID` 失败闭锁拒绝，且保证 Ledger 写入为零。
2. **禁止静默放行：** 实现 MUST NOT 通过兼容开关静默放行、填充或重编码长度不足 22 字节的新请求；在 65 字符集 `[A-Za-z0-9._-]` 下，不足 22 字节在数学上无法承载至少 128 bits 熵（$\lceil 128 / \log_2(65) \rceil = 22$）。
3. **调用方迁移要求：** 此前生成 16–21 字节 Key 的调用方 MUST 升级至已注册的 CSPRNG `key_profile`，在发起新操作前改为生成 22–128 字节、至少 128 bits 生成熵的 ASCII Key。
4. **历史持久化回执（只读/隔离边界）：** 若既有存储在本契约生效前已持久化记录了 16–21 字节旧长度的历史回执，这些记录 MUST 严格保持只读并与在线阶段 2 准入路径隔离。它们仅可被用于审计、对账、保留期到期判定或 Forget tombstone 强制执行，MUST NOT 被修改、延续、重新准入为新在线操作，或用于放宽阶段 2 入口校验。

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

### 5.1 规范请求摘要 Profile 与版本兼容

本 Draft / Candidate companion 提出此处所述的请求载荷摘要 Profile；除非并直到满足 §1 所述的批准、会签、整合与批准确认条件，否则该 Profile 不构成已生效的规范权威或注册项。其注册的 Profile ID 为 `aimba:idempotency-request-digest:v1`，Profile version 为 `1`。规范化 MUST 使用 RFC 8785 JSON Canonicalization Scheme（JCS）；规范表示是 JCS 的精确输出，并编码为 UTF-8 字节。摘要 MUST 按 `SHA-256(UTF8("aimba:idempotency-request-digest:v1") || 0x00 || canonical_bytes)` 计算，并以小写十六进制表示。显式 NUL 分隔字节属于域分离哈希输入。JCS 输入 MUST 精确包含 §5 列出的语义覆盖字段，包括已注册规范化/digest Profile 标识及版本；不得加入被排除的传输/attempt 局部字段。

每个 payload digest MUST 将摘要 Profile ID 与 version 持久化在摘要旁，并由不可变回执绑定。它们不同于六字段 `HIdempotencyIdentity.key_profile`，也不同于 Layer-09 `crypto_profile_id`。Layer-04 仅拥有此载荷规范化/摘要 Profile；Layer-09 `crypto_profile_id` 仍仅是 §1.1 所述的签名/密钥/信任 Profile 解析器，MUST NOT 替代本请求摘要 Profile，也不对其拥有规范权威。

摘要 Profile ID/version 缺失、未注册或不受支持时，MUST 在任何幂等 Ledger 读写之前确定性 Fail-Closed 拒绝。禁止隐式默认、历史回退、猜测 Profile 或静默重新规范化。不同 Profile ID 或 version 产生的摘要永不判等，即使解码后的语义值看似相同。Profile 演进必须采用增补方式：每个新版本 MUST 具有独立的带版本定义，且 MUST NOT 改变既有版本的解释。既有持久化回执 MUST 使用其摘要所记录的精确 Profile ID/version 继续验证；验证方 MUST 保留所需版本支持。若记录版本缺失、未注册或不受支持，验证 MUST 确定性拒绝/隔离，MUST NOT 使用当前版本重新解释摘要。语义请求发生变化时，仍必须按上文要求使用新的 caller key。

**冻结的顶层与叶子级 JCS 键名映射表（`aimba:idempotency-request-digest:v1`，仅内联投影，不新建外部 Schema 文件）：**

为保证跨独立实现产生字节级一致的请求摘要，§5 所列每一项输入字段 MUST 严格映射至以下封闭 `snake_case` JCS 键名、值类型、数组排序及缺失/`null` 规则：

| §5 输入字段 | JCS 路径 | 必填/可选 | 类型与规范化规则 | 缺失 / `null` 与排序规则 |
|---|---|---|---|---|
| 已注册摘要 Profile ID | `$.profile_id` | 必填 | UTF-8 字符串，精确字面量 `"aimba:idempotency-request-digest:v1"` | 必须存在且非 `null`；须与哈希前缀及持久化回执元数据一致，否则 Fail-Closed 拒绝。 |
| 已注册摘要 Profile 版本 | `$.profile_version` | 必填 | JSON 整数，精确字面量 `1` | 必须存在且非 `null`；不匹配则 Fail-Closed 拒绝。 |
| 协议域 | `$.protocol_domain` | 必填 | UTF-8 NFC 字符串（已注册 BMCP 协议域） | 必须存在、非空且非 `null`。 |
| 操作类型 | `$.operation_kind` | 必填 | UTF-8 NFC 字符串（已注册 `operation_family` 枚举） | 必须存在、非空且非 `null`。 |
| 规范权威引用 | `$.authority_ref` | 必填 | 封闭 JSON 对象，精确叶子键：`authenticated_issuer`（UTF-8 NFC 字符串）、`principal`（UTF-8 NFC 字符串）、`producer_identity`（UTF-8 NFC 字符串）、`tool_ref`（按 §2 要求的精确规范 NFC `ToolRef` 字符串，1–256 字节）、`security_domain`（UTF-8 NFC 字符串） | 全部 5 个叶子键 MUST 存在、非空且非 `null`；未知叶子键 Fail-Closed 拒绝。 |
| 规范租户与作用域命名空间引用 | `$.tenant_or_scope_ref` | 必填 | 封闭 JSON 对象，精确叶子键：`tenant_id`（UTF-8 NFC 字符串）与 `canonical_scope_set`（唯一规范类型化作用域字符串组成的 JSON 数组） | 两个叶子键 MUST 存在且非 `null`；`canonical_scope_set` MUST 经校验、非空、去重并按 UTF-8 码点（RFC 8785 JCS UTF-8 字节）升序字典序排列。 |
| 规范目标/资源标识 | `$.target_resource_ref` | 必填 | UTF-8 NFC 字符串（规范类型化资源/目标标识） | 必须存在、非空且非 `null`。 |
| 操作方法 | `$.operation_method` | 必填 | UTF-8 NFC 字符串（已注册规范方法标识） | 必须存在、非空且非 `null`。 |
| Schema / API 版本 | `$.schema_api_version` | 必填 | UTF-8 NFC 字符串（影响解释的规范 Schema/API 版本） | 必须存在、非空且非 `null`。 |
| Content-Type | `$.content_type` | 必填 | UTF-8 ASCII 小写规范媒体类型（若含参数则按小写参数名排序，无多余空白） | 必须存在、非空且非 `null`。 |
| 规范语义请求体 | `$.semantic_request_body` | 必填 | 封闭 JSON 对象（`object<snake_case ASCII 键 -> CanonicalJcsValueV1>`，最大嵌套深度 `8`），其根值 MUST 为 JSON Object，内部嵌套成员值递归遵循 `CanonicalJcsValueV1`（`null \| boolean \| IEEE-754 安全整数范围 [-(2^53-1), 2^53-1] 内的有符号 64 位整数（禁止浮点数） \| UTF-8 NFC 字符串 \| array<CanonicalJcsValueV1> \| object<snake_case ASCII 键 -> CanonicalJcsValueV1>`），承载所有影响效果字段并遵循 RFC 8785 JCS，其业务键集严格受 `(schema_api_version, operation_kind, operation_method)` 唯一绑定的版本化操作契约约束 | 必须存在且根值 MUST 为 JSON Object（任何非对象根值——如 `null`、布尔、整数、字符串、数组——一律 Fail-Closed 拒绝）；有序序列保留元素顺序，无序集合型数组去重并按 RFC 8785 JCS UTF-8 字节序排序；任何未声明键、非 `CanonicalJcsValueV1` 嵌套值、超限嵌套深度、重复键或未声明/有歧义的数组排序语义均在访问 Ledger 前 Fail-Closed 拒绝。 |
| 语义前置条件 | `$.semantic_preconditions` | 可选 | 封闭 JSON 对象 \| `null`（提供对象时，封闭白名单可选叶子键：`expected_revision`（非负 JSON 整数）、`conditional_version`（UTF-8 NFC 字符串）、`compare_and_set_value`（`CanonicalJcsValueV1`，允许显式 `null`）） | 未提供时省略 `$.semantic_preconditions`（或对应缺失叶子键）；显式 `null` 合法并按 JSON `null` 序列化（与省略区分）；提供对象时严格受上述 3 键白名单约束（保留 `compare_and_set_value` 的 `CanonicalJcsValueV1` 显式 `null` 语义）；任何其他类型、未知叶子键或非 `CanonicalJcsValueV1` 值均在访问 Ledger 前 Fail-Closed 拒绝。 |
| 策略相关选项 | `$.policy_options` | 可选 | 封闭 JSON 对象 \| `null`（提供对象时，仅允许空对象 `{}` 或以下 5 个 `snake_case` 键及精确类型的白名单子集）：`dedup_mode`（UTF-8 NFC 字符串枚举：`"strict"` \| `"partition_scoped"`）、`conflict_policy`（UTF-8 NFC 字符串枚举：`"reject"` \| `"quarantine"`）、`retention_class`（UTF-8 NFC 字符串枚举：`"standard"` \| `"extended"` \| `"legal_hold"`）、`durability_mode`（UTF-8 NFC 字符串枚举：`"sync"` \| `"quorum"`）、`require_receipt`（JSON 布尔值） | 未提供时省略 `$.policy_options`；显式 `null` 合法并按 JSON `null` 序列化（与省略区分）；提供对象时严格受 `{}` 或上述 5 键白名单约束；任何其他类型、上述 5 键白名单外任何键、错误值类型或未知枚举字面量均按下方封闭 Schema 规则在访问 Ledger 前 Fail-Closed 拒绝。 |

- **封闭 Schema 与排除字段：** 顶层 JCS 对象严格采用白名单（仅上述 13 个键）。纯传输/attempt 局部字段（`attempt_id`、`retry_count`、`connection_id`、`session_id`、`trace_id`、`span_id`、`arrival_timestamp`、`network_address`、Header 顺序、传输 framing）及任意深度的未知/未注册键 MUST 触发访问 Ledger 前的 Fail-Closed 拒绝（Ledger 写入为零）。
- **封闭递归值文法（`CanonicalJcsValueV1`）与封闭 `$.policy_options` 白名单：** `$.semantic_request_body` 的根值 MUST 为 JSON Object（`object<snake_case ASCII 键 (^[a-z][a-z0-9_]*$) -> CanonicalJcsValueV1>`）；任何非对象根值（`null`、布尔、整数、字符串、数组）MUST 在访问 Ledger 前 Fail-Closed 拒绝。`$.semantic_request_body` 内部所有嵌套值及任何 `CanonicalJcsValueV1` 值（含 `$.semantic_preconditions.compare_and_set_value`）MUST 递归严格遵循 `null | boolean | IEEE-754 安全整数范围 [-(2^53-1), 2^53-1] 内的有符号 64 位整数（禁止浮点数） | UTF-8 NFC 字符串 | array<CanonicalJcsValueV1> | object<snake_case ASCII 键 (^[a-z][a-z0-9_]*$) -> CanonicalJcsValueV1>`，最大嵌套深度为 `8`（根值深度为 `0`）；重复键、浮点数或越界数值、非法 UTF-8/未配对代理项、非 `snake_case` ASCII 对象键、超过最大嵌套深度或操作契约未声明键 MUST 在访问 Ledger 前 Fail-Closed 拒绝。`$.policy_options` 仅允许 `null`、`{}` 或上述精确 5 个枚举键的子集（不允许任何其他类型及未列举选项键）。
- **缺失与 `null` 及序列化卫生：** 所有`必填`路径 MUST 存在且非 `null`（且 `$.semantic_request_body` 根值 MUST 为 JSON Object）。对于`可选`对象路径（`$.semantic_preconditions` 与 `$.policy_options`，类型统一为 `Closed JSON object | null`），严格区分三种情形：（1）缺省时省略键；（2）显式 `null` 时合法并按 JSON `null` 序列化（与省略产生不同摘要）；（3）提供对象时严格受封闭键白名单约束（同时保留 `$.semantic_preconditions.compare_and_set_value` 的 `CanonicalJcsValueV1` 显式 `null` 语义）。任何其他类型或未声明键 MUST 触发访问 Ledger 前的 Fail-Closed 拒绝。重复 JSON 对象键、非有限数值（`NaN`、`±Infinity`）、非法 UTF-8 或未配对代理项 MUST 在访问 Ledger 前触发 Fail-Closed 拒绝。
- **Profile 与元数据绑定：** `$.profile_id` 与 `$.profile_version` MUST 与域分离哈希前缀（`UTF8("aimba:idempotency-request-digest:v1") || 0x00`）及持久化回执元数据完全一致；任何不匹配 MUST 在访问 Ledger 前 Fail-Closed 拒绝。

本节仅收敛 `04-memory-compiler/decision-change-log.md:434`（`OPEN-REC-02`）中的 Layer-04 规范语义/请求摘要与规范化 Profile 部分。B/H/I 类型化身份与 `Scope` 线协议/线格式序列化仍由 B/H/I 负责并继续在该 OPEN 项下跟踪；§2 的六字段身份映射不表示冻结了它们的外部序列化。

## 6. 回执、重放、保留与 Forget

回执绑定精确六字段身份、不可变 payload digest、回执 ID、首次 attempt 引用、准入结果以及用于验证的权威/Profile 证据。回执身份和原始 digest 不可变。重试可以追加新的 attempt 观察，但 MUST NOT 替换原回执或改写终态结果。

### 6.1 重放期限、准入相对边界与 Fail-Closed 执行

重放期限从同一完整身份首次成功完成 H 准入时开始计算，而不是从请求创建、首次网络发送、最后一次重试、回执检索或终态完成时开始。

- **窗口起点：** 权威 H replay ledger 为完整命名空间元组持久提交唯一 reservation，并绑定不可变 payload digest 和首个 Attempt ID 的时刻（即 H admission 线性化点）。持久化的 `admitted_at` 时间戳记录该时刻。
- **窗口键：** §2 定义的完整规范 `HIdempotencyIdentity` 编码及其不可变 payload digest。裸 `idempotency_key` 永远不是重放窗口键。
- **窗口时长与保留下界：** 有效保留下界 MUST 覆盖最大声明的 retry、lease/recovery、operator replay 和 receipt audit 窗口（取这些策略窗口的最大值）。所属保留策略 MUST 在准入前显式发布有限且可执行的时长及其权威时间基准。H 或 E 均不得臆造默认时长，也不得从 cache TTL、transport timeout、回执正文保留期或实现偶然的存储生命周期推导。
- **窗口内边界：** 只有当权威 admission-relative 时间严格早于 `admitted_at + replay_horizon` 时，重试才属于重放期限内；该比较必须使用权威 ledger 的时间基准，而非调用方提供的时间戳。在该时刻或之后即属于超窗。
- **窗口内语义：** 在重放期限内，完整元组精确匹配且 digest 相同的请求解析到既有逻辑操作和回执；MUST NOT 创建第二个逻辑操作或重复业务副作用。
- **超窗语义：** 在达到或超过 `admitted_at + replay_horizon` 后，携带相同完整元组和裸 Key 的请求无论 request digest 是否相同、完整回执是否仍然存在，都 MUST 返回 `IDEMPOTENCY_WINDOW_EXPIRED` 予以拒绝；MUST NOT 将其视为新事件、新 reservation、可披露结果的 Duplicate 或重复副作用的授权。新逻辑操作必须使用新的 caller key 和新的逻辑操作身份；不得通过更改 digest 使过期身份重新生效。该规则与 [Issue #3120](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3120) 冻结的保留下界和重放结果对齐。
- **期限未定义或不可用：** 若所属策略在准入前未定义有限且安全的期限、无法验证其值或无法建立权威时间基准，准入 MUST Fail-Closed 拒绝。若准入后期限或其执行机制不可用，Ledger MUST NOT 假设已经过期或在同一元组/Key 下接纳新事件；MUST 保留 reservation/tombstone，并返回不披露信息的 Unknown/Pending 或 policy-unavailable 结果，直到能够进行权威解析。

### 6.2 永久不可复用索引、有序压缩与容量约束

完整回执、载荷材料及重放保护墓碑 MUST 至少保留整个已发布的重放期限。响应正文、telemetry、payload material 或其他非身份数据过期不允许复用 Key；完整回执的删除或压缩 MUST NOT 移除将过期身份视为新事件的保护。完整回执或墓碑缺失绝不构成身份可复用的证据；永久不可复用索引才是既有未过期 reservation 与过期身份的必要正向证据。

- **永久不可复用索引：** 权威 Ledger MUST 为每个已准入的完整 `HIdempotencyIdentity` 维护持久、线性化、不可驱逐的身份占用条目。该条目 MUST 保留精确规范元组编码（或抗碰撞索引值，并且每次命中时强制验证完整元组），以及不可变准入身份和 `replay_expires_at`。仅保存无法验证完整元组的 digest 索引不合格。该条目不是有 TTL 的缓存。
- **有序压缩：** 已发布重放期限结束后，Ledger MAY 将完整回执/墓碑压缩为永久不可复用索引，但 MUST NOT 删除身份占用条目。压缩 MUST 按先持久提交永久索引、后删除完整墓碑或回执的顺序执行。当存储无法原子完成迁移时，安全顺序为：先持久写入并验证永久索引条目，再删除较大的记录。若任一步骤结果未知，必须保留较大记录并 Fail-Closed；绝不得根据记录缺失推断迁移已成功。
- **权威查询与持久性：** 每次准入与恢复查询 MUST 在创建 reservation 前查询权威索引。若完整元组精确匹配且 `replay_expires_at` 已到达或已超过，无论 digest 或完整回执是否存在，均 MUST 返回 `IDEMPOTENCY_WINDOW_EXPIRED` 拒绝；若在到期前精确匹配，仅解析到原 reservation/回执；非匹配元组按 §2 属于独立身份，MUST NOT 披露其他条目。永久索引条目 MUST 跨重启、副本替换、备份/恢复、Ledger 迁移和策略变更存活，MUST NOT 作为存储优化被驱逐、过期、重置、按分区裁剪或删除。索引规模随历史上准入的不同身份数量增长（本规范不声称存在有限全局存储上界）。实现 MAY 使用更紧凑的等价表示，但 MUST 保留精确身份匹配和永久不可复用语义。若配额、容量、损坏、复制延迟或索引不可用导致无法可靠查询或持久插入，系统 MUST Fail-Closed 拒绝新准入或返回不披露信息的 Unknown/Pending；MUST NOT 驱逐旧条目，也 MUST NOT 将未登记身份视为新身份。
- **拟议容量与持续运行策略（非实现声明）：** 运维方 MUST 持续暴露并留存至少以下指标：永久索引条目数、明确测量区间内的条目增长率、索引可用容量以及预计容量耗尽时间。这些指标 MUST 作为运维指标持续监控；当预计耗尽时间不大于实测容量供给提前期加上运维方定义的安全余量时，MUST 发出告警。容量 MUST 在耗尽前完成扩容；MUST NOT 通过驱逐、过期、按分区裁剪或删除旧身份条目来管理容量或实现扩容。容量耗尽时，新准入 MUST Fail-Closed 并发出明确、可操作的容量耗尽健康/告警信号，同时保留既有条目并在适用时维持不披露信息的 Unknown/Pending 行为。只有在扩容完成，或迁移到更紧凑且等价的表示后，才可恢复准入；该表示 MUST 保留持久化精确身份匹配和永久不可复用语义，并在恢复准入前验证其完整、持久且可供权威查询。这些仅为拟议运维约束，不声称当前已实现指标、告警、自动扩容或恢复流程。

### 6.2.1 H/E 保留域协调（Draft / Candidate 提案）

H 协议准入重放期限与 E Event Store 物理去重窗口是两个不同的身份/保留域；任何一方的索引或时钟都不能替代另一方：

- **H 协议准入重放期限（Owner H + Owner I 保留策略）：** 管理完整 `HIdempotencyIdentity` 上的协议级回执重放。其准入相对边界为 `admitted_at + replay_horizon`；永久、不可驱逐的身份索引在重放期限结束后仍保留精确身份占用。H 身份过期后返回 `IDEMPOTENCY_WINDOW_EXPIRED`，且永不允许复用；H 索引不是 Event Store 物理去重记录。
- **E Event Store 物理去重窗口（Owner E，`04-memory-compiler/phase-1-event-store-contract.md` §6）：** 通过持久化双坐标 `dedup_retention_lower_bound = (commit_watermark_floor, origin_timestamp_utc_floor)` 管理 Event Store 提交去重。两个坐标彼此独立，且只能分别与各自下界比较；跨维度比较没有定义。仅当 `entry.commit_watermark >= commit_watermark_floor` 且 `entry.origin_timestamp_utc >= origin_timestamp_utc_floor`（包含相等）时，条目才处于窗口内。当活动去重条目因任一坐标低于下界而被裁剪时，E MUST 保留持久化的 pruned-key tombstone `(producer_actor_ref, caller_idempotency_key, pruned_watermark)`；入口网关还 MUST 按 `(producer_actor_ref, caller_idempotency_key)` 强制执行不可重新签发的 attestation，并 MUST NOT 为同一身份/Key 签发第二份 attestation。

**权威协调与优先级规则（提案）：**

1. **Forget 后优先级（Owner I）：** 在完成必需的 Scope 授权检查后，一旦 Forget 已提交，`FORGOTTEN_TOMBSTONE` 就是跨两个域的无条件处置结果。它覆盖 H 的任何缓存回执或重放期限结果，也覆盖 E 的活动条目、保留下界结果或 pruned-key tombstone；拒绝必须不披露信息，且 MUST NOT 复活数据、重新执行工作或签发回执。
2. **过期不分歧 / 下界对齐：** 当 H 准入的提交映射为 E Event Store 写入时，H 重放截止时间 `admitted_at + replay_horizon` MUST 受由 `dedup_retention_lower_bound` 两个对应坐标共同确定的 E 去重资格期限约束。由于 `commit_watermark_floor` 与 `origin_timestamp_utc_floor` 是独立维度，实现 MUST NOT 比较或转换两个坐标。在每次映射重放时，E 原始条目 MUST 仍同时满足 `entry.commit_watermark >= commit_watermark_floor` 与 `entry.origin_timestamp_utc >= origin_timestamp_utc_floor`；任一坐标使 E 条目失去资格后，H MUST NOT 再返回缓存回执。如果 H 截止时间可能晚于该资格期限，或无法证明任一坐标仍在窗口内，则流程 MUST 回退到持久化 pruned-key tombstone / 不可重新签发 attestation 路径，并以 `IDEMPOTENCY_WINDOW_EXPIRED` 失败闭锁——绝不重新执行、静默重新追加或产生重复效果。pruned-key tombstone 优先于任何新鲜时间戳或新 `event_id`。
3. **跨边界权威：** H 拥有协议重放处置权（`IDEMPOTENCY_WINDOW_EXPIRED` 或缓存回执）；E 拥有 Event Store 物理去重和 pruned-key tombstone；Storage 负责映射写入及其去重/回执状态的原子持久化。H 重放状态与 E pruned-key tombstone 冲突时必须失败闭锁：E tombstone 阻止追加，H MUST NOT 返回缓存回执或触发重新执行。对于 E 活动 Key，必须在摘要比较前评估两个保留坐标；对于不存在的 Key，必须在追加前分别依据各自下界验证已证明的时间戳和下一个分配的 watermark。
4. **Draft 状态 / 联署：** 此 H/E 协调仅为 Draft / Candidate 提案。在 Owner E 与 Owner H/I 正式联署，并按适用治理流程完成合并与批准前，它不是生效的跨 Owner 规则。在此之前，现有 Owner E 契约继续支配 E Event Store 行为，本 Draft MUST NOT 声称修改该契约。

**H-to-E 单射物理去重键投影规则（Draft / Candidate）：** H MUST NEVER 将未经作用域限定的原始客户端 `idempotency_key` 直接作为 E Event Store 物理去重键或 pruned-key tombstone 键转发。每次 H-to-E 交接时，可信边界 MUST 按 §2 六字段元组的精确顺序，从完整 `HIdempotencyIdentity` 派生 `EPhysicalDedupKey`；必须绑定全部字段，包括 `authority_ref` 的所有类型化子分量（`authenticated_issuer`、经认证的 `Principal`、`ProducerIdentity`、类型化且由注册表签发的 `tool_ref`、`security_domain`）、经认证的 tenant 与类型化且已验证的 `ScopeContext`、`protocol_domain`、`operation_kind`、`key_profile` 以及未经修改的原始 `idempotency_key` 字节。派生 MUST 使用当前有效的 Layer-09 规范编码和密码配置，并加入明确的 H-to-E 域分离标签及版本；E 键 MUST 使用精确可逆编码 `EPhysicalDedupKey = "h2e:v1:" || base64url(UTF8(canonical_encode(HIdempotencyIdentity)))`；其中 `canonical_encode` 是按 §2 六字段元组精确顺序执行的当前有效 Layer-09 规范化、类型化、长度分隔编码。base64url 编码 MUST 保留每个字节，不得截断或规范化，且该编码为单射。当前有效的 Layer-09 密码配置 MUST 对 Gateway attestation 进行认证，将此精确投影键绑定到完整原始 H 元组及不可变逻辑提交。禁止仅使用摘要或截断投影，而 E 经认证的 `producer_actor_ref` 仍须依照 Phase 1 Event Store 契约独立认证。Gateway attestation MUST 将该投影键绑定到完整原始 H 元组及不可变逻辑提交。不同的六字段 H 元组——包括在不同注册 `tool_ref`、tenant/scope 绑定、protocol domain、operation kind 或 key profile 下使用相同原始客户端 Key 和相同 payload digest 的情况——MUST NEVER 映射到相同的 E reservation、物理去重条目、缓存回执或 pruned-key tombstone。投影/索引匹配 MUST 验证完整规范 H 元组；无法完整验证元组的纯摘要匹配并不足够。如果无法保留完整命名空间、投影未映射或存在歧义、当前 Layer-09 配置/编码不可用，或无法精确验证匹配，则交接 MUST 失败闭锁，不得执行 E append、重新执行、产生重复效果，或披露跨工具/跨命名空间回执。此投影规则仅属于本 Draft / Candidate 闭合提案，仍待 Owner E + Owner H/I 正式联署、合并及批准；在完成该流程前不得据此修改现有 Phase 1 Event Store 契约。

### 6.3 授权重评与 Forget 后 tombstone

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

## 8. 负向 Fail-closed 测试向量

每个向量都必须断言精确错误码，且 Ledger 写入计数保持不变。对于阶段 1–3，还必须断言 Ledger 从未以可变更方式打开。

| ID | 对抗输入 | 预期结果 | 零写入断言 |
|---|---|---|---|
| N-01 | 未知 `crypto_profile_id` 或 Layer-09 Profile 解析服务不可用 | `CRYPTO_PROFILE_UNAVAILABLE` | 阶段 1 拒绝；Ledger 写入数 = 0。 |
| N-02 | 签名无效、缺失/不匹配 `kid` 或密钥状态为 `REVOKED` | `SIGNATURE_INVALID` | 阶段 1 拒绝；Ledger 写入数 = 0。 |
| N-03 | Key 少于 22 字节（如 21 字节）、超过 128 字节、字符集非法或生成 Profile 不可信/非 CSPRNG | `IDEMPOTENCY_KEY_INVALID` | 阶段 2 拒绝；Ledger 写入数 = 0。 |
| N-04 | 已有相同六字段元组，但语义载荷摘要不同 | `IDEMPOTENCY_CONFLICT` | 阶段 4 只读冲突；无 update/insert。 |
| N-05 | 在已发布保留下界之后重放，且无有效活动记录 | `IDEMPOTENCY_WINDOW_EXPIRED` | 阶段 4 只读拒绝；不重新追加。 |
| N-06 | 重放匹配已遗忘身份/tombstone | `FORGOTTEN_TOMBSTONE` | 阶段 4 只读、非披露性拒绝；不复活。 |
| N-07 | 请求摘要 Profile ID/version 缺失、未注册或不受支持（`aimba:idempotency-request-digest:v1` 不匹配/缺失） | Ledger 访问前确定性 Fail-Closed 拒绝（禁止默认、回退或猜测） | Ledger 前拒绝；Ledger 从未以可变更方式打开；Ledger 写入数 = 0。 |
| N-08 | 跨版本请求摘要比较，或持久化回执引用了不可用的摘要 Profile 版本 | Fail-Closed 拒绝/隔离；永不判等，不得按当前版本重新解释 | 只读拒绝/隔离；Ledger 写入数 = 0。 |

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
4. **Fail-closed：** 全部负向 Fail-Closed 向量（N-01 至 N-08）是否返回确定性拒绝且 Ledger 写入为零？
5. **完整性：** payload digest 是否覆盖所有语义效果字段，并排除 attempt 噪声？
6. **生命周期：** 回执重放、保留期过期、当前授权、Forget Fence 和 tombstone 是否一致且不可重构？
7. **净复杂度：** 一个元组和一条有序流水线是否替代分散 key 比较、重复密码学策略和独立重放规则？

## 11. 非目标与验收

非目标：选择密码算法或信任根；实现密钥轮换；定义 Storage DDL/WAL/复制；修改 09-security-governance；修改 Rust 源码；将 Layer-08 改成规范性权威；或改变独立编译状态机。

验收要求精确元组映射、Key 约束、严格四阶段顺序、所有 Ledger 前失败均零写入、六项错误映射与全部负向 Fail-Closed 向量（N-01 至 N-08）、payload digest 覆盖、保留下界、Forget 后 tombstone 规则、双语语义一致、相对链接有效，以及 `crates/**`、`scripts/ci/**` 和已占用文件零修改。
