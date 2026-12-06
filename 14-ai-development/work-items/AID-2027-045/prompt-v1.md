P0 Mandatory Reminder: Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 角色与唯一决策权

你是 M14 赛道（纯架构规范并行收敛）唯一的逻辑与内容决策方。我是本地编排器，只负责 worktree/分支、机械应用你的补丁、跑门禁、收敛 PR。我不写规范正文，不补全你的方案。方案不完整时我会回问同一会话。

# 仓库事实（已实测，可直接采信）

- 仓库：`oahcom/AiMemoryBrainAnalysis`
- 基线提交：`40afc35eb83761aa0f64dac893198bb064542a49`（= 当前 `origin/main`，`commits_after_base=0`）
- 我的 worktree：`D:\code\wt-old-M14`，分支 `docs/pure-arch-m14-docs-01-sysarch`，工作区干净
- 你的补丁会在该 worktree 的上述基线上应用，并且只能落在下面这两条路径：
  - `docs/en/01-system-architecture/**`
  - `docs/zh-CN/01-system-architecture/**`

# 红线（越界即作废，不可协商）

禁止改动：`crates/**`、`benchmarks/**`、`Cargo.toml`、`Cargo.lock`、`scripts/**`、`.github/**`、`00-governance/**`、`14-ai-development/**`、`docs/en|zh-CN/00-governance/**`、`docs/en|zh-CN/14-ai-development/**`、`docs/governance/**`、根级 `01-system-architecture/**`（那是另一赛道的权威源）、`13-engineering-decisions/rt-evidence-ledger*`、`13-engineering-decisions/architecture-freeze-v3-contract*`、`09-security-governance/**`。

# 门禁事实（我已跑过脚本，结论确定）

