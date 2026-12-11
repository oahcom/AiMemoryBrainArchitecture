---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# ADR-TEC-003：词法搜索与全文索引选型

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3374`（SR16-02）、`#3337`（SR15-03）、`#3142`、`#1865`；登记表 §6 ; **English Counterpart**：[ADR-TEC-003: Lexical Search Engine Selection](ADR-TEC-003.en.md)

## Context

Phase 1 需要在零额外进程前提下保证词法检索与 `ForgetFence` / 主库事务严格一致；当语料规模、查询尾延迟或 1–2 字 CJK 短词分词需求超出 SQLite FTS5 能力边界时，必须具备可证伪的纯 Rust 原生替代路径（Tantivy），并防止引擎切换振荡与绕过权限/遗忘过滤。

## Decision

提议采用「SQLite FTS5（Phase 1 本地默认）→ Tantivy（Rust 原生高吞吐/多语言演进）」双档词法索引架构，并保留蓝图限定：既有冻结状态仅适用于初始 E2E-VS-01 原型，不构成生产环境强制基线，也不冻结索引架构；Tantivy 演进路径仍为候选方案，待 Owner 评估与冻结签批。
### 1. FTS5 → Tantivy 迟滞晋升与降级门禁（`VRT-G01`）
为消除阈值边界抖动导致的反复切流，后端路由 MUST 遵循带迟滞死区（Hysteresis Deadband）的晋升与降级门禁：
| 切换方向 | 触发条件（全部时间窗 MUST 连续满足） | 持续时间窗 | 行为要求 |
|---|---|---|---|
| **晋升（FTS5 → Tantivy）** | 满足任一条件：`indexed_docs >= 100,000` **OR** 词法检索 `P95 > 80ms`（常规负载）**OR** (`cjk_ratio >= 0.15` 且启用 1–2 字 CJK 词法召回 SLA) | 持续 `>= 24h` | 启动影子回填与校验切流，不得中断在线检索 |
| **降级死区（Tantivy → FTS5）** | 同时满足：`indexed_docs <= 70,000` **AND** 词法检索 `P95 <= 40ms` **AND** 未启用 1–2 字 CJK 专属 SLA | 持续 `>= 72h` | 仅在死区条件持续满足后允许受控回落 |
- 处于中间迟滞带（`70,000 < indexed_docs < 100,000` 或 `40ms < P95 <= 80ms`）时，MUST 保持当前引擎不变，严禁振荡切换。
### 2. `tokenizer_profile_id` 契约与 FTS5 `<3` 字符 CJK 双路回退规则
1. **不可变分词配置标识（`tokenizer_profile_id`）**： ; 每个词法索引实例 MUST 绑定显式且不可变的 `tokenizer_profile_id`（例如 `fts5_unicode61_trigram_v1`、`tantivy_lindera_cjk_v1`）及 `schema_version`。 ; 任何 `tokenizer_profile_id` 变更 MUST 触发影子全量重建与原子切换，严禁在同一索引分片内混写不同分词器的倒排条目。 ; 2. **FTS5 `<3` 字符 CJK 短词退化保护**： ; SQLite FTS5 `trigram` 分词器对长度 `< 3` 字符的 CJK 查询无法命中三元组倒排索引。 ; 当 FTS5 收到归一化后长度 `< 3` 字符的 CJK 查询时，MUST 执行确定性双路回退： ; **路径 A（受限作用域精确子串回退）**：在已施加 `Scope`、`PermissionEpoch` 与 `ForgetFence` 预过滤的权威候选集（或独立 `unicode61` 辅索引）上执行有界精确子串扫描（受 `query_timeout_ms` 上限约束，超时显式返回 `degraded`/`partial` 完备性标记）； ; **路径 B（晋升信号上报）**：若该租户/工作区启用了 1–2 字 CJK 召回 SLA 且 `cjk_ratio >= 0.15`，持续上报晋升遥测以触发 `>= 24h` 晋升至 Tantivy，严禁静默返回空集伪装 `complete`。
### 3. 统一 `RetrievalChannel` 端口与非旁路 `filter_envelope`
- FTS5 与 Tantivy 均 MUST 统一实现 `ADR-TEC-009` 定义的 `RetrievalChannel` 端口，上层检索编排不得感知底层词法引擎差异。 ; 每次词法检索调用 MUST 携带不可为空且不可旁路的 `filter_envelope(tenant_id, scope_refs, permission_epoch, forget_fence_cursor)`： ; 预过滤（Pre-filter）阶段 MUST 剔除超出 `scope_refs`、不满足 `PermissionEpoch` 或被 `ForgetFence` 抑制的文档； ; 任何缺失、过期或无法校验的 `filter_envelope` MUST fail-closed 拒绝查询，MUST NOT 退化为无过滤全文扫描。
### 4. FTS5 外部内容表一致性与 `#3337`（SR15-03）协同边界
- Phase 1 共置 SQLite FTS5 外部内容表（`content=` / `content_rowid=`）MUST 通过同事务（Single-UoW）`AFTER INSERT / UPDATE / DELETE` 触发器与权威表同步，并在启动及定期巡检执行 `INSERT INTO fts(fts, rank) VALUES('integrity-check', 1)`；校验失败 MUST fail-closed 标记索引 `DIRTY` 并触发全量重建（详见 `05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md`）。 ; 与 `decision-register.md` §6（L222）的词法选型边界保持一致（`decision-register.md` 台账行同步后置于 PR `#3379` 合并后执行，确保零文件碰撞）。

## Considered Options

- **否决**：Elasticsearch/OpenSearch 作为 Phase 1 默认依赖（JVM 运维与内存开销违背 Local-First 定位）。
- **否决**：无迟滞单点阈值切换（在 100k 文档或 80ms 边界附近引发高频重建抖动）。 ; **否决**：允许 `<3` 字符 CJK 查询在 FTS5 `trigram` 下静默返回空结果（违反检索完备性诚实度）。

## Consequences

- Tantivy 及任何外置词法投影 MUST 遵循 Owner F 的单向 `IndexWatermark` 依赖（`01-system-architecture/system-boundaries.md` §16.5）；Forget 抑制遵循 Owner D 规范契约（`01-system-architecture/forget-fence-and-completion-contract.md` §§10.1–10.3）。水位仅表示索引新鲜度，不构成 Forget 证明。 ; 所有词法索引均为派生、可重建投影（严格遵守不变量 `I-01` 与 `I-07`，不新增任何新不变量）。

## Assumptions

- Phase 1 中短语料及非高频 1–2 字 CJK 场景在 FTS5 + 双路回退保护边界内可接受；Tantivy 切换不改变上层 `RetrievalChannel` 端口契约。 ; 词法引擎切换与 `tokenizer_profile_id` 变更均须通过可证伪验收门禁 `VRT-G01` 及 `Gate-SR15-03-C`（FTS5 失步注入 `integrity-check` 100% 检出并 fail-closed 重建）。
## References
- [SQLite FTS5 Extension Documentation](https://sqlite.org/fts5.html) ; [Tantivy (Rust Full-Text Search Engine)](https://github.com/quickwit-oss/tantivy) ; `05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md`（SR15-03 `#3337`） ; `13-engineering-decisions/adr/ADR-TEC-004.md`（向量与双时态图谱路由） ; `13-engineering-decisions/adr/ADR-TEC-009.md`（`RetrievalChannel` 六边形端口契约）
