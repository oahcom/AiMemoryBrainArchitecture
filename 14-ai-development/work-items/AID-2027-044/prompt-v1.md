P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# M15 纯架构并行收敛 · 第 1 轮：05 记忆运行时双语镜像收敛

你是本赛道的**内容与决策唯一来源**。我（Windows OpenCode 协调器）只做机械落盘、分支、推送、PR 与本地校验，**不写任何正文**。你产出的正文/补丁由我逐字节落盘。

## 0. 先验证你的通道

先用你挂载的 GitHub MCP 读下面这些真实文件（仓库 `oahcom/AiMemoryBrainArchitecture`，ref = `40afc35eb83761aa0f64dac893198bb064542a49`）：

- `docs/en/05-memory-runtime/` 下 7 个文件
- `docs/zh-CN/05-memory-runtime/` 下 7 个文件
- 对照只读（**禁止修改**）：`05-memory-runtime/`（根目录，含 `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` 及其 `.zh-CN.md`）
- 契约只读（**禁止修改**）：`13-engineering-decisions/architecture-freeze-v3-contract.md`、`13-engineering-decisions/rt-evidence-ledger*`

若 MCP 读不到，**第一句就说明读不到哪一条**，并列出你需要我补的精确文件清单；不要凭空猜内容，也不要退化成纯文本接力。

## 1. 赛道边界（硬红线，越界即作废）

**允许修改（唯一）**：
- `docs/en/05-memory-runtime/**`
- `docs/zh-CN/05-memory-runtime/**`

**绝对禁改**：
- `crates/**`、`benchmarks/**`、`Cargo.toml`、`Cargo.lock`
- `00-governance/**`、`14-ai-development/**`、`scripts/**`、`.github/**`
- `docs/en/00-governance/**`、`docs/zh-CN/00-governance/**`
- `docs/en/14-ai-development/**`、`docs/zh-CN/14-ai-development/**`
- `docs/governance/**`
- 根目录 `05-memory-runtime/**`（只读避让，另一条赛道独占）
- `13-engineering-decisions/**`（含 rt-evidence-ledger、architecture-freeze-v3-contract，另一条赛道独占）

**双子目录对等**：任何一篇文章改动，`docs/en` 与 `docs/zh-CN` 必须同步改，语义一致，且 PR body 声明 `BILINGUAL-MANIFEST: COMPLETE`。

## 2. 已知机械事实（我在 `40afc35e` 上实测，供你校验，不是让你照抄）

两个目录各 7 个文件，文件名与结构完全一一对应：

| 文件 | en 行/字节 | zh 行/字节 | 标题数 en/zh |
|---|---|---|---|
| README.md | 128 / 6904 | 128 / 6380 | 8 / 8 |
| activation-policy-engine.md | 141 / 10780 | 190 / 11387 | 20 / 20 |
| memory-runtime-guide.md | 116 / 7068 | 116 / 6455 | 12 / 12 |
| retrieval-engine.md | 190 / 17913 | 225 / 18149 | 24 / 24 |
| runtime-overview.md | 329 / 32795 | 358 / 31596 | 32 / 32 |
| runtime-scheduling.md | 142 / 10786 | 193 / 11172 | 23 / 23 |
| working-set-and-cache.md | 179 / 16959 | 237 / 17183 | 25 / 25 |

其他机械观测：

1. **`memory-runtime-guide.md` 在 en 与 zh 两侧都没有 front-matter**（其余 6 对都有 `---` 头）。这是唯一结构缺口。
2. 本地相对链接共 29 条，**0 条断链**；其中 `../../governance/documentation-gaps.md` 解析到 `docs/governance/documentation-gaps.md`（该路径禁改，只能引用）。
3. zh 侧有 2 处疑似未收敛标记：
   - `docs/zh-CN/05-memory-runtime/README.md:88` — `F watermark / scanned-through 证据及逐版本 Owner 验收仍未完成。`
   - `docs/zh-CN/05-memory-runtime/working-set-and-cache.md:136` — `Revocation Epoch 改变时，即使 Physical Eviction 尚未完成，受影响 Entry 也必须立即不可读。`
   en 侧无对应文本。
4. **en/zh 体量明显不对称**：除 README 与 guide 外，en 每篇都比 zh 短 7–55 行。标题数相同，说明不是缺章节，而是**正文细节密度不同**（需你判定是"中文表达更紧凑"还是"英文缺内容"）。
5. 根目录 `05-memory-runtime/` 存在一篇 44,744 B 的 `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`（zh-CN 42,621 B），**docs 下没有对应镜像**；该文件属于根赛道独占，本赛道只能"引用"不能"镜像落地"。

## 3. 本轮要求你产出的东西

**产出 A：诊断（不超过 40 行）**
逐条列出这 7 对文件里"宣称 ↔ 事实"不一致、或 en/zh 语义不一致的具体位置（文件:行 + 原文片段 + 为什么算不一致），并**按根本性排序**（先"文档声称的运行时行为与契约/实现证据矛盾"，再"双语语义不等"，最后"结构/元数据缺口"）。不要按"好修"排序。

**产出 B：收敛补丁（可机械落盘）**
对每一条诊断给出**最小**改动：
- 形式：`FILE: <path>` + 完整替换后的段落原文（中英各一份），或 unified diff（`--- a/...` / `+++ b/...`）。
- 只准改 `docs/en/05-memory-runtime/**` 与 `docs/zh-CN/05-memory-runtime/**`。
- 若要新增引用根目录那篇 fence-aware 文档，只能写**引用与结论摘要**，不得复制其正文、不得在 docs 下新建同名镜像文件。
- 若要给 `memory-runtime-guide.md` 补 front-matter，必须与该目录其他 6 篇的 front-matter 字段集**完全一致**（字段名、顺序、取值语义），并把实际取值逐项写出。
- 若判定"某处不该改"（例如 en 更短是正确的），明确写 `NO-CHANGE` 并给理由，不要为了对称而注水。

**产出 C：自检清单**
给我一份可在本地机械执行的验证清单（命令级），至少覆盖：
- 双语标题数与章节顺序一致
- 本地链接 0 断链
- 禁改路径 0 触碰（用 `git diff --name-only` 对照白名单）
- 无新增 `.md` 于 `docs/**` 之外
- 行尾/编码（UTF-8 无 BOM）

## 4. 纪律

- 不得声称任何运行时行为"已实现/已验证"——本赛道只写**规范与证据归属**；实现证据只能引用既有文件（给路径 + 行号），引用不到就写 `NOT VERIFIED`。
- 不得引入新术语而不给定义；沿用根 05 与 13 契约的既有术语。
- 不得把根 05 的"phase-3.8.1 fence-aware"结论当成已落地事实，除非你能在 `crates/**` 里指出对应实现位置（只读核对，不改）。
- **一轮给全**：诊断 + 补丁 + 自检清单一起给，不要分轮。

## 5. 输出格式

第一段用一行写：`CHANNEL: MCP-OK` 或 `CHANNEL: MCP-UNAVAILABLE (<缺哪些>)`。
然后 `## 诊断`、`## 补丁`、`## 自检清单` 三段。补丁段必须是可直接 `git apply` 或可直接整段替换的形态。
