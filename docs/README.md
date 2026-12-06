---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: index
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-06"
      last_verification_note: null
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AI Memory Brain Documentation / AI Memory Brain 文档入口

This directory provides navigation to architecture specifications, explanatory material, convergence records, and documentation governance.

本目录提供架构规范、说明性资料、架构收敛记录及文档治理入口。

**This README is navigation only. Document metadata determines authority and approval status.**

**本 README 仅负责导航。文档的权威性和批准状态以各文档自身的元数据为准。**

## 1. Documentation navigation / 文档导航

| Directory | English description | 中文说明 |
|---|---|---|
| [`en/`](./en/) | English architecture documentation. | 英文架构文档入口。 |
| [`zh-CN/`](./zh-CN/) | Chinese architecture documentation. | 中文架构文档入口。 |
| [`architecture-convergence/`](./architecture-convergence/) | Architecture proposals and convergence records. | 架构候选方案及收敛记录。 |
| [`governance/`](./governance/) | Documentation governance and audit records. | 文档治理及审计记录。 |
| [`../00-governance/templates/`](../00-governance/templates/) | Governance templates, including document metadata and bilingual templates. | 治理类模板目录，包括文档元数据模板和双语模板。 |

## 2. Shared documentation references / 共享文档参考

- [Architecture Glossary / 架构术语表](./glossary/architecture-glossary.md)
- [Documentation Style Guide / 文档编写规范](./documentation-style-guide.md)
- [Bilingual Documentation Coverage / 双语文档覆盖记录](./governance/translation-status.md)

## 3. Architecture convergence / 架构收敛

- [Convergence Status Tracker / 收敛状态追踪器](./architecture-convergence/STATUS-TRACKER.md)
- [ARCH-CONVERGENCE-001 — Minimum Runnable Architecture](./architecture-convergence/ARCH-CONVERGENCE-001-MINIMUM-RUNNABLE-ARCHITECTURE.md)

Candidate proposals and convergence records MUST be interpreted according to their own approval, authority, and evidence metadata. A README link does not make a candidate normative.

候选方案和收敛记录 MUST 根据其自身的批准、权威性和证据元数据进行解释。README 链接不会使候选文档自动取得规范效力。

## 4. Navigation principles / 导航原则

- Use `en/` and `zh-CN/` for language-specific documentation.
- Use `architecture-convergence/` for proposals and convergence evidence.
- Use `governance/` for documentation governance and audit records.
- Use `../00-governance/templates/` for governance document templates.
- Check document authority and status before treating its contents as binding.

- 使用 `en/` 和 `zh-CN/` 查找对应语言文档。
- 使用 `architecture-convergence/` 查找候选方案和收敛证据。
- 使用 `governance/` 查找文档治理及审计记录。
- 使用 `../00-governance/templates/` 查找治理类文档模板。
- 将文档内容视为强制规范前，必须检查其权威性和状态。

