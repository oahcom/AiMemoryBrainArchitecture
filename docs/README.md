---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: architecture
  role: index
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
> **重要提示**：本项目正处于架构设计与收敛阶段，不是功能实现阶段。
> 
> - ✅ 设计探索、方案对比、架构评审
> - ❌ 功能开发、代码实现、性能优化
> 
> 详见 [架构收敛状态追踪器](./architecture-convergence/STATUS-TRACKER.md)

---

> **🎨 当前阶段：架构设计** - 正在完善架构规范,试点项目 ai-memory-adapter 已启动 MVP 开发

---

**这些文档是架构的权威定义,开发必须遵循**

| 目录 | 说明 | 入口 |
|------|------|------|
| `en/` | 英文规范性文档 | [📖 English Docs](./en/) |
| `zh-CN/` | 中文规范性文档 | [📖 中文文档](./zh-CN/) |

**核心规范**:
- [ADR: Architecture Decision Records](../14-ai-development/adr/) - ADR 规范
- [MVP Architecture Decisions](./architecture-convergence/ARCH-CONVERGENCE-001-MINIMUM-RUNNABLE-ARCHITECTURE.md) - 试点项目最小可用架构

---


**这些是待评审的架构方案,非规范性文档,不可直接实现**

| 目录 | 说明 |
|------|------|
| `architecture-convergence/` | 候选架构文档集 + 进度追踪 |

⚠️ **警告**: 候选架构文档正在评审中,不代表最终决策。查看 [收敛进度追踪](./architecture-convergence/STATUS-TRACKER.md)

---


| 目录 | 说明 |
|------|------|
| `governance/` | 文档治理、审计报告、归档 |
| `templates/` | ADR 和文档模板 |

---


**开发者**:
- **试点项目开发** → [MVP Architecture Decisions](./architecture-convergence/ARCH-CONVERGENCE-001-MINIMUM-RUNNABLE-ARCHITECTURE.md)
- **提交新 ADR** → [ADR 目录](../14-ai-development/adr/)
- **查看规范** → [中文文档](./zh-CN/) / [English Docs](./en/)

**架构师**:
- **候选架构评审** → [architecture-convergence/](./architecture-convergence/)
- **收敛进度** → [STATUS-TRACKER.md](./architecture-convergence/STATUS-TRACKER.md)
- **文档治理** → [governance/](./governance/)

---


```
候选架构 → 评审 → 规范性文档 → 实现 → 归档
   ↓                    ↓
待处理              开发依据
```

---


- [x] 建立 ADR 规范 (AID-2026-000)
- [x] MVP 架构裁决 (2026-11-20)
- [x] 文档治理体系建立 (2026-11-20)
- [ ] 候选架构收敛 (进行中)
- [ ] 试点项目验证 (ai-memory-adapter)

---


- 新架构决策 → 先创建候选架构,提交到 `architecture-convergence/`
- 修改规范性文档 → 必须通过评审,遵循 ADR 流程
- 翻译状态 → 查看 [governance/translation-status.md](./governance/translation-status.md)
