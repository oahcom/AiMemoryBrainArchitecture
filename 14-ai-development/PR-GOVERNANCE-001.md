---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-11-23"
      approved_version:
        scheme: content-hash
        value: "7ae05fa0d83152ea7de8a8fabea585ae398a681005d3e018f8eddb561854b32f"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #130 comment #6962523529"
        - "PR #144 merge commit 3754d049db840b049728afd814faac968bf10749"
        - "PR #750 comment #7092567630 (owner-proxy ratification: §6.1 review disposition lock included in the approved scope)"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-24"
      last_verification_note: "v1.0 adoption is recorded in Issue #130 comment #6962523529. The §6.1 inclusion is recorded separately in PR #750 comment #7092567630, because the #130 comment predates §6.1 by six days and cannot carry it. This metadata does not assert that GitHub platform enforcement is enabled."
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Canonical
    canonical_scope: "Pull-request admission, exact-Head verification, independent review, merge dispositions, and integration into main in this repository."
    canonical_scope_id: ai-development/pr-governance-001
    canonical_scope_keywords:
      - pull-request-admission
      - exact-head-verification
      - independent-review
      - merge-disposition
      - main-branch-integration
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md"
    zh-CN: "docs/zh-CN/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md"
---
# PR-GOVERNANCE-001 — Pull Request Governance, Consolidation & Immediate Integration Standard
# PR 治理、反堆积与验证即合入规范

- Document ID: PR-GOVERNANCE-001
- Version: 1.0
- Status: ADOPTED — owner-directed adoption recorded in Issue #130 comment #6962523529 after PR #144 merged on 2026-11-18
- Owner: Integration Owner; repository configuration remains the repository administrator's responsibility
- Tracking: Issue #130
- Related P0: Issue #134
- Adoption record: Issue #130 comment #6962523529; PR #144 merge commit `3754d049db840b049728afd814faac968bf10749`

## 1. Purpose and governing rule / 目的与治理原则

A PR is an integration unit, not a work diary or a substitute for an Issue. Every material AI session must publish its actual work, findings, decisions, verification and blockers to an existing GitHub Issue/PR. Reuse the existing carrier whenever possible. Create a new PR only for a distinct, reviewable integration unit; consolidate duplicate or overlapping changes rather than accumulating PRs.

PR 是集成单元，不是工作流水账，也不能替代 Issue。每个产生实质工作的 AI 会话都必须将实际工作、发现、决策、验证和阻塞发布到现有 GitHub Issue/PR。优先复用已有载体；只有独立且可审查的集成单元才创建新 PR。重复或重叠的变更必须合并整理，禁止堆积 PR。

A merged PR proves repository integration only. It does not, by itself, prove domain-owner acceptance, security approval, production readiness, architecture freeze or deployment success.

PR 合并只证明代码/文档已集成到目标分支，本身不证明领域 Owner 验收、安全批准、生产就绪、架构冻结或部署成功。

## 2. Required session delivery record / 会话交付记录

Every session performing development, research, review, defect analysis, verification or producing a technical/architecture conclusion MUST update its owning Issue/PR during the work and publish a closeout record containing:

1. Session ID, prompt ID/version/hash, role and accountable Owner.
2. Work Item/Issue and related PR numbers; use existing carriers where possible.
3. Exact repository, branch, base SHA, Head SHA and changed paths.
4. Actual work performed; distinguish authored work from review or delegated simulation.
5. Findings and decisions classified as PROPOSED, ACCEPTED, REJECTED, OPEN or BLOCKED, with decision authority and source pins.
6. Verification commands, environment, exact tested SHA, run links and results; enumerate NOT RUN checks with reasons.
7. Independent review identity and review state; disclose same-author/delegated review.
8. Dependencies, risks, blockers, handoff Owner and closure condition.
9. Merge state; if merged, target branch, actual merge commit SHA and post-merge readback.

未产生实质变更的已分配任务也必须记录 NO-CHANGE 或 BLOCKED 结果。聊天记录不能作为唯一交付物。

Assigned sessions with no material change must still record NO-CHANGE or BLOCKED. Chat history is never the sole project artifact.

## 3. PR admission and consolidation / PR 准入与合并整理

Before creating a PR, search for an existing PR/Issue for the same Work Item and integration unit. Prefer updating that carrier. A new PR must state its unique deliverable, owner, scope, dependencies and why it cannot be folded into an existing PR.

创建 PR 前，必须搜索相同 Work Item 和集成单元的现有 PR/Issue，优先更新已有载体。新 PR 必须说明其独立交付物、Owner、范围、依赖，以及不能并入现有 PR 的原因。

Do not create a PR solely to restate an already merged conclusion. Do not split one coherent change into multiple PRs merely to obtain separate activity records. Separate PRs are justified only when ownership, release order, risk boundary or independently verifiable acceptance requires it.

不得仅为重复已合并结论而创建 PR；不得为了制造活动记录而把一个完整变更拆成多个 PR。只有 Owner、发布顺序、风险边界或可独立验收要求确实不同，才允许拆分 PR。

A pull request is mandatory **if and only if the merge target is `main`**, regardless of the source branch (Owner primary, child/work, research or recovery branch). Every change targeting `main` must enter through a PR and satisfy the applicable exact-Head checks and review gates.

A merge whose target is any non-`main` branch does **not** require a PR. This includes child/work → Owner primary, ordinary work → Owner primary, and Owner primary → another non-`main` branch. The responsible Owner may integrate directly after the required scope, test, evidence, safety and authority checks; record material results in the existing Work Item/Issue. Do not create a PR solely to represent an Owner-internal merge.

This exception must not be used to bypass the `main` PR gate indirectly. If the intended integration target is `main`, open a PR targeting `main` from the source branch and do not route the change through a non-`main` branch to evade review.

只有合并目标为 `main` 时才必须创建 PR，且不受来源分支类型限制（Owner 主分支、子/工作分支、研究分支或恢复分支均适用）。所有目标为 `main` 的变更都必须通过 PR 集成，并满足适用的精确 Head 检查和审查门禁。

合并目标为任何非 `main` 分支时，**不需要 PR**。包括子/工作分支 → Owner 主分支、普通工作分支 → Owner 主分支，以及 Owner 主分支 → 其他非 `main` 分支。责任 Owner 可在完成必要的范围、测试、证据、安全和权威检查后直接集成，并将重要结果记录到已有 Work Item/Issue。不得仅为表示 Owner 内部合并而创建 PR。

此例外不得用于间接绕过 `main` 的 PR 门禁。如果预期集成目标是 `main`，应从来源分支创建目标为 `main` 的 PR，不得先绕经非 `main` 分支规避审查。

## 4. Exact-Head verification gate / 精确 Head 验证门禁

A PR is merge-eligible only when all applicable checks and reviews refer to its current exact Head SHA. Before merge, the Integration Owner MUST refresh and record:

- PR state, base branch and current base SHA.
- Exact current Head SHA and mergeability/conflict state.
- Every applicable required check name, conclusion and workflow/run URL for that exact Head.
- Independent review/approval required by risk and ownership; approval must apply to the current Head.
- Unresolved review conversations and material findings.
- Bilingual manifest/parity result where GOV-DOC-001 applies.
- Dependency PRs and their actual merge states.

