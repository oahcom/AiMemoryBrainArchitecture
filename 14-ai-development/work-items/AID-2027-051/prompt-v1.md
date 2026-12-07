【P0 铁律：ChatGPT 实挂载 MCP 工具自发现（首段强制，发给 ChatGPT 时必须原样保留在第一段）】
请 ChatGPT 在开始任何分析、修改或审查前，首先检查 ALL_TOOLS，直接调用已挂载的 GitHub MCP、远程 VM/Node MCP（如 oachom-local / vm-43-ubuntu）和 session orchestration MCP（so-mcp）拉取 oahcom/AiMemoryBrainArchitecture PR #2850 的真实 diff、CI 日志与仓库文件。严禁假设 ChatGPT 无工具，严禁 OpenCode 退化为手动大段贴文或自接管写规范正文；一切架构规范修改、根因修复与独立审查必须由 ChatGPT 完成。

## 1. 你的角色与本轮目标

你是本任务唯一的逻辑主导者：根因判定、修复方案、正文改动、PR body 改动、校验口径全部由你产出。我是机械执行层（投递、落盘、提交、跑命令），不自撰方案、不改写你的正文。

本轮目标：在**不伪造任何批准、不伪造任何证据**的前提下，把 PR #2850 的三项红灯收敛到可重跑验证的状态，并给出精确到文件/字段/行的改动清单。

## 2. 硬边界（我执行时必须遵守，你出方案时也要落在边界内）

- 工作目录：`D:\code\wt-adopt-2850`（worktree），分支 `docs/arch-05-runtime-convergence-1869`，head `ea51b495f7805bc52348b6028a3087319ec9ca98`，base/origin/main `40afc35eb83761aa0f64dac893198bb064542a49`，ahead 1 / behind 0。
- 允许改：`05-memory-runtime/**`、`docs/en/05-memory-runtime/**`、`docs/zh-CN/05-memory-runtime/**`；以及**本 PR 专属**新建 `14-ai-development/work-items/AID-<本PR唯一ID>/`（须经 `scripts/ci/claim_issue.py` 认领且不撞号）。
- 禁止改：`scripts/**`、`.github/**`、`crates/**`、`benchmarks/**`、任何测试脚本、任何治理规则文件、其他 PR/WorkItem 目录。
- 主机约束：Windows PowerShell，禁止 WSL、禁止 `cmd /c`、禁止 `.bat`；含 `$`/管道/嵌套引号的命令必须先写 `.ps1`/`.py` 文件再执行。

## 3. 我已实测的事实（逐字，来自命令输出；你可用 GitHub MCP 独立复核）

### 3.1 PR 现状
- `state=OPEN`、`isDraft=false`、`mergeable=MERGEABLE`、`baseRefName=main`、`headRefOid=ea51b495f7805bc52348b6028a3087319ec9ca98`。
- `gh pr diff 2850 --name-only` 只有两个文件：
  - `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`
  - `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md`
- 本地 `git diff --name-only origin/main...HEAD` 与上述一致；`git rev-list --left-right --count origin/main...HEAD` = `0	1`。

### 3.2 红灯清单（run 47624504708 / 47624504740 / 47625542481 / 47624504726）

