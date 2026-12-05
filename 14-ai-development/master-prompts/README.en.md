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

# Reusable Master Prompt Library (Bilingual Reference Edition)

**中文对应文档 / Chinese counterpart:** [README.zh-CN.md](README.zh-CN.md)

This directory contains the bilingual Chinese/English **Reusable Master Prompt Library** distilled from multi-round architecture audits, OpenCode orchestration standards, and cold-start L3 review workflows across AD (`oahcom/ai-memory-adapter`) and AIMB (`oahcom/AiMemoryBrainArchitecture`). These files are informative reference guides (`Draft` / `Informative`) and do not supersede canonical contracts under `00-governance/` or `14-ai-development/prompts/global/`.

- **Complete Compendium (English)**: [ENGINEERING_MASTER_PROMPT_LIBRARY.en.md](ENGINEERING_MASTER_PROMPT_LIBRARY.en.md)
- **完整合集（中文）**：[ENGINEERING_MASTER_PROMPT_LIBRARY.zh-CN.md](ENGINEERING_MASTER_PROMPT_LIBRARY.zh-CN.md)

## Directory Index

| Module | Chinese | English | Use Case |
| --- | --- | --- | --- |
| Global Contract | [00_GLOBAL_OPERATING_CONTRACT.zh-CN.md](00_GLOBAL_OPERATING_CONTRACT.zh-CN.md) | [00_GLOBAL_OPERATING_CONTRACT.en.md](00_GLOBAL_OPERATING_CONTRACT.en.md) | Cross-repo hard rules, sources of truth, forbidden actions |
| Template T1 | [T1_legacy_fleet_freeze_audit.zh-CN.md](T1_legacy_fleet_freeze_audit.zh-CN.md) | [T1_legacy_fleet_freeze_audit.en.md](T1_legacy_fleet_freeze_audit.en.md) | Legacy session freeze & inventory audit |
| Template T2 | [T2_research_first_architecture_discovery.zh-CN.md](T2_research_first_architecture_discovery.zh-CN.md) | [T2_research_first_architecture_discovery.en.md](T2_research_first_architecture_discovery.en.md) | Research-first module discovery & EvidenceDossier |
| Template T3 | [T3_test_and_gate_authenticity_audit.zh-CN.md](T3_test_and_gate_authenticity_audit.zh-CN.md) | [T3_test_and_gate_authenticity_audit.en.md](T3_test_and_gate_authenticity_audit.en.md) | Test & CI gate authenticity anti-theater audit |
| Template T4 | [T4_governance_pr_hygiene_convergence.zh-CN.md](T4_governance_pr_hygiene_convergence.zh-CN.md) | [T4_governance_pr_hygiene_convergence.en.md](T4_governance_pr_hygiene_convergence.en.md) | PR governance hygiene, claims, and baseline convergence |
| Template T5 | [T5_bounded_s1_authoring.zh-CN.md](T5_bounded_s1_authoring.zh-CN.md) | [T5_bounded_s1_authoring.en.md](T5_bounded_s1_authoring.en.md) | Bounded S1 minimal verifiable slice implementation |
| Template T6 | [T6_cold_start_l3_review.zh-CN.md](T6_cold_start_l3_review.zh-CN.md) | [T6_cold_start_l3_review.en.md](T6_cold_start_l3_review.en.md) | Independent cold-start L3 adversarial review |
| Template T7 | [T7_blocked_pr_triage_rebase.zh-CN.md](T7_blocked_pr_triage_rebase.zh-CN.md) | [T7_blocked_pr_triage_rebase.en.md](T7_blocked_pr_triage_rebase.en.md) | Blocked PR triage, rebase, and relaunch |
| Template T8 | [T8_release_train_owner_audit.zh-CN.md](T8_release_train_owner_audit.zh-CN.md) | [T8_release_train_owner_audit.en.md](T8_release_train_owner_audit.en.md) | Release train & Owner sign-off gate |
| Routing | [09_lifecycle_routing_and_principles.zh-CN.md](09_lifecycle_routing_and_principles.zh-CN.md) | [09_lifecycle_routing_and_principles.en.md](09_lifecycle_routing_and_principles.en.md) | Stage-to-template routing and core principles |
| Header | [10_universal_invocation_header.zh-CN.md](10_universal_invocation_header.zh-CN.md) | [10_universal_invocation_header.en.md](10_universal_invocation_header.en.md) | Universal invocation header prepended before dispatch |
