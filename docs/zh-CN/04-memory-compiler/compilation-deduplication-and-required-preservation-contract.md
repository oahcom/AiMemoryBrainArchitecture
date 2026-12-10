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
    canonical_scope: "Compilation Deduplication and Required Preservation Contract"
    canonical_scope_id: "memory-compiler/compilation-deduplication-and-required-preservation-contract"
    canonical_scope_keywords:
      - "compilation-deduplication-and-required-preservation-contract"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md"
    en: "docs/en/04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md"
    zh-CN: null
---
# 编译去重与必选条目保留契约
- Source: [`04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md`](../../../04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md)
- Source revision: c8649eb4bd67a6c46abfaf21521e6c282314fefd

- 契约 ID：MC-DEDUP-001；版本：1.0.0。
- 权威：Layer-04 编译期候选去重、分区隔离、代表元选择及重复谱系的唯一 Normative SSOT。
- 范围：Context 预算裁剪前的编译候选归一化。本契约不定义 Canonical Memory 身份、Runtime 检索或存储事务。
- 一致性声明：本文冻结架构契约，不声称当前 Rust 实现已经符合；实证差异见 §9。

## 1. 权威与优先级

本文是编译期候选去重的唯一规范性权威。`04-memory-compiler/decision-change-log.md:604-606` 记录了“不推导全局内容去重规则”的裁决；`04-memory-compiler/README.md:119` 中的资产登记不构成行为批准。旧编译文档或实现证据与本文的去重边界冲突时，以本文为准。本次变更不编辑任何已占用的旧文件。

本策略刻意窄于“字节相同即为同一记忆”。内容相等只能证明载荷表示相同，不能证明候选共享租户、策略、作用域、身份、修订或权威。

## 2. 唯一分区键

每个候选项 MUST 被赋予且仅赋予一个类型化分区键：

`CompilationPartitionKey = (tenant_id, policy_domain, canonical_scope_set, identity_key, revision)`

| 字段 | 必须来源 | 规范化规则 |
|---|---|---|
| `tenant_id` | 已认证、可信的租户上下文 | 稳定的类型化租户标识；绝不可从模型文本抽取。 |
| `policy_domain` | 可信策略/授权上下文 | 稳定的已注册策略域标识；不得回退到调用方展示名称。 |
| `canonical_scope_set` | 仅来自已验证的 `ScopeContext` | 类型化作用域引用的规范集合：先验证、去重，再按规范编码排序，并以无歧义方式序列化。 |
| `identity_key` | 已验证的编译身份输入 | 精确的类型化身份键；不得使用内容哈希或模型推断作用域。 |
| `revision` | 权威修订元数据 | 精确的非负修订值；不得用内容哈希替代。 |

`canonical_scope_set` MUST 在授权和验证后仅从可信 `ScopeContext` 派生。抽取出的散文、模型输出、用户标签、提示词内容或推断的租户/作用域名称 MUST NOT 创建或扩大作用域集合。规范编码 MUST 具备版本、类型、确定性和长度分隔；禁止含糊拼接。

缺失或不可信的 `tenant_id`、`policy_domain` 或 `ScopeContext` MUST 在去重前拒绝编译。不存在全局/默认租户、空作用域、“尽力而为”或内容哈希回退。无法证明分区的候选项不得参与合并。

## 3. 相等关系与禁止的合并策略

仅当候选项具有相同的完整 `CompilationPartitionKey` 且具有相同的规范语义内容摘要时，才可形成重复组。同键但摘要不同的候选项属于冲突，必须显式拒绝或隔离，不能视为重复。不同修订不得在去重阶段合并：它们必须依据 §4 的权威修订规则进入 `invalidate_superseded`。

### 3.1 规范语义摘要 Profile

