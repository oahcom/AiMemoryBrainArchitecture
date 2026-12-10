---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Approved"
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: "content-hash"
        value: "f25fb68f2eaadbdf83efcd4a631119367bdf6f7e13ea4c2b237f060c2f9d1443"
      approval_scope:
        type: Full-document
      approval_applicability: "Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #1873"
        - "Issue #1849"
        - "PR #1854"
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
      last_verification_note: "Issue #3122: approved by Architecture Governance on 2026-12-09; BMCP engineering memory data contract converged as Canonical SSOT."
    usage_status: "Active"
    modification_status: "Unchanged"
    supersession:
      supersedes: []
      supersession_reason: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "Engineering memory data contract for BMCP protocol payloads and #3117 ScopeRef bindings."
    canonical_scope_id: "protocol/engineering-memory-data-contract"
    canonical_scope_keywords:
      - "Engineering Memory"
      - "MA MemoryEntry compatibility"
      - "BMCP data contract"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: "Normative"
---

# BMCP Engineering Memory 数据契约

## 1. 目标与范围

本文件定义 BMCP Engineering Memory 的公开数据契约及其与 MA `MemoryEntry` 数据模型的兼容边界。

本契约定义可序列化的数据结构、严格解析、字段约束及确定性摘要语义。

本契约不定义存储后端、网络传输、记忆检索、索引策略、运行时调度或生产环境部署。

本文件正文中的 MUST 和 MUST NOT 表示规范性义务。本文件当前为 Approved、Canonical、Normative、Verified，适用于当前版本（Applicable-To-Current-Version），已由 Architecture Governance 批准生效。

## 2. Engineering Memory 数据模型

Engineering Memory 是纯数据记录。

其字段与 MA `MemoryEntry` 兼容：

| 字段 | 数据含义 | 契约要求 |
|---|---|---|
| `id` | 记忆记录标识 | 必须是规范的小写、非 nil UUID |
| `session_id` | 所属会话标识 | 按下文 Unicode White_Space 集合去除首尾字符后，必须至少剩余一个字符 |
| `work_item_id` | 所属工作项标识 | 可选；缺失时必须解释为 `None`；存在时按相同集合去除首尾字符后，必须至少剩余一个字符 |
| `content` | 记忆内容 | 按相同集合去除首尾字符后，必须至少剩余一个字符 |
| `embedding` | 向量表示 | 可选；存在时必须非空且所有数值均为有限 binary32 值 |
| `metadata` | 扩展元数据 | JSON 值；其中数值 MUST 符合第 3.1 节的数值域与类型保持规则 |
| `created_at` | 创建时间 | 必须符合严格 RFC3339 UTC 格式 |
| `access_count` | 访问计数 | 必须为 `0..=2147483647` 的整数，超出该闭区间即为无效记录 |
| `last_accessed` | 最近访问时间 | 必须符合严格 RFC3339 UTC 格式 |

`created_at` 和 `last_accessed` MUST 使用大写 `T` 和 `Z`，允许 1 至 9 位小数秒，不接受时区偏移。

缺失 `work_item_id` MUST 按 MA 兼容约定解释为 `None`。

该兼容规则不得被推广到其他必需字段。

## 3. 严格解析与数据完整性

### 3.1 严格解析

Engineering Memory 的 JSON 输入 MUST 采用 fail-closed 语义。

解析过程 MUST 拒绝：

- 非法 JSON；
- 根对象中的重复键；
- 任意嵌套层级中的重复键；
- 未知的根对象字段；
- 缺失的必需字段；
- 不符合字段类型的值；
- 不符合字段约束的值。

`metadata` 是明确允许的扩展数据区域。

`metadata` 内部的业务扩展字段不受 Engineering Memory 根对象的未知字段限制。

但 `metadata` 中的重复 JSON 键仍 MUST 被拒绝。

