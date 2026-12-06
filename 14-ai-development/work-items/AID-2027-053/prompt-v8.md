P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 本轮任务：解决两个本地门禁发现 + 交付 PR 元数据 + 六问自检

## 事实（本地实跑，原文）

**A. `scripts/ci/check_approved_status_provenance.py` exit=1**，与本次改动相关的行：

```
CHANGED	APPROVED_WITHOUT_PROVENANCE	docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md	517a2f92...
CHANGED	APPROVED_WITHOUT_PROVENANCE	docs/en/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md	f8295ead...
CHANGED	APPROVED_WITHOUT_PROVENANCE	docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md	d98875cd...
CHANGED	APPROVED_WITHOUT_PROVENANCE	docs/zh-CN/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md	78a75da8...
```

（另有 `13-engineering-decisions/architecture-freeze-v3-contract*.md`、`01-system-architecture/governance/TYPE_OWNERSHIP*` 的 NEW/CHANGED 行，属于 main 既有漂移，不在本 PR 改动内。）

检查器规则（读源码得到，非推测）：
- 只对 `decision_status: Approved` 的文档做检查；正文 digest 与基线记录不一致即为 `CHANGED APPROVED_WITHOUT_PROVENANCE`。
- 证据记录在 records 目录的 `APR-YYYY-NNNN.yaml`，要求 `document_version` = 该文档 sha256、真实 approver、`recorded_by` 与 approver 不同、`external_anchor` 为 GitHub issue comment（issue + comment_id）。
- 基线 `scripts/ci/baselines/approved-without-provenance.txt` 是 **shrink-only**：新出现即 exit 1，不能靠加基线行解决。

**B. `scripts/check_bilingual_docs.py` exit=1**（BASE=40afc35e, HEAD=本分支）：
```
::error::docs/en/08-bmcp-protocol/protocol-index.md requires all counterparts changed in this PR: docs/en/08-bmcp-protocol/protocol-index.md, docs/zh-CN/08-bmcp-protocol/protocol-index.md
::error::Bilingual guide/spec files changed but PR body lacks the explicit COMPLETE manifest status or a fully documented approved exception.
```
中文索引已在本轮落盘但尚未提交，提交后第一条应消失。

## 需要你交付（本轮一次给全）

1. **四个受影响文档的 frontmatter 处置**：给出每个文件 YAML 头部里需要改的**精确字段与值**（`lifecycle.approval.decision_status`、`approved_version.value`、`modification_status` 等）。硬约束：
   - **不得**伪造 approver、不得新建 `APR-*` 记录、不得把新正文的 hash 写成"已批准版本"；
   - 允许把状态改成能如实表达"正文已改、未重新获批"的值，前提是仓库里已有该取值先例（请先用 GitHub MCP 检索同仓库既有用法再选值，并给出先例文件路径）；
   - 如果仓库里没有任何合法取值可用，就直接说"无合法解，需要 Owner 重新批准"，不要自创。
2. **PR 标题 + PR 正文**（英文）。正文必须包含：改动文件清单、三块主题的收敛结论、`BILINGUAL-MANIFEST: COMPLETE` 单独一行、以及"未触碰根目录 `08-bmcp-protocol/**`、未改 Rust/治理脚本/`.github/**`"的声明。
3. **六问自检**，逐条如实回答并附证据（文件路径/行号/实跑输出）：
   (1) 解决了什么问题；(2) 解决率多少；(3) 实战与测试是否进行（附实测输出）；(4) 引入了多少复杂度；(5) 复杂度如何降解、有没有隐藏 bug；(6) 新增逻辑是否都针对根因、具体明确、有具体价值。
   如果任何一问暴露异常或冗余复杂度，先给出降解方案，再给 PR 正文。
