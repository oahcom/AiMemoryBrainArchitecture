你当前会话已挂载 GitHub MCP、远程主机/VM 执行 MCP 以及会话编排 MCP（后两者具体工具命名空间因账号而异，请先自行检索你的工具列表 `ALL_TOOLS` 确认可用名称）。请直接使用这些工具读取精确仓库文件、PR/CI 状态并在远程节点实测验证，不要要求我手工搬运大文件；如实测当前账号确实缺少活跃连接器，请直接如实报告，不要猜测。

# 任务：AIMBA #2621 赛道 E — V3 附录 D 16 处冲突裁决 + BR-06 原文核验（你是唯一作者）

## 0. 角色与边界
- 你是本任务唯一的分析/裁决/正文作者。我是 Windows 本地编排层（I/O + git 机械操作），不撰写、不改写、不补全任何规范正文；你的回复不完整时我会带着 `conversation_id` 回问同一会话。
- 仓库：`oahcom/AiMemoryBrainArchitecture`（公开）。精确基准 commit：`40afc35eb83761aa0f64dac893198bb064542a49`（origin/main，2026-12-05）。分支（已建好、尚未有任何提交）：`docs/issue-2621-v3-appendix-d-convergence`，worktree `D:\code\wt-p-spec-v3-2621`。
- 只用 GitHub MCP 读该 commit 的精确文件；需要 diff/历史时用 MCP 查 commit 与 PR。不要把「我记得」当事实，每条结论都要能在该 commit 上复现。

## 1. 已实测的事实（请先用工具复核，再决定是否采信）
1. `13-engineering-decisions/architecture-freeze-v3-contract.md` 与 `.en.md` 均存在；附录 D 在中文文件 1604–1693 行、英文文件 956–1045 行；A.6 `BR-06` 在中文 1234–1248 行、英文 864–867 行。
2. 附录 D 自述的实测基线是 `origin/main @ c70edbf8e6`（2026-12-02），当时 `crate_layers.json` 为 30 normal / 2 optional / 13 dev。**当前 40afc35eb8 上实测为 38 normal / 0 optional / 19 dev**（`scripts/ci/crate_layers.json` 的 `baseline`）。
3. `scripts/ci/crate_layers.json` 当前 `rules_version: 4`，`DEP-UP-04` **已带** `exceptions: [{from: agent-integration, to: memory-runtime}]`——即 D.3 描述的「rules_version 3 → 4 收窄」看起来已落地，与附录 D 的「待执行」语气不一致。
4. `git log` 显示 `9f3f3e8ae7 refactor(memory-runtime): depend on memory-store instead of memory-storage (#2621) (#2643)`（2026-12-04），以及 `e2a5cc8834`、`bc480cb267`、`4d363e605a`（#2620 系列）都改过 `crate_layers.json` 的 baseline。
5. 当前 baseline 里已声明为 normal edge 的（与附录 D B/C 组重叠）：`bmcp-server -> memory-domain`、`bmcp-server -> memory-storage-sqlite`、`bmcp-server -> memory-store`、`memory-compiler -> memory-store`、`memory-event-store-sqlite -> memory-storage-sqlite`、`memory-runtime -> memory-store`、`agent-integration -> memory-context`；在 dev_edges 里的：`bmcp-server -> memory-authorization`、`bmcp-server -> memory-runtime`、`bmcp-server -> memory-storage`。`memory-runtime -> memory-storage` 已不在 baseline。
6. `13-engineering-decisions/architecture-freeze-v3-contract.md` 的 front matter 已是 `decision_status: Approved` + `modification_status: Pending-Reapproval` + `approval_applicability: Not-Applicable-To-Current-Version`（DM-10 允许正文继续改而不必更新 `approved_version` 哈希，但这两个字段必须保持）。

以上 2–5 条说明：**附录 D 的 16 处清单已部分过时**。请以工具实测为准，逐条重判，并在产出中明确区分「附录 D 原文断言」与「当前 commit 实测」。

