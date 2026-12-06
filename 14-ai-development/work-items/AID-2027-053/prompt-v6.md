P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 本轮交付范围：仅 `docs/en/08-bmcp-protocol/protocol-index.md`（英文版）

沿用已确认授权：可作新的规范设计，但必须标注规范适用范围，不得冒充 1.2.17 已批准事实。

已落盘、不要重复输出：`h-idempotency`、`owner-snapshot`、`adapter-capability`、`bmcp-guide`。

本轮只输出**一个文件块**：
- `<<<FILE: docs/en/08-bmcp-protocol/protocol-index.md>>>` … 完整正文 … `<<<END>>>`

内容要求（只针对英文版）：
1. 修正你在差距清单第 13 条指出的自引用路径不一致问题（中文文件实际名为 `protocol-index.md`，不是 `protocol-index.zh-CN.md`）——英文索引里凡指向中文索引的链接必须指向 `docs/zh-CN/08-bmcp-protocol/protocol-index.md`。
2. 保持 1.2.17 = DECIDED Phase 1 与 `canonical current version` = NOT DECLARED 两者**分开表述**，不得合并成一个版本声明。
3. 索引必须把已落盘的三份合同按新名称/新章节对齐：`h-idempotency-...md`、`owner-snapshot-...md`、`adapter-capability-...md` 的章节锚点与标题要与实际文件一致（不得指向不存在的锚点）。
4. 新增索引条目时只写文件路径与实际章节标题，不复制正文。
5. 保留原有的 ledger/表格结构与全部既有条目；不得删条目来"变干净"。

末尾不需要 MANIFEST 行（本轮只有英文单文件）。下一轮单独要中文版，本轮不要输出。
