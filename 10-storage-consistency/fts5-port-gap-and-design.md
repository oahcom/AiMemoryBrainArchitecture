---
document_metadata:
  domain: consistency-recovery
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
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
      last_verification_note: "Candidate gap analysis and minimal Port design only; no backend conformance, crash-recovery or erasure evidence is claimed."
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
    canonical_status: Candidate
    canonical_scope: "FTS5 admission gap analysis and minimal memory-storage retrieval Port design candidate"
    canonical_scope_id: "consistency-recovery/fts5-port-gap-and-design"
    canonical_scope_keywords:
      - fts5
      - external-content-index
      - retrieval-port
      - forget-erasure
      - storage-consistency
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

CANDIDATE 架构评审稿

**状态：** CANDIDATE
**取证基线：** `origin/main = 91c1645bfc`
**取证日期：** 2026-12-02
**适用范围：** `memory-storage` 公开 Port、SQLite FTS5 检索投影、Forget 擦除一致性及 FTS5 架构准入。
**实现约束：** 本设计不修改 `crates/`，不提供 Rust 实现补丁，不宣称任何尚未满足的验收项已经 PASS。

**证据标记**

| 标记 | 含义 |
|---|---|
| 实测 | 已由本轮提供的仓库事实直接确认 |
| 推断 | 根据实测事实得出的架构判断或目标设计 |
| 待校准 | 尚无实测数据，必须通过后续实验确认 |
| UNVERIFIABLE | 当前证据不足以判断验收项通过 |

---

## 1. 评审结论与设计边界

### 1.1 总体结论

FTS5 = TO_VALIDATE

**实测结论：** 当前 FTS5 已具有 SQLite 内部检索实现、watermark、Strict/NonStrict 一致性模式、scope 过滤和 Fence 抑制逻辑，但尚未形成可由 `memory-storage` 消费的公开检索 Port。

当前存在三个独立的架构阻塞：

1. **Port 缺失：** `MemoryStorage` 是 `memory-storage` 唯一公开 Storage trait，没有检索或索引接口。当前 CLI 直接调用 `SqliteMemoryStorage` 的具体方法。
2. **索引形态不符合准入裁决：** 当前 `memories_fts` 是自带内容的独立 FTS5 虚表，没有 `content=`、`content_rowid=`，索引中重复保存 claims JSON。
3. **Forget 物理擦除未闭环：** Forget 只通过检索谓词抑制结果，没有单条 FTS5 索引删除路径。重建时的全表 DELETE 不能证明单条 Forget 的物理擦除一致性。

因此：

- 现有 `fts5.rs` 单元测试不能代替整个后端的 SC-04..18 证据。
- 当前索引实现不能直接认定满足 Owner 对 external-content index 的要求。
- 当前逻辑不可见不能等同于物理擦除完成。
- 新增 Port 是架构补齐，不是 FTS5 自动升格的授权。
- TAB-G1..G5 当前已有 CLOSED 记录，但新增 Port 的设计与接受仍须遵守既有冻结责任边界。

### 1.2 Owner 裁决是本设计的上位约束

**实测：**

Owner 对 FTS5 的原始裁决为：

> FTS5 remains an external-content index candidate and may be merged with concurrent tests.

FTS5 自动从 `TO_VALIDATE` 升格为 `DECIDED`，必须同时满足：

1. SC-04..18 全部通过。
2. TAB-G1..G5 全部通过。
3. Forget-erasure consistency 通过。

三个条件是 AND 关系，不是任选关系。

**裁决解释：**

- SC-04..18 的通过不能替代 external-content 形态要求。
- TAB-G1..G5 的文档冻结不能替代运行时一致性证据。
- FTS5 单元测试通过不能替代 Forget 物理擦除证明。
- 即使某个子项已经 CLOSED，也不能把整个 SC 区间声明为 PASS。
- 任一必要条件失败或 UNVERIFIABLE，FTS5 均保持 `TO_VALIDATE`。

### 1.3 设计边界

本设计只定义：

- `memory-storage` 应新增的公开 Port。
- SQLite FTS5 实现应满足的外部内容索引语义。
- 索引增量维护、重建和 watermark 语义。
- Scope、Fence、Forget 和分区隔离约束。
- 调用方如何消费抽象 Port。
- 测试和验收证据如何归属。
- 自动升格所需的机器判据。

本设计不定义：

- D 的 Fence/Cursor 签发权变更。
- I 的 PermissionEpoch 权威性变更。
- E 的编译接受权变更。
- G 的 ContextVersion、Delivery、Applied 权威性变更。
- 跨资源事务的替代协议。
- 对当前 `crates/` 的直接修改。
- 未经测量的性能或物理页回收承诺。

**硬约束：D 仍是唯一逻辑 Fence/Cursor 签发者。** FTS5 watermark 只能记录已应用的权威游标，不能自行生成或推进逻辑 Fence。

---

## 2. Port 差距表

以下均以本轮提供的基线事实为依据。

