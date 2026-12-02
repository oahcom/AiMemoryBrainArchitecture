---
document_metadata:
  domain: storage-index
  role: review-report
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "D:\\code\\opencode-supervisor\\research_reports\\ARCH_FREEZE_2180_2186_V3.md"
        - "D:\\code\\opencode-supervisor\\OWNER_RULING_20261201.md"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Static read-only audit against origin/main @ 97f68978b7. No cargo test, no fault injection, no crash-recovery run was executed. Every verdict is a code-reading verdict, not an acceptance-gate verdict."
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Candidate
    canonical_scope: "V3 frozen contract (#2180-#2186) compliance gap matrix: clause-level code evidence and RT gate status"
    canonical_scope_id: "storage-index/v3-compliance-gap-matrix"
    canonical_scope_keywords:
      - v3-compliance-gap
      - rt-gate-status
      - storage-consistency
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# V3 冻结契约（`#2180`–`#2186`）合规差距矩阵

**Status: CANDIDATE**

- 审计对象：`oahcom/AiMemoryBrainArchitecture`，`origin/main @ 97f68978b7`（`docs(m19): entry docs 07-10 ... (#2247)`）。
- 权威输入：`ARCH_FREEZE_2180_2186_V3.md`（`OD-01..04`、`BR-01..07`、`NT-01..10`、`RT-01..RT-20`）与 `OWNER_RULING_20261201.md`。
- 方法：只读代码取证（`rg` 全仓 + 定点阅读），逐条给出 `文件:行号`。**未修改任何 `crates/`、`.github/`、脚本或 baseline。**
- 诚实声明：**本轮没有运行任何测试。** `RT-xx` 状态是静态代码证据判定，只能取 `VIOLATED` / `PARTIAL` / `NOT-VERIFIED`。任何 `RT-xx` 均**未**通过。
- 证据维度分离：静态代码证据 / 动态验收证据 / Owner 批准状态 / CI 门禁状态是四个独立维度。本文只提供第一个；另外三个本轮全部缺失。

## 0. 判定口径与结论摘要

### 0.1 判定口径

| 证据类型 | 含义 | 本文使用位置 |
|---|---|---|
| `DIRECT` | 直接读到违约代码或配置（例如 `default = ["sqlite"]` 字样、同一函数内 `VACUUM`、固定路径构造） | 多数 `VIOLATED` |
| `NAME-ABSENCE` | 契约点名的符号 0 命中，且已用等价名交叉检索 | Port / Evidence / Tool / Taint |
| `STRUCTURAL` | 结构事实（重复定义、公有字段、位置错误）直接可观测 | `NT-01` |
| `NEGATIVE` | 缺少某机制（无 `secure_delete`、无 canary、无 lexical fallback） | `RT-13/14`、`#2182` |

**口径声明**：`NAME-ABSENCE` 与 `NEGATIVE` 是弱证据，只证明"按该名字/该机制不存在"，不单独证明"能力不存在"。凡据此给出 `VIOLATED` 的条目，均附等价名交叉检索或直接代码路径。只能证明结构、不能证明运行时行为的门禁一律写 `NOT-VERIFIED`。**结构存在 ≠ 能力通过；局部拒绝分支存在 ≠ 一致性通过。**

### 0.2 结论摘要

| 项目 | 结果 |
|---|---|
| 必查 9 条款 | `VIOLATED` 8 条，`PARTIAL` 1 条（硬编码扫描） |
| `RT-19` 是否仍违反 | **是**：契约原文"`memory-compiler` removes `rusqlite` & `default = ["sqlite"]`"，两项俱在；8 条 DDL 语句仍在 compiler 源码内 |
| `BR-07` 7 个 Port | 名称命中 **0 / 7**；发现相关代码结构 **7 / 7**；已证明符合 Port 契约 **0 / 7**；其中 3 项连"能力承担者"都无法证明 |
| `NT-01` 四域重复定义 | **2 处**：`CanonicalFenceTargetKind` 在两个 crate 各定义一次；4 个游标/纪元类型全在错误 crate，`memory-domain` 内 0 处 |
| `SqliteUnitOfWork` | 全仓 **0 处** |
| 硬编码疑似点 | **13 处**（10 处直接对应冻结文本点名的校准参数，3 处为相邻发现） |
| 门禁 | 见 §9；实际输出以 CI/PR 记录为准 |

