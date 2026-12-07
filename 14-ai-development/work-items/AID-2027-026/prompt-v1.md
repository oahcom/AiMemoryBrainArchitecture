<!-- executed prompt round 1: m10-r1.md -->

P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 任务：TECH-REALITY-001-A 纯架构文档收敛（你是唯一作者，我是机械编排器）

## 你的权限与边界
你是这批文档的唯一作者与决策者。我（Windows 本地编排器）只做：建 worktree、落盘你给的字节、跑本地校验、开 PR。我不改你写的任何一个字。

硬边界（越界即作废，我会撤回）：
- 只允许改 `13-engineering-decisions/technology-research/TECH-REALITY-001-A/**/*.md`（16 个文件，见下表）。
- 严禁改 `crates/**`、`benchmarks/**`、`Cargo.toml`、`Cargo.lock`、`00-governance/**`、`14-ai-development/**`、`scripts/**`、`.github/**`、`docs/**`。
- 严禁与其它活跃赛道文件重叠：`01-system-architecture/**` 至 `10-storage-consistency/**`、`13-engineering-decisions/rt-evidence-ledger*`、`13-engineering-decisions/architecture-freeze-v3-contract*` 一律只读。
- 该目录里有两个 `.py`（`owner-remediation/reference-model/test_i_authorization_security.py`、`test_publication_protocol.py`）：**不是 .md，禁止改动**。

## 基线
- repo：`oahcom/AiMemoryBrainArchitecture`
- 冻结基线：`40afc35eb83761aa0f64dac893198bb064542a49`（= `origin/main`）
- 请优先用你挂载的 GitHub MCP 在该 sha 上读原文（`13-engineering-decisions/technology-research/TECH-REALITY-001-A/**`）。若你的 MCP 读不到私仓，请**明确说明**，再基于我下面给的清单与标题结构作答；禁止假装读过。

## 文件清单（行数 / 一级-二级标题，供你定位）
| 文件 | 行 | 主要标题 |
|---|---|---|
| README.md | 172 | Purpose / Deliverables / Preliminary findings / Execution sequence / Non-claims / Research conclusion |
| architecture-complexity-audit.md | 161 | Audit principle / Findings（CA-01..CA-N）|
| deployment-topology-comparison.md | 202 | Scoring method / Option A Local-first / Option B Monolith+external / Option C Distributed / Scorecard / Fit by workload / Explicit triggers |
| independent-review-handoff.md | 158 | Reviewer mandate / Exact artifacts / Baseline & currentness / Required independent checks（Source authenticity / Mature project research / Architecture mapping）|
| mature-project-research.md | 502 | Research method / Memory architecture（Mem0, Zep/Graphiti, Letta, Hermes） / Agent runtime & durable workflow / … |
| open-questions.md | 181 | Critical blockers / Technology open questions / Currentness & repo governance（PR #44/#43, PR #28, PRs #31–#35）/ Evidence needed |
| owner-dependency-register.md | 103 | Register / Required response format / Known blocking inputs / Escalation / Chinese version |
| owner-technology-review-synthesis.md | 206 | Owner branch snapshot / Owner findings（B Domain Model, C Agent Integration, D Canonical Memory, E Memory Compiler, F Memory Runtime, …）|
| research-evidence-register.md | 238 | Project source register / Official docs / Rust crate evidence / Quality labels / Limitations / Owner review evidence |
| rust-ecosystem-assessment.md | 123 | Assessment rules / Candidate assessment / Ecosystem conclusions（runtime & DB access, search, durable execution, authorization）|
| technology-capability-matrix.md | 133 | Classification / Capability map / Details（3.1 Storage is transaction authority / 3.2 Forget is not a DB feature / 3.3 Indexes are projections / 3.4 Durable workflow orthogonal）|
| technology-recommendation.md | 213 | Decision boundary / Stack 1 minimum / Stack 2 balanced / Stack 3 high-scalability / Comparison / Investigation order / Conditional recommendation |
| workload-model.md | 168 | Known vs unknown / Profiles / Sizing / Benchmark dimensions |
| baseline/architecture-baseline.md | 210 | Scope & method / Repo snapshot / Normative baseline / Technology decision status / Coverage & implementation status / Governance context / Findings & risks |
| owner-remediation/CGH-APPLIED-REVIEW-001.md | 195 | Executive decision / Artifacts & pins / Findings（CGH-P0-001..）|
| owner-remediation/OWNER-REMEDIATION-001.md | 138 | Remediation governance / Owner D..I / Cross-owner publication sequence |

