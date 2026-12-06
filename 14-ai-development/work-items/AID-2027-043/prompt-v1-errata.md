---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
---

# AID-2027-043-PROMPT v1 — 事后修订记录（Prompt Errata）

- 记录类型：不可变执行提示的补充更正记录（Supplemental Errata）
- 适用对象：`AID-2027-043-PROMPT v1`
- 原始执行提示：`14-ai-development/work-items/AID-2027-043/prompt-v1.md`
- 发现日期：2026-12-06
- 关联 PR：#2878
- 记录状态：Draft，尚无审批
- 权限边界：本记录不授权合并、审批或验收。

## 1. Identity

- Work Item ID：AID-2027-043
- Repository：`oahcom/AiMemoryBrainArchitecture`
- Prompt ID：`AID-2027-043-PROMPT`
- Prompt Version：v1
- 原始快照路径：`14-ai-development/work-items/AID-2027-043/prompt-v1.md`
- 原始快照首次登记提交：`245128b67d6a0b5200134ca7329e03e018a1af68`
- 原始快照 Git blob：`c306a2cce35d06782d9efaa83b0f9a029a4022ba`
- 原始快照字节数：4391
- 原始快照 SHA-256：`091c45ca29efd724b058f1a02250bdda282b1a7526a2b05af01fb0eef5f3dabf`

本文件是 `AID-2027-043-PROMPT v1` 的**补充更正记录**，不是新版本提示，不是当时下发的内容，也不追溯性地改变已执行的提示。

## 2. Objective

保留首次登记的执行提示原始字节，同时记录执行提示在 PR 整理过程中发生的两项事后修订：

1. 实际可写范围与最初提示中声明的禁止范围之间的差异。
2. 基线中无元数据文件数量的实际测量结果与原始提示记录之间的差异。

本记录还单独记录一个不属于执行提示的后续文档元数据修正，避免将文档生命周期调整误认为执行指令变化。

本记录不改变原始任务目标、规范要求、执行结果或验收状态。

## 3. Baseline

- Repository：`oahcom/AiMemoryBrainArchitecture`
- PR：#2878
- Base branch：`main`
- Base SHA：`40afc35eb83761aa0f64dac893198bb064542a49`
- 撰写本记录时的 head：`ce68b5c296b690d493fac2efdd9a44a827b56376`
- 原始提示登记提交：`245128b67d6a0b5200134ca7329e03e018a1af68`

原始提示在首次登记时的内容应以该 Git 对象为唯一依据，不以 PR 后续修改版本代替：

- Blob SHA：`c306a2cce35d06782d9efaa83b0f9a029a4022ba`
- Blob size：4391 bytes
- SHA-256：`091c45ca29efd724b058f1a02250bdda282b1a7526a2b05af01fb0eef5f3dabf`

## 4. 修订条目

### 4.1 修订一：实际可写范围的补充

**发现时间**：2026-12-06。

**发现方式**：对 PR #2878 冻结 head 做独立审查，比较原始提示快照、PR 实际变更文件、`manifest.yaml`、`session-evidence.md` 与 `check_work_item_claims.py` 的登记约束。审查发现 PR 必须携带 Work Item 自身的证据包及对应 INDEX 登记，而原始提示只授权修改双语文档目录。

**原文措辞**：原始提示把 `14-ai-development/**` 整体列为唯一可写范围之外的绝对禁止区，唯一可写范围为 `docs/en/07-agent-integration/**` 与 `docs/zh-CN/07-agent-integration/**`。

**实际事实**：PR #2878 除双语文档外，还携带：

1. `14-ai-development/work-items/AID-2027-043/manifest.yaml`
2. `14-ai-development/work-items/AID-2027-043/prompt-v1.md`
3. `14-ai-development/work-items/AID-2027-043/session-evidence.md`
4. `14-ai-development/work-items/INDEX.md` 中对应的登记行

依据：PR #2878 的实际变更文件清单；`scripts/ci/check_work_item_claims.py`（Work Item INDEX 路径与登记链接格式）；`scripts/ci/check_repository_hygiene.py::check_index_membership`（目录与 INDEX 登记双向对应）；`14-ai-development/work-items/AID-2027-043/session-evidence.md`（Work Item 身份、执行角色与实际 AI 输入）。

**更正措辞**：

> 在原始双语文档目录之外，允许修改 `14-ai-development/work-items/AID-2027-043/**` 中属于本 work item 的证据文件，以及 `14-ai-development/work-items/INDEX.md` 中登记本 work item 的一行。其他 `14-ai-development/**` 路径仍然禁止修改。

原始禁止范围中的 `14-ai-development/**` 应按「除本 work item 自身证据包外的 `14-ai-development/**`」理解。

**影响范围**：本更正仅解释 AID-2027-043 自身证据包和 INDEX 登记行的必要性。不授权修改其他 Work Item、其他 Work Item 的 INDEX 行、`00-governance/**`、`scripts/**`、`.github/**`、`09-security-governance/**`，也不授权修改原始双语文档范围之外的架构文档。本条是对实际执行边界的事后记录，不表示原始提示曾经包含上述扩展。

### 4.2 修订二：无元数据文件数量的纠正

**发现时间**：2026-12-06。

**发现方式**：在冻结基线 `40afc35eb83761aa0f64dac893198bb064542a49` 上分别检查 `docs/en/07-agent-integration/` 与 `docs/zh-CN/07-agent-integration/` 中每个 Markdown 文件是否含 `document_metadata:`，逐文件读取 Git 内容判定。

**原文措辞**：原始提示第 2 项「四个无元数据文件补齐 front matter」。

**实际事实**：无元数据文件为：

- 英文目录：`phase-3.6-c-submit-cross-authority-causal-order-contract.md`、`phase-3.6-final-request-evidence-contract.md`、`phase-3.8.19-c-exact-review-h-fullpath-38-test-current-head.md`
- 中文目录：同名三个文件

合计 6 个文件，3 对。

**更正措辞**：「三对（六个文件）补齐 front matter。」

**影响范围**：只纠正数量描述。不改变三对文件的实际路径、双语配对要求、front matter 字段要求、`decision_status` 的允许取值、`approver: null`、`decision_date: null`，以及不得声称任何审批的要求。该修正不意味着第四对文件曾经存在，也不意味着需要增加第四对文件。

## 5. 不属于提示快照的后续修正

以下事项是文档生命周期元数据修正，不属于 `AID-2027-043-PROMPT v1` 的执行提示修订。

- 文件：`docs/zh-CN/07-agent-integration/agent-integration-architecture-completion.md`
- 字段：`document_metadata.lifecycle.modification_status`
- 原值：`Unchanged`
- 更正值：`Modified`
- 原因：该文件正文在 PR #2878 中发生实际修改，正文变化为新增 49 行、删除 10 行（`modification_status` 本身另贡献 1 行新增与 1 行删除）。
- 英文镜像：`docs/en/07-agent-integration/agent-integration-architecture-completion.md` 正文未修改，保持 `modification_status: Unchanged`。

这项修正只描述对应文档自身的生命周期状态，不改变原始提示内容，也不构成新的执行指令。

## 6. 与执行提示的关系

1. `prompt-v1.md` 保存首次登记的原始执行提示字节。
2. 本文件记录执行提示中两项事后发现的事实差异。
3. 本文件不替换 `prompt-v1.md`。
4. 本文件不创建 `AID-2027-043-PROMPT v2`。
5. 本文件不声称其内容曾经作为原始 kickoff 指令发送。
6. 本文件不追溯性地改变已经发生的执行过程。
7. 后续执行轮次仍以 `session-evidence.md` 中记录的实际输入为依据，不得将这些输入合并进原始快照。

原始提示、Session Evidence 与本 Errata 各自承担不同的证据职责：Prompt 记录当时执行的原始输入，Session Evidence 记录执行会话、后续输入、输出与测量结果，Errata 记录原始提示在事后发现的修订事实。三者不能相互替代。

## 7. 未改变的东西

- 原始任务目标仍是 M11 双语镜像语义收敛。
- 四条工作主线仍是 inference boundary、applied evidence contract、causal order、telemetry model。
- 原始冻结基线仍为 `40afc35eb83761aa0f64dac893198bb064542a49`。
- 不得伪造 Owner 审批，不得声明 `decision_status: Approved`；需要记录状态时只用 `Under-Review` 或 `Draft`，`approver` 与 `decision_date` 保持 null，不新增 approval record。
- 不改变既有 PR 实际修改的文档正文，不改变 Session Evidence 所记录的执行事实。
- 不宣称本记录已经通过独立审查、Owner 批准或最终验收。

本记录仅补足事后可追溯性，不产生新的规范权威。