## 1. 检索口径（负向证据的边界）

- 检索根：`crates/`（`*.rs`）；`10-storage-consistency/` 文档与 `tests/` 不计入"生产实现"统计。
- 交叉检索：每个 0 命中结论都配等价名搜索：
  - `EventAcceptancePort` ← `EventStore`（命中）
  - `DAuthorityPort` ← `AuthoritativeForgetFence`（43 处，具体 struct）
  - `CanonicalCommitPort` ← `canonical_commit` / `canonical_commits`（命中数据类型与表，未命中提交接口）
  - `CompileOutboxPort` ← `compile_outbox` / `pending_compile_intents`（命中插入与读取，未命中确认/完成接口）
  - `AdmissionLedgerPort` ← `AdmissionStore`（命中）
  - `PublicationDecisionPort` ← `final_publication_gate`（命中）
  - `GidDecisionPort` ← `gid_ledger` / `replay_gid`（仅命中 replay，未命中 decision 写入）
- 未覆盖：crate 文档注释、`docs/`、`*.md`、非 Rust 实现、生成代码。

## 2. 条款 → 现状 → 判定 → 对应 RT 门禁

| 条款 | 现状（代码证据） | 判定 | 对应 RT 门禁 |
|---|---|---|---|
| **`OD-01` 单一 `brain.sqlite`** | Owner 批准见 `OWNER_RULING_20261201.md:4` 与 `:48`（"单一 `brain.sqlite` 默认 + 共享 `SqliteUnitOfWork`"）。现状是两个**独立要求**都未满足：<br>(a) **单一物理文件**：`crates/brain-cli/src/main.rs:651` `TemporaryDatabase::new("event")`、`:801` `TemporaryDatabase::new("storage")`、`:912` `TemporaryDatabase::new("admission")` 分别构造三个默认库；`:552-577` 的 `--store` / `--event-store` 只覆盖前两个，admission 库恒为独立临时文件。<br>(b) **共享 `SqliteUnitOfWork`**：`SqliteUnitOfWork` 全仓 0 命中；`memory-event-store-sqlite/Cargo.toml:16-18` 只把 `memory-storage-sqlite` 放 `[dev-dependencies]`，正常依赖缺失。<br>同库双句柄：`SqliteEventStore::open(event_database_path)`（`:665`）与 `AuthoritativeForgetFence::open(event_database_path)`（`:1561`）。 | **VIOLATED** | `RT-01`, `RT-19`, `RT-20` |
| **`RT-19` compiler 去 SQLite** | 契约原文（`ARCH_FREEZE...V3.md:155`）："`memory-compiler` removes `rusqlite` & `default = ["sqlite"]`"。`crates/memory-compiler/Cargo.toml:9` 仍声明 `rusqlite = { ..., optional = true }`；`:17` 仍是 `default = ["sqlite"]`；`:18-22` 仍保留 `sqlite` feature 三项映射。`crates/memory-compiler/src/admission.rs:427-486` 仍有 8 条 `CREATE TABLE` 语句（源码声明数，等于 8 张表：`admission_meta`、`producer_registry`、`producer_work`、`dependency_edges`、`publication_receipts`、`canonical_commits`、`authorization_decisions`、`i_attestations`），`memory-event-store-sqlite` 未接收其中任何一张（自有 7 张表见 `authoritative_fence.rs:121,130`、`forget_fence.rs:64,70`、`lib.rs:203,214,219`）。`final_publication_gate` 仍在 `admission.rs:952`。 | **VIOLATED**（仅就"删除 rusqlite 与默认 feature"这一条） | `RT-19`, `RT-20` |
| **`BR-01` / `NT-06` 单写协调者** | `SqliteUnitOfWork` / `ActiveWriteTx` **0 处**（`DIRECT` 结构缺失）。35 处 `transaction_with_behavior(Immediate)` 分布在 10 个 `src` 文件（只证明写入入口分散，**不**证明多个写入权威）；关键点：`fts5.rs:116,216,300,402`、`vector_index.rs:229,333,564,628`、`storage-sqlite/src/lib.rs:479,656,862,1072,1146,1546,1996,2048,2158`、`admission.rs` 8 处、`event-store-sqlite/authoritative_fence.rs:277,452,563`。40 处 `Connection::open`（16 文件），生产路径 8 处：`admission.rs:405,415`、`authoritative_fence.rs:116,168,753`、`forget_fence.rs:95`、`event-store-sqlite/lib.rs:165,184`。逐类写权威归属见 §3.1。 | **VIOLATED** | `RT-01`, `RT-02`, `RT-03` |
| **`BR-07` 7 个 Port** | 见 §3。`memory-event-store/src/lib.rs:67` 只有一个单体 trait `EventStore { accept / status / replay }`；7 个 Port 名称 0 命中。 | **VIOLATED** | `RT-01` |
| **`NT-01` 四域不可互换** | **定义位置**：`PermissionEpoch` 在 `memory-authorization/src/lib.rs:176`；`CanonicalCommitCursor` / `LifecycleEventCursor` / `ForgetFenceCursor` 在 `memory-runtime/src/lib.rs:21,25,27`；`CanonicalFenceTargetKind` **重复 2 处**（`memory-storage-sqlite/src/authoritative_fence.rs:6`、`memory-event-store-sqlite/src/authoritative_fence.rs:77`）；`memory-domain` 内 **0 处**。<br>**构造权限**：3 个 Cursor 均为 `pub u64` 裸字段，外部可直接构造；`PermissionEpoch` 字段私有、无 `From<u64>`/`Default`。<br>**语义不变量**：三个 Cursor 各自 derive `Ord`/`PartialOrd`，同类可比较，但无版本/epoch 绑定字段，无法拒绝回退；`fts5.rs:10` 的 `IndexWatermark` 另带 `generation`。<br>**跨域转换**：全仓无 `impl From<u64>`、无 `fn max(` 落在这些类型上；但裸字段构造绕过了"唯一签发边界"。<br>另 `IndexWatermark` 双定义：`memory-runtime/src/lib.rs:30` 与 `fts5.rs:10`，另有 `DerivedIndexWatermark`（`verified_read.rs:62`）。 | **VIOLATED** | `RT-05`, `RT-06`, `RT-07` |
| **`BR-02` 证据不可伪造** | `AuthorizationEvidence` / `ForgetFenceEvidence` / `CommitEvidence` 三个类型名 0 命中；等价名（`Evidence` 不区分大小写、`verify`、`verified_read`）未找到承担同等职责的类型，因此 10 项证据生命周期（签发者、绑定 Principal/Tenant/Scope/Operation/Epoch/Fence/CanonicalCommit、消费端复验）**全部无代码可查**。V3 要求删除的 seal 陷阱仍在：`memory-runtime/src/verified_read.rs:194` `pub trait AuthorityProvider: private::Sealed`（`verified_read.rs:203-212` 的 docs 明确这是唯一构造入口）。 | **VIOLATED** | `RT-04` |
| **`#2182` 生产检索默认** | 契约原文（`ARCH_FREEZE...V3.md:79`）："**ALL production search paths MUST use `Lexical Fallback`**（FTS5 allowed ONLY for offline/shadow eval ... via feature/flag/env）"。`crates/brain-cli/src/main.rs:1419-1429` 的 `collect_production_candidates` 直接 `search_fts5(Fts5SearchRequest { consistency: Strict })`；FTS5 无 feature/flag/env 门控（`memory-storage-sqlite/Cargo.toml` 无 fts5 feature；`rg 'cfg(feature'` 命中 0；仅 `MEMORY_SQLITE_*` 测试钩子，`lib.rs:1540,2848-2851`）。`Lexical Fallback` 0 实现。**限定**：本条只判"生产检索路径未走 Lexical Fallback 且 FTS5 未隔离"这一项；不判 FTS5 的其余质量属性。Owner 裁决 4 保持 FTS5 `TO_VALIDATE`，`SC-04..18`、`TAB-G1..G5` 与擦除门禁未完成，检索架构本身未验收。 | **VIOLATED**（限定于生产路径隔离） | `RT-02`, `RT-12`, `RT-13`, `RT-14` |
| **`#2206` 向量索引** | 见 §4。 | **VIOLATED** | `RT-01`, `RT-02`, `RT-03` |
| **`[待实测校准]` 硬编码** | 见 §5：13 处硬编码，其中 10 处与冻结文本点名的校准参数直接对应，3 处为相邻发现。**说明**：常量存在本身不构成违约；违约点是这些值已固化且无配置注入入口，与 V3 要求"由 `#2184` 校准套件决定"冲突。 | **PARTIAL** | `RT-08`, `RT-10`, `RT-20` |