| 能力 | `fts5.rs` 现状 | `memory-storage` 公开 Port 现状 | 缺口 | 补齐方式 |
|---|---|---|---|---|
| Schema 初始化 | 有 `init_fts5_schema(&Connection)` | 无索引 Schema 方法 | SQLite 专属初始化能力未进入 Port 生命周期契约 | 新增索引初始化方法，规定幂等性、Schema 版本和失败语义 |
| 单条索引写入 | 有 `upsert_fts5_entry`，实际是纯 INSERT | 无索引写入方法 | 名称与实际语义不一致；重复写入可能产生重复记录 | 新增按外部内容表 rowid 定址的幂等投影写入 |
| 增量索引维护 | 有单条写入与 watermark 推进 | 无增量投影方法 | 无法通过抽象 Port 表达已应用游标 | 新增增量应用方法，输入权威游标和投影变更 |
| 全量重建 | 有 `rebuild_fts5_index`，全表 DELETE 后扫描 memories | 无重建方法 | 重建不可由通用消费者调用；全表清空扩大并发风险 | 新增按 partition 重建方法，明确快照与切换边界 |
| Watermark 读取 | 有 `fts5_watermark` | 无 | 调用方无法通过 Port 判断索引进度 | 新增 watermark 查询方法 |
| Watermark 写入 | 有 `advance_fts5_watermark` | 无 | 无公开的游标推进协议 | 新增受约束的推进方法 |
| Watermark 防回滚 | generation、canonical cursor 有反回滚检查 | 无 | 防回滚语义无法由 Port 契约保证 | 将 generation、canonical cursor、lifecycle cursor、schema version 纳入公开契约 |
| Strict 检索 | 缺失或 Schema 不符时返回 `StaleVersion` | 无 | 无通用检索入口 | 新增带一致性模式的检索方法 |
| NonStrict 检索 | 可继续检索并标记 `Partial` | 无 | 部分结果语义不可跨实现消费 | 将 completeness 纳入响应类型 |
| Scope 过滤 | SQL LIMIT 前过滤；应用层二次兜底 | 无检索 Port | 安全过滤规则未进入公开契约 | 规定 SQL 前置过滤、LIMIT 前过滤和应用层兜底 |
| Fence 过滤 | Memory/Version 两类 Fence 均有 SQL 和应用层检查 | `MemoryStorage` 有 Forget，但没有索引联动 | Forget 与索引生命周期未绑定 | 将 Forget 后的投影失效及擦除义务纳入 Port 契约 |
| Forget 一致性 | 单条 Forget 后 FTS 内容仍物理存在 | Forget 返回原 fence sequence | 只保证逻辑抑制，不能保证索引物理删除 | 增加删除投影语义，并建立 Forget 原子性或可恢复交接协议 |
| 分区隔离 | 请求、watermark 有 `partition_id` | 无索引分区概念 | 分区隔离不是通用契约 | 每个 Port 方法显式绑定 partition |
| 错误语义 | SQLite 方法使用现有存储错误体系 | 有 13 个 `StorageError` 变体 | 索引不可用、索引滞后、部分结果等语义没有明确区分 | 优先复用既有变体；确有必要时新增专用错误变体 |
| 事务边界 | 单条写入使用 Immediate；重建单事务删除和重建，随后另行推进 watermark | 现有 MemoryStorage 有提交和发布方法，无索引事务契约 | 投影数据与 watermark 不保证同一提交边界 | 增量应用和 watermark 必须同一事务；重建采用原子切换 |
| 外部内容绑定 | 无 `content=`、无 `content_rowid=` | 无索引形态约束 | 违反 external-content 准入形态 | 改为绑定 canonical 内容表的 external-content FTS5 |
| 内容真值 | FTS5 自身存储 claims JSON | Memory/Version 是现有存储数据对象 | 存在重复内容真值和残留风险 | 消除重复内容存储，以 Memory/Version 表为唯一真值 |
| 可消费性 | 公开方法挂在 `SqliteMemoryStorage` 上 | 只有 `MemoryStorage` trait | CLI 直接依赖 SQLite 具体类型 | 新增独立 `MemorySearchPort`，由 SQLite 实现 |
| 自动升格证据 | 27 个 FTS5 单元测试 | 无统一验收接口 | 单元测试名称与后端 SC 编号冲突 | 分离索引专项测试与后端 SC 证据；建立独立 Gate 清单 |

### 2.1 对现有实现的具体判定

**实测：**

- 当前 `upsert_fts5_entry` 实际没有 UPSERT 语义。
- 当前 rebuild 只有一次全表 `DELETE FROM memories_fts`。
- 当前 watermark 推进发生在 rebuild 提交之后。
- 当前 search 在 SQL 和应用层分别执行过滤。
- 当前 CLI 是唯一已知消费者。
- `memory-context` 和 `memory-compiler` 没有 FTS5 或检索 Port 消费记录。

**推断：**

现有实现可以作为 SQLite 适配器的功能原型，但不能视为已经完成的跨模块 Port。

---

## 3. 最小 Port 设计

### 3.1 Trait 命名与边界

**目标新增公开 trait：`MemorySearchPort`。**

选择独立 trait，而不是将检索方法直接塞入现有 `MemoryStorage`，原因如下：

1. `MemoryStorage` 当前承担 Memory 生命周期、版本提交、发布、Forget 和变更读取等存储能力。
2. FTS5 是可重建的派生检索投影，不是 Memory 的权威存储。
3. 检索索引可能滞后、失效、重建或暂时不可用，其生命周期与 Memory 提交不同。
4. 独立 trait 能够防止把 SQLite FTS5 特定能力误认为所有 Storage backend 的强制能力。
5. 后续非 FTS5 检索实现可以遵守同一检索契约。

**推断：** `SqliteMemoryStorage` 可以同时实现 `MemoryStorage` 和 `MemorySearchPort`，但这不意味着两个 Port 的事务和权威性相同。

### 3.2 公开值类型

建议新增以下公开值类型：

| 类型 | 目标字段/语义 | 约束 |
|---|---|---|
| `SearchIndexWatermark` | partition、generation、applied canonical cursor、applied lifecycle cursor、schema version | 只记录已应用位置，不签发权威游标 |
| `SearchConsistencyMode` | Strict、NonStrict | 对应现有两个一致性模式 |
| `SearchCompleteness` | Complete、Partial | 明确响应是否完整 |
| `MemorySearchRequest` | partition、query、limit、consistency | 必须包含明确的授权 Scope 输入 |
| `MemorySearchHit` | memory ID、version ID、匹配内容的读取结果或内容引用 | 内容来自 canonical 表，不以 FTS 自有内容作为真值 |
| `MemorySearchResponse` | hits、completeness、applied watermark | 返回检索结果及其索引进度 |
| `SearchProjectionChange` | 投影操作类型、Memory/Version 标识、rowid 或稳定映射标识、权威变更游标 | 必须能幂等重放 |
| `SearchRebuildRequest` | partition、目标 canonical cursor、目标 lifecycle cursor | 绑定一致的权威快照 |
| `SearchIndexStatus` | watermark、schema compatibility、可服务状态 | 供 Strict 判定和运维检查使用 |

**待校准：** `memory_id`、`version_id` 与 canonical 表 rowid 的实际映射，以及当前 memories/versions 表结构是否适合直接作为 FTS5 external-content 表，尚未在提供的事实中给出。因此，不能把 `rowid` 映射具体字段写成已存在的仓库事实。

### 3.3 方法契约

下表描述目标方法签名的参数和返回语义，不是 Rust 实现代码。