Layer-04 是本文编译期语义摘要 Profile 的唯一规范权威及注册权威；该 Profile 仅适用于 Layer-04 去重载荷，不定义 Canonical Memory 身份或外部线协议格式。注册的 Profile ID 为 `aimba:dedup-semantic-digest:v1`，Profile version 为 `1`。规范化 MUST 使用 RFC 8785 JSON Canonicalization Scheme（JCS）；规范表示是 JCS 的精确输出，并编码为 UTF-8 字节。摘要 MUST 按 `SHA-256(UTF8("aimba:dedup-semantic-digest:v1") || 0x00 || canonical_bytes)` 计算，并以小写十六进制表示。显式 NUL 分隔字节属于域分离哈希输入。

JCS 语义摘要输入 MUST 精确由候选项既有的规范化语义内容、trust/taint、epistemic qualifiers，以及本 Profile 的 Profile ID 和 version 构成。它 MUST 明确排除 `required`、`entry_id` 及所有其他代表元选择或平局裁决字段：`required` 仅在语义重复分组完成后参与选择，`entry_id` 仅供确定性代表元比较器使用。因此，语义内容相同且仅 `required` 分别为 `true` 与 `false` 的候选项 MUST 产生完全相同的语义摘要。‘既有规范化语义内容’指适用 Candidate 契约已定义的候选内容；本 Profile 不引入新的候选字段名或 Schema。完整五字段 `CompilationPartitionKey`（`tenant_id`、`policy_domain`、`canonical_scope_set`、`identity_key`、`revision`）独立比较且 MUST 完全相同；它不能被语义摘要替代，也不得从语义摘要推断。`source_refs` 与 `evidence_refs` 属于来源谱系而非语义相等输入：它们 MUST 按 §5 无损保留，但 MUST NOT 使语义相同的候选项变为不相等。`DroppedDuplicate` 审计记录同样不属于摘要输入。不得仅以不透明 `content_hash` 代替规范语义内容。所选 Profile 无法无歧义表示的任何语义候选属性 MUST 导致确定性拒绝，不得静默省略。

每个语义摘要 MUST 随附持久化 Profile ID 与 version。Profile ID/version 缺失、未注册或不受支持时，MUST 在分组前确定性 Fail-Closed 拒绝；禁止隐式默认、历史回退、猜测 Profile 或跨版本比较。不同 Profile ID 或 version 产生的摘要永不判等。Profile 演进必须采用增补方式：新版本 MUST 定义为新的带版本 Profile，不得改变既有版本的含义；持久化的去重/审计记录 MUST 按其记录版本继续可验证。验证方 MUST 保留持久化记录所需的各版本支持；若精确记录版本不可用，MUST 拒绝/隔离，不得重新解释记录。

**自包含确定性输入投影规则（`aimba:dedup-semantic-digest:v1`）：**

1. **封闭顶层 JCS 对象与字段路径：** JCS 输入 MUST 为封闭的五键 JSON 对象，精确路径为 `$.profile_id`（字符串 `"aimba:dedup-semantic-digest:v1"`）、`$.profile_version`（整数 `1`）、`$.semantic_content`（从适用 Candidate 契约既有规范化语义载荷投影的封闭对象）、`$.trust_taint`（从 Candidate 契约既有规范化信任/污染属性投影的封闭对象）与 `$.epistemic_qualifiers`（从 Candidate 契约既有规范化认知限定词投影的封闭对象）。排除字段（`required`、`entry_id`、`CompilationPartitionKey` 字段、`source_refs`、`evidence_refs`、`DroppedDuplicate`、不透明 `content_hash` 及 attempt/传输元数据）MUST NOT 出现在任何路径中。
2. **缺失与 `null` 语义：** 全部五个顶层投影路径 MUST 存在且非 `null`；任一必填路径缺失或为 `null` 时，MUST 在分组前确定性 Fail-Closed 拒绝。对于 `$.semantic_content`、`$.trust_taint` 或 `$.epistemic_qualifiers` 内部的可选子字段，除非适用 Candidate 契约明确定义二者等价，否则省略键 MUST 保持缺省，而显式 `null` MUST 序列化为 JSON `null`（因此缺省与显式 `null` 产生不同摘要）。重复 JSON 键、非有限数值（`NaN`、`±Infinity`）及非法 UTF-8 或未配对代理项 MUST 触发 Fail-Closed 拒绝。
3. **数组排序规则：** 有序序列（按 Candidate 契约元素顺序具有语义意义）MUST 保留精确元素顺序。无序集合型数组（如污染标签集合或无序限定词/标签集合）MUST 在序列化前先校验、去重，并按各元素 RFC 8785 JCS UTF-8 字节表示的字典序排序。若数组的排序语义（有序序列 vs 无序集合）未声明或存在歧义，编译 MUST 触发 Fail-Closed 拒绝，严禁猜测。
4. **未知/扩展字段：** 投影 Schema 为严格封闭白名单。任何 `aimba:dedup-semantic-digest:v1` 无法确定性投影的未知、未注册或未映射扩展字段/属性，MUST 在分组前触发确定性 Fail-Closed 拒绝；禁止静默省略、透传或尽力而为的强制转换。
5. **版本绑定与 Fail-Closed 拒绝：** `profile_id` 与 `profile_version` MUST 在持久化摘要元数据、域分离哈希前缀（`UTF8("aimba:dedup-semantic-digest:v1") || 0x00`）与 JCS 对象（`$.profile_id`、`$.profile_version`）三处完全一致。任何不匹配、缺失、未注册或不受支持的 Profile ID/version MUST 在分组前确定性 Fail-Closed 拒绝。

