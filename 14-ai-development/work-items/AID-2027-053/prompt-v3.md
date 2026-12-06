P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 本轮交付范围：仅 `owner-snapshot-namespace-and-fence-currentness-contract.md`（EN + ZH）

继续沿用上一轮已确认的授权：允许你作**新的规范设计**，但必须标注规范适用范围，不得冒充 1.2.17 已批准事实。

上一轮 H 幂等文件已落盘（en 38344 B / zh 21011 B，18/18 章节对等），本轮不要重复输出它。

输出格式（严格）：
- `<<<FILE: docs/en/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md>>>` … 完整正文 … `<<<END>>>`
- `<<<FILE: docs/zh-CN/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md>>>` … 完整正文 … `<<<END>>>`

内容要求（只针对本文件对）：
1. **原子捕获时点**：明确一次 Owner Snapshot 的捕获边界——participant enumeration、manifest assembly、digest 计算、签名、installed 水位推进，这几步哪些必须在同一原子窗口内、哪一步是线性化点；窗口外发生的变更如何判定（不得出现"半新半旧"快照可用）。
2. **snapshot namespace 绑定**：明确 H 幂等命名空间与 Owner Snapshot 命名空间是两个不同命名空间（D 的 ProducerWork Registration Ledger namespace 也不得混用），给出各自判定点与不得互用的硬约束。
3. **fence currentness 保持既有 fail-closed 语义**：`STALE` / `INVALID` / `UNKNOWN` 的判定不得放宽；补充"每次使用重新校验、禁止跨操作缓存 VALID"的显式条款（若原文已有，保留并强化，不要改成可选）。
4. **无权威状态时必须拒绝**：给出可判定的拒绝条件与错误语义，不得引入"降级放行"。
5. 保留原文所有已批准条款与锚点，只补必要段落；不得发明版本号。

末尾输出 `BILINGUAL-MANIFEST: COMPLETE`（仅当两文件逐节对等）。

下一轮我会要 `adapter-capability-and-applied-attestation.md`，本轮不要输出它。