## 3. `BR-07` 七端口逐项核验

| Port | V3 职责 | 现状（证据） | 是否 trait / 是否可替换 | 判定 |
|---|---|---|---|---|
| `EventAcceptancePort` | 事件接受的唯一权威入口 | `trait EventStore::accept`（`memory-event-store/src/lib.rs:88`） | 是 trait，但合并了 status/replay | **PARTIAL** |
| `DAuthorityPort` | D 权威决策、Fence/Cursor 签发 | `AuthoritativeForgetFence` 具体 struct（`event-store-sqlite/authoritative_fence.rs`），有实际写入方法 | 否 | **PARTIAL** |
| `CanonicalCommitPort` | Canonical Commit 身份与提交 | 仅命中数据类型（`memory-domain/src/canonical_commit.rs:25,46`）与表（`admission.rs:465`）；未命中提交接口 | 否 | **UNPROVEN** |
| `CompileOutboxPort` | Outbox 持久化、领取、确认、重试 | 仅命中插入（`payload.rs:203`）与只读 `pending_compile_intents`（`lib.rs:331`，测试自述"does not consume"，`lib.rs:691`）；无 ack/complete | 否 | **UNPROVEN** |
| `AdmissionLedgerPort` | Admission Ledger 权威记录 | `AdmissionStore` 具体 struct（`memory-compiler/src/admission.rs:398`），位于错误 crate | 否 | **PARTIAL** |
| `PublicationDecisionPort` | Publication 决策及其持久化 | `final_publication_gate`（`admission.rs:952`） | 否 | **PARTIAL** |
| `GidDecisionPort` | GID 决策与权威来源 | 仅 `GidReplay` / `replay_gid`（`storage-sqlite/src/gid_ledger.rs:43,177`）；无 decision 写入。同 crate 测试 `sc_owner_boundary.rs:177` 自述 "no GID/COC coordinator, ... no terminal-decision authority exists in crates" | 否 | **UNPROVEN** |

