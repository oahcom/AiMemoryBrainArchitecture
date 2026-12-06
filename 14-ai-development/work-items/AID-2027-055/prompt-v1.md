P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 任务：`docs/architecture-convergence/` 第一部分纯架构收敛（M02）

## 0. 工具与读取方式（先做这一步）
1. 先枚举你的 ALL_TOOLS，确认 GitHub MCP（读取 `oahcom/AiMemoryBrainArchitecture`）、远程 VM/Node MCP、Session Ops MCP 是否挂载；挂载就直接调用，**不要要求人类粘贴大段文件，也不要把任务自交接给另一个自己**。
2. 若能读 GitHub：仓库 `oahcom/AiMemoryBrainArchitecture`，**精确 commit `40afc35eb83761aa0f64dac893198bb064542a49`**（origin/main HEAD）。以下 blob SHA 供你按 SHA 直读，避免全文塞进上下文。
3. 如果 GitHub MCP 不可用：只允许向我索要**指定文件**的原文（一次列全你要的文件），不要凭记忆写仓库事实。

## 1. 硬边界（越界即作废）
- 本仓库是纯架构项目。**禁止**改动：`crates/**`、`benchmarks/**`、`Cargo.toml`、`Cargo.lock`、`00-governance/**`、`14-ai-development/**`、`scripts/**`、`.github/**`、`docs/en/00-governance/**`、`docs/zh-CN/00-governance/**`、`docs/en/14-ai-development/**`、`docs/zh-CN/14-ai-development/**`、`docs/governance/**`。
- **禁止**触碰其他活跃赛道：根级 `01-system-architecture/**` ~ `10-storage-consistency/**`、`13-engineering-decisions/rt-evidence-ledger*`、`13-engineering-decisions/architecture-freeze-v3-contract*`，以及同目录下不属于本次六个文件的任何文件（如 `ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md`、`-CONTEXT-APPLIED-RUNTIME.md`、`-CURRENTNESS-ADDENDUM-2026-11-18.md`、`-FORGET-AUTHORIZATION-RECOVERY.md`、`-IMPLEMENTATION-ROADMAP.md`、`-INTEGRATION-REVIEW.md`、`-MINIMUM-RUNNABLE-ARCHITECTURE.md`）。
- 只允许修改下面六个路径，其他一律不动。

## 2. 允许修改的六个文件（基线 blob SHA / 行数）
1. `docs/architecture-convergence/README.md` — blob `b085d3c3ae8fa6399a81fa9b1c8d5f9f878fdc2c`，44 行
2. `docs/architecture-convergence/STATUS-TRACKER.md` — blob `0c43a5ea220177c5d8f1cea5fc16dbf276ec7b58`，33 行
3. `docs/architecture-convergence/ARCH-CONVERGENCE-001-SOURCE-OF-TRUTH.md` — blob `aa9d4325cf3a67351ee8532828b76529466f272e`，154 行
4. `docs/architecture-convergence/ARCH-CONVERGENCE-001-CANONICAL-TRANSACTION.md` — blob `927e31fe10ebe0b8dc0893ec75dc10cf25c4f671`，173 行
5. `docs/architecture-convergence/ARCH-CONVERGENCE-001-CONTRACT-DEPENDENCY-MAP.md` — blob `093ee61646dad6541579265d571a2b20da3becad`，102 行
6. `docs/architecture-convergence/ARCH-CONVERGENCE-001-CONFLICT-REGISTER.md` — blob `d8bba2000a99043a43fd6766bf08f2c644df3f2d`，167 行

已知章节结构（用于定位，不代替你读原文）：
- SOT：1 Executive result / 2 Frozen GitHub baseline / 3 Main source classification / 4 Owner branch source inventory（含 4.1 Exact contract status observations）/ 5 README path-map and publication conflicts / 6 Related PR evidence / 7 Missing specification register / 8 Contract dependency map (initial) / 9 Publication and recovery plan / 10 Workstream A disposition。
- CANONICAL：1 Executive disposition / 2 Minimum domain model（2.1 Typed neutral proposition boundary）/ 3 Identity and idempotency contract / 4 Canonical transaction contract（4.1 Semantic owner vs physical substrate、4.2 Atomic canonical commit set、4.3 Storage L1 anchor、4.4 Cursor namespaces）/ 5 Transaction and ingestion state model / 6 Failure and retry semantics / 7 Minimum executable acceptance definitions / 8 Required ADR / Owner decisions（含 ADR-BLOCKED guardrail）/ 9 Implementation boundary / 10 Open issues and exit criteria。
- DEPMAP：1 Purpose / 2 Authority map / 3 Dependency edges / 4 End-to-end dependency chain / 5 Critical ordering namespaces / 6 Unowned or multiply-described state / 7 Dependency order for convergence / 8 Non-decision。
- CONFLICT：1 Active conflicts / 2 Priority order / 3 Resolution protocol / 4 Explicit non-resolutions / 5 W10 closure review 2026-11-27（AID-2026-253，含 W10 reconciliation accounting、CF-006 / CF-010 evidence anchor）/ 6 Owner dispositions (2026-11-29)（含 Summary、Disposition 计数、Owner 处置原则、"本处置不证明什么"）。
- README：重要说明（使用警告）、规范性架构文档位置、候选架构的生命周期、当前文档列表、更多信息。
- STATUS：阶段定义、已完成项、日期记录，末尾有 `2026-12-04 — Issue #2730 架构与 RT 门禁收敛` 追加段。