PR 只有在所有适用检查和审查均针对当前准确 Head SHA 时才具备合并资格。合并前，集成 Owner 必须刷新并记录：PR 状态、目标分支及 Base SHA、当前 Head SHA、冲突/可合并状态、针对该 Head 的检查名称/结论/运行链接、按风险和 Owner 要求取得的独立审批、未解决讨论、双语清单/一致性结果及依赖 PR 的真实合并状态。

A check on an earlier Head, a green check on another PR, a branch-level success unrelated to the current Head, or a locally asserted result is not a substitute. A missing, pending, skipped or failed applicable check is NOT PASS. If a new commit changes the Head, the evidence must be refreshed.

旧 Head 的检查、其他 PR 的绿色检查、与当前 Head 无关的分支成功状态或本地口头声明均不可替代。缺失、待定、跳过或失败的适用检查均不算 PASS。Head 一旦变化，必须重新取得证据。

## 5. Independent review and Owner authority / 独立审查与 Owner 权威

For changes affecting security, identity, authorization, Forget, lifecycle, canonical persistence, recovery, cross-owner contracts or production operations, require a reviewer independent of the author and the implementing session. Obtain explicit approval from each affected authority Owner when the change modifies or accepts that Owner's normative contract.

涉及安全、身份、授权、Forget、生命周期、规范持久化、恢复、跨 Owner 契约或生产运维的变更，必须由独立于作者和实现会话的审查者审查。若变更修改或验收某 Owner 的规范契约，必须取得对应 Owner 的明确批准。

A COMMENT review is technical commentary, not an APPROVE review. **Independence is a property of the reviewing session, not of the GitHub account that carries it.** A review is independent when it is performed by a session that did not author the change and did not implement it, and that reaches its conclusion from the artifacts rather than from the author's account of them. Separate sessions may share one GitHub identity; the identity is the carrier, and independence is decided by whether the context is shared, not by whether the account differs. Where the platform enforces required approvals, GitHub additionally forbids approving one's own pull request; that is a platform constraint on the carrier and does not raise the independence bar above the session level. **AI role simulation inside the authoring session is not independent review**, because the reviewer and the author share one context and one incentive; a separate session that does not share that context is. Record exceptions explicitly; do not silently waive the requirement.

COMMENT 是技术评论，不是 APPROVE。**独立性是审查会话的属性，不是承载它的 GitHub 账号的属性。** 当一次审查由未撰写、未实现该变更的会话执行，且其结论来自产物本身而非作者对产物的陈述时，该审查即为独立。多个会话可以共用一个 GitHub 身份；身份是载体，独立性由上下文是否共享决定，而不由账号是否相异决定。平台强制审批时，GitHub 另禁止批准自己的 PR；那是施加于载体的平台约束，不把独立性的门槛抬到会话之上。**在撰写会话内部做 AI 角色模拟不构成独立审查**，因为审查者与作者共享同一上下文与同一激励；不共享该上下文的另一会话构成独立审查。任何例外都必须显式记录，不得默默豁免。

**A REQ-level risk assessment must be signed by a session independent of the work it assesses.** A REQ-level risk assessment — risk map, root-cause classification, priority, acceptance criteria — must state all four of the following, and is PARTIAL if any one is missing. (1) **Role**: `assessment_owner` must be named, on the session-level criterion in §5 — it neither wrote nor implemented the assessed object, and its conclusions come from the artifacts rather than from the author's account. This role may be the same person as `accountable_owner`, but must be a different session from `implementing_ai_session`. (2) **Isolation**: that session must not be the `implementing_ai_session` of any related work item; AI role simulation inside one session is not an independent assessment, per §5 above. The manifest must carry `sponsor`, `accountable_owner` and `implementing_ai_session` at the same time, each of them either at top level or inside the `session_evidence` entries and never in both places; `sponsor` and `accountable_owner` may identify the same principal, but `accountable_owner` and `implementing_ai_session` must identify different principals, and textual differences between their values do not establish that distinction, which is determined by principal identity. (3) **Signature**: the output must carry `assessor`, `assessed_version` (full 40-character commit) and `evidence_baseline`; a baseline may not be signed after the fact, and an assessment that cannot name one is unsigned. Once a later commit changes the version a signature points at, the assessment must be re-signed or marked with its applicability boundary. (4) **Accountability**: when reproducible evidence overturns a conclusion, responsibility rests with the named `assessment_owner` and not with the session that found the defect; an overturned assessment is not rewritten, only appended to with a replacement record, per the history-preservation principle in §4.1 Rule L1. "Overturned" is decided by a reproducible command or by measured data, not by a difference of opinion. Exceptions follow the closing sentence of §5 and are recorded explicitly; **this paragraph is exemptible only by an exception record that names this paragraph, and an exception that names §5 or reviewer independence in general does not cover it.**

**风险评估必须由独立会话署名。** REQ 级风险评估（风险地图、根因分类、优先级、验收判据）须写明以下四项，缺一即判 PARTIAL：
(1) **角色** —— `assessment_owner` 必须具名，适用 §5 的会话级口径：既未撰写也未实现被评估对象，结论取自产物本身而非作者陈述。该角色与 `accountable_owner` 可同一人，但与 `implementing_ai_session` 必须不同。
(2) **隔离约束** —— 该会话不得是任何相关工作项的 `implementing_ai_session`；同会话内角色扮演自评按 §5 原文不构成独立评估。manifest 必须同时携带 `sponsor`、`accountable_owner` 和 `implementing_ai_session` 三个字段，每个字段或位于顶层、或位于 `session_evidence` 条目内，不得两处并存；`sponsor` 与 `accountable_owner` 可以指向同一主体，但 `accountable_owner` 与 `implementing_ai_session` 必须指向不同主体，且字段值的字符串不同不构成主体独立性的证据，主体独立性必须按主体身份判定。
(3) **署名** —— 产出须带 `assessor`、`assessed_version`（完整 40 位 commit）与 `evidence_baseline`；基线不得事后补签，签不到即视为未署名。署名指向的版本一旦被后续提交改变，评估须重签或标注适用边界。
(4) **问责** —— 结论被可复现证据推翻时，责任归于署名的 `assessment_owner`，不归于发现缺陷的会话；被推翻的评估不得改写，只能追加替代记录（沿用 §4.1 Rule L1 历史保留原则）。“推翻”以可复现命令或实测数据为准，不以意见分歧为准。
例外按 §5 末句显式记录，不得默默豁免；**本段只能由明确指名本段的例外记录豁免，泛指 §5 或审查独立性的例外不覆盖本段。**

## 6. Merge decision and immediate integration / 合并决策与及时集成

Use exactly one of these dispositions:

- MERGE: exact-Head checks passed, required independent approvals exist, no unresolved blocking finding, dependencies are satisfied, and the PR is mergeable.
- HOLD: evidence/check/review/dependency is missing or pending; identify the exact missing item and owner.
- REMEDIATE: a concrete defect exists; update the same PR where scope remains coherent, otherwise create one linked follow-up Work Item.
- SUPERSEDED: another merged artifact fully replaces this PR; cite the replacement and preserve unique evidence before closing unmerged.
- REJECT: the proposal is invalid or conflicts with accepted authority; record the rationale.

只允许使用以下处置状态：

