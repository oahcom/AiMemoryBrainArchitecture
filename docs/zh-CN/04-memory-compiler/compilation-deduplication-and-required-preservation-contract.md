---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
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
- Source revision: 6ea7d6cea49ffc2c99b059080b0d7a779509c7dc

- 契约 ID：`MC-DEDUP-001`（v1.0.0）| Layer-04 编译期候选去重、分区隔离、代表元选择与重复谱系（Context 预算裁剪前）的唯一 Normative SSOT。本契约不定义 Canonical Memory 身份、Runtime 检索或持久化事务；Owner 批准与运行时符合性属于独立门禁。

## 1. 权威与优先级
本文是编译期候选去重的唯一规范性权威（Normative SSOT，统一收敛 Issue `#3250` 并替代 `04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md`），与 `04-memory-compiler/decision-change-log.md`（不推导全局内容去重规则）保持一致，并优先于存在冲突的历史表述。`04-memory-compiler/README.md` 中的阅读指南登记不构成行为批准。载荷字节相等绝不证明租户、策略域、作用域、身份、修订版本或权威相同。

## 2. 单一可信分区键
每个候选条目 MUST 被分配唯一一个带类型分区键：`CompilationPartitionKey = (tenant_id, policy_domain, canonical_scope_set, identity_key, revision)`。
| 组成字段 | 必需来源 | 规范化规则 |
|---|---|---|
| `tenant_id` | 经认证的可信租户上下文 | 稳定带类型租户标识；严禁从模型文本抽取。 |
| `policy_domain` | 可信策略/授权上下文 | 稳定已注册策略域标识；禁止显示名回退。 |
| `canonical_scope_set` | 仅限经校验的 `ScopeContext` | 带类型作用域引用集合：校验、去重、按规范编码排序并无歧义序列化。 |
| `identity_key` | 经校验的编译器身份输入 | 精确带类型身份键；不得用内容哈希或模型推断作用域替代。 |
| `revision` | 权威修订元数据 | 精确非负修订值；禁止内容哈希替代。 |
`canonical_scope_set` MUST 仅源自经授权且通过校验的可信 `ScopeContext`；模型输出、提示文本或调用方标签 MUST NOT 构造或放宽作用域集合。分区编码 MUST 版本化、带类型、确定性且带长度前缀。缺失或不可信的 `tenant_id`、`policy_domain` 或 `ScopeContext` MUST 在去重前 Fail-Closed 拒绝编译（禁止默认租户、空作用域或尽力回退）。

## 3. 相等性、规范摘要 Profile 与禁止合并策略
仅当候选条目具有完全一致的五元组 `CompilationPartitionKey` 且规范语义摘要相同时，方可形成重复组。同键不同摘要属于冲突，须显式拒绝或隔离。不同修订版本不得参与去重合并，须交由 `invalidate_superseded`（§4）处理。

