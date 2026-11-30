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
        - "14-ai-development/work-items/AID-2026-427/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authored from the supplied task input; provenance remains NOT_VERIFIED."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-427"
      - "Issue #1701"
      - "PR #1685 Session Evidence record"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

This is the authoring session record for Work Item `AID-2026-427`. Its only
purpose is to supply the PR-level Session Evidence that PR #1685 must declare:
the review-contract ratchet itself creates no work item, while the Session
Evidence gate requires every `AI-assisted work: YES` pull request to name a
work item whose manifest carries a canonical session-evidence entry.

The work item does not redefine PR #1685, does not change any gate rule, and
does not touch the independent review-contract blocker on `AID-2026-034`.

## Actual AI input

The user input that produced this record, reproduced verbatim:

```text
# 第 7 轮：Session Evidence 换了新校验器（main 合入），`Work Item ID: NONE` 不再被接受，需要你定

## 背景

你第 4 轮只裁定「`Related issue(s): #1500` → `#1701`」。我照做后，把 `origin/main` 合进分支（`git merge --no-ff`），main 上 `scripts/governance/session_evidence/validate.py` 有 168 行改动。用该版本在本地复跑（同 PR_NUMBER=1685、同 head tree），错误链逐条如下（raw）：

```
1) 未加 per-Issue 表：
   MISSING: PR description: missing per-Issue mapping table

2) 加上表（| #1701 | LEGACY_UNDECLARED | N/A |）后：
   MISSING: PR/Issue evidence reference: path does not exist in PR Head Git tree:
   none — no manifest is created, so no session-evidence block applies.

3) refs 留空：
   MISSING: PR: no evidence references

4) refs 指向真实存在的 `scripts/ci/baselines/review-contract.txt`：
   MISSING: PR description: Work Item ID 'NONE — this repairs ...' is neither AID-YYYY-NNN nor NONE

5) 改成 `Work Item ID: NONE`：
   MISSING: PR description: Work Item ID NONE is only valid when AI-assisted work is NO with N/A references;
   a pull request that declares AI-assisted work YES must name a work item,
   because its session evidence entry is validated against that work item's manifest
```

校验器代码事实（`validate.py`）：

- 必需三列表头：`Related Issue | Issue AI-assisted work | Evidence refs for this Issue`；行集合必须等于 `Related issue(s)` 解析集合（`:2776`）。
- 行状态只能是 `YES|NO|LEGACY_UNDECLARED`；`YES` 必须有 refs，`NO`/`LEGACY_UNDECLARED` 必须 `N/A`。
- 行状态须等于该 Issue 自身声明；`#1701` 无声明且创建于门禁生效时间之前 → 只能 `LEGACY_UNDECLARED` + `N/A`。
- PR 级 `AI-assisted work: YES` 必须有真实存在于 head tree 的 refs 路径；`Work Item ID: NONE` 只允许与 `NO` + `N/A` 同时出现，否则必须给出 `AID-YYYY-NNN` 工作项。

## 现状冲突

本 PR 由 AI 会话执行（真实），所以 `AI-assisted work: YES` 是事实；但它**不创建任何工作项**（这是你第 2 轮定的：no manifest created ⇒ no session-evidence block）。新校验器不接受这个组合。

可选路径：

- (A) 声明 `AI-assisted work: NO` + `N/A` + `Work Item ID: NONE`：技术上能过，但**是假声明**（由 AI 会话撰写），我不接受、也不会做。
- (B) 为本 PR 新建一个工作项 `AID-2026-XXX`（manifest + prompt 快照 + session-evidence 文件），PR body 指向它：诚实且合规，但把「纯门禁修复」PR 的变更范围扩大到一个工作项，且该 manifest 会立刻被本 PR 的严格 review 契约评分。
- (C) 其它（例如你认为这个 PR 的 `AI-assisted work` 应如何如实声明、或校验器有我没看到的合规形态）。

## 要你裁定

1. 选 A / B / C。选 B 请给出：新 AID 号（仓库已用到 `AID-2026-421`，请指定一个未占用的）、manifest 必需字段清单、session-evidence 文件路径与内容要点、PR body 中 `Work Item ID` / `Session evidence reference(s)` / 表格三处的逐字文本。
2. 选 A 的话请明确说明为什么「AI 撰写但声明 NO」不算伪造声明（我倾向认为算）。
3. 无论选哪条，给出最终 PR body 中这一段（traceability 头部 + per-Issue 表）的逐字文本，我要直接粘贴。

硬约束不变：不伪造 Issue/session/审批，不放宽校验器，不扩 base​line。

```

## AI-visible output

The AI output for this authoring session is:

- Work Item ID proposal: `AID-2026-427`.
- The PR-level declaration must remain `AI-assisted work: YES`.
- The PR-level evidence reference must point to this work item's
  `session-evidence.md`.
- The linked Issue #1701 is historical and undeclared for its own
  AI-assisted status. Its per-Issue mapping is
  `LEGACY_UNDECLARED` with `N/A`.
- The Work Item manifest must contain one canonical `session_evidence`
  entry with an empty `issue_refs` block because this session evidence
  is declared at PR scope, not attributed to Issue #1701.
- The review-contract baseline remains frozen at 1,137 identities.
  This Work Item does not authorize baseline expansion or a change to
  the review-contract gate.
- The outstanding review-contract finding for
  `AID-2026-034/manifest.yaml` remains an independent blocker.
- No repository files have been applied by this authoring response.
  No commit, local test, CI run, independent review, or Owner acceptance
  is claimed.

The stable platform session identifier was not exposed to this authoring
interface. It is therefore recorded as `NOT_AVAILABLE`, not guessed.
The applying operator must calculate the prompt snapshot's digest,
byte count, and Git blob SHA from the exact file bytes.

## Nine session identity fields

implementing_ai_session: NOT_AVAILABLE

| Field | Recorded value |
|---|---|
| `role` | `authoring` |
| `issue_refs` | Empty list; evidence is declared at PR scope |
| `implementing_ai_session` | `NOT_AVAILABLE` |
| `executed_prompt_snapshot_file` | `14-ai-development/work-items/AID-2026-427/prompt-v1.md` |
| `executed_prompt_sha256` | `142f618396693c02bcfd36ef5edcd292232da0ddb03baeefa81a825ea31f8775` |
| `executed_prompt_bytes` | `4743` |
| `executed_prompt_provenance` | `NOT_VERIFIED` |
| `session_reference_status` | `NOT_AVAILABLE` |
| `session_evidence_ref` | `14-ai-development/work-items/AID-2026-427/session-evidence.md` |

The session identifier is unavailable to this authoring interface.
No session UUID is inferred or fabricated.

The prompt digest and byte count above are calculated mechanically from the
committed prompt snapshot.
