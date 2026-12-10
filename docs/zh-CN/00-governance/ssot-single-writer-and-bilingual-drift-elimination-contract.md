---
document_metadata:
  domain: governance
  role: bilingual-mirror
  steward: NOT_ASSIGNED
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-216/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "中文镜像精确锚定正本 Git blob SHA 862952e48a1b43e9948cfe572a9a911a680e4844，对应 Issue #3113 (AID-2027-216)。"
    usage_status: Active
    modification_status: New
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Derived-Mirror
    canonical_scope: "00-governance/ssot-single-writer-and-bilingual-drift-elimination-contract.md 的中文语义对等镜像。"
    canonical_scope_id: "docs/zh-CN/00-governance/ssot-single-writer-and-bilingual-drift-elimination-contract"
    canonical_scope_keywords:
      - "ssot"
      - "single-writer"
      - "bilingual-drift"
      - "issue-3113"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Mirror
  bilingual_counterpart:
    canonical_source: "00-governance/ssot-single-writer-and-bilingual-drift-elimination-contract.md"
    en_mirror: "docs/en/00-governance/ssot-single-writer-and-bilingual-drift-elimination-contract.md"
---

# SSOT 单写者与双语漂移消除契约

- 文档编号：GOV-SSOT-001
- 状态：Under-Review / 中文语义对等镜像
- 源规范：[规范性原文](../../../00-governance/ssot-single-writer-and-bilingual-drift-elimination-contract.md)
- 源版本: 862952e48a1b43e9948cfe572a9a911a680e4844
- 英文镜像：[SSOT Single-Writer and Bilingual Drift Elimination Contract](../../en/00-governance/ssot-single-writer-and-bilingual-drift-elimination-contract.md)
- 关联 Issue：#3113
- 不变量边界：严格保持既有 24 条系统不变量（I-01 至 I-24），严禁在 I-01..I-24 之外新增顶层不变量。

## 1. 范围与问题陈述

1. 在 `01-system-architecture/` 至 `10-storage-consistency/` 层级中，仓库当前维护了 157 篇根目录 Markdown 规范、100 篇 `docs/en/` Markdown 文件以及 100 篇 `docs/zh-CN/` Markdown 文件（共 357 篇分散文件），并混用三种互相冲突的组织模式：
   - 模式 A：三副本冗余（`<layer>/<spec>.md`、`docs/en/<layer>/<spec>.md` 与 `docs/zh-CN/<layer>/<spec>.md`）。
   - 模式 B：根规范加同目录 `.zh-CN.md` / `.en.md` 兄弟文件（见于 `04-memory-compiler/` 与 `08-bmcp-protocol/`）。
   - 模式 C：无根源的孤立 `docs/{en,zh-CN}/` 规范及拆分阅读副本（如 `03-memory-brain/` 中的 `part1..4` 与无根源的 `12-testing-and-acceptance/`）。
2. 在 2 至 3 棵目录树中修改单一规范条款会成倍放大跨 PR 文件撞车面，并导致 `GOV-DOC-002` 审批哈希与规范正文长期失步。
3. 本契约覆盖的所有规范性文档必须 (MUST) 收敛为单一权威真源树加单一受控对等副本，消除各自独立手工维护的三副本冗余。

## 2. 单一真源（SSOT）架构

1. 对于每一份规范性文档单元，根目录规范路径 `<layer>/<slug>.md` 必须 (MUST) 作为唯一的规范性真源。
2. `docs/en/<layer>/<slug>.md` 严禁 (MUST NOT) 作为独立编辑的第二份英文规范真源维护；在过渡期内保留时，必须 (MUST) 严格作为只读派生发布视图，或通过 `Source revision` 精确锁定根目录规范正本的 40 位十六进制 Git blob SHA。
3. `docs/zh-CN/<layer>/<slug>.md` 必须 (MUST) 作为唯一受控的中文语义对等副本（或派生发布视图），并通过 `源版本` 精确锁定根目录规范正本的 40 位十六进制 Git blob SHA。
4. 新编写的规范严禁 (MUST NOT) 引入同目录 `.zh-CN.md` / `.en.md` 兄弟文件，且存量兄弟文件必须 (MUST) 在既定清理波次中收敛回统一的“单一根真源加受控对等副本”模型。

## 3. 结构性不对称消除

1. `03-memory-brain/` 拆分阅读副本（`part1..4`）必须 (MUST) 严格视为非规范性派生阅读视图，严禁 (MUST NOT) 承载独立规范修改或与根文件双写。
2. `04-memory-compiler/` 与 `08-bmcp-protocol/` 中混用的兄弟文件与 `docs/` 目录树布局必须 (MUST) 收敛为每份规范单元唯一真源路径，确保任意条款不存在两份可编辑英文文件。
3. 无根源的 `docs/{en,zh-CN}/` 目录（例如 `12-testing-and-acceptance/`）必须 (MUST) 提升确立唯一根目录权威规范，或声明显式的 `ROOTLESS-EXEMPT` 注册项而不创建并行可编辑副本。
4. 任何新增或迁移的规范单元均严禁 (MUST NOT) 创建未关联权威真源或未声明豁免的孤立镜像文件。

## 4. 单写者防漂移门禁

1. 每次规范性架构变更必须 (MUST) 仅修改单一权威真源路径上的规范条款，将跨 PR 写集冲突面降至最低。
2. `GOV-DOC-002` 审批内容哈希必须 (MUST) 仅针对唯一权威真源计算，且派生或对等副本必须 (MUST) 记录该真源精确的 40 位十六进制 `Source revision` / `源版本` blob SHA。
3. 自动化 CI 门禁（`check_bilingual_docs.py` 与 `check_source_revision_pointers.py`）必须 (MUST) 拒绝任何镜像文件与根规范正本在标题树结构、RFC 2119 模态词计数或 `Source revision` / `源版本` blob SHA 上发生漂移的 PR。
4. 下游发布视图可以 (MAY) 基于唯一权威真源自动重新生成，前提是不直接向生成视图提交手工规范修改。