- MERGE：精确 Head 检查通过、必需独立审批齐全、无未解决阻断发现、依赖满足且 PR 可合并。
- HOLD：证据/检查/审查/依赖缺失或待定；必须指出具体缺项和责任人。
- REMEDIATE：存在明确缺陷；范围一致时在原 PR 修复，否则创建一个关联的后续 Work Item。
- SUPERSEDED：另一已合并产物完整替代本 PR；关闭未合并 PR 前必须引用替代项并保留独有证据。
- REJECT：提案无效或与已接受权威冲突；记录理由。

Once a PR meets MERGE criteria, integrate it promptly; do not leave verified, independent, conflict-free work idle merely to accumulate more review cycles. Use the repository's permitted merge method and an expected Head SHA. After merge, read back the target branch and record the actual merge commit SHA.

PR 满足 MERGE 条件后应及时合入，不得为了堆积审查轮次而搁置已验证、独立且无冲突的工作。使用仓库允许的合并方式并传入预期 Head SHA。合并后必须从目标分支回读，并记录真实 merge commit SHA。

When GOV-DOC-001 applies, `BILINGUAL-MANIFEST: COMPLETE` is a **structural-completeness declaration only** — the automated gate verifies paired paths and metadata, not semantic parity across languages. Semantic parity remains an independent reviewer responsibility (§5). A PR declaring `BILINGUAL-MANIFEST: COMPLETE` MUST provide exactly one line-anchored declaration together with concrete, non-placeholder `- Semantic parity reviewed by:` and `- Pairs covered:` attribution lines (at most one value per attribution field).

适用 GOV-DOC-001 时，`BILINGUAL-MANIFEST: COMPLETE` **仅代表结构完整性声明**——自动化门禁只核验成对路径与元数据，不证明双语语义等价。双语语义一致性仍属独立审查者职责（见 §5）。声明 `BILINGUAL-MANIFEST: COMPLETE` 的 PR 必须提供唯一一条行级声明，并附带具体、非占位符的 `- Semantic parity reviewed by:` 与 `- Pairs covered:` 归因行（每个归因字段最多出现一次）。

### 6.1 Review disposition lock / 审查处置锁

A pull request MUST NOT be merged while any formal review is in `REQUEST_CHANGES` state, or while any material blocking review finding remains unresolved and unverified.

当任一正式审查处于 `REQUEST_CHANGES` 状态，或任一实质阻断性审查发现仍未解决且未验证时，PR **不得**合并。

When a formal `REQUEST_CHANGES` review or an authorized blocking disposition is recorded:

1. The PR disposition MUST become `HOLD`.
2. Every blocking finding MUST have an explicit recorded disposition.
3. A finding requiring correction MUST NOT be considered resolved merely because a new commit was pushed, a comment says "fixed", or CI passes.
4. Resolution MUST identify the corrective commit and relevant verification evidence on the current exact Head.
5. The reviewer MUST re-check the corrected exact Head and confirm resolution, unless the authorized acceptance authority explicitly records a permitted risk acceptance.
6. Immediately before merging, the merge authority MUST verify the current Head, review state, unresolved findings, required checks, and dependencies.

记录到正式 `REQUEST_CHANGES` 审查或经授权的阻断处置后：

1. PR 处置状态必须改为 `HOLD`。
2. 每一项阻断性发现必须有明确记录在案的处置。
3. 需要修正的发现，不得仅因推送了新提交、评论声称"已修复"或 CI 通过就视为已解决。
4. 解决记录必须指明修正提交，以及在**当前精确 Head** 上的相关验证证据。
5. 审查方必须复核修正后的精确 Head 并确认解决；除非经授权的验收权威明确记录了允许的风险接受。
6. 合并前一刻，合并权威必须核对当前 Head、审查状态、未解决发现、必需检查与依赖。

An active `REQUEST_CHANGES` review MUST block merging. An unresolved material blocking finding MUST also block merging, even if no formal `REQUEST_CHANGES` review was submitted.

处于活动状态的 `REQUEST_CHANGES` 审查必须阻断合并。即使未提交正式 `REQUEST_CHANGES` 审查，未解决的实质阻断性发现同样必须阻断合并。

Any exception requires an explicit decision by the authorized acceptance authority, recording the finding, rationale, accepted risk, scope, and decision evidence. Such an exception MUST NOT override mandatory security, domain-owner, or release-authority approval.

任何例外均需经授权的验收权威明确裁定，并记录该发现、理由、接受的风险、范围与决策证据。此类例外不得覆盖强制性的安全、领域负责人或发布权威审批。

This is a process requirement. It MUST NOT be described as a platform-enforced merge block unless the repository's live GitHub configuration has been verified to enforce it (see §7).

本条为流程要求。除非仓库的实时 GitHub 配置经核实确实强制执行，否则不得表述为平台强制的合并阻断（见 §7）。

#### 6.1.1 What does not trigger the lock / 不触发处置锁的情形

Ordinary discussion comments, non-blocking suggestions, and review comments that do not assert a material blocking finding do not lock the PR. The lock attaches only to a formal `REQUEST_CHANGES` review, or to a material blocking finding / `HOLD` disposition explicitly recorded by a reviewer with that authority. Without this boundary, routine commentary could hold a PR open indefinitely.

普通讨论评论、非阻断性建议，以及未主张实质阻断性发现的审查评论，均不触发该锁。该锁仅附着于正式 `REQUEST_CHANGES` 审查，或由具备该权限的审查方明确记录的实质阻断性发现 / `HOLD` 处置。缺少这一边界，日常评论即可无限期锁住 PR。

#### 6.1.2 Origin / 来源

This clause exists because a review disposition and a merge happened 27 seconds apart, with the correction landing on an already-merged branch 18 minutes later and never reaching the target branch. The interval is the evidence, not the rule: the rule exists because the review disposition state and the merge permission had no enforced relationship. See `GOV-NC-2026-11-20-MERGE-AFTER-RULING-003` §13 for the instance record.

本条的由来：一次审查处置与一次合并相隔 27 秒，修正 18 分钟后落在已合并分支上，从未进入目标分支。时间间隔是证据而非规则本身：规则之所以存在，是因为审查处置状态与合并权限之间缺少强制关系。实例记录见 `GOV-NC-2026-11-20-MERGE-AFTER-RULING-003` §13。

#### 6.1.3 Re-review of Corrective Commits and the Final Head / 修正提交与最终 Head 的重新审查

When one or more corrective commits are pushed to address a blocking finding, a review disposition issued against the previous Head MUST NOT automatically be treated as review or approval of the new Head.

An authorized reviewer MUST inspect the final exact Head proposed for merge. The re-review MUST confirm all of the following:

1. Whether every previously recorded blocking finding has been resolved on that Head;
2. Whether the corrective commits, individually and in combination with the pre-existing changes, introduce any new material issue;
3. Whether the final Head continues to satisfy all applicable architecture, governance, security, testing, and other mandatory requirements.

Even when a corrective commit addresses only one known finding, the reviewer MUST NOT limit the re-review to that finding's local diff while ignoring the complete change set of the final Head.

Any subsequent commit that changes the Head after the re-review invalidates the re-review conclusion for the previous Head; the final Head MUST be checked again before merge. Passing CI, an author statement that the issue has been fixed, or approval of an earlier Head cannot substitute for this re-review.

每当为解决阻断性发现而推送一个或多个修正提交时，先前针对旧 Head 的审查结论不得自动视为对新 Head 的审查或批准。

有权审查者 MUST 检查合并候选的最终精确 Head。该复核 MUST 同时确认：

