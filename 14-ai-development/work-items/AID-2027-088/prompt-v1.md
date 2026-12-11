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
   - 维度 1（主链路正确性与闭环）：深入审阅 `Canonical Write → Context Build → Forget → Old-Backup Restore` 完整链路，确认语义无自相矛盾、无悬空状态、无复活漏洞。
   - 维度 2（D1–D5 恢复围栏不变量与 Witness 契约）：逐条核对 D1–D5 恢复围栏不变量、5 阶段 RESTORE 状态机、Fenced Witness / Monotonic Epoch / Tombstone 持久性与崩溃恢复边界是否完备且 fail-closed。
   - 维度 3（基线契约一致性）：对照 `release/2026-12-09` 上既有存储一致性与五域权威规范（含 #3178 基线），确认前序 P0（五域权威冲突、状态机投影缺口、规范镜像失真）已彻底闭合且未引入新冲突。
   - 维度 4（三语镜像一致性与元数据规范）：核对根规范、`docs/en/` 与 `docs/zh-CN/` 三份正文在章节结构、不变量条款、术语映射、状态机定义、Revision 指针上完全一致无漏译/错译。
   - 维度 5（复杂度与范围克制）：确认未越界修改 `crates/**` 或无关文档，无过度设计，篇幅控制在 `< 1,000` 行/文件内。
   - 维度 6（运维与发布风险）：确认非阻塞项（如 `GOV-DOC-002` 或 `Session Evidence` 未发前状态）不影响纯架构规范正确性与 6/6 必选门禁。

## 严格只读约束与输出格式
- 严禁修改任何文件、严禁 git push、严禁在 GitHub 上发表评论/审批/合并。
- 按 P0 / P1 / P2 明确分级列出真实发现（如有，须附精确文件路径与行号及根因）；若确为 0 P0 / 0 P1，请在回复末尾以独立一行输出：
  `Verdict: APPROVE`
  （注意：当且仅当通过时，正文中不要出现任何否定性或条件性裁决词，以保证自动化解析器无歧义通过。）
- 若发现任何真实 P0 或 P1 缺陷，请清晰给出最小修复方案，并在末尾以独立一行输出 `Verdict: REQUEST_CHANGES`。