P0 铁律：先检查 ALL_TOOLS，直接调用已挂载的 GitHub MCP、远程 VM/Node MCP（RMC）与 SO MCP（session-ops MCP）读取仓库、PR、CI 日志与远程文件；严禁默认无工具或退化为人工搬运大段文本。

# 收敛指令：Owner 撞车裁决 + 第 1 轮独立审查 2×P1 修复

## 事实 A：Owner 跨 PR 撞车裁决（已机械执行，需你给合规声明与剩余动作）
- `docs/en/09-security-governance/principal-actor-and-authorization-contract.md` 与 `docs/zh-CN/.../principal-actor-and-authorization-contract.md` 归 M08（PR #2874）独占。
- 我已把这两个文件 `git checkout origin/main --` 还原；现在 PR 只剩 **7 个文件**：root principal / root forget / root scope / docs-en forget / docs-en scope / zh forget / zh scope。
- 需你裁定并给出：`check_bilingual_docs.py` 的 catch-up 声明语法实测为 `BILINGUAL-CATCH-UP: source=<path> counterpart=<path>`（正则 `^BILINGUAL-CATCH-UP:\s+source=(\S+)\s+counterpart=(\S+)\s*$`，且 `parse_catch_up_declarations` 只接受一对一 counterpart）。请用 MCP 读该脚本 `check_side_by_side_catch_up` / `valid_side_by_side_catch_up`（约 1102–1155 行）确认：root 源文件 ↔ `docs/zh-CN` 镜像是否属于可声明 catch-up 的配对；若可用，给出 PR body 中精确声明行（source/counterpart 各写哪条路径）；若不可用，给出替代合规路径（例如把 root principal 的 addendum 留待 M08 一并翻译，并在 body 说明）。

## 事实 B：第 1 轮冷启动独立审查结果（reviewer 会话 `6b1527e7-25f4-83ee-8872-e5ab35e67b93`，acct6）
针对 head `bd042b83be12d42c1f1e20c0c3a004d01a915860`：
- 结论：**0 P0 / 2 P1 / 6 P2**，维度 1/3/5/6 = FAIL。
- **F-01（P1）**：`09-security-governance/forget-retention-backup-and-erasure-policy.md:432-450`。addendum 只说「除非 D 证明旧 snapshot 仍为当前状态」，未定义 D 自身被回滚时凭什么独立证明当前性（#1125 的 acceptance 要求 independent trusted anti-rollback anchor + 旧快照恢复测试）。要求补：独立单调锚/物理存储责任方/恢复校验/fail-closed，并保留 D 唯一逻辑权威。
- **F-02（P1）**：`scripts/test_check_document_management.py:6345-6400` 的 `run_security_readme_canonical_status()` 要求五份 canonical 安全文档 `decision_status: Approved` 且 `approved_version` 非空；本 PR 把其中三份改成 `Draft` 导致 GOV-DOC-002 自检 426/427 失败。scripts 在禁改边界内。
- **F-03（P2）**：root `principal...md:266` 有 `OPEN INT-P1-04`，英文镜像 Section 8（258–264）缺该条（base 即存在，非本 PR 引入），root/en 不完全等价。
- 其余 P2 含：
  1) **六个 root/en 新增标题出现 mojibake `鈥?`**（应为 em dash `—`），例如 `## Phase 3.6 鈥?D Fence authority...`；我在落盘时用 ANSI 解码补丁导致，需修 6 处标题（root forget/scope + en forget/scope + root principal 若保留）。
  2) `git diff --check` 报 **6 处 new blank line at EOF**（补丁尾部多空行）。
  3) 维度 5 另指：`#1128` 的 Owner 已裁定 Option B（safe partial-Scope projection）而正文并列三种路径、未标明当前选定方向（issue comment 7221831426）。
  4) 维度 6：Session Evidence 仍红（Work Item ID 解析问题，已改为 bullet 形式待复跑）。

## 事实 C：Session Evidence 需要新工单
Owner 指定使用 **AID-2027-048**。允许写入 `14-ai-development/work-items/AID-2027-048/**`（V3 补丁明确授权）。需你产出该工单所需文件的**完整内容**（manifest.yaml + 会话证据文档 + executed prompt snapshot 等），并保证：
- 与 `14-ai-development/work-items/AID-2026-109/manifest.yaml` 同 schema（请用 MCP 读取该文件与其 evidence 文档作为模板）；
- `executed_prompt_snapshot_file` 指向的文件真实存在且字节/SHA 可核验（你给正文，我落盘并回报 sha256/bytes）；
- issue_refs 指向 #1872；
- 不触碰 claim 唯一性（AID-2027-048 为 Owner 指定编号）。

## 你要交付（按顺序，全部机器可执行）
1. `## 裁决`：catch-up 能否用、PR body 需追加的精确行；Draft 是否保留（F-02 在禁改 scripts 前提下如何合规表述/是否需要回退 Approved 并接受 provenance 失败），给明确取舍。
2. `## F-01 补丁`：root forget addendum 追加的精确英文段落（含 anti-rollback 独立锚、责任方、恢复校验、fail-closed 与可复现旧快照测试要求），并给 `docs/en` 同文补丁、`docs/zh-CN` 对应中文补丁。
3. `## F-03/维度5 补丁`：root principal 是否补 `OPEN INT-P1-04` 到英文镜像（该文件现归 M08，禁止改，请给「留待 #2874」的表述）；#1128 选定方向的精确句子（英文 + 中文）。
4. `## 机械修复清单`：6 处 em dash 标题的正确字符串（逐文件逐行）、6 处 EOF 空行删除方式。
5. `## AID-2027-048 文件`：每个文件的完整路径 + 完整内容（代码块）。
6. `## PR body 增量`：需替换/追加的段落（含 AID-2027-048、catch-up 声明、Draft 说明、review 证据占位）。

不要寒暄；不确定处标 `UNVERIFIED` 并说明需要我回传哪个文件:行区间。
