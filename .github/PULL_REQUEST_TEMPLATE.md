# Pull Request / Pull Request 描述

# Release Train Admission / 发布列车准入（必读）

**EN:** `main` is locked (`lock_branch=true`, `enforce_admins=true`, `strict=true`); direct manual/API merges are blocked (HTTP 405). The sole promotion path is the daily 22:00 CST `aimba-release-train`: speculative batch on `release/YYYY-MM-DD`, three required exact-Head checks (`BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `Test reachability`; `app_id=15368`), automatic `bisect_batch` ejection (`release-ejected`), all impacted Module Owners B–I (with Security/Governance Owner I co-triggered when its bilateral triggers apply), plus Chief Release Owner A cold-start `APPROVE`, then fast-forward `main` and publish `vYYYY.MM.DD` tag/Release. **Do not request or attempt direct merge to `main`.**

**中文：** `main` 已锁定（`lock_branch=true`、`enforce_admins=true`、`strict=true`），禁止直接手动/API 合并（HTTP 405）。唯一晋级路径为每日 22:00 CST 的 `aimba-release-train`：试探性批量合并至 `release/YYYY-MM-DD`、三项精确 Head 必需检查（`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`Test reachability`；`app_id=15368`）、自动 `bisect_batch` 剔除失败 PR（`release-ejected`）、所有受影响的模块 Owner B–I（双边触发条件适用时共同触发 Security/Governance Owner I），以及 Chief Release Owner A 的冷启动 `APPROVE`，最后快进 `main` 并发布 `vYYYY.MM.DD` 标签/Release。**不得请求或尝试直接合并到 `main`。**

**Admission evidence / 准入证据 checklist**
- [ ] Add a machine-verifiable `<!-- AIMBA_REVIEW_EVIDENCE: {"head_sha":"<full-40-char-SHA>","worker_session":"<worker-session-UUID>","reviewer_1":"<reviewer-1-session-UUID>","reviewer_2":"<reviewer-2-session-UUID>","verdict":"APPROVE_2X","reviewer_1_prompt_sha256":"<sha256>","reviewer_2_prompt_sha256":"<sha256>","reviewer_1_reply_sha256":"<sha256>","reviewer_2_reply_sha256":"<sha256>","reviewer_1_reply":"<exact raw reviewer 1 reply>","reviewer_2_reply":"<exact raw reviewer 2 reply>"} -->` comment bound to this exact Head.
- [ ] Three strictly distinct durable `so-mcp` sessions (1 worker + 2 cold-start reviewers); both reviewer prompts bind this Head SHA.
- [ ] Distinct durable reviewer `reply_sha256` values and Fail-Closed `Final Verdict: APPROVE` from each reviewer.
- [ ] Refresh evidence whenever Head SHA changes; missing, stale, duplicate, malformed or non-APPROVE evidence means NOT ADMITTED.
- [ ] **No future release branch:** neither PR base nor head uses a next-day/future `release/YYYY-MM-DD+1` branch (`> today CST`).
- [ ] **Same-day release promotion and bounded rollover:** only today's `release/*` or the remotely verified active `release/*` branch may be promoted into `main`; the previous CST day's branch stays eligible only inside the one-CST-day midnight rollover window, and an older or expired active release is blocked. An older release carrying unresolved defects may still be carried over only when explicitly declared via `allow-stale-release-carryover` or `STALE_RELEASE_CARRYOVER_REASON: <reason>`.
- [ ] **Privileged branch creation:** `release/*` and Owner A–I branches are created only with `sudo`/administrator privileges, never ordinary `ubuntu` privileges.
- [ ] **Original design intent & invariants verified:** before debugging, designing, editing, or reviewing, the original code's design intent, boundary contracts, and invariants were inspected and preserved (no blind symptom patching or silent contract erosion).

- [ ] 添加绑定本 PR 当前准确 Head 的机器可验证 `AIMBA_REVIEW_EVIDENCE` 评论（标记格式见上方英文示例）。
- [ ] 三个严格不同且可持久验证的 `so-mcp` 会话：1 个 worker + 2 个冷启动 reviewer；两个 reviewer 的提示词均绑定此 Head SHA。
- [ ] 两个 reviewer 各自具有不同且可持久验证的 `reply_sha256`，并分别给出 Fail-Closed 的 `Final Verdict: APPROVE`。
- [ ] Head SHA 变化后重新生成证据；缺失、过期、重复、格式错误或非 APPROVE 证据均表示不准入。
- [ ] **严禁未来发布分支：** PR 的 base 与 head 均未使用次日/未来 `release/YYYY-MM-DD+1` 分支（日期晚于当前 CST 日期）。
- [ ] **仅限当日发布分支与有限跨午夜窗口合入 `main`：** 只有当天 `release/*` 或经远端验证的 active `release/*` 分支可合入 `main`；前一 CST 日分支仅在最多一个 CST 日的跨午夜窗口内有效，更早或已过期的 active release 一律阻断。旧 `release/*` 存在未解缺陷需收尾合入时，仍须通过 `allow-stale-release-carryover` 标签或 PR 正文 `STALE_RELEASE_CARRYOVER_REASON: <原因>` 显式声明放行。
- [ ] **特权创建约束：** `release/*` 与 A–I 主理人分支仅限 `sudo`/管理员特权创建，严禁普通 `ubuntu` 权限创建。
- [ ] **原代码设计意图与不变量已核验：** 在查 bug、设计、改代码与审查前，已通读并理解原代码的设计意图、边界契约与不变量，确认未仅改表象或静默破坏既有契约与不变量。

Implementation authority / 实现依据: `scripts/ci/release_train.py`, `scripts/ci/release_approval.py`, [PR-GOVERNANCE-001](../14-ai-development/PR-GOVERNANCE-001.md).
  **Repository qualification / 仓库归属（#4919）：** 上述 `scripts/ci/release_train.py` 指 `oahcom/aimba-release-train` 仓的该路径；本仓的对应实现为 `scripts/ci/release_approval.py`，规范为 [PR-GOVERNANCE-001](../14-ai-development/PR-GOVERNANCE-001.md)。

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
- Semantic parity reviewed by:
- Pairs covered:

> **Manifest guidance / 清单指引（#3972）：** `BILINGUAL-MANIFEST: COMPLETE` is a structural completeness declaration only; semantic parity requires independent review. Replace the single Manifest line below with a standalone `BILINGUAL-MANIFEST: COMPLETE` (or `- Manifest: BILINGUAL-MANIFEST: COMPLETE`) and fill each attribution field above exactly once with a concrete non-placeholder value (`Pairs covered` must list repository path(s) or `all pairs in this PR`). / `BILINGUAL-MANIFEST: COMPLETE` 仅作结构完整性声明，语义一致性须独立审查；将下方唯一 Manifest 行替换为单行 `BILINGUAL-MANIFEST: COMPLETE`（或 `- Manifest: BILINGUAL-MANIFEST: COMPLETE`），并在上方每个归因字段中仅填写一次具体非占位值（`Pairs covered` 须填仓库路径或 `all pairs in this PR`）。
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
- [ ] Work Item has a valid `14-ai-development/work-items/AID-*/manifest.yaml`; update `INDEX.md` only for legacy/non-manifest entries or optional snapshot refresh
- [ ] Related Issue/PR links updated bidirectionally where practical
- Actual merge status (do not claim before merge):
- Target branch:
- Actual merge commit SHA:
- Post-merge readback SHA and verification:
- Remaining work / follow-up Owner / due condition:

Do not mark a check PASS unless it ran on the exact stated Head SHA. A passing check from another PR or earlier Head is not evidence for this PR. A PR merge proves repository integration only; it does not imply domain Owner acceptance, security acceptance, production readiness or deployment success. An `AI-SESSION-EVIDENCE: PRESENT` verdict from the session-evidence gate means the declared files exist in the Head tree and their bytes are unchanged; it does not mean the evidence is authentic, complete, or produced by the model it claims.
除非检查确实运行于上述精确 Head SHA，否则不得标记 PASS。其他 PR 或旧 Head 的成功检查不能作为本 PR 的证据。PR 合并只证明仓库集成，不代表领域 Owner 验收、安全验收、生产就绪或部署成功。session-evidence 门禁的 `AI-SESSION-EVIDENCE: PRESENT` 结论只表示所声明的文件存在于 Head 树中且字节未发生变化，不代表证据真实、完整或由其所声称的模型产出。

Reference / 规范依据: [PR-GOVERNANCE-001](../14-ai-development/PR-GOVERNANCE-001.md), [Issue #130](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/130), [P0 Issue #134](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/134).

---

## Release-train evidence CLI guidance / 发布列车审查证据 CLI 指引（relocated / 迁移位置）

The Review Evidence CLI guidance below was added on the release branch by #4900 and clarified by #4919. It is kept at this replay-safe location so the template converges on both `main` and `release/*` without a modify/delete conflict, with no duplicated parser-controlled manifest declaration or attribution field. / 以下审查证据 CLI 指引由 #4900 添加并经 #4919 澄清，保留在迁移后的重放安全位置，使模板能在 `main` 与 `release/*` 两侧一致收敛，且不重复解析器受控的清单声明或归因字段。

**Review Evidence CLI / 审查证据发布入口（commands run from the `oahcom/aimba-release-train` repo root / 命令在 `oahcom/aimba-release-train` 仓根目录执行）：**
- Pre-review prompt check / 审查前提示词自检：`python3 scripts/ci/publish_review_evidence.py prompt-check --help`
- Verify, record & publish / 核验归档并发布证据：`python3 scripts/ci/publish_review_evidence.py submit --help`（手册见 `oahcom/aimba-release-train` 仓 `docs/RELEASE_TRAIN_MANUAL.zh-CN.md`）
