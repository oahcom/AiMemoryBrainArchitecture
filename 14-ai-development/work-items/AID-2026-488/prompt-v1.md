---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-488/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "本文件是本工作项授权目标与执行边界的中文工作记录快照，不是原始 prompt 全文；实现与测量事实来自用户提供的已定稿材料。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-488"
      - "merge_group"
      - "payload dependency"
      - "repository hygiene"
      - "session identity"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-488 — Repository Hygiene 与 Session Identity 的 Merge-Group Payload 修正

## 1. 授权目标

为 `oahcom/AiMemoryBrainArchitecture` 中两个既有 workflow 的 merge_group payload dependency finding 提供限定范围修正：

- `.github/workflows/repository-hygiene.yml`
- `.github/workflows/session-identity-ratchet.yml`

本工作项复用既有 `scripts/ci/pr_context.py` 解析器。该解析器由 AID-2026-479 引入，本轮不得修改。目标是在不改变 pull_request 和 push 事件既有语义、不改变 merge-group candidate 成员 PR 正文重新绑定行为的前提下，清除本批覆盖的六条 finding。

本文件是授权目标和执行边界的工作记录快照，不是原始 prompt 全文。

## 2. 固定基线与执行对象

- Repository：`oahcom/AiMemoryBrainArchitecture`。
- Work item：`AID-2026-488`。
- Claim ref：`refs/heads/aid-claims/AID-2026-488`。
- Base branch：`main`。
- Base commit：`3ca7d935e829a920982c0d8b33996a7ecae4e4fe`。
- Delivery branch：`feat/2026-12-01-merge-group-payload-repository-hygiene`。
- Date：`2026-12-01`。
- Authorization principal：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- Implementing ChatGPT session：`6b0e262f-9f18-83ec-ab83-0bd132ec5faa`。
- Tracking Issue：`1904`。
- Pull request：`1907`。

## 3. 已定稿实现

用户提供并定稿的实现仅修改以下两个 workflow：

1. `.github/workflows/repository-hygiene.yml`
2. `.github/workflows/session-identity-ratchet.yml`
