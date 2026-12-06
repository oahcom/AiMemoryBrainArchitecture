P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 任务：M13 旧会话纯架构赛道 —— BMCP 双语指南层收敛

你是这条赛道的**唯一内容作者**。本地 Windows 编排器只做机械落盘、提交、推送、开 PR，不写任何规范正文。所有文档内容必须由你产出。

## 仓库与基线（用 GitHub MCP 直接读，不要凭记忆）

- repo: `oahcom/AiMemoryBrainArchitecture`
- 基线 SHA: `40afc35eb83761aa0f64dac893198bb064542a49`
- 分支（已建好，基于上述 SHA）: `docs/pure-arch-m13-docs-08-bmcp`

## 你独占的写入范围（越界即作废）

只允许动这两个目录下的文件：
- `docs/en/08-bmcp-protocol/**`
- `docs/zh-CN/08-bmcp-protocol/**`

**严禁**写根目录 `08-bmcp-protocol/**`（那是另一条根赛道，正在并行改动）。也严禁碰 `crates/**`、`00-governance/**`、`14-ai-development/**`、`scripts/**`、`.github/**`、`docs/**` 下其他任何目录。

## 现有文件（6 个英文 + 6 个中文镜像，全部在你范围内）

en / zh-CN 各一份，同名：
1. `protocol-index.md`（en 52918 B / zh 50105 B）
2. `bmcp-guide.md`（7714 / 6992）
3. `h-idempotency-namespace-and-replay-boundary-contract.md`（22977 / 20970）
4. `owner-snapshot-namespace-and-fence-currentness-contract.md`（26538 / 21979）
5. `adapter-capability-and-applied-attestation.md`（27417 / 25370）
6. `phase-3.6-identity-binding-consumer-conformance-status.md`（12672 / 12019）

## 你要做的事

第一步：用 GitHub MCP 把这 12 个文件在基线 SHA 上的内容读全，读完后先给我一份**差距清单**（不超过 20 行），逐条写：文件 → 缺什么/错什么 → 依据（哪一行、哪个版本声明、哪个术语不一致）。重点三块：

- **BMCP 1.2.17 幂等命名空间**：`idempotency_key` 的命名空间构成、`tenant/principal/tool/operation` 的拼装与转义规则、重放边界（哪个窗口内视为重放、超出后语义）、跨租户不得互通。
- **Owner 快照**：快照的捕获时点、版本号与 fence token 的当前性判定、过期快照必须 fail-closed 拒绝、快照与命名空间的绑定关系。
- **适配器能力声明**：capability 清单的规范字段、applied attestation 的绑定与校验、未声明能力一律 deny（不是默认放行）。

第二步：给出**可直接落盘**的最终产物。规则：

- 每个需要改动的文件，输出**完整文件内容**（不是片段、不是 diff），用如下标记包裹，一个文件一块，块内不要加任何注释或解释文字：
  `<<<FILE: docs/en/08-bmcp-protocol/xxx.md>>>` … 正文 … `<<<END>>>`
- 只输出**确实需要改动**的文件；语义已正确、双语已对等的文件不要输出（并在差距清单里标注 PASS）。
- 中英文必须逐节对应：同一小节顺序一致、术语表一致、版本号一致、交叉引用锚点一致。允许句式差异，不允许语义差异或缺节。
- 不得发明版本号、不得写"待定/TBD"占位符、不得引用不存在的文件或锚点；所有事实性数字（1.2.17、字段名、错误码）必须来自你实际读到的内容。
- 补充新文件时只能放在上述两个目录内，且必须 en/zh 成对。

第三步：输出
- 一行 `BILINGUAL-MANIFEST: COMPLETE`（当且仅当所有 en/zh 文件逐节对等）
- commit message（英文，一行 subject ≤72 字符 + body 说明改了哪些文件、为什么）
- PR 标题与 PR 正文（英文；正文含：改动清单、三块主题各自的收敛结论、双语对等声明、以及"未触碰根目录 08-bmcp-protocol/** 与其他赛道路径"的声明）

## 约束

- 不要提议修改 CI、门禁、脚本；这条赛道只出文档。
- 不要修改任何 Rust 代码或 Cargo 文件。
- 若 GitHub MCP 读不到仓库（403/404/无权限），**立刻停下**，只输出你需要的文件清单，不要凭记忆编内容。
- 输出顺序：先差距清单，再文件块，最后 commit message 与 PR 正文。
