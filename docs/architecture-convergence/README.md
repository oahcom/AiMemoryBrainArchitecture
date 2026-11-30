---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: architecture
  role: guide
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "No approval record exists in this repository; recorded as NOT_RECORDED rather than inferred."
    usage_status: Active
    modification_status: Unchanged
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
# 架构收敛文档 (Architecture Convergence)

**状态**: 非规范性 (Non-normative)  
**用途**: 架构探索、候选方案、演化记录

---

## 📋 重要说明

此目录下的文档是**候选架构**和**探索性文档**，**不是**项目的规范性架构文档。

### ⚠️ 使用警告

- ❌ **不要**将这些文档作为实现的直接依据
- ❌ **不要**引用这些文档作为系统设计的权威参考
- ✅ **可以**阅读了解架构演化思路
- ✅ **应当**参考 `docs/zh-CN/` 下的规范性文档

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

## 📁 当前文档列表 (ARCH-CONVERGENCE-001 系列)

本目录包含第一轮架构收敛的 **11 个候选文档**：

1. `ARCH-CONVERGENCE-001-MINIMUM-RUNNABLE-ARCHITECTURE.md`
2. `ARCH-CONVERGENCE-001-SOURCE-OF-TRUTH.md`
3. `ARCH-CONVERGENCE-001-IMPLEMENTATION-ROADMAP.md`
4. `ARCH-CONVERGENCE-001-INTEGRATION-REVIEW.md`
5. `ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md`
6. `ARCH-CONVERGENCE-001-CANONICAL-TRANSACTION.md`
7. `ARCH-CONVERGENCE-001-CONFLICT-REGISTER.md`
8. `ARCH-CONVERGENCE-001-CONTEXT-APPLIED-RUNTIME.md`
9. `ARCH-CONVERGENCE-001-CONTRACT-DEPENDENCY-MAP.md`
10. `ARCH-CONVERGENCE-001-FORGET-AUTHORIZATION-RECOVERY.md`
11. `ARCH-CONVERGENCE-001-CURRENTNESS-ADDENDUM-2026-11-18.md`

**当前状态**: 待评审  
**下一步**: 架构评审委员会评审后，决定提升或修订

---

## 📞 更多信息

详细的文档治理规则，请参考：
- `docs/governance/ARCHITECTURE_AUDIT_REPORT.md`
- `docs/documentation-style-guide.md`

---

**最后更新**: 2026-11-20
