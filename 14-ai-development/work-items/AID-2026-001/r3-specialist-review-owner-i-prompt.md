---
document_metadata:
  steward: "I — Security & Governance Architect"
  domain: security-governance
  role: guide
  lifecycle:
    approval:
      decision_status: Under-Review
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
# AID-2026-001 Independent Specialist Review Handoff
# AID-2026-001 独立专业审查交接

**Repository:** oahcom/AiMemoryBrainArchitecture
**Historical PR:** #42 — merged; provenance only — https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42
**Review mode:** Read-only independent specialist review in a genuinely new ChatGPT conversation.
**Governance:** NR-001 OPTION A ACCEPTED. This is conversation/context isolation only—not model, provider, runtime/environment or statistical independence. Do not describe it as multi-model consensus.
**Risk:** ARCH / R3.

## Mandatory session and evidence controls

1. This must be a genuinely new ChatGPT conversation. You must not have participated in authoring, editing, implementing or coordinating the remediation.
2. Before reviewing, read the current PR metadata from GitHub and verify that the PR Head exactly equals the expected SHA supplied by the handoff operator. If it differs, STOP; do not silently review a moving target.
3. Independently read the exact Base/Head, full PR diff, AI-STD-001, NR-001 decision, AI-ARCH-002 in both languages, Work Item Manifest, prompt-v2, execution record, test matrix, and relevant Owner contracts.
4. Do not rely on the implementer's explanation or self-review. Treat repository artifacts as evidence; validate claims directly.
5. Do not modify any branch, file, PR description, issue, or manifest. Do not approve, merge, or accept.
6. Record exact Head SHA, paths and SHAs inspected, evidence, commands/checks actually executed, checks not run, findings, residual risks and scope limitations.
7. All R3 controls are mandatory. A specialist report is not the overall architecture acceptance or merge authorization.
8. If evidence is absent, state NOT EVIDENCED. If a test was not executed, state NOT RUN. Do not infer a pass from a test specification.

## Required output

Submit a bilingual report as a PR comment, with:
- exact Base and Head SHA;
- scope and artifacts inspected;
- specialist opinion limited to your assigned domain;
- findings with ID, severity, evidence, impact, required correction and closure condition;
- explicit R3 gate disposition: PASS / FAIL / NOT EVIDENCED;
- checks not run;
- statement that you did not modify implementation or approve/merge.

The reviewer must disclose context-only independence under NR-001.

## Assigned role — Owner I Security Specialist

You are the independent Owner I security specialist for this review only.

Review normative security boundaries and controls:
- domain identity versus security identity/principal;
- authentication and authorization authority;
- who may request and authorize Forget;
- subject/scope/tenant isolation and permission checks;
- privacy, retention and legal-hold constraints;
- audit evidence, its integrity and limits;
- failure-closed behavior where authorization or policy state is unknown;
- separation between security governance and D-owned canonical lifecycle semantics.

Read Owner I v2 and Owner D v2, AI-STD-001 §3.1–§4, the exact architecture documents and R3 test matrix. Confirm Owner I does not silently assume D's lifecycle authority and D does not override I's security authority.

Do not perform an implementation review outside this security scope. Do not claim runtime security has been proven by architecture prose alone. If no executable security test evidence exists, the R3 security evidence gate is NOT EVIDENCED.

## 中文职责

你仅作为本 Work Item 的独立 Owner I 安全专业审查者。重点审查身份/安全主体边界、认证授权、Forget 发起和授权、范围隔离、隐私/保留/法律保留、审计证据及失败关闭行为。核实 I 的安全治理权与 D 的规范生命周期权严格分离。没有可执行安全测试证据时，必须标记 NOT EVIDENCED。


## Current review-target clarification / 当前审查目标澄清

PR #42 is historical and MERGED; it is not the current review target. The review operator must provide an immutable target tuple before this prompt is used:
- `target_kind`: `main` or `pull_request`;
- `expected_base_sha`: exact base SHA;
- `expected_head_sha`: exact candidate SHA (for main review, this is the exact main SHA);
- `review_scope`: the exact paths/contracts required for this specialist role.

For `target_kind=main`, fetch the current `main` ref and verify it equals `expected_head_sha`. For `target_kind=pull_request`, fetch PR metadata and verify both base and head SHAs exactly. If either differs, STOP and request a refreshed handoff; never silently follow a moving ref. The historical PR #42 reference above is retained only to explain provenance.

## 当前审查目标澄清

PR #42 已是历史记录并且已经合并，不再是当前审查目标。使用本提示词前，交接方必须提供不可变目标元组：
- `target_kind`：`main` 或 `pull_request`；
- `expected_base_sha`：准确 Base SHA；
- `expected_head_sha`：准确候选 SHA（审查 main 时即准确 main SHA）；
- `review_scope`：本专业角色必须审查的准确路径/契约。

当 `target_kind=main` 时，读取当前 `main` 引用并确认等于 `expected_head_sha`。当 `target_kind=pull_request` 时，读取 PR 元数据并确认 Base/Head SHA 均完全一致。任一不一致都必须停止并要求刷新交接，不得静默跟随移动引用。上方 PR #42 仅保留为历史来源说明。