| 方法 | 参数语义 | 返回语义 | 必须保证 |
|---|---|---|---|
| `initialize_search_index` | Schema 版本、索引配置 | 初始化结果 | 幂等；不能覆盖已有权威数据；Schema 不兼容必须失败关闭 |
| `apply_search_projection` | partition、投影变更集合、权威 cursor、lifecycle cursor | 新 watermark | 变更与 watermark 在同一个 Immediate 事务提交 |
| `rebuild_search_index` | partition、canonical cursor、lifecycle cursor | 重建后的 watermark | 只能使用同一权威快照；不得暴露半成品索引 |
| `read_search_watermark` | partition | `Option<SearchIndexWatermark>` | 不存在时明确返回 None |
| `advance_search_watermark` | partition、目标 watermark | 已提交 watermark | 拒绝 generation/cursor 回退；不得独立伪造权威进度 |
| `search_memories` | 检索请求、调用方授权 Scope | 检索响应 | 先过滤 Scope、Lifecycle、Fence，再 LIMIT；返回 completeness |
| `delete_search_projection` | partition、Memory/Version 标识、Forget fence | 删除结果及已应用位置 | 幂等；不得使已 Forget 数据重新可见 |
| `search_index_status` | partition | 索引状态 | 能区分缺失、滞后、Schema 不兼容和可服务状态 |

### 3.4 方法职责细分

#### A. `initialize_search_index`

**目标语义：**

- 初始化 external-content FTS5 Schema。
- 验证 FTS5 虚表的 `content=` 与 `content_rowid=` 绑定。
- 验证必要的同步机制存在。
- 验证索引 Schema 版本。
- 不应自动声明 watermark 已追平。
- 不应在初始化过程中生成新的 Fence/Cursor。

**验收：**

- 重复初始化不会重复创建或破坏现有索引。
- 错误的外部内容绑定会失败关闭。
- Schema 不兼容不能被 NonStrict 静默当成正常索引。

#### B. `apply_search_projection`

**目标语义：**

- 按权威变更顺序应用增量。
- 每个变更具有稳定身份，支持幂等重放。
- 同一事务中更新索引和 watermark。
- 不得把尚未提交的投影位置标记为已应用。
- 处理 Forget 时必须执行索引删除或等价的外部内容同步。

**关键事务边界：**

以下步骤必须位于同一 SQLite `Immediate` 事务：

1. 校验 partition 和目标游标。
2. 校验相关 Memory/Version 的当前权威可见性。
3. 应用 INSERT、UPDATE 或 DELETE 投影变化。
4. 应用必要的删除命令或触发器效果。
5. 更新对应 watermark。
6. 提交事务。

任一步失败，索引变更和 watermark 更新必须一起回滚。

#### C. `rebuild_search_index`

**目标语义：**

重建是派生索引恢复操作，不是 Memory 真值重写。

重建必须：

- 取得一致的 canonical/lifecycle 快照。
- 排除 Forgotten 和已被 Fence 抑制的 Memory/Version。
- 处理重建期间并发发生的新增、更新和 Forget。
- 防止旧重建结果覆盖较新的 watermark。
- 保证重建结果与 watermark 对应同一可证明的快照位置。

**事务裁决：**

当前实现是：

`DELETE + 扫描 + INSERT + COMMIT`，之后再单独推进 watermark。

该方式存在索引数据已经提交、watermark 尚未推进的中间状态。

目标设计优先采用：

- 同一事务完成重建数据与 watermark 的更新；或
- 影子索引构建后，在同一事务内完成索引切换和 watermark 更新。

不得把“重建数据提交”和“watermark 推进”拆成两个不可恢复的成功步骤。

若重建必须跨越长事务，则必须增加可验证的 generation/影子索引切换协议，不能仅靠单一全表 DELETE。

#### D. `read_search_watermark` 与 `advance_search_watermark`

**目标语义：**

Watermark 至少保留：

- `partition_id`
- `generation`
- `applied_canonical_cursor`
- `applied_lifecycle_cursor`
- `schema_version`

必须拒绝：

- generation 回退。
- canonical cursor 回退。
- lifecycle cursor 回退。
- 未经验证的 Schema 版本变更。
- 将本地 SQLite 自增序列冒充 D 权威 cursor。

`advance_search_watermark` 只允许内部事务路径使用，或者必须要求可验证的已应用投影证明；不能作为任意调用方自由推进的接口。

**重要区别：** watermark 的单调性是索引投影进度约束，不是逻辑 Fence 的签发权。

#### E. `search_memories`

**目标语义：**

- Strict：缺失、过期或不兼容的 watermark 必须返回错误，不得将不完整索引伪装成完整结果。
- NonStrict：允许返回可用结果，但必须明确 `Partial`。
- Scope：在 SQL LIMIT 前过滤。
- Lifecycle：排除 Forgotten。
- Fence：Memory 与 Version 两层均执行权威 Fence 检查。
- 应用层二次校验仍须保留。
- 返回的内容必须从 canonical 内容表读取。
- `limit` 的范围应保留当前 1..=1000 的保护，除非后续接口版本明确调整。

Strict 的“完整”必须相对于请求指定的权威快照和 watermark 语义定义，而不能仅凭索引中存在某个 watermark 就断言完整。

### 3.5 错误类型映射

**裁决：第一阶段优先复用现有 `StorageError`，不立即新增变体。**

| 失败语义 | 首选既有变体 | 映射理由 |
|---|---|---|
| 找不到或当前不可见 | `NotFoundOrNotVisible` | 与既有读取语义一致 |
| watermark 或 generation 回退 | `StaleVersion` | 表示请求版本/进度落后 |
| Schema 不合法或不兼容 | `InvalidSchema` | 已有 Schema 错误 |
| Scope 不匹配 | `ScopeMismatch` | 已有授权范围错误 |
| 权限不足 | `PermissionDenied` | 已有权限语义 |
| Forget 后读取或投影访问 | `Forgotten` | 已有终态语义 |
| 投影事务无法启动或完成 | `TransactionUnavailable` | 与现有事务错误一致 |
| watermark 与索引状态冲突 | `PublicationStateConflict` 或 `StaleVersion` | 需要按实际冲突语义选择，不能混用 |
| 变更重放内容冲突 | `IdempotencyConflict` | 已有幂等冲突语义 |

**不建议新增泛化的 `SearchError`，也不建议把 Partial 当作错误。** Partial 是正常响应完整性状态。

如果后续证明需要区分以下两类错误：

- 索引不可用；
- 索引存在但滞后；

可在单独 API 版本中新增专用变体，例如 `SearchIndexUnavailable`、`SearchIndexLagging`。

新增枚举变体会影响现有 exhaustive match 消费者，不能宣称对所有现有 Rust 调用方完全源码兼容。应通过：

1. 明确版本策略；
2. 更新所有 exhaustive match；
3. 增加序列化兼容测试（如该类型存在序列化契约）；
4. 保留既有 13 个变体及其原有语义；

来控制兼容性风险。

**推断：** 第一阶段以现有错误类型完成最小 Port 更有利于保持当前公开面稳定。

### 3.6 外部内容索引的强制形态

当前实现不符合目标形态

