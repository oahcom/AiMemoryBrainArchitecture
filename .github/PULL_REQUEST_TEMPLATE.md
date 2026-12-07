# Pull Request / Pull Request 描述

# Release Train Admission / 发布列车准入（必读）

**EN:** `main` is locked (`lock_branch=true`, `enforce_admins=true`, `strict=true`); direct manual/API merges are blocked (HTTP 405). The sole promotion path is the daily 22:00 CST `aimba-release-train`: speculative batch on `release/YYYY-MM-DD`, six required exact-Head checks (`rust-workspace-test`, `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `rt-gates`, `crate-layering`, `Test reachability`; `app_id=15368`), automatic `bisect_batch` ejection (`release-ejected`), all impacted Module Owners B–I (with Security/Governance Owner I co-triggered when its bilateral triggers apply), plus Chief Release Owner A cold-start `APPROVE`, then fast-forward `main` and publish `vYYYY.MM.DD` tag/Release. **Do not request or attempt direct merge to `main`.**

**Mandatory development baseline / 强制开发基线:** All foundational requirements, routine development, fixes, and refactoring MUST branch from and rebase onto the latest active `release/YYYY-MM-DD`, and the PR base MUST be that same `release/*` branch. `main` is never the development baseline or default PR base; it advances only through the scheduled `aimba-release-train.service`. The sole exception is an emergency bootstrap/unblock fix for the release train itself, explicitly labeled `allow-main-base`.

**中文：** `main` 已锁定（`lock_branch=true`、`enforce_admins=true`、`strict=true`），禁止直接手动/API 合并（HTTP 405）。唯一晋级路径为每日 22:00 CST 的 `aimba-release-train`：试探性批量合并至 `release/YYYY-MM-DD`、六项精确 Head 必需检查（`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`rt-gates`、`crate-layering`、`Test reachability`；`app_id=15368`）、自动 `bisect_batch` 剔除失败 PR（`release-ejected`）、所有受影响的模块 Owner B–I（双边触发条件适用时共同触发 Security/Governance Owner I），以及 Chief Release Owner A 的冷启动 `APPROVE`，最后快进 `main` 并发布 `vYYYY.MM.DD` 标签/Release。**不得请求或尝试直接合并到 `main`。**

**强制开发基线：** 所有基础需求、日常开发、修复与重构，**必须基于当前最新活跃的 `release/YYYY-MM-DD` 分支创建分支并变基，PR 目标 base 必须是同一 `release/*` 分支**。`main` 绝不能作为开发基线或默认 PR base；它仅由定时运行的 `aimba-release-train.service` 自动晋级。唯一例外是紧急修复发布列车自身阻断的引导问题，并显式打标 `allow-main-base`。

**Admission evidence / 准入证据 checklist**
- [ ] Confirm the branch was created from and rebased onto the latest active `release/YYYY-MM-DD`, and the PR base is that same `release/*` branch; never use `main` by default. Exception only for an emergency release-train self-unblock explicitly labeled `allow-main-base`.
- [ ] Add a machine-verifiable `<!-- AIMBA_REVIEW_EVIDENCE: {"head_sha":"<full-40-char-SHA>","worker_session":"<worker-session-UUID>","reviewer_1":"<reviewer-1-session-UUID>","reviewer_2":"<reviewer-2-session-UUID>","verdict":"APPROVE_2X","reviewer_1_prompt_sha256":"<sha256>","reviewer_2_prompt_sha256":"<sha256>","reviewer_1_reply_sha256":"<sha256>","reviewer_2_reply_sha256":"<sha256>","reviewer_1_reply":"<exact raw reviewer 1 reply>","reviewer_2_reply":"<exact raw reviewer 2 reply>"} -->` comment bound to this exact Head.
- [ ] Three strictly distinct durable `so-mcp` sessions (1 worker + 2 cold-start reviewers); both reviewer prompts bind this Head SHA.
- [ ] Distinct durable reviewer `reply_sha256` values and Fail-Closed `Final Verdict: APPROVE` from each reviewer.
- [ ] Refresh evidence whenever Head SHA changes; missing, stale, duplicate, malformed or non-APPROVE evidence means NOT ADMITTED.

- [ ] 确认分支基于当前最新活跃的 `release/YYYY-MM-DD` 创建并已变基，且 PR base 为同一 `release/*` 分支；严禁默认使用 `main`。唯一例外是紧急解除发布列车自身阻断并显式打标 `allow-main-base`。
- [ ] 添加绑定本 PR 当前准确 Head 的机器可验证 `AIMBA_REVIEW_EVIDENCE` 评论（标记格式见上方英文示例）。
- [ ] 三个严格不同且可持久验证的 `so-mcp` 会话：1 个 worker + 2 个冷启动 reviewer；两个 reviewer 的提示词均绑定此 Head SHA。
- [ ] 两个 reviewer 各自具有不同且可持久验证的 `reply_sha256`，并分别给出 Fail-Closed 的 `Final Verdict: APPROVE`。
- [ ] Head SHA 变化后重新生成证据；缺失、过期、重复、格式错误或非 APPROVE 证据均表示不准入。

Implementation authority / 实现依据: `scripts/ci/release_train.py`, `scripts/ci/release_approval.py`, [PR-GOVERNANCE-001](../14-ai-development/PR-GOVERNANCE-001.md).

---

## Work item and traceability / 工作项与可追溯性
- Work Item ID:
- Related issue(s):
- AI-assisted work: YES | NO
- Session evidence reference(s): repository path(s) and/or typed identifiers (`conversation:<uuid>`, `commit:<7-40 hex sha>`, `ci-run:<digits>`), or N/A when the answer above is NO
- If there are no related Issues, enter the exact value `NONE` in `Related issue(s)`.
- For `NONE`, retain the per-Issue mapping table header and separator, with no data rows. Do not use `NONE` together with Issue references.
- Related PR(s):
- Session ID / Prompt ID + version + SHA-256:
- Accountable Owner:
- Implementing session / author:
- Independent reviewer (GitHub login):
- Integration / Acceptance authority:
- PR-GOVERNANCE-001 status / 标准状态: PROPOSED | ADOPTED | EXCEPTION

### Per-Issue AI session evidence / 每个 Issue 的 AI 会话证据
One row per Related Issue; the status must equal that Issue's own declaration. `LEGACY_UNDECLARED` is only for an Issue created before the gate's effective time that carries no declaration.
每个 Related Issue 一行，状态须与该 Issue 自身的声明一致；仅对门禁生效时间之前创建且未声明的 Issue 使用 `LEGACY_UNDECLARED`。

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| #NNN | YES or NO | path, or N/A |

## Change / 变更
- Objective / 目标:
- Scope and non-goals / 范围与非目标:
- Changed paths / 变更路径:
- Base branch + exact base SHA:
- Head branch + exact Head SHA:
- Why this is a distinct integration unit (if a new PR) / 新建 PR 的独立性理由:

## Decisions and authority / 决策与权威
- [ ] PROPOSED
- [ ] ACCEPTED (include authority and decision record)
- [ ] REJECTED
- [ ] UNRESOLVED
- Decision records and exact source pins / 决策记录与精确源版本:
- Affected Owner(s) and explicit approval references / 受影响 Owner 与明确批准证据:

## Verification — exact Head only / 验证——仅接受精确 Head 证据
- Exact tested Head SHA:
- Required/applicable check names:
- Each check conclusion + workflow/run URL:
- Missing / pending / skipped / failed checks and reason:
- Commands, environment and reproducible results:
- Security / compatibility / migration / fault cases:
- Checks NOT RUN and reasons:
- Has Head changed since these checks? If yes, refresh all evidence:

## Review independence / 审查独立性
- Independent reviewer GitHub login:
- Review state: APPROVED | COMMENTED | REQUESTED_CHANGES | NOT_REVIEWED
- Review commit SHA:
- Same-session / delegated-role disclosure (independence is session-level; identity is only the carrier):
- Owner approvals required and exact evidence:
- Unresolved review conversations / blocking findings:

A COMMENT is not an APPROVE. Independence is a property of the reviewing session, not of the GitHub account: a separate session reviewing a change it did not author is independent and may report through the same identity. AI role simulation inside the authoring session is not independent review and is not Owner approval.
COMMENT 不是 APPROVE。独立性是审查会话的属性，不是 GitHub 账号的属性：未撰写该变更的另一个会话即构成独立审查，可沿用同一身份报告。在撰写会话内做 AI 角色模拟不构成独立审查，也不构成 Owner 批准。

## Bilingual documentation / 双语文档
- Chinese paths:
- English paths:
- Parity evidence:
- GOV-DOC-001 gate result:
- Manifest: BILINGUAL-MANIFEST: COMPLETE | PENDING | BILINGUAL-EXCEPTION: APPROVED
- Exception Owner / source revision / missing path / due date / tracking Issue / approval evidence (if applicable):

## Merge decision / 合并决策
- Disposition: MERGE | HOLD | REMEDIATE | SUPERSEDED | REJECT
- Exact current Head SHA re-read immediately before merge:
- Mergeability / conflict status:
- Dependency PRs and verified merge states:
- Branch protection/ruleset status as read from GitHub API:
- Are required checks and independent approvals actually enforced by platform? YES | NO | UNKNOWN
- If NO/UNKNOWN, record the limitation and administrator escalation; do not claim a hard gate:
- Expected Head SHA supplied to merge operation:
- Merge method:

## Closeout / 结项
- [ ] Work Item index updated at `14-ai-development/work-items/INDEX.md` where applicable
- [ ] Related Issue/PR links updated bidirectionally where practical
- Actual merge status (do not claim before merge):
- Target branch:
- Actual merge commit SHA:
- Post-merge readback SHA and verification:
- Remaining work / follow-up Owner / due condition:

Do not mark a check PASS unless it ran on the exact stated Head SHA. A passing check from another PR or earlier Head is not evidence for this PR. A PR merge proves repository integration only; it does not imply domain Owner acceptance, security acceptance, production readiness or deployment success. An `AI-SESSION-EVIDENCE: PRESENT` verdict from the session-evidence gate means the declared files exist in the Head tree and their bytes are unchanged; it does not mean the evidence is authentic, complete, or produced by the model it claims.
除非检查确实运行于上述精确 Head SHA，否则不得标记 PASS。其他 PR 或旧 Head 的成功检查不能作为本 PR 的证据。PR 合并只证明仓库集成，不代表领域 Owner 验收、安全验收、生产就绪或部署成功。session-evidence 门禁的 `AI-SESSION-EVIDENCE: PRESENT` 结论只表示所声明的文件存在于 Head 树中且字节未发生变化，不代表证据真实、完整或由其所声称的模型产出。

Reference / 规范依据: [PR-GOVERNANCE-001](../14-ai-development/PR-GOVERNANCE-001.md), [Issue #130](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/130), [P0 Issue #134](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/134).
