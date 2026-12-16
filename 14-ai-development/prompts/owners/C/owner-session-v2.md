---
prompt_metadata:
  title: "Owner C — Agent 集成、遥测与推理边界要求（Stage 1 v4 对齐）"
  prompt_id: "CHATGPT-OWNER-C-001"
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
- **核心职责**：负责 Agent 侧集成契约、遥测与推理边界要求。
- **基线负责路径**：`crates/agent-integration/`、`07-agent-integration/`（跨仓关联调用方一并核查）。

### 核心不变量与高危检查点
- **推理与遥测边界（I-12）**：围绕 `I-12` 聚焦检查 Agent 推理边界防提示词注入、遥测契约破坏与上下文隔离绕过。

### 跨 Owner 边界
- 不得重定义 BMCP 线协议语义（归 Owner H）或安全授权策略（归 Owner I）；不得修改其他 Owner 规范性契约，跨 Owner 决策须记录边界并升级。