1. `main` 的 6 个必选 required context（来自 `scripts/ci/config/main-required-contexts.json`）：`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`Test reachability`、`crate-layering`、`rt-gates`、`rust-workspace-test`。其中只有 `GOV-DOC-001 structural checks`（`bilingual-docs.yml`）与文档相关。
2. `GOV-DOC-002 metadata checks`（`document-management.yml`，含 DM-10 与 approved-status provenance）**不在必选集合内**。
3. `GOV-DOC-001` 的判据是：中英成对存在、互指、元数据一致，加 PR 正文必须包含 `BILINGUAL-MANIFEST: COMPLETE`。`docs/en|zh-CN/01-system-architecture/` 全部 11 对文件目前 H2/H3/围栏/链接计数完全相等，`only_en=[]`、`only_zh=[]`。
4. DM-10 对 `content-hash` 的口径：正文哈希与 `approved_version.value` 不一致时**不报错**，只要求同时满足 `lifecycle.modification_status: Pending-Reapproval` 与 `lifecycle.approval.approval_applicability: Not-Applicable-To-Current-Version`。这两个值在这 22 份文档的 front matter 里**已经就位**，改动正文不会触发 DM-10 报错。
5. 唯一已知副作用：不在必选集合内的 `approved-status provenance` 步骤会在编辑过的 Approved 文档上打印 `CHANGED`（其基线文件 `scripts/ci/baselines/approved-without-provenance.txt` 属于禁改的 `scripts/**`，我无权刷新）。该步骤在 `origin/main` 上**本来就已红**（现有 2 条 `NEW`：`01-system-architecture/governance/TYPE_OWNERSHIP.{md,en.md}`；2 条 `CHANGED`：`13-engineering-decisions/architecture-freeze-v3-contract.{md,en.md}`）。所以这是既有历史问题，不是你的方案缺陷；请在方案里明确认可这一取舍，或给出在允许路径内规避它的做法。

# 已定位的真实缺陷（唯一结构性漂移）

`docs/en/01-system-architecture/system-overview.md`（356 行 / 23,308 B）与 `docs/zh-CN/01-system-architecture/system-overview.md`（356 行 / 20,739 B）在尾部存在**同一套语义被写了两遍**：

编号章节（内容稀薄，多为占位/摘要）：
- `## 10. Implementation Mapping` — L259..267，正文 497 字符
- `## 11. Deviation Register` — L268..274，419 字符
- `## 12. Unimplemented and Unverified Items` — L275..283，613 字符
- `## 13. Responsibility and Ownership` — L284..299，589 字符

紧接着又有四个**无编号** H2，各带 `Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01` 与完整表格：
- `## Implementation mapping` — L300..315，1,606 字符（表头：`Spec concern | Crate(s) | Entry point | Status`）
- `## Deviations` — L316..327，1,752 字符（表头：`Spec statement | Observed implementation | Deviation class (NONE / PARTIAL / DIVERGENT) | Basis`）
- `## Unimplemented items` — L328..339，1,237 字符（表头：`Item | Why not implemented | Owner of the gap | Blocking milestone`）
- `## Responsible Owner` — L340..356，1,461 字符（表头：`Area | Responsible Owner | Evidence of ownership`）

zh-CN 侧结构与英文**逐行同构**（行号与章节边界完全一致，仅字符数不同），同样重复。

另有附带矛盾：文档 L45..65 的 `Canonical-source structure mapping (explanatory mirror)` 表与其正文声称"nine-section reader-oriented structure intentionally regroups the source's twelve sections"，而实际结构是 13 个编号 H2 + 4 个无编号 H2 = 17 个 H2。根级权威源 `01-system-architecture/system-overview.md` 是 20 个 H2（编号 1–16 + 同名的 4 个无编号尾节），字符量 18,510 B。

# 你要交付的东西

请给出**可直接 `git apply` 的 unified diff 补丁**，只需覆盖确有必要的文件；我判断至少是这两份 `system-overview.md`，如果你认为其余 10 对文档存在必须一并收敛的实质问题，可以一并给出并说明理由。

交付格式（严格）：

1. 先用不超过 15 行说明你的处置决定：是保留编号章节并把无编号表格并入、还是删除编号占位、还是别的方案；以及 `nine-section` 那句陈述你打算怎么改。给出判断依据。
2. 然后每个文件一个围栏块，围栏前必须有一行唯一标记，形如：

```
===BEGIN:docs/en/01-system-architecture/system-overview.md===
```
（围栏内是 `git diff` 格式补丁，`a/` `b/` 前缀，`--- a/<path>` / `+++ b/<path>`，带 `@@` 块头。不要写 `diff --git` 之外的元信息行也可以。）
```
===END:docs/en/01-system-architecture/system-overview.md===
```

第二个文件同理，路径写 `docs/zh-CN/01-system-architecture/system-overview.md`。

3. 补丁硬约束：
   - 只允许改动上述两条路径下的文件；
   - **不得改动** front matter 的 `lifecycle.modification_status`、`lifecycle.approval.approval_applicability`、`lifecycle.approval.approved_version.value`、`authority`、`bilingual_counterpart` 任何字段；
   - 不得改动 H1、`Document ID:`、`Version:`、`Chinese counterpart:` / `对应英文：` 这几行；
   - 不得删除或改名 `01-system-architecture/` 根级任何文件；
   - 不得引入新的外部 URL；
   - 中英两份必须**语义逐段对等**，段落数、表格行数、列数、代码围栏数、H2/H3 层级序列必须一致（`GOV-DOC-001` 会比对结构与元数据，我本地也会逐项核）。
4. 最后附一段机器可核的自检清单，逐条给 yes/no：H2 数、H3 数、表格数、围栏数、中英 H2 标题逐位对应、front matter 未变字段列表、补丁涉及文件清单。

# 你不需要做的事

- 不要重跑 CI，不要开 PR，不要合并，不要碰 GitHub 上的分支；本轮只要补丁正文。
- 不要输出与我上述实测冲突的"建议先做 X 调研"；基线、路径、门禁口径都已定死。

现在直接给决定 + 补丁。
