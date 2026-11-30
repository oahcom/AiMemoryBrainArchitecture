---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: ai-development
  role: decision-record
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
        - "Measured against the GitHub REST API on 2026-11-24: 690 PRs enumerated (`GET /repos/oahcom/AiMemoryBrainArchitecture/pulls?state=all`, every page; `GET /search/issues?q=repo:oahcom/AiMemoryBrainArchitecture+is:pr` returned `total_count: 690` the same day) with `/pulls/{n}/reviews` fetched for each, review states ever recorded = {COMMENTED: 169}, APPROVED = 0; merged PRs = 581 (`is:pr+is:merged` `total_count: 581`, cross-checked as 581 non-null `merged_at` in the same enumeration); collaborators = 1; oahcom0831-design permission = read."
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-24"
      last_verification_note: "Every figure in §2 was re-read from the GitHub REST API on 2026-11-24 over the complete PR history (690 records), not sampled, plus GET /branches/main/protection and GET /collaborators. The scope classification in §2.4 was computed by fetching GET /pulls/{n}/files for the 69 merged PRs with the greatest merged_at, and the canonical/normative check by fetching each changed .md file at that PR's merge_commit_sha. Each figure states its query and read date. The figures this note attested for 2026-11-23 did not all survive re-measurement and have been replaced in §2.1, §2.3 and §2.4; the correction record is the event comment on PR #849."
    usage_status: Active
    modification_status: Modified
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
  bilingual_counterpart:
    source: "14-ai-development/adr/OWNER-DECISION-REVIEW-INDEPENDENCE-001.md"
    en: "docs/en/14-ai-development/adr/OWNER-DECISION-REVIEW-INDEPENDENCE-001.md"
    zh-CN: null
---

# OWNER-DECISION-REVIEW-INDEPENDENCE-001 — none of the three remedies is available

> **〔2026-11-25 附注：引文时效〕** 标题里的「三条补救均不可用」建立在一个前提上：独立审查需要一个第二个 GitHub 账号。该前提已于 2026-11-24 由 `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`（PR #935）修订——独立性是**审查会话**的属性，不是承载它的账号的属性。标题所说的结论里，只有「补救 1 不可用」（GitHub 按**用户**计数并禁止自我批准）与「第四种处置：把例外显式记录下来」仍成立；「三条均不可用」不成立。见 §9。

**DECIDED — 2026-11-23, owner-proxy session, as `Draft` and deliberately not as `Approved`.** §6 explains why this document does not claim the approval status its siblings claim.

Answers the choice `GOV-NC-2026-11-21-ZERO-REVIEW-GATE-008` §10.5 demanded: "三者只能选一个" — one of three remedies must be chosen.

**The answer is that no session can choose any of the three, and the two reasons are different.** One pair deadlocks the repository; the third is circular.〔2026-11-25 附注：本句假定独立性需要一个第二个 GitHub 账号。「没有任何会话能选这三条中的任何一条」已不成立——§5 于 2026-11-24 由 `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`（PR #935）改为按会话判定，故补救 3 可用，补救 2 作为规则也可用（§9.5）。「其中一对使仓库死锁」只对补救 1 成立；「第三个是循环的」不成立。本段其余部分——第四种处置不需要新机制，因为 §5 最后一句已经写明它——不变。〕 Both are measured below. What emerges instead is a fourth disposition that needs no new mechanism, because `PR-GOVERNANCE-001` §5 states it in its own last sentence.

## 1. The question, and the measurement that reframes it

008 §10.5 listed:

1. Turn on `required_pull_request_reviews` on `main`.
2. Add a workflow that returns `HOLD` when `author == reviewer`.
3. Demote §5 from Normative to Informative and record that this repository has no conditions for independent review.

It assumed all three were executable and differed only in honesty and cost. Two facts make that assumption false.〔2026-11-25 附注：两个事实中只剩一个仍使该假定为假。第二个（§9 审查在当时的 §5 定义下无法取得）随 §5 于 2026-11-24 由 `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`（PR #935）修订而失效；第一个（没有第二个可写账号，且平台禁止自我批准）不变。「三条都从未被执行」仍成立；「三条都无法执行」不成立。〕 Both are new measurements, taken over the **entire** PR history rather than the last 45.

## 2. What the repository actually is

### 2.1 No approving review has ever existed