1. 此前记录的每一项阻断性发现是否已在该 Head 上得到解决；
2. 修正提交及其与原有变更的组合是否引入新的实质性问题；
3. 最终 Head 是否仍满足适用的架构、治理、安全、测试及其他强制要求。

即使修正提交只针对一个已知 finding，审查方也不得将复核范围限制为该 finding 的局部差异，而忽略最终 Head 的完整变更集合。

任何在复核后再次改变 Head 的提交，均使此前针对旧 Head 的复核结论失效；合并前必须重新核对最终 Head。CI 通过、作者声明修复完成或旧 Head 已获批准，均不能替代该复核。

A review and its associated CI results apply only to the exact merge candidate that was checked. If the base branch advances after review or validation, the resulting base-and-Head combination MUST be revalidated against all applicable required checks before merge. A passing result for the PR Head against an earlier base, and a passing result for the earlier base by itself, do not establish that their later combination is valid. If the merge candidate changes after this revalidation, the affected checks MUST be rerun before merge. Where the changed candidate affects the reviewed content or its material context, the independent review MUST also be renewed.

审查及其关联 CI 结果仅适用于实际接受检查的精确合并候选版本。若审查或验证后 base 分支前进，则在合并前 MUST 针对由更新后的 base 与 PR Head 组成的合并候选版本，重新运行所有适用的必需检查。PR Head 相对于较早 base 的通过结果，以及较早 base 自身的通过结果，均不能证明两者之后的组合仍然有效。若该次重新验证后合并候选版本再次发生变化，则合并前 MUST 重新运行受影响的检查。若候选版本变化影响已审查的内容或其重要上下文，还 MUST 重新进行独立审查。

## 7. Platform enforcement is separate from process policy / 平台强制执行与流程规范分离

This document defines the required process. It does NOT claim that GitHub enforces the whole process: these controls are effective only when the repository has actually configured supported branch protection or rulesets and the live API confirms enforcement. Which halves are and are not enforced here is stated separately at the end of this section, as a measurement with a date.

本文定义流程要求，但**不声称 GitHub 已经强制执行全部要求**：这些控制只有在仓库实际配置了受支持的分支保护或 Rulesets，且实时 API 确认已启用时才有效。本仓库中哪些已强制、哪些未强制，作为带日期的实测结果分别列于本节末尾。

If the current GitHub plan/visibility does not support required controls for this repository, record the limitation as BLOCKED and escalate to the repository administrator to select a genuinely enforceable plan/configuration. Do not treat PR templates, workflow annotations, labels, comments or AI self-review as a hard merge gate. Do not make the repository public as a workaround without an explicit security/privacy decision.

如果当前 GitHub 套餐/可见性不支持本仓库所需的控制，必须记录为 BLOCKED，并升级给仓库管理员选择真正可强制执行的套餐/配置。PR 模板、Workflow 注释、Label、评论或 AI 自审均不得冒充硬合并门禁。未经明确安全/隐私决策，不得通过公开仓库来规避限制。

**Measured platform state, `2026-11-25`, from `GET /repos/oahcom/AiMemoryBrainArchitecture` and `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` (HTTP 200).** This is a dated measurement, not a standing assertion; re-read it before relying on it. The repository reports `private: false`, `visibility: public`, so the plan/visibility limitation above is moot here and is not available as a ground for BLOCKED.

- **Status checks — enforced, and the pure-architecture set is exactly three gates.** Under the pure-architecture target state (`2026-12-13`, `GATE-GOV-RT-01`), the declared required status checks are `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, and `Test reachability` — exactly the three declared in the fenced block below — with `enforce_admins: {enabled: true}`, `allow_force_pushes: {enabled: false}`, and `allow_deletions: {enabled: false}`. `strict` is **false** in the earlier `2026-12-01` measurement (see §11 for `main` release-train protection): a required check that fails or is absent on the exact Head cannot merge through the normal path. Every declared context is produced by a workflow in this tree: `BMCP conformance suite (hard gate)` (`gates.yml`) carries the protocol-index step that `gates.yml` previously published as `BMCP protocol index (hard gate)`, `GOV-DOC-001 structural checks` is produced by `bilingual-docs.yml`, and `Test reachability` is produced by `repository-hygiene.yml`. `Protection fingerprint` stays a documented non-required post-merge detector. The earlier `2026-12-01` / `2026-12-03` / `2026-12-04` readings (which reported four and then six contexts including the now-retired Rust-only workflows) are dated historical observations of superseded configurations, just like the earlier counts of twelve, sixteen, nineteen, twenty, twenty-one, twenty-two, and twenty-three, kept for history and never a statement about the present three-gate pure-architecture set. The `2026-12-01` AID-2026-600 record named `GOV-DOC-002 metadata checks` instead of `GOV-DOC-001 structural checks`; the platform has always required the latter, so that record is corrected here rather than kept as a second name for the same gate.

<!-- declared-check-contexts: read by scripts/check_declared_check_contexts.py -->
```text
BMCP conformance suite (hard gate)
GOV-DOC-001 structural checks
Test reachability
```

- **Pull-request reviews — not enforced.** `required_pull_request_reviews` is absent from the protection payload (the key is not present, not `null`). This is not an unset flag waiting to be flipped: the repository has one write identity, so `author == merger == approver` at the account layer, and requiring an approving review would deadlock every PR. `required_conversation_resolution` is also `{enabled: false}`. No PR body, workflow comment, label or AI self-review may be read as a review gate this repository does not have; §6.1 remains a process requirement only.
- **The deliberately-failing-head experiment — passed, `2026-11-25`, and the result is dated for a reason.** Pull request #1038 added one always-failing `#[test]` at head `b5cf4f25`, `cargo fmt --all -- --check` still exited 0, and the required `rust-workspace-test` failed with check run `138943464904`. The merge was attempted through the API rather than read off a page: `PUT /repos/oahcom/AiMemoryBrainArchitecture/pulls/1038/merge` returned `405 Required status check "rust-workspace-test" is failing`. Immediately before that attempt the same payload reported `mergeable: true` with `mergeable_state: blocked` — the boolean is a cache that does not include check outcomes, so a merge gated on it would have concluded this head was mergeable. The pull request was closed unmerged and the branch kept so the run stays reachable. What this proves is the normal path on this date with this payload; it does NOT prove that a bypass route, a renamed job or a later payload behaves the same, and it MUST be re-run after any material change to the protection configuration or to the workflows that produce these contexts.