现状事实（我实测）：
1. 16 个 `.md` 全部**没有 YAML frontmatter**，正文是「英文段 + 中文段」同文件并列。
2. `TECH-REALITY-001-A` 在 `docs/en/`、`docs/zh-CN/` 下**没有镜像副本**（0 条匹配），所以 `BILINGUAL-MANIFEST` 只涉及本目录内部中英对等。
3. 文件之间存在主题重叠：复杂度审计、能力矩阵、技术建议、部署拓扑、工作负载、证据登记、Owner 评审结论会互相引用同一批结论；目前没有单一的「决策状态/结论索引」把「已定 / 未定 / 需要 Owner 输入」收敛到一处。

## 收敛目标（由你定义细节，不要照抄我的措辞）
把这批文档收敛成一套**自洽、可审、与 V3 纯架构冻结基线对齐**的研究文档集。对齐基准是仓库里的 `13-engineering-decisions/architecture-freeze-v3-contract.md`（含 Owner 裁决 OD-01..OD-04、单一 SQLite UoW、Authority/投影/证据链等冻结结论）——请你自己读它，再决定每份研究文档该与它对齐到什么程度。至少要消除：结论互相矛盾、同一事实两处不同数字、已被 V3 冻结的决定仍写成「待定」、以及同一论证在 5 个文件里重复展开。

## 证据纪律
- 不许编造数字、日期、版本、URL、commit sha、issue/PR 编号。无法核实的一律标 `UNVERIFIED` 并说明缺什么证据。
- 已有的 evidence pin / blob sha / issue 编号，除非你能证明其失效，否则原样保留。
- 每条规范性结论都要能追到：V3 契约条款、仓库内文件、或你通过 MCP 实际读到的外部来源。纯推断必须标明是推断。

## 本轮交付格式（严格照此，便于我逐字节落盘）
第一部分：**收敛计划表**（Markdown 表格），每份文件一行：
`文件 | 判定（KEEP / REVISE / MERGE-INTO:<file> / RETIRE） | 根本原因（为什么它现在不自洽） | 最小改动 | 风险`
计划按「最根本」排序，不按「最好改」排序。若判定为 MERGE-INTO 或 RETIRE，单独给一段「迁移映射」：哪几段内容要搬到哪个文件、原文件保留什么。

第二部分：**最高优先级 3 个文件的完整替换正文**，用下面这种精确分隔（不要 diff、不要行号、不要额外解释）：
```
=== BEGIN FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/<name>.md
<完整文件正文>
=== END FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/<name>.md
```

第三部分：一行 `ROUND1_REST: <剩余文件列表>`。

## 约束与自检
- 本轮输出控制在 ~60KB 以内；若快到上限，宁可只给 2 个完整文件，也不要截断半个文件。
- 每份被替换的文件：中英两段都要同步更新，语义一致；标题层级保持 `#` / `##` / `###`。
- 不要新增 frontmatter（会触发仓库治理门禁的未分类文档风险），除非你在计划表里单列一条并说明为何必要。
- 不要引入新的外部依赖、图片、二进制。
- 最后用 5 行以内说明：你实际调用了哪些 MCP 工具、读了哪些路径/sha、哪些结论是 UNVERIFIED。

---

<!-- executed prompt round 2: m10-r2.md -->

P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# Round 2：继续 TECH-REALITY-001-A 收敛（同一任务，接续 Round 1）

Round 1 已按你的分块**逐字节落盘**，提交 `f423d0f65c02a2c620dac21b8000f81cec5ae074`（分支 `docs/pure-arch-m10-tech-reality-001a`，基线 `40afc35eb83761aa0f64dac893198bb064542a49`），三个文件已替换：
- `README.md`（16043 B）
- `technology-capability-matrix.md`（14005 B）
- `technology-recommendation.md`（17299 B）

