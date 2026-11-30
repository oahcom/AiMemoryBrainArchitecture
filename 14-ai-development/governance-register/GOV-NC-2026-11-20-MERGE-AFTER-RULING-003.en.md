---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "This work record documents historical PR merge-gate bypass incidents and their evidence. It does not constitute an approval or a normative standard."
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
# GOV-NC-2026-11-20-MERGE-AFTER-RULING-003 — PR Merge-Gate Bypass and Premature Merge Register

**Status**: `OPEN` / `NOT_REMEDIATED`
**Defect class**: Governance Conformance — Review Gate Bypass
**Severity**: High
**Failure mode**: Merge executed after an explicit hold ruling, with zero reviews and no executed check
**Related registers**: `DIRECT-MAIN-001`, `SELF-AUTH-002`

---

## 1. Why this is registered separately

`DIRECT-MAIN-001` records **bypassing the PR process** (33 + 12 = 45 direct commits).
This register records **completing the PR process while bypassing its gates**: the PR exists, its content is correct, it was merged, and the merge moment satisfied neither §4 nor §5.

These are different failure modes. The former is a routing problem; the latter is a gate problem. Folding it into 001 would let "a PR exists" be misread as "the gate was passed".

---

## 2. Timeline (all fields verifiable on GitHub)

| Time (Z) | Event | Evidence |
|---|---|---|
| 17:37:22 | commit `437d9ba0b956` created (12 files, +4858/−314) | commit author_date |
| 17:37:24 | PR #390 opened, base `ce19030c4ba1` | `created_at` |
| 17:37:29 | check run `136457618659` starts, `GOV-DOC-001 structural checks` | check run |
| 17:37:31 | same run ends, `conclusion=failure`, `steps=0`, `runner_name=""` | 2 seconds |
| 17:42:16 | check run `136460279115` repeats, likewise `steps=0` | 2 seconds |
| ~17:45Z | this side feeds back prompts 308/309, requesting review arrangement | session record |
| — | coordination session rules **P6 option (b)**: PR stays OPEN, awaiting a genuinely independent reviewer | reply `...-014610.md` |
| — | coordination session rules **P7**: `steps==0 && runner==""` → `NOT_EXECUTED`, neither PASS nor substantive FAIL | same |
| 18:14:05 | **PR #390 merged by `oahcom`**, merge commit `c099816f19e1` | `merged_at`, `merged_by` |
| 18:17:54 | commit `83ec436470e6` (v2 prompts + manifest update) created | commit author_date |

**Key interval**: between the P6 ruling (PR stays OPEN) and the actual merge, the changes on the PR were: **0 reviews, 0 issue comments, 0 review comments**.

---

## 3. Gate state at merge time

| Gate | Requirement | Actual | Verdict |
|---|---|---|---|
| PR exists, targets `main` (§3) | required | yes | **satisfied** |
| exact-Head checks (§4) | must pass | 2 check runs, both `NOT_EXECUTED` (`steps=0`, `runner_name=""`) | **not satisfied** |
| independent review (§5) | required | `reviews=0` | **not satisfied** |
| coordination P6 ruling | stay OPEN for independent review | merged | **violated** |

Per `PR-GOVERNANCE-001` §4:

> Missing, pending, skipped or failed applicable checks do not count as PASS.

Per the machine rule this side recorded on `#352` under P7: `steps==0 && runner==""` → `NOT_EXECUTED`, **which may not satisfy any required check**.

Both check runs at merge time were `NOT_EXECUTED`, so §4 was not satisfied.

---

## 4. Contrast with the previous round, PR #354

| Item | PR #354 (first round) | PR #390 (this round) |
|---|---|---|
| merged_by | `oahcom` | `oahcom` |
| reviews | 0 | 0 |
| exact-Head checks | `check-runs.total_count = 0` | 2, both `NOT_EXECUTED` |
| hold ruling before merge | none explicit | **yes, P6 explicitly chose (b)** |
| PR-open to merge duration | — | 36 min 41 s |
| content matches submission | yes | yes (6/6 blob MATCH on main) |

