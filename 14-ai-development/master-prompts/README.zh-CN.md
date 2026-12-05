---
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

# 可复用主提示词库（中文规范版）

**English counterpart / 英文对应文档：** [README.en.md](README.en.md)

本目录收录中文与英文双语对照的**可复用主提示词库**，沉淀自 AD（`oahcom/ai-memory-adapter`）与 AIMB（`oahcom/AiMemoryBrainArchitecture`）的多轮架构审计、OpenCode 调度规范与独立冷启动 L3 审查实践。本组文档为参考指南（`Draft` / `Informative`），不替代仓库既有的 `00-governance/`、`14-ai-development/prompts/global/` 等权威契约。

- **完整合集（中文）**：[ENGINEERING_MASTER_PROMPT_LIBRARY.zh-CN.md](ENGINEERING_MASTER_PROMPT_LIBRARY.zh-CN.md)
- **Complete Compendium (English)**: [ENGINEERING_MASTER_PROMPT_LIBRARY.en.md](ENGINEERING_MASTER_PROMPT_LIBRARY.en.md)

## 文件目录

| 模块 | 中文版 | 英文对照版 | 适用场景 |
| --- | --- | --- | --- |
| 全局契约 | [00_GLOBAL_OPERATING_CONTRACT.zh-CN.md](00_GLOBAL_OPERATING_CONTRACT.zh-CN.md) | [00_GLOBAL_OPERATING_CONTRACT.en.md](00_GLOBAL_OPERATING_CONTRACT.en.md) | 跨仓操作硬约束、事实源与禁止事项 |
| 模板 T1 | [T1_legacy_fleet_freeze_audit.zh-CN.md](T1_legacy_fleet_freeze_audit.zh-CN.md) | [T1_legacy_fleet_freeze_audit.en.md](T1_legacy_fleet_freeze_audit.en.md) | 存量会话冻结与盘点审计 |
| 模板 T2 | [T2_research_first_architecture_discovery.zh-CN.md](T2_research_first_architecture_discovery.zh-CN.md) | [T2_research_first_architecture_discovery.en.md](T2_research_first_architecture_discovery.en.md) | 先研究后设计：模块架构盘点与证据账本 |
| 模板 T3 | [T3_test_and_gate_authenticity_audit.zh-CN.md](T3_test_and_gate_authenticity_audit.zh-CN.md) | [T3_test_and_gate_authenticity_audit.en.md](T3_test_and_gate_authenticity_audit.en.md) | 测试真实性与 CI 门禁防伪审计 |
| 模板 T4 | [T4_governance_pr_hygiene_convergence.zh-CN.md](T4_governance_pr_hygiene_convergence.zh-CN.md) | [T4_governance_pr_hygiene_convergence.en.md](T4_governance_pr_hygiene_convergence.en.md) | PR 治理卫生、Claim 与基线收敛 |
| 模板 T5 | [T5_bounded_s1_authoring.zh-CN.md](T5_bounded_s1_authoring.zh-CN.md) | [T5_bounded_s1_authoring.en.md](T5_bounded_s1_authoring.en.md) | 有界 S1 最小可验证切片实现 |
| 模板 T6 | [T6_cold_start_l3_review.zh-CN.md](T6_cold_start_l3_review.zh-CN.md) | [T6_cold_start_l3_review.en.md](T6_cold_start_l3_review.en.md) | 独立冷启动 L3 对抗式审查 |
| 模板 T7 | [T7_blocked_pr_triage_rebase.zh-CN.md](T7_blocked_pr_triage_rebase.zh-CN.md) | [T7_blocked_pr_triage_rebase.en.md](T7_blocked_pr_triage_rebase.en.md) | 阻塞 PR 分诊、Rebase 与重启修复 |
| 模板 T8 | [T8_release_train_owner_audit.zh-CN.md](T8_release_train_owner_audit.zh-CN.md) | [T8_release_train_owner_audit.en.md](T8_release_train_owner_audit.en.md) | 发布列车与 Owner 放行终审 |
| 路由原则 | [09_lifecycle_routing_and_principles.zh-CN.md](09_lifecycle_routing_and_principles.zh-CN.md) | [09_lifecycle_routing_and_principles.en.md](09_lifecycle_routing_and_principles.en.md) | 按阶段选择模板的路由规则与核心原则 |
| 通用前缀 | [10_universal_invocation_header.zh-CN.md](10_universal_invocation_header.zh-CN.md) | [10_universal_invocation_header.en.md](10_universal_invocation_header.en.md) | 每次会话投递前必附的通用调用头 |
