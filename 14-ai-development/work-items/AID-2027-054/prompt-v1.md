P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 任务 M17-01：13-engineering-decisions 决策登记簿（中英）收敛 —— 第一切片

你是唯一作者。我是本地编排器，只做落盘、编译/校验、PR 收敛，不改写你的正文。

## 基线（我已实测）

- `origin/main` = `40afc35eb83761aa0f64dac893198bb064542a49`（远端 API 与本地 remote-tracking 均一致）。
- 工作树：`D:\code\wt-old-M17`，分支 `docs/pure-arch-m17-adr-13-core`，干净。
- 本轮你只能改这两个文件的内容：
  - `13-engineering-decisions/decision-register.md`
  - `13-engineering-decisions/decision-register.en.md`
- 严禁触碰：`13-engineering-decisions/rt-evidence-ledger*`、`13-engineering-decisions/architecture-freeze-v3-contract*`、`README*`、`technology-architecture-blueprint.md`、`crates/**`、`00-governance/**`、`14-ai-development/**`、`scripts/**`、`.github/**`。本轮之后另开切片处理 README 与蓝图。

## 我实测到的结构事实（这是本切片要解决的问题）

| 文件 | 行数 | 一至三级标题数 | 表格行数 |
|---|---|---|---|
| `decision-register.md` | 120 | 10 | 48 |
| `decision-register.en.md` | 305 | 13 | 47 |

中文登记簿是**表格式登记簿**（B 类表、Fact/Claim 表、C 类表、5.1 业主 Phase 1 裁决表、跨分区 ADR 表），英文登记簿却是**按记录分节的旧式文档**，两者不是镜像：

- 中文标题序列：`1 目的与使用规则` → `2 状态词汇` → `3 B 类决策记录` → `4 B 类 Fact/Claim 身份记录` → `5 C 类决策记录` → `5.1 业主 Phase 1 裁决记录（2026-12-01）` → `6 跨分区 ADR 索引` → `7 阅读与解释限制` → `8 当前登记结论`。
- 英文标题序列：`1 Purpose and interpretation` → `### Status vocabulary` → `2 B-ADR-001 — Domain Model Decision Record` → `### 2.1 Qualifications` → `3 B-ADR-FACT-CLAIM-001` → `4 C Agent Integration Decision Record` → `### 4.2 Phase 1 Owner Rulings (2026-12-01)` → `### 4.1 Qualifications`（**4.2 出现在 4.1 之前**）→ `5 ADR-RUN-001 through ADR-RUN-004` → `### 5.1 Original status preservation` → `6 Register change semantics` → `7 Register maintenance`。
- 标识集合差异（我用正则抽取，按 token 计）：中文登记簿 17 个标识；英文登记簿 22 个，多出 `ADR-001`、`ADR-RUN-001-`、`ADR-RUN-002-`、`ADR-RUN-003-`、`ADR-RUN-004-`（尾部多一个连字符，属脏 token）；中文没有英文独有的实体 ADR。
- 中文登记簿有 `B-DEC-001`…`B-DEC-012` 与 `C-DEC-001`…`C-DEC-011`；英文登记簿没有这些表格式行。

## 第二个实测事实：核心 ADR 完全没有被登记

`technology-architecture-blueprint.md` 第 15 节原文写：

> Create the following ADRs under 13-engineering-decisions after owner review:
> 1. ADR-TEC-001 — Primary transactional database and transaction model.
> 2. ADR-TEC-002 — Canonical persistence, event/outbox, and blob storage layout.
> 3. ADR-TEC-003 — Lexical search engine selection.
> 4. ADR-TEC-004 — Vector index and hybrid retrieval architecture.
> 5. ADR-TEC-005 — Embedding and reranker inference backend.
> 6. ADR-TEC-006 — Local generative inference backend and GPU scheduling.
> 7. ADR-TEC-007 — BMCP encoding, transport, and schema compatibility.
> 8. ADR-TEC-008 — Observability, audit, and diagnostics stack.
> 9. ADR-TEC-009 — Local deployment, process boundaries, and upgrade model.
> 10. ADR-TEC-010 — Backup, restore, encryption, and key management.

`decision-register.md` 与 `decision-register.en.md` 里**没有任何 `ADR-TEC-*` 条目**（正则抽取：中文 0 个，英文 0 个）。也就是说：蓝图要求创建的 10 个核心 ADR，登记簿既没有登记它们的存在，也没有登记它们的“尚未创建/待业主评审”状态。

蓝图同表（第 643–660 行）给出了对应技术决策的初始建议与状态，可作为登记限定语的**唯一**依据，不得自行加码：