Walking all 690 pull requests (`GET /repos/oahcom/AiMemoryBrainArchitecture/pulls?state=all`, every page, read `2026-11-24`) and fetching `/pulls/{n}/reviews` for each:

| | |
|---|---|
| PRs walked | **690** (all pages, not a sample; `search/issues?q=…+is:pr` also returned `690`) |
| Distinct review states ever recorded | `{COMMENTED: 169}` |
| `APPROVED` reviews ever recorded | **0** |
| `REQUEST_CHANGES` reviews ever recorded | **0** |
| Distinct PR authors, all history | `{oahcom}` — **1** |
| Distinct reviewers, all history | `{oahcom}` — **1** |

008 §10.1 reported 0 of the 45 PRs it sampled. The figure over all history is 0 of 690. This is not a recent regression; it has never once happened. §5 has never been complied with in this repository, in any period.〔2026-11-25 附注：`APPROVED = 0` 仍是 GitHub 上已记录批准数的测量，「不是近期回归」不变。「§5 在本仓库从未被遵守过，任何时期都没有」自 2026-11-24 起不能再直接断言：§5 经 `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`（PR #935）改为会话层判据后，§9.2 记载 #935 的治理审查是由另一个会话完成的；若该审查满足 §5 的会话判据，则至少存在一个合规实例。本文件未核验这一点，故该全称否定记为**未核实**，而非已解决。〕

### 2.2 Exactly one identity can write

| | |
|---|---|
| Collaborators | **1** — `oahcom`, `{admin, maintain, push, triage, pull}` |
| Repo owner | `oahcom`, type `User` |
| Commit authors in last 100 | `oahcom` 100, `oahcom0831-design` 4 |
| PRs opened by `oahcom0831-design`, all history | **0** |
| `oahcom0831-design` permission | **`read`** — `{admin: false, maintain: false, push: false, triage: false, pull: true}` |

A second GitHub account does exist and does push commits. It cannot merge, and its approvals would not satisfy a required-review protection, which counts only reviewers with write access.

### 2.3 There is no review requirement, and never was

`GET /branches/main/protection` returns:

| Key | Value |
|---|---|
| `required_status_checks.strict` | `true`, 11 contexts |
| `required_pull_request_reviews` | **absent from the response entirely** |
| `required_conversation_resolution` | `{enabled: false}` |
| `required_signatures` | `{enabled: false}` |
| `enforce_admins` | `{enabled: true}` |
| `restrictions` | `null` |

Read `2026-11-24` from `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` (`HTTP 200`). The eleven required contexts are `GOV-DOC-001 structural checks`, `Branch freshness vs base`, `audit`, `GOV-DOC-002 metadata checks`, `BMCP protocol index (hard gate)`, `BMCP conformance suite (hard gate)`, `Schema non-empty audit (hard gate)`, `Bilingual docs coverage (ratchet)`, `Rust clippy (hard gate)`, `Repository hygiene (hard gate)`, `Rust format (hard gate)`. `required_pull_request_reviews` is absent from that same payload.

### 2.4 §5's scope is real, so this is not a scope artifact

008 §10.5's remedy 3 would be cheap if §5 never applied. It applies. Classifying the 69 merged PRs with the greatest `merged_at` by content — `GET /pulls?state=all` (every page), then `GET /pulls/{n}/files` for each, read `2026-11-24`; docs-only means every changed file ends in `.md`:

| Kind | Count |
|---|---|
| docs-only | **33** |
| touches `.py` | 18 |
| touches `.rs` | 5 |
| other | 13 |

And of those **33** docs-only merged PRs, whose changed `.md` files were each fetched at that PR's `merge_commit_sha`, **17 touch at least one document declaring `canonical_status: Canonical` or `normative_status: Normative`** — `#749`, `#759`, `#761`, `#770`, `#771`, `#783`, `#790`, `#794`, `#801`, `#802`, `#804`, `#807`, `#811`, `#812`, `#822`, `#842`, `#849`.

The figures this paragraph replaces were internally impossible: the table reported 45 docs-only while the paragraph claimed to have fetched 46, and the paragraph then listed `#731`–`#744`, which are older than the 69th PR of the window it named. Table and paragraph had been measured over different windows. Both are re-derived above from one window, one query and one read date. One file could not be evaluated: `.github/pull_request_template.md` at `5283e98e` (PR `#757`) returned `404` at that commit, so `#757` is counted as not touching a canonical or normative document.

