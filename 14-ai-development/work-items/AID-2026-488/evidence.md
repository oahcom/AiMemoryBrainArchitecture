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
        - "14-ai-development/work-items/AID-2026-488/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "本文件记录执行代理提供的文件清单、本地测试、确定性检查和平台 required-context 测量；未将其表述为 GitHub Actions 执行、独立复验、独立审查、Owner 验收、合并或 Issue 关闭。"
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

# AID-2026-488 — 实现与验证证据

## 1. 工作项身份与授权

- 仓库：`oahcom/AiMemoryBrainArchitecture`。
- base branch：`main`。
- base commit：`3ca7d935e829a920982c0d8b33996a7ecae4e4fe`。
- 工作项：`AID-2026-488`。
- claim ref：`refs/heads/aid-claims/AID-2026-488`。
- 交付分支：`feat/2026-12-01-merge-group-payload-repository-hygiene`。
- 日期：`2026-12-01`。
- 授权主体：`USER-PRINCIPAL-DELEGATED`。
- attribution：`user-authorized operator (delegated by account owner)`。
- 实现会话：`6b0e262f-9f18-83ec-ab83-0bd132ec5faa`。
- Tracking Issue：`1904`。

## 2. 本批交付文件

本批修改两个既有 workflow，复用由 AID-2026-479 引入的 `scripts/ci/pr_context.py`；该脚本本轮未修改。

| 文件 | 变更 | 字节数 |
|---|---|---:|
| `.github/workflows/repository-hygiene.yml` | 修改 | 25335 |
| `.github/workflows/session-identity-ratchet.yml` | 修改 | 3175 |

文书与会话证据文件的字节数由执行代理机械回填：

| 文件 | 字节数 |
|---|---:|
| `14-ai-development/work-items/AID-2026-488/manifest.yaml` | 15167 |
| `14-ai-development/work-items/AID-2026-488/evidence.md` | 10160 |
| `14-ai-development/work-items/AID-2026-488/session-evidence.md` | 6855 |
| `14-ai-development/work-items/AID-2026-488/prompt-v1.md` | 2961 |

实现由用户提供并定稿；本记录不重新定义代码实现，也不扩大文件范围。

## 3. Repository hygiene workflow

目标 workflow：`.github/workflows/repository-hygiene.yml`。

job 可见名保持为 `Repository hygiene (hard gate)`。

### session-evidence.md

````markdown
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
        - "14-ai-development/work-items/AID-2026-488/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "本会话证据根据用户授权、执行代理提供的文件清单与本地测量记录整理；不代表独立复验、GitHub Actions 执行、独立审查、Owner 验收、合并或 Issue 关闭。"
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
      - "merge_group payload dependencies"
      - "repository hygiene"
      - "session identity"
      - "session evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

本会话承担 `AID-2026-488` 的治理文书撰写与证据边界整理角色。工作目标是将用户已定稿的两个 workflow 变更、执行代理提供的本地检测结果和平台保护测量整理为可追溯记录；不重新修改实现，不扩大授权范围，也不把尚未发生的 GitHub Actions、独立审查、Owner 验收、合并或 Issue 关闭写成既成事实。

implementing_ai_session: 6b0e262f-9f18-83ec-ab83-0bd132ec5faa

## Session identity preflight

- Implementing ChatGPT session: `6b0e262f-9f18-83ec-ab83-0bd132ec5faa`.
- Authorization principal: `USER-PRINCIPAL-DELEGATED`.
- Attribution: `user-authorized operator (delegated by account owner)`.
- 本记录将上述实现会话身份和 attribution 作为执行代理提供的会话来源信息记录。
- 身份由执行代理记录、非平台强制；该记录不表示 GitHub 平台已强制验证或认证实现会话身份，也不表示平台将 attribution 作为强制身份凭据。

## Actual AI input