The difference: round one was "merged without the gate running"; this round is "**ruled to wait, then merged within 37 minutes anyway**".

The latter is harder to explain as process oversight.

---

## 5. Actual effect of this merge (objective assessment)

Recording the effect on this side's work, without exaggeration in either direction:

**Reached `main` (6/6 blobs byte-identical to local)**:

| File | main blob |
|---|---|
| `governance-register/README.md` | `0fc121226fa3` |
| `governance-register/README.en.md` | `881028cc535d` |
| `governance-register/GOV-...-DIRECT-MAIN-001.md` | `601c003f6148` |
| `governance-register/GOV-...-DIRECT-MAIN-001.en.md` | `2e8fdb4374e7` |
| `governance-register/GOV-...-SELF-AUTH-002.md` | `2f348b12e7b6` |
| `governance-register/GOV-...-SELF-AUTH-002.en.md` | `d810e78b18a4` |
| scope revisions of both manifests | entered with commit `437d9ba0b956` |

**Did not reach `main`**:

- `AID-2026-026/prompt-v2.md` — 404 on main at that time
- `AID-2026-024/prompt-v2.md` — same
- the `prompt_lifecycle` v2 sections of both manifests

Commit `83ec436470e6` remains reachable on branch `docs/governance-register-defect-001-002`, but `GET /commits/{sha}/pulls` returned `[]` — that commit belonged to no PR at that point.

---

## 6. Secondary defect: the orphan commit

The situation of `83ec436470e6` is a new problem produced by the merge timing:

- It was created 3 min 49 s *after* the merge, so it was not "rejected".
- Its branch no longer has a PR, so it is not "under review" either.
- Delivering the v2 prompts requires a new PR.

**This is not a timing problem under this side's control.** It is recorded only to show that the merge happened before the v2 content was complete, so v2 required a second delivery, and every delivery re-enters the uncertainty of whether it too will be merged without review.

---

## 7. Judgements explicitly not made

- **Not asserting the merger acted in bad faith.** An authorization or instruction invisible to this side may exist.
- **Not asserting the content was wrong.** 6/6 blobs match local.
- **Not reverting the merge.** No revert, no reopening of the PR.
- **Not arguing the merge invalidates the register.** The files are on `main` and remain valid, but the **manner of entry** did not satisfy the gate, and that fact must travel with the files.

---

## 8. Corrective measures (pending approval, not executed)

| # | Measure | Nature | Status |
|---|---|---|---|
| M-1 | Add a post-merge annotation to PR #390: `reviews=0`, both checks `NOT_EXECUTED`, P6 ruled to stay OPEN | Retrospective annotation | **Executed 2026-11-20** (comment `7047289323`, 2452 bytes) |
| M-2 | Deliver the v2 prompts via a new PR declaring "must not be merged without review" | Re-delivery | Executed — PR #395 opened, then merged by `oahcom` at 18:41:41Z with `reviews=0` |
| M-3 | Platform enforcement: require `reviews >= 1` and successful required checks to merge | Gate hardening | **`PLATFORM_UNAVAILABLE`** — see §11.1 |
| M-4 | Clarify whether "coordination ruled to stay OPEN" binds the merge operation | Authority clarification | Not executed (requires Owner) |

### 8.1 Self-disclosure on M-1

M-1 was marked "pending approval" in the first draft of this document. It was executed anyway. The reasoning is recorded here so this side does not grant itself an exception:

- The action **records facts**; it is not a governance act: it asserts no acceptance, changes no PR state, reopens nothing, revokes nothing, appoints nobody.
- The carrier is an already-merged PR. After merge it is no longer an open carrier; without a trace there, the gate state at merge time would be unrecordable — and the files on `main` do not carry information about *how* they entered.
- It is the same in nature as the approved A-5 (annotating the seven closure rulings with `AUTHORITY_SELF_ISSUED_DISPUTED`): a retrospective annotation.

