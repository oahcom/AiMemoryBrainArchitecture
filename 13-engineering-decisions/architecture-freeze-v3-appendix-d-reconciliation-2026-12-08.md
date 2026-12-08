---
document_metadata:
  domain: architecture
  role: reference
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
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# V3 附录 D 核销记录（2026-12-08）

## 1. 范围、基线与权威来源

本文是 `#3012` 的伴生核销台账，不修改、替代或重新批准 `architecture-freeze-v3-contract.md`。本文自身保持 `decision_status: Draft` 与 `canonical_status: Non-Canonical`；它是证据索引，不是新的架构决策。

本次审查基线为 `origin/release/2026-12-08 @ b8a19a0b06ae1704bb2fb061dcde3bf07daa7159`。工作分支包含该发布基线；核验只读仓库内容。本文不修改 `crates/**`、`scripts/ci/**`、`.github/**` 或 V3 冻结契约文件。

`13-engineering-decisions/architecture-freeze-v3-contract.md` 附录 D 是冻结依赖矩阵与历史冲突登记的规范载体。`scripts/ci/crate_layers.json` 是当前 CI 分层规则/编号的实现规则来源。两者职责不同：CI JSON 不重写 V3 依赖边集合，V3 也不把 CI 编号差异自动变成新规范。

当前 JSON 实测：`rules_version=4`；`baseline.declared_normal_edges=38`；`baseline.declared_optional_edges=0`；`baseline.dev_edges=19`；`baseline.known_violations=0`。层级为 L0 `memory-domain`；L1 `memory-storage`、`memory-event-store`、`memory-authorization`、`bmcp-protocol`；L2 `memory-storage-sqlite`、`memory-context`；L3 `memory-event-store-sqlite`、`memory-store`、`agent-integration`；L4 `memory-runtime`、`memory-compiler`、`brain-cli`、`bmcp-server`。`brain-bench` 是 out-of-scope benchmark-only package，不计入 14 个 crate。

## 2. Appendix D 十六项冲突核销

下表的 Cargo 行号为本轮核对的 manifest 证据。`SUPERSEDED` 表示历史描述已被当前 V3/CI 规则或迁移事实取代，不表示修改冻结契约。

### A 组：规则例外（1）

| # | 依赖边 | 证据 | 裁定 |
|---|---|---|---|
| A1 | `agent-integration -> memory-runtime` | `crate_layers.json:76-93` 的 `DEP-UP-04` 唯一例外；`crates/agent-integration/Cargo.toml:11-14` 当前未声明 | `SUPERSEDED`：仅规则冲突已解决；V3 目标要求保留 |

### B 组：十二项旧基线冲突/漏登（12）

| # | 依赖边 | 当前证据 | 裁定 |
|---|---|---|---|
| B1 | `bmcp-server -> memory-authorization` | dev edge；`Cargo.toml:16` | 保留 V3 |
| B2 | `bmcp-server -> memory-domain` | normal edge；`Cargo.toml:10` | `SUPERSEDED` |
| B3 | `bmcp-server -> memory-event-store` | 未登记；`Cargo.toml:8-14` 未声明 | 保留 V3 |
| B4 | `bmcp-server -> memory-event-store-sqlite` | 未登记；`Cargo.toml:8-14` 未声明 | 保留 V3 |
| B5 | `bmcp-server -> memory-runtime` | dev edge；`Cargo.toml:18` | 保留 V3 |
| B6 | `bmcp-server -> memory-storage` | dev edge；`Cargo.toml:17` | 保留 V3 |
| B7 | `bmcp-server -> memory-storage-sqlite` | normal edge；`Cargo.toml:11` | `SUPERSEDED` |
| B8 | `bmcp-server -> memory-store` | normal edge；`Cargo.toml:12` | `SUPERSEDED` |
| B9 | `memory-compiler -> memory-authorization` | 未登记；`Cargo.toml:8-15` 未声明 | 保留 V3 |
| B10 | `memory-compiler -> memory-store` | normal edge；`Cargo.toml:12` | `SUPERSEDED` |
| B11 | `memory-event-store-sqlite -> memory-storage-sqlite` | normal edge；`Cargo.toml:11`；仅共享 `SqliteUnitOfWork` | `SUPERSEDED`：共享事务句柄范围受限 |
| B12 | `memory-runtime -> memory-store` | normal edge；`Cargo.toml:10` | `SUPERSEDED`：符合当前 V3 依赖 |