统计口径：
- 名称命中：**0 / 7**。
- 发现相关代码结构：**7 / 7**。
- 已证明具备可调用 Port 职责（有实际业务方法、可替换接口）：**4 / 7**（`EventAcceptancePort`、`DAuthorityPort`、`AdmissionLedgerPort`、`PublicationDecisionPort`）。
- 已证明符合"7 个正交 Port trait"形态：**0 / 7**。

整体判定 **VIOLATED**：契约要求 7 个可替换正交 Port；现状是 1 个单体 trait + 若干具体 struct，另 3 项连能力承担者都无证据。

### 3.1 写入权威归属矩阵（`BR-01`）

| 写入类别 | 是否经统一协调者 | 证据 |
|---|---|---|
| Event Acceptance | 否 | `SqliteEventStore::accept` 自起事务（`event-store-sqlite/lib.rs:408`） |
| Admission | 否 | `AdmissionStore` 自持 `Connection`（`admission.rs:405`）并 8 处自起事务 |
| Canonical Commit | 否 | `canonical_commits` 表由 compiler 直接写入（`admission.rs:465`） |
| Forget Fence | 否 | `AuthoritativeForgetFence` 自起事务（`authoritative_fence.rs:277,452,563`） |
| Compile Outbox | 否 | `payload.rs:129` 独立事务插入 |
| Publication | 否 | `final_publication_gate` 在 `AdmissionStore` 事务内（`admission.rs:959`） |
| GID 终态 | 无写入者 | 仅 `replay_gid`（`gid_ledger.rs:177`） |