## 本轮交付
按你 Round 1 计划表的**风险排序**（极高→高），本轮处理这 3 个文件：
1. `deployment-topology-comparison.md`（你判 REVISE，风险极高）
2. `baseline/architecture-baseline.md`（REVISE，风险极高；要求保留原始历史基线，增加 V3 对照与状态差异，不重写历史证据）
3. `open-questions.md`（REVISE，风险高；要求把 OD-01～OD-04 移出待决项，历史 PR 状态加历史快照限定）

## 一致性要求（必须遵守）
- 这三个文件必须与 Round 1 新写的 `README.md` 的**统一决策状态索引**一致：你引入的状态分层（V3 已冻结 / 条件性候选 / OPEN / UNVERIFIED）用同一套词、同一套含义；不要在这三份里发明第二套状态词。
- 如果你发现 Round 1 的 README 索引本身需要微调才能容纳这三份，**把 README 一起重发**（同格式，完整正文），并在正文里说明改动点；否则不要动它。
- 保留既有 CA-/CGH-/OD-/PR 编号与 evidence pin；不删历史证据，只加「历史快照/当前性」限定。
- 中英两段同步；不加 frontmatter；不引入新外部事实。

## 输出格式（与 Round 1 相同，严格）
第一部分：**本轮 3 个文件的完整替换正文**，逐个：
```
=== BEGIN FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/<path>.md
<完整正文>
=== END FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/<path>.md
```
第二部分：一行 `ROUND2_REST: <剩余文件列表>`（按你建议的下一轮顺序）。
第三部分：≤6 行说明：本轮你实际读了哪些 sha/路径、哪些结论是 `UNVERIFIED`、以及你对 Round 1 三个文件的任何**冲突发现**（如果新内容与 Round 1 的表述冲突，明确列出，不要默默改口径）。

## 预算
约 60KB 上限；宁可少给一个完整文件，也不要截断。若只能给 2 个，`ROUND2_REST` 里补上未完成的那一个。

---

<!-- executed prompt round 3: m10-r3.md -->

P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# Round 3：继续 TECH-REALITY-001-A 收敛

Round 2 已逐字节落盘并提交 `dd8a2f5854`（分支 `docs/pure-arch-m10-tech-reality-001a`，基线 `40afc35e`）：
- `deployment-topology-comparison.md`（22775 B）
- `baseline/architecture-baseline.md`（30329 B）
- `open-questions.md`（27953 B）

## 本轮处理这 4 个文件（按你 ROUND2_REST 顺序）
1. `owner-technology-review-synthesis.md`
2. `research-evidence-register.md`
3. `owner-dependency-register.md`
4. `architecture-complexity-audit.md`

## 一致性硬要求
- 沿用 Round 1 建立的统一状态词表（V3 已冻结 / 条件性候选 / OPEN / UNVERIFIED），并沿用 Round 2 的「历史快照 / 当前性」限定写法；不要发明第二套。
- `research-evidence-register.md`：保留全部既有 Blob SHA、来源 URL、证据 pin；只增加 V3 证据层级与 `UNVERIFIED` 标记，不得删除或重算已有 pin。
- `owner-dependency-register.md`：已由 V3 解决的输入改为「只读前提」，只登记仍缺的 Owner 领域输入与验收证据；与 `open-questions.md`（Round 2 已改）不重复。
- `architecture-complexity-audit.md`：保留 CA-01～CA-12 编号与独有发现；与 `technology-capability-matrix.md`（Round 1 已改）重复的技术解释改为引用，不重复展开。
- `owner-technology-review-synthesis.md`：保留 B–I/Storage 各 Owner 原始结论与精确 pin，增加 V3 决策优先级与当前性限制，不把 Owner 提案提升为 V3 冻结 API。
- 若发现与 Round 1/2 已落盘内容冲突，**明确列出**，并给出你选择的统一口径；必要时同轮重发受影响文件（完整正文）。

## 输出格式（严格）
第一部分：4 个文件的完整替换正文：
```
=== BEGIN FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/<path>.md
<完整正文>
=== END FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/<path>.md
```
第二部分：一行 `ROUND3_REST: <剩余文件>`。
第三部分：≤6 行：读了哪些 sha/路径、哪些 UNVERIFIED、与已落盘内容的冲突清单。