### C 组：三项历史接受冲突（3）

| # | 依赖边 | 当前证据 | 裁定 |
|---|---|---|---|
| C1 | `agent-integration -> memory-context` | normal edge；`Cargo.toml:12` | `SUPERSEDED`：V3 允许经验证的 Context 边界 |
| C2 | `memory-compiler -> memory-storage` | 未登记；`Cargo.toml:8-15` 未声明 | `SUPERSEDED / DISALLOWED (D.5.2)` |
| C3 | `memory-runtime -> memory-storage` | 未登记；`Cargo.toml:6-10` 未声明；已由 `9f3f3e8ae7` / PR #2643 迁移到 `memory-store` | `SUPERSEDED` |

非冲突核对项：`memory-compiler -> memory-event-store` 是普通生产依赖（`Cargo.toml:11`），并有 dev `testing` feature（`:19`），不是 optional-only；`memory-compiler -> memory-event-store-sqlite` 保留 `DEP-ADAPTER-02` ratchet。B11 仅允许共享 `SqliteUnitOfWork` 句柄，不授权任意 Storage 职责。



### 2.1 逐边核销说明

- **A1 — `agent-integration -> memory-runtime`**
  - 规则证据：`scripts/ci/crate_layers.json:76-93`，`DEP-UP-04` 的 exceptions 数组仅含此边。
  - Manifest 证据：`crates/agent-integration/Cargo.toml:11-14` 未声明该生产依赖。
  - 结论只覆盖规则禁令冲突；不得声称 Cargo 生产边已经落地。
  - V3 冻结目标不变，后续实现仍须遵循原有审批与验收。
- **B1 — `bmcp-server -> memory-authorization`**
  - JSON 归类：`baseline.dev_edges`，不是 normal edge。
  - Manifest 位置：`crates/bmcp-server/Cargo.toml:16`，位于开发依赖区。
  - 处置：保留 V3；不得将 dev edge 误报为生产依赖。
- **B2 — `bmcp-server -> memory-domain`**
  - JSON 归类：`baseline.declared_normal_edges`。
  - Manifest 位置：`crates/bmcp-server/Cargo.toml:10`，normal dependency。
  - 处置：历史冲突标签 `SUPERSEDED`；本记录不变更 Cargo。
- **B3 — `bmcp-server -> memory-event-store`**
  - JSON 基线未登记该 normal edge。
  - `crates/bmcp-server/Cargo.toml:8-14` 未声明该依赖。
  - 处置：保留 V3 目标要求，不据此补写 Cargo 边。
- **B4 — `bmcp-server -> memory-event-store-sqlite`**
  - JSON 基线未登记该 normal edge。
  - `crates/bmcp-server/Cargo.toml:8-14` 未声明该依赖。
  - 处置：保留 V3 目标要求；不得将 SQLite adapter 引用解释为已存在依赖。
- **B5 — `bmcp-server -> memory-runtime`**
  - JSON 归类：`baseline.dev_edges`。
  - Manifest 位置：`crates/bmcp-server/Cargo.toml:18`，dev dependency。
  - 处置：保留 V3；dev 边与生产矩阵分开记录。
- **B6 — `bmcp-server -> memory-storage`**
  - JSON 归类：`baseline.dev_edges`。
  - Manifest 位置：`crates/bmcp-server/Cargo.toml:17`，dev dependency。
  - 处置：保留 V3；此项不授权生产依赖。
- **B7 — `bmcp-server -> memory-storage-sqlite`**
  - JSON 归类：`baseline.declared_normal_edges`。
  - Manifest 位置：`crates/bmcp-server/Cargo.toml:11`，normal dependency。
  - 处置：历史冲突标签 `SUPERSEDED`；不修改冻结矩阵。