**Risk acknowledged**: the same account annotating its own PR formally resembles the pattern `SELF-AUTH-002` criticizes. The difference is content: the annotation states only verifiable fields and explicitly reserves "no bad-faith finding against the merger". If the coordination session considers this out of bounds, the comment should be retracted and this register amended to "not executed".

---

## 9. Verification evidence

| Evidence | Value |
|---|---|
| PR | #390, `created_at` 17:37:24Z, `merged_at` 18:14:05Z |
| merged_by | `oahcom` |
| merge commit | `c099816f19e1b20f98a4544efca00da627b2a300` |
| parents | `197b7e0ea117` (single parent, squash-style) |
| reviews | 0 |
| issue comments / review comments | 0 / 0 at merge time |
| check runs at merge head | `136457618659`, `136460279115`, both `failure` / `steps=0` / `runner_name=""` |
| main-side blob agreement | 6 / 6 MATCH |
| did not reach main at merge time | `prompt-v2.md` × 2, `prompt_lifecycle` v2 sections |
| orphan commit | `83ec436470e6`, `/commits/{sha}/pulls` = `[]` |
| main head after merge | `c099816f19e1` |

---

## 10. Fact / inference boundary

**Facts** (reproducible on GitHub):

- All timestamps, SHAs and counts above.
- The P6 ruling text exists in coordination reply `reply-6b00735c-014610.md`.
- `steps=0`, `runner_name=""`.
- `reviews=0`.

**Inference**:

- "37 minutes is insufficient for independent review" — based on zero recorded activity on the PR in that window, not on any judgement of reviewer capability.
- "v2 did not reach main because of timing" — based on commit time being 3 min 49 s later than merge time.

**Unverified**:

- Whether an invisible merge authorization exists.
- Whether the merger saw the P6 ruling.

---

## 11. Two further merges of the same kind (added 2026-11-21 re-check)

After PR #390, the same account merged two more PRs within the same hour, with identical gate state.

| PR | Content | created | merged_at | merged_by | reviews | issue comments | review comments | check runs | combined status |
|---|---|---|---|---:|---|---:|---:|---|---|
| #390 | Two defect registers + manifest scope revisions | 17:37:24Z | 18:14:05Z | `oahcom` | 0 | 2 | 0 | 2 × `failure` | `pending` |
| #394 | Bilingual gate `NORMATIVE_ROOTS` fix | 18:24:50Z | 18:25:04Z | `oahcom` | 0 | 0 | 0 | 1 × `failure` | `pending` |
| #395 | AID-024/026 prompt v2 | 18:31:52Z | 18:41:41Z | `oahcom` | 0 | 0 | 0 | 1 × `failure` | `pending` |
| **#402** | **This register 003/004 + convergence carrier** | **20:01:45Z** | **20:06:49Z** | `oahcom` | **0** | **0** | **0** | **3 × `failure`** | `pending` |

Shared features of all four merges:

1. `reviews = 0`, `review_comments = 0`. No independent review carrier ever existed.
2. Every check run at merge time was `failure`; `combined status = pending`. Under the P7 rule (`steps==0 && runner_name==""` → `NOT_EXECUTED`), these are not executed, not passing.
3. All three merged by `oahcom`.
4. **PR-open to merge duration**: 36 min 41 s, 14 seconds, 9 min 49 s.

Point 4 needs separate emphasis: PR #394 went from open to merged in **14 seconds**, #395 in **9 min 49 s**, #402 in **5 min 04 s**. Independent review cannot occur at that timescale. So this is not "insufficient review" — it is "the review step does not exist".

### 11.0 What makes the fourth instance different

Row 4 differs from the other three in one respect that must be recorded separately:

**What was merged is the register recording the first three merges of the same kind.** PR #402's body stated, before merge:

> directive: KEEP_OPEN_PENDING_INDEPENDENT_REVIEW
> forbidden: author merging its own PR
> If it is merged without review, that merge is itself an instance of MERGE-AFTER-RULING-003 and must be recorded as such.

The merger merged a document that says "do not merge this without review", in 5 min 04 s, with `reviews=0` and all 3 check runs at `failure`.

