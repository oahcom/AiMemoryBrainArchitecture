# AID-2026-835 — dispatched task book (prompt v1)

Source: the task book actually dispatched to this subagent session by the
coordinating session on 2026-12-02. The ChatGPT-side original ruling request is
NOT_AVAILABLE in this session; the Owner ruling quoted below was read from
`D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-184405.md`
Q1=A by the coordinating session.

## Task book (verbatim)

You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**crates 代码 PR，单 PR ≤400 行。**

### Owner 裁决（原文 `D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-184405.md` Q1=A）

审计确认：`collect_production_candidates` **无条件调用 `search_fts5(Strict)`**，无 feature/env 开关，且 `Lexical Fallback` 全仓零实现。V3 硬约束是「生产检索唯一默认 Lexical Fallback，FTS5 与向量库不得设为生产默认」。

裁决原文要点：
- 在 `memory-storage-sqlite` 的现有检索实现模块中新增 **`search_lexical`**，**复用 `search_fts5` 的参数形状、返回类型及错误类型**，不引入第二套候选结果协议；
- `collect_production_candidates` **默认调用 `search_lexical`**；`search_fts5` 保留为**显式 opt-in**（feature 或明确配置），**不得作为隐式 fallback**；
- 若现有结果类型无法表达 Lexical 结果，**先证明差异并单独说明**，不要静默引入不兼容新类型。
- 最低匹配语义（逐条实现）：① 只检索 canonical 文本，**不访问 FTS5 虚拟表**、不依赖其索引；② 查询与文本做**一致的 Unicode 小写归一化**后匹配，至少支持**大小写不敏感子串匹配**；③ **空查询不返回全量**、无匹配返回空集合；④ 排序**确定性**：同级匹配用稳定的 canonical 标识排序，不依赖 SQLite 未声明行序；⑤ **不承诺** BM25/短语/前缀/复杂分词，不得伪装成已实现。
- 该 PR **只补最小 lexical 实现 + 切默认 + 显式控制 FTS5**；**不得**把完整 FTS5 Port 接入或 7 Port 拆分塞进来；**必须加测试证明默认路径不调用 FTS5**。

### 任务
1. 从最新 `origin/main` 起分支 `feat/2026-12-02-lexical-fallback-default`。先读 `crates/memory-storage-sqlite/src/` 里 `search_fts5`、`collect_production_candidates` 的实现与调用点，以及 `brain-cli` 里直接调用 `search_fts5` 的那处（审计点名 `brain-cli` 把 `search_fts5` 当业务 API）。
2. 实现 `search_lexical`（签名/返回类型/错误类型与 `search_fts5` 对齐）；`collect_production_candidates` 默认改调它；FTS5 变成显式 opt-in（feature 或显式配置二选一，选改动面小的那种并说明理由）。`brain-cli` 那处调用必须改为走生产默认路径，不得直接调 `search_fts5`。
3. 测试（≥5）：默认路径不触及 FTS5（可用替换/mock 或断言未调用证明）；大小写不敏感子串命中；空查询返回空而非全量；无匹配返回空集合；排序确定性（同一查询多次结果稳定）；含 Unicode 大小写差异的用例。
4. 验证：
```
python -X utf8 D:\code\opencode-supervisor\oc_tools.py cargo-check --worktree <wt> --test -p memory-storage-sqlite
cargo test -p memory-storage-sqlite
cargo test -p brain-cli        # 若受影响
cargo clippy -p memory-storage-sqlite -p brain-cli --all-targets -- -D warnings
cargo fmt -p memory-storage-sqlite -p brain-cli -- --check
```
5. AID：`git ls-remote origin "refs/heads/aid-claims/AID-2026-83*"` + `git grep "AID-2026-83" origin/main` 双检后取 **835**（被占顺延 836/837/838…，避开 826/829/830/833/834）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书原文逐字，注明来源，保留 `NOT_AVAILABLE`）。
6. `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR（base `main`）。标题 `feat(storage): make lexical fallback the production default and gate FTS5 behind an explicit opt-in (AID-2026-83X)`；
   正文含 `## Summary`、`## Verification`（真实输出）、`## Breaking change`（若有，逐条列出：默认检索语义变化、FTS5 需显式开启）、`## Not claimed`（明确写"未实现完整 FTS5 Port、未做 7 Port 拆分、未宣称任何 RT 门禁通过"）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
7. claim：`python -X utf8 scripts/ci/claim_work_item.py --id <AID> --pull-request <PR号>`（`$env:GITHUB_TOKEN` 读 `.ghtok`）；失败最多重试 6 次。
8. GraphQL 读 `mergeable` 与 `statusCheckRollup`。

### 边界
只改 `crates/memory-storage-sqlite/`、受影响的 `crates/brain-cli/` 调用点、自己的 work item 目录与 INDEX；**不碰 `Cargo.toml` 的 workspace 成员**；不 merge、不 force push、不碰别人 PR。

### 回报（≤12 行）
实际 AID、PR 号与 URL、新 head、`search_lexical` 签名与归一化策略、默认路径切换点、FTS5 opt-in 方式、测试名与数量、clippy/fmt、是否发现结果类型不足（若有，给差异说明）、claim 结果、mergeable 与红项归因。

## 任务追加（并入同一 PR，逐字）

【任务追加——必须并入你的 PR】并行盘点发现一处你任务书里没写的**同类违规**，必须一起处理：

`crates/brain-cli/src/main.rs:1419` 不仅直连 `search_fts5(..., Strict)`，而且**绕过了 `VerifiedReadAuthority`**（读路径没有经过授权校验）。你正在把该调用点改成走生产默认路径，请在同一个 PR 里一并修掉旁路：

1. 该调用点改为：**先经 `VerifiedReadAuthority`（或同层既有的授权校验入口）取得读授权，再走生产默认检索（`search_lexical`）**；
2. 断言顺序：无有效读授权时**不得**发起任何检索（fail-closed），并为此加一条测试；
3. 若是 `brain-cli` 目前根本没有可用的授权上下文，**不要伪造一个**——改为让该路径返回明确错误（例如 `ReadAuthorityUnavailable`）并 fail-closed，同时在 PR 正文的 `## Breaking change` 里写明"CLI 检索需带读授权"。

其余约束不变：不碰 workspace 成员、不 force push、不改其它 crate 拓扑。回报里加一行：`VerifiedReadAuthority` 旁路的处置方式与新增测试名。