## 预算
约 90KB 上限；宁可只给 3 个完整文件，也不要截断。

---

<!-- executed prompt round 4: m10-r4.md -->

P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# Round 4：TECH-REALITY-001-A 收敛收尾（最后 4 个 REVISE 文件）

Round 3 已逐字节落盘并提交 `342ef88182`：
- `owner-technology-review-synthesis.md`（25246 B）
- `research-evidence-register.md`（27267 B，原 31763）
- `owner-dependency-register.md`（11787 B）
- `architecture-complexity-audit.md`（21400 B）

## 本轮处理（ROUND3_REST 前 4 个）
1. `mature-project-research.md`（502 行，最大文件；你判 REVISE：把「产品能力」与「适用边界 / Brain 自有工作 / 未验证项」分开）
2. `rust-ecosystem-assessment.md`（REVISE：生态成熟 ≠ ADR 批准，也不等于依赖已选定）
3. `independent-review-handoff.md`（REVISE：审查任务要覆盖决策状态、双语一致、证据 pin、V3 冲突、非声明）
4. `workload-model.md`（REVISE：Profile S/M/L 是假设，禁止推导未提供的 QPS/P95/容量/SLA）

## 另外两个文件（KEEP）本轮**不要改**
`owner-remediation/CGH-APPLIED-REVIEW-001.md`、`owner-remediation/OWNER-REMEDIATION-001.md` 你判 KEEP：保留原文与 P0/P1 编号，只在 README（Round 1）里被引用。若你发现 README 对它们的引用措辞需要微调，**连同 README 一起重发**；否则明确写 `NO-CHANGE-CONFIRMED` 并说明依据。

## 一致性硬要求
- 沿用同一状态词表与「历史快照/当前性」写法；不要出现第二套状态词。
- `mature-project-research.md` 必须保留原有项目清单与来源/证据 pin，只重组章节与限定结论；不得删除项目。
- `workload-model.md` 不得新增任何数字；所有容量/QPS/P95/SLA 只能来自已有文档或被标 `UNVERIFIED`。
- 若发现与 Round 1–3 已落盘内容冲突，逐条列出并给统一口径（必要时重发冲突文件）。

## 输出格式（严格）
第一部分：本轮要改的文件的完整替换正文（若含 README，也放这里）：
```
=== BEGIN FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/<path>.md
<完整正文>
=== END FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/<path>.md
```
第二部分：一行 `ROUND4_REST: <剩余>`（KEEP 文件请标 `KEEP-UNCHANGED`）。
第三部分：≤8 行：读过的 sha/路径、UNVERIFIED 清单、冲突清单、以及「全套 16 文件现在是否自洽」的自评（是/否 + 理由）。

---

<!-- executed prompt round 5: m10-r5.md -->

P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# Round 5：最后一个文件 `mature-project-research.md`（TECH-REALITY-001-A）

上一轮（Round 4）因预算只交付了 3 个文件，`mature-project-research.md`（503 行，最大）未交付。本轮只处理它，不要碰其它文件。

## 仓库与状态（请用 GitHub MCP 实读，读不到必须明说）
- repo：`oahcom/AiMemoryBrainArchitecture`
- 基线：`40afc35eb83761aa0f64dac893198bb064542a49`
- 分支 head：`2c756a0c5f`（Round 1–4 已落盘 13 个文件）
- 已收敛文件（保持同一套状态词与「历史快照/当前性」写法）：`README.md`、`technology-capability-matrix.md`、`technology-recommendation.md`、`deployment-topology-comparison.md`、`baseline/architecture-baseline.md`、`open-questions.md`、`owner-technology-review-synthesis.md`、`research-evidence-register.md`、`owner-dependency-register.md`、`architecture-complexity-audit.md`、`rust-ecosystem-assessment.md`、`independent-review-handoff.md`、`workload-model.md`
- 统一状态词：**V3 已冻结 / 条件性候选 / OPEN / UNVERIFIED**

