---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: reference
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
      last_verification_note: "目录导航与文档说明仅提供非规范性阅读指引，不授予 Owner 契约权威，也不代表各文件内容已完成核验。"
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
    canonical_scope: "Non-normative architecture convergence directory navigation, document index, and usage guidance"
    canonical_scope_id: "architecture-convergence/readme"
    canonical_scope_keywords:
      - "architecture-convergence"
      - "document-index"
      - "navigation"
      - "usage-guidance"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 架构收敛文档 / Architecture Convergence

**基线 / Baseline:** `40afc35eb83761aa0f64dac893198bb064542a49`

本目录是非规范性架构收敛材料。它记录事实来源、候选边界、依赖和冲突，不独立授予规范性权威。

This directory contains non-normative architecture convergence material. It records fact provenance, candidate boundaries, dependencies, and conflicts; it does not independently grant normative authority.

**状态**: 非规范性 (Non-normative)  
**用途**: 架构探索、候选方案、演化记录

---

## 📋 重要说明

此目录下的文档是**候选架构**和**探索性文档**，**不是**项目的规范性架构文档。

### ⚠️ 使用警告

- ❌ **不要**将这些文档作为实现的直接依据 / **Do not** use these documents as direct implementation instructions.
- ❌ **不要**引用这些文档作为系统设计的权威参考 / **Do not** cite these documents as authoritative system-design references.
- ✅ **可以**阅读了解架构演化思路 / **You may** read them to understand architectural evolution.
- ✅ **应当**参考 `docs/zh-CN/` 下的规范性文档 / **Use** the normative documents under `docs/zh-CN/` as the authoritative references.

---

## 📚 规范性架构文档位置

如果你要查找**规范性架构文档**，请前往：

- **治理层**: `docs/zh-CN/00-governance/`
- **系统架构**: `docs/zh-CN/01-system-architecture/`
- **工程决策**: `docs/zh-CN/13-engineering-decisions/`
- **安全治理**: `docs/zh-CN/09-security-governance/`

---

## 🔄 候选架构的生命周期

```
探索 → 评审 → 完善 → 批准 → 提升为规范性文档
```

---

## 当前文档 / Current documents
本轮收敛范围为以下六份文件：
1. `README.md` — 目录索引 / Directory index
2. `STATUS-TRACKER.md` — 可验证里程碑 / Verifiable milestones
3. `ARCH-CONVERGENCE-001-SOURCE-OF-TRUTH.md` — 唯一事实登记 / Canonical fact register
4. `ARCH-CONVERGENCE-001-CANONICAL-TRANSACTION.md` — 规范事务边界 / Canonical transaction boundary
5. `ARCH-CONVERGENCE-001-CONTRACT-DEPENDENCY-MAP.md` — 契约依赖图 / Contract dependency map
6. `ARCH-CONVERGENCE-001-CONFLICT-REGISTER.md` — 冲突及 Owner 处置 / Conflict register and Owner dispositions
The list above defines the six-file scope of this convergence round. Other candidate documents are not implicitly approved, superseded, or included.

## V3 冻结契约的地位 / Status of the V3 frozen contract

V3 冻结契约的历史精确版本已获批准，但批准仅适用于该精确版本。当前仓库文件版本不自动继承该历史审批；必须单独核验当前文件版本是否被审批覆盖。批准不等于实现完成、生产发布获准或验收通过。生产发布门禁事实见 SOT-F-04。

The exact historical V3 contract version was approved, but that approval applies only to that exact version. The current repository file version does not automatically inherit the historical approval; whether the current file version is covered must be verified separately. Approval does not mean implementation is complete, production publication is authorized, or acceptance has passed. See SOT-F-04 for production publication-gate facts.

## 生命周期 / Lifecycle

探索与事实登记 → Owner 裁决 → 精确版本批准 → 纳入规范性契约 → 独立实现与验收。

Exploration and fact registration → Owner disposition → exact-version approval → incorporation into a normative contract → independent implementation and acceptance.

文档批准、设计冻结、代码存在、测试通过和生产发布是不同状态，不得相互推导。

Document approval, design freeze, code presence, test passage, and production publication are distinct states and must not be inferred from one another.

## 阅读顺序 / Reading order

先读取 SOURCE-OF-TRUTH 的 SOT-F 编号，再读取事务契约和依赖图，最后读取冲突登记簿与状态追踪器。其他文件应引用事实编号，不重复定义事实。

Read the SOT-F entries first, then the transaction contract and dependency map, and finally the conflict register and status tracker. Other documents should cite fact IDs rather than redefine facts.

---

## 📞 更多信息

详细的文档治理规则，请参考：
- `docs/governance/ARCHITECTURE_AUDIT_REPORT.md`
- `docs/documentation-style-guide.md`

---


**BILINGUAL-MANIFEST: COMPLETE**
