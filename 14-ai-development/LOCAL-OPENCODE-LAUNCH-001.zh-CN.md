```markdown
# 本地 OpenCode / Agent 启动与上车指南（每日 22:00 CST 发布列车）

- 指南编号：AI-PROMPT-LOCAL-LAUNCH-001
- 版本：2.0
- 状态：ACTIVE

**English counterpart / 英文对应文档：** [LOCAL-OPENCODE-LAUNCH-001.en.md](LOCAL-OPENCODE-LAUNCH-001.en.md)

## 1. 自动加载与入口认领

1. OpenCode 从仓库根目录 `opencode.json` 自动加载三份护栏；若相对路径未生效，按照 `OPENCODE-AGENT-GUARDRAILS-001` 的手动回退说明注入。
2. 原子认领目标 Issue，并以 Fail-Open 模式同步基线：
   ```bash
   python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>
   ```
3. 读取 `.aimba/baseline_digest.md`（若存在），核对最新 `origin/main` 基线和治理要求。
4. 创建干净分支：`git checkout -b feat/issue-<N>-<slug> origin/main`。

## 2. PR 与必选检查

1. 提交目标为 `main` 的 PR；禁止直接提交或合并至 `main`，禁止直接以 `release/*` 为目标。
2. 在最新 HEAD 上确认六项检查全绿：
   - `BMCP conformance suite (hard gate)`
   - `GOV-DOC-001 structural checks`
   - `Test reachability`
   - `rust-workspace-test`
   - `rt-gates`
   - `crate-layering`
3. 双语文档必须成对提交，PR body 标注 `BILINGUAL-MANIFEST: COMPLETE`。
4. 应用 `ready-for-release` 前，完成 worker 加两名独立冷启动 reviewer 的六维度审查，并取得连续两轮零缺陷 `APPROVE`。

## 3. 11 字段机器审查证据

三个会话 UUID 必须互不相同：`worker_session`、`reviewer_1`、`reviewer_2`。两个 reviewer 必须在 `so-mcp` 留下冷启动 `session.create` 记录。证据必须绑定当前精确 PR HEAD。

**必须将完整 `AIMBA_REVIEW_EVIDENCE` HTML 注释放入 PR Conversation comment。** `scripts/ci/release_train.py` 只扫描 `pr.comments`，PR body 不构成有效证据。

`AIMBA_REVIEW_EVIDENCE` 必须保持为单行紧凑 JSON，不得包含原始换行；回复中的换行须编码为 `\\n`，回复值内部的 `-->` 必须转义。解析器要求的五个字段是 `head_sha`、`worker_session`、`reviewer_1`、`reviewer_2` 和 `verdict`；生产环境来源与回退验证所需的六个字段是 `reviewer_1_prompt_sha256`、`reviewer_2_prompt_sha256`、`reviewer_1_reply_sha256`、`reviewer_2_reply_sha256`、`reviewer_1_reply` 和 `reviewer_2_reply`。具体 JSON 模板见 `OPENCODE-AGENT-GUARDRAILS-001`。摘要必须对应真实提示词和回复；HEAD 变化必须重新审查。

## 4. 每日 22:00 CST 发布列车

- `main` 在发布列车窗口外保持锁定，禁止直接合并。
- 发布列车验证 `ready-for-release` PR 的必选检查与评论证据；不合格 PR 不得放行。
- 发布列车负责批量集成、失败二分与淘汰，并按既定治理流程完成发布和基线刷新。不得将文档描述替代实际发布状态或机器验证结果。

## 5. ChatGPT-first 本地编排边界

本地 OpenCode 只负责编排、搬运和机械执行，不负责产出业务逻辑或规范性文档正文。允许的工作为：

1. 认领 Issue，读取仓库、GitHub、CI 和 worktree 状态；
2. 创建、切换、清理分支与 worktree；
3. 将完整任务材料提交给 ChatGPT，并收集 ChatGPT 会话的原始回复；
4. 对 ChatGPT 已生成并明确授权的补丁执行机械应用，不自行补写、改写或扩展补丁；
5. 运行本地测试、格式检查和治理检查，保存真实命令与输出；
6. 按已批准内容创建或更新 PR，并回报准确链接和状态。

所有规划、需求澄清、架构设计、技术判断、业务代码编写、规范性文档撰写和独立审查，必须通过 `D:\code\chatgpt-session-ops` 交由 ChatGPT 会话完成。OpenCode 不得以“修复小问题”“补全遗漏”或“让测试通过”为由自行编写代码或规范正文。

ChatGPT 会话通道不可用时，报告 `DEGRADED`，明确说明通道故障、已完成的只读工作和阻塞任务。不得静默切换到本地模型或 OpenCode 自主写作。

## 6. Windows 控制通道与执行环境

跨 Gemini 账号操控 Windows 桌面 OpenCode 时，统一从 RMC `oachom-local` 进入 Windows PowerShell：

```text
/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoLogo -NoProfile -NonInteractive -Command "<PowerShell command>"
```

PowerShell 只通过以下入口调用管理器：

```powershell
python D:\code\opencode-supervisor\oc_mgr.py <command>
```

允许控制的程序仅为 Windows 桌面 CLI：

```text
%APPDATA%\ai.opencode.desktop\cli\*\opencode-cli.exe
```

禁止使用 WSL 内的 OpenCode、`cmd /c`、`.bat` 或 `.cmd` 包装器。禁止对顶层 `parentID=None` 会话执行中断或 watch。管理命令限定为 `audit`、`inspect`、`steer`、`approve`、`owner list`、`owner set`、`cleanup`；`steer` 前必须对同一目标先完成 `audit` 和 `inspect`。`approve`、`owner set` 和 `cleanup` 等状态变更必须取得明确 Owner 授权。

所有临时输入和输出必须为 UTF-8，存放于：

```text
C:\Users\Administrator\AppData\Local\Temp\opencode\
```

支持 dry-run 的变更操作必须先 dry-run 并核对目标。只有明确需要运行 `.sh` 文件时，才显式设置：

```powershell
$env:BASH_BIN = 'C:\Program Files\Git\bin\bash.exe'
```

不得隐式调用 WSL bash 或不确定来源的 shell。若管理器、PowerShell 或桌面 CLI 不可用，停止并如实报告，不得绕过该通道。

## 7. 六段式派发模板

每项派发必须包含以下六段；中文和英文任务均使用相同字段：

1. **任务身份 / Work identity**：仓库、Issue、PR、分支、精确 base SHA、head SHA。
2. **目标与边界 / Objective and boundaries**：目标、允许操作、禁止事项、非目标。
3. **ChatGPT 权威裁决 / ChatGPT authority**：真实 conversation 引用、裁决结论、提示词版本及已知 commit/SHA。
4. **执行对象 / Execution target**：Windows 账号、RMC 节点、目标会话、worktree、文件路径。
5. **命令与环境 / Commands and environment**：完整 PowerShell 命令、工作目录、UTF-8 临时文件、dry-run 和预期输出。
6. **验收与停止条件 / Acceptance and stop conditions**：验收 oracle、证据、Owner 授权、失败条件和停止报告格式。

任何必填事实缺失时，只允许执行不产生副作用的读取与核验；不得自行猜测并继续写入。
```
