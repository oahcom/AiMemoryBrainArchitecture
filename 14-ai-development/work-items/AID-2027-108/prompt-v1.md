你是一名纯业务架构规范开发工程师，请通过 `vm-43-ubuntu` 的 RMC 工具（执行写操作前务必运行 `gh auth switch --user oahcom`；若遇 RMC `session capacity reached`，先清理闲置已完成的旧会话再执行；严禁 `gh pr merge`、严禁贴 `ready-for-release` 标签、严禁修改分支保护）基于最新 `origin/release/2026-12-09` 完成业务主线 **Issue #3227**（Domain `10-storage-consistency`：跨存储域 `StorageError` 五类语义分类、重试预算与审计决策纯架构契约）的规范编写、本地全量校验与 PR 提交：

1. **先读 Issue 原文与零重叠确认**：
   - 完整读取 Issue `#3227` 正文与评论，确认尚未在 `release/2026-12-09` 或在飞 PR 交付；核验其顶格 `AI-assisted work: YES` 已存在。
2. **严格独占文件边界（严禁触碰任何既有文件）**：
   - 仅新增 3 份三语业务规范文件：
     - `10-storage-consistency/storage-error-taxonomy-and-retry-budget-contract.md`
     - `docs/en/10-storage-consistency/storage-error-taxonomy-and-retry-budget-contract.md`
     - `docs/zh-CN/10-storage-consistency/storage-error-taxonomy-and-retry-budget-contract.md`
   - 以及本 PR 专属 `14-ai-development/work-items/AID-2027-XXX/{manifest.yaml,prompt-v1.md,session-evidence.md}`（共 6 份新增文件）。
   - **严禁触碰** `14-ai-development/work-items/INDEX.md`、任何已有文档、任何脚本或 `crates/**`。
3. **质量与行数红线**：
   - 整个 PR 总净增严格控制在 **`<= +470` 行（绝不超过 `+500`）**（约 3 份规范各 ~110–120 行 + work-item 三件套 ~100 行）。
   - 完整闭环 Issue `#3227` 全部核心要求（`Transient / Integrity / Conflict / Security / Invariant` 五类互斥语义、在线前台 `max_attempts=3` / `1000ms` 预算与 `busy_timeout` 钳制数学模型、不可抑制审计决策契约及可证伪门禁）。
   - Root / `docs/en` / `docs/zh-CN` 的 RFC 2119 规范动词 1:1:1 精确对齐，`Source revision` / `源版本` 精确绑定根文档真实 Git blob SHA；规范头满足 `GOV-DOC-001` 与 `GOV-DOC-002`（增量校验 0 违规）。
4. **先开 PR 再认领 AID 的标准合规流程**：
   - 在独立临时分离 worktree 上创建分支（如 `feat/issue-3227-storage-error-taxonomy-retry-budget`），先推送业务文档并开 PR 到 `release/2026-12-09` 拿到精确 `<PR_NUM>`（PR 正文逐条列出完整路径，**严禁使用 `{a,b,c}` 花括号展开**）。
   - 再调用 `claim_work_item.py --issue 3227 --pull-request <PR_NUM>` 原子认领顺延空闲 `AID-2027-*`（遇并发 ref 冲突自动重试下一个顺延号）。
   - 补齐 `manifest.yaml`、`prompt-v1.md`、`session-evidence.md`：裸 UUID `6b161711-fc50-83ec-8ed3-7d4c2155b9cc`、`archival_reason: null`、`archival_reference: null`、精确 `prompt_sha256`、`prompt_file_blob_sha`、`base_commit_sha`。
5. **本地 7 项校验与远端 CI 等待**：
   - 本地跑通全部 7 项校验全部 `EXIT=0`；推送并等待远端 CI 完结（确认 `MERGEABLE`、`behind_by == 0`、总净增 `<= +500`、6/6 平台必需及全部非基线 CI `SUCCESS`、`GOV-DOC-002` 增量 `PASS`），清理临时 worktree。

请用纯中文简洁汇报 PR 编号/URL、AID、HEAD SHA、总增删行数、本地校验退出码与远端 CI 终态，不贴大段代码。
