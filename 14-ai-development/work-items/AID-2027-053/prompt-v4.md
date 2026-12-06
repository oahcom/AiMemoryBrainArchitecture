P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 本轮交付范围：仅 `adapter-capability-and-applied-attestation.md`（EN + ZH）

沿用已确认的授权：可作新的规范设计，但必须显式标注规范适用范围，不得冒充 1.2.17 已批准事实。

已落盘、不要重复输出的文件：`h-idempotency-...md`、`owner-snapshot-...md`。

输出格式（严格）：
- `<<<FILE: docs/en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md>>>` … 完整正文 … `<<<END>>>`
- `<<<FILE: docs/zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md>>>` … 完整正文 … `<<<END>>>`

内容要求（只针对本文件对）：
1. **封闭的能力声明字段集**：给出字段级封闭集合（哪些字段必需、哪些可选、哪些禁止出现），并明确 `additionalProperties` 语义上是禁止的；列出每个字段的取值域与规范化要求。
2. **deny-by-default**：未声明的能力一律拒绝，写成可判定的硬规则（判定点在哪一步、拒绝的错误语义是什么、不得"空声明=全能力"、不得读配置默认放行）。
3. **Applied attestation 绑定**：delivery / context / adapter / epoch / digest / authority 的绑定点与不可替换性；说明 attestation 与 capability 声明的对应关系（声明了但未 attest、attest 了但未声明，两种都必须拒绝）。
4. **证明层级边界**：保留既有 Tier 1/2/3 定义；补充"哪一层能证明什么、不能证明什么"的显式边界，避免把候选证据读成实现证据。
5. 保留原文所有已批准条款与锚点，只补必要段落；不得发明版本号或引用不存在的 schema 字段。

末尾输出 `BILINGUAL-MANIFEST: COMPLETE`（仅当两文件逐节对等）。

下一轮我会要 `bmcp-guide.md` 与 `protocol-index.md` 的定向补丁，本轮不要输出它们。