The count rose from twelve to sixteen between the `2026-11-24` and `2026-11-25` readings, and the two increments have different standing. `Session Evidence`, `Session Evidence self-test (base)` and `Session Evidence self-test (head)` were required by the session-evidence rollout before this measurement; this document previously understated the set. `rust-workspace-test` was added last, and only after #1027 removed the `pull_request.paths` filter from its workflow: a required context that is never scheduled is permanently absent, not pending, so requiring it first would have blocked every pull request that does not touch `crates/**`. The ordering is a condition of correctness, not a preference. **A grant exists, and no work item records having executed it.** `AID-2026-055` carries `required_check_change: "USER-PRINCIPAL-DELEGATED (limited to adding the session-attestation context to required_status_checks.contexts; removing or weakening an existing context is NOT granted)"` — singular — and its `AC1` requires the raw before/after payload. That work item is `status: DISPATCHED` with `implementation.status: NOT_STARTED` and `pull_request: PENDING`, so it did not perform the write it was authorised to perform; it records the three contexts as already present at its own `2026-11-25T02:52Z` measurement. `AID-2026-059`, which implemented the gate, records `required_context_change: NOT_GRANTED` and says in its title that it does not add the check to required contexts. So the three contexts are on the payload, the one scope that could authorise adding them is unexecuted, and no record in this tree says who executed it. This paragraph records a state that exists, not a grant that was carried out. **The authorisation gap is now closed by decision, not by discovery.** An Owner-proxy ratification in Issue #1029 (comment `7153866597`, `2026-11-25T05:32Z`) authorises `Session Evidence`, `Session Evidence self-test (base)` and `Session Evidence self-test (head)` as required contexts from the enforcement window it identifies, superseding `AID-2026-059`'s `NOT_GRANTED` for those three and for no others. The ratification says what it does not claim, and this document repeats it rather than widening it: it ratifies the **state**, not an act, so it does not name who enabled them and does not assert anyone was authorised to; it is **not retroactive**, so merges made while the gate was not required stay merged; and it **does not change branch protection**. `AID-2026-059`'s manifest now carries `GRANTED` with the superseded `NOT_GRANTED` text preserved inside the same field, because the work item still did not touch branch protection — those are two different sentences.
**`2026-11-25` 实测平台状态**，取自 `GET /repos/oahcom/AiMemoryBrainArchitecture` 与 `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`（HTTP 200）。这是带日期的实测，不是常驻断言；依赖前须重新读取。仓库报告 `private: false`、`visibility: public`，因此上文的套餐/可见性限制在本仓库不成立，不可作为 BLOCKED 的依据。


- **状态检查——已强制，且纯架构集合恰为三条。** 在纯架构目标态（`2026-12-13`，`GATE-GOV-RT-01`）下，声明的必需状态检查为 `BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks` 和 `Test reachability`，即上方围栏块声明的三条；另有 `enforce_admins: {enabled: true}`、`allow_force_pushes: {enabled: false}`、`allow_deletions: {enabled: false}`。在早期 `2026-12-01` 实测中 `strict` 为 **false**（`main` 发布列车保护见 §11）：在准确 Head 上失败或缺失的必需检查无法经正常路径合并。全部声明项均由本仓库中的 workflow 产出：`BMCP conformance suite (hard gate)`（`gates.yml`）承载 `gates.yml` 曾以 `BMCP protocol index (hard gate)` 名义发布的 protocol-index 步骤，`GOV-DOC-001 structural checks` 由 `bilingual-docs.yml` 产出，`Test reachability` 由 `repository-hygiene.yml` 产出。`Protection fingerprint` 仍为已记录的非必需合并后探测器。此前 `2026-12-01` / `2026-12-03` / `2026-12-04` 的实测（分别记录四条与含已退役纯 Rust 工作流的六条上下文）以及更早的上下文数量（十二、十六、十九、二十、二十一、二十二、二十三）均为已被取代配置的带日期历史观测，仅作历史保留，不构成对当前纯架构三条集合的陈述。`2026-12-01` 的 AID-2026-600 记录把这一条写成 `GOV-DOC-002 metadata checks`，而平台要求的始终是 `GOV-DOC-001 structural checks`，故此处纠正该记载，而不是把它当作同一门禁的第二个名字保留。
- **Pull Request 审查——未强制。** 保护载荷中不存在 `required_pull_request_reviews`（键缺失，不是 `null`）。这不是一个等待开启的开关：本仓库只有一个写入身份，即账号层面的 `作者 == 合并者 == 批准者`，强制批准审查会使每个 PR 死锁。`required_conversation_resolution` 同为 `{enabled: false}`。任何 PR 正文、Workflow 注释、Label 或 AI 自审都不得被读作本仓库并不存在的审查门禁；§6.1 仅为流程要求。
- **故意失败 Head 实验——已于 `2026-11-25` 通过，且结果必须带日期引用。** Pull Request #1038 在 Head `b5cf4f25` 加入一个恒定失败的 `#[test]`，`cargo fmt --all -- --check` 仍以 0 退出，必需的 `rust-workspace-test` 失败（check run `138943464904`）。合并不是看页面，而是实际经 API 发起：`PUT /repos/oahcom/AiMemoryBrainArchitecture/pulls/1038/merge` 返回 `405 Required status check "rust-workspace-test" is failing`。而在该次尝试之前，同一载荷报告 `mergeable: true`、`mergeable_state: blocked`——那个布尔字段是不含检查结果的缓存，以它作为合并依据会得出「本 Head 可合并」的错误结论。该 PR 已不合并关闭，分支保留以使这次运行仍可追溯。本条证明的是**当日、该载荷、正常路径**下的行为；它**不**证明绕过路径、改名后的 job 或后续载荷行为相同，保护配置或产出这些 context 的工作流发生实质变化后 MUST 重跑。
条数在 `2026-11-24` 与 `2026-11-25` 两次读取之间由十二升到十六，两次增量性质不同。`Session Evidence`、`Session Evidence self-test (base)`、`Session Evidence self-test (head)` 在本节先前那次实测之前就已由 session-evidence 上线过程设为必需，是本文件此前低报了必需集合。`rust-workspace-test` 最后加入，且只在 #1027 移除其工作流的 `pull_request.paths` 过滤之后加入：一条永不被调度的必需上下文是**永久缺失**而非「等待中」，因此先要求它会使每个不触达 `crates/**` 的 Pull Request 全部卡死。这个顺序是正确性条件，不是偏好。 **授权存在，但没有 Work Item 记录曾执行它。** `AID-2026-055` 带有 `required_check_change: "USER-PRINCIPAL-DELEGATED (limited to adding the session-attestation context to required_status_checks.contexts; removing or weakening an existing context is NOT granted)"`——是单数——且其 `AC1` 要求给出改动前后的原始载荷。该 Work Item 为 `status: DISPATCHED`、`implementation.status: NOT_STARTED`、`pull_request: PENDING`，即它没有执行自己被授权的那次写入；它在自身 `2026-11-25T02:52Z` 的实测里把这三个 context 记为**已经存在**。实现该门禁的 `AID-2026-059` 则写明 `required_context_change: NOT_GRANTED`，标题亦声明不把该检查加入必需上下文。因此：三个 context 已在载荷上，那条唯一能授权加入它们的许可范围尚未被执行，而本树中没有任何记录说明是谁执行的。本段记录的是**存在的状态**，不是**已履行的授权**。 **该授权缺口现由决议关闭，而非由发现关闭。** Issue #1029 的 Owner-proxy 追认裁定（评论 `7153866597`，`2026-11-25T05:32Z`）自其认定的生效窗口起，授权 `Session Evidence`、`Session Evidence self-test (base)`、`Session Evidence self-test (head)` 作为必需上下文，取代 `AID-2026-059` 的 `NOT_GRANTED`，仅限这三条。该裁定声明了它**不**主张什么，本文件照抄而不扩大：它追认的是**状态**而非某个动作，因此既未指明是谁启用的，也不主张该启用者获得过授权；它**不追溯**，故在门禁尚未被要求期间完成的合并保持合并；它**不改变分支保护**。`AID-2026-059` 的 manifest 现记为 `GRANTED`，并在同一字段内保留被取代的 `NOT_GRANTED` 原文——因为该 Work Item 确实没有触碰分支保护，这是两句不同的话。