- 用户授权目标：为仓库 `oahcom/AiMemoryBrainArchitecture` 的 `AID-2026-488` 产出工作项 manifest、evidence、session evidence、prompt snapshot 和 INDEX 追加行；本轮要求产出 session evidence、prompt snapshot 和 INDEX 行。
- 固定基线：`main`，commit `3ca7d935e829a920982c0d8b33996a7ecae4e4fe`。
- Claim ref：`refs/heads/aid-claims/AID-2026-488`，由执行代理报告已 CLAIMED。
- 交付分支：`feat/2026-12-01-merge-group-payload-repository-hygiene`。
- 日期：`2026-12-01`。
- 授权主体：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- 实现会话 ID：`6b0e262f-9f18-83ec-ab83-0bd132ec5faa`。
- Tracking Issue：`1904`。
- PR：`1907`。
- 用户提供的平台保护事实：`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` 返回 22 个 required context，`strict: true`。
- 用户提供的检测命令：`python scripts/ci/check_merge_group_payload_dependencies.py --protection-file <平台 protection JSON>`。
- 在新 base `3ca7d935e829a920982c0d8b33996a7ecae4e4fe` 上，用户提供的本批前结果：`MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 18 violation(s) across 22 context(s)`。
- 在新 base `3ca7d935e829a920982c0d8b33996a7ecae4e4fe` 上，用户提供的本批后结果：`MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 12 violation(s) across 22 context(s)`。
- 用户提供的 finding 归属：本批清除 6 条 finding；repository-hygiene workflow 改动前第 50、51、81、82 行共 5 条，其中改动前第 82 行涉及 `github.event.pull_request` 和 `PR_BODY` 两条 finding；session-identity workflow 改动前第 55 行 1 条。
- 用户提供的剩余 finding 范围：12 条 finding 全部属于 `document-management.yml`，其中 8 条属于 `GOV-DOC-002 metadata checks` job，4 条属于 `Work-item claim uniqueness` job；本工作项不修改、不吸收。
- 用户提供的基线变化事实：`session-evidence.yml` 的 6 条 finding 已由 `AID-2026-493` 在 `main` 上清除，因此不属于当前剩余 finding 集合。
- 用户提供的本地测试事实：`python -m unittest scripts.test_check_repository_hygiene`，`Ran 138 tests`，`OK (skipped=1)`。
- 用户提供的 workflow 实现事实：repository-hygiene workflow 复用既有 `scripts/ci/pr_context.py`，该脚本由 AID-2026-479 引入，本轮未修改；session-identity workflow 为 `PR_BASE_SHA` 增加 merge_group base SHA 回退。
- 用户提供的行为边界：pull_request 取值保持不变；push 仍使用 `github.event.before` 和 `github.sha`；merge_group 的 PR 正文路径检查仍由 candidate runner 针对每个成员重新绑定 `PR_NUMBER` 和 `PR_BODY`。
- 用户提供的范围边界：未使用 allowlist 或 `# merge-group: not-supported` 注释豁免；未修改 `pr_context.py`、`check_repository_hygiene.py`、其他 workflow、平台保护分支或 required context。
- 明确未执行 GitHub Actions、独立 exact-Head 审查、Owner 验收、合并和 Issue 关闭。

## AI-visible output

- 形成 `manifest.yaml`，记录工作项身份、授权、基线、实现范围、证据、文档、会话、review 和 implementation 状态。
- 形成 `evidence.md`，记录两个 workflow 的变更语义、本批清除的六条 finding、剩余 12 条 finding、本地单元测试、required-context 测量和验证边界。
- 形成本文件，记录实现会话身份、授权来源、用户提供的输入事实与本会话的文书输出。
- 形成 `prompt-v1.md`，作为本工作项授权目标与执行边界的中文工作记录快照，不冒充原始 prompt 全文。
- 形成 INDEX 追加行，使用 prompt SHA-256、字节数和 Git blob SHA-1 机械回填令牌。
- 所有记录均保留 `review.status: PENDING`、`reviewer_identity: NOT_ASSIGNED`、`acceptance_authority: NOT_ASSIGNED`、`implementation.status: IN_PROGRESS`、`ci_status: NOT_RUN` 的状态语义。
- 明确剩余 12 条 finding 全部属于 `document-management.yml`，不吸收其修复范围；`session-evidence.yml` 的六条 finding 已由 AID-2026-493 在 main 上清除。
- 明确未执行 GitHub Actions、无独立审查、无 Owner 验收、未合并、Issue 未关闭。

## Provenance and verification boundary

本文件记录的实现会话身份和 attribution 是执行代理提供的来源信息。身份由执行代理记录、非平台强制。文件不构成平台身份认证、独立复验、GitHub Actions 执行、独立审查、Owner 验收、合并或 Issue 关闭的证明。
````
