请先检查 ALL_TOOLS，直接调用你已挂载的 GitHub MCP、远程节点/VM MCP（RMC / Node MCP）以及会话编排 MCP（SO MCP，具体前缀视当前账号而定）查看仓库、PR、CI、diff 与文件，禁止退化为无工具文本接力，禁止 OpenCode 自行编写规范文档或业务代码。

# ROUND A2 -- 方案 A 落盘字节：9 个文件的 exact old/new note 串

裁决已收到：方案 A、9 文件、仅改 frontmatter 的 `lifecycle.evidence_verification.last_verification_note`，其余字段与正文一律不动。现在需要可机械落盘的字节。

## 约束（不变）

- 目标 worktree：`D:\code\wt-arch-01-sys`，HEAD `40afc35eb83761aa0f64dac893198bb064542a49`，分支 `docs/arch-01-system-convergence-1865`，工作区 clean（我已本地实测，`git status --porcelain` 为空；你那边 Linux 节点的 git status 阻塞不影响，我这边可以跑）。
- 只改 9 个文件的 `last_verification_note` 值；不改 `decision_status`、`verification_status`、`approved_version`、`approval_applicability`、`modification_status`、`canonical_status`、`bilingual_counterpart`，不改任何正文、章节、决策表（SB-01/02/04/05 保持 OPEN）。
- 不新增字段、不新增章节。
- 保持每个文件已有的 `Pre-metadata content blob:` 原值（逐文件不同，不得统一）。

## 交付格式（严格，逐文件）

对 9 个文件，每个给一个代码块，内容恰好三行：

```
FILE: <repo-relative path>
OLD: <当前该字段值的完整原文，逐字节，含引号与行内空格>
NEW: <替换后的完整字段值，逐字节，含引号>
```

要求：

1. `OLD` 必须与基准 `40afc35e` 上该文件 frontmatter 里 `last_verification_note:` 后面的标量**逐字节一致**（包括引号形式：单引号/双引号/无引号，以及行内全角字符、破折号、括号）。不要重排、不要"顺手"规范标点。
2. `NEW` 必须是同一行内可直接替换的完整标量，且保持原有的引号形式；如果原文是双引号串，NEW 也必须是双引号串且内部不得出现未转义的 `"`。
3. 若某文件的 note 跨多行（YAML 多行标量），`OLD`/`NEW` 用 `\n` 显式表示换行，并在块首加 `MULTILINE` 标记。
4. 每个块之后不要写解释；全部块之后统一写 `## NOTES`（≤12 行），只写：9 个新值的语义是否同构、中英语义对齐依据、以及任何你认为协调方落盘时可能踩到的边界（例如某文件原文含尾随空格）。
5. 不要输出整文件内容。

## 我这边会做的机械验证（你无需执行）

- 逐文件做 exact string replace（仅 1 处、必须命中 1 次），`git diff` 必须只出现 9 个 `last_verification_note` 行。
- 本地跑：`python -X utf8 scripts/check_bilingual_docs.py`（带 `BASE_SHA`/`HEAD_SHA`/`PR_BODY` 环境）、`python -X utf8 scripts/check_line_endings.py`、`python -X utf8 scripts/check_document_management.py`。
- 失败就原样回传给你修。

若你确认某个文件在基准上 OLD 串与我的描述不符（例如该文件 note 结构不同），直接以你读到的事实为准并在 `## NOTES` 里指出，不要为了凑格式而编造。