## 本轮任务
`mature-project-research.md` 当前把「产品能力描述」「对本 Brain 的适用边界」「Brain 必须自建的部分」「未验证项」混在一处。请重组为可审结构，并且：
- **保留全部既有项目条目、版本号、来源 URL、证据 pin、Blob SHA**，一个都不许删；只允许重组章节、加限定、加状态列。
- 每个项目项必须能把「这是产品事实」与「这是我们据此的推断」分开。
- 明确写出哪些结论是 `UNVERIFIED`（例如无法从一手来源确认的能力）。
- 与 V3 冻结基线冲突之处以 V3 为准，并列出冲突条目。
- 中英双段同步、语义一致；不加 YAML frontmatter；不引入新外部事实。

## 输出格式（严格）
第一部分：一个文件完整正文：
```
=== BEGIN FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/mature-project-research.md
<完整正文>
=== END FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/mature-project-research.md
```
（不要用 `<escape>` 包裹标记行，不要代码围栏包住整个文件，不要行号。上一次回复被 UI 包了 `<escape>`，我做了兼容，但请直接给纯文本。）

第二部分：**六问自检**（逐条如实回答，附实测依据）：
1. 解决了什么问题；
2. 解决率；
3. 实战/校验有没有做（列出你实际执行的检查）；
4. 引入了多少复杂度；
5. 复杂度怎么降解、有没有隐藏风险；
6. 每条新增逻辑是否都打在根因上、是否具体可验证。

第三部分（≤10 行）：
- 你实际调用的 MCP 工具与读取的路径/sha；
- `UNVERIFIED` 清单；
- 与已落盘 13 个文件的冲突清单（逐条给统一口径）；
- 全 16 文件自洽性自评（是/否 + 理由）；
- 一行 `BILINGUAL-MANIFEST: COMPLETE` 或 `INCOMPLETE:<原因>`。

## 预算
≤90KB。绝不允许输出半个文件：宁可从简（保留结构与所有项目，删掉可合并的重复论证），也不要截断。

---

<!-- executed prompt round 6: m10-r6.md -->

P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# Round 6：补齐 `mature-project-research.md` 的双语对等（你自己判了 INCOMPLETE）

Round 5 已逐字节落盘并提交 `a360130b87`。你在自评里写：`BILINGUAL-MANIFEST: INCOMPLETE`，理由是「主体项目事实与推断段落仍有部分仅英文」。

仓库双语门禁 `scripts/check_bilingual_docs.py` 在本地已跑过：**结构缺口 0**（`bilingual baseline: 74 frozen, 0 new gaps`），但它要求 PR 正文声明 `BILINGUAL-MANIFEST: COMPLETE`。所以现在必须二选一，由你裁决：

- **A**：把 `mature-project-research.md` 补齐到中英对等，然后声明 COMPLETE；
- **B**：如果确实存在结构性不可对等（例如某些表格列无法双语），给出 `BILINGUAL-EXCEPTION: APPROVED` 所需的例外说明（缺失路径 / 原因 / 范围）。

请先实际读 head `a360130b87` 上的该文件（GitHub MCP），确认到底哪些段落缺中文，再选 A 或 B。**不要凭记忆判断。**

## 若选 A：输出完整替换正文
```
=== BEGIN FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/mature-project-research.md
<完整正文>
=== END FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/mature-project-research.md
```
硬要求：
- 保留全部项目条目、版本、来源 URL、证据 pin、Blob SHA（一个都不许删）。
- 补齐方式优先「合并重复 + 精简英文长句 + 补中文段」，**不要靠无限扩写**；成稿体积目标 ≤ 95KB。
- 统一状态词仍是 **V3 已冻结 / 条件性候选 / OPEN / UNVERIFIED**；历史材料带「历史快照 / 当前性」限定。
- 不加 YAML frontmatter；LF 换行；不要 `<escape>`、不要代码围栏包全文。

## 另外两个小交付（同轮给出，纯文本，不要文件围栏）
### (1) Work Item 证据清单
仓库的 `Session Evidence` 门禁要求 PR 声明 `Work Item ID: AID-YYYY-NNN(N)`，并在 `14-ai-development/work-items/<AID>/manifest.yaml` 里有 `session_evidence` 条目，配套 `session-evidence.md` 至少含 `# Session role / use case`、`## Actual AI input`、`## AI-visible output` 三段。请按仓库既有 manifest 形状（参考 `AID-2026-1013/manifest.yaml`，可用 MCP 读）给出：

