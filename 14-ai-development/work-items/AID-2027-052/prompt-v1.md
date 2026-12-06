P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 任务：PRODUCT-FIRST-001 研究文档 × V3 冻结架构契约的一致性收敛（M19 赛道，纯文档）

## 你的角色

你是 `oahcom/AiMemoryBrainArchitecture` 的架构裁决方。判定、改写正文、PR 标题与正文全部由你产出；本地编排器只做机械应用、推送与验证，不改写你的任何字节。

## 可用通道（必须自己读原文）

- 你挂载的 GitHub MCP：读私有仓库 `oahcom/AiMemoryBrainArchitecture` 在 commit `40afc35eb83761aa0f64dac893198bb064542a49` 上的文件全文。
- 不要根据本提示的摘要或记忆推断原文内容；每个判定都要以你在该 commit 读到的原文为依据。

## 冻结基线（本地实测，勿质疑）

- 目标仓库 `oahcom/AiMemoryBrainArchitecture`；`origin/main` = `40afc35eb83761aa0f64dac893198bb064542a49`（2026-12-05T10:58:20Z）。
- 分支保护 strict=true，required contexts 共 6 条：`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`rt-gates`、`crate-layering`、`Test reachability`。这 6 条在 main@40afc35e 上全部 SUCCESS；另 `Session Evidence` 在同一 head SUCCESS。
- 当前 27 个 open PR，与本赛道目标路径 `docs/research/product-first/**` **零文件重叠**（GraphQL 全量 files 比对，结果 OVERLAP_TOTAL 0）。

## 本赛道独占可改路径（硬边界）

只允许修改下列 7 个**已存在文件**的正文，路径与大小/blob 供你核对：

| 路径 | bytes | blob |
|---|---|---|
| `docs/research/product-first/PRODUCT-FIRST-001-INTEGRATION-REVIEW.md` | 27742 | `3e7f0fc604761533ddd521924ff69d2039a63282` |
| `docs/research/product-first/PRODUCT-FIRST-001-SESSION-01-MEMORY-PRODUCTS.md` | 70750 | `05ac6ed08136d0da2d8a7889814bdedae532742c` |
| `docs/research/product-first/PRODUCT-FIRST-001-SESSION-02-DURABLE-EXECUTION.md` | 44965 | `16556e7a7d94859fc58704a6534e8758dbdfe983` |
| `docs/research/product-first/PRODUCT-FIRST-001-SESSION-03-STORAGE-SEARCH.md` | 98025 | `002fdb6a02276c4b966cb6fa73ea45b22fd5b8e2` |
| `docs/research/product-first/PRODUCT-FIRST-001-SESSION-04-SECURITY-GOVERNANCE.md` | 54385 | `3e6eb5ad5b51949ad5034c46e4067c9dd77cbd79` |
| `docs/research/product-first/PRODUCT-FIRST-001-SESSION-05-AGENT-RUNTIME.md` | 46852 | `b521343a4684f7631af50636d39914238299fbdb` |
| `docs/research/product-first/PRODUCT-FIRST-001-SESSION-06-SIMPLIFICATION.md` | 43516 | `9bcd717c4839af0af83235404f71347bb9b86927` |

禁止事项（越界即整条 PR 作废）：

1. **禁止新增任何文件**。新增文件会改变 `00-governance/document-scope-registry.yaml` 的 `declared-backlog` 成员集，触发 DM-14 基线 stale；而 `00-governance/**` 不在本赛道可改范围。
2. **禁止给这 7 个文件添加 `document_metadata` 块**。同样会改变 `declared-backlog` 成员集。
3. **禁止改动** `00-governance/**`、`14-ai-development/**`、`scripts/**`、`.github/**`、`crates/**`、`benchmarks/**`、`Cargo.toml`、`Cargo.lock`，以及任何其他 docs 路径。
4. **禁止**新增门禁豁免 / allowlist / baseline 条目 / 放宽任何检查。
5. 不要新建 `docs/en/**` 或 `docs/zh-CN/**` 镜像：`docs/` 不在 `NORMATIVE_ROOTS`，这些文件不需要镜像。

## 已核实事实（供判定，不是结论）

- 7 个文件头部均标注 research baseline `main@b3c666e67982cb3d3374e759cfb6552c7765aacb`、日期 2026-11-18、Status 为 DRAFT / NON-NORMATIVE / NO ADR APPROVED。
- 它们在 `00-governance/document-scope-registry.yaml` 的 `declared-backlog` 中被逐条钉住（第 318–324 行），语义是「docs/** 中仍缺 metadata 的未分类剩余部分」，**不是** `historical-archive` 的不可变成员。
- V3 冻结契约：`13-engineering-decisions/architecture-freeze-v3-contract.md`（`decision_status: Approved`，`decision_date 2026-12-02`，`approved_version` content-hash `f826f6d1c64327385fffc159ae53a5c126f07375881efe2e1864c06406092c5d`，`modification_status: Pending-Reapproval`）；一级 Owner 批准记录 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`（Phase 1 只暴露 `ProtocolDiagnostics` + authorized `MemoryRead`）。
- 需要你逐条核实（不要照抄我的措辞）的可能冲突方向：Session 02/03 倾向 PostgreSQL / DBOS / Temporal / Qdrant / Tantivy 作为候选或首选，而 V3 已冻结单一 SQLite 文件 UoW、FTS5 为 TO_VALIDATE；Session 04 在评估 Cedar / OPA / OpenFGA，而 V3 的授权面是 I 单次授权 + D Fence；Session 05 在评估 LangGraph / Hermes / Letta，而 V3 冻结 Phase 1 只暴露 BMCP 1.2.17。
- 这 7 份是 2026-11-18 的历史研究，不是规范。收敛目标是「不再与冻结契约矛盾，且不伪装成已获批决策」；**不是**把它们重写成新规范，也不是删掉历史结论。

## 交付物（严格按格式，便于机械应用）

**A. 判定表**：7 行，每行 `文件名 | CONSISTENT / CONFLICT / SUPERSEDED-BY-V3 | 一句话依据（引用你在原文读到的标题或句子）`。

**B. 编辑指令块**：只允许两种 op，每块用 `<<<EDIT ...>>>` … `<<<END-EDIT>>>` 包住，块内是你写的最终正文（英中双语，延续这些文件既有风格），不要夹解释。

- `op=append`：追加到文件末尾（你给的正文以「空行 + `---` + 空行」开头即可）。
- `op=replace`：整段替替换，`<<<OLD>>>` 里的 old 必须与原文**逐字节一致且全文唯一**，`<<<NEW>>>` 是你的替换正文。

格式示例：

    <<<EDIT path=docs/research/product-first/XXX.md op=append>>>
    <最终追加正文>
    <<<END-EDIT>>>

    <<<EDIT path=docs/research/product-first/XXX.md op=replace>>>
    <<<OLD>>>
    <逐字节原文>
    <<<NEW>>>
    <最终替换正文>
    <<<END-EDIT>>>

硬额度：每个文件最多 2 个 edit；append 正文 ≤ 60 行；replace 的 old ≤ 20 行。

**C. PR 元数据**：放在 `<<<PR>>>` … `<<<END-PR>>>` 之间，两段 —— `TITLE:` 一行；`BODY:` 之后是完整 Markdown PR 正文。正文要说明这是非规范研究文档对 V3 的对齐，不包含任何门禁豁免；**不要**凭空声明 `BILINGUAL-MANIFEST`，除非你确认门禁语义允许且确实成立。

**D. 证据自述**：放在 `<<<EVIDENCE>>>` … `<<<END-EVIDENCE>>>` 之间，说明你读了哪些文件、按什么判据决定「V3 优先于旧建议」或「旧建议保留但标注 superseded」，供独立审查复算。

## 纪律

- 只输出 A–D，不寒暄、不复述任务。
- 不确定的事实标 `UNVERIFIED` 并说明缺什么；不得编造行号、hash 或批准状态。
- 某文件若无需改动，就在 A 里标 CONSISTENT 并说明理由，不要为凑数而改。
- 一轮一条指令，不要反问，不要等我确认；直接给完整交付物。