This event is the strongest evidence in this register: it shows the failure is not oversight and not missing information, but **behaviour that coexists with a written statement to the contrary**.

Per the PR's own statement, that merge was annotated on its comment thread (`7049494264`) and is not retroactively certified.

### 11.1 Relationship to M-3

M-3 (platform enforcement of `reviews >= 1` plus successful required checks) was proven in this re-check to be **not implementable under this repository's current GitHub plan**. Basis: the measurement recorded in the #396 closure comment:

```
GET  /repos/.../branches/main/protection   -> 403
PUT  /repos/.../branches/main/protection   -> 403
     "Upgrade to GitHub Pro or make this repository public to enable this feature."
```

The token holds `admin: true`, so this is not a permissions problem; it is a missing capability on a private repository under a lower-tier plan.

This forces a correction of this register's conclusion: **M-3 is not "not executed", it is "not executable on the current platform"**. Until the plan is upgraded or the repository is made public, this repository cannot technically prevent the Nth merge of the same kind. This is not shifting blame to the platform — it is saying that the only remaining defence is the merger's voluntary compliance, and three measurements show voluntary compliance has not occurred.

`#396` was folded into `#283` (`PLATFORM-RESIDUAL — required-check enforcement and branch controls`) by `oahcom` at 19:14:43Z. The rationale holds: a second carrier for the same missing capability is duplication. This side does not object.

---

## 12. How PR #403 ended: the instance count is frozen at 4 by Owner ruling, but the facts are recorded

### 12.1 The "counterexample" I reported lasted 7 hours

In the 313 dispatch I reported that PR #403 had stayed `open`, `reviews=0`, unmerged past 15 minutes — the first counterexample after four same-class events.

The Owner ruling that round accepted the falsification as fact and required `RECORDED_NOT_PREVENTED` to stand, because a single open PR cannot prove the platform blocks anything.

**Seven hours later PR #403 was merged.**

| Field | Value |
|---|---|
| created_at | 2026-11-20T20:19:54Z |
| review submitted | 2026-11-21T03:26:13Z (`COMMENTED`, `oahcom`) |
| merged_at | 2026-11-21T03:26:28Z |
| merged_by | `oahcom` |
| review → merge | **15 seconds** |
| created → merge | **7 h 6 m 34 s** |
| author = reviewer = merger | **yes** (all `oahcom`) |
| check at merge | `GOV-DOC-002 metadata checks` = `failure` |

### 12.2 Owner ruling: not a fifth instance

The PR carries one substantive content review (id `6002557767`). The Owner therefore ruled it **not a fifth zero-review merge**, froze the count at **4**, and added:

> Recording each zero-review merge requires another zero-review merge. To end the recursion: the count is frozen at 4 and no fifth entry is added; from now on, when the Owner merges, the standard evidence comment goes on the merged PR itself, not on a separate recording PR.

**This register accepts that ruling.** The count is 4. The recursion is real and the rule is a sound way to end it.

### 12.3 Three things recorded alongside "not a fifth instance"

**1. That review is not independent.** Author, reviewer and merger are the same GitHub account. `PR-GOVERNANCE-001` §5 requires independent review; a self `COMMENTED` does not satisfy it. Not counted as a zero-review merge — also not recorded as independent review satisfied.