A) `GOV-DOC-002 metadata checks`（Architecture document management gate，job 146002800052）失败，原始行：
```
NEW	APPROVED_WITHOUT_PROVENANCE	01-system-architecture/governance/TYPE_OWNERSHIP.en.md	0d1b14d9d74b3c14512893de473ee4f6fcc2ddc2a72f09b6d63305eb4892b2b1
NEW	APPROVED_WITHOUT_PROVENANCE	01-system-architecture/governance/TYPE_OWNERSHIP.md	339b8ec34b5e0b10168340f768678e0296296c4c2d1c5a2013b4dfe2c507ee9e
CHANGED	APPROVED_WITHOUT_PROVENANCE	05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md	2db7d09330bad2fcb3d2182b2cf7b3eaa952a01e78eeb95ac64be97a72afcc6f
CHANGED	APPROVED_WITHOUT_PROVENANCE	05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md	322880ad9acfc0b465c5275fce48e61b62452b22fec3c9e34cfc0a828009085c
CHANGED	APPROVED_WITHOUT_PROVENANCE	13-engineering-decisions/architecture-freeze-v3-contract.en.md	7d2efd83d75f4196799934aaeb33d8642e6e45a6ae2c06bcc84a93f7b9ed512b
CHANGED	APPROVED_WITHOUT_PROVENANCE	13-engineering-decisions/architecture-freeze-v3-contract.md	95d6339f40dc343f2f626f119a957fbcf32486f319bb1591235b73517a6f627c
```
本地复现（`python -X utf8 scripts/ci/check_approved_status_provenance.py --baseline-base 40afc35eb83761aa0f64dac893198bb064542a49`）= exit 1，输出与 CI 完全一致。
归因实测（`git rev-parse <ref>:<path>`）：
- `13-engineering-decisions/architecture-freeze-v3-contract.md` base=head=`cee037f007882d9e2fdc55e3509c800dd5a22b37`；`.en.md` base=head=`3b49c190779378fbd07922de054089f1da34af9c`。
- `01-system-architecture/governance/TYPE_OWNERSHIP.md` base=head=`5831327212ccfbe08db09b9806987a31e8c80527`；`.en.md` base=head=`c970be5f2e8f173f6cbe367246b1d4db54baf1f1`。
- `scripts/ci/baselines/approved-without-provenance.txt` base=head=`6ea8abf8007ab8fc0fd7cc4a780823cd005ee12c`，其中 `13-engineering-decisions/*` 两条登记的旧哈希是 `be04d7a8…` / `edcd0310…`，`TYPE_OWNERSHIP.*` 完全无条目。
⇒ 这 4 条（2×13-engineering-decisions + 2×TYPE_OWNERSHIP）在 base 与 head 字节相同、基线文件也相同，**属主干既有红**，本 PR 未引入。
- 本 PR 两条是"CHANGED"：基线登记的是旧内容哈希 `da851255…` / `993be1c1…`（等于 frontmatter 里 `approved_version.value`），而当前正文哈希是 `2db7d093…` / `322880ad…`。
- 两个文件的 frontmatter 现状：`decision_status: "Approved"`、`approval_applicability: "Not-Applicable-To-Current-Version"`、`modification_status: "Pending-Reapproval"`、`approved_version.scheme: "content-hash"`。
- 该 gate 的机制（脚本 docstring）：`decision_status: Approved` 必须有 `09-security-governance/approval-records/` 下一条记录，且记录 `document_version` 必须等于**当前正文哈希**；基线文件是 shrink-only 豁免表，内容一改就不再命中。`--baseline-base` 会拒绝 base 基线里没有的条目，所以手写/改哈希的基线条目会被拒。
- 注意：`09-security-governance/**`、`13-engineering-decisions/**`、`01-system-architecture/**` 全在硬边界之外。

B) `Repository hygiene (hard gate)`（job 146006084312，run 47625542481）失败，原始行：
```
ratchet: baseline-id=manifest-blob-pins
ratchet: base=0 candidate=0 added=0 removed=0
ratchet: current=2 regressions=2 remaining_fixed=0
##[error]ratchet regression: PATH_MISSING manifest=14-ai-development/work-items/AID-2026-1013/manifest.yaml field=session_evidence[0].executed_prompt_snapshot_file classification=PATH_MISSING reason=PATH_ABSENT declared=0 actual=<not-queried> algorithm=bytes path=14-ai-development/work-items/AID-2026-1013/prompt-v1.md object_type=not_queried
##[error]ratchet regression: PATH_MISSING manifest=14-ai-development/work-items/AID-2026-1013/manifest.yaml field=session_evidence[0].executed_prompt_snapshot_file classification=PATH_MISSING reason=PATH_ABSENT declared=0000000000000000000000000000000000000000000000000000000000000000 actual=<not-queried> algorithm=sha256 path=14-ai-development/work-items/AID-2026-1013/prompt-v1.md object_type=not_queried
```
同 job 的 base 测量（ref=`40afc35…`）原始行：
```
main=40afc35eb83761aa0f64dac893198bb064542a49 manifests=411 pins=1234 ok=1232 mismatch=0 path_missing=2 incomplete=0 unbound=0 excluded=0 invalid=0 pins_checked=1234
```
⇒ **base 上 path_missing 已经是 2**；`AID-2026-1013/manifest.yaml` 与 `session-evidence.md` 在 base 与 head 字节相同（`git ls-tree` 两侧都只有这两个文件，无 `prompt-v1.md`）。manifest 里 `executed_prompt_snapshot_file` 指向不存在的 `prompt-v1.md`，`executed_prompt_sha256` 是全 0，`executed_prompt_provenance: NOT_VERIFIED`，`executed_prompt_bytes: 0`。该 WorkItem 属于别的工作项（date 2026-12-04），不在本 PR diff 内。
⇒ 这条也是**主干既有红被 ratchet 计成本轮 regression**，但它在硬边界之外（`14-ai-development/work-items/AID-2026-1013/` 不是本 PR 专属 AID）。