结论：7 类写入中 6 类各自持有事务边界，1 类无写入者；不存在任何跨类协调者。这与 `#2180` §4 的"ONE `BEGIN IMMEDIATE` → `&mut ActiveWriteTx`"直接冲突。

## 4. `#2206` `SqliteVectorIndex` 逐项核验

| 子项 | 证据 | 静态判定 |
|---|---|---|
| 独立 fence 表 | `vector_index.rs:201-204` `CREATE TABLE vector_forget_fences (memory_id PRIMARY KEY, fence_cursor)` | 本地投影表存在；**是否替代 D 签发未证明**，但与 `#2206` 附录"消除独立 `vector_forget_fences` 权威分叉"的要求方向相反 |
| 本地 fence 合成 | `:631-634` `fence_cursor = MAX(vector_forget_fences.fence_cursor, excluded.fence_cursor)` | 存在本地 MAX 合并（`DIRECT`） |
| 自起写事务 | `:229`、`:333`、`:564`、`:628` | 4 处（`DIRECT`） |
| 陈旧写入拒绝 | `:426` `FenceLag`、`:445` `CommitLag`、`:431-439` `Forgotten` | 已发现三类静态拒绝分支；**完整覆盖率与运行有效性未验证** |
| 读取原子性 | `:673` `unchecked_transaction()`；watermark（`:676`）与 documents（`:700`）与 fence（`:431` 子查询）在同一 `transaction` 句柄上读取 | 静态结构显示同一索引读事务覆盖所列读取；**未做并发/故障注入验收** |
| PermissionEpoch 比较 | `:437-441` 文档 epoch 与 watermark epoch 不等即 `PermissionEpochMismatch` | 仅索引内部数值比较；**不证明两侧来自同一权威 Epoch 来源** |
| Canonical Commit 权威身份 | 只存 `canonical_cursor: i64`，无权威 Commit 身份字段 | 未证明 |
| 跨组件读取原子性 | FTS5 / Vector / ContextVersion / Forget Fence 无共同快照边界 | **未证明**（单索引事务不能代替跨组件一致性） |
| 崩溃恢复一致性 | 无恢复测试运行 | **未验证** |
| `ContextVersion` 与 Forget 竞态 | `load_version` / `load_latest_head` 未做 fence 竞态验收 | **未验证** |

## 5. `[待实测校准]` 硬编码疑似点（13 处）

| # | 位置 | 硬编码值 | 与冻结文本的对应 |
|---|---|---|---|
| 1 | `crates/brain-cli/src/main.rs:51` | `DEFAULT_RECALL_LIMIT = 32` | 候选上限（点名"candidate caps"） |
| 2 | `crates/memory-storage-sqlite/src/fts5.rs:724` | `limit: 20` | 候选上限 |
| 3 | `crates/memory-storage-sqlite/src/lib.rs:53,60,72,78` | `busy_timeout(5s)` / `PRAGMA busy_timeout=5000` | `#2180` §4 "Lock timeout / busy retry limits `[待实测校准]`" |
| 4 | `crates/memory-compiler/src/admission.rs:406-407,416-418` | `busy_timeout 5s` + PRAGMA 5000 | 同上 |
| 5 | `crates/memory-storage-sqlite/src/conflict_store.rs:64,78` | `busy_timeout 5s` | 同上 |
| 6 | `crates/memory-storage-sqlite/src/context_version_store.rs:191-208` | `5000ms` / PRAGMA 5000 | 同上 |
| 7 | `crates/bmcp-server/src/lib.rs:13` | `DEFAULT_MAX_CONCURRENCY = 4` | "concurrency caps" |
| 8 | `crates/bmcp-server/src/lib.rs:14` | `DEFAULT_REQUEST_DEADLINE_MS = 5_000` | "timeout" |
| 9 | `crates/bmcp-server/src/lib.rs:16` | `MAX_REQUEST_BYTES = 1024 * 1024` | token/字节预算 |
| 10 | `crates/memory-context/src/orthogonal/cache_policy.rs:175-178` | `promote_after_steps: 3`、`demote_at_disagreements: 2` | `ProjectionThresholds` 明列 `[待实测校准]` |
| 11 | `crates/memory-authorization/src/break_glass.rs:7-11` | `900s` / `3600s` / `2` | 相邻发现（冻结文本未点名） |
| 12 | `crates/memory-authorization/src/delegation.rs:23` | `MAX_DELEGATION_DEPTH = 4` | 相邻发现 |
| 13 | `crates/memory-authorization/src/payload_binding.rs:28` | `DIMENSIONS = 8` | 相邻发现；与 `#2181` §3 的 7 维绑定不一致，见 §7.5 |

