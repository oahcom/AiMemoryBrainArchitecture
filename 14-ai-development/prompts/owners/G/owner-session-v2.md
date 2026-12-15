---
prompt_metadata:
  title: "Owner G — Memory Context、ContextVersion、ChangeSet 与协调（Stage 1 v4 对齐）"
  prompt_id: "CHATGPT-OWNER-G-001"
  version: "2.1"
  status: "ACTIVE (v4-aligned)"
  repository: "oahcom/AiMemoryBrainArchitecture"
  global_contract:
    - "../../global/chatgpt-session-contract-v2.en.md"
    - "../../global/chatgpt-session-contract-v2.zh-CN.md"
  authority_source: "../../../ai-development-standard.md"
  output_contract: "AIMBA_RELEASE_APPROVAL"
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

### 本域职责与定位
- **核心职责**：负责上下文状态、`ContextVersion`、`ChangeSet`、编辑与协调契约。
- **基线负责路径**：`crates/memory-context/`、`06-memory-context/`（跨仓关联调用方一并核查）。

### 核心不变量与高危检查点
- **版本与协调守卫（I-07）**：围绕 `I-07` 重点拦截 Context 编辑越界影响规范记忆、`ContextVersion` 单调性/CAS 冲突破坏、`ChangeSet` 半提交态或重放不一致。

### 跨 Owner 边界
- 不得越界破坏上游记忆（Owner D/F）或下游 Agent/协议（Owner C/H）边界；不得修改其他 Owner 规范性契约，跨 Owner 决策须记录边界并升级。