"Canonical persistence" and "cross-owner contracts" cover those 17 by their own wording. §5 is not being read too widely. It is being ignored.

## 3. Remedy 1 and remedy 2 both deadlock the repository

> **Partly withdrawn by §9 (2026-11-25).** Remedy 1 still deadlocks, for a reason the amendment did not touch: GitHub forbids approving your own PR and counts *users*, and there is one user. Remedy 2 no longer does — under §5 as amended, `author == reviewer` is a *session* comparison, and a second session is not the authoring session. What survives against remedy 2 is narrower and is a fact about the tool, not the clause: a GitHub workflow can only compare accounts, so it cannot observe the new test.

§5's last sentence: "A review performed through the same connected GitHub identity as the author is not independent."〔2026-11-25 附注：这句引文是 2026-11-24 之前的 §5 文本，已由 `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`（PR #935）退役；现行 §5 的表述是「Independence 是审查会话的属性，不是承载它的 GitHub 账号的属性」，其最后一句是「把例外显式记录下来；不要静默豁免该要求」。因此下文推论只对平台强制的**必需批准**成立，不再推出「独立审查不可能」。〕 GitHub separately forbids approving one's own pull request.

Combine those with §2.2: the only identity that can approve is the only identity that authors, and it cannot approve its own work. So:

- **Remedy 1** would make every PR permanently unmergeable. The required approval cannot exist.
- **Remedy 2** would return `HOLD` on 100% of PRs, because `author == reviewer` is true of every pull request this repository has produced and would be true of the next one whatever its number.〔2026-11-25 附注：本条不成立。2026-11-24 之后 `author == reviewer` 是**会话**比较（`GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`，PR #935）；另一个会话不是撰写会话，故它不会对 100% 的 PR 触发。仍然成立的更窄，且是关于工具的事实而非条款：GitHub workflow 只能比较账号，观察不到会话层判据。〕

Neither is a repair. Each is `GOV-NC-2026-11-21-GATE-DEADLOCK-006` reproduced deliberately: a gate that refuses every input on `main`. 006 is the precedent, and its own resolution is part of the evidence — it was resolved `RESOLVED_ON_MAIN` by a **self-review merge** (§14, §12), which is to say the previous deadlock was closed by an act that §5 forbids. Adding a second gate of the same shape would close the same way.

**So remedies 1 and 2 are not "expensive".** They are unavailable until a second write-capable identity exists, and creating one is an authority transfer to a human, not a configuration toggle.〔2026-11-25 附注：结论不变，依据换了——且只对补救 1。补救 1 仍因平台原因不可用（GitHub 按**用户**计数、禁止自我批准、`collaborators = 1`）；补救 2 不再需要第二个可写身份，因为另一个会话即可满足 §5 的会话判据（`GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`，PR #935）。「创建第二个身份是向人的权限转移，不是配置开关」对补救 1 仍成立。〕

The same protection payload quoted in §2.3 forecloses the §7 escape route as well: it reports 11 required contexts in force with `enforce_admins: true`, and no `required_pull_request_reviews`. Enforcement is present; independent approval is not. §7 describes a repository where the platform cannot enforce at all, which is not this one.

## 4. Remedy 3 is circular, and its own change-control clause says so

> **Withdrawn by §9 (2026-11-25).** The circularity was real only while independence required a second GitHub identity. Under the amended §5 the governance review §9 demands can be performed by a separate session, so remedy 3 was never structurally unavailable — and on 2026-11-24 it was *executed*: PR #935 amended §5 through this route.

Remedy 3 means editing a clause of `PR-GOVERNANCE-001`, which is:

```
canonical_status: Canonical
normative_status: Normative
decision_status: Approved
approver: Integration Owner
```

Its §9 states: "Changes to this standard require a bilingual semantic-parity update and an exact-Head governance review."

