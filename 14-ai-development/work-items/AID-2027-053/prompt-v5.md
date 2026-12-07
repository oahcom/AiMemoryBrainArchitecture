P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 本轮交付范围：仅 `bmcp-guide.md`（EN + ZH）

沿用已确认授权：可作新的规范设计，但必须标注规范适用范围，不得冒充 1.2.17 已批准事实。

已落盘、不要重复输出：`h-idempotency-...md`、`owner-snapshot-...md`、`adapter-capability-...md`。

输出格式（严格）：
- `<<<FILE: docs/en/08-bmcp-protocol/bmcp-guide.md>>>` … 完整正文 … `<<<END>>>`
- `<<<FILE: docs/zh-CN/08-bmcp-protocol/bmcp-guide.md>>>` … 完整正文 … `<<<END>>>`

内容要求（只针对本文件对）：
1. 指南必须把三块规则表达成**读者可直接执行的判断**，而不是概述：
   - 幂等：命名空间怎么拼、缺维即拒绝、replay horizon 超窗后的行为。
   - Owner Snapshot：什么时候快照可用、什么时候必须拒绝（STALE/INVALID/UNKNOWN 的处置）。
   - 适配器能力：未声明能力一律拒绝；声明与 attestation 必须双向对应。
2. 每条规则给出"判定点 / 失败表现形式"，让实现方知道在哪一步拒绝、拒绝看起来是什么。
3. 保留原指南已有的章节结构与链接锚点；不得新增与已落盘三份合同冲突的表述——如有冲突，以三份合同为准，并在指南里显式指向它们。
4. 不得引入版本号声明，不得写"待定"。

末尾输出 `BILINGUAL-MANIFEST: COMPLETE`（仅当两文件逐节对等）。

下一轮我会要 `protocol-index.md`（先 EN，再 ZH 分两轮），本轮不要输出它。
