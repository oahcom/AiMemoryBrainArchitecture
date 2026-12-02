---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Authored by the ChatGPT session from coordinator-supplied measurements; the local checks are reported by the coordinator and the prompt provenance is NOT_VERIFIED."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-600 Executed Prompt Record

# AID-2026-600 执行提示词存档

## 任务来源
我收到仓库执行方要求，为 `oahcom/AiMemoryBrainArchitecture` 的 AID-2026-600 产出工作项三件套及 PR 正文，依据 `ARCHITECTURE_ROADMAP.md` §2 和 2026-12-01 实测的 23 项 required contexts，将其收敛为三项门禁。

## 三条硬约束
1. 不新增 validator、checker 或重复治理机制。
2. 不改变 branch protection strict 设置。
3. 仅在 PR 转绿后更新 main required contexts，并重新测量保护状态。

## 三项门禁
- Architecture consistency：`GOV-DOC-001 structural checks`。
- Protocol consistency：`BMCP conformance suite (hard gate)`。
- Code and regression tests：`rust-workspace-test`。

## 判定与交付
协议索引并入 conformance；fmt、doctest、clippy 并入 rust-workspace-test。逐项说明移出 required 的检查由三项门禁承担，或交 PR-2 降级/删除。我负责生成 manifest 字段、PR 正文、prompt-v1 和 session-evidence；执行方负责落盘、验证及 GitHub 操作。不得虚构验证结果。
本提示词由 ChatGPT 会话按其产出回填