**目标：FTS5 是 external-content index，不是独立内容真值源。**

必须满足：

- 使用 FTS5 `content=` 绑定 canonical 内容表。
- 使用明确的 `content_rowid=` 绑定该表的稳定 rowid。
- 不再将 claims JSON 重复写入 FTS5 自有内容存储。
- FTS5 只维护检索所需的倒排索引。
- Memory/Version 内容以 canonical 表为准。
- 外部内容表的 INSERT、UPDATE、DELETE 必须有完整的索引同步机制。
- Forget 后必须确保索引中旧 token 不再可检索。

**实测差距：** 当前 `memories_fts` 无 `content=`、无 `content_rowid=`，`content_text` 重复存储 claims JSON。

**推断：** 当前重复存储必须消除；如果短期内无法消除，则必须将其明确降级为非权威派生副本，并禁止把它描述为满足 external-content 裁决。

---

## 4. Forget 擦除一致性

### 4.1 三种操作必须区分

FTS5 的外部内容模式存在两个不同的数据对象：

1. canonical 外部内容表：保存 Memory/Version 的实际内容。
2. FTS5 倒排索引：保存用于全文匹配的索引结构。

删除外部内容行不等于已经删除倒排索引中的 token；删除倒排索引也不等于已经删除 canonical 内容。

| 操作 | 对象 | 实际语义 | 物理擦除证明强度 |
|---|---|---|---|
| `DELETE FROM memories_fts` | FTS5 虚表 | 不能作为 external-content 模式下的通用单条删除协议；必须验证具体 SQLite/FTS5 行为 | 不足以单独证明 |
| FTS5 `'delete'` 命令 | 倒排索引 | 使用原 rowid 和原 indexed column 值删除对应索引条目 | 可以证明逻辑索引条目删除；不能证明数据库文件、WAL、旧页或介质副本已经不可恢复 |
| `VACUUM` | SQLite 数据库文件 | 重建数据库文件，回收可回收空间 | 可提供文件重建后的回收证据；不等同于介质级安全擦除 |

### 4.2 External-content 模式的标准删除语义

标准的 external-content 删除过程是：

1. 在外部内容行尚可读取时，取得原 rowid 和全部参与索引的旧列值。
2. 对 FTS5 虚表发出特殊 `'delete'` 命令。
3. 删除 canonical 外部内容行。
4. 两者必须处于同一个 SQLite 事务。
5. 提交前验证两侧变更均成功。

这里的旧列值很重要：FTS5 必须使用原来索引的 token 信息撤销倒排索引项。

不能先删除外部内容行，再假定 FTS5 能从已经消失的内容中推导出旧 token。

建议通过 external-content 表的 DELETE trigger 实现自动同步，或者由 Storage 在同一事务内执行等价操作。不得同时引入多个互相竞争的删除权威路径。

### 4.3 三种操作的残留与 Ghost Rowid 风险

#### A. `DELETE FROM memories_fts`

**目标判断：不将普通 DELETE 作为 Forget 的标准实现。**

普通 SQL DELETE 不能替代 external-content 的特殊删除协议。

在 external-content 模式下，内容表与 FTS 虚表不是两个可以随意独立删除的普通表。虚表的内容读取行为受外部内容表控制，而 MATCH 使用的是 FTS 索引。

因此必须分别检查：

- canonical 内容行是否存在。
- FTS MATCH 是否仍命中该 rowid。
- FTS 结构是否存在未清理的旧索引条目。
- 删除后是否能通过重建得到一致结果。

**Ghost Rowid 风险：**

如果 canonical 行已删除，但索引删除未完成，可能形成旧索引项与缺失外部内容行之间的不一致。此时：

- MATCH 可能仍匹配旧索引项；
- 外部内容读取可能返回 NULL 或空值；
- JOIN 到 canonical 表时可能没有对应记录；
- 单纯通过查询层 JOIN 或 Fence 过滤不能证明 token 已物理从索引结构中消失。

#### B. FTS5 `'delete'` tombstone

**目标判断：作为 external-content Forget 的标准索引删除机制。**

FTS5 特殊删除命令要求提供：

- 被删除的 rowid；
- 原来参与索引的列值；
- 与原索引写入时相同的列语义。

它删除对应索引条目，但不承担 canonical 内容表删除职责。

**Ghost Rowid 风险：**

成功执行并提交后，正常 MATCH 不应再通过该旧索引条目命中该 rowid。

但这不代表：

- 旧 token 在所有历史数据库页中都已经不可恢复；
- WAL 中没有历史副本；
- FTS5 内部 segment merge 已经完成；
- 文件系统、快照或备份中没有旧内容。

因此它是索引层删除证据，不是介质级安全擦除证明。

#### C. `VACUUM`

**目标判断：作为文件空间重建与残留检查的补充，不作为 Forget 的替代操作。**

`VACUUM` 重新构建数据库文件，可能回收已经释放的页空间。

但必须区分：

- 逻辑删除；
- SQLite 页回收；
- 数据库文件重建；
- WAL 清理；
- 备份清理；
- 文件系统及底层介质上的实际不可恢复性。

`VACUUM` 不能代替 FTS5 `'delete'`，因为它不能修复错误的索引同步语义。

也不能单凭 VACUUM 成功就宣称满足所有物理擦除要求。

**待校准：** FTS5 segment merge 后的残留字节、VACUUM 前后页回收比例、WAL 残留和备份残留，必须通过实验测量。

### 4.4 可执行 SQLite 验证实验

以下实验使用独立临时数据库和独立 fixture，不依赖仓库内部未提供的表结构。

实验目标是验证 external-content 的索引同步语义，不代表当前仓库已经完成迁移。

**步骤 1：创建测试数据库和外部内容表。**

```bash
sqlite3 fts5_external_content_probe.db
```

在 sqlite3 会话中执行：

```sql
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE documents (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    body TEXT NOT NULL
);

CREATE VIRTUAL TABLE documents_fts USING fts5(
    title,
    body,
    content='documents',
    content_rowid='id',
    tokenize='unicode61'
);

CREATE TRIGGER documents_ai
AFTER INSERT ON documents
BEGIN
    INSERT INTO documents_fts(rowid, title, body)
    VALUES (new.id, new.title, new.body);
END;

CREATE TRIGGER documents_ad
AFTER DELETE ON documents
BEGIN
    INSERT INTO documents_fts(
        documents_fts,
        rowid,
        title,
        body
    )
    VALUES (
        'delete',
        old.id,
        old.title,
        old.body
    );
END;

CREATE TRIGGER documents_au
AFTER UPDATE ON documents
BEGIN
    INSERT INTO documents_fts(
        documents_fts,
        rowid,
        title,
        body
    )
    VALUES (
        'delete',
        old.id,
        old.title,
        old.body
    );

    INSERT INTO documents_fts(rowid, title, body)
    VALUES (new.id, new.title, new.body);
END;
```