- 建议的 `AID-2026-1020` 的 `manifest.yaml` 全文（YAML，字段与既有条目对齐；`executed_prompt_provenance`/`session_reference_status` 按真实情况选 `NOT_VERIFIED`/`NOT_RECORDED`，`executed_prompt_sha256` 用 64 个 0、`executed_prompt_bytes: 0` 表示未提交快照）；
- 同目录 `session-evidence.md` 全文（三段必备，写清实际投递了什么、你产出了什么、哪些未验证）。

用这两个标记包起来，方便我落盘：
```
=== BEGIN FILE: 14-ai-development/work-items/AID-2026-1020/manifest.yaml
...
=== END FILE: 14-ai-development/work-items/AID-2026-1020/manifest.yaml
=== BEGIN FILE: 14-ai-development/work-items/AID-2026-1020/session-evidence.md
...
=== END FILE: 14-ai-development/work-items/AID-2026-1020/session-evidence.md
```
注意：`base_commit_sha` 必须是 `40afc35eb83761aa0f64dac893198bb064542a49`；`base_branch: main`；`scope.in_scope` 只能列 `13-engineering-decisions/technology-research/TECH-REALITY-001-A/`、`14-ai-development/work-items/AID-2026-1020/`、`14-ai-development/work-items/INDEX.md`（INDEX 由仓库生成器重渲染）。

### (2) PR 正文草稿
按 `.github/PULL_REQUEST_TEMPLATE.md` 全部字段给一份可直接粘贴的 PR body（英文为主、关键处中文），必须包含：
- `Work Item ID: AID-2026-1020`
- `Related issue(s): NONE`（并按模板保留空的 per-Issue 表头与分隔行，不写数据行）
- `AI-assisted work: YES`
- `Session evidence reference(s): 14-ai-development/work-items/AID-2026-1020/session-evidence.md`
- `Bilingual documentation` 段里的一行 `BILINGUAL-MANIFEST: COMPLETE`（或例外声明）
- 3 列映射表（Related Issue / Issue AI-assisted work / Evidence refs）
- 明确写：这是**纯架构研究文档收敛**，不含 Rust 代码、不含 CI 脚本、不含治理规则变更。

## 输出顺序
1. 先给 A/B 裁决 + 一句依据（读到的实际缺中文段落清单，最多 10 条）。
2. 再给 `mature-project-research.md` 完整正文（若选 A）。
3. 再给 manifest + session-evidence.md。
4. 最后给 PR body 草稿。
5. 末尾 ≤6 行：实际调用的 MCP 工具/路径/sha、剩余 UNVERIFIED、冲突清单。

## 预算
总量 ≤ 110KB。若会超，先保证 (1)(2) 两个小交付完整，再把 `mature-project-research.md` 放到下一轮——但必须明确写 `DEFERRED: mature-project-research.md`，不要给半截文件。

---

<!-- executed prompt round 7: m10-r7.md -->

P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# Round 7：确切 Head 已给出 —— 交付 `mature-project-research.md` 完整正文 + 最终 AID-2027-026 证据清单 + PR body

你上一轮拒绝输出正文的理由是「短 SHA `a360130b87` 无法解析，不能证明读到的是精确 Head」。本轮我给全 40 位，理由消失。

## 确切标识（请用 GitHub MCP 逐项核验）
- repo：`oahcom/AiMemoryBrainArchitecture`
- 分支：`docs/pure-arch-m10-tech-reality-001a`
- **完整 Head SHA：`a360130b870cca8d4720c3b314262dc185c42472`**
- base：`40afc35eb83761aa0f64dac893198bb064542a49`
- 你上轮读到的 `mature-project-research.md` blob：`115f47af30183235f9bfbd096ff02e860c230204`
- 请核验：该 blob 是否就是 `a360130b87` 上的版本。**若 MCP 仍解析不到这个 40 位 SHA，就明确写 `HEAD_UNRESOLVED` 并改用「分支最新 + blob SHA 一致」作为读取依据**——但本轮必须交付正文，不得再以解析问题推迟（我这边 `git rev-parse` 实测该 SHA 就是分支 tip）。

## Owner 裁决（本轮的硬约束）
代表 Owner 已为 M10 锁定全局唯一 AID：**`AID-2027-026`**。上一轮你用的 `AID-2026-1020` 作废，本轮所有产出必须改用 `AID-2027-026`（路径、manifest 字段、PR body 全部统一）。

