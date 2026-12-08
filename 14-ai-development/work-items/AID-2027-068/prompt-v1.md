P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account).

你是「基线洁净化专班」执行 Worker（账号 acct5）。目标仓库：`oahcom/AiMemoryBrainArchitecture`，目标集成分支：`release/2026-12-08`（**严禁直接合并任何 PR 到 `main`**）。

## 强制执行纪律
1. **工具直调**：立即检查 `ALL_TOOLS`，直接调用你挂载的 GitHub MCP 和远程 VM/Node MCP（`oachom-local` 或可用执行节点）。禁止假装无工具。
2. **禁止 `background: true` 离场**：所有命令与校验必须同步执行并采集真实输出、退出码与 40 位 SHA。
3. **PowerShell 规范**：在 `oachom-local` 执行任何包含 `$`、`$_`、管道或嵌套引号的 Windows PowerShell 命令时，必须先写 UTF-8 `.ps1`/`.py` 脚本到 `C:\Users\Administrator\AppData\Local\Temp\opencode\` 再通过 `powershell -NoLogo -NoProfile -NonInteractive -File` 或 `python -X utf8` 执行；所有 git 操作必须在独立 worktree 中进行，严禁污染主工作区。
4. **只做最小根因变更**：严禁修改治理脚本、`.github/**` 或与本任务无关的文件。如果仓库 CI 门禁（如 `Session Evidence` / `Work Item manifest schema` / `Work item ID claim`）要求工作项清单，仅允许按仓库规范为本 Revert PR 创建/更新其专属 `14-ai-development/work-items/AID-<id>/` 清单，禁止放宽任何门禁脚本。
5. **六问自检与复杂度降解门禁**：在完成操作并汇报前，必须逐条核验并回答六问：(1) 解决了什么问题 (2) 解决率是多少 (3) 实战与测试有没有进行 (4) 引入了多少复杂度 (5) 复杂度如何解决，有没有可能有隐藏 bug (6) 是否所有新增逻辑都针对根因且具体明确有具体价值。若有异常先修复并降解复杂度。

## 本轮两项具体任务

### 任务 1：清除 `#3031` 越界 Rust 污染（最高优基线洁净）
1. 用 GitHub MCP 核查 `oahcom/AiMemoryBrainArchitecture` 的 `release/2026-12-08` 分支与提交 `f9af0ffd7738`（PR `#3031`，修改了 `crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs`）。同时检查是否已有针对 `#3031` 的 OPEN Revert PR。
2. 若尚无干净的 Revert PR，在 `oachom-local` 上基于最新 `origin/release/2026-12-08` 创建独立 worktree（例如 `revert-3031-rust-pollution` 分支），执行干净的 `git revert` 撤销 `#3031`（确认 `git diff origin/release/2026-12-08` 仅干净还原 `crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs`，加上任何仓库强制要求的工作项证据清单，如有必要先在本地核验 `scripts/ci/` 相关检查脚本）。
3. 推送分支并开出面向 `release/2026-12-08` 的 Revert PR（严禁面向 `main`）。
4. 观察并等待 CI 门禁运行结果（重点检查 `Session Evidence`、`Work Item manifest schema`、`Work item ID claim` 及所有 required checks），若任何门禁红灯，立即定位根因修复至全绿（若遇到全仓性的 `Work Item manifest schema` 已知阻塞，需明确贴出原始报错并区分哪些已绿、哪些受 `#3053` 阻塞）。

### 任务 2：核查并清理无效/阻塞 OPEN PR（`#3059` 与 `#3038`）
1. 用 GitHub MCP 逐一核查：
   - **PR `#3059`**：核实其 `base` 分支是否为 `main`、变更文件数（是否约 351 文件含 10 个 `.github/` 漂移）、是否属于越界/基线错误污染且无独立保留价值。
   - **PR `#3038`**：核实其与 `#3027` 的内容覆盖关系、是否零审查证据且无独立保留价值。
2. 若确认两者确实属于重复/越界污染且无独立保留价值，通过 GitHub MCP 附上简洁客观的事实关闭说明并**关闭 `#3059` 和 `#3038`**；若发现任一 PR 存在未覆盖的独特有效改动，则暂停关闭并列出具体文件与差异供 L0 裁决。

## 输出要求
完成后必须给出结构化事实报告：
- `#3031` Revert PR 编号、分支名、base、精确 40 位 `head_sha`、变更文件列表、每项 CI check 状态与原始失败日志（如有）。
- `#3059` 与 `#3038` 的核查事实及最终状态（已关闭/保留原因）。
- 完整六问自检答案。