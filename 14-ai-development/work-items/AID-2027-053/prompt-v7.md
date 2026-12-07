P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 本轮交付范围：仅 `docs/zh-CN/08-bmcp-protocol/protocol-index.md`（中文版）

英文版已在分支上重写并落盘（61342 B，32 个标题，已修正 `protocol-index.zh-CN.md` 自引用错误）。本轮中文版必须与**新的英文版**逐节对等，不是与旧中文版对等。

先用 GitHub MCP 读取分支 `docs/pure-arch-m13-docs-08-bmcp` 上 `docs/en/08-bmcp-protocol/protocol-index.md` 的**最新内容**，再产出中文镜像。

输出格式：只输出一个文件块
- `<<<FILE: docs/zh-CN/08-bmcp-protocol/protocol-index.md>>>` … 完整正文 … `<<<END>>>`

要求：
1. 标题层级与顺序必须与英文版**逐一对应**（32 个标题，同层级同顺序）；锚点用中文标题的 GitHub 规则自然生成，不要伪造锚点。
2. 表格行数、ledger 条目、测量数字、版本声明（1.2.17 = DECIDED Phase 1；`canonical current version` = NOT DECLARED）必须与英文版一致，不得增删条目。
3. 指向中文文档的链接写 `docs/zh-CN/08-bmcp-protocol/protocol-index.md`；指向英文文档的链接保持 `docs/en/...`。
4. 术语按仓库既有中文习惯（保留 `Schema`、`ledger`、`fence`、`attestation` 等英文术语时与英文版同名）。
5. 纯 Markdown，不得含 badge/box 等扩展标记。

末尾输出 `BILINGUAL-MANIFEST: COMPLETE`。
