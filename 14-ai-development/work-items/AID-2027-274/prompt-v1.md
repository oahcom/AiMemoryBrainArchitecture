在 vm-43-ubuntu 上接替修复 oahcom/AiMemoryBrainArchitecture 的 PR #3363（对应 Issue #3125，工单 AID-2027-274）：

1. 拉取 PR #3363 分支（`docs/purearch-3125`）并基于最新 `origin/release/2026-12-10` 同步，工作区严格使用 `/home/ubuntu/.worktrees/wt-pr3363-*`，严禁执行 `gh pr merge`，严禁触碰 `main`、`crates/**` 或 `14-ai-development/work-items/INDEX.md`。
2. 修复此前审查发现的全部 P1 问题：
   - 剥离并还原越界/被排除文件 `context-implementation-coverage*`（确保 PR diff 中仅保留 `context-version-contract-convergence*` 4 份外部文档）：
     - 06-memory-context/context-version-contract-convergence.md
     - 06-memory-context/context-version-contract-convergence.zh-CN.md
     - docs/en/06-memory-context/context-version-contract-convergence.md
     - docs/zh-CN/06-memory-context/context-version-contract-convergence.md
   - 为上述 4 份文档补齐规范 YAML frontmatter（恢复 Draft / Unverified / Modified / Non-Canonical 状态，消除 DM-10 与无 provenance Approved 报错），并按 GOV-DOC-001 / DM-02 / DM-14 规则在 `lifecycle.supersession.supersedes` 与正文 §6 中正确折叠/声明 14 个 `06-memory-context/phase-3.*.md` 历史归档文件（不直接修改冻结文件本身）。
   - 修复 `implementing_ai_session`（不得为 `NOT_AVAILABLE`），确保 `AID-2027-274` 三件套（`manifest.yaml` 含 `review:`、`prompt-v1.md`、`session-evidence.md` 含 `## AI-visible output`、`## Session role / use case`、`## Actual AI input`）与 PR 实际变更的 7 个文件 1-to-1 精确一致。
3. 核查 PR #3363 最终变更文件与所有其他 OPEN PR 0 重叠，并在本地跑通全部适用校验脚本（`check_work_item_documentation_links.py`、`test_check_document_management.py`、`GOV-DOC-001`、Session Evidence 校验）。
4. 推送更新后的分支并更新 PR 正文（显式逐行路径，严禁花括号展开），记录最新 `headRefOid`。
