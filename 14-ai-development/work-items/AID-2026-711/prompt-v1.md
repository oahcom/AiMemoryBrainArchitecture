---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

Owner directive (verbatim, 2026-12-01):

【M13｜独占 08-bmcp-protocol/】立即停止所有 MA/SO 子任务！专注 BMCP 1.2.17 协议规范与 conformance fixtures 收敛 PR。
【统一调度铁律】1) 满算力零限制：不限子会话并发与 token；2) 严禁只写只读审计/覆盖矩阵/计划，必须直接产出可合入的真实 Rust 代码/测试 PR（crates/）或规格收敛 PR（01-..10-）；3) 严禁触碰 ai-memory-adapter(MA) / chatgpt-session-ops(SO) 仓库开发，严禁再开新元治理 PR；4) 严禁跨出你的独占分区，优先使用 python -X utf8 D:\code\opencode-supervisor\oc_tools.py pr-status|pr-wait|cargo-check。

Executed task: converge the BMCP Unified 1.2.17 spec and its conformance fixtures inside `08-bmcp-protocol/`. Establish whether every declared `oneOf` branch is actually inhabited by a conforming wire document, close the gap with real fixtures driven by the artifact itself, and correct the artifact where a branch cannot be inhabited. Deliver a mergeable spec-convergence pull request rather than an audit, a coverage matrix, or a plan.