C) `Session Evidence`（job 146006084438，run 47625542481）失败，唯一错误行：
```
MISSING: PR description: no parseable Related Issues
```
本地复现（用真实 PR body 调 `scripts/governance/session_evidence/validate.py`）：
```
_extract_field(body, 'Related issue(s)') -> ''
parse_related_issues(body, 'oahcom/AiMemoryBrainArchitecture') -> ValidationError: PR description: no parseable Related Issues
```
根因定位（读 `validate.py` 1415-1520 与 `parse_related_issues` 2100-2135）：
- `_extract_field` **先扫 heading 形态**（`#{1,6}\s+(.+?)`），`FIELD_ALIASES` 里 `'related issues' -> 'related issue(s)'`。
- 当前 body 第 119 行是 `## Related issues` 标题，命中 heading 形态后立即 `return _field_value_from_lines(lines, index)`；紧随其后是空行 + `### Umbrella` 子标题，取值返回空串。
- 因此第 11 行那条合法声明 `- Related issue(s): #1869` **永远不会被读到**（inline 形态只在没有 heading 命中时才扫描）。
- 这是 PR body 章节命名与解析器别名冲突导致的**纯 body 缺陷**，与代码、文档内容无关。
- 附带观察：当前 body 中多处 `—` 显示为 `�?`（U+FFFD），即 body 存进去时就带编码损坏；请一并裁定是否需要整段重写 body。

D) `Test reachability (canary)`（job 146002799854）失败，原始行：
```
test_noop_rerun_keeps_already_released_today_branch_locked (scripts.ci.test_release_train_integration.ReleaseTrainLockLifecycleTests...) ... ERROR
TypeError: ReleaseTrainLockLifecycleTests.test_noop_rerun_keeps_already_released_today_branch_locked.<locals>.local_remote_run() got an unexpected keyword argument 'timeout'
FAILED (errors=1)
```
- 失败文件在 `scripts/ci/test_release_train_integration.py`，本 PR diff 不触及 `scripts/**`。
- `gh run list --branch main --workflow "Test reachability canary"` 最近 5 条：`40afc35…` success、`f309b651…` success、`636494a1…` success。
⇒ 归因 **UNRESOLVED**（main 同树 success、PR 同树 failure，无证据支持本 PR 引入；也无证据支持稳定复现）。按硬边界不得触碰测试脚本，只能记录并在新 run 上复验。

E) 主干同期状态（供你判断"是否主干噪音"）：
- `main@40afc35` 的 `Repository hygiene` 最近 5 次全 failure；`Architecture document management gate` 最近 5 次全 failure。
- 本 PR 已绿的项：`rt-gates`、`crate-layering`、`public-api-snapshot`、`GOV-DOC-001 structural checks`、`Branch freshness vs base`、`Module documentation map (hard gate)`、`Required context drift`、`rust-workspace-test`、`Session Evidence self-test (base/head)`、`Session identity preflight`、`Session identity ratchet`、`Work item ID claim`、`Work-item claim uniqueness`、`Test reachability`、`BMCP conformance suite (canary/hard gate)`、`Schema non-empty audit (hard gate)`、`Bilingual docs coverage (ratchet)`、`Work Item manifest schema`、`Work Item registry validator (hard gate)`、`Prompt-to-commit trace (ratchet)`、`Fence/Cursor single-issuer gate (advisory)`。