**步骤 2：插入测试数据。**

```sql
INSERT INTO documents(id, title, body)
VALUES (
    1,
    'alpha-secret-title',
    'alpha-secret-body'
);

INSERT INTO documents(id, title, body)
VALUES (
    2,
    'unrelated-document',
    'unrelated-content'
);

SELECT rowid, title, body
FROM documents_fts
WHERE documents_fts MATCH 'alpha-secret-body';
```

断言：

- rowid 1 命中。
- rowid 2 不命中。
- canonical 表中存在两条记录。

**步骤 3：验证 Forget 删除。**

```sql
BEGIN IMMEDIATE;

DELETE FROM documents
WHERE id = 1;

COMMIT;
```

检查：

```sql
SELECT count(*)
FROM documents
WHERE id = 1;
```

预期：`0`。

检查 FTS：

```sql
SELECT count(*)
FROM documents_fts
WHERE documents_fts MATCH 'alpha-secret-body';
```

预期：`0`。

检查无关记录：

```sql
SELECT count(*)
FROM documents_fts
WHERE documents_fts MATCH 'unrelated-content';
```

预期：`1`。

以上断言验证的是外部内容删除和索引删除同步，不是文件级物理擦除。

**步骤 4：验证事务回滚。**

重新插入 rowid 1：

```sql
INSERT INTO documents(id, title, body)
VALUES (
    1,
    'alpha-secret-title',
    'alpha-secret-body'
);
```

执行但不提交：

```sql
BEGIN IMMEDIATE;

DELETE FROM documents
WHERE id = 1;

ROLLBACK;
```

检查：

```sql
SELECT count(*)
FROM documents
WHERE id = 1;

SELECT count(*)
FROM documents_fts
WHERE documents_fts MATCH 'alpha-secret-body';
```

预期：

- canonical 表计数为 `1`。
- FTS 命中计数为 `1`。

该实验验证外部内容与 FTS 删除操作能够随同一事务回滚。

**步骤 5：验证 FTS 完整性。**

```sql
INSERT INTO documents_fts(documents_fts)
VALUES ('integrity-check');
```

预期：无错误。

**步骤 6：验证 VACUUM 后的状态。**

```sql
PRAGMA wal_checkpoint(TRUNCATE);

VACUUM;

SELECT count(*)
FROM documents
WHERE id = 1;

SELECT count(*)
FROM documents_fts
WHERE documents_fts MATCH 'alpha-secret-body';

SELECT count(*)
FROM documents_fts
WHERE documents_fts MATCH 'unrelated-content';

INSERT INTO documents_fts(documents_fts)
VALUES ('integrity-check');
```

预期：

- canonical 中仍有重新插入的 rowid 1。
- FTS 仍命中 `alpha-secret-body`。
- 无关记录仍可检索。
- 完整性检查无错误。

注意：这里的 rowid 1 是步骤 4 回滚恢复的数据，不是 Forget 成功后复活的数据。

### 4.5 验证实际 Forget 后的残留

单独使用以下实验，不应与上面的事务回滚实验混合：

```sql
BEGIN IMMEDIATE;

DELETE FROM documents
WHERE id = 1;

COMMIT;

PRAGMA wal_checkpoint(TRUNCATE);

VACUUM;

SELECT count(*)
FROM documents
WHERE id = 1;

SELECT count(*)
FROM documents_fts
WHERE documents_fts MATCH 'alpha-secret-body';

INSERT INTO documents_fts(documents_fts)
VALUES ('integrity-check');
```

预期：

| 检查 | 预期 |
|---|---|
| canonical rowid 1 | 不存在 |
| FTS MATCH 旧 token | 不命中 |
| FTS integrity-check | 无错误 |

然后关闭 sqlite3：

```sql
.quit
```

在数据库文件层面记录：

```bash
ls -l fts5_external_content_probe.db
```

**解释限制：**

以上实验只能证明：

1. Forget 删除了 canonical 行。
2. FTS5 特殊删除同步执行。
3. MATCH 不再通过旧索引条目命中。
4. VACUUM 后数据库文件完成重建。

不能证明底层闪存、文件系统快照、备份及历史 WAL 副本不可恢复。

### 4.6 对仓库目标实现的要求

目标实现必须有以下验收序列：

1. 写入 Memory/Version。
2. 验证 FTS 可检索。
3. 执行 Forget。
4. 验证 Memory/Version 不可见。
5. 验证 FTS MATCH 不命中旧内容。
6. 验证无关 Memory 仍可检索。
7. 验证重复 Forget 幂等。
8. 在事务提交前故障注入。
9. 验证事务回滚后数据状态一致。
10. 在提交后进程崩溃。
11. 验证重启恢复后旧内容仍不可检索。
12. 执行索引完整性检查。
13. 重建索引。
14. 再次验证旧内容不出现。

**关键判据：** Forget 返回原 fence sequence 只能证明既有 Forget 幂等返回语义，不能单独证明 FTS5 索引物理擦除已经完成。

---

## 5. SC-04..18 / TAB-G1..G5 验收映射

### 5.1 禁止混淆两套 SC 编号

**实测：**

`fts5.rs` 中的 `sc_04_scope_isolation` 等测试，是 FTS5 Scope/Fence 投影行为测试。

Owner contract 中的 SC-04..18 是整个后端的耐久性、事务、恢复和跨资源检查点。

两者虽然共享数字编号，但不是同一验收项目。

因此：

- `sc_04_scope_isolation` 不是 SC-04 的证明。
- `sc_05_matching_scope` 不是 SC-05 的证明。
- `sc_06_fence_suppresses_before_retrieval` 不是 SC-06 的证明。
- 其余同名编号也不能建立这种映射。
- 任何将 FTS5 单元测试直接计入后端 SC 闭合证据的做法均应拒绝。

### 5.2 SC-04..18 逐条映射