- **B8 — `bmcp-server -> memory-store`**
  - JSON 归类：`baseline.declared_normal_edges`。
  - Manifest 位置：`crates/bmcp-server/Cargo.toml:12`，normal dependency。
  - 处置：历史冲突标签 `SUPERSEDED`；以 V3 规范边集合为准。
- **B9 — `memory-compiler -> memory-authorization`**
  - JSON 基线未登记该 normal edge。
  - `crates/memory-compiler/Cargo.toml:8-15` 未声明该依赖。
  - 处置：保留 V3 要求；未声明事实不等于取消规范要求。
- **B10 — `memory-compiler -> memory-store`**
  - JSON 归类：`baseline.declared_normal_edges`。
  - Manifest 位置：`crates/memory-compiler/Cargo.toml:12`，normal dependency。
  - 处置：历史冲突标签 `SUPERSEDED`；保留当前依赖事实。
- **B11 — `memory-event-store-sqlite -> memory-storage-sqlite`**
  - JSON 归类：`baseline.declared_normal_edges`。
  - Manifest 位置：`crates/memory-event-store-sqlite/Cargo.toml:11`。
  - 处置：`SUPERSEDED`，用途严格限于共享 `SqliteUnitOfWork` 句柄。
- **B12 — `memory-runtime -> memory-store`**
  - JSON 归类：`baseline.declared_normal_edges`。
  - Manifest 位置：`crates/memory-runtime/Cargo.toml:10`，normal dependency。
  - 处置：`SUPERSEDED` 的历史冲突已被迁移事实解决；不恢复 `memory-storage` 依赖。
- **C1 — `agent-integration -> memory-context`**
  - JSON 归类：`baseline.declared_normal_edges`。
  - Manifest 位置：`crates/agent-integration/Cargo.toml:12`。
  - 处置：`SUPERSEDED`；通过已验证 Context 边界使用不绕过 Runtime 权威。
- **C2 — `memory-compiler -> memory-storage`**
  - JSON 未登记该边；`crates/memory-compiler/Cargo.toml:8-15` 未声明。
  - V3 Appendix D.5.2 未包含该依赖。
  - 处置：`SUPERSEDED / DISALLOWED`，不得重新引入。
- **C3 — `memory-runtime -> memory-storage`**
  - JSON 未登记该边；`crates/memory-runtime/Cargo.toml:6-10` 未声明。
  - 迁移证据：`9f3f3e8ae7` / PR #2643 将依赖迁移到 `memory-store`。
  - 处置：`SUPERSEDED`；Runtime 经 `memory-store` 消费规范存储能力。

### 2.2 分类规则与边界

1. `declared_normal_edges`、`declared_optional_edges` 与 `dev_edges` 是三个独立集合，不可合并推断。
2. `declared_optional_edges=0` 表示当前规则基线没有 optional edge；不能把 dev-only 依赖叫作 optional。
3. 未登记/未声明表示当前基线或 manifest 中没有该边，不等于 V3 目标要求已被删除。
4. `SUPERSEDED` 是对历史描述的核销状态，不是仓库写操作，也不代表已完成实现。
5. `DISALLOWED` 表示不应恢复该依赖；它不是等待 Owner 补批的状态。
6. Cargo 行号用于定位本次读取的 manifest；后续文件编辑可能改变行号，审查应以对应 head SHA 的文件为准。
7. 本附录不新增 crate、不新增 CI 规则，也不改变 `crate_layers.json` 中的任何边。
8. V3 冻结契约文件保持原样；本附录仅建立伴生证据台账。

### 2.3 核验方法与证据限制

- 先读取最新活动发布分支，再在其精确 head 上检查 JSON、冻结矩阵与 Cargo manifest。
- 依赖分类以 JSON 的嵌套 `baseline` 数组为准，不以顶层字段猜测。
- 每条边同时记录规范/规则登记状态与 Cargo 声明状态，避免把目标依赖与现状混为一谈。
- `normal`、`optional`、`dev` 仅按实际 manifest section 分类。
- 例外必须精确匹配 `from`、`to` 与规则 ID；不从一个例外推导同层其他边获准。
- 行号仅为该基线的定位证据，不构成稳定标识；审查时应固定 commit SHA。
- 任何未在仓库找到的外部材料均标记缺失，不补写、不重构、不根据相邻编号推测。
- 本记录没有运行 Rust 构建或测试，也不据此宣称实现完成。
- 本记录不更改 V3 冻结契约的任何内容或审批状态。
- 本记录不对未列入精确文件清单的文档提出隐含修改要求。