`metadata` 中的每个 JSON 数值 MUST 属于以下类别之一：闭区间 `-9223372036854775808..=18446744073709551615` 内的整数，或有限 IEEE-754 binary64 浮点数。超出该整数范围的整数 token MUST 被拒绝，不得舍入或转换为浮点数。包含小数部分或指数的数值 token MUST 解析为 binary64；若结果不是有限值，MUST 拒绝。非零十进制 token 若下溢为零，MUST 拒绝。整数 token MUST 保持整数；带小数部分或指数的 token MUST 保持浮点数，包括 `1.0` 和 `1e0` 等值。实现 MUST 保留解析后的整数或 binary64 数值，不得静默地在两类之间强制转换。本契约不支持超出上述范围的任意精度数值。

### 3.2 字段验证

解析成功不等于字段验证成功。

以下约束 MUST 在数据记录被接受前得到满足：

- `id` 满足规范 UUID 格式。
- `session_id` 按下文 Unicode White_Space 集合去除首尾字符后 MUST 至少剩余一个字符。
- `work_item_id` 缺失时使用 `None`；存在时按相同集合去除首尾字符后 MUST 至少剩余一个字符。
- `content` 按相同集合去除首尾字符后 MUST 至少剩余一个字符。

上述三个字段的 trim 操作 MUST 仅去除首尾属于以下精确集合的码点：U+0009–U+000D、U+0020、U+0085、U+00A0、U+1680、U+2000–U+200A、U+2028–U+2029、U+202F、U+205F 和 U+3000。所有实现 MUST 使用同一集合，不得替换为语言运行时或区域设置特有的空白字符定义。该规则不得删除或规范化字段内部字符。
- `embedding` 缺失时允许为空；存在时不得为空向量或包含非有限数值。
- `created_at` 和 `last_accessed` MUST 符合严格 UTC 时间格式。
- `access_count` MUST 为 `0..=2147483647` 闭区间内的整数；小于 `0` 或大于 `2147483647` 的值均使记录无效。

违反任意约束的记录 MUST 被拒绝，不得静默修正或生成默认成功记录。

### 3.3 确定性摘要

Engineering Memory MUST 基于精确定义的规范化字节表示支持确定性的 SHA-256 数据摘要。

计算摘要前，完整记录 MUST 通过字段验证。

规范化 JSON 对象 MUST 严格按照以下顺序包含全部字段：

1. `id`
2. `session_id`
3. `work_item_id`
4. `content`
5. `embedding`
6. `metadata`
7. `created_at`
8. `access_count`
9. `last_accessed`

全部九个字段 MUST 被序列化。可选字段 `work_item_id` 和 `embedding` 缺失时 MUST 序列化为 JSON `null`，禁止省略字段。

`metadata` 对象的键 MUST 按 UTF-8 字节序列的字典升序排列。嵌套对象 MUST 递归采用相同排序规则。数组元素顺序 MUST 保持不变。

序列化 MUST 使用不包含无意义空白字符的紧凑 JSON。JSON 字符串中的双引号（U+0022）MUST 编码为 `\"`，反斜杠（U+005C）MUST 编码为 `\\`。控制字符 U+0008、U+0009、U+000A、U+000C 和 U+000D MUST 分别使用短转义 `\b`、`\t`、`\n`、`\f` 和 `\r`。其余 U+0000–U+001F 控制字符 MUST 使用 `\u00xx`，其中 `xx` MUST 恰好由两位小写十六进制数字组成。正斜杠（U+002F）MUST NOT 转义。其他所有 Unicode 标量值 MUST 直接以 UTF-8 编码输出。

整数 MUST 使用无前导零的十进制表示。每个浮点数 MUST 使用能够在其声明的 IEEE-754 精度下往返还原相同数值的最短十进制有效数字。若存在多个长度相同的最短候选，MUST 选择最接近精确二进制值的候选；若距离完全相同，MUST 选择有效数字末位为偶数的候选。