| ID | Decision | Initial recommendation | Status |
|---|---|---|---|
| TEC-001 | Core language | Rust | DECIDED direction |
| TEC-002 | Async runtime | Tokio | RECOMMENDED |
| TEC-003 | Primary transactional store | SQLite + WAL for single-node prototype | CANDIDATE / TO_VALIDATE |
| TEC-004 | Multi-writer/remote database | PostgreSQL evolution path | CANDIDATE |
| TEC-005 | Blob storage | Content-addressed local filesystem plus metadata | RECOMMENDED |
| TEC-006 | Full-text index | FTS5 first; Tantivy comparison | DECIDED / FROZEN |
| TEC-007 | Vector index | Embedded ANN (e.g. usearch) versus sqlite-vec | OPEN |
| TEC-008 | Cache | Moka in-process | RECOMMENDED |
| TEC-009 | Embedding inference | ONNX Runtime where compatible artifacts exist | CANDIDATE |
| TEC-010 | Local generative inference | llama.cpp-compatible backend | CANDIDATE |
| TEC-011 | Model abstraction | Capability-based provider interfaces | RECOMMENDED architecture |
| TEC-012 | Protocol encoding | JSON initial candidate; binary alternative retained | OPEN / H-owned |
| TEC-013 | Transport | HTTP/local IPC adapter abstraction | OPEN / H-owned |
| TEC-014 | Observability | tracing + metrics facade; OpenTelemetry/Prometheus exporters | RECOMMENDED |
| TEC-015 | Secrets/crypto | OS key store where available; vetted crypto libraries | OPEN / I-owned |
| TEC-016 | Deployment | Local modular monolith + optional inference worker | CANDIDATE |
| TEC-017 | Schema migration | Versioned SQL migrations and compatibility checks | RECOMMENDED |
| TEC-018 | Queue/outbox | Transactional outbox + durable DB-backed workers initially | CANDIDATE |

蓝图第 91 行另有原文：

> B's Fact/Claim ADR remains ADR-BLOCKED; no schema or wire field depending on its unresolved choice may be frozen.

## 你要交付的

1. **中文登记簿**：完整替换内容（我会原样落盘），要求：
   - 保留现有全部行、标识、状态限定与措辞语义（不得改写、不得删除、不得升级任何 `CANDIDATE`/`OPEN`/`BLOCKED`/`RECOMMENDED`）。
   - 新增一节（位置由你定，建议在跨分区 ADR 索引之前）登记 `ADR-TEC-001`…`ADR-TEC-010`，并**如实**标注它们当前的实际状态：蓝图写的是“Create the following ADRs after owner review”，因此这些 ADR **尚不存在、尚无正文、未经业主评审**。你必须给出一个能表达这一点的登记口径，并说明为何该口径不构成对 ADR 的批准或创建。若你需要新增状态值（例如 `PLANNED` / `NOT_CREATED`），必须在同一份交付里给出该状态的定义、与既有 8 个状态词的关系，以及为何不能用既有词表达。
   - `ADR-BLOCKED`（Fact/Claim）必须保留为 `BLOCKED`，不得因为新增 `ADR-TEC` 节而改变其限定。
   - 不得引入任何蓝图之外的实现结论（例如不得写“已选定 Tantivy”“已选定 PostgreSQL”）。
2. **英文登记簿**：完整替换内容，且必须是中文登记簿的**结构化镜像**：
   - 标题层级、标题顺序、节号一一对应（禁止再出现 `4.2` 在 `4.1` 之前）；
   - 表格形状与中文一致：同样的列、同样的行序、同样的标识；
   - 状态词与限定语逐条语义等价（英文可用 `DECIDED`/`RECOMMENDED`/`CANDIDATE`/`BLOCKED`/`OPEN`/`SUPERSEDED`/`WITHDRAWN`/`OUT_OF_SCOPE`，若新增状态则与中文同名）；
   - 删除英文侧脏 token（`ADR-001`、带尾部连字符的 `ADR-RUN-00x-`）；
   - 英文侧原有的、中文侧没有的实体内容（如 `B-ADR-001` 分节里的限定语）**不得丢失**：要么并入对应表格行的限定语，要么在表格后以“Qualifications”小节保留，并在交付说明里指出它被搬到了哪里。
3. **对等性自检清单**（放在代码块外）：中文/英文的标题列表（逐行）、表格行数、标识集合差集（应为空）。这份清单我会用脚本复核，必须与正文实际内容一致。

## 输出格式

只输出一个 ```markdown 围栏块，顺序固定：

```
# M17-01 交付
## 0. 决策与取舍（≤200 字：新增状态词？为何；英文实体内容搬到哪里）
## 1. FILE: 13-engineering-decisions/decision-register.md（完整内容）
## 2. FILE: 13-engineering-decisions/decision-register.en.md（完整内容）
## 3. 对等性自检（标题列表/行数/差集）
```

约束：不得输出工具调用 JSON；不得省略正文（禁止 `...`）；不得改动本切片范围外的任何文件；不得声称已运行测试或已合并。BILINGUAL-MANIFEST 由我在落盘后判定，你只需保证结构对等。