## 3. A-1：三向层号差异的权威裁定

冻结契约中文矩阵将 `memory-context`、`agent-integration`、`bmcp-protocol`、`bmcp-server`、`brain-cli` 标为 `—`（对应 `architecture-freeze-v3-contract.md:192,198-201`）。英文矩阵分别显示 `L1`、`L4`、`Protocol`、`Composition root`、`Composition root`（`.en.md:176,182-185`）。CI JSON 则将 `bmcp-protocol` 置于 L1（JSON `:9-14`）、`memory-context` 置于 L2（`:15-18`）、`agent-integration` 置于 L3（`:19-23`），并将 `memory-runtime`、`memory-compiler`、`brain-cli`、`bmcp-server` 置于 L4（`:24-29`）。

裁定：CI/分层编号以 `scripts/ci/crate_layers.json` 为规则权威；`agent-integration` 的编号为 L3，且 `DEP-UP-04` 仅有 `agent-integration -> memory-runtime` 这一条例外。V3 冻结决策三的依赖边集合及其架构要求保持不变。不得用层号差异推导或改写依赖边。

## 4. BR-06 来源台账

在基线 `b8a19a0b06ae1704bb2fb061dcde3bf07daa7159` 上执行仓库范围 `git grep -n 'BR-06'`，共得到 32 个命中，分布于以下 7 个文件（以下为全部精确行号）：`13-engineering-decisions/architecture-freeze-v3-contract.md:43,50,94,1234,1238,1242,1244-1245`；`13-engineering-decisions/architecture-freeze-v3-contract.en.md:45,864,866,868`；`14-ai-development/work-items/AID-2027-017/manifest.yaml:2,9,33,53,88`；`14-ai-development/work-items/AID-2027-017/prompt-v1.md:3,11,29-30,32`；`14-ai-development/work-items/AID-2027-017/session-evidence.md:49,51,64,71`；`14-ai-development/work-items/AID-2027-018/prompt-v1.md:584,586,588,590-591`；`14-ai-development/work-items/INDEX.md:618`。其中冻结契约命中是 BR-06 编号/状态与“不推断、不补写”的待核验记录；AID-2027-017/018 的命中是任务、提示词和回顾性证据引用，不是独立原始红队发现文本。故仓内没有可作为独立原文的 BR-06 红队材料，结论为 `NOT-IN-REPO`；不得把这些引用或相邻 BR 内容包装成原文，也不得虚构仓外原文。

**Status: `NOT-IN-REPO`.** 本附录不虚构仓外 BR-06 原文，也不从相邻 BR 编号推测其内容。待获得权威红队来源后再进行原文核验。

## 5. 关联文档同步索引

### 本 PR（#3057）已同步的关联文档

以下 3 份关联文档已由本 PR 同步；连同本附录的中英文版本，共构成本 PR 精确的 5 个变更文件：

- `01-system-architecture/system-overview.md` 与 `docs/{en,zh-CN}/01-system-architecture/system-overview.md`：补齐 `memory-runtime` 映射，注明 14 个规范 crate 与 benchmark-only package 的边界。

### 延期至后续 PR 同步的重叠文档（本 PR 未修改）

以下 6 份重叠文档延期处理，待 `#3046`、`#3047` 与 `#3051` 合入后再同步；它们均不属于本 PR 的变更范围：

- `ARCHITECTURE_ROADMAP.md`
- `04-memory-compiler/module-baseline-and-redlines.md` 与 `04-memory-compiler/module-baseline-and-redlines.zh-CN.md`
- `05-memory-runtime/runtime-overview.md` 与 `docs/{en,zh-CN}/05-memory-runtime/runtime-overview.md`

本附录只记录证据与同步位置，不改变各关联文档原有 frontmatter 审批状态，不声称实现或 CI 已通过。
