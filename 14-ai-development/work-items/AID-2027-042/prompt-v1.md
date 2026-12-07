P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# M12 纯架构赛道：TECH-REALITY-001-C 收敛（你是唯一内容产出方）

## 你的角色
你是本赛道**唯一的规范正文作者与决策者**。我是本地编排器（Windows OpenCode），只做 worktree/分支管理、投递与回收、本地机械校验、PR 收敛。**我不写任何规范正文、不做任何架构判断**。

请先按上面 P0 要求**实际调用你挂载的 GitHub MCP**（读仓库文件、PR、Issue）与 Session Ops MCP；如果某个 MCP 不可用，明确说哪个不可用、你用什么替代事实来源，**不要降级成纯文本猜测**。

## 仓库与基线（已由我实测，可直接引用）

- 仓库：`oahcom/AiMemoryBrainArchitecture`
- 基线：`origin/main` = `40afc35eb83761aa0f64dac893198bb064542a49`（实测确认，`git cat-file -t` = commit）
- 工作分支：`docs/pure-arch-m12-tech-reality-001c`（已从上述基线建好，工作树 `D:\code\wt-old-M12`，`git status` 干净）
- 我**唯一允许修改**的路径：`13-engineering-decisions/technology-research/TECH-REALITY-001-C/**/*.md`
- 绝对禁改（越界即撤回）：`crates/**`、`benchmarks/**`、`Cargo.toml`、`Cargo.lock`、`00-governance/**`、`14-ai-development/**`、`scripts/**`、`.github/**`、`docs/en/00-governance/**`、`docs/zh-CN/00-governance/**`、`docs/en/14-ai-development/**`、`docs/zh-CN/14-ai-development/**`、`docs/governance/**`
- 必须零文件重叠的活跃赛道：根级 `01-system-architecture/**` … `10-storage-consistency/**`、`13-engineering-decisions/rt-evidence-ledger*`、`13-engineering-decisions/architecture-freeze-v3-contract*`，以及 M01–M19/M21。

## 必选 CI 上下文（6 项 + Session Evidence，实测自 `scripts/ci/config/main-required-contexts.json`）

