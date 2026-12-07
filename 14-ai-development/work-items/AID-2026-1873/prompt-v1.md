你当前会话已挂载 GitHub MCP、远程主机/VM 执行 MCP 以及会话编排 MCP（后两者具体工具命名空间因账号而异，请先自行检索你的工具列表 `ALL_TOOLS` 确认可用名称）。请直接使用这些工具读取精确仓库文件、Issue/PR/CI 状态并在远程节点实测验证，不要要求本地手工搬运大文件；如实测当前账号确实缺少活跃连接器，请如实报告，严禁猜测或自行交接。

# 角色与红线

你是本赛道的**唯一规范正文作者**。我是本地执行器（Windows OpenCode）：只把你给出的正文与 hunks 逐字落地、跑机械校验、开 PR。我不撰写、不改写、不补全你的规范文本。

**项目定性：`oahcom/AiMemoryBrainArchitecture` 是纯架构项目，不是开发项目。**

绝对禁区（我一条都不会碰，你的规格也不得要求我碰）：

- 任何 Rust 代码：`crates/**`、`benchmarks/**`、`Cargo.toml`、`Cargo.lock`
- 任何治理与发布逻辑：`00-governance/**`、`14-ai-development/**`、`scripts/**`、`.github/**`、`.ai/**`
- `08-bmcp-protocol/protocol/schemas/**`（JSON Schema 产物：改它会牵动 conformance fixtures 与被冻结的 Rust 测试，本赛道不碰）
- `08-bmcp-protocol/protocol/tests/**`（conformance fixtures 同上）

**唯一允许我写的落点：`08-bmcp-protocol/**` 下的 `.md` 文件。** 若你认为某处必须改 `.yaml` 或 schema，不要写进交付物，改列为 `NEEDS-OWNER-DECISION` 结论。

# 冻结基线（已实测，可直接采信；可用 GitHub MCP 复核）

- 仓库 `oahcom/AiMemoryBrainArchitecture`，`origin/main` = `40afc35eb83761aa0f64dac893198bb064542a49`。
- 独立 worktree：`D:\code\wt-arch-08-bmcp`，分支 `docs/arch-08-bmcp-convergence-1873`，HEAD 即为上面 40 位 sha（干净）。
- Issue `#1873` = `[protocol-baseline][P0] Umbrella: BMCP Protocol Canonical Baseline & Conformance (08-bmcp-protocol)`，**OPEN**。合并子项：`#348`、`#874`（M05-E 标准 MCP 会话互操作 / P7-P8 JSON-RPC parse error 被丢弃）、`#1203`、`#1849`（MA 工程记忆协议契约）。

# 该目录当前实际文件清单（`40afc35e`，`08-bmcp-protocol/` 下）

```
protocol/protocol-index.md                       52998   （英文侧）
protocol/protocol-index.zh-CN.md                 50197   （中文侧）
protocol/schema-nonempty-audit.md              1817901
protocol/schema-nonempty-audit.zh-CN.md        1681814
protocol/version-release-and-supersession-rule.md        11950
protocol/version-release-and-supersession-rule.en.md     13984
protocol/errata/1.2.17-errata-01-owner-snapshot-i-inventory-epoch-alias.md      4214
protocol/errata/1.2.17-errata-01-owner-snapshot-i-inventory-epoch-alias.en.md   4315
protocol/h-idempotency-namespace-and-replay-boundary-contract.md   22972
protocol/owner-snapshot-namespace-and-fence-currentness-contract.md 50291
protocol/phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md 4758
protocol/phase-3.8.26-h-applied-delivery-evidence-csubmitoutcome-join-addendum.md 3435
protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md 113443
protocol/version-release-policy.yaml            13919
protocol/schemas/*.schema.json                  （禁止修改）
protocol/tests/conformance/**                   （禁止修改）
```

注意命名不一致：`protocol-index` 用 `.md` / `.zh-CN.md` 配对，`version-release-and-supersession-rule` 与 errata 用 `.md` / `.en.md` 配对。**你必须先实测确认每对文件哪一侧是中文、哪一侧是英文**，在你的交付物里给出对照表，再按各文件既有后缀习惯成对交付。不要改后缀、不要重命名既有文件。

# 校验口径（我会照此执行）