| 验收项 | 相关 Port 方法 | 必需测试/证据 | 对 FTS5 的判定 | 需要补充的内容 |
|---|---|---|---|---|
| SC-04 | `apply_search_projection`、`rebuild_search_index` | WAL/log framing、log-before-data、commit marker、durable flush 故障注入 | UNVERIFIABLE | 整个后端的设备持久化屏障和故障注入证据 |
| SC-05 | `rebuild_search_index` | checkpoint 原子性、连续有效日志前缀 replay、截断与 gap 故障测试 | UNVERIFIABLE | 后端 checkpoint/replay 证据 |
| SC-06 | `rebuild_search_index`、`search_index_status` | torn write、incomplete transaction、corruption fail-closed、restore crash-cut 测试 | UNVERIFIABLE | 整个后端崩溃恢复与恢复激活证据 |
| SC-07 | `apply_search_projection`、`read_search_watermark` | 现有 TAB-001、TEC-006、SC-07 闭合证据 | 对 FTS5 UNVERIFIABLE | 若将新 Port 纳入同一接口契约，须补充索引字段绑定和错误语义验证 |
| SC-08 | `apply_search_projection` | 同一变更重放相同结果、不同 digest 冲突、重复写入不产生重复索引 | 可提供专项证据；不能替代后端 SC-08 | 增加索引投影幂等集成测试 |
| SC-09 | `apply_search_projection`、`search_memories` | 并发写入与检索隔离、冲突序列化、无 write skew | UNVERIFIABLE | 后端并发隔离证据，另加 FTS 投影并发测试 |
| SC-10 | `search_memories`、`read_search_watermark` | read-your-writes、提交可见性、replica applied position/current Fence 测试 | UNVERIFIABLE | 全部权威读取路径与副本可见性证明 |
| SC-11 | `apply_search_projection`、`read_search_watermark` | 证明只消费 D cursor，不创建本地逻辑 Fence | 可提供专项证据；后端现有闭合记录仍以 Owner 证据为准 | 增加禁止本地序列冒充 D cursor 的测试 |
| SC-12 | `search_memories`、`search_index_status`、`rebuild_search_index` | 缺失/陈旧/损坏/Scope 不足时 fail-closed；使用 D 权威重建 | UNVERIFIABLE | 端到端 stale projection 阻断及恢复测试 |
| SC-13 | `rebuild_search_index`、`search_index_status` | Restore 验证 D Fence、I PermissionEpoch、独立 anti-rollback anchor | UNVERIFIABLE | 整个后端 anti-rollback/restore 证据 |
| SC-14 | `apply_search_projection` | Storage 仅持久化 D 提供的身份和 cursor | FTS5 可提供专项证据；后端 SC-14 已 CLOSED | 增加索引投影不得创建 D 权威事实的负向测试 |
| SC-15 | 无直接方法 | E Accepted/compiler state/compile intent 所有权与原子性测试 | UNVERIFIABLE（FTS5 不负责） | E 边界的独立证明 |
| SC-16 | `search_memories` | 检索响应不得被解释为 G Delivered/Accepted/Applied | FTS5 可提供接口边界证据；后端 SC-16 已 CLOSED | 明确 SearchHit 不是 G 状态收据 |
| SC-17 | `apply_search_projection` | GID participant、prepare/terminal record、decision authority、重放测试 | UNVERIFIABLE | 整个后端 COC/GID 协议冻结和故障注入证明 |
| SC-18 | `search_index_status`、`rebuild_search_index` | 备份、replica rollback、failover、RPO/RTO 重复测试 | UNVERIFIABLE | 生产工作负载和恢复证据 |

**判定原则：**

SC-08、SC-11、SC-14、SC-16 可以通过 FTS5 Port 增加专项证据，但这不自动改变 Owner contract 中整个后端验收记录。

SC-04、05、06、09、10、12、13、15、17、18 等不能通过 FTS5 单元测试证明整个后端符合要求。

SC-07 的现有 CLOSED 记录是既有后端证据，不是新 Port 自动继承的索引证明。

### 5.3 TAB-G1..G5 映射

| 验收项 | Port 对应内容 | 必需测试/证据 | 当前实测状态 | 评审判据 |
|---|---|---|---|---|
| TAB-G1 Contract Freeze | `MemorySearchPort`、所有方法及类型契约 | 接口边界、所有权、术语、Fence 与 Scope 责任文档及 Owner 接受 | 既有 PASS/CLOSED | 新增 Port 设计必须完成对应 Owner 接受；不能只复用旧闭合记录 |
| TAB-G2 Data and Persistence Freeze | external-content 表、rowid 映射、Forget、保留与删除语义 | canonical 内容唯一性、生命周期、删除和恢复测试 | 既有 PASS/CLOSED | 新索引模型必须与原有 Memory 所有权一致 |
| TAB-G3 API and Protocol Freeze | 方法签名、版本、错误、幂等和兼容策略 | Port contract 测试、错误映射、重复调用及 Schema 兼容测试 | 既有 PASS/CLOSED | 新增公开 Port 后必须明确版本和调用契约 |
| TAB-G4 Security and Governance Freeze | Scope、Fence、Forget 和审计责任 | Scope 越权、Forget 残留、并发 Fence、恢复 fail-closed 测试 | 既有 PASS/CLOSED | Forget 物理一致性须有独立证据 |
| TAB-G5 Evidence and Release Freeze | 全部 Port 与后端验收证据 | CI、集成、故障注入、运行检查、Owner 签字和发布门禁 | 既有 PASS/CLOSED | 新增证据必须达到本次候选版本的发布门槛 |

**重要说明：**

TAB-G1..G5 的 PASS/CLOSED 是本轮材料给出的既有冻结状态，不代表本次新增 Port 已被 Owner 接受，也不代表新实现已经通过验收。

### 5.4 当前后端验收基线

**实测：**

- SC-07、08、09、11、14、15、16：既有证据 CLOSED。
- SC-04、05、06、10、12、13、17、18：EVIDENCE_REQUIRED，当前 FAIL。
- TAB-G1..G5：既有 PASS/CLOSED。
- FTS5：TO_VALIDATE。
- Forget 物理擦除一致性：未证明。

因此，不允许在本设计中写出“SC-04..18 全部 PASS”或“FTS5 已 DECIDED”。

---

## 6. 升格判据与机器检查清单

### 6.1 总体布尔表达式

**目标自动升格条件：**

\[
FTS5\_DECIDED =
SC\_04\_18\_ALL\_PASS
\land TAB\_G1\_G5\_ALL\_PASS
\land FORGET\_ERASURE\_PASS
\]

其中：

- `SC_04_18_ALL_PASS`：每个 SC-04..18 均有 Owner 认可的 PASS 证据。
- `TAB_G1_G5_ALL_PASS`：每个 TAB-G1..G5 均有有效 CLOSED 证据，且新 Port 的变更已履行相应接受责任。
- `FORGET_ERASURE_PASS`：索引与 canonical 内容删除一致性经过集成、故障注入和残留验证。

