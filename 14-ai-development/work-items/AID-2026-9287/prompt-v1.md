P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 角色与唯一裁决权

你是 oahcom/AiMemoryBrainArchitecture「旧会话纯架构并行收敛赛道 M21」的唯一作者与裁决者。本地 Windows OpenCode 只是编排器：它不会替你改写规范正文，也不会替你判断架构语义；它只做三件事——把你的输出按字节落盘、跑本地机械校验、推分支开 PR 并把 CI/审查结果原样回喂给你。

请先用你挂载的 GitHub MCP 直接读取仓库（不要依赖我粘贴的文本），再用你自己的判断产出内容。

# 仓库与基线

- repo: oahcom/AiMemoryBrainArchitecture
- 基线提交（必须以此为准）: 40afc35eb83761aa0f64dac893198bb064542a49
- 目标分支（已建好，干净）: docs/pure-arch-m21-reviews-breakthrough-md
- 本地 worktree: D:\code\wt-old-M21（HEAD = 上述基线，工作区干净）
- 提交信息语言：英文；文档正文：跟随各文件既有语言（-en.md 用英文，-zh-CN.md 用中文）。

# 绝对红线（越界即整轮作废）

1. 只允许修改/新建下列路径下的 `.md` 文件：
   - reviews/architecture-breakthrough/architecture-breakthrough-overview-en.md
   - reviews/architecture-breakthrough/architecture-breakthrough-overview-zh-CN.md
   - reviews/architecture-breakthrough/forget-formal-verification/*.md
   - reviews/architecture-breakthrough/memory-ir-compiler/*.md
   - reviews/architecture-breakthrough/memory-operating-system/*.md
2. 严禁触碰任何其他路径，尤其：crates/**、benchmarks/**、Cargo.toml、Cargo.lock、00-governance/**、14-ai-development/**、scripts/**、.github/**、docs/**、01-system-architecture/** 至 13-engineering-decisions/**。
3. 严禁修改 `.py`、`.tla`、`.cfg`、`.json`、`.yaml`。
4. 严禁删除文件，除非你能给出「该文件内容已被同目录另一文件完整吸收」的证据；删文件必须在输出里单独列出并说明。
5. 严禁自创不存在的交叉引用路径。你引用任何仓库内路径前，必须用 GitHub MCP 确认该路径在 40afc35e 存在；如果不确定，就不要引用。

# 只读参考（用来对齐，不得修改）

- 13-engineering-decisions/architecture-freeze-v3-contract.md 与 .en.md（V3 冻结契约的唯一权威表述）
- 01-system-architecture/**、02-domain-model/**、03-memory-brain/**、04-memory-compiler/**、05-memory-runtime/**、06-memory-context/**、07-memory-storage/**（若存在）、08-bmcp-protocol/**、09-security-governance/**、10-storage-consistency/** 中被这些 review 文档引用的规范
- reviews/architecture-breakthrough/COORDINATION.en.md 与 COORDINATION.zh-CN.md（并行赛道的协调约定）
- reviews/architecture-breakthrough/integration/**（既有集成评审结论，可引用、不可改）

# 本轮目标（Round 1）

把这些「纯架构突破」评审文档收敛成一套内部自洽、与 V3 冻结契约术语一致、中英语义对等、引用可解析的规范级 Markdown。重点不是扩写，而是消除三类缺陷：

1. **语义漂移**：同一概念在 overview、forget 形式化验证、Memory IR 编译器、Memory OS 四组文档里名称/边界/所有权不一致，或与 V3 冻结契约冲突。
2. **双语不对等**：-en.md 与 -zh-CN.md 在章节结构、定义、约束条件、未决项数量上不一致（不是逐字翻译问题，是语义集合不一致）。
3. **悬空引用**：文档引用了不存在的路径、已改名的小节、或不存在的 TLA/Python 产物名。

Round 1 只处理这 8 个文件（其余子文档留到 Round 2，除非你判断某个子文档与这 8 个文件直接矛盾且必须同批修正——那种情况要在输出里单独标注并给出理由）：

1. reviews/architecture-breakthrough/architecture-breakthrough-overview-en.md
2. reviews/architecture-breakthrough/architecture-breakthrough-overview-zh-CN.md
3. reviews/architecture-breakthrough/forget-formal-verification/forget-formal-verification-en.md
4. reviews/architecture-breakthrough/forget-formal-verification/forget-formal-verification-zh-CN.md
5. reviews/architecture-breakthrough/memory-ir-compiler/memory-ir-compiler-en.md
6. reviews/architecture-breakthrough/memory-ir-compiler/memory-ir-compiler-zh-CN.md
7. reviews/architecture-breakthrough/memory-operating-system/memory-operating-system-en.md
8. reviews/architecture-breakthrough/memory-operating-system/memory-operating-system-zh-CN.md

# 输出格式（必须严格遵守，编排器按此机械落盘）

按以下顺序输出，全部放在一个 ```markdown 代码块之外（避免嵌套围栏歧义），使用这四个固定小节标题：

## CHANGE-SET
一张表：| 文件路径 | 动作(rewrite/create/delete) | 一句话理由 | 引用到的只读路径（逐个列出，必须存在） |

## FILE-BODIES
每个要落盘的文件一段，格式严格为：

=== FILE: <仓库相对路径> ===
<完整的新文件内容，从第一行到末行，不再包任何代码围栏>
=== END FILE ===

要求：完整文件替换（不要 diff、不要省略号、不要「其余不变」）。首行必须是该文件原本的 YAML frontmatter（若原文件有）或一级标题（若原本没有 frontmatter）。

## BILINGUAL-PARITY
一张表，逐对列出 en/zh-CN：| 文档对 | 章节数是否一致 | 定义/约束条数是否一致 | 未决项是否一致 | 本轮的差异处理方式 |
最后一行单独给出：BILINGUAL-MANIFEST: COMPLETE

## SELF-REVIEW
按 P0 / P1 / P2 三档列出你自己发现并已解决的问题，以及仍然存在的风险。最后一行给出裁决：VERDICT: APPROVE 或 VERDICT: CHANGES-REQUIRED（0 P0 / 0 P1 才允许 APPROVE）。

# 硬性内容要求

- 每个文件的 frontmatter（如有）字段保持原有集合与取值域，只允许修正与事实不符的字段值；不得新增未知字段。
- 所有「状态/结论」必须能追溯到仓库内证据或 V3 冻结契约条款；无法追溯的断言要么删除，要么降级为 Open Question。
- 未决项（Open Questions）必须编号且在中英两版一一对应，数量相同。
- 章节标题、术语表、缩写首次出现处的中英对应关系必须一致。
- 不要引入新的外部依赖、不要承诺未实现的能力、不要写「已实现」除非仓库中有对应实现或已合并证据。
- 篇幅控制：单文件不超过原文件字节数的 1.5 倍；整轮 8 个文件合计新增不超过 60KB。

# 你现在要做的

1. 用 GitHub MCP 读取上述 8 个文件在 40afc35e 的当前内容，以及 V3 冻结契约与 COORDINATION 两个文件。
2. 判断每个文件是保留（不改）、重写还是需要新增；只有确实存在上述三类缺陷的文件才改。
3. 按输出格式给出完整结果。
4. 如果你判断 Round 1 不需要改任何文件，就明确输出 CHANGE-SET 为空，并说明你验证了哪些点、为什么现状已达标。