### 3.3 通道现状（我这边）
- `chatgpt.com` 直连 TCP 443 不通（Test-NetConnection False，Invoke-WebRequest 42s 超时）。
- 可用出口：`socks5h://127.0.0.1:7000`（`--proxy-check` 输出 `"verdict": "代理生效"`、`"site": {"status": 200, "verdict": "ok"}`、`"full_chain_verified": true`）。
- 12 个登录态 acct1–acct12 均可用（`--rotation` 的 `unavailable` 为空）。
- 本次投递就是经该出口发出的；你收到的这条消息本身即通道可用的证据。

## 4. 必须回答的问题（逐条，不要合并、不要跳）

1. **根因判定表**：对 A/B/C/D 四项分别给出：根因、是否本 PR 引入（PR_ATTRIBUTABLE / MAIN_CARRIED / UNRESOLVED）、判定依据（引用我给的实测行，或你用 MCP 取到的证据）。
2. **精确修复清单**：逐文件给出可直接落盘的改动。
   - C：PR body 要改成什么（给出完整可粘贴 body，或给出最小 diff：哪个标题改名、`- Related issue(s):` 行放在哪、是否需要删除 `## Related issues` 段）。必须保证 `parse_related_issues` 返回 `[1869]`。
   - A：本 PR 两条如何处理（改 frontmatter 哪个字段成什么值 / 还是必须新增 approval record）。**禁止**伪造 `approver`、`external_anchor`、`recorded_by`、`decision_date`；如果你认为只能扩边到 `09-security-governance/approval-records/`，必须说明记录内容如何做到"不是伪造"。
   - A 的 4 条主干残留：给处置方案（扩边修 / 不修并声明 / 其他），并说明扩边是否违反硬边界、需要谁授权。
   - B：`AID-2026-1013/manifest.yaml` 的 `prompt-v1.md` 缺失如何处置（补文件 / 删字段 / 改指向 / 扩边修），并说明为什么不是伪造证据。若 `prompt-v1.md` 本来就不存在，明确"不得补写内容冒充历史提示词"。
   - D：给出结论与下一轮复验动作（不触碰 `scripts/**`）。
3. **六问自检**（原文逐条回答）：
   1. 解决了什么问题？
   2. 解决率是多少？
   3. 实战与测试有没有进行（含本地校验脚本真实输出与退出码）？
   4. 引入了多少复杂度（文件数、行数、耦合面）？
   5. 复杂度如何解决，有没有可能有隐藏 bug（如元数据漂移、双语不一致、链接断裂、Session Evidence 校验失败）？
   6. 是否所有的新增逻辑都针对根因去处理且具体明确且有具体价值？
   规则：六问全无异常才推进收敛；任一暴露缺口/多余复杂度/隐藏 bug，先修复并单独做一轮复杂度降解与隐藏 bug 清理。
4. **执行序列**：给出我下一步要跑的命令清单（PowerShell 形态、逐条、含期望退出码），顺序必须是：改文件 → 本地校验 → 提交 → push → 等 CI → 复验。本地校验至少包含：
   - `python -X utf8 scripts/ci/check_approved_status_provenance.py --baseline-base 40afc35eb83761aa0f64dac893198bb064542a49`
   - `python -X utf8 scripts/check_bilingual_docs.py`
   - `python -X utf8 scripts/ci/check_line_endings.py`
   - `git diff --check`
   - 以及你判定能覆盖 B/C 的本地脚本（给出确切命令行与期望退出码）
5. **下一轮自包含提示词**：在回复末尾用代码块给出，供我原样投递到下一轮（需包含本轮结论摘要、已执行命令与退出码占位、下一步动作）。

## 5. 纪律

- 只写你**真实**执行或推理得出的结论；不得声称跑过任何未跑的命令，不得编造 run id / SHA / 会话 UUID。
- 不得把"未验证"写成"已通过"；不确定就标 `UNVERIFIED` 并说明需要什么证据才能定。
- 若你判定硬边界与门禁要求冲突（例如必须扩边才能全绿），直接给出冲突点、两个可选处置、以及你推荐哪一个及理由；不要因为边界而回避结论。
- 输出用简体中文；代码/命令/路径/日志保持原文。