Issue #134 carries this open question. The issue's state is not evidence of enforcement and is not a condition of this standard: a reader who needs the state reads the issue.

Issue #134 承载这一未决问题。Issue 的状态不构成强制执行的证据，也不构成本规范的条件：需要了解状态的读者应直接读取该 Issue。

## 8. Closeout and traceability / 结项与可追溯性

Every merged PR MUST leave a closeout record in its PR/Issue carrier and update the Work Items index when applicable. Closeout must distinguish repository merge from Owner acceptance, conformance, deployment and production readiness. Preserve failed historical checks and corrected claims; never rewrite history or relabel a failed run as passed.

每个已合并 PR 都必须在其 PR/Issue 载体中留下结项记录，并在适用时更新 Work Items 索引。结项必须区分仓库合并、Owner 验收、符合性、部署和生产就绪。保留历史失败检查和纠正记录；不得改写历史或将失败运行重新标记为通过。

## 9. Adoption and change control / 采用与变更控制

This standard is **ADOPTED** as a process policy, as recorded by Issue #130 comment #6962523529 after PR #144 merged. This adoption does not claim platform enforcement. Platform enforcement remains separately tracked by Issue #134.

Changes to this standard require a bilingual semantic-parity update and an exact-Head governance review. If the repository platform cannot enforce a required control, the limitation remains BLOCKED until an administrator establishes a genuinely enforceable configuration.

本规范已被采用为**流程治理规范**；Issue #130 comment #6962523529 在 PR #144 合并后记录了采用决定。该采用不代表 GitHub 平台已经强制执行。平台强制执行仍由 Issue #134 单独跟踪。

本规范的修改必须同步更新双语语义版本，并进行精确 Head 治理审查。如果仓库平台无法强制执行某项必需控制，则该控制继续保持 BLOCKED，直到管理员建立真正可强制执行的配置。


## 10. Enforcement and evidence addendum / 强制执行与证据补充

Version 1.1 implementation details are maintained in the paired [English enforcement and evidence addendum](../docs/en/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md) and [Chinese enforcement and evidence addendum](../docs/zh-CN/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md). The addendum specifies exact-Head CI and bilingual gates, independent approval, prompt-hash/session audit evidence, CANDIDATE-to-DECIDED evidence, administrator-only branch protection actions for Issue #134, Issue #130 operational coverage audit, and rollback/emergency correction. The addendum remains PROPOSED until its PR is reviewed and merged; this link does not imply platform enforcement.

Version 1.1 的执行细节见[英文强制执行与证据补充规范](../docs/en/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md)和[中文强制执行与证据补充规范](../docs/zh-CN/14-ai-development/PR-GOVERNANCE-001-ENFORCEMENT.md)。补充规范定义精确 Head CI 与双语门禁、独立审批、提示词哈希/会话审计证据、CANDIDATE 升级 DECIDED 的证据标准、Issue #134 仅管理员可执行的平台分支保护操作、Issue #130 运营覆盖审计以及回退/紧急纠正策略。补充规范在其 PR 经审查并合并前保持 PROPOSED；该链接不代表平台强制控制已经启用。


## 11. Production release-train governance (normative) / 生产发布列车治理（规范性）

**This section governs every change targeting `main` and supersedes any earlier description in this document that suggests direct manual/API merge or ordinary immediate integration to `main`.** The `main` branch is protected with `lock_branch: true`, `enforce_admins: true`, and `strict: true`. Direct manual or API merge to `main` is intentionally blocked (HTTP 405); no contributor, administrator, bot, or PR author may treat a green PR as permission to bypass the release train.

**本节适用于所有目标为 `main` 的变更，并优先于本文任何暗示可直接手动/API 合并或即时集成到 `main` 的早期描述。** `main` 分支保护配置为 `lock_branch: true`、`enforce_admins: true`、`strict: true`。直接手动或 API 合并到 `main` 会被有意阻止（HTTP 405）；任何贡献者、管理员、机器人或 PR 作者均不得将 PR 检查全绿视为绕过发布列车的许可。

The sole production promotion path is the daily `22:00 CST` (`UTC+08:00`) `aimba-release-train`, implemented by `scripts/ci/release_train.py`. It speculatively batch-merges eligible PRs onto `release/YYYY-MM-DD`, then requires all three exact-Head status checks, emitted by required-check app `app_id=15368`: `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, and `Test reachability`. Missing, pending, skipped, failed, stale-Head, or wrong-app checks are not PASS. On batch failure the train automatically runs `bisect_batch`, ejects the failing PR(s), and marks them `release-ejected`; ejection is not a merge or an approval.

唯一生产晋级路径是每日 `22:00 CST`（`UTC+08:00`）运行的 `aimba-release-train`，实现位于 `scripts/ci/release_train.py`。列车先将符合条件的 PR 试探性批量合并到 `release/YYYY-MM-DD`，随后要求由必需检查应用 `app_id=15368` 产出的三项精确 Head 状态检查全部通过：`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`Test reachability`。缺失、待定、跳过、失败、Head 过期或应用 ID 不符的检查均不算 PASS。批次失败时，列车自动运行 `bisect_batch`，剔除失败 PR，并标记 `release-ejected`；剔除不等于合并或批准。

Promotion then requires the Fail-Closed cold-start approval gate in `scripts/ci/release_approval.py`: every impacted Module Owner B–I (including Security/Governance Owner I when its bilateral triggers apply) must independently return `APPROVE` for the exact release SHA, followed by Chief Release Owner A's independent cold-start `APPROVE`. Owner approvals must be SHA-bound and use distinct durable sessions; a rejection, missing approval, duplicate session, or SHA mismatch blocks promotion. Only after this gate passes may the train fast-forward `main` and create the `vYYYY.MM.DD` tag and corresponding GitHub Release.

通过检查后，还必须通过 `scripts/ci/release_approval.py` 中 Fail-Closed 的冷启动批准门禁：所有受影响的模块 Owner B–I（包括双边触发条件适用时的安全与治理 Owner I）必须针对准确的 release SHA 独立给出 `APPROVE`，随后由 Chief Release Owner A 以独立冷启动会话给出 `APPROVE`。Owner 批准必须绑定 SHA、使用彼此不同且可持久验证的会话；任何拒绝、缺失批准、会话重复或 SHA 不匹配都会阻止晋级。只有该门禁通过后，列车才可将 `main` 快进至发布提交，并创建 `vYYYY.MM.DD` 标签及对应 GitHub Release。

**PR admission is independently Fail-Closed.** Before a PR can enter the train, its comments must contain a machine-verifiable `AIMBA_REVIEW_EVIDENCE` marker bound to the current exact `head_sha`. The evidence must prove three strictly distinct durable `so-mcp` sessions: one worker and two cold-start reviewers. Both reviewer prompts must be bound to that Head SHA; each reviewer must have a distinct durable `reply_sha256` and a Fail-Closed `Final Verdict: APPROVE`. The verdict must be `APPROVE_2X`. Missing, malformed, stale, duplicated, non-durable, or non-APPROVE evidence excludes the PR; GitHub account-name differences alone do not establish session independence. The canonical marker shape is:

**PR 准入另行执行 Fail-Closed。** PR 进入列车前，其评论必须包含绑定当前准确 `head_sha` 的机器可验证 `AIMBA_REVIEW_EVIDENCE` 标记。证据必须证明三个严格不同且可持久验证的 `so-mcp` 会话：一个 worker 和两个冷启动 reviewer。两个 reviewer 的提示词都必须绑定该 Head SHA；每个 reviewer 都必须具有各自不同且可持久验证的 `reply_sha256`，并给出 Fail-Closed 的 `Final Verdict: APPROVE`。最终 verdict 必须为 `APPROVE_2X`。缺失、格式错误、过期、重复、不可持久验证或非 APPROVE 的证据均使 PR 不具备准入资格；仅 GitHub 账号名称不同不能证明会话独立。规范标记形状如下：

```html
<!-- AIMBA_REVIEW_EVIDENCE: {"head_sha":"<full-40-char-SHA>","worker_session":"<worker-session-UUID>","reviewer_1":"<reviewer-1-session-UUID>","reviewer_2":"<reviewer-2-session-UUID>","verdict":"APPROVE_2X","reviewer_1_prompt_sha256":"<sha256>","reviewer_2_prompt_sha256":"<sha256>","reviewer_1_reply_sha256":"<sha256>","reviewer_2_reply_sha256":"<sha256>","reviewer_1_reply":"<exact raw reviewer 1 reply>","reviewer_2_reply":"<exact raw reviewer 2 reply>"} -->
```

No PR is merged directly to `main`, including by an administrator or automation outside the release-train promotion transaction. Contributors must keep work on PR branches and treat `release-ejected` as a blocking disposition requiring remediation and fresh evidence. The release-train scripts and their machine-checked contracts are authoritative implementation references; this section is the contributor-facing normative rule.

任何 PR 均不得直接合并到 `main`，管理员或发布列车晋级事务之外的自动化也不例外。贡献者必须将工作保留在 PR 分支上，并将 `release-ejected` 视为阻断处置，完成修复并重新提供证据后方可重新准入。发布列车脚本及其机器检查契约是权威实现依据；本节是面向贡献者的规范规则。

### 11.1 Release-branch iron rules / 发布分支三条铁律

The following three normative iron rules govern `release/YYYY-MM-DD` and Owner A–I branch lifecycle across all contributors and automation:

1. **No pre-creation or use of next-day/future release branches:** Never pre-create, check out, or target a `release/YYYY-MM-DD` branch dated later than the current `CST` (`UTC+08:00`) calendar date (`release/YYYY-MM-DD+1` or later).
2. **Same-day release promotion to `main`, with a one-day active-release rollover (stale defect-carryover exception):** A same-day `release/YYYY-MM-DD` branch may be promoted into `main`. The remotely verified active release branch dated exactly one CST calendar day earlier may also be promoted during the midnight rollover window, while the next day's release branch has not yet appeared. This rollover exception is valid only while the remote active branch is no more than one CST calendar day old. An active release older than one CST calendar day is expired and MUST NOT authorize release-base admission or active-release promotion; when no valid active release can be confirmed, the guard MUST fail closed. The separate narrow exception for an older `release/YYYY-MM-DD` branch with unresolved defects that must be carried over into `main` remains available, but MUST be explicitly declared via the `allow-stale-release-carryover` label or a non-empty `STALE_RELEASE_CARRYOVER_REASON: <reason>` line in the PR body.
3. **Privileged creation of `release/*` and Owner A–I branches:** Creating `release/*` branches and Owner A–I branches is restricted exclusively to `sudo`/administrator privileges; creating them under ordinary `ubuntu` user privileges is strictly prohibited.

以下三条规范性铁律约束所有贡献者与自动化流程对 `release/YYYY-MM-DD` 及 A–I 主理人分支的生命周期操作：

1. **严禁提前创建或使用次日/未来发布分支：** 严禁提前创建、检出或作为 PR 目标使用日期晚于当前 `CST`（`UTC+08:00`）日历日的 `release/YYYY-MM-DD` 分支（即 `release/YYYY-MM-DD+1` 及更晚日期）。
2. **当天发布分支晋级 `main`，允许最多一个 CST 日的活跃分支跨午夜延续（旧 `release` 未解缺陷收尾例外）：** 当天的 `release/YYYY-MM-DD` 分支可以晋级至 `main`。在跨午夜窗口内，若次日 release 分支尚未出现，前一 CST 日的分支只有在经远端验证为 active release 且日期年龄不超过一个 CST 日时，才允许继续晋级至 `main`。该跨午夜例外仅在远端 active 分支不超过一个 CST 日时有效。超过一个 CST 日的 active release 已过期，不得授权 release base 准入或 active-release 晋级；无法确认有效 active release 时，守卫必须 fail-closed 阻断。针对存在未解决缺陷、确需收尾合入 `main` 的更早日期 `release/YYYY-MM-DD` 分支，仍保留独立的窄范围例外，但必须通过 `allow-stale-release-carryover` 标签或在 PR 正文显式填写非空 `STALE_RELEASE_CARRYOVER_REASON: <原因>` 声明放行。
3. **`release/*` 与 A–I 主理人分支仅限特权创建：** `release/*` 分支与 A–I 主理人分支只能使用 `sudo`/管理员特权创建，严禁使用普通 `ubuntu` 权限创建。

**Enforcement boundary:** Rules 1 and 2 are enforced fail-closed by `scripts/ci/check_pr_base_release_guard.py`, invoked for PR events by `.github/workflows/pr-base-release-guard.yml`. Rule 1 checks release-branch names and rejects invalid or future-dated `release/YYYY-MM-DD` refs before allowing the PR. A release base must match the remotely verified active release, whose maximum permitted age is one CST calendar day. This preserves the midnight rollover window without allowing an old release branch to remain active indefinitely. Rule 2 permits same-day release promotion and the explicitly bounded `head_ref == active` promotion compatibility, provided the active branch is remotely verified and no more than one CST calendar day old. An active release older than one CST calendar day is expired and cannot authorize release-base admission or active-release promotion; an expired or otherwise unconfirmed active release causes the applicable guard path to fail closed. The separate explicit unresolved-defect carryover exception remains available through the `allow-stale-release-carryover` label or a non-empty top-level `STALE_RELEASE_CARRYOVER_REASON: <reason>` declaration; Markdown code examples, indented code, and HTML comments do not count as declarations. Any `main`-base PR other than a compliant `release/YYYY-MM-DD -> main` release-train promotion (§11) or a compliant `hotfix/YYYY-MM-DD[-suffix] -> main` emergency hotfix (§11.2) is blocked fail-closed (the `allow-main-base` label exception is no longer accepted), including when no active release can be verified. Rule 3 remains a host/repository-authorization boundary (requiring managed workstation `sudo` isolation and server-side GitHub ref-creation controls); it is not claimed to be enforceable solely by the PR guard workflow.