### 3.1 规范语义摘要 Profile（`aimba:dedup-semantic-digest:v1`）
Layer-04 是编译期语义摘要 Profile `aimba:dedup-semantic-digest:v1`（版本 `1`）的唯一规范权威，仅管辖 Layer-04 去重载荷（仅关闭 `decision-change-log.md` 中 `OPEN-REC-02` 的 Layer-04 摘要/规范化部分；B/H/I 线协议序列化仍归 B/H/I 所有）。规范化 MUST 采用 RFC 8785 JCS 并编码为 UTF-8 字节；摘要 MUST 为小写十六进制 `SHA-256(UTF8("aimba:dedup-semantic-digest:v1") || 0x00 || canonical_bytes)`。
封闭五键顶层 JCS 对象 MUST 仅包含 `$.profile_id`、`$.profile_version`、`$.semantic_content`、`$.trust_taint` 与 `$.epistemic_qualifiers`，且 MUST NOT 包含 `required`、`entry_id`、分区键字段、`source_refs`、`evidence_refs`、`DroppedDuplicate`、不透明 `content_hash` 或传输元数据（从而确保 `required: true` 与 `required: false` 的重复候选产生完全一致的摘要）。五个顶层键 MUST 全部存在且非 `null`；省略的可选叶子键保持缺省，显式 `null` 序列化为 `null`（摘要不同）。有序序列 MUST 保持原序；无序集合 MUST 去重并按 RFC 8785 JCS UTF-8 字节序排序；排序语义不明、未知/扩展键、重复键、非有限数、非法 UTF-8 或缺失/失配/不支持的 Profile 元数据 MUST 在分组前 Fail-Closed 拒绝。不同 Profile ID/版本产生的摘要 MUST NOT 判等；演进须为增量式，校验器 MUST 保留历史记录所需版本，否则拒绝/隔离。
| JCS 路径 | 必填性 | 类型与规范化规则 | 缺失 / `null` 与排序规则 |
|---|---|---|---|
| `$.profile_id` | 必填 | UTF-8 字面量 `"aimba:dedup-semantic-digest:v1"` | 必须存在且非 `null`；须与哈希前缀和元数据一致。 |
| `$.profile_version` | 必填 | JSON 整数 `1` | 必须存在且非 `null`；失配即 Fail-Closed 拒绝。 |
| `$.semantic_content` | 必填 | 封闭对象（仅允许下述白名单叶子键） | 必须存在且非 `null`；未知键 Fail-Closed 拒绝。 |
| `$.semantic_content.content_kind` | 必填 | UTF-8 NFC 字符串（已注册枚举） | 必须存在、非空且非 `null`。 |
| `$.semantic_content.canonical_text` | 必填 | UTF-8 NFC 字符串（无孤立代理项） | 必须存在且非 `null`（仅 `content_kind` 允许时可为 `""`）。 |
| `$.semantic_content.subject_ref` | 可选 | UTF-8 NFC 字符串（带类型主体标识） | 缺省则省略键；显式 `null` 序列化为 `null`。 |
| `$.semantic_content.predicate` | 可选 | UTF-8 NFC 字符串（带类型谓词标识） | 缺省则省略键；显式 `null` 序列化为 `null`。 |
| `$.semantic_content.object_value` | 可选 | `CanonicalJcsValueV1`（最大深度 `8`） | 缺省则省略；显式 `null` 序列化为 `null`；严守数组与文法规则。 |
| `$.trust_taint` | 必填 | 封闭对象（仅允许下述白名单叶子键） | 必须存在且非 `null`；未知键 Fail-Closed 拒绝。 |
| `$.trust_taint.trust_level` | 必填 | UTF-8 NFC 字符串（已注册枚举） | 必须存在、非空且非 `null`。 |
| `$.trust_taint.taint_tags` | 必填 | 唯一 UTF-8 NFC 字符串数组 | 必须存在且非 `null`（无污点为 `[]`）；去重并按 JCS 字节序升序排列。 |
| `$.trust_taint.source_class` | 必填 | UTF-8 NFC 字符串（已注册枚举） | 必须存在、非空且非 `null`。 |
| `$.epistemic_qualifiers` | 必填 | 封闭对象（仅允许下述白名单叶子键） | 必须存在且非 `null`；未知键 Fail-Closed 拒绝。 |
| `$.epistemic_qualifiers.epistemic_status` | 必填 | UTF-8 NFC 字符串（已注册枚举） | 必须存在、非空且非 `null`。 |
| `$.epistemic_qualifiers.confidence_bps` | 必填 | JSON 整数 `0..=10000`（基点） | 必须存在且非 `null`；小数或越界值 Fail-Closed 拒绝。 |
| `$.epistemic_qualifiers.valid_from_rfc3339_utc` | 可选 | 规范 RFC 3339 UTC（`...Z`，裁剪小数尾零） | 缺省则省略；显式 `null` -> `null`；非 UTC 时间 Fail-Closed 拒绝。 |
| `$.epistemic_qualifiers.valid_until_rfc3339_utc` | 可选 | 规范 RFC 3339 UTC（`...Z`，裁剪小数尾零） | 缺省则省略；`valid_until < valid_from` 时 Fail-Closed 拒绝。 |
**封闭递归值文法（`CanonicalJcsValueV1`）：** `null | boolean | IEEE-754 安全范围 [-(2^53-1), 2^53-1] 内有符号 64 位整数（禁用浮点数）| UTF-8 NFC 字符串 | array<CanonicalJcsValueV1> | object<snake_case ASCII 键 (^[a-z][a-z0-9_]*$) -> CanonicalJcsValueV1>`，最大嵌套深度 `8`（根值深度 `0`）。任何违规 MUST 在分组前 Fail-Closed 拒绝。
**禁止策略：**（1）仅按全局 `content_hash` 折叠；（2）跨租户/策略域/作用域合并；（3）Union-Find 或传递闭包分组；（4）桥接等价污染（反例：A-B 同内容、B-C 同身份与修订、A-C 无关联 -> A MUST NOT 与 C 合并）；（5）将内容相等视为身份/作用域/修订相等证明。

## 4. 确定性代表元选择与修订淘汰隔离
在单一精确重复组内：（1）`required: true` MUST 胜出 `required: false`；（2）不同修订保持分离并交由 `invalidate_superseded`，后者 MUST 保留权威最高修订；（3）required 与修订相同时，按字典序最小稳定 `entry_id` 裁决；（4）残余平局按文档化带类型字段顺序裁决（禁用迭代/哈希/时钟/模型输出顺序）。`trim_to_budget` 在去重与修订淘汰之后执行，MUST 保留所有存活 `required: true` 条目并在超预算时报告 `required_overflow`，严禁静默丢弃必选项。
**修订淘汰命名空间：** `invalidate_superseded` MUST 严格按源自可信 `ScopeContext` 的四元组 `(tenant_id, policy_domain, canonical_scope_set, identity_key)` 分组；其他租户、策略域或规范作用域的更高修订 MUST NOT 淘汰当前候选。

