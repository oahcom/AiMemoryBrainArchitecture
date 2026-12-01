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

**Correction (2026-12-02): my earlier reading was taken from a stale `origin/main` ref and was
wrong.** The sentence is committed. Re-verified against `origin/main` after `git fetch`:

- `113b3885ac` — `docs(governance): converge Pillar A architecture decisions (AID-2026-707)`
  (`#2080`, `2026-12-01 23:52:14 +0800`) — introduced the line into main.
- It is still present at the current `origin/main` = `3ed0f068f4`
  (`docs(owner): land the 2026-12-01 architecture rulings …`, `#2078`, `2026-12-02 00:20:32 +0800`):
  - `08-bmcp-protocol/protocol-index.md:203` —
    `**Status: DECIDED.** BMCP 1.2.17 is the sole authoritative Phase 1 protocol baseline.`
  - `08-bmcp-protocol/protocol-index.zh-CN.md:199` — `**状态：DECIDED。** …`
  - `13-engineering-decisions/decision-register.md` — row `C-DEC-008` marks BMCP `1.2.17` `DECIDED`.

That makes the case **stronger**, not weaker, because the landing work item disclaims its own
authority:

- `AID-2026-707/manifest.yaml` → `acceptance_authority: NOT_ASSIGNED`, `status: DISPATCHED`.
- `AID-2026-707/session-evidence.md` → "Owner acceptance is not recorded." and
  `| Owner acceptance | NOT_RECORDED |`.

And the same file that says `DECIDED` also says, in the same commit range:

- `**Status: CANDIDATE — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION.**` for the
  "Unified 1.2.17 Candidate Baseline Convergence Ledger (CANDIDATE)";
- `canonical current version: NOT DECLARED` (`protocol-index.md:114`);
- document front matter `decision_status: Draft`, `verification_status: Unverified`,
  `normative_status: Informative`, `canonical_status: Non-Canonical`, with the text itself stating
  that the `DECIDED` section "MUST NOT override or upgrade these metadata values".

So main currently asserts a `DECIDED` baseline, an unratified `CANDIDATE` ledger, and
`NOT DECLARED`, simultaneously.

**Lane E ruling recorded (as relayed by the operator on 2026-12-02).** The ruling invalidates the
`DECIDED` claim, sets the revert target to `CANDIDATE`, and keeps BMCP 1.2.17 usable as a **Phase 1
comparison baseline only**. Provenance caveat, checked rather than assumed: the cited file
`OWNER-RULING-bmcp-1217-status-2026-12-01.md` is **not yet in the repository tree** —
`git ls-tree -r origin/main | grep OWNER-RULING` returns only
`14-ai-development/adr/OWNER-RULING-ATTESTOR-ISSUER-SEPARATION-031.md` and
`14-ai-development/adr/OWNER-RULING-AUTHORIZATION-PRESENCE-GATE-025.md`. The ruling is therefore
recorded here as a **pending in-repo landing**, not as an audited authority. When it lands, replace
this paragraph with its commit and signer.

**Status: 待撤回** (`DECIDED` → `CANDIDATE`). Not edited by this lane: not this work item's file, and
the main checkout is out of scope.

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
