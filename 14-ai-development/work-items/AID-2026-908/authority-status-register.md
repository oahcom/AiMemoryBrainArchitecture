---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Observed facts are coordinator-reported from read-only inspection of local files and git history. Nothing in this register is an adjudication and nothing here is edited outside this work item."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-908 — Authority status register (不作为依据 / 待撤回)

Purpose: record what is **not** a valid authority claim, so no downstream document silently adopts
one. This is a register, not an adjudication. Nothing outside this work item is edited.

## 判定规则 applied

A claim of Owner authority counts only when all four hold: it is in version control (auditable), it
carries an identified signer, it does not self-authorise, and it is not contradicted by other in-repo
statements. **A pull-request number is not approval.** `DECIDED` written by an unattributed local
file is a claim, not a decision.

## A. `D:\code\opencode-supervisor\OWNER_RULING_20261201.md` — 不作为依据 · 待撤回

Independently re-verified on this machine (read-only):

- size **4938 B**, SHA-256 `bd7088117a20aa76dbfc3f24de197d7e722de2c9c5464710509ec51b72e607e6`
  — matches the circulated figure;
- created `2026-12-01 22:25:41`, last write `2026-12-01 23:19:45`.

Four disqualifiers, each sufficient on its own:

1. **Not in version control.** `git log --all --diff-filter=A -- "*OWNER_RULING*"` returns nothing;
   the file cannot be audited, diffed or pinned.
2. **Unsigned.** No signer identity, no signature, no signed timestamp.
3. **Self-authorising.** It establishes its own validity by citing `#2062` and `#1999`, both draft
   PRs. A draft PR cannot confer approval.
4. **Contradicted in-repo.** `ARCHITECTURE_ROADMAP.md:11` calls it a "candidate baseline";
   `04-memory-compiler/phase-3.8.7-e-1.2.17-…md:22` states "Owner approval not obtained".

Timing additionally breaks the provenance chain: created `22:25:41`, before the earliest citing commit
`22:54:26`, then rewritten at `23:19:45` after all four citing commits — the text those commits rest
on is not the text now on disk.

**Status: not evidence. Must not be cited, in this work item or anywhere downstream.**

## B. `08-bmcp-protocol/protocol-index.md` and `.zh-CN.md` — 待撤回

Observed content (4 `DECIDED` hits, lines 195/199/201/207), first hit verbatim:

> `**Status: DECIDED.** BMCP 1.2.17 is the sole authoritative Phase 1 protocol baseline.`

Where it actually exists: the **working trees** of `D:\code\AiMemoryBrainArchitecture` and
`D:\code\wt-aid707` only. Verified against history: `git grep -n "DECIDED" origin/main --
08-bmcp-protocol/protocol-index.md` returns nothing, the local main `HEAD` (`8492044f7a`) returns
nothing, and `git status --porcelain` reports both files as `M`.

So **no commit in this repository asserts that sentence.** It is uncommitted local text in two
checkouts.

**Status: 待撤回.** Not edited by this lane (not this work item's file, and the main checkout is out
of scope).

## C. `D:\code\chatgpt-session-ops\prompts\63-owner-ruling-20261201-doc-fold.md` — 待撤回

Prompt material outside the repository; line 19 reads `状态：OWNER DECIDED（权威裁决，立即生效）`.
Outside version control by construction.

## D. Other local files carrying the same claim — 待撤回

`D:\code\c3-contract-drift-report.md` (5458 B), `D:\code\.tmp\s2_p1.md` (20449 B), and copies of
`pillar-a-fgh-joint-signoff.md` under lane worktrees. All are outside tracked repository content and
are registered here only so they are not mistaken for evidence.

## E. This work item's own compliance

- `git grep -n "OWNER_RULING_20261201"` in this branch returns exactly **two** hits, both inside this
  register (the heading of section A and this line). No other file in this work item references the
  file, and no file in this work item cites it as authority.
- `git grep -n "DECIDED" -- "*.md"`, filtered to lines also mentioning `1.2.17`: **0 hits**.
- The deviation matrix cites PR `#2062` **only** as the source of candidate text it was compared
  against, with a provenance note; it asserts no approval and no `DECIDED` status.
- No PR number is treated as approval anywhere in this work item.

## F. What would count instead

Either of these, and only these:

1. the third ruling from the Owner lane session `ses_dcdf7e8adffeStegsZwCDxVic3`, landed in version
   control with an identified signer; or
2. an in-repository ADR that states the same decision.

Until then, BMCP 1.2.17 remains a **candidate** baseline in everything this lane writes.