**冻结的叶子级 JCS 键名映射表（`aimba:dedup-semantic-digest:v1`，仅内联投影，不新建外部 Schema 文件）：**

为保证跨独立实现产生字节级一致的摘要，上述三个嵌套投影对象 MUST 严格使用以下封闭白名单 `snake_case` 叶子键名、值类型与规范化规则：

| JCS 路径 | 必填/可选 | 类型与规范化规则 | 缺失 / `null` 与排序规则 |
|---|---|---|---|
| `$.profile_id` | 必填 | UTF-8 字符串，精确字面量 `"aimba:dedup-semantic-digest:v1"` | 必须存在且非 `null`；不匹配则 Fail-Closed 拒绝。 |
| `$.profile_version` | 必填 | JSON 整数，精确字面量 `1` | 必须存在且非 `null`；不匹配则 Fail-Closed 拒绝。 |
| `$.semantic_content` | 必填 | 封闭 JSON 对象（仅允许下述白名单叶子键） | 必须存在且非 `null`；未知叶子键 Fail-Closed 拒绝。 |
| `$.semantic_content.content_kind` | 必填 | UTF-8 NFC 字符串（已注册的候选内容类型枚举） | 必须存在、非空且非 `null`。 |
| `$.semantic_content.canonical_text` | 必填 | UTF-8 NFC 字符串（规范化语义文本；无未配对代理项） | 必须存在且非 `null`（仅在 `content_kind` 允许时可为空串 `""`）。 |
| `$.semantic_content.subject_ref` | 可选 | UTF-8 NFC 字符串（类型化主体标识） | 缺失时省略该键；显式 `null` 序列化为 `null`（与省略区分）。 |
| `$.semantic_content.predicate` | 可选 | UTF-8 NFC 字符串（类型化谓词标识） | 缺失时省略该键；显式 `null` 序列化为 `null`。 |
| `$.semantic_content.object_value` | 可选 | `CanonicalJcsValueV1`：`null \| boolean \| IEEE-754 安全整数范围 [-(2^53-1), 2^53-1] 内的有符号 64 位整数（禁止浮点数） \| UTF-8 NFC 字符串 \| array<CanonicalJcsValueV1> \| object<snake_case ASCII 键 -> CanonicalJcsValueV1>`（最大嵌套深度 `8`） | 缺失时省略该键；显式 `null` 序列化为 `null`；有序序列保留顺序，无序集合去重并按 RFC 8785 JCS UTF-8 字节序排序；未声明数组排序语义、重复键、非 `CanonicalJcsValueV1` 值、非 `snake_case` ASCII 对象键或超过最大嵌套深度均 Fail-Closed 拒绝。 |
| `$.trust_taint` | 必填 | 封闭 JSON 对象（仅允许下述白名单叶子键） | 必须存在且非 `null`；未知叶子键 Fail-Closed 拒绝。 |
| `$.trust_taint.trust_level` | 必填 | UTF-8 NFC 字符串（已注册的信任等级枚举） | 必须存在、非空且非 `null`。 |
| `$.trust_taint.taint_tags` | 必填 | 唯一 UTF-8 NFC 字符串组成的 JSON 数组 | 必须存在且非 `null`（无污染时为 `[]`）；须去重并按 UTF-8 码点（RFC 8785 JCS UTF-8 字节）升序字典序排列。 |
| `$.trust_taint.source_class` | 必填 | UTF-8 NFC 字符串（已注册的来源类别枚举） | 必须存在、非空且非 `null`。 |
| `$.epistemic_qualifiers` | 必填 | 封闭 JSON 对象（仅允许下述白名单叶子键） | 必须存在且非 `null`；未知叶子键 Fail-Closed 拒绝。 |
| `$.epistemic_qualifiers.epistemic_status` | 必填 | UTF-8 NFC 字符串（已注册的认知状态枚举） | 必须存在、非空且非 `null`。 |
| `$.epistemic_qualifiers.confidence_bps` | 必填 | 区间 `0..=10000` 内的 JSON 整数（基点表示，消除浮点漂移） | 必须存在且非 `null`；小数、非整数或越界值 Fail-Closed 拒绝。 |
| `$.epistemic_qualifiers.valid_from_rfc3339_utc` | 可选 | 规范 RFC 3339 UTC 格式的 UTF-8 字符串（`YYYY-MM-DDTHH:MM:SSZ`，或去除末尾零的亚秒格式并强制使用 `Z` 后缀；禁止数字时区偏移） | 缺失时省略该键；显式 `null` 序列化为 `null`；非 UTC 或不可解析时间戳 Fail-Closed 拒绝。 |
| `$.epistemic_qualifiers.valid_until_rfc3339_utc` | 可选 | 规范 RFC 3339 UTC 格式的 UTF-8 字符串（`YYYY-MM-DDTHH:MM:SSZ` / 去除末尾零的亚秒 `Z` 格式） | 缺失时省略该键；显式 `null` 序列化为 `null`；若起止时间均存在且 `valid_until_rfc3339_utc < valid_from_rfc3339_utc`，Fail-Closed 拒绝。 |