## 本轮要交付的四件东西

### ① `mature-project-research.md` 完整替换正文
你上轮自己列出的缺口清单（3.4 PydanticAI/Rig、4.2 Kafka/Redpanda、5.1–5.4 SQLite/PostgreSQL/FTS5/Tantivy/Qdrant/LanceDB、6.1–6.3 Cedar/OpenFGA/SpiceDB/OPA、7 Observability、8 Cross-project conclusions、9 Unverified items、11.1–11.7）必须逐项补齐中文对应段——**逐节对等**，不能用第 10 节的整体中文概述替代。

```
=== BEGIN FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/mature-project-research.md
<完整正文>
=== END FILE: 13-engineering-decisions/technology-research/TECH-REALITY-001-A/mature-project-research.md
```
硬要求：保留全部项目条目/版本/URL/证据 pin/Blob SHA；不加 frontmatter；LF；体积目标 ≤ 110KB；补中文优先「合并重复 + 精简英文长句」，不得无限扩写；状态词仍是 **V3 已冻结 / 条件性候选 / OPEN / UNVERIFIED**；历史材料带「历史快照 / 当前性」限定；Restate `v0.12.1` release 与 HEAD manifest `0.13.0` 必须保留为不同 pin 类型，不得合并成单一版本事实。

### ② 最终 `AID-2027-026/manifest.yaml`
这次是**已完成态**，不是提案态：
- `work_item_id: AID-2027-026`
- `status` 用 `DISPATCHED`（与仓库既有在途项一致）
- `implementation.status: IMPLEMENTED`
- `files_changed` 必须精确列出本 PR 实际改动的 15 个文件：`TECH-REALITY-001-A/` 下 14 个 md + `14-ai-development/work-items/AID-2027-026/{manifest.yaml,session-evidence.md}` + `14-ai-development/work-items/INDEX.md`（INDEX 由仓库生成器重渲染，你按“生成器输出”描述即可）
- `scope.in_scope` 三项：`13-engineering-decisions/technology-research/TECH-REALITY-001-A/`、`14-ai-development/work-items/AID-2027-026/`、`14-ai-development/work-items/INDEX.md`
- `base_commit_sha: "40afc35eb83761aa0f64dac893198bb064542a49"`，`base_branch: main`
- `session_evidence` 一条：`role: research_authoring`、`issue_refs: []`、`implementing_ai_session` 写真实的 ChatGPT 会话标识（见下）、`executed_prompt_sha256` 用 64 个 0 / `executed_prompt_bytes: 0` / `executed_prompt_provenance: NOT_VERIFIED` / `session_reference_status: NOT_RECORDED`（未提交快照时的既有写法）
- 真实会话标识：`conversation:6b15204c-6f8c-83ec-8fa9-93c41d41b3eb`（Round 4b–7 均在此会话），早期轮次 `conversation:6b151161-f120-83e8-ad33-7b5a4ae845e2`
- `review.status: PENDING`，`reviewer_identity: NOT_ASSIGNED`（独立审查尚未发生，不得写 APPROVED）

### ③ 最终 `AID-2027-026/session-evidence.md`
三段必备标题：`# Session role / use case`、`## Actual AI input`、`## AI-visible output`（可再加 `## Coordinator verification`、`## Not verified`）。写实：你被投递了哪些轮次、读到了哪些文件/sha、产出了哪些文件、哪些未验证（CI、独立审查、Owner 验收）。

### ④ PR body 最终稿
按 `.github/PULL_REQUEST_TEMPLATE.md` 全字段，`Work Item ID: AID-2027-026`、`Related issue(s): NONE`（保留空表头+分隔行）、`AI-assisted work: YES`、`Session evidence reference(s): 14-ai-development/work-items/AID-2027-026/session-evidence.md`、`Bilingual documentation` 段内一行 `BILINGUAL-MANIFEST: COMPLETE`（若你判定仍无法声明，改为 `BILINGUAL-EXCEPTION: APPROVED` 的完整六要素说明并说明为什么不成立）、3 列映射表。明确写：纯架构研究文档收敛，14 个 md，不含 Rust 代码/CI 脚本/治理规则变更。