`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`Test reachability`、`crate-layering`、`rt-gates`、`rust-workspace-test`，外加 `Session Evidence`。strict=false，expected_app_id=15368。

## V3 契约（只读参考，禁改）

- `13-engineering-decisions/architecture-freeze-v3-contract.md`（69590 B）
- `13-engineering-decisions/architecture-freeze-v3-contract.en.md`（64611 B）

请**实际读取**这两份（用你的 GitHub MCP 或让我把片段贴给你——你说了算），把「对齐 V3 契约」落成可判定的具体条款，而不是口号。

## 待收敛目录实测清单（17 个 .md，路径前缀 `13-engineering-decisions/technology-research/TECH-REALITY-001-C/`）

| 文件 | 字节 | 现有顶层结构（实测标题） |
|---|---|---|
| `README.md` | 8755 | Purpose/目的、Deliverables/交付物、Gate status、Non-claims、完整中文版本、Current-source refresh |
| `existing-integration-baseline.md` | 22586 | Main baseline、Main source pins、A research、B research、Owner branch snapshots、Verified gaps、中文核验结论、完整中文版本、Additional exact research pins、Live PR/Issue refresh、C-REVIEW-001 currentness correction |
| `agent-integration-boundary.md` | 7105 | 1 System boundary、2 Category distinctions、3 Responsibility split、4 Prohibited patterns、5 Normative boundary、6 Open owner decisions、完整中文版本 |
| `inference-boundary-and-trust-model.md` | 7149 | 1 Core rule、2 Distinct stages、3 Trust dimensions、4 Trust elevation、5 Candidate-to-memory boundary、6 Conflict handling、完整中文版本 |
| `provider-integration-research.md` | 13461 | 1 Method、2 Provider observations、3 Agent framework observations、4 Provider capability matrix、5 Adapter design conclusion、6 License and version、完整中文版本、Additional official-source verification |
| `provider-outcome-and-execution-evidence.md` | 13694 | 1 Existing C semantic contract、2 Request and Attempt、3 Outcome dimensions、4 Evidence minimum、5 Retry/idempotency/late results、6 C key/sequence status、完整中文版本、Exact C handoff semantics readback、H 1.2.15 validator and exact CI evidence |
| `tool-execution-boundary.md` | 6557 | 1 Definition、2 Authority split、3 Capability declaration、4 Side-effect state、5 Retry rules、6 Memory boundary、完整中文版本、MCP security-specific requirements |
| `agent-integration-telemetry.md` | 7229 | 1 Signals、2 Identifier separation、3 Trace structure、4 Metrics、5 Logs、6 Privacy and audit、7 Implementation candidate、完整中文版本、OTel semantic convention currentness、H test evidence ceiling |
| `agent-integration-failure-semantics.md` | 5362 | General invariants、完整中文版本 |
| `agent-integration-cross-owner-contract-matrix.md` | 21514 | C-REVIEW-001 H delivery evidence delta、Identity and time field rules、Reconciliation conclusion、完整中文版本、Live H/D/I/Storage delta、C/H Phase 3.8.24 consumer review snapshot、Phase 3.8.22 G/H 1.2.15 field-level reconciliation |
| `agent-integration-conflict-register.md` | 16377 | Conflict handling、完整中文版本、Direct open-issue cross-reference、Current-source delta conflicts、C-REVIEW-001 disposition、C-REVIEW-001 post-restoration disposition |
| `agent-integration-technology-assessment.md` | 8200 | 1 Architecture options、2 Recommendation、3 Provider adapter options、4 Framework fit、5 Technology layers、6 Selection classification、完整中文版本 |
| `agent-integration-validation-plan.md` | 7242 | Benchmark plan、完整中文版本、Additional conformance scenarios |
| `agent-integration-decision-record.md` | 5187 | C-DEC-001…006（状态分别为 DECIDED / DECIDED / CANDIDATE / CANDIDATE / CANDIDATE / 见原文） |
| `agent-integration-canonical-contract.md` | 5645 | MUST、MUST NOT、C-owned vs external authority、Compatibility、完整中文版本；首行状态：`C-owned semantic requirements proposed; not cross-owner wire-frozen.` |
| `evidence/README.md` | 6205 | Official provider/runtime sources、Agent framework source inspections、Observability/security、Project evidence、Limitations、中文证据索引、Additional official sources verified、Additional project evidence pins |
| `validation/README.md` | 4755 | Status、Required future assets、中文验证资产说明、H 1.2.15 external CI evidence |

README 当前自述状态：`RESEARCH IN PROGRESS; NOT FROZEN; INDEPENDENT REVIEW PENDING`；C0 PARTIAL、C5 BLOCKED/PARTIAL、C6 PLAN READY / NOT RUN。README 里引用的 main/PR/HEAD 数字是历史值（如 `main@b3c666e6…`、`e52594f1…`、PR #69 `a69007a0…`），与当前基线 `40afc35eb8` 已脱节。

## 我要你产出的东西（分两步，先对齐再动手）

**第一步（本轮只要这个）**：给出「收敛设计」，必须包含：

1. **对齐判据**：从 V3 契约里挑出与本目录直接相关的条款，逐条说明「哪份文档、哪一段、现在怎么表述、按 V3 应该怎么表述」。要引用 V3 的具体章节号/条款名（你读过之后给），不要泛泛说「对齐」。
2. **每份文件的处置判定**：`KEEP`（不动）/ `REWRITE`（整篇重写）/ `MERGE`（并入另一份）/ `DELETE`（并说明删除理由与内容去向）/ `SUPERSEDE`（保留但标记被谁取代）。17 份逐份给，不允许「按需处理」这种含糊结论。
3. **历史数字的处理口径**：README 与 baseline 里那些脱节的 main/PR/HEAD pin，是「更新为当前值」还是「改为明确标注为历史快照并加 as-of 时间戳」——给判定和理由。注意：任何新写入的 SHA 必须是我能实测验证的，你不许编造 SHA；需要我提供哪些实测值，列清单给我。
4. **双语口径**：现有文档是「英文正文 + `## 完整中文版本`」的单文件双语结构。判定继续沿用还是改为中英分离镜像；若沿用，给出 `BILINGUAL-MANIFEST: COMPLETE` 的判定标准（什么叫「语义一致」的可检验定义）。
5. **11 字段 `AIMBA_REVIEW_EVIDENCE` 的字段清单**：你希望最终贴在 PR Conversation 的那条单行证据评论包含哪 11 个字段、每个字段的取值规则（哪些必须是我实测的 SHA/退出码/run id）。
6. **风险与红线自检**：指出你的方案里任何可能触碰禁改路径、与 11 条活跃赛道重叠、或需要新增目录的地方。

**第二步（我确认第一步后）**：按文件逐份给我**完整替换正文**（整篇，不是 diff），我逐字落盘并本地校验。

## 输出格式（硬要求）

- 先给一段「我读了什么」的事实清单：你实际通过 MCP 读到的文件/PR/Issue 与读到的关键条款（证明你不是凭空写）。
- 再给上面 1–6 的结构化结论。
- 所有结论必须可判定、可验证；不确定的地方明确写 `UNVERIFIED` 并说明需要我提供什么实测值。
- 不要在这一轮给文件正文。