对于非零浮点数，令 `k` 为该数值规范化科学计数法表示中的十进制指数。对于 IEEE-754 binary32 值，当 `-6 <= k <= 12` 时 MUST 使用定点表示；对于 IEEE-754 binary64 值，当 `-5 <= k <= 15` 时 MUST 使用定点表示。超出对应范围时 MUST 使用科学计数法。科学计数法 MUST 使用小写 `e`，非负指数 MUST 显式带正号，指数不得包含前导零。定点表示在需要区分浮点类型时 MUST 保留小数位。正零 MUST 序列化为 `0.0`；负零 MUST 序列化为 `-0.0`。

`embedding` 元素 MUST 按 IEEE-754 binary32 精度进行格式化和往返验证。`metadata` 中的浮点数 MUST 按 IEEE-754 binary64 精度进行格式化和往返验证。不得以一种类别的精度替代另一种类别的精度。

序列化输入 MUST 使用不带 BOM 的 UTF-8 编码，且 MUST NOT 包含尾随换行符。

SHA-256 算法 MUST 直接作用于上述完整序列化字节，不得添加额外前缀、后缀或分隔符。

最终摘要 MUST 编码为恰好 64 个小写十六进制字符。

独立实现 MUST 对相同的已验证记录生成逐字节相同的规范化 JSON 和相同的摘要值。

摘要 MUST 等于对上述规范化字节计算得到的 SHA-256 值。对于任何固定的规范化字节序列，该映射 MUST 是确定性的。不同的规范化字节序列 MAY 产生相同摘要；认为此类碰撞在计算上难以找到的安全预期，依赖于 SHA-256 的碰撞抗性假设，而不是绝对唯一性保证。实现 MUST NOT 仅凭摘要相等就证明两条记录或两组字节完全相同。

摘要是数据完整性辅助标识，不是数字签名、身份认证凭据、授权证明或生产环境真实性证明。

摘要相同不得单独证明数据来源可信或记忆仍然具有读取权限。

## 4. 数据契约与运行时职责边界

### 4.1 Engineering Memory 契约职责

本契约仅负责第 2–3 节定义的数据模型、MA 兼容、解析、验证和摘要语义，不拥有存储或检索权威。

### 4.2 Storage 职责

Storage 层负责：

- 持久化；
- 数据事务；
- 数据生命周期；
- 数据保留和删除；
- 索引持久化；
- 存储一致性及恢复。

Engineering Memory 数据结构本身 MUST NOT 被解释为已经实现上述能力。

### 4.3 Network 职责

Network 层负责：

- 传输协议；
- 消息帧定界；
- 会话管理；
- 身份认证；
- 请求分发；
- 网络故障语义。

Engineering Memory 数据结构本身 MUST NOT 被解释为网络消息类型、MCP 工具方法或网络端点。

### 4.4 Retrieval 职责

Retrieval 层负责：

- 候选记忆检索；
- 排序与筛选；
- 查询执行；
- 租户与用户范围约束；
- 授权读取；
- 读取结果的可信度及完整性验证。

Engineering Memory 的可解析性 MUST NOT 被解释为具备记忆检索能力。

数据记录存在 MUST NOT 自动授予读取权限。

## 5. 公开集成面与生产消费者状态

### 5.1 契约公开地位

Engineering Memory 是 `bmcp-protocol` 提供的公开数据级集成面。

该契约对能够使用 BMCP 数据类型、解析及摘要能力的外部适配器和消费者公开。

其公开性质来自数据契约本身，而不是来自某个存储后端、网络端点或检索服务。

该契约不构成新的 BMCP `message_type`，不构成新的 `DispatchMessage` 分支，也不自动注册为 MCP 工具。

### 5.2 无生产消费者时的规范地位

当 Engineering Memory 数据结构和解析 API 已存在，但没有经过验证的生产消费者时，其规范状态 MUST 明确标记为：

`PUBLIC-CONTRACT-ONLY / NO-PRODUCTION-CONSUMER`

这一状态具有以下确定含义：