## 输出顺序
1. 一行 HEAD 核验结论（`HEAD_CONFIRMED` 或 `HEAD_UNRESOLVED + 依据`）。
2. ①（完整正文）。
3. ② ③（两个小文件）。
4. ④ PR body。
5. 末尾 ≤6 行：六问自检的精简结论（问题/解决率/实测/复杂度/隐藏风险/根因对齐）。

## 预算
总量 ≤ 130KB。**不允许**再把 ① 推迟；若 ① 与 ②③④ 合计会超预算，先给 ① 完整正文，②③④ 写 `DEFERRED` 并在下一轮补。

---

<!-- executed prompt round 8: m10-r8.md -->

P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# Round 8：收尾小修 + 独立审查编排件（PR #2886 已开）

你的 Round 7 产出已**逐字节落盘**并推送：
- PR：**#2886** `https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2886`
- head：`461c104e708b6fa42fac002d8d0149d3d389ad25`，base `40afc35eb83761aa0f64dac893198bb064542a49`
- 已落盘：`mature-project-research.md`（69473 B）+ `AID-2027-026/manifest.yaml` + `AID-2027-026/session-evidence.md` + 重渲染的 `INDEX.md`
- 本地已过：`check_bilingual_docs.py`（`74 frozen, 0 new gaps`）、`render_work_item_index.py --check`（411 dirs）

## 本轮四个小交付（都很短，不要重发长文件）

### ① 修一个结构缺陷：重复的 `## 9.`
落盘后的 `mature-project-research.md` 里有两个 `## 9.`：
- L438 `## 9. Unverified items / 未验证事项`
- L454 `## 9. Project Owner technology-review cross-check / 项目 Owner 技术审查交叉核对`

请给出**唯一正确**的修法，并只输出需要改的那一行（旧行 → 新行），例如：
```
OLD: ## 9. Project Owner technology-review cross-check / 项目 Owner 技术审查交叉核对
NEW: ## 9.5 ...
```
（如果你要连带调整后文编号，把需要改的行一并列出；只列行，不重发全文。请先读 head `461c104e70` 的实际标题顺序再决定。）

### ② 确认双语声明
`mature-project-research.md` 已按你的 A 方案补齐中文对应并落盘。请基于 head `461c104e70` 的实际内容回答：`BILINGUAL-MANIFEST: COMPLETE` 是否成立？若不成立，给出仍缺的具体章节（最多 10 条），并说明是结构不可对等还是内容遗漏。

### ③ 三方六维独立冷启动审查：定义 + 可直接投递的三份提示词
PR 退出条件要求「连续两轮、三方、六维、独立冷启动、0 P0 / 0 P1、全 APPROVE」。请给出：
- **六维**的精确定义（你定义，需覆盖：决策状态与 V3 一致性 / 证据真实性与 pin 完整性 / 双语语义对等 / 与其它赛道零文件重叠 / 文档内部自洽与重复论证 / 治理与 CI 影响面）；
- **三方**如何分工（例如 A=架构权威、B=证据与来源、C=治理与双语），各自审哪几维；
- **可直接投递给审查会话的提示词全文 ×3**（每份都必须：要求先 `git fetch` / GitHub MCP 读 `461c104e70` 上述 17 个路径；禁止修改任何文件；输出格式为 `P0: n / P1: n / 六维逐项结论 / APPROVE|REQUEST_CHANGES`；并写明「你不是本文档作者」的独立性声明）。

### ④ 11 字段 `AIMBA_REVIEW_EVIDENCE` 单行格式
请定义这 11 个字段的字段名与取值，并给一行**模板**（用 `<PLACEHOLDER>` 占位），必须是单行、可粘进 PR 评论。字段需覆盖：PR 号、冻结 head sha、base sha、CI 结论、Session Evidence 结论、两轮审查结论、P0/P1 计数、三方标识、六维覆盖、双语清单、ready-for-release 状态。

## 输出格式
按 ① ② ③ ④ 顺序，纯 Markdown，不要文件围栏，不要 `<escape>`。总量 ≤ 25KB。
末尾 3 行内：你实际调用的 MCP 工具 + 读到的 head/sha + 未核验项。
