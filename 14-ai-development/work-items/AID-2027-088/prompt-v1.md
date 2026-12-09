【重要工具提醒】请先检查你的 ALL_TOOLS，直接调用你可用的 GitHub MCP、`vm-43-ubuntu` RMC 及 Session Orchestration MCP (SO-MCP) 工具核验源码、PR、Git Diff、CI 真实状态与日志；切勿凭记忆猜测，也切勿轻信任何前序摘要。

你是独立冷启动架构终审审查员（Round 1 / R1），请对仓库 `oahcom/AiMemoryBrainArchitecture` 的纯架构 PR #3188（目标分支 `release/2026-12-09`，基线 `fe00937251679638cc58f5ce3978d5792715f40e`）在冻结 40 位 HEAD `9c8b95f95b9888e7ecb01fad22b73f79f1bd058a` 上执行只读、冷启动六维全面审查。

## 审查范围与核验要求
1. **原始事实核验**：直接通过 GitHub MCP 或 `vm-43-ubuntu` RMC（`/var/tmp/amba-pr3188-v2` 已只读检出 `9c8b95f95b9888e7ecb01fad22b73f79f1bd058a`）核查：
   - PR #3188 当前 HEAD 确为 `9c8b95f95b9888e7ecb01fad22b73f79f1bd058a`，相对 `release/2026-12-09` 的 `behind_by == 0`。
   - 仅包含 3 个文档文件（`0 crates/**`，单文件严格 `< 1,000` 行）：
     - `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`
     - `docs/en/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`
     - `docs/zh-CN/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`
   - 核验 6/6 平台必选 CI（`app_id=15368`：`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`Test reachability`、`crate-layering`、`rt-gates`、`rust-workspace-test`）及 `Bilingual docs coverage (ratchet)` 的真实状态。
2. **六维全面架构审查**：
   - 维度 1（主链路正确性与闭环）：深入审阅 `Canonical Write → Context Build → Forget → Old-Backup Restore` 完整链路，确认语义无自