P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# M09 第三轮：为 8 个文档补 `document_metadata` 前置块（GOV-DOC-002 / DM-01 硬门禁）

## 现状（真实执行输出）

我在基线 `40afc35eb83761aa0f64dac893198bb064542a49` 的 worktree 上落盘了你前两轮的双语正文，然后跑：

```
python -X utf8 scripts/check_document_management.py --require-changed origin/main
FAIL: 8 error(s)
  DM-01 missing document_metadata block: <8 个文件全部>
```

原因不是正文有问题，而是这 8 个文件在基线里**从未迁移到 GOV-DOC-002 元数据体系**（`docs/en|zh-CN/{12-testing-and-acceptance,13-engineering-decisions}/**` 全目录无 `document_metadata`）。门禁是棘轮：**未改动可以欠账，一旦被本 PR 改动就必须在同一次变更里补齐元数据块**。

`GOV-DOC-001` 已通过（`bilingual baseline: 74 frozen, 0 new gaps` / `PASS (8 changed paths inspected)`），现在只卡 DM-01。

## 你的任务

为这 8 个文件各产出一个**准确的、能过门禁的** `--- document_metadata: ... ---` YAML 前置块，放在文件**第一行之前**（H1 之前），正文一个字符都不改。

你必须先用 GitHub MCP 按 SHA `40afc35eb83761aa0f64dac893198bb064542a49` 读这几份权威文件，不要凭记忆写：

1. `00-governance/architecture-document-metadata.schema.yaml`（schema v3，字段/枚举/必填，机器读取）
2. `00-governance/architecture-document-management-policy.md`（DM-01..DM-15，尤其 DM-10 审批绑定、DM-11 冲突态、DM-12 双语镜像、DM-15 steward）
3. `00-governance/templates/document-metadata-template.md`
4. `00-governance/document-scope-registry.yaml`（确认这 8 个路径是否 in-scope、是否有 `evidence_exemptions`）
5. 至少一组**已迁移**的 docs/ en+zh 镜像作形状参考（例如 `docs/en/01-system-architecture/component-map.md` 与其 zh 对应件），照它已通过门禁的真实写法写
6. 这 8 个文件的当前头部（下面已附前 14 行，供你判断既有 `Document ID / Version / Status` 与 `decision_status` 如何对齐）

## 硬性要求

- 8 个块必须**全部**满足：`domain`、`role`、`lifecycle.approval.decision_status`、`lifecycle.evidence_verification.verification_status`、`usage_status`、`modification_status`、`authority.canonical_status`、`authority.canonical_conflict_status`、`authority.normative_status` 必填；`docs/en|zh-CN/` 下必须声明 `bilingual_counterpart.source`（DM-12），且镜像组内 `domain`/`role`/`normative_status` 三值必须一致。
- `steward` 必须非空（DM-15）。用真实责任方名，不要编造不存在的角色。
- `canonical_status`：这 8 份都不是唯一权威源，默认 `Non-Canonical`；`canonical_scope`/`canonical_scope_id` 若可以为 `null` 就写 `null`，**不要**为了好看编造 scope id，因为 DM-07/DM-11 会做唯一性/冲突校验。
- `decision_status` 必须诚实：
  - 两份 guide（12 目录）正文自称 `TO_VALIDATE test design`，不得写成 `Approved`。
  - `technology-architecture-overview.md` 正文自称 `Technology guide; candidate options are not a technology freeze`，不得写成 `Approved`。
  - `req02-fts5-vs-like-decision.md` 正文自称 `ACCEPTED — BOUNDED INITIAL-RELEASE DECISION`，且写明决策权限来自 Issue #305 评论 7042461592 的授权书。你若判为 `Approved`，必须同时给出能让 DM-10 通过的全套字段（`approver`、`decision_date`、`approved_version.scheme`+`value`、`approval_scope.type`、`approval_applicability`、`evidence_reference`）；**如果你无法在不编造人类签署的前提下满足 DM-10，就按 `Draft` 写**，并在正文之外的说明里指出「正文的 bounded-decision 语义与元数据 Draft 的差异需要 owner 裁决」。
  - `req02-fts5-vs-like-benchmark.md` 正文自称 `CANDIDATE EVIDENCE — NOT A TECHNOLOGY DECISION`，按证据/参考处理，不得升为 Approved。
- 不得写 `superseded_by`（DM-08 派生）。
- `modification_status`：正文确实被我改过，按语义选 `Modified`/`Unchanged`，不要为了省事乱填。
- 不要新增/删除任何正文行，不要动 `Document ID`/`Version`（若你认为必须升版本，明确写出理由并给出新值）。

## 交付格式（严格）

`## 决策表`：8 行，列 `路径 | decision_status | domain | role | normative_status | canonical_status | steward`。

`## 前置块`：8 个 ```yaml 代码块，每个块首行写 `# FILE: <path>`（这是注释，便于我机械回贴），块内容就是**可直接粘到文件顶部**的 `--- document_metadata: ... ---`。

`## 自检`：逐条说明
1. 每个块的必填叶子是否齐全（对照 schema 的 `required: true`）；
2. DM-12：四对镜像的 `domain`/`role`/`normative_status` 是否一致，`bilingual_counterpart.source` 指向是否互相正确；
3. DM-10：哪些文件你按 Approved 处理、哪些按 Draft 处理，以及为什么这样不会让门禁报 `approval_applicability` 或 content-hash 不一致；
4. 你认为仍需要 owner 裁决的语义差异（如果有）。

## 硬约束

- 只产出元数据块，不要重发正文。
- 不要引用仓库里不存在的路径/issue/PR。
- 禁止省略号、禁止 `# ...` 占位。

---

## 附：8 个文件当前的头部（前 14 行）

### `docs/en/12-testing-and-acceptance/cross-module-conformance-guide.md`

```markdown
# Cross-Module Conformance & Fault-Injection Guide

- Document ID: DOC-TEST-001
- Version: 1.0
- Coordinator: A — Principal Integration
- Contributors: B/C/D/E/F/G/H/I, Storage/Consistency, Testing/QA, Engineering
- Source: A owner branch, Phase 3 Cross-Module Conformance and Fault-Injection Plan
- Chinese counterpart: [跨模块一致性与故障注入指南](../../zh-CN/12-testing-and-acceptance/cross-module-conformance-guide.md)
- Status: TO_VALIDATE test design; no test is claimed executed or passed

## 1. What counts as test evidence

Allowed result states:
- NOT_RUN — no execution evidence.
```

### `docs/zh-CN/12-testing-and-acceptance/cross-module-conformance-guide.md`

```markdown
# 跨模块一致性与故障注入指南

- 文档 ID：DOC-TEST-001
- 版本：1.0
- 协调方：A — Principal Integration
- 参与方：B/C/D/E/F/G/H/I、Storage/Consistency、Testing/QA、Engineering
- 源规范：A Owner 分支中的 Phase 3 Cross-Module Conformance and Fault-Injection Plan
- 对应英文：[Cross-Module Conformance & Fault-Injection Guide](../../en/12-testing-and-acceptance/cross-module-conformance-guide.md)
- 状态：TO_VALIDATE 测试设计；不声称任何测试已经执行或通过

## 1. 什么才算测试证据

允许的结果状态：
- NOT_RUN：没有执行证据。
```

### `docs/en/13-engineering-decisions/technology-architecture-overview.md`

```markdown
# AI Memory Brain — Technology Architecture Overview

- Document ID: DOC-TEC-001
- Version: 1.1
- Chinese counterpart: [技术架构总览](../../zh-CN/13-engineering-decisions/technology-architecture-overview.md)
- Basis: TAB-001 v0.1, TAR-AI-001 final system technology architecture review, and the bounded REQ-02 decision ADR-REQ02-LEXICAL-001
- Status: Technology guide; candidate options are not a technology freeze

## 1. What the technology architecture must answer

The logical architecture explains what the system contains and who owns each responsibility. The technology architecture additionally answers: which technologies implement those responsibilities, how components communicate, which state transitions share a transaction, how the system is deployed and recovered, and how it operates within local CPU, RAM, SSD, and 12–16 GB VRAM constraints.

Technology choices must serve correctness, recoverability, and maintainability—not technology fashion. A documented architecture contract is not evidence that its runtime implementation has passed integration or fault testing.

```

### `docs/zh-CN/13-engineering-decisions/technology-architecture-overview.md`

```markdown
# AI Memory Brain 技术架构总览

- 文档 ID：DOC-TEC-001
- 版本：1.1
- 对应英文：[Technology Architecture Overview](../../en/13-engineering-decisions/technology-architecture-overview.md)
- 依据：TAB-001 v0.1、TAR-AI-001 最终系统技术架构审查，以及 REQ-02 限定范围决议 ADR-REQ02-LEXICAL-001
- 状态：技术解释文档；候选方案不构成技术冻结

## 1. 技术架构要解决什么问题

逻辑架构说明系统由什么组成、谁负责什么；技术架构进一步回答：用什么技术承载职责、模块如何通信、哪些状态必须在同一事务中持久化、系统如何部署和恢复，以及如何在本地 CPU、RAM、SSD 和 12–16 GB VRAM 约束下运行。

技术选择必须服务于正确性、可恢复性和可维护性，而不是追逐技术名词。文档中定义的架构契约，不等于运行时实现已经通过集成测试或故障测试。

```

### `docs/en/13-engineering-decisions/req02-fts5-vs-like-decision.md`

```markdown
# ADR-REQ02-LEXICAL-001 — Select SQLite FTS5 for the Initial Local Lexical Channel

- Decision ID: ADR-REQ02-LEXICAL-001
- Requirement: REQ-02 / Issue #263
- Status: **ACCEPTED — BOUNDED INITIAL-RELEASE DECISION**
- Decision date: 2026-11-20
- Decision authority: USER-PRINCIPAL-DELEGATED, exercised under the delegation instrument recorded in Issue #305, comment 7042461592; this record does not claim a separate human signature.
- Supersedes: none
- Complements: TAB-001 v0.1 §4.3; DOC-TEC-001 v1.1 §4; benchmark REQ02-LEXICAL-BENCH-001.
- Scope: the first colocated lexical full-text retrieval channel in the local-first initial release only. This is not a system-wide search, vector retrieval, database, or production deployment freeze.

## 1. Context

TAB-001 §4.3 identifies SQLite FTS5 as the recommended first comparison for a colocated lexical channel and Tantivy as a candidate when indexing throughput, ranking control, tokenization, or corpus scale justify a separate Rust index. The merged executable evidence compares FTS5 with an unindexed SQL `LIKE` scan on the same deterministic synthetic corpus.
```

### `docs/zh-CN/13-engineering-decisions/req02-fts5-vs-like-decision.md`

```markdown
# ADR-REQ02-LEXICAL-001 — 首期本地词法检索通道选择 SQLite FTS5

- 决策 ID：ADR-REQ02-LEXICAL-001
- 需求：REQ-02 / Issue #263
- 状态：**已接受——限定范围的首期决策**
- 决策日期：2026-11-20
- 决策权限：依据 Issue #305 评论 7042461592 所记录的授权书，由 USER-PRINCIPAL-DELEGATED 在本会话行使；本文不声称存在另一位人类签署者。
- 取代：无
- 补充关系：TAB-001 v0.1 §4.3、DOC-TEC-001 v1.1 §4、基准证据 REQ02-LEXICAL-BENCH-001。
- 范围：仅限 local-first 首期的第一个本地共置全文词法检索通道。不构成全系统搜索、向量检索、数据库或生产部署冻结。

## 1. 背景

TAB-001 §4.3 将 SQLite FTS5 列为本地共置词法通道的首个比较对象，并将 Tantivy 列为在索引吞吐、排序控制、分词或语料规模提出需求时可考虑的候选。已合并的可执行证据，在同一确定性合成语料上比较 FTS5 与无索引 SQL `LIKE` 扫描。
```

### `docs/en/13-engineering-decisions/req02-fts5-vs-like-benchmark.md`

```markdown
# REQ-02 Evidence: SQLite FTS5 vs unindexed LIKE scan

- Evidence ID: REQ02-LEXICAL-BENCH-001
- Requirement: REQ-02 / Issue #263
- Status: **CANDIDATE EVIDENCE — NOT A TECHNOLOGY DECISION**
- Decision relationship: ADR-REQ02-LEXICAL-001 separately records an **ACCEPTED — BOUNDED INITIAL-RELEASE DECISION** for the first colocated local lexical channel; this benchmark itself remains candidate evidence.
- Baseline: `main@927eadcb1a8ee94cf533491823373b5ce5f4e204`
- Blueprint input: TAB-001 §4.3, Blob `7b6f2d139217dbe13ab3a3af31bfbff525f20e71`
- Executable: [`benchmarks/req02/fts5_vs_like.py`](../../../benchmarks/req02/fts5_vs_like.py)
- Captured result: [`benchmarks/req02/results-2026-11-20.json`](../../../benchmarks/req02/results-2026-11-20.json)

## Question

For the first local lexical-retrieval path, what is the measured query-path difference between SQLite FTS5 and a no-index exact-token scan using SQL `LIKE` over the same corpus?
```

### `docs/zh-CN/13-engineering-decisions/req02-fts5-vs-like-benchmark.md`

```markdown
# REQ-02 证据：SQLite FTS5 与无索引 LIKE 扫描对比

- 证据 ID：REQ02-LEXICAL-BENCH-001
- 需求：REQ-02 / Issue #263
- 状态：**候选证据——不是技术决议**
- 决策关系：ADR-REQ02-LEXICAL-001 另行记录了首个本地共置词法通道的**已接受——限定范围的首期决策**；本基准自身仍为候选证据。
- 基线：`main@927eadcb1a8ee94cf533491823373b5ce5f4e204`
- 蓝图输入：TAB-001 §4.3，Blob `7b6f2d139217dbe13ab3a3af31bfbff525f20e71`
- 可执行脚本：[ `benchmarks/req02/fts5_vs_like.py`](../../../benchmarks/req02/fts5_vs_like.py)
- 实测结果：[ `benchmarks/req02/results-2026-11-20.json`](../../../benchmarks/req02/results-2026-11-20.json)

## 问题

对于首个本地词法检索路径，在同一数据集上，SQLite FTS5 与不建索引、使用 SQL `LIKE` 精确 token 扫描之间，实际查询路径性能差异是多少？
```
