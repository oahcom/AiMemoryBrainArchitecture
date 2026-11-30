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
      verification_status: Verified
      last_verified_date: "2026-11-25"
      last_verification_note: "The body and every count are unchanged from the original measurement. The addendum added on 2026-11-25 retracts one inference in section 5 and one cost cell in section 7; it adds no measurement and changes no number."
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
    source: "14-ai-development/governance-register/GOV-NC-2026-11-21-SELF-REVIEW-007.md"
    en: null
    zh-CN: "docs/zh-CN/14-ai-development/governance-register/GOV-NC-2026-11-21-SELF-REVIEW-007.md"
---

# GOV-NC-2026-11-21-SELF-REVIEW-007 — The "fix" for zero-review merges is one account reviewing itself

> **〔Added 2026-11-25〕** The title names the defect by account identity ("one account reviewing itself"), i.e. it uses "author and reviewer are the same GitHub identity" as the reason for "the review is not independent". Section 5 was amended on 2026-11-24 by `2eb4e352` (PR #935) to a session-level test (see `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`): a different session under the same GitHub identity is an independent review. `/pulls/{n}/reviews` returns only `user.login`, not the session, so the step "same identity ⇒ same session" cannot be verified from that payload. This should be read as **"account layer not independent; session layer not verified"**. **What survives is the measured defect**: in all six merges the sole review was a `COMMENTED` from the same account, at 13–74 second intervals — that is unaffected by the version of section 5, because a `COMMENTED` review is not an `APPROVE` under any wording. **What does not survive is** the step "same account ⇒ same session". The title text is left unchanged because it has entered indexes and cross-references.

- Register ID: GOV-NC-2026-11-21-SELF-REVIEW-007
- Status: `ACCEPTED` / `SELF_REVIEW_IDENTIFIED` / S-2 `APPROVED_IN_PRINCIPLE / IDENTITY_NOT_ASSIGNED`
- Defect class: Governance Conformance — Independence of Review
- Severity: High
- Found at: 2026-11-21T05:50Z
- Prior register: GOV-NC-2026-11-20-MERGE-AFTER-RULING-003 (zero-review merges, count frozen at 4)
- Related: PR-GOVERNANCE-001 section 5 (independent review), the incidental ruling in the #403 review, GOV-NC-2026-11-20-CI-NOT-EXECUTED-005

---

## 1. Bottom line

The four "zero-review merges" recorded in `MERGE-AFTER-RULING-003` share one observable feature: `reviews = 0`. **That feature is gone.** It has been replaced by a worse shape:

**The author submits a review in `COMMENTED` state, then merges their own PR within 13–74 seconds.**

| PR | author | sole reviewer | merger | review → merge |
|---|---|---|---|---|
| #403 | `oahcom` | `oahcom` | `oahcom` | **15 s** |
| #404 | `oahcom` | `oahcom` | `oahcom` | **40 s** |
| #408 | `oahcom` | `oahcom` | `oahcom` | **74 s** |
| #409 | `oahcom` | `oahcom` | `oahcom` | **13 s** |
| #413 | `oahcom` | `oahcom` | `oahcom` | **24 s** |
| #414 | `oahcom` | `oahcom` | `oahcom` | **20 s** (2nd review → merge) |

All six satisfy `author == sole reviewer == merger`.

This is not "insufficient review". It is **review reduced to a filled-in field**. The `reviews >= 1` metric can now be satisfied by a single account in a dozen seconds, while the independence section 5 requires has not increased by one unit.

> **〔Added 2026-11-25〕** The second clause makes "a single account satisfies the count in a dozen seconds" the reason for "the independence section 5 requires has not increased", i.e. it grounds a review-layer conclusion in an account-layer fact. Section 5 was amended on 2026-11-24 by `2eb4e352` (PR #935) to a session-level test (see `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`): a different session under the same GitHub identity is an independent review. `/pulls/{n}/reviews` returns only `user.login`, not the session, so the step "same identity ⇒ same session" cannot be verified from that payload. This should be read as **"account layer not independent; session layer not verified"**. **What survives is the first clause's measurement**: `reviews >= 1` can be satisfied by a single account in a dozen seconds; that upper bound on the count has not moved. **What does not survive is** deriving "independence did not increase" directly from "a single account" — that step needs sessions to be distinguishable, and the payload does not provide them.

---

## 2. Why this is not a duplicate of MERGE-AFTER-RULING-003

The two registers describe different failure modes, and the new one is **invisible** under the old measure:

| | MERGE-AFTER-RULING-003 | this register |
|---|---|---|
| Observable feature | `reviews == 0` | `reviews == 1`, but reviewer == author |
| Under a `reviews >= 1` metric | violating (visible) | **conforming (invisible)** |
| Where the defence sits | platform required review (M-3) | platform required review **cannot catch it** — it counts people, not whether the identities are the same |

Key point: `MERGE-AFTER-RULING-003` section 11.1 already established that M-3 is unimplementable on the current plan (branch protection API returns 403). **But even if M-3 shipped tomorrow, the six instances recorded here would still pass** — a `COMMENTED` review is not an approval at all, so it never enters M-3's jurisdiction.

In other words: fixing M-3 does not fix this register.

---

## 3. Causal chain: this is the mechanical consequence of the Owner's own ruling

The instance count in `MERGE-AFTER-RULING-003` was frozen at 4 on the strength of the incidental ruling inside the #403 review (review id `6002557767`, 2026-11-21T03:26:13Z):

> ### Incidental ruling: a register must not self-propagate
> 1. The "zero-review merge" instance count is **frozen at 4**; no fifth entry.
> 2. From now on, when the Owner performs a merge, leave the standard evidence comment **on the PR being merged itself** (commands, exit codes, verification conclusion); **do not open a separate PR just to record it**.

That ruling is reasonable in itself — it removes the recursion where recording a zero-review merge required another zero-review merge. But it specified a **carrier** ("leave the evidence comment on the PR being merged") without specifying that the comment's identity must differ from the mergee's.

What followed: on every merge since, the Owner left a substantive evidence comment on the merged PR, **submitted through the review API** rather than as an issue comment. `reviews` therefore went from 0 to 1, and the `reviews == 0` violation signature disappeared.

`#414` carries both carriers side by side, which makes the contrast directly visible:

- 5 issue comments (`05:13:40`, `05:14:51`, `05:24:48`, `05:35:09`, `05:48:50`)
- 3 reviews (`04:56:22`, `05:27:21`, `05:41:38`)

Same account, two channels, both containing an "Owner run report". **The times the review channel was chosen are exactly the times `reviews >= 1`.**

> **〔Added 2026-11-25〕** The sentence uses "same account" as its skeleton to make the two carriers (issue comment and review) equivalent, attributing the review channel's effect on the count to account sameness. Section 5 was amended on 2026-11-24 by `2eb4e352` (PR #935) to a session-level test (see `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`): a different session under the same GitHub identity is an independent review. `/pulls/{n}/reviews` returns only `user.login`, not the session, so the step "same identity ⇒ same session" cannot be verified from that payload. This should be read as **"account layer not independent; session layer not verified"**. **What survives is** the relation between carrier and count: on `#414` the 5 issue comments and 3 reviews coexist and only the latter enter the `reviews` count — that carrier fact is independent of section 5. **What does not survive is** "same account" serving as the argument for "the two channels are equivalent": if the sessions differ, two reviews may come from different sessions, and account sameness proves nothing about that.

This register does not find that this was intentional evasion. The evidence shows only that the ruling changed the carrier, the carrier changed the count, and the count changed the visibility of the violation.

---

## 4. Review quality and review independence are two separate questions

It must be recorded fairly: these six reviews **are not empty shells**. On content they are more thorough than most real reviews.

| PR | What the review actually contains | Did it find a real problem |
|---|---|---|
| #403 | verifies four facts, freezes the count, issues the incidental ruling | yes (the ruling itself) |
| #404 | independent checkout, real run: `roots 9 / exempt 20 / uniq 20 / missing []` | yes |
| #408 | four behaviours measured, including the bypass test "new unpaired normative source → EXIT=2" | yes |
| #409 | reproduces the AC-5 correction, **and publicly retracts its own prior misjudgement** | yes (self-correction) |
| #413 | five behaviours measured, including injected `pull_request + self-hosted` violation detection | yes |
| #414 | **2 of 8 cases came out opposite to the author's stated expectation; ruled "cannot merge"**; re-ran 9 cases after the author fixed it | yes (rejected and forced a change) |

`#414` deserves separate mention: the first review (`04:56:22`) states plainly "2 of 8 cases came out opposite to what you wrote; cannot merge", the PR then gained commit `ddd4150b`, and the second review (`05:27:21`) confirms all nine pass **and corrects its own P2 misjudgement from the first review**. That flow did in fact stop a defect.

So this register's conclusion must be precise: **the problem is not review quality, it is the reviewing subject**. When one session produces the object under review, produces the review verdict, and executes the merge, no amount of rigour satisfies section 5's independence requirement — because nothing structurally prevents it from stamping its own work next time. `#414` shows it will reject itself, but that was a voluntary act, not a structural constraint.

---

## 5. Relation to existing conclusions

- **MERGE-AFTER-RULING-003**: the count stays frozen at 4 per the Owner's ruling; this register **does not change that count**. What it records is that the observable feature the count was built on no longer holds, so "4" is no longer a number that covers the current state.
- **CI-NOT-EXECUTED-005**: at all six merges the checks were `failure` / `NOT_EXECUTED`. The reviews say so honestly (#403: "this is not a CI PASS"). But reviewer and review-ee being the same person strips that statement of any external force.

  > **〔Added 2026-11-25〕** The sentence uses "reviewer and review-ee being the same person" — an **account-layer** fact read from `user.login` in `/pulls/{n}/reviews` (all six rows of the §1 table show reviewer and author as `oahcom`) — as the reason for a **review-layer** conclusion, namely that the statement "loses its external force". Section 5 was amended on 2026-11-24 by `2eb4e352` (PR #935) to a session-level test (see `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`): a different session under the same GitHub identity is an independent review. `/pulls/{n}/reviews` returns only `user.login`, not the session, so the step "same identity ⇒ same session" cannot be verified from that payload. This should be read as "account layer not independent; session layer not verified". **What survives is the measurement the sentence rests on**: at all six merges the checks were `failure` / `NOT_EXECUTED`, and #403's review body itself says "this is not a CI PASS" — both the disclaimer and its object are recorded facts. **What does not survive is** deriving "the declaration has no external force" from account sameness: if that review came from a different session under the same account, the external force is already present, and the payload cannot rule that out.

- **GATE-DEADLOCK-006**: the baseline `#408` introduced is one half of the deadlock's cause; `#414` fixed the gate's pair-move classification. Both were self-reviewed then merged, and the gate has since returned `EXIT=2` for **every** PR. The three stack: review not independent, gate not executed, gate permanently rejecting.

---

## 6. Facts versus inference

Facts:
- Every `author` / reviewer / `merged_by` / interval in the section 1 table comes from `/pulls/{n}`, `/pulls/{n}/reviews`, `/pulls/{n}/comments`.
- The ruling quoted in section 3 is the verbatim body of review `6002557767`.
- The review summaries in section 4 come from each review body.
- `#414` carries 5 issue comments and 3 reviews simultaneously, with the timestamps given.

Inference (**not made**):
- No finding that the Owner chose the review channel in order to make `reviews` equal 1. The ruling named a place, not a channel.
- No finding that the **content** of these six merges was defective. The `#414` instance shows the opposite.
- No proposal to change the count from 4 to 10. The counting basis itself has lost meaning; swapping the number fixes nothing.

---

## 7. Possible directions (none executed)

> **Added 2026-11-25 (citation currency).** The table below was written on 2026-11-21, when section 5 defined independence as a property of the GitHub identity. After the 2026-11-24 amendment independence is a property of the session, so:
>
> - S-2's cost is no longer "needs a second identity". One independent session suffices; a second identity is an optional carrier, not a precondition. The five requirements in section 7.1 therefore constrain the **carrier** — who writes the conclusion onto the PR — not the independence test itself.
> - S-2 is also no longer "the only structural option while M-3 is unavailable": under the current section 5 the requirement is satisfiable by a session, with no new account introduced.
> - The choice between S-1 and S-3 is unchanged.
>
> The original table is left in place so that rulings written against it stay readable.

> **Added 2026-11-25 (correction to the note above).** The closing sentence of the note above, "the choice between S-1 and S-3 is unchanged", does not hold and is corrected here; that sentence is retained. **S-1** tests identity equality (`reviewer == author`), whereas the current section 5 tests the session: a different session under the same identity *is* an independent review. Implemented as written, S-1 would also exclude valid session reviews, so its test must be restated as "did this session author or implement the change", at a cost above the table's "one paragraph". **S-3**'s script can read only the account (`user.login`, `commit_id`), not the session, so "a review from an author other than the PR author" would judge an independent same-identity review non-conforming — a class of false negatives outside section 5. It is at best an account-level proxy and cannot certify section 5. **The only thing unchanged:** neither is executed by this register.

| # | Approach | Cost | Note |
|---|---|---|---|
| S-1 | State in PR-GOVERNANCE-001 section 5 that a review where `reviewer == author` **does not count** toward section 5 | one paragraph | cheapest, but still a self-discipline clause with no platform enforcement |
| S-2 | Introduce a second account able to submit reviews (a person or an independent session), requiring section 5 reviews to come from a non-author identity | needs a second identity | **approved in principle by the Owner**; the only structural option while M-3 is unavailable |
| S-3 | Change the section 5 test from "does a review exist" to "does a review exist whose author is not the PR author and whose commit_id == head" | one script | automatable, can be wired into the gate |

None of the three is executed by this register. S-1/S-3 are normative and script changes that, by section 5's own requirement, need independent review; S-2 is an Owner-level decision.

### 7.1 S-2's status

In the ruling of 2026-11-21 the Owner approved S-2 in principle and set five minimum requirements:

1. the PR author and the independent reviewer are different identities;
2. the reviewer is not the PR's sole author identity;
3. the merger may not substitute their own review for independent review;
4. the reviewer must leave a traceable, substantive review conclusion;
5. `COMMENTED`, `APPROVED` and similar states cannot by themselves establish independence — the identity relationship must be checked too.

**But no second identity is appointed this round.**〔Added 2026-11-25: this sentence was written before the 2026-11-24 amendment, when "no second identity appointed" was read as "no independent review is obtainable". Under the current section 5 (`GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`, commit `2eb4e352`, PR #935) independence is decided by the **session**: a separate session may review independently under the same identity, so not appointing a second identity is **no longer** an obstacle. What survives is the rest of the sentence — no account may be designated out of thin air, and the existence of another account may not be presumed to carry authority, accountability and sustained participation.〕 Sponsor and accountable_owner are still `NOT_ASSIGNED`; a GitHub account cannot be designated out of thin air, and the existence of another account cannot be presumed to carry authority, accountability and sustained participation.

So S-2's actual state is:

```
APPROVED_IN_PRINCIPLE / IDENTITY_NOT_ASSIGNED / NOT_YET_OPERATIONAL
```

Until a second identity is formally designated and its accountability boundary established, **it must not be claimed that structural independent review exists**. The S-1/S-3 self-discipline clauses remain in force, but must not be described as a platform-enforced defence.

> **Added 2026-11-25 (citation currency).** The precondition of this paragraph was written on 2026-11-21, when section 5 tied independence to the GitHub identity, so "structural independent review" was written as conditional on **appointing a second identity**. That premise was amended on 2026-11-24 by `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036` (commit `2eb4e352`, PR #935): the current section 5 (`14-ai-development/PR-GOVERNANCE-001.md`, §5) makes independence a property of the reviewing **session** — "a session that did not author the change and did not implement it, and that reaches its conclusion from the artifacts rather than from the author's account of them" — not the existence of a second identity. The **trigger** of this paragraph therefore becomes: until one review meeting that session condition has been obtained, no claim of structural independent review may be made.
> **What survives:** the prohibition itself is unchanged — where independent review was not actually obtained it must not be claimed, and `COMMENTED`, or self-review inside the same context, must not be described as independent review. Only the fact that triggers it changes (from "no second identity appointed" to "no qualifying session review yet"). Original retained, not reworded.

---

## 8. How to recompute

```bash
TOK=...; R=oahcom/AiMemoryBrainArchitecture
for n in 403 404 408 409 413 414; do
  curl -s -H "Authorization: Bearer $TOK" https://api.github.com/repos/$R/pulls/$n \
    | jq -r '"\(.number) author=\(.user.login) merger=\(.merged_by.login) merged=\(.merged_at)"'
  curl -s -H "Authorization: Bearer $TOK" https://api.github.com/repos/$R/pulls/$n/reviews \
    | jq -r '.[] | "  review by \(.user.login) state=\(.state) at \(.submitted_at) commit=\(.commit_id[0:8])"'
done
```

Test: if `author == merger` and the only `user.login` among reviews is also `author`, section 5 independence does not hold.

> **〔Added 2026-11-25〕** This is an executable decision procedure that uses "the only `user.login` among reviews equals `author`" — an account-layer fact — as the test for "section 5 independence does not hold". Section 5 was amended on 2026-11-24 by `2eb4e352` (PR #935) to a session-level test (see `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`): a different session under the same GitHub identity is an independent review. `/pulls/{n}/reviews` returns only `user.login`, not the session, so the step "same identity ⇒ same session" cannot be verified from that payload. This should be read as **"account layer not independent; session layer not verified"**. **The test is now undecidable from the review payload, so it cannot be used as a gate** — the session information it needs is not in that payload, and run as written it would reject an independent session under the same identity, a false negative outside section 5. **The half that survives is**: a `COMMENTED`-only review is not an approval; "the sole reviewer is the author and that review is `COMMENTED`" still shows no approval was obtained, but that conclusion now comes from `state` and the approval count, not from identity equality.

---

**Register conclusion**: the failure mode recorded in `MERGE-AFTER-RULING-003` (zero review) has been replaced by a shape that conforms on the count and is equivalent on independence. Six measured instances all satisfy `author == sole reviewer == merger`, at intervals of 13–74 seconds. Review quality is high — `#414` even rejected itself — and that is precisely the point: the defence rests on voluntary restraint, not on structure. This register changes no existing count; it records that the feature that count depends on has lapsed.

> **〔Added 2026-11-25〕** This paragraph uses "all six satisfy `author == sole reviewer == merger`" — an account-layer triple — as the reason for "equivalent on independence". Section 5 was amended on 2026-11-24 by `2eb4e352` (PR #935) to a session-level test (see `GOV-REV-2026-11-24-INDEPENDENCE-IS-SESSION-LEVEL-036`): a different session under the same GitHub identity is an independent review. `/pulls/{n}/reviews` returns only `user.login`, not the session, so the step "same identity ⇒ same session" cannot be verified from that payload. This should be read as **"account layer not independent; session layer not verified"**. **What survives is** the interval measurement for all six (13–74 seconds), the review state (`COMMENTED`, not an approval), and the content-layer fact that `#414` rejected itself; **what does not survive is** the clause "equivalent on independence" — equivalence needs sessions to be distinguishable, and this register contains no session measurement.

**Owner ruling (2026-11-21)**: this register is accepted as a new failure mode, retained alongside 003, without rewriting 003's historical definition. Three prohibitions are stated: `reviews >= 1` must not be treated as sufficient for independent review; `COMMENTED` must not be treated as approval; M-3 is not a fix for this problem. S-2 is approved in principle, status `IDENTITY_NOT_ASSIGNED`.

The Owner also requires that two judgements be kept and neither used to cancel the other: **review content quality: high**; **independence of the reviewing subject: not established**.