**强制执行边界：** 第 1、2 条由 `scripts/ci/check_pr_base_release_guard.py` 执行 fail-closed 机检，并由 `.github/workflows/pr-base-release-guard.yml` 在 PR 事件中调用。第 1 条校验 release 分支命名，拒绝非法或未来日期的 `release/YYYY-MM-DD` ref。release base 必须与经远端验证的 active release 一致，其最大允许日期年龄为一个 CST 日。该限制保留跨午夜 rollover 合法窗口，同时防止旧 release 无限期保持 active。第 2 条允许当天 release 晋级，以及明确保留的 `head_ref == active` 晋级兼容，但前提是 active 分支已经过远端验证且日期年龄不超过一个 CST 日。超过一个 CST 日的 active release 已过期，不得授权 release base 准入或 active-release 晋级；active 已过期或无法确认时，适用的守卫路径必须 fail-closed 阻断。针对未解决缺陷的独立显式 carryover 例外仍然保留，必须使用 `allow-stale-release-carryover` 标签或在顶层正文行填写非空 `STALE_RELEASE_CARRYOVER_REASON: <原因>`；Markdown 代码示例、缩进代码块及 HTML 注释均不构成有效声明。面向 `main` 的 PR 除合规 `release/YYYY-MM-DD -> main` 发布列车晋升（§11）与合规 `hotfix/YYYY-MM-DD[-suffix] -> main` 紧急热修（§11.2）外，一律 fail-closed 阻断（不再接受 `allow-main-base` 标签豁免），无法验证 active release 时亦然。第 3 条仍属于宿主机与仓库远端授权边界（依赖受管宿主机 `sudo` 权限隔离与 GitHub 服务端分支创建权限控制）；不声称仅靠 PR 守卫工作流即可单独强制执行。

### 11.2 Hotfix branch rules / 紧急热修分支规范

The following normative rules govern dedicated `hotfix/*` branches used for emergency fixes targeting `main`, preventing unpromoted commit smuggling and release-train patch-id drift:

1. **Strict naming and non-future CST date:** Dedicated hotfix branches MUST use `hotfix/YYYY-MM-DD[-suffix]` with a valid `CST` (`UTC+08:00`) calendar date not later than the current CST date, and MUST reside in the same repository (fork `hotfix/*` branches targeting `main` are blocked). Non-conforming or future-dated `hotfix/*` refs are rejected as both PR `head` and PR `base`.
2. **Clean `main` lineage with minimal linear commits (anti-smuggling):** Every `hotfix/* -> main` branch MUST be cut directly from the latest `main` and contain only the minimal necessary linear fix commit(s). Merge commits in `base..head` and any shared unpromoted ancestor commit reachable from a `release/YYYY-MM-DD` branch (not already on `main`) are strictly forbidden, because branching from or merging `release/*` smuggles unpromoted commits into `main` and causes patch-id mismatches (`merge_back_conflict_with_release_branch`). Single-commit cherry-picks onto a clean `main`-based `hotfix/*` branch remain permitted because they produce fresh commit SHAs without pulling in `release/*` ancestry.
3. **Immediate post-merge reconciliation to active `release/*`:** Immediately after a `hotfix/*` PR merges into `main`, operators or the release train MUST synchronize `main` back into the active `release/YYYY-MM-DD` branch so that the active release branch restores `behind_by == 0` and stays linearly aligned with `main`.

以下规范性规则约束用于 `main` 紧急修复的专门 `hotfix/*` 分支，防止未晋升提交走私与发布列车 patch-id 漂移：

1. **严格命名与禁止未来 CST 日期：** 专门热修分支必须使用 `hotfix/YYYY-MM-DD[-suffix]` 格式，包含合法且不晚于当前 `CST`（`UTC+08:00`）日历日的日期，且必须位于同仓（禁止来自 fork 的 `hotfix/*` 合入 `main`）。不合规或未来日期的 `hotfix/*` 分支作为 PR `head` 或 `base` 时均予以阻断。
2. **干净的 `main` 血缘与最小线性提交（防提交走私）：** 所有面向 `main` 的 `hotfix/*` 分支必须直接从最新 `main` 切出，且仅包含最小必要的线性修复提交。严禁 `base..head` 中出现合并提交（merge commit），也严禁携带任何来自 `release/YYYY-MM-DD` 分支且尚未晋升至 `main` 的共享祖先提交——基于分叉或领先 `main` 的 `release/*` 切出或合入历史会把未审校提交整包走私进 `main`，并导致 patch-id 失配与 `merge_back_conflict_with_release_branch`。在干净 `main` 基线上单独 `cherry-pick` 最小修复提交会生成新 SHA、不引入 `release/*` 祖先历史，仍可正常放行。
3. **合入 `main` 后第一时间回灌活跃 `release/*` 对账：** `hotfix/*` PR 合入 `main` 后，运维或发布列车必须在第一时间将 `main` 同步回当前活跃的 `release/YYYY-MM-DD` 分支，使活跃发布分支保持 `behind_by == 0` 并与 `main` 线性对齐。

**Enforcement boundary:** Rule 1 and the Git-topology portion of Rule 2 are enforced as a fail-closed hard gate by `scripts/ci/check_pr_base_release_guard.py` inside `.github/workflows/pr-gate.yml` for `hotfix/* -> main` and `-> hotfix/*` PRs (independently resolving live remote `refs/heads/main` and verifying both live-`main` and event `base_sha` ancestry, strictly linear `main..head` history with zero merge commits, zero unpromoted `release/*` shared ancestors, and failing closed with exit code 2 on missing/unverifiable Git objects or SHA metadata). The semantic scope portion of Rule 2—verifying that a linearly committed or cherry-picked `hotfix/*` branch actually contains "only the minimal necessary linear fix commit(s)" and does not copy unrelated changes by value without `release/*` Git ancestry—is **not** mechanically verifiable by the Git-topology guard script; it is enforced through independent human and dual-blind PR review (the §11 2x cold-start reviewers and accountable Owner/release-train review). Server-side `hotfix/*` branch creation, deletion, non-fast-forward, and linear-history protections are enforced by GitHub Ruleset `29419667` (`hotfix-branch-protection`), which includes a repository-admin bypass (`RepositoryRole` Admin, `bypass_mode: always`); restricting that admin bypass to privileged branch administration and legacy cleanup is a governance policy boundary rather than a technical ruleset restriction. Rule 3 (post-merge sync of `main` back into the active `release/*` branch) is an operational and release-train reconciliation responsibility outside the PR guard script.

**强制执行边界：** 第 1 条以及第 2 条中的 Git 拓扑校验部分由 `.github/workflows/pr-gate.yml` 中的 `scripts/ci/check_pr_base_release_guard.py` 对 `hotfix/* -> main` 及 `-> hotfix/*` PR 作为 fail-closed 硬门禁强制执行（独立解析远端实时 `refs/heads/main` 并同时校验实时 `main` 与事件 `base_sha` 祖先血缘、`main..head` 严格线性历史且零合并提交、零未晋升 `release/*` 共享祖先，并在缺失或无法校验 Git 对象/SHA 元数据时以退出码 2 阻断）。第 2 条中的语义变更范围部分——即确认线性提交或 `cherry-pick` 的 `hotfix/*` 分支确实“仅包含最小必要的线性修复提交”，未在无 `release/*` Git 祖先的前提下按值夹带无关改动——**无法**仅靠 Git 拓扑守卫脚本机检判定，属于独立人工与双盲审查（§11 规定的 2x 冷启动审查者及责任 Owner/发布列车审查）的强制审查边界。服务端对 `hotfix/*` 分支的创建、删除、非快进推送与线性历史保护由 GitHub Ruleset `29419667`（`hotfix-branch-protection`）强制执行，该规则集包含仓库管理员特权旁路（`RepositoryRole` Admin，`bypass_mode: always`），将该旁路限定于受控分支运维与历史清理属于治理策略边界而非规则集技术限制。第 3 条（合入 `main` 后同步回活跃 `release/*` 分支）属于 PR 守卫脚本之外的运维与发布列车对账职责。