**封闭递归值文法（`CanonicalJcsValueV1`）：** 任何类型为 `CanonicalJcsValueV1` 的字段 MUST 严格遵循确定性递归文法 `null | boolean | IEEE-754 安全整数范围 [-(2^53-1), 2^53-1] 内的有符号 64 位整数（禁止浮点数） | UTF-8 NFC 字符串 | array<CanonicalJcsValueV1> | object<snake_case ASCII 键 (^[a-z][a-z0-9_]*$) -> CanonicalJcsValueV1>`，最大嵌套深度为 `8`（根值深度为 `0`）。重复对象键、浮点数或越界数值、非法 UTF-8 或未配对代理项、非 `snake_case` ASCII 对象键、超过最大嵌套深度或任何文法外类型 MUST 在分组前触发确定性 Fail-Closed 拒绝。

本节仅收敛 `04-memory-compiler/decision-change-log.md:434`（`OPEN-REC-02`）中的 Layer-04 规范语义摘要/规范化 Profile 部分。B/H/I 类型化身份与 `Scope` 线协议/线格式序列化仍由 B/H/I 负责并继续在该 OPEN 项下跟踪；本契约不关闭或重新定义这些事项。

以下行为均被禁止：

1. 全局仅凭 `content_hash` 折叠，即使渲染字节完全相同也不例外。
2. 跨租户、跨策略域或跨 `ScopeContext` 合并。
3. 使用 Union-Find、连通分量或任何其他传递闭包，对重叠的“内容相同”与“身份/修订相同”关系分组。
4. 让桥接候选项把两个原本无关的候选项并入同一等价类。
5. 将内容相等视为身份、授权、作用域或修订相等的证明。