1. Engineering Memory 是公开的数据契约，不是私有临时结构。
2. 其序列化、解析、验证和摘要能力属于数据契约范围。
3. 它尚未构成生产环境中的完整记忆读写能力。
4. 它尚未证明与 MA 生产运行时完成集成。
5. 它尚未证明与 Storage、Network、Retrieval 形成生产闭环。

无生产消费者 MUST NOT 导致该公开数据契约被描述为已部署、已接线、已生产使用或端到端可用。

反之，缺少生产消费者也 MUST NOT 将已经存在的公开数据契约降级为不存在或未定义的数据结构。

### 5.3 生产消费者成立条件

只有满足以下条件，Engineering Memory 才能被描述为具有生产消费者：

- 至少一个非测试生产组件实际使用该数据契约；
- 该组件存在可识别的生产调用路径；
- 消费行为符合本契约的解析、字段和摘要要求；
- 存在针对该精确集成版本的可审计验证证据。

仅存在数据结构、公开解析函数、单元测试、集成测试或测试 fixture，均不足以证明生产消费者存在。

## 6. NON-NORMATIVE EVIDENCE

证据基线：`40afc35eb83761aa0f64dac893198bb064542a49`。

- `crates/bmcp-protocol/src/engineering_memory.rs:18-54`：EngineeringMemory 字段及错误分类。
- `crates/bmcp-protocol/src/engineering_memory.rs:191-315`：严格解析、字段验证和 SHA-256 摘要。
- `crates/bmcp-protocol/src/engineering_memory.rs:281-301`：参考摘要实现先验证记录，再使用 `serde_json::to_vec` 序列化完整结构，对这些字节计算 SHA-256，并生成小写十六进制输出。
- 证据基线的 `Cargo.lock` 将 `serde_json` 固定为 `1.0.154`。参考结构声明确定序列化字段顺序。默认 JSON Map 表示提供有序元数据键。字节向量序列化器不产生尾随换行符。
- 第 3.1 节提出的 metadata 数值规则严于证据基线解析器。使用 `serde_json` 默认 feature set 时，超过 `u64` 的整数 token，或小于 `i64::MIN` 的负整数 token，会走 `f64` 解析路径；带小数部分或指数的 token 也解析为 `f64`。基线 `StrictValue` visitor 只接收 `i64`、`u64` 或 `f64`，不保留原始数值 token 文本。因此，仅靠当前 visitor 无法可靠拒绝所有越界整数 token，也无法识别非零 token 下溢为 `0.0` 的情况。第 3.1 节这些要求属于拟议规范约束，并非基线实现已经具备的行为；实现需要保留或校验数值词法文本，或执行等效的预解析检查，并增加边界回归测试。
- `crates/bmcp-protocol/src/lib.rs:3144`：公开模块声明。
- `crates/bmcp-protocol/tests/engineering_memory.rs`：解析、兼容性和摘要测试。
- `crates/bmcp-protocol/tests/engineering_memory_negative_matrix.rs`：严格解析负向测试矩阵。
- `crates/bmcp-server/src/memory_read.rs`：独立的记忆读取端口契约。

参考序列化器行为、依赖版本以及实现对照 golden vectors 均仅属于 NON-NORMATIVE EVIDENCE。规范性序列化义务完全由第 3.3 节定义的可观察性质决定；符合性 MUST NOT 取决于某个特定格式化库或算法。

截至该基线，对 `crates/**` 的生产源码引用检索发现：

- Engineering Memory 数据结构和解析 API 已存在。
- 解析 API 在自身模块中公开。
- 测试代码使用该 API。
- 未发现 `bmcp-server` 或其他生产组件调用 Engineering Memory 解析 API。

Issue #1849 和 PR #1854 的原始范围明确将 SQLite、网络、异步运行时和运行时集成排除在 Engineering Memory 数据契约实现之外。

因此，当前状态为 `PUBLIC-CONTRACT-ONLY / NO-PRODUCTION-CONSUMER`。

该证据不声称 MA 外部适配器已经完成生产集成。