未发现 `k = 8`（`ThinkingWindow.k` 未实现）、`threshold = 0.7`（无浮点阈值）与 `timeout = 30`。

## 6. 补充条款（`#2186` / `BR-05` / `BR-05b` / `NT-07` / `NT-08`）

| 条款 | 现状（代码证据） | 判定 | 对应 RT 门禁 |
|---|---|---|---|
| `#2186` Phase 1 只读面 | `bmcp-server` 只注册 3 个工具：`validate_applied_delivery_evidence`、`digest_applied_delivery_evidence`、`validate_unified_1_2_17_envelope`（`crates/bmcp-server/src/lib.rs:390-392`，catalog `:403-421`，期望快照 `:1250`）。`memory.search_candidates` / `memory.read_verified` 不存在于 BMCP 面。 | **VIOLATED**（限定于 BMCP Phase 1 暴露面） | `RT-15`, `RT-16` |
| `BR-05` 零信任调用方认证 | `CallerAuthenticator` / `AuthenticatedCaller` / `TransportContext` 0 命中；`tools/call` 直接读 `params.name`（`lib.rs:422-427`），无身份派生。 | **VIOLATED** | `RT-15` |
| `BR-05b` 污点传播 | `ProvenanceRecord` / `ContentTrust` / `TaintSet` 0 命中。 | **VIOLATED** | `RT-17` |
| `NT-07` / `NT-08` 单一工具目录 | `ToolDescriptor` / `tool_catalog.rs` 0 命中；目录是 `tools_catalog()` 字符串拼接（`lib.rs:403`），与 dispatch 的 `match name.as_str()`（`:482`）分离；`.github/workflows/` 下 31 个 workflow 中未发现 parity 工作流（`rg -i 'parity|tool_catalog' .github/workflows` 命中 0）。 | **VIOLATED** | `RT-18` |

## 7. 其他取证细节

1. **T1/T2 未解耦**：`storage-sqlite/src/fts5.rs:399` `erase_and_reindex` 在同一个同步调用里完成擦除事务（`:402`）、`wal_checkpoint(TRUNCATE)`（`:482,496`）与 `VACUUM`（`:492`）。`VACUUM` 在 `tx.commit()`（`:480`）之后，但调用方仍等整段返回，`RT-12` 的"不等待 VACUUM"未满足。
2. **checkpoint busy 结果被丢弃**：`fts5.rs:481-489` 把 `PRAGMA wal_checkpoint(TRUNCATE)` 的三个返回列读成元组后**不检查**，busy（`1`）与成功同路径返回，构成"长读者阻塞时静默成功"，`RT-13` 无重试/告警。`secure_delete` 0 命中、canary 0 命中、备份清理 0 命中（`RT-14`）。
3. **`fts5.rs` 的本地 fence 判定**：`:585` 读本地 `canonical_forget_fences`，`:594` 读 `authoritative_canonical_fences`；`upsert_fts5_entry` 在自起事务里先 `Self::is_fenced`（`:113-116`）。违反 `#2181` §2 禁止的 "re-querying potentially stale local Storage Fence projection to override/decide D Authority inside a write tx"。
4. **`IndexWatermark` 三元分裂（`BR-02b`）**：`memory-storage` 无该类型；实际有 `memory-runtime/src/lib.rs:30`（`applied_through: CanonicalCommitCursor`）与 `fts5.rs:10`（`generation: i64`、`applied_canonical_cursor: i64`），另有 `DerivedIndexWatermark`（`verified_read.rs:62`）；无唯一可审计纯转换函数。
5. **证据维度计数不一致**：`payload_binding.rs:28` `DIMENSIONS = 8`，而 `#2181` §3 的跨证据绑定是 7 维。
6. **`AdmissionStore` 自设 PRAGMA**：`admission.rs:407,418` 自行设 `journal_mode=WAL; synchronous=FULL; busy_timeout=5000`，与 `#2180` §4 集中初始化冲突。