**桥接反例：** A 与 B 的内容哈希相同；B 与 C 的身份/修订相同；A 与 C 不具备任何相同关系。A MUST NOT 与 C 合并。B 的存在不会创建传递等价关系。实现 MUST 使用完整分区键精确分组，而非图连通性。

## 4. 确定性代表元选择

在一个精确重复组内，必须严格按以下顺序选择代表元：

1. `required: true` MUST 优先于 `required: false`。必选候选项绝不可在 `trim_to_budget` 前被静默丢弃。
2. 修订冲突 MUST NOT 由内容哈希或条目排序解决。去重阶段保留不同修订；随后由 `invalidate_superseded` 选择权威最高修订，且 MUST NOT 允许低修订或内容哈希覆盖高修订。
3. 若必选状态和修订相同，则以稳定 `entry_id` 字典序最小者作为确定性平局裁决。
4. 任何剩余精确平局都必须使用已记录的稳定类型字段顺序解决；迭代顺序、哈希表顺序、时钟时间或模型输出顺序均无效。

预算裁剪只能发生在分区、重复代表元选择和权威 supersession 之后。`trim_to_budget` MUST 保留每一个存活的 `required: true` 候选项，即使必选项总量超过预算；此时必须报告 `required_overflow`，不得静默删除必选项。可选项才可按声明的预算策略丢弃。

### 修订淘汰命名空间（与重复相等判定分离）

`invalidate_superseded` 的修订比较 MUST 严格按 `(tenant_id, policy_domain, canonical_scope_set, identity_key)` 分组。`canonical_scope_set` MUST 仅从可信且已验证的 `ScopeContext` 派生；MUST NOT 从候选文本或调用方展示数据推断。仅允许在四字段完全相同的修订淘汰组内比较 `revision`。其他 tenant、policy_domain 或 canonical scope set 中的更高修订 MUST NOT 使本候选失效、替换本候选或对其产生影响。该四字段分组键不同于包含 `revision`、用于编译期重复分区的五字段 `CompilationPartitionKey`。

## 5. 无损重复谱系

代表元 MUST 保留精确重复组内所有 `source_refs` 与 `evidence_refs` 的集合并集，不删除来源，也不改变所引用记录。每个非代表元 MUST 产生一条 `DroppedDuplicate` 审计记录，至少包含原候选引用、`kept_entry_id`、分区键摘要、重复原因及原始来源/证据引用。审计记录只追加，并按 `entry_id` 确定性排序。

重复项不得从审计历史中抹除。任何合并都不得丢弃 `required`、修订、信任/污染标记、认知限定词、来源引用、证据引用或折叠原因。如果现有回执结构无法承载这些谱系，操作 MUST 失败闭锁或将其保存在显式关联的审计记录中；禁止静默丢失。

## 6. 正向与负向一致性测试向量

