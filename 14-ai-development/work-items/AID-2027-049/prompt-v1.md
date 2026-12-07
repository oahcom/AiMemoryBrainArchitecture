【P0 铁律：ChatGPT 实挂载 MCP 工具自发现（首段强制，发给 ChatGPT 时必须原样保留在第一段）】
请 ChatGPT 在开始任何分析、修改或审查前，首先检查 ALL_TOOLS，直接调用已挂载的 GitHub MCP、远程 VM/Node MCP（如 oachom-local / vm-43-ubuntu）和 session orchestration MCP（so-mcp）拉取 oahcom/AiMemoryBrainArchitecture PR #2849 的真实 diff、CI 日志与仓库文件。严禁假设 ChatGPT 无工具，严禁 OpenCode 退化为手动大段贴文或自接管写规范正文；一切架构规范修改、根因修复与独立审查必须由 ChatGPT 完成。

【P0 强制门禁：六问自检与复杂度降解门禁】
在推进修改或进入最终审查前，ChatGPT 必须显式回答并核验以下 6 个问题：
1. 解决了什么问题？
2. 解决率是多少？
3. 实战与测试有没有进行（含本地校验脚本真实输出与退出码）？
4. 引入了多少复杂度（文件数、行数、耦合面）？
5. 复杂度如何解决，有没有可能有隐藏 bug（如元数据漂移、双语不一致、链接断裂、Session Evidence 校验失败）？
6. 是否所有的新增逻辑都针对根因去处理且具体明确且有具体价值？
门禁规则：六问全无异常则直接推进收敛；只要任一问题暴露缺口、多余复杂度或隐藏 bug，必须先彻底修复并单独执行一轮复杂度降解与隐藏 bug 清理，再进入最终冷启动审查。

【Windows PowerShell 硬锁（F-01）】
严禁使用 WSL、cmd /c 或 .bat；仅使用 Windows PowerShell 与 python -X utf8。凡含 `$`、`$_`、管道或嵌套引号的命令，必须先写入 `C:\Users\Administrator\AppData\Local\Temp\opencode\` 下的 `.ps1` 或 `.py` 文件，再通过 `powershell -File` 或 `python -X utf8` 执行。

【硬锁独立 Worktree、基线与路径边界（F-02）】
- 任务定位：正式接管纯架构 PR #2849（Issue #1866，02-domain-model：Fact/Claim、provenance 与 Principal-Scope ownership 契约收敛）。
- 硬锁工作目录：所有 git / 校验 / 提交操作必须在独立 worktree `D:\code\wt-adopt-2849`（分支 `docs/arch-02-domain-convergence-1866`，当前 head `034a50f9836d063952530d7937d7bf32315e5470`）内执行，严禁切回主仓库或其他 worktree。
- 已核验 `origin/main` 基线：`40afc35eb83761aa0f64dac893198bb064542a49`。
- 唯一允许修改路径：
  1. 本 PR 纯架构规范及其双语镜像：`02-domain-model/**`、`docs/en/02-domain-model/**`、`docs/zh-CN/02-domain-model/**`；
  2. **本 PR 专属 Session Evidence 路径特例**：明确允许且仅允许创建/更新本 PR 专属的 `14-ai-development/work-items/AID-<本PR唯一ID>/`（通过 `scripts/ci/claim_issue.py` 认领全新不冲突的 AID，核验不与现有 PR/分支撞号，归档提示词与会话证据清单以通过 `Session Evidence`、`Work item ID claim`、`Work-item claim uniqueness`、`Repository hygiene (hard gate)` 门禁）。
- 严格禁止路径：严禁修改 `scripts/**`、`.github/**`、`crates/**`、`benchmarks/**`、任何测试脚本、任何治理规则文件及其他 PR/WorkItem 文件。
- 已知主干噪音与本地预检：推送前必须在 `D:\code\wt-adopt-2849` 本地运行 `scripts/ci/check_approved_status_provenance.py`（GOV-DOC-002 / DM-01）、`scripts/check_bilingual_docs.py`（保证 `BILINGUAL-MANIFEST: COMPLETE` 或合法 `BILINGUAL-CATCH-UP:`）、仓库 hygiene 与 Session Evidence 本地校验脚本。当前 PR #2849 失败项为 `GOV-DOC-002 metadata checks`、`Repository hygiene (hard gate)`、`Session Evidence`（`Test reachability (canary)` 若与 `origin/main` 同源噪音则只记录核验，绝不触碰任何测试脚本）。

【V3 防停机同步自治收敛（严禁中途停机）】
- **绝对禁止**使用 `"background": true` 启动 `chatgpt_send.py` 或任何驱动脚本后直接结束回合！OpenCode 是回合制执行器，background+结束回合会导致会话永久 IDLE。必须同步等待（或在同回合内有界轮询等待）`chatgpt_send.py` 退出，立即收割回复并推进下一步。
- **绝对禁止**在 push 后或第一轮审查后停机。仅当以下全部条件同时满足时才允许结束任务：
  1. 六问自检全过且完成复杂度降解与隐藏 bug 清理；
  2. PR #2849 状态 `MERGEABLE`；
  3. 冻结 40 位 `head_sha` 上所有必需 CI 门禁 + `GOV-DOC-002` + `Repository hygiene (hard gate)` + `Session Evidence` 全绿；
  4. 在该精确冻结 40 位 `head_sha` 上，连续两轮通过「三方六维独立冷启动 ChatGPT 审查」（每轮使用全新冷启动会话与互异的 worker、reviewer_1、reviewer_2 UUID，0 P0 / 0 P1，全员 `APPROVE`）；若中途有任何修改 push，必须清零连胜计数并重跑两轮；
  5. 在 PR #2849 Conversation 评论区发布单行完整 11 字段 `AIMBA_REVIEW_EVIDENCE` 证据评论，并挂载 `ready-for-release` 标签（严禁直接 merge 到 `main`）。

【证据诚实】
只汇报真实观测到的命令输出、退出码、40 位 SHA、检查状态与评审会话 UUID。现在立刻在 `D:\code\wt-adopt-2849` 核查 PR #2849 的当前失败日志并驱动 ChatGPT 启动收敛！