任何一项是 FAIL 或 UNVERIFIABLE，整体结果都不能为 DECIDED。

### 6.2 命令级检查

以下命令是候选验收入口。它们检查当前仓库中可以由命令验证的事实，不得把命令返回成功等同于全部架构验收 PASS。

#### A. 基线与 Port 存在性

```bash
git rev-parse origin/main
```

预期基线：

```text
91c1645bfc
```

当前状态：PASS — 基线已提供实测

检查公开 trait：

```bash
rg -n 'pub trait (MemoryStorage|MemorySearchPort)' \
  crates/memory-storage/src
```

当前预期：

- `MemoryStorage` 存在。
- `MemorySearchPort` 不存在。

当前状态：FAIL — 新 Port 尚未建立

#### B. External-content 形态

检查当前 FTS Schema：

```bash
rg -n -A12 \
  'CREATE VIRTUAL TABLE.*memories_fts' \
  crates/memory-storage-sqlite/src/fts5.rs
```

目标验收：

- 必须存在 `content=`。
- 必须存在 `content_rowid=`。
- 必须存在稳定 rowid 映射。
- 不允许把 claims JSON 作为独立内容真值长期重复保存。

当前状态：FAIL — 当前 DDL 无外部内容绑定

#### C. Forget 索引删除路径

```bash
rg -n \
  "documents_fts|memories_fts|'delete'|DELETE FROM memories_fts|forget_memory|forget_version|VACUUM" \
  crates/memory-storage-sqlite/src/fts5.rs
```

注意：以上是检索入口，不是完整证明。验收还必须确认：

- Forget 调用链实际触发索引删除。
- 删除使用原索引值。
- 索引删除与 canonical 删除满足原子性或有可证明的恢复交接协议。
- 重启后旧 token 不可检索。
- 无关 Memory 保持可检索。

当前状态：FAIL — 未发现单条 Forget 索引物理删除路径

#### D. FTS5 测试入口

```bash
cargo test -p memory-storage-sqlite fts5 -- --nocapture
```

该命令仅作为候选测试入口；实际测试名称筛选是否覆盖全部 `f_tc_`、`sc_` 和 `idx_` 测试，须以 cargo 实际匹配结果为准。

当前证据：

- 已提供 27 个 `fts5.rs` 单元测试名称。
- 它们不能代替后端 SC-04..18 的验收。

当前状态：UNVERIFIABLE — 本轮未提供执行结果

#### E. 外部内容删除专项测试

```bash
sqlite3 fts5_external_content_probe.db \
  "INSERT INTO documents_fts(documents_fts) VALUES ('integrity-check');"
```

预期：无错误。

但单条命令只验证完整性检查能执行，不能证明 Forget 流程完整。

目标 CI 应增加专门的测试集合，至少包括：

- external-content insert；
- external-content update；
- external-content delete；
- Forget 后 MATCH 不命中；
- 无关记录存活；
- 事务回滚；
- 进程崩溃恢复；
- rebuild 后不复活；
- 多分区隔离；
- 并发写入与 Forget。

当前状态：FAIL — 当前提供的 27 项测试未证明完整 Forget 擦除链路

### 6.3 SC-04..18 自动判定入口

建议在最终 CI 中建立独立机器可读验收清单：

`artifacts/storage-consistency/sc-acceptance.yaml`

每项至少包含：

- checkpoint ID；
- status；
- test command；
- evidence artifact；
- evidence digest；
- backend profile；
- owner approval；
- run timestamp。

判定规则：

| 状态 | 机器语义 |
|---|---|
| PASS | 有成功测试结果、对应证据文件、有效摘要和责任方认可 |
| FAIL | 测试明确失败，或者存在已确认违反验收条件的事实 |
| UNVERIFIABLE | 缺少测试、证据文件、运行环境或必要 Owner 确认 |

不得将缺少证据转换为 PASS。

建议最终使用 PowerShell 或 Python 对 YAML 做严格校验：

- 必须恰好存在 SC-04..18 共 15 个 ID。
- 每个 ID 只能出现一次。
- 每个状态只能是 `PASS`、`FAIL`、`UNVERIFIABLE`。
- 任意缺少证据的 PASS 必须判定失败。
- 所有 required evidence 必须存在且摘要匹配。

### 6.4 TAB-G1..G5 自动判定入口

建议维护：

`artifacts/storage-consistency/tab-gates.yaml`

每项包含：

- Gate ID；
- closure status；
- contract document；
- owner acceptance；
- evidence references；
- reviewed revision；
- evidence digest。

当前基线为 TAB-G1..G5 全部 PASS/CLOSED。

但机器检查还必须验证这些记录对应的 revision 是否覆盖新 Port 设计。

**待校准：** 当前材料没有提供仓库内机器可读 TAB Gate 登记文件的路径，因此不能指定一个已经存在的文件作为命令目标。

### 6.5 Forget 自动判定入口

建议独立维护：

`artifacts/storage-consistency/forget-erasure.yaml`

必须覆盖以下检查：

| 检查 | PASS 判据 |
|---|---|
| Canonical deletion | Forget 后 canonical 行不可见 |
| FTS MATCH | 原 token 不再命中 |
| Rowid consistency | 旧 rowid 不存在可用的有效索引命中 |
| Unrelated survival | 无关 Memory 保持可检索 |
| Transaction rollback | 回滚后 canonical 和 FTS 状态一致 |
| Commit recovery | 提交后崩溃恢复不复活旧内容 |
| Rebuild | 重建不恢复已 Forget 内容 |
| Repeated Forget | 返回原 fence sequence，且不重新创建索引记录 |
| Partition isolation | 其他 partition 的合法数据不受影响 |
| Integrity | FTS5 integrity-check 成功 |

物理文件残留的证据必须单独记录，不能以 MATCH 不命中代替文件级残留测量。

### 6.6 最终判定表

| 条件 | 当前结论 | 阻塞原因 |
|---|---|---|
| SC-04..18 全部 PASS | FAIL | 8 项 EVIDENCE_REQUIRED 当前 FAIL |
| TAB-G1..G5 全部 PASS | PASS — 既有记录 | 新 Port 尚需重新确认适用范围 |
| Forget 擦除一致性 | FAIL | 单条索引物理删除链路未建立 |
| External-content 形态 | FAIL | 当前为独立内容 FTS5 虚表 |
| Search Port | FAIL | 当前不存在公开检索 trait |
| 自动升格 | NOT ELIGIBLE | 必要条件未全部通过 |

**最终裁决：保持 FTS5 = TO_VALIDATE。**

---

