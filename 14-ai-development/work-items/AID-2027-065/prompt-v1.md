P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account).

你是 oahcom/AiMemoryBrainArchitecture PR #2870（分支 docs/pure-arch-m21-reviews-breakthrough-md，当前 HEAD 8bc9df37f6af5fa8decb95f47627c9e6344f19da）的唯一独占修复 Worker。

【Owner 2026-12-06 Wave 23 正式批准的窄程序性豁免】：
Owner 已正式批准授予 PR #2870 与 #2878 同等口径的 Session Evidence 窄程序性豁免：仅允许新增一个 100% 不撞车的专属 `14-ai-development/work-items/AID-2027-0xx/{manifest.yaml,prompt-v1.md,session-evidence.md}` 及在 `14-ai-development/work-items/INDEX.md` 追加一行；严禁触碰任何其他 `14-ai-development/**`、`00-governance/**`、`scripts/**`、`.github/**` 或 Rust 文件。

请直接调用你的远程 VM/Node MCP（oachom-local）与 GitHub MCP：
1. 先全量扫描 `origin/main` 的 `14-ai-development/work-items/` 目录与仓库所有 open PR（标题、正文与变更文件），列出所有已占用的 `AID-2027-*` 编号，分配一个 100% 不撞车的新编号 `AID-2027-0xx`（例如高于最大已用编号 + 1）。
2. 参考已通过 Session Evidence 的同类纯架构 PR（例如 #2864 的 `AID-2027-038` 或 #2878 的 `AID-2027-043`）的 `manifest.yaml`、`prompt-v1.md`、`session-evidence.md`、`INDEX.md` 及 PR 正文格式。
3. 拉取最新 `origin/main`，在 PR #2870 分支 `docs/pure-arch-m21-reviews-breakthrough-md` 上干净对齐最新 `origin/main`（确保零冲突、`INDEX.md` 保留全部现有行），在**单次干净提交**中补齐：
   - `14-ai-development/work-items/AID-2027-0xx/manifest.yaml`（真实记录本 PR 文档变更统计、严格自洽的增删行数与有效作者会话 UUID）
   - `14-ai-development/work-items/AID-2027-0xx/prompt-v1.md`
   - `14-ai-development/work-items/AID-2027-0xx/session-evidence.md`（各处行统计与 `git diff --numstat` 严格一致）
   - `14-ai-development/work-items/INDEX.md`（仅追加 `AID-2027-0xx` 一行）
4. 严格核对 `git diff --name-only origin/main...HEAD`：仅包含原授权的 8 份文档 + 上述 4 份窄豁免文件，零越界文件；同步更新 GitHub PR #2870 正文（声明 `- Work Item ID: AID-2027-0xx` 与对应 Session Evidence 元数据，删除旧的 `AID-2026-9287` 引用与“14-ai-development 缺失”过时说明）。
5. 推送至 `docs/pure-arch-m21-reviews-breakthrough-md`，确认 PR #2870 为 `isDraft=False`、`MERGEABLE` 且触发 CI（含 6/6 必选检查与 Session Evidence）。
6. 完整执行六问自检与复杂度降解门禁（Six-Question Self-Check & Complexity-Reduction Gate）；严禁在触发 `background: true` 后离场。
7. 在文末逐行输出：
ALLOCATED_AID: <AID-2027-0xx>
NEW_HEAD_SHA: <40位新提交SHA>
MERGEABLE: <MERGEABLE或其他>
SIX_Q_COMPLEXITY_GATE: PASS
STATUS: DONE