| ID | 输入 | 必须结果 |
|---|---|---|
| P-01 | 完整分区键和语义内容相同，仅 `required` 分别为 `false` 与 `true` | 两者摘要完全相同并进入同一重复组；`required: true` 胜出；可选项保留完整谱系并产生 `DroppedDuplicate` 记录。 |
| P-02 | 完整分区键和摘要相同，双方均必选、entry ID 不同 | 字典序最小 `entry_id` 胜出；保留全部来源。 |
| P-03 | 租户/策略/作用域/身份相同但修订不同 | 不在去重阶段合并；由 `invalidate_superseded` 选择权威最高修订。 |
| P-04 | 精确重复组具有不同来源/证据引用 | 代表元保留确定性并集；每个丢弃项均有 `DroppedDuplicate` 记录。 |
| P-05 | 必选项超过预算 | 所有存活必选项均保留；`required_overflow=true`；只允许裁剪可选项。 |
| N-01 | 内容哈希相同但 `tenant_id` 不同 | 分开保留；禁止全局内容折叠。 |
| N-02 | 内容哈希相同但 `policy_domain` 不同 | 分开保留。 |
| N-03 | 内容哈希相同但已验证的 `canonical_scope_set` 不同 | 分开保留。 |
| N-04 | A-B 内容相同；B-C 身份/修订相同；A-C 无关 | A 与 C 保持分离；禁止 Union-Find 桥接或传递闭包。 |
| N-05 | 完整分区键相同但语义摘要不同 | 冲突/拒绝；不得按 entry ID 或哈希静默择一。 |
| N-06 | 缺失 tenant 或 policy domain | 分组前拒绝；不使用默认命名空间。 |
| N-07 | `ScopeContext` 缺失、格式错误、过期或不可信 | 分组前拒绝；模型抽取文本不得修复。 |
| N-08 | 完整分区键和语义内容相同，必选项的 entry ID 大于可选重复项 | `required` 与 `entry_id` 均不参与摘要；两者摘要相同，必选项仍胜出，可选项保留完整谱系并产生 `DroppedDuplicate` 记录。 |
| N-09 | 权威高修订的 entry ID 更大或内容哈希不同 | 高修订不得被低修订或内容哈希替代。 |
| N-10 | 某重复项被折叠 | 来源/证据谱系与 `DroppedDuplicate` 记录仍可访问。 |
| N-11 | `identity_key` 相同、`tenant_id` 不同且修订不同 | 分别保留；修订比较按租户隔离；双方不得相互淘汰。 |
| N-12 | `identity_key` 相同、`policy_domain` 不同且修订不同 | 分别保留；修订比较按策略域隔离；双方不得相互淘汰。 |
| N-13 | `identity_key` 相同、可信 `canonical_scope_set` 不同且修订不同 | 分别保留；修订比较按规范作用域集合隔离；双方不得相互淘汰。 |
| N-14 | 摘要 Profile ID/version 缺失、未注册、不受支持，或持久化元数据、哈希前缀与 JCS `$.profile_id`/`$.profile_version` 不一致 | 分组前确定性 Fail-Closed 拒绝；禁止默认 Profile、历史回退或猜测。 |
| N-15 | 相同语义载荷在两个不同摘要 Profile ID 或版本下计算或持久化 | 摘要永不判等；拒绝/隔离跨版本比较，不得重新解释。 |
| N-16 | 必填投影路径缺失或为 `null`；或同一可选子字段在一个候选中省略、在另一候选中为显式 `null`（且契约未声明等价） | 必填路径缺失/`null` 触发 Fail-Closed 拒绝；省略与显式 `null` 产生不同摘要，在同分区键下触发冲突而非合并。 |
| N-17 | 无序集合型数组元素乱序 vs 有序序列元素乱序 vs 数组排序语义歧义 | 无序集合经 JCS 字节序去重排序后摘要一致；有序序列产生不同摘要（冲突）；排序语义歧义触发 Fail-Closed 拒绝。 |
| N-18 | 候选语义输入包含未知、未注册或未映射的扩展字段 | 分组前确定性 Fail-Closed 拒绝；严禁静默丢弃或透传。 |

## 7. Fail-closed 决策表

| 条件 | 决策 |
|---|---|
| `tenant_id` 缺失或不可信 | 去重前拒绝。 |
| `policy_domain` 缺失或不可信 | 去重前拒绝。 |
| `ScopeContext` 缺失、未验证、过期或不可信 | 去重前拒绝。 |
| 规范作用域编码有歧义或不受支持 | 拒绝；不得替换为展示文本。 |
| 分区键相同但语义摘要不同 | 冲突；保留输入并给出确定性拒绝。 |
| 修订权威不可用或有歧义 | 拒绝 supersession；绝不按内容哈希选择。 |
| 无法保留谱系 | 拒绝或隔离；不得静默丢失来源。 |
| 摘要 Profile ID/version 缺失、未注册、不受支持，或元数据/前缀/JCS 三处不一致 | 分组前拒绝或隔离；禁止默认、回退或跨版本比较。 |
| 必填摘要投影路径缺失/`null`、存在未知扩展字段或数组排序语义歧义 | 分组前 Fail-Closed 拒绝；严禁静默省略、强转或猜测排序。 |

