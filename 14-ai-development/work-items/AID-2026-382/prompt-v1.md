---
document_metadata:
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-382/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Snapshot bytes are pinned in the adjacent manifest; provenance is recorded as NOT_VERIFIED."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Task input for AID-2026-382: the remaining merge-group member binding clauses."
    canonical_scope_id: "ai-development/aid-2026-382-prompt-snapshot"
    canonical_scope_keywords:
      - "AID-2026-382"
      - "merge-group candidate"
      - "prompt snapshot"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-382-PROMPT v1 — merge-group candidate round 2

## Authoritative specification

`D:\code\chatgpt-session-ops\scripts\replies\reply-6b07c97e-081917.md`, lines 11-199
(GAP-03 / GAP-04 adjudication), quoted as the task input:

1. `Session Evidence` 的证据文件、manifest、路径、blob 校验，一律以
   `merge_group.head_sha` 的候选树为准，不得再传 `pr.head.sha` 给 `gh_tree()`。
   每个 PR 的 body 分别校验。
2. 三式必须同时成立（`X ≼ Y` = X 是 Y 的祖先）：`B ≼ C`、`∀i H_i ≼ C`、`∀i H_i ⋠ B`。
3. 失败语义逐格实现：SHA 缺失/对象不可读/算不出 → `INCOMPLETE`；`B` 不是 `C` 祖先
   → `VIOLATION`；`H_i` 不是 `C` 祖先 → `VIOLATION`；`H_i` 已在 `B` 中 → `VIOLATION`。
4. 禁止用 queue ref 里的单个 `pr-N` 代表整组。必须 GraphQL
   `Repository.mergeQueue(branch:)` 的 `entries` 完整翻页；
   `entry.head_commit_oid != pr.head_ref_oid` → `INCOMPLETE`；集合为空 → `INCOMPLETE`；
   `tail_pr` 不在集合 → `INCOMPLETE`；队列状态变化导致无法对应 → 不猜历史，直接 `INCOMPLETE`。
5. 环境一致性：`GITHUB_SHA == merge_group.head_sha`、`GITHUB_REF == merge_group.head_ref`。
6. 对每个 PR：读当前 body/head/base/state；确认仍 open 且目标分支与
   `merge_group.base_ref` 一致；确认 head 是候选 head 祖先；对该 PR body 单独校验；
   文件证据用同一个 `candidate_tree`；逐 PR 记录 body sha256 / pr number / head sha / 结果。
7. 不得依赖 `github.event.pull_request.*`；无法解析/无法确认归属/读不到 body 必须失败，
   不得用空 body 或跳过通过。只解析到部分 PR 时不得报成功。

## Task as received

1. `git fetch origin --prune --quiet`；记录 `origin/main` 完整 SHA。
2. 实现共享的 merge-group 候选解析器（一个模块供两个 workflow 复用），改造
   `validate.py` 使用候选树。
3. 回归测试放 `tests/merge_group/`，覆盖：`B ≼ C` 成立/不成立、`H_i ≼ C` 成立/不成立、
   `H_i` 已在 `B` 中、多 PR 累计候选（`main/pr-2` 型必须验两个 PR 的 body）、
   队列条目缺 `pullRequest`、`head_commit_oid` 与 `pr.head_ref_oid` 不符、翻页只取第一页、
   集合为空、`tail_pr` 不在集合（各一条，期望 `INCOMPLETE`）、单 PR body 失败其余通过
   （期望整体 `VIOLATION`）、`VIOLATION` 与 `INCOMPLETE` 的输出/退出码区分。
4. 用 mock/fixture 提供 GraphQL 响应，不得在测试里打真实 GitHub API。
5. 跑测试并贴真实输出，必须 `OK`。
6. 改造 `.github/workflows/session-evidence.yml` 与 `.github/workflows/bilingual-docs.yml`
   接入共享解析器；不碰 `document-management.yml` 与 `gates.yml`。
7. push（不 force）并开 PR，标题
   `fix(ci): validate the whole merge-group candidate and every candidate PR (AID-2026-382)`；
   body 含 `AI-assisted work: YES`、`Work Item ID:`、`Related issues:` + 三列映射表、
   `Session evidence reference(s)`；`implementing_ai_session` 必须是 `NOT_RECORDED`；
   `Related issue(s)` 必须是 Issue。
8. 轮询 16 项 declared context（60s × 30），到 16/16 后不合并。
9. 交付 `D:\code\_aimb\round\MG-CANDIDATE.md`。

## Constraints as received

不 force、不 rebase、不合并、不改其他 PR、不动主工作树、不启用 merge queue、
不改 branch protection；主工作树不是 `main`，改动只在
`origin/main` 的独立 worktree 中进行。
