P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 任务：AIMB 纯架构 M11 赛道（docs/07-agent-integration 双语镜像收敛）

你是产出方，我（Windows OpenCode）只做本地编排、机械落盘与 PR 收敛。请直接使用你挂载的 GitHub MCP 读取仓库内容，不要凭记忆写作。

## 仓库与基线

- 仓库：`oahcom/AiMemoryBrainArchitecture`
- 冻结基线：`origin/main` = `40afc35eb83761aa0f64dac893198bb064542a49`
- 我的工作树已在本地检出该提交，分支名 `docs/pure-arch-m11-docs-07-agent-integration`。

## 你唯一的可写范围（越界即作废）

`docs/en/07-agent-integration/**` 与 `docs/zh-CN/07-agent-integration/**`。

**绝对禁止**触碰：`crates/**`、`benchmarks/**`、`Cargo.toml`、`Cargo.lock`、`00-governance/**`、`14-ai-development/**`、`scripts/**`、`.github/**`、`09-security-governance/**`、`docs/en|zh-CN/00-governance/**`、`docs/en|zh-CN/14-ai-development/**`、`docs/governance/**`，以及根级 `07-agent-integration/**`（那是另一条赛道的独占区）。

> 事后修订（2026-12-06）：原范围记录的是当时实际下发的约束，未包含为满足 Session Evidence 与 `check_work_item_claims` 门禁而追加的证据包范围。本 PR 的实际可写范围在上述文档目录之外，另增加 `14-ai-development/work-items/AID-2027-043/**`，以及 `14-ai-development/work-items/INDEX.md` 中登记本 work item 的一行。原「禁止 `14-ai-development/**`」应读作「除本 work item 自身证据包外的 `14-ai-development/**`」；INDEX 登记行是该证据包所必需的配套登记。

因此：**你无法新增 approval record**。任何 front matter 都不得声明 `decision_status: Approved`（那会触发 `APPROVED_WITHOUT_PROVENANCE` 且无人可补记录）。需要状态时只用 `Under-Review` 或 `Draft`，`approver: null`、`decision_date: null`。

## 我实测到的现状（基线 40afc35e 上的本地读数）

`docs/en` 与 `docs/zh-CN` 各 9 个同名文件：

| 文件 | en/zh 标题数差 | 是否有 document_metadata | decision_status |
|---|---|---|---|
| agent-integration-architecture-completion.md | 32 / 31（**差 1**） | 有 | Approved |
| agent-integration-guide.md | 14 / 14 | 有 | Approved |
| agent-integration-overview.md | 43 / 43 | 有 | Approved |
| applied-evidence-contract.md | 7 / 7 | 有 | Approved |
| inference-boundary-model.md | 17 / 17 | 有 | Approved |
| phase-3.6-c-submit-cross-authority-causal-order-contract.md | 14 / 14 | **无** | — |
| phase-3.6-final-request-evidence-contract.md | 16 / 16 | **无** | — |
| phase-3.8.19-c-exact-review-h-fullpath-38-test-current-head.md | 5 / 5 | **无** | — |
| telemetry-model.md | 26 / 26 | 有 | Approved |

补充读数：18 个文件里 `Source revision` / `源版本` 指针数量为 **0**；`agent-integration-architecture-completion.md` en 477 行 / zh 434 行；`phase-3.6-final-request-evidence-contract.md` en 185 行 / zh 183 行；其余成对文件行数一致。

## 你要产出的东西

聚焦四条主线：**推理边界（inference boundary）、Applied 证据契约（applied evidence contract）、因果序（causal order）、遥测模型（telemetry model）**。具体做三件事：

1. **双语语义对齐**：en 与 zh-CN 每一对必须表达同一组规范陈述，不多不少。标题骨架必须逐条对应（同一层级、同一序号、同一语义）。当前已知 `agent-integration-architecture-completion.md` 差 1 个标题，请找出是 en 多写还是 zh 漏译，并给出修正后的完整文件。
2. **三个无元数据文件（三对）补齐 front matter**：按仓库 `00-governance/architecture-document-metadata.schema.yaml` 的字段集补 `document_metadata`（domain / role / steward / lifecycle…），状态用 `Under-Review`，`approver: null`、`decision_date: null`，并保证不声称任何审批。字段必须严格落在 schema 枚举内，否则 DM 门禁会 fail-closed。
3. **规范一致性**：如果 en 正文里存在与 zh 镜像冲突的陈述（例如同一契约在两侧给出不同的状态值、不同的字段名、不同的时序约束），以**更强的约束**为准并两侧同步；不要为了对齐而弱化任何既有约束。

## 交付格式（必须可机械落盘）

对每个需要改动的文件：

```
### FILE: docs/en/07-agent-integration/<name>.md
```markdown
<完整文件内容，含 front matter>
```
```

只输出**需要改动**的文件；未改动的文件不要输出。最后附一节 `## 变更理由`，逐文件写：改了什么、为什么必须改、两侧如何保持等价。

禁止输出 diff 片段或省略号；必须是可直接覆盖写入的完整正文。
