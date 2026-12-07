P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 授权确认 + 本轮交付范围

1. **确认授权**：允许你把三项要求作为**新的规范设计依据**进行明确设计（命名空间拼装与逐段转义、replay horizon、Owner Snapshot 原子捕获时点、Adapter capability 封闭字段集合），**但必须标注规范适用范围**，不得冒充既有 1.2.17 已批准事实。写得越精确越好，宁可显式标注"本文件定义的规范性约束，不属于 1.2.17 已批准基线"，也不要暗示已获批。

2. **本轮只交付一个文件对**：`h-idempotency-namespace-and-replay-boundary-contract.md` 的**英文版与中文版两个完整文件**。

输出格式（严格遵守，不要输出其他文件）：
- `<<<FILE: docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md>>>`
- 完整文件正文（纯 Markdown，不得含 `badge`、`box`、`row` 等任何 UI 扩展标记，不得含代码围栏以外的解释）
- `<<<END>>>`
- `<<<FILE: docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md>>>`
- 完整文件正文
- `<<<END>>>`

3. 内容要求（只针对本文件对）：
- 命名空间必须是可逐段复现的拼装规则：每一维取什么、如何规范化（大小写/空白/Unicode 归一）、如何转义或长度界定以避免拼接歧义、哪些维缺失即拒绝（fail-closed）。
- 明确 principal/tool 在命名空间中的角色，并说明这与现有"principal 仅作授权绑定"的差异以及为何必须改（写清语义冲突的处置，不要静默替换）。
- replay horizon 必须给出可判定的边界：窗口起点、窗口键、超窗后的语义（拒绝还是新事件）、以及安全期限未定义时的 fail-closed 行为。
- 跨 tenant/scope、跨 authority 的隔离必须写成"不可互通"的硬约束，并给出判定点。
- 同一完整 tuple + 不同 digest = Conflict 的规则保留并写清判定位置。
- 保持原文已有的所有已批准条款与锚点，不删除既有规范，只补/改必要段落。

4. 末尾输出一行 `BILINGUAL-MANIFEST: COMPLETE`（仅当这两个文件逐节对等）。

下一轮我会单独要 `owner-snapshot-namespace-and-fence-currentness-contract.md`，本轮不要输出它。
