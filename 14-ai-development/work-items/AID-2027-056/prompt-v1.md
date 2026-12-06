请先检查 ALL_TOOLS，直接调用你已挂载的 GitHub MCP、远程节点/VM MCP（RMC / Node MCP）以及会话编排 MCP（SO MCP，具体前缀视当前账号而定）查看仓库、PR、CI、diff 与文件，禁止退化为无工具文本接力，禁止 OpenCode 自行编写规范文档或业务代码。

# ROUND A1 -- 01-system-architecture 收敛：先做六问自检，再定最小合规切片

你是唯一作者。所有规范正文、元数据裁决、双语方案都由你产出；协调方只做字节落盘、跑脚本、git/PR 机械操作。

## 0. 硬边界（红线）

- 仓库 `oahcom/AiMemoryBrainArchitecture`，基准 `origin/main` = `40afc35eb83761aa0f64dac893198bb064542a49`，分支 `docs/arch-01-system-convergence-1865`，本地 worktree `D:\code\wt-arch-01-sys`（已切好、干净）。
- 严禁触碰：`crates/**`、`benchmarks/**`、任何 Rust/Cargo 文件、`scripts/**`、`.github/**`、`.ai/**`、`00-governance/**`、`01-system-architecture/governance/TYPE_OWNERSHIP*.md`。
- 允许：`01-system-architecture/**`（除上述 TYPE_OWNERSHIP 两份）；按 L0 特例，可为**本 PR 专属**新建/更新 `14-ai-development/work-items/AID-*/` 会话证据清单，仅限该用途。
- 禁止修改任何检测脚本，也不要用 `BILINGUAL-EXCEPTION` 声称不存在的 Owner 批准（没有真实批准记录就不得写）。

## 1. 任务来源（#1865 umbrella 的 FACT 段，原文要点）

- `system-overview.md`、`component-map.md` 的顶层 frontmatter 已是 Approved / Verified / Canonical / Normative，但**它们的 verification note 仍写着 "approval remains Draft / evidence Unverified"** —— 两者自相矛盾，必须收敛。
- `system-boundaries.md` 的决策表里 SB-01（canonical Principal/workload identity）、SB-02（retention / physical erasure across backups and external payloads）、SB-04（Adapter trust attestation）、SB-05（Environment Adapter ingress profile）**保持 OPEN**，不得被"顺手解决"。
- #1098（Brain 与 AI-development-governance 边界：Session Ops 与 governance Agent Adapter 属外部）、#1177（D 域规范源恢复）、#1181（Memory Observer 责任归属）、#1196（子系统/能力标签 vs 正式 Owner A–I 责任模型）是对齐输入。
- #1865 处置：保持 OPEN；不得把 Architecture Governance 的 approver 标签推断成自然人 Owner 接受。

## 2. 六问自检（必须先回答，逐条实证，不得空话）

1. 解决了什么问题；
2. 解决率是多少（分子/分母口径说清）；
3. 实战与测试有没有进行（指本地脚本与门禁实测）；
4. 引入了多少复杂度（新增/改写的字段、章节、交叉引用条数）；
5. 复杂度如何解决，有没有可能有隐藏 bug（尤其元数据哈希、双语镜像配对、交叉链接）；
6. 是否所有新增逻辑都针对根因、具体明确、有具体价值。

任一条异常，先做一轮「复杂度降解与潜在 bug 踏平」，再出正文。

## 3. 我已实测的双语门禁事实（决定切片，请据此裁决，不要假设）

`scripts/check_bilingual_docs.py`（base 40afc35e）：

- `1872-1874`：镜像型文档的对手方是 `[docs/en/<source>, docs/zh-CN/<source>]`，且该分支**没有传入** `catch_up_declaration`。
- `1315-1317`：`check_counterpart_requirement` 要求 `source + 所有 counterparts` 都出现在本 PR 变更集里。
- `1320`：`BILINGUAL-CATCH-UP` 只在 `len(counterparts) == 1` 时才被考虑。
- 结论（实测推导）：**这三份文档用 `BILINGUAL-CATCH-UP:` 无法通过双语门禁**，L0 授予的解法在镜像型文档上不存在。`BILINGUAL-EXCEPTION: APPROVED` 需要 7 个真实字段（含 Exception Owner、Approval evidence、Due date），我们手里没有真实批准记录，不得伪造。

另有一处并发事实需要你纳入裁决：分支 `docs/pure-arch-m14-docs-01-sysarch`（commit `62df2951`）已改 `docs/en/01-system-architecture/system-overview.md` 与 `docs/zh-CN/...`（collapse duplicated evidence sections，+10/−86）。即 system-overview 的双语镜像正被 M14 独立赛道占用。

## 4. 你必须裁决的切片方案（二选一，或给出第三种并说明为何更小）

- **方案 A**：本 PR 同时改 `system-overview.md` + 其两份镜像 + `component-map.md` + 其两份镜像 + `system-boundaries.md` + 其两份镜像（共 9 文件），PR 正文写 `BILINGUAL-MANIFEST: COMPLETE`。风险：与 M14 在 system-overview 两份镜像上撞车，需要 rebase 合并。
- **方案 B**：本 PR 只收敛 `component-map.md` + `system-boundaries.md`（+ 各自两份镜像，共 6 文件），把 system-overview 的元数据自相矛盾留给 M14 那条线；PR 明确声明 system-overview 不在本切片。风险：`#1865` 的最高价值项（自相矛盾的 Approved/Draft 注记）不在本 PR 内。
- 若你认为存在**更小**且能真正满足 #1865 FACT 的切片，请直接给出并说明取舍。

同时给出：每个文件要改的具体段落（章节名 + 现状 + 改成什么），以及元数据如何处理：

- `scripts/check_document_management.py` 的 DM-10 会对整篇正文做哈希并绑定 `document_metadata.lifecycle.approval.approved_version.value`，正文一改该哈希必然失配。请明确：是更新 `approved_version`（并保持 `decision_status` 枚举合法），还是把 `approval_applicability` 改成仓库已支持的某个合法状态，还是别的合规做法；给出你依据的字段语义来源（文件:行）。
- 双语镜像侧：`docs/en|zh-CN/<source>` 的 frontmatter 必须与源文档元数据一致（GOV-DOC-001 会比对），请一并给出需要同步的字段。

## 5. 交付格式（严格）

1. 先输出第 2 节的六问答案（编号 1-6，各 ≤4 行）。
2. 再输出 `## SLICE DECISION`：方案 A / B / 你的方案，及一句话理由。
3. 再输出 `## FILE PLAN`：逐文件、逐段落说明。
4. 最后按需输出改动文件的完整内容，格式严格为：

```
<<<FILE path="01-system-architecture/component-map.md">>>
<完整文件内容，逐字节，无省略>
<<<END FILE>>>
```

只输出会被修改的文件；不要输出未改文件；块前不得有其它内容。若你决定需要更多信息才能定稿，先在 `## SLICE DECISION` 里说明并给出你将要读取的具体文件与判定标准，不要空转。