## 8. `RT-01..RT-20` 逐门禁状态

| Gate | 状态 | 依据 |
|---|---|---|
| `RT-01` | **VIOLATED** | 无 `SqliteUnitOfWork`（结构缺失）；7 类写入 6 类各自持有事务边界（§3.1） |
| `RT-02` | **VIOLATED** | `fts5.rs:113-116` 写事务内读本地 fence 投影做判定 |
| `RT-03` | **VIOLATED** | §3.1 矩阵：无任何跨类协调者 |
| `RT-04` | **VIOLATED** | 三个 Evidence 类型不存在；seal 陷阱仍在 |
| `RT-05` | **VIOLATED** | 4 类型不在 `memory-domain`；`pub u64` 允许裸构造；`CanonicalFenceTargetKind` 重复 |
| `RT-06` | **NOT-VERIFIED** | 未运行测试；静态上 `PermissionEpoch` 仅私有字段 + `new/value`，无单调推进代码 |
| `RT-07` | **PARTIAL** | `DerivedIndexWatermark` 存在；缺唯一可审计转换函数；`has_gap` 默认路径未审计 |
| `RT-08` | **NOT-VERIFIED** | 未运行测试；多轮排序代码存在 |
| `RT-09` | **NOT-VERIFIED** | 未运行测试；`ThinkingView` 读回隔离未验证 |
| `RT-10` | **NOT-VERIFIED** | 未运行测试；三档 `CachePolicy` 语义等价未验证 |
| `RT-11` | **NOT-VERIFIED** | 未运行测试；尾部轮替未验证 |
| `RT-12` | **VIOLATED** | `erase_and_reindex` 同步执行 `VACUUM`（`fts5.rs:492`） |
| `RT-13` | **VIOLATED** | checkpoint busy 状态被丢弃（`fts5.rs:481-489`），无重试/告警 |
| `RT-14` | **VIOLATED** | 无 `secure_delete`、无 canary、无备份清理 |
| `RT-15` | **VIOLATED** | 无 `TransportContext` / `CallerAuthenticator` |
| `RT-16` | **VIOLATED** | BMCP Phase 1 检索面不存在，无法承担跨租户隔离（限定于该面） |
| `RT-17` | **VIOLATED** | 无 `TaintSet` / `ContentTrust` |
| `RT-18` | **VIOLATED** | 无 `ToolDescriptor`；未发现 parity CI workflow |
| `RT-19` | **VIOLATED** | `rusqlite` + `default = ["sqlite"]` 仍在 |
| `RT-20` | **NOT-VERIFIED** | 未运行测试；14 crate 拓扑对齐不构成 RT-20 任一子项通过 |

> 本表不构成任何 `RT-xx` 通过的证据。`PARTIAL` = 部分子项有静态证据、部分未证明；`NOT-VERIFIED` = 动态验收未执行（不代表无结构缺陷）。

## 9. 门禁口径

- 双语门禁：`python scripts/check_bilingual_docs.py`，环境变量 `BASE_SHA` / `HEAD_SHA`，PR 体声明 `BILINGUAL-MANIFEST: COMPLETE`。
- 文档治理门禁：`python scripts/check_document_management.py --require-changed origin/main`。
- 本文只提供静态取证；**两条门禁的实际输出不在本文断言范围内**。

## 10. 复现命令

```powershell
git fetch origin
git log -1 --format=%h origin/main
rg -n "SqliteUnitOfWork|transaction_with_behavior|Connection::open" crates
rg -n "pub trait" crates/memory-event-store/src
rg -n "pub struct (PermissionEpoch|ForgetFenceCursor|CanonicalCommitCursor|LifecycleEventCursor)" crates
rg -n "AuthorizationEvidence|ForgetFenceEvidence|CommitEvidence|AuthorityProvider" crates
rg -n "search_fts5|lexical.?fallback" crates
rg -n "vector_forget_fences|secure_delete|VACUUM" crates
rg -n "TemporaryDatabase::new" crates/brain-cli/src/main.rs
```