## 2. 交付物（全部由你产出，直接给可落地的正文）
### 交付 A：16 处冲突逐条裁决表
范围 = 附录 D 的 A 组 1 条 + B 组 12 条 + C 组 3 条冲突（C 组第 4 条 `memory-compiler -> memory-event-store-sqlite` 无冲突，仅确认保持 ratchet）。每条给：
- 边；
- 当前 commit 实测（crate_layers.json 里是 normal / optional / dev / 未登记，以及代码里是否真的存在该依赖——如无法从 crate 清单判定请写 `UNVERIFIED` 并说明你查了什么）；
- 裁决：**保留 V3** / **废弃 legacy** / **标注 SUPERSEDED** 三选一（允许附「已在 <commit> 落地」）；
- 一句依据（引 V3 冻结决策三原文行或 legacy 规则 id）；
- 需要改的文件与段落锚点。

### 交付 B：BR-06 原文核验结论
- 用工具查仓库内是否存在原始红队报告/BR-06 原文（`13-engineering-decisions/domain-model-research/**`、`14-ai-development/**`、issue #2180 正文与评论、PR #2296 等）。
- 给出结论：`VERIFIED`（附原文位置与逐字引用）/ `NOT-IN-REPO`（说明查过哪些路径/issue，并给出可执行的最小处置：保留编号 + 待核验状态 + 需要谁提供什么证据）。
- 不得虚构 BR-06 内容；不得把其他 BR 的内容挪给 BR-06。

### 交付 C：精确补丁（中英成对）
- 只允许改：`13-engineering-decisions/architecture-freeze-v3-contract.md` + `.en.md`，以及 `04-memory-compiler/**`、`06-memory-context/**`、`07-agent-integration/**` 中与 16 处冲突直接相关的入口文档（每处都要说明为什么「直接相关」）。
- 严禁触碰：`13-engineering-decisions/rt-evidence-ledger.md`、`01-system-architecture/governance/TYPE_OWNERSHIP*.md`、`crates/**`、`14-ai-development/prompts/**`。
- 中文与英文必须同变更集、语义对等；每处补丁给「文件路径 + 定位锚点（现有标题/表格行原文）+ 替换后的完整文本块」，不要给「自行补全」的占位。
- 若修改某文档正文，按其 front matter 规则处理 DM-10（Approved + content-hash 的文档改正文后必须 `modification_status: Pending-Reapproval` 且 `approval_applicability: Not-Applicable-To-Current-Version`）；需要改 front matter 时给完整 front matter 块。
- 04/06/07 的「高危矛盾旧条款」只清与附录 D 16 处直接冲突的表述（例如仍写 `memory-runtime` 依赖 `memory-storage`、仍写 `agent-integration` 不得依赖 `memory-runtime`、仍写 `memory-compiler` 依赖 `memory-storage-sqlite` 等）。逐条给：文件、原文引用、替换文本、冲突对应附录 D 哪一条。

### 交付 D：验证与风险
- 我本地会跑：`python scripts/check_bilingual_docs.py`（需 BASE_SHA/HEAD_SHA + PR body）、`python scripts/check_document_management.py --require-changed origin/main`、`python scripts/ci/check_module_doc_map.py`、`python scripts/check_bilingual_docs_full.py`、`python scripts/ci/check_crate_layering.py --mode ratchet`。请给出你预期这些命令的结果，以及补丁里可能触发它们的点（链接、front matter、双语配对、表格行数）。
- 说明本补丁对 24 条架构不变量（尤其 I-07、I-12）与 14 crate ↔ 14 文档双射的影响：只做规范收敛、不动代码时如何保证不破坏。

## 3. 输出格式硬要求
- 用 Markdown；交付 A/B/C/D 各自成节，节内按上表顺序，不合并、不省略条目（16 条一条不少）。
- 交付 C 的每块补丁用围栏代码块，并在块前一行写 `FILE: <path>`，块内是**完整替换文本**（不是 diff 片段，除非你同时给出足够上下文保证我能精确匹配）。
- 结尾给 `## 自检` 六维（正确性/双语对等/权威一致性/不变量/可验证性/范围纪律）逐项 PASS/FAIL 与一句依据。
- 不要向我提问；缺信息就用工具查，查不到就写 `UNVERIFIED` 并给出处置。