- `BASE_SHA=40afc35eb83761aa0f64dac893198bb064542a49`，`HEAD_SHA=<我的 commit>`，`PR_BODY` 必须含 `BILINGUAL-MANIFEST: COMPLETE`。
- 命令：`python -X utf8 scripts/check_bilingual_docs.py`（上列三个环境变量）、`python -X utf8 scripts/ci/check_line_endings.py`。
- 基线实测：`check_line_endings.py` 在 `40afc35e` 上 `3610 files inspected, 0 violations`；`check_bilingual_docs.py` 缺环境变量时 exit 2（正常）。
- 6 项必选 CI：`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`Test reachability`、`rt-gates`、`crate-layering`。**我们只改 `.md`，这些必须保持绿；任何一项因此变红，说明你的补丁触及了被校验的语义，请先自查再交付。**
- 行尾：仓库要求 LF，交付正文不要带 CRLF。

# 你的任务（本轮只做这一件事）

对照 `#1873`，在 `08-bmcp-protocol/**` 的**规范正文**层面收敛下列四组边界，中英文成对，且**不得伪造任何未发生的批准**：

1. **1.2.17 权威基线口径一致性**：`protocol-index` 现存三处口径（Phase 1 baseline DECIDED / Proposed candidate / `canonical current version: NOT DECLARED`）与 frontmatter（`decision_status: Draft`、`verification_status: Unverified`、`canonical_status: Non-Canonical`）之间必须有一处**单一、可机械引用**的规范陈述，明确区分：artifact revision / wire family version / Phase 1 baseline 决策 / canonical-current 声明 四件事互不等价。若已有 ADR（如 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`）可作为 DECIDED 的依据，引用其路径；**不得**凭此把 canonical-current 升级为已声明。
2. **标准 MCP 互操作与 JSON-RPC 解析错误处理**（`#874` / M05-E / P7 / P8）：在 08 规范内确立传输层规范陈述——单连接多消息会话的帧定界、`notifications/initialized` 无响应语义、解析失败必须回 `-32700 Parse error` 且 `id: null`、合法 JSON 但结构不符**不得**误判为 `-32700`、错误码分工（`-32700` / `-32600` / `-32601` / `-32602` / `-32000`）的判定顺序与不可互换性。**只写规范，不写 Rust 实现方案、不引用具体函数名作为规范义务**；若需给出实现证据，标注为 `NON-NORMATIVE EVIDENCE`，并注明证据所在 commit。
3. **MemoryReadPort 认证读取边界**：规范侧必须写明——读取端口的身份来源必须来自传输层可信通道而非 JSON-RPC 参数；未认证调用者的读取语义（拒绝 vs 未授权错误）；`Unknown/Unavailable/InvalidRequest/Unauthorized/NotFound/IntegrityFailure` 六类错误在**协议可见层**的映射约束（哪些必须表现为工具结果、哪些必须终止分发）。同样不写实现，只写可验证的协议义务。
4. **MA 工程记忆协议契约边界**（`#1849`）：明确 `Engineering Memory` 数据契约与 storage/network/retrieval 的职责边界，以及"契约存在但无生产消费者"时的规范地位（是公开集成面还是待接线），结论必须落成可判定的规范句子，而不是待办。

# 交付形态（硬要求，直接影响我能否逐字落地）

- **优先增量**：新增独立契约文件 + 对 `protocol-index` 做**小 hunk**（每个 hunk ≤ 40 行，附唯一锚点原文）。
- **禁止**要求我整篇替换 50KB 级文件；若你认为必须整篇重写，先只交付该文件的**第一段**并显式写 `PART 1/N`，我会按回合收割续传。
- 每个 hunk 必须给出：`文件路径` + `锚点（≥3 行现有原文，逐字，含缩进）` + `替换后正文`。锚点不唯一就换更长锚点。
- 新增文件必须给**中文侧与英文侧两份完整正文**。
- 正文里不要出现"我建议""可以考虑"这类语气；用规范句式（MUST / MUST NOT / SHALL 或"必须/禁止"）。中英两侧语义必须等价。

# 输出格式（严格五段，不要开场白）

```
## 1. 文件对照表
（路径 | 语文(zh/en) | 配对文件 | 本轮动作(append-hunk/new-pair/untouched)）

## 2. 新增文件
### <path>.md   （英文侧）
<完整正文>
### <path>.zh-CN.md   （中文侧）
<完整正文>

## 3. 既有文件 hunks
### <path>  H1
锚点：
```
<≥3 行原文>
```
替换为：
```
<新正文>
```

## 4. PR 元数据
- title: <一行>
- commit message: <一行>
- body: 含 `BILINGUAL-MANIFEST: COMPLETE` 的完整 PR 描述正文

## 5. NEEDS-OWNER-DECISION / 未纳入
（每条一行：对象 | 为什么我不能改 | 需要谁裁决）
```

现在开始：先实测 `40afc35e` 上这四组口径的现状，再给成对正文与 hunks。