## 7. `[待实测校准]` 清单

本节明确区分当前已经知道的事实与尚未测量的数值。任何待校准指标都不得被写成既有性能或物理擦除承诺。

| ID | 要测什么 | 怎么测 | 判定阈值来源 | 当前状态 |
|---|---|---|---|---|
| CAL-01 | 单条 Forget 前后 FTS segment 大小 | 记录删除前后 FTS5 实际文件及内部 segment 状态 | Forget 验收目标与 SQLite 实测行为 | 待校准 |
| CAL-02 | `'delete'` 后旧 token 的残留情况 | 执行 MATCH、完整性检查并检查索引结构 | 不允许旧内容可检索 | 待校准 |
| CAL-03 | segment merge 后旧 token 残留字节 | 在相同数据集上执行删除、merge 和文件检查 | Owner 的 Forget 擦除要求及介质威胁模型 | 待校准 |
| CAL-04 | VACUUM 前后数据库文件大小 | 使用同一 fixture 记录数据库大小 | 预先声明的空间回收要求 | 待校准 |
| CAL-05 | VACUUM 前后页回收比例 | 记录 `page_count`、`freelist_count`、page size 和文件大小 | SQLite 页回收目标及运维策略 | 待校准 |
| CAL-06 | WAL 中旧内容残留 | 删除前后检查 WAL checkpoint 状态及文件 | WAL 生命周期与备份政策 | 待校准 |
| CAL-07 | 备份和快照中旧内容残留 | 执行 Forget 后检查备份、快照和恢复副本 | Forget 数据保留及恢复政策 | 待校准 |
| CAL-08 | 单条增量写入延迟 | 固定数据规模、并发量、Scope 和游标位置进行重复测试 | 业务 SLO，当前未提供 | 待校准 |
| CAL-09 | Strict 检索延迟 | 对不同 watermark 滞后程度执行重复查询 | 业务检索 SLO，当前未提供 | 待校准 |
| CAL-10 | NonStrict 检索延迟 | 对缺失及滞后 watermark 测量响应时间 | 业务检索 SLO，当前未提供 | 待校准 |
| CAL-11 | 重建耗时 | 分别测量不同 partition 和数据规模 | 恢复 RTO，当前未提供 | 待校准 |
| CAL-12 | 重建期间写入阻塞时间 | 并发写入与重建，记录锁等待和提交延迟 | 业务可用性 SLO，当前未提供 | 待校准 |
| CAL-13 | watermark 滞后量 | 比较 D canonical cursor 与索引 applied cursor | Strict 完整性契约 | 待校准 |
| CAL-14 | 并发 Forget 与 Search 的竞态 | 并发执行检索、Forget、重建并检查结果 | Fence 权威性及 fail-closed 契约 | 待校准 |
| CAL-15 | 多分区重建隔离 | 同时运行多个 partition 重建并验证索引状态 | 分区隔离契约 | 待校准 |
| CAL-16 | 故障恢复期间 FTS 可服务性 | 在投影事务不同故障点终止进程后恢复 | SC-06、SC-10、SC-18 | 待校准 |
| CAL-17 | 外部内容 rowid 映射稳定性 | 更新版本、重建、恢复和迁移后检查 rowid 绑定 | external-content Schema 契约 | 待校准 |
| CAL-18 | FTS5 integrity-check 耗时 | 在不同规模下执行完整性检查 | 运维检查时间预算，当前未提供 | 待校准 |
| CAL-19 | 事务内删除与 watermark 原子性 | 故障注入于索引删除、canonical 删除、watermark 更新各步骤 | 事务原子性契约 | 待校准 |
| CAL-20 | 文件级不可恢复性 | 在声明的设备、文件系统及备份模型下进行取证恢复测试 | Owner Forget 威胁模型及合规要求 | 待校准 |

### 7.1 阈值制定规则

没有来源的数字不能成为验收阈值。

具体要求：

1. 性能阈值来自已批准的业务 SLO。
2. RTO/RPO 阈值来自已声明的恢复 Profile。
3. 文件残留阈值来自 Owner 批准的 Forget 威胁模型。
4. Scope/Fence 正确性采用零越权、零复活的安全判据。
5. 并发正确性采用可重复故障注入和状态一致性判据。
6. Watermark 正确性采用权威游标匹配及单调性判据。

**不能因为测得某个数值，就自行将其设定为 PASS 阈值。**

---

## 8. 最终架构裁决

### 8.1 必须完成的目标形态

1. `memory-storage` 新增独立 `MemorySearchPort`。
2. SQLite Storage 实现该 Port。
3. FTS5 转为 external-content index。
4. canonical Memory/Version 内容是唯一真值源。
5. 增量索引写入与 watermark 更新保持事务原子性。
6. 重建与 watermark 切换保持可证明的一致性。
7. Strict/NonStrict、Scope、Fence 语义成为公开契约。
8. Forget 通过同事务索引删除或可证明的恢复交接实现闭环。
9. CLI 不再直接依赖 SQLite FTS5 具体方法，而是消费抽象 Port。
10. 后端 SC-04..18 证据与 FTS5 专项证据分别归档。
11. TAB-G1..G5 的既有 CLOSED 记录与新 Port 的 Owner 接受范围保持一致。
12. 所有待校准指标形成独立可复现报告。

### 8.2 禁止的错误结论

以下声明均不允许：

- “27 个 FTS5 单元测试通过，所以 SC-04..18 通过。”
- “Scope 过滤正确，所以 Forget 物理擦除完成。”
- “rebuild 会 DELETE 全表，所以每次 Forget 都已擦除。”
- “NonStrict 返回结果，所以 watermark 缺失不构成风险。”
- “Watermark 增长，所以 D Fence 已正确推进。”
- “TAB-G1..G5 已 CLOSED，所以新 Port 不需要 Owner 审查。”
- “VACUUM 成功，所以底层介质已经不可恢复。”
- “FTS5 已采用 external-content”，而 DDL 实际仍没有 `content=`。

### 8.3 最终状态

    **FTS5 架构状态**
    TO_VALIDATE

  | 维度 | 目标状态 |
  |---|---|
  | Port | 新增独立检索 Port |
  | Index | External-content |
  | Content authority | Canonical Memory/Version |
  | Watermark | 权威游标、单调推进 |
  | Scope/Fence | 查询前置过滤和兜底 |
  | Forget | 事务化索引删除 |
  | Recovery | 可重复故障注入 |
  | Evidence | SC、TAB、Forget 分别验收 |

  **本设计只提出候选目标形态，不构成实现完成声明或 Owner 自动升格授权。**