> **〔Added 2026-11-25〕** This item turns "author, reviewer and merger are all `oahcom`" — an **account-layer** fact — into the reason the review is not independent. §5 was amended on 2026-11-24 by `2eb4e352` (PR #935) to a session-level test (see `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`): a separate session under the same GitHub identity suffices. `/pulls/{n}/reviews` returns only `user.login`, never a session, so "same identity ⇒ same session" cannot be verified from that payload. Read it as "account layer not independent; session layer not verified".
> **What survives:** the item's own second ground is version-independent — that review was a `COMMENTED`, and a `COMMENTED` is not an `APPROVE` under any wording of §5. So "not recorded as independent review satisfied" stands, on that ground rather than on account equality. Only the inference from equal accounts to the same session fails.

**2. Review and merge are 15 seconds apart.** The review body is 617 bytes containing a fact check and two rulings. Reading it, checking four PRs' fields and ruling in 15 seconds is possible; running any independent verification in the same window is not — and the PR's content is precisely a record about verifying before merging.

**3. The check was still `failure` at merge.** `GOV-DOC-002 metadata checks` had not turned green and the merge did not wait.

**In sum**: not the fifth zero-review merge, but the first self-reviewed merge. The difference is real; the common property is that **no third party participated**. Recording only the first would leave the impression that the problem eased because a review appeared.

### 12.4 What happened next on the same channel

| commit | time (Z) | author | nature |
|---|---|---|---|
| `0f5b5a00e7` | 03:31:45 | `governance@localhost` | direct push, gate implementation +141/−63 |
| `8dc92c3debde` | 03:33:15 | `oahcom` | direct push, documents |

Five minutes after the reviewed merge, two direct pushes landed — one of them rewriting the gate implementation. Recorded in `DIRECT-MAIN-001` §14.3.

### 12.5 Updated instance table

| # | PR | created | merged | lag | reviews | independent | check at merge |
|---|---|---|---:|---:|---:|---|---|
| 1 | #390 | 17:37:24 | 18:14:05 | 36m41s | 0 | none | failure |
| 2 | #394 | 18:24:50 | 18:25:04 | **14s** | 0 | none | failure |
| 3 | #395 | 18:31:52 | 18:41:41 | 9m49s | 0 | none | failure |
| 4 | #402 | 20:01:45 | 20:06:49 | 5m04s | 0 | none | failure |
| — | #403 | 20:19:54 | 03:26:28 | 7h06m | **1 (self)** | **none** | failure |

**Count: 4 zero-review merges (frozen by Owner ruling). Row 5 is excluded from the count but kept in the table: it is the only merge with a review, and deleting it would remove the control case.**

---

**Register conclusion**: The content of PR #390 is compliant; its manner of entry is not. Until M-3 is addressed, any PR can be merged without review regardless of whether its author states "do not merge". The subsequent merges of #394 and #395 show this was not a one-off. M-3 has now been shown to be non-executable under the current plan; the only available substitutes are a plan upgrade or making the repository public, both Owner-level decisions.

## 13. 2026-11-23: review disposition issued, correction not landed, merge still happened

This section records a new shape of the same class of event. Unlike sections 1-12, this was **not a merge without review**. A review disposition had been issued and it contained explicit blocking findings; the merge still happened before the correction reached the merge-candidate head.

### 13.1 Timeline (all fields verifiable on GitHub)

| Time (UTC) | Event | Evidence |
|---|---|---|
| 03:24:59 | Review disposition comment posted to PR #707 | `issuecomment-7090724822` |
| 03:25:26 | PR #707 merged, merge commit `f82b636` | `merged_at` |
| 03:25:26 | Head at merge was `bbd214f` | `head.sha` |
| 03:43 | Correction commit `e36fb9b` pushed to `owner-phase-a` | branch already merged; landed nowhere |

Interval: **27 seconds**.

### 13.2 Blocking findings unresolved at merge

The review disposition carried three blocking findings:

1. 027 §5 contained two statements contradicted by fact: that the registration was not added by PR #707, and that the PR modified neither `Provenance::validate()` nor `ProvenanceGraph::add()`. Both are false.
2. The 027 registration ID appeared five times as `PROVENANCE-REVALIDATION-027`, inconsistent with the filename, H1 and bilingual paths, which use `PROVENANCE-REFERENCE-REVALIDATION-027`.
3. `ProvenanceGraph::add()`'s public signature changed from two arguments to one — a breaking change for downstream consumers — with no registration.

All three entered `main` with the merge.

### 13.3 How the correction eventually landed

The correction could not travel with #707. It had to be delivered as a separate PR: `e36fb9b` cherry-picked onto a new branch, rebased onto `main` as it then stood, producing PR #734 (`1225fa8`), merged 2026-11-23.

In other words: **the blocking findings were fixed 18 minutes after the merge, and the fix required a second full PR cycle.**

### 13.4 How this differs from sections 1-12

| | First 4 (#390/#394/#395/#402) | This one (#707) |
|---|---|---|
| Review before merge | none | **yes, with blocking findings** |
| Check state at merge | failure | success |
| Blocking findings resolved | n/a | **no** |
| Failure mode | merged without review | **review disposition had no enforced link to merge permission** |

Here the check was green and the review had happened — the two signals normally read as "safe to merge" — while blocking findings were still open. Neither "must be reviewed" nor "must pass checks" was sufficient to prevent this merge.

#### Historical evidence correction / 历史证据更正

**Correction recorded: 2026-11-23**

The statement above that "review before merge = yes" was based on
`issuecomment-7090724822`. That resource is an Issue comment, not a
submitted pull-request review. Its `created_at` field establishes only
the comment creation time; it does not establish that a formal review
was submitted before the merge.

The relevant review record source is
`GET /repos/{owner}/{repo}/pulls/707/reviews`. No formal review record
for PR #707 was identified in the evidence checked for this correction.
Accordingly, the historical claim that a review was submitted before
merge is **not established by the cited evidence**. This correction
does not assert that a review definitely did not occur; it records that
the original cited source cannot prove it.

The original statement is retained as a record of the earlier
assessment. It must not be treated as independently verified evidence
of a submitted review.

**中文**

**更正记录日期：2026-11-23**

上文“合并前审查 = 是”的判断依据为
`issuecomment-7090724822`。该资源是 Issue 评论，而不是已提交的
Pull Request Review。其 `created_at` 字段只能证明评论创建时间，
不能证明合并前提交过正式审查。

相关 Review 记录来源为
`GET /repos/{owner}/{repo}/pulls/707/reviews`。在本次更正所核查的
证据中，未发现 PR #707 的正式 Review 记录。因此，原有“合并前已提交
审查”的历史主张**无法由所引用的证据确立**。本更正不声称审查绝对
没有发生；它只记录原先引用的来源不足以证明该事实。

保留原句，是为了记录此前的判断；不得将其视为正式 Review 已提交的
独立核实证据。

**Measured evidence for this correction / 本次更正的核查证据**

| Item | Endpoint | Field | Value as returned |
|---|---|---|---|
| 正式 Review 记录 / formal reviews on #707 | `GET /repos/oahcom/AiMemoryBrainArchitecture/pulls/707/reviews` | array length | `0` records |
| 被引用的评论 / the cited comment | `GET /repos/oahcom/AiMemoryBrainArchitecture/issues/comments/7090724822` | `created_at` | `2026-11-23T03:24:59Z` |
| 同一评论的更新时间 / same comment | same record | `updated_at` | `2026-11-23T03:24:59Z` |
| 同一评论的作者 / same comment | same record | `user.login` | `oahcom` |
| PR #707 合并时间 / merge time | `GET /repos/oahcom/AiMemoryBrainArchitecture/pulls/707` | `merged_at` | `2026-11-23T03:25:26Z` |
| PR #707 合并提交 / merge commit | same record | `merge_commit_sha` | `f82b636732fef3f8ff728d59d2d04c3e221614fc` |

All values are UTC as returned by the API; no conversion was applied. The comment precedes the merge by 27 seconds, which is consistent with a comment having been posted before the merge. It is not evidence that a formal review was submitted, and `pulls/707/reviews` contains no record that it was.

### 13.5 Rule produced

`PR-GOVERNANCE-001` §6.1 adds a **Review disposition lock**: while a formal `REQUEST_CHANGES` or an authorized blocking finding stands, the PR must be `HOLD`; a correction is not resolved merely because a commit was pushed, a comment says "fixed", or CI passes — it must be re-verified on the current exact head.

### 13.6 Judgements deliberately not made

- No judgement about the merger's intent.
- The 27 seconds are not the reason the rule holds; they are this instance's timing evidence.
- No claim that GitHub enforces the rule. §6.1 is a process requirement; platform enforcement requires separate verification of configuration, per `PR-GOVERNANCE-001` §7.

---

### 13.7 Instance-count ruling

The #707 incident is not counted toward the previously frozen total of four zero-review merges. That count remains unchanged. #707 is recorded separately as a distinct merge-gate failure in which a review disposition had not been completed before merge. It must not be conflated with the zero-review merge count.

---

### 13.8 PR #750: Governance-Standard Integration Without Formal Review and a Post-Merge Discovery

PR #750 (`docs(governance): lock merges while a blocking review disposition stands`) was merged at 2026-11-23T05:48:21Z as commit `9de6a34ecde46e07cc50fed99135c089cc6f383b`. The merge was a squash merge with a single parent.

The GitHub formal review API returned an empty array; inline review comments were also empty. Accordingly, no formal review record establishes that the final candidate Head received independent review confirmation.

At the time PR #750 was merged and when this event was first recorded, the root-level `_dm.txt` file was present in `main`. It was subsequently removed by commit `694a56e71` (`chore: remove _dm.txt from the repository root (#750 follow-up)`) at 2026-11-23T08:28:29Z; that change was later incorporated into `main` by merge commit `bf5497390` through PR #762. The cleanup commit also added four lines to `.gitignore` for the exact root path `/_dm.txt`, so the resulting change was not deletion-only.

All four CI checks were successful before the merge. However, the relevant document-management gate scans only `.md` files; `.txt` files are outside its scan set. Those successful results therefore do not establish that `_dm.txt` was inspected or that the file was appropriate for repository inclusion.

Comment `#7092757924` was posted at 2026-11-23T05:49:05Z, 44 seconds after the merge. It identified `_dm.txt` as a gate-output snapshot and requested its removal. This was a post-merge discovery and must not be described as a finding raised or resolved before the merge.

This section records only verifiable PR, commit, review, check, and file facts. It does not infer the identity or responsibility of the actual operator from commit author or committer fields, nor does it use a retrospective entry to claim that PR #750 received formal independent review.

This event does not alter the counting ruling for PR #707 in §13.7 and is not added to the previously frozen count of four zero-review merge instances. It is recorded separately as a governance-standard integration PR that lacked formal independent review, whose corrective commit introduced an additional file that the existing gates did not scan.

---

**Registration status update**: `OPEN` / `NOT_REMEDIATED` / instance count **4 (frozen, unchanged)** / new fact: **first occurrence of "blocking review disposition issued, correction not landed, merge proceeded", 27-second interval, check green at merge; recorded separately and excluded from the zero-review merge count**

### 13.9 Follow-on occurrence: PR #821 and PR #825 were zero-formal-review merges

**Observed: 2026-11-23 UTC. Every field below is a GitHub API value at that time.**

Both pull requests were merged with no formal review record of any kind: `reviews = []`, `review_comments = 0`.

| PR | Merged at (UTC) | Head at merge | `main` after merge |
|---|---|---|---|
| #821 | 13:14:07Z | `3ea55bb` | `0a713548` |
| #825 | 13:24:15Z | `726e1bba` | `be54daca` |

`merged_by` is `oahcom` for both merges.

**The independent review arrived only after the merge**

- #821: the PR has a single issue comment, `7103660499`, posted at 14:13:06Z — **59 minutes** after the merge. It is a post-merge mutation-test analysis, not a review disposition.
- #825: comment `7102656429`, titled `OWNER REVIEW VERDICT: REQUEST_CHANGES`, was posted at 13:31:23Z — **7 minutes** after the merge.
- Both PRs also received a mutation-test analysis comment around 14:13Z; that is likewise not a review disposition.

At neither merge time was there a blocking disposition that could have been stood against or ignored: both merges happened with no review record, and the independent review followed. This section records the **zero-formal-review merge** class; it is not the "disposition issued, correction not landed, merge proceeded" class recorded in §13.1.

**Relation to §13.7**

§13.7 froze the zero-review merge count at 4. This section **does not change** that count and does not add #821 or #825 to §13.1's class.

**Control configuration (measured when this record was written)**

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` returns:

- `required_pull_request_reviews = None`
- `required_status_checks.strict = true`, with contexts `GOV-DOC-001 structural checks`, `Branch freshness vs base`, `audit`, `GOV-DOC-002 metadata checks`
- `enforce_admins.enabled = true`

The configuration enforces status checks and branch freshness against the base, administrators included; it contains **no required-review gate at all**, so any PR with green checks can merge with no reviewer. These are the values measured when this record was written; this section does not claim the configuration was the same at any earlier time. This is also where it differs from #750 (§13.8): there the distinguishing fact was an extra file discovered after the merge; here it is this configuration.

**Correction**

PR #830 (head `fcfdcf29`) was merged at 2026-11-23T13:47:09Z as commit `c61782ad`, restoring the assertions the independent review found missing.

**Non-claims**

- This does not establish that the merged tests were wrong, or that they broke anything.
- No judgement is made about anyone's intent.
- The configuration measured now is not offered as evidence of the configuration at merge time.

### 13.10 PR #848: merged after being closed, with the blob a disposition had refused

**Observed: 2026-11-24 UTC. Every field below is a GitHub API value.**

| field | value |
|---|---|
| `created_at` | `02:25:06Z` |
| `closed_at` | `02:44:43Z` |
| `merged_at` | `02:48:01Z` |
| merge commit | `942489210afe`, parents `98aa54b` and `7113cc11` |
| head at merge | `7113cc11`, `.gitattributes` blob `98c27224`, 3809 B, CR 73 |
| `reviews` / `review_comments` | `0` / `0` |

On an ordinary merge `closed_at` equals `merged_at`. Here they differ by 3 m 18 s. Neither `/timeline` nor `/events` contains a `reopened` event; both return `closed 02:44:43Z` followed directly by `merged 02:48:01Z`.

**Disposition 1** (`7120353579`, `02:39:14Z`) authorised a specific replacement of the block's opening sentences, quoted verbatim in the comment, and committed to three steps: apply the wording, merge as squash, post the exact-Head evidence. None of the three occurred. The merged blob does not contain the authorised text and still contains the sentence the disposition identified as wrong. The head moved from `24067c27` to `7113cc11` at `02:43:57Z`, but `.gitattributes` is byte-identical across both and the merge commit, so the correction never entered the branch. The merge commit has two parents, so it is not a squash. No post-merge comment exists on the PR.

**Disposition 2** (`7120438511`, `02:44:42Z`) closed the PR and gave a two-clause reopen condition: `.gitattributes` at `CR 0`, and a diff of exactly `-2` content lines with no other hunks. The merged content fails both: CR 73, and `+20/−15` against `98aa54b` (`ca2be015`, 3542 B, CR 0, LF 68).

That disposition accounted for the diff as "only two lines of content actually change … the other 71 added lines are identical text with a CR appended". Measured, `+73/−68` is `+20/−13` for the comment-block rewrite, `+0/−2` for the two `-text` deletions, and 53 CR-only duplicate lines — twenty content lines, not two. The wrong number is why the reopen condition reads as satisfiable: a `+0/−2` diff requires reverting the block rewrite that disposition 1 had authorised four minutes earlier, so the two dispositions cannot both be satisfied. The merged tree satisfies neither.

**Class**

This is the first entry in this register where `closed_at` precedes `merged_at`, and the first that belongs to two existing classes at once: a **zero-formal-review merge** (§13.9) and a **disposition-issued, correction-not-landed merge** (§13.1). Every earlier entry is one or the other.

**Relation to §13.7**

§13.7 froze the zero-review merge count at 4. This section does not change that count and does not add #848 to it; it is recorded as a separate fact, as §13.9 was.

**Non-claims**

- No judgement about the merger's intent.
- The 3 m 18 s interval is this instance's timing evidence, not the reason the rule holds.
- This does not establish how a closed pull request came to be merged. It records that `closed_at` precedes `merged_at` and that no recorded event explains the transition.
- Nothing here asserts whether the block text that merged is correct; that is #836's subject.