## 5. 无损重复谱系
代表元 MUST 保留精确重复组内全部 `source_refs` 与 `evidence_refs` 的确定性并集。每个被折叠候选 MUST 生成按 `entry_id` 排序的仅追加 `DroppedDuplicate` 审计记录，包含原候选引用、`kept_entry_id`、分区键摘要、去重原因及原始来源/证据引用。若无法保存谱系，编译 MUST Fail-Closed 拒绝或写入显式关联审计记录，禁止静默丢弃。

## 6. 一致性向量与 Fail-Closed 决策表
| 编号 | 场景 / 条件 | 必需决策 |
|---|---|---|
| P-01/P-02 | 同完整分区与摘要；`required: false` 对 `true`（P-01）或均为必选但 `entry_id` 不同（P-02） | 归入同组；`required: true` 胜出（P-01），否则最小 `entry_id` 胜出（P-02）；保留无损 `DroppedDuplicate` 谱系。 |
| P-03/P-04/P-05 | 不同修订（P-03）；不同引用集（P-04）；必选项超预算（P-05） | 不做去重合并转交 `invalidate_superseded`（P-03）；并集与审计（P-04）；保留必选并报 `required_overflow=true`（P-05）。 |
| N-01..N-03 | 同内容哈希但 `tenant_id`（N-01）、`policy_domain`（N-02）或 `canonical_scope_set`（N-03）不同 | 严格保持分离；禁止跨命名空间折叠。 |
| N-04/N-05 | 桥接 A-B 同内容且 B-C 同身份修订（N-04）；同完整键但摘要不同（N-05） | A 与 C 分离、禁用 Union-Find（N-04）；确定性冲突拒绝或隔离（N-05）。 |
| N-06/N-07 | 缺失或不可信租户/策略域（N-06）或 `ScopeContext`（N-07） | 分组前 Fail-Closed 拒绝；禁止默认命名空间或模型文本修复。 |
| N-08/N-09/N-10 | 必选项 `entry_id` 更大（N-08）；高修订 `entry_id` 更大或哈希不同（N-09）；重复项被移除（N-10） | 必选项胜出（N-08）；保留高修订（N-09）；完整保留谱系与 `DroppedDuplicate`（N-10）。 |
| N-11..N-13 | 同 `identity_key` 不同修订但跨租户（N-11）、跨策略域（N-12）或跨作用域（N-13） | 均予保留；四元组淘汰隔离防止跨边界互相覆盖。 |
| N-14/N-15 | 缺失/未注册/失配摘要 Profile（N-14）；跨版本摘要比较（N-15） | 分组前 Fail-Closed 拒绝/隔离；禁止回退或跨版本判等。 |
| N-16..N-18 | 必填路径缺失/`null` 或可选键省略对显式 `null`（N-16）；集合对序列/语义不明数组（N-17）；未知扩展键（N-18） | 必填缺失/`null`、语义不明数组或未知键 Fail-Closed 拒绝；省略与 `null` 及重排序列摘要不同；无序集合规范化一致。 |
**Fail-Closed 矩阵：** 任何缺失/不可信的 `tenant_id`、`policy_domain` 或 `ScopeContext`、歧义作用域编码、同键摘要冲突、修订权威不可用、谱系不可保存、Profile 失配/不可用或封闭 Schema 违规 MUST 在分组前确定性拒绝或隔离，严禁回退。

## 7. 复杂度、七问工程门禁、纯架构符合性边界与非目标
键值分组目标为确定性 `O(n log n)` 有序分组，彻底移除 Union-Find 状态、传递图闭包与全局哈希折叠。验收须逐一核验：（1）完整可信分区边界；（2）经认证/校验权威来源；（3）去重 -> 修订淘汰 -> 预算裁剪严格分相；（4）缺失/歧义输入全量 Fail-Closed；（5）`required` 与谱系无损保留；（6）顺序无关确定性；（7）净复杂度下降且无次级注册表或回退引擎。
**纯架构符合性边界：** 任何在候选分区中遗漏租户/策略域/作用域、依赖全局内容哈希或传递 Union-Find 图合并、在 `required`/修订权威前仅按 `entry_id` 选代表元、或仅按 `identity_key` 执行修订淘汰的实现，均违反 `MC-DEDUP-001`，须通过独立授权的实现工作项整改。
**非目标：** 实现代码变更、全局内容寻址存储策略、提示词设计、检索排序、物理存储布局或修改已占用的历史文件。