## 3. 只读参考（可读不可改）
- `13-engineering-decisions/architecture-freeze-v3-contract.md` 与 `.en.md`（V3 冻结契约；其上 `decision_status: Approved`、`approved_version: content-hash f826f6d1…`）。
- `13-engineering-decisions/rt-evidence-ledger.md` 与 `.en.md`。
- 若要引用主干现状，只引用 commit `40afc35eb8` 上可读到的事实。

## 4. 收敛目标（第一部分）
以"最小、可审查、可追溯"为准则，让这六个文件互相自洽，并与 V3 冻结契约 + 主干 `40afc35eb8` 现状对齐：
1. **单一权威源（SOT）**：事实来源清单一处定义，其他文件只引用条目号，不复制结论；把已过期的主干事实（更新到 `40afc35eb8` 可验证的状态）与缺失规范分开登记。
2. **规范事务边界（CANONICAL）**：原子提交集合、L1 锚点、游标命名空间的表述与 V3 契约一致；不得把"本地持久化即可见""G 侧 ACK 等于外部 AppliedAttestation""生产适配器已可发布"写成既成事实（当前生产适配器两个授权位恒 false，发布态按 Suppressed 处理）。
3. **契约依赖图（DEPMAP）**：边的方向和所有者唯一；不得出现同一条边在两处被不同文字描述且语义漂移；未归属状态显式标注。
4. **冲突登记簿（CONFLICT）**：每条冲突有状态、裁决指针或明确的"未裁决"；已裁决的写裁决来源；不得只改状态字而删除替代指针。
5. **状态追踪器（STATUS）**：只记可验证的里程碑（PR 号 + merge SHA 或 run URL），不写"预计/大概"；与 SOT 的事实条目交叉一致。
6. **README**：文档列表与生命周期说明与上述五份一致；不新增指向不存在文件的链接。

## 5. 写作与格式硬约束
- 六份文件都是**中英同文件双语**（标题与正文均双语）。修改后必须双语语义等价、条目编号一致；末尾/文中保留 `BILINGUAL-MANIFEST: COMPLETE` 声明（若原文已有则更新，不重复堆叠）。
- 不得出现 `TODO`、`待补`、`占位`、`TBD`。
- 不得编造 PR 号、commit SHA、测试数字；只能引用你在 `40afc35eb8` 上真实读到的内容。无法核实的写成 `UNKNOWN` 并说明核验方法。
- 不得新增对 Rust 源码行为的断言，除非该断言在 `40afc35eb8` 的源码/测试里可定位（给出路径 + 符号名，不贴代码）。
- 不贴 Rust 代码，不写实现方案，只写规范事实与边界。
- 保持既有章节编号稳定；确需新增小节时用下一级编号，避免打乱交叉引用。

## 6. 交付格式（机器可直接回收）
按顺序输出四段，不要寒暄：

### A. 差异判断
每条一行：`<文件> | <现状问题> | <改成什么> | <依据锚点>`（依据锚点=路径#章节，或 blob/commit SHA）。

### B. 逐文件 unified diff
每个文件一个块，块头 `### FILE: <path>`，diff 放在 ```diff 围栏内；上下文必须与上面 blob SHA 的原文精确匹配（标准 `git diff -u` 形式，含 `--- a/<path>` / `+++ b/<path>`）。
若某文件无需改动，写 `### FILE: <path>` + `NO-CHANGE: <一句理由>`。

### C. 断言证据表
新增或改写的每条事实性断言：`<断言摘要> | <证据锚点>`；无证据的写 `UNKNOWN | <核验方法>`。

### D. 收尾声明
`BILINGUAL-MANIFEST: COMPLETE`；若被边界阻塞，改为 `BLOCKED: <原因原文>`。

只输出以上四段；不要在回复里重复整篇文档。