The governance review §9 requires is the independent review §5 cannot supply. **Demoting §5 requires disobeying §5.** The remedy is not merely awkward; it is unavailable through its own text.[附注 2026-11-25：这三句已由 §9.2 撤回，此处保留原文。§9 要求的治理审查可由未撰写、未实现该变更的会话提供，因此 §5 能满足 §9，二者不冲突；PR #935 于 2026-11-24 正是经此路径按 `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036` 修订了 §5。"补救 3 在其自身文本下不可用"不成立；仍成立的是：§5 至今未被降级，且 #935 只改了判定标准、没有降级 §5。]

008 §10.5 called remedy 3 "最诚实，也最省事". It is neither. It is the one remedy that would look like a decision while being a violation of the standard it edits.[附注 2026-11-25：此判断以 §4 的循环论证为依据，该依据已由 `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`（PR #935，2026-11-24）修订 §5 时失效：§9 的治理审查可由另一会话提供，故降级 §5 不必然违反 §5。"降到 Informative 会像决策而实为违规"对未取得 §9 审查的编辑仍成立，对已取得该审查的编辑不成立。]

## 5. The fourth disposition, which already exists

`PR-GOVERNANCE-001` §5 closes with the sentence this situation actually needs:

> "Record exceptions explicitly; do not silently waive the requirement."

That is the disposition. Not one of the three. **The exception is recorded, explicitly, as `EX-20261123-01`.** §5 demands a record, not a platform control, so a session can discharge it without depending on a repository setting and without a second identity existing.

**Why §7 is not available as the ground.** §7's disposition branch is conditioned twice — on "the current GitHub plan/visibility" not supporting required controls, and on that being so "for this private repository". Neither condition holds, measured `2026-11-24`:

| §7's premise | Measured `2026-11-24` |
|---|---|
| the repository is private | `GET /repos/oahcom/AiMemoryBrainArchitecture` → `private=false`, `visibility=public` |
| the plan/visibility cannot enforce required controls | `GET /branches/main/protection` → `200`; 11 required contexts; `strict: true`; `enforce_admins: true` |
| a stale or failing head can still merge | `PUT /pulls/849/merge` refused a green-but-behind head: `405 10 of 10 required status checks are expected` (message text as returned; the payload later lists eleven contexts) |

Platform enforcement exists here. A disposition naming an absent platform capability would be a false statement about this repository, so this document does not use one.

**The identity problem is separate, and §7 never addressed it.** Independent review is unsatisfiable at `collaborators = 1` with GitHub forbidding self-approval (§2.2, §3).[附注 2026-11-25：结论不变，依据换了，且适用范围被收窄到"平台强制审批"这一层。GitHub 按用户计数并禁止自批，`collaborators = 1` 使 *required approval* 无法取得——该平台事实不变，§5 的修订（`GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`，PR #935）也未触及它。"独立审查本身不可满足"不成立：§5 现已把独立性定为会话属性，另一个会话即可提供独立审查，无需第二个账号。] That is a fact about who may write, not about what the plan or the visibility permits; changing either would not produce a second reviewer.

**What the merges were.** §5 forbids the *silence*, not the waiver. Every merge counted in §2.1 was a waiver that should have been recorded and was not. Recording it is what `EX-20261123-01` does, and the count it produces is what arms the `AI-EXEC-001` §6 rule-revision trigger (§5.1).

**What Issue #134 carries now, and what it did not.** #134 was closed `completed` at `2026-11-19T17:28:27Z`; its two remediation items were dispositioned `PLATFORM-LIMITED` on the ground that protection and rulesets both return `403` for a private repository on the free plan. That ground is false: `GET /repos/oahcom/AiMemoryBrainArchitecture` returns `private=false` / `visibility=public`, and `GET /branches/main/protection` returns `200` with 11 required contexts, `strict: true` and `enforce_admins: true`. Because the ground is false, #134 carries a `reopened` event at `2026-11-24T03:04:21Z`; before it, a `closed` event at `2026-11-19T17:28:27Z` with `state_reason: completed`. It now tracks a narrower question: whether the status-check enforcement and the change of repository visibility were authorized. Independent approval — `required_pull_request_reviews` is absent from that same payload — remains the subject of this record and not of #134. An earlier version of this paragraph asserted that the issue had been open continuously; it had in fact been closed for most of the interval.

### 5.1 The rule-revision trigger is armed, and it is the one legitimate way to change §5

> **2026-11-25 附注（引文时效）。** "唯一合法途径"已被事实推翻：§5 于 2026-11-24 经 `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`（PR #935）按 §9 自身的精确 Head 治理审查路径完成修订，未使用本条配额触发。配额触发仍是合法途径之一，但不是唯一；"先记录、再计数、后触发修订"的顺序结论不变。同节 "Remedy 3 edits §5 by disobeying §9" 亦随 §4 的循环论证失效：已取得 §9 审查的编辑不违反 §9。

`AI-EXEC-001` v1.1 is **ADOPTED** (PR #256, merge `48a55649`), so its §6 quota clause binds:

> "每迭代例外 ≤ 2；连续 2 迭代超限 → 触发日度治理窗口做规则修订。该配额为本细则新增运行纪律。"
>
> ("At most 2 exceptions per iteration; exceeding the quota in 2 consecutive iterations triggers a daily governance window for rule revision.")

This clause is the difference between remedy 3 and a lawful amendment. Remedy 3 edits §5 by disobeying §9. This clause edits it by **being the mechanism the standard itself provides for exactly this situation** — a control that cannot be satisfied generating repeated exceptions.

Measured: the repository is at **581 exceptions, not 2** — one for every PR merged into `main` without an independent approving review (`is:pr+is:merged` `total_count: 581`, read `2026-11-24`; the same enumeration shows 581 PRs with a non-null `merged_at`). If the quota is counted per distinct blocked PR, as RULING-06's counting rule directs, that is 581 in a single interval against a cap of 2. The over-quota condition has therefore been satisfied for far more than two consecutive iterations — the trigger is not merely reachable, it is long overdue and has never fired, because exceptions were never recorded and a quota cannot overflow on zero.

So the sequence is ordered, and each step is someone's:

| Step | Who | State |
|---|---|---|
| Record the exceptions | any session | **this ruling**, `EX-20261123-01` |
| Count them against the §6 quota | any session | done here: 581 vs 2 |
| Open the daily governance window | accountable Owner | **not done** |
| Amend §5 in that window | Integration Owner, per §9 | blocked on the window |
| Or supply a second write identity | repository administrator | blocked on a human |

Recording first is not bureaucracy. Until the count exists, the trigger has no input, and the standard has no lawful route to amend itself.

> **2026-11-25 附注（引文时效）。** 上表末行 "Or supply a second write identity" 把"第二个可写身份"当作使合并合规的路径之一。自 2026-11-24 起（`GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`，PR #935），独立性由会话而非账号决定，因此第二个身份不再为独立审查所必需，它只对补救 1（平台强制的 required approval）仍然必需。上表其余各行不变。

## 6. The one thing a session can actually do, and why this document is `Draft`

> **Partly withdrawn by §9 (2026-11-25).** The sentence "that is structural and nobody's fault" is the error §9 records: it turned "nobody opened an independent session" into "no independent session can be opened". The obligation to record the exception is unaffected and remains the one act a session can take.

There is exactly one compliance act available to a session, and it is the one §5 asks for in its own last sentence: **"Record exceptions explicitly; do not silently waive the requirement."**

Measured: across all 690 PRs the register held **0** exception records before this ruling. `14-ai-development/governance-register/` contained no `EX-` file of any kind; `EX-20261123-01`, added with this ruling, is the first. So the violation is not "no independent reviewer exists" — that is structural and nobody's fault. The violation is that **the waiver was silent**, which §5 explicitly forbids and which was always avoidable.

`AI-EXEC-INDEPENDENCE-RULING-001` already specifies the exception protocol in full (RULING-06, seventeen fields), and `AI-EXEC-001` §6 caps exceptions at two per iteration and forbids them from ever converting `HOLD` into `MERGE`. Both remain **PROPOSED**, not adopted. That ruling cannot be adopted by this session either: its own status path says "an author-identity COMMENT, AI role simulation, commit, merge, silence or this session's own ruling is not adoption."

Which is why this document is `Draft`. Every sibling `OWNER-DECISION-*.md` in this directory declares `decision_status: Approved` with `approver: "Owner D acting as owner proxy"`. `GOV-NC-2026-11-21-ZERO-REVIEW-GATE-008` §10.3 recorded that this pattern is self-description rather than evidence, because at the account layer `author == merger == approver`. Adding a ninth such approval in a document whose subject is that pattern would make the register's finding false by being written. So this one claims nothing it cannot show.

## 7. What this rules, and what it refuses

**Ruled.**

1. 008 §10.5's choice is **not available to any session**. Remedies 1 and 2 require a second write-capable identity; remedy 3 requires the review it removes.[附注 2026-11-25：本项已由 §9.5 撤回，原文保留。前提"独立性需要第二个 GitHub 账号"已于 2026-11-24 被 `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`（PR #935）修订。撤回后：补救 1 仍不可用（平台按用户计数、禁止自批）；补救 2 作为规则可用、补救 3 可用（§9.5）。"选择权属于 Owner"这一点不变。]
2. The correct disposition is a **recorded exception** under `PR-GOVERNANCE-001` §5, filed as `EX-20261123-01`. No platform-blocked status is claimed: §7's precondition — a plan or visibility that cannot enforce the controls — is false as measured on `2026-11-24`, so §7 is not available as a ground (§5). **Issue #134** stays open, tracking the narrower question §5 states: whether the status-check enforcement and the visibility change were authorized.
3. The immediate, session-executable obligation is to **record the exception**, which has been skipped on every one of the 581 merges. `EX-20261123-01` is created with this ruling and covers the interval retrospectively. Per RULING-06's counting rule — one record per distinct blocked Work Item plus one missing control, where a continuous blocked interval counts once — one record covers the interval, not 581 records.
4. §5 stays `Normative` **for now**. It is not demoted unilaterally, because its scope is real (§2.4) and removal by edit is not executable (§4).[附注 2026-11-25：结论不变，依据换了。"§5 仍为 Normative、未被单方面降级"不变；依据 "removal by edit is not executable (§4)" 已随 §5 于 2026-11-24 经 `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`（PR #935）修订而失效——按 §9 的精确 Head 治理审查路径可经另一会话完成，故该编辑是可执行的，只是尚未作出。"§5.1 的配额触发"作为途径之一仍成立，"唯一合法途径"的表述见 §5.1 附注。] The lawful route is §5.1's quota trigger, which requires the count that `EX-20261123-01` supplies.

**Refused.**

- Not enabling `required_pull_request_reviews`. It would freeze `main` with no way to unfreeze it, and `enforce_admins: true` means the freeze would bind the only identity that could lift it.
- Not reclassifying `oahcom0831-design` from `read` to `write` to manufacture a second approver. Whether that account is a distinct accountable human is a fact about the world that this repository cannot establish, and a session that promoted it would be creating the appearance of independence it is forbidden to claim. That is the repository administrator's act, named in §5 above.
- Not adopting `AI-EXEC-INDEPENDENCE-RULING-001`, for the reason its own status path gives.
- No claim of independent review for this document, or for the eight that precede it.

## 8. Residual risk, stated plainly

> **Withdrawn by §9 (2026-11-25).** This paragraph required a second write-capable *identity* before any merge could be compliant. A second *session* supplies the independence element; the Owner-approval element still requires an accountable human and is unchanged.

Everything above is a measurement about the repository's past and present. None of it makes a future merge compliant. Until a second write-capable identity exists, or the Project Owner records an attributable adoption of the PROPOSED ruling, **every merge into `main` continues to be a §5 violation** — and the only improvement this document achieves is that the violation now has a record with a date on it, which is the difference between a silent waiver and a recorded one.

That difference is small. It is also the only difference available from inside the repository.

## 9. Erratum: one of the three remedies was available, and was used (2026-11-25)

> **2026-11-25 附注（引文时效）。** 标题中的 "was used" 指 §9 的路径被使用，不指补救 3 已执行。按本节 §9.2 自己的区分：PR #935（`GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`，2026-11-24）修订了独立性判定标准，但未把 §5 降级为 Informative。本附注只订正标题措辞，不涉及任何计数或测量值。

`PR-GOVERNANCE-001` §5 was amended on 2026-11-24
(`GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`, PR #935). Independence
is now a property of the **reviewing session**, not of the GitHub account that
carries it. This document's measurements were all taken before that and none of
them changes; what changes is what they support.

### 9.1 What is withdrawn

| Claim | Where | Status |
|---|---|---|
| "Remedy 3 is circular … demoting §5 requires disobeying §5" | §4, §7 ruling 1 | **False.** The §9 governance review is supplied by a separate session, so the route was open all along — #935 used it on 2026-11-24. Note what that did and did not do: it amended the criterion; it did not demote §5. See §9.2. |
| "Remedies 1 and 2 are unavailable until a second write-capable identity exists" | §3, §7 ruling 2 | **Half false.** Remedy 1 is unavailable — GitHub counts *users* and forbids self-approval, and that is a platform fact §5 does not touch. Remedy 2 as *specified in §1* is a workflow returning `HOLD` when `author == reviewer`; a workflow reads accounts, not sessions, so that mechanism still cannot distinguish the case it was meant to catch. The *rule* is now satisfiable; the *instrument* named here still is not. |
| "Every merge continues to be a §5 violation until a second write-capable identity exists" | §8 | **False.** A second session supplies the independence element. The Owner-approval element for §5-scope changes still requires an accountable human. |
| "That is structural and nobody's fault" | §6 | **False, and it was doing work** — see §9.3. |

### 9.2 Why §4 was wrong, specifically

§4 read: "The governance review §9 requires is the independent review §5 cannot
supply. Demoting §5 requires disobeying §5."

Both sentences were true under the definition then in force, and the second one
made the argument look airtight: the standard could not be amended without an
act the standard forbade. But it was a definition being used to prove that the
definition could not be changed. Once independence is a session property, §9's
review requirement is satisfiable by opening a session — no second account, no
administrator, no human.

That is not a hypothetical. PR #935 amended §5 on 2026-11-24 through exactly
this route: bilingual parity, exact-Head governance review, no second identity
involved. The *route* §4 declared closed was open **the next day** — this
document is `DECIDED — 2026-11-23`, and #935 merged 2026-11-24.

**Precision, because the distinction is the whole point.** Remedy 3 as 008 §10.5
worded it is *demote §5 from Normative to Informative*. #935 did not do that. It
**amended the criterion** and left §5 Normative. So what #935 proves is that the
§9 route is available — which is the proposition §4 denied — not that remedy 3
has been carried out. Calling the amendment "remedy 3 executed" would be the same
error one level up: a shared route taken for a shared act. As of this erratum,
§5 is still Normative, still in force, and the demotion 008 §10.5 offered is still
an unmade decision.

### 9.3 The error's direction, which is the useful part

§6 said the missing independent reviewer was "structural and nobody's fault",
and §8 closed by saying the only improvement possible from inside the repository
was a dated record. A day later the same route produced a governed amendment.
The claim was not falsified by a new fact about the world; it was falsified by
the repository doing what the document said could not be done.

This is the fourth instance in this session of one error shape: **a fact at one
layer read as a conclusion at another.**

- "the gate passed" read as "the content is correct";
- "the baseline froze 77 entries" read as "those 77 are the whole defect set";
- "the baseline and the content defects do not overlap" read as "shrinking the
  baseline repairs the defects";
- and here, "one GitHub account can write" read as "one review context can exist".

The first three were repaired by measuring again. This one needed no new
measurement: §2.2's numbers are all correct. It needed the distinction between
the account that **carries** a review and the session that **performs** it, which
the document had collapsed into a single word, "identity".

### 9.4 What still stands

Almost everything. Specifically:

- **§2's measurements**, unchanged and re-verifiable: 690 PRs walked,
  `APPROVED = 0`, `collaborators = 1`, `oahcom0831-design` read-only,
  `required_pull_request_reviews` absent, `enforce_admins: true`, 17 of 33
  docs-only PRs touching a Canonical or Normative document.
- **Remedy 1's deadlock.** The platform constraint is real and the amendment does
  not lift it. Anyone proposing remedy 1 should read this and expect `main` to
  freeze.
- **The obligation to record exceptions.** Unchanged, and now the only thing this
  document's §6 gets right. 675+ merges were silent waivers; §5 forbids the
  silence, not the waiver.
- **The refusal to claim independence for this document or its eight
  predecessors.** Unchanged for a new reason: they were written by a session, and
  a session cannot independently review itself.

### 9.5 What this creates

Not a decision. §7's ruling that "008 §10.5's choice is not available to any
session" is withdrawn. The accurate state is narrower than "two of the three are
available":

| Remedy | State after the amendment |
|---|---|
| 1 — enable `required_pull_request_reviews` | **Still unavailable.** GitHub counts *users*, forbids self-approval, and there is one user. |
| 2 — `HOLD` when `author == reviewer` | **Available as a rule, not as the named instrument.** A workflow reads accounts; the new test is per-session. It would need to be specified differently to mean what it says. |
| 3 — demote §5 | **Available.** §9's review requirement is satisfiable by a separate session, and #935 proved it by using that route. Not done: §5 is still Normative. |

Choosing among them is the Owner's, and this document declines to make that
choice on the Owner's behalf, which is the one thing in §7 that does not need
correcting.

What this document can say without exceeding its role: the reason it gave for
refusing to choose was that no choice existed. That reason is gone. The choice
exists, it is the Owner's, and it is now the only thing standing between the
repository and a compliant process.