## 8. 复杂度与七问工程门禁

预期简化为一个类型化分区键、一条精确相等规则、一个代表元比较器和一份谱系回执。移除成对图边、Union-Find 状态、传递闭包推理、全局哈希等价关系及含糊回退路径。按键分组可用有序映射以 O(n log n) 确定性实现，替代全量两两关系与图闭包。此处是契约级复杂度目标，不是对当前运行时测量的声明。

任何实现被接受前，必须回答以下七问：

1. **边界：** 每个候选项是否先按完整可信元组分区，再执行任何相等性比较？
2. **权威：** tenant、policy、scope 是否来自认证/验证上下文，而非模型文本？
3. **状态：** 重复选择、修订 supersession 和预算裁剪是否分阶段且顺序正确？
4. **Fail-closed：** 每个缺失/含糊的分区或修订输入是否无回退地拒绝？
5. **保留：** required 标记、来源/证据引用、taint 与被丢弃候选谱系是否无损？
6. **确定性/并发：** 相同输入是否无论迭代顺序都产生相同代表元，并且并发编译不会扩大等价关系？
7. **净复杂度：** 变更是否移除一种关系/状态/回退，而不是增加第二套注册表、图、缓存或策略引擎？

## 9. 当前实现实证映射（只读）

| 实证 | 当前实现观察 | 契约差距 |
|---|---|---|
| `crates/memory-compiler/src/pipeline.rs:9-14` | `CompilableCandidate` 有 `identity_key`、`revision`、`required`，没有 tenant、policy-domain 或 canonical-scope 分区字段。 | 此边界无法强制完整分区键。 |
| `crates/memory-compiler/src/pipeline.rs:157-215` | `deduplicate` 在 `same_content || same_identity_revision` 时合并候选。 | 全局内容相等会跨命名空间边界。 |
| `crates/memory-compiler/src/pipeline.rs:134-155,183-187` | 计算 Union-Find 根节点及连通分组。 | 重叠关系会产生传递桥接合并。 |
| `crates/memory-compiler/src/pipeline.rs:193-207` | 按 entry ID 排序后首项胜出，其余成为 `DroppedDuplicate`。 | 代表元选择未考虑 required 和修订权威。 |
| `crates/memory-compiler/src/pipeline.rs:280-310` | 预算裁剪在候选进入该函数后保留 required。 | 更早的去重阶段可能已删除必选项。 |
| `crates/memory-compiler/src/pipeline.rs:359-373` | 流程顺序为 deduplicate、invalidate superseded、trim。 | required/修订感知的代表元选择必须在后续阶段之前完成。 |
| `crates/memory-compiler/src/pipeline.rs:223-253` | `invalidate_superseded` 使用仅以 `identity_key` 为键的 `BTreeMap<String, usize>` 分组，并在该组内比较修订。 | 共享 identity 的不同租户、策略域和规范作用域可能被错误地相互淘汰。 |
| `crates/memory-context/src/lib.rs:71-86` | `ContextCandidate` 有 `scope_refs`、`source_refs`、`evidence_refs`、`content_hash`，但没有 tenant 或 policy-domain 字段。 | 编译器契约必须要求可信分区上下文，不能从模型抽取内容推导。 |

引用的 Rust 文件仅作为证据。本工作修改 `crates/**` 文件数为 **零**；实现整改须由独立授权工作项完成。

## 10. 验收与非目标

验收要求完整分区元组、可信作用域派生、禁止合并规则、代表元优先级、无损谱系、§6 全部测试向量，以及零未解决权威冲突；同时要求双语镜像和相对链接通过结构校验。

非目标：Rust 实现、crate 拓扑变更、全局内容寻址存储策略、模型提示词变更、检索排序、存储 Schema，以及修改已占用的 README/decision-log 文件。历史实现行为不构成规范豁免。
