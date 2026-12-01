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
  - `13-engineering-decisions/decision-register.md` — rows `C-DEC-008` / `C-DEC-009` mark BMCP
    `1.2.17` / `1.3.0` `DECIDED`; a **separate and duplicated site**, registered in §B2.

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

**Lane E ruling — published in version control, not yet merged into `main`.** The ruling invalidates
the `DECIDED` claim, sets the revert target to `CANDIDATE` (`§2.3`), and keeps BMCP 1.2.17 usable as a
**Phase 1 comparison baseline only** (`§3.4`, `§5` 禁令). It is no longer an operator relay: it is
published at **commit `8415180cd5`** on `origin/docs/owner-ruling-gate-deadlocks` (verified:
`git branch -r --contains 8415180cd5` → that branch only; not an ancestor of `origin/main`).

Cite it in this reproducible form until it merges:

- `8415180cd5:14-ai-development/adr/OWNER-RULING-bmcp-1217-status-2026-12-01.md`
  — `§2.1` 五维机器判据, `§2.3` 回退目标 `CANDIDATE`, `§3.4` 候选基线与批准边界, `§5` 禁令.
- `8415180cd5:14-ai-development/adr/OWNER-RULING-bmcp-storage-contract-gaps-2026-12-01.md`
  — `§1` 条目 2 / 条目 9 / 条目 10, `§2.2`, `§4`, `§5`.
- `8415180cd5:14-ai-development/adr/OWNER-RULING-gate-deadlocks-2026-12-01.md`
- `8415180cd5:14-ai-development/adr/OWNER-RULING-bmcp-conformance-claims-2026-12-01.md`

**Citation rule until merge: a `CANDIDATE` basis, not audited authority.** The text is pinned and
reproducible, so it may be quoted and followed; it may not be described as landed authority, and no
`DECIDED` status may be re-derived from it.

Residual provenance defect, checked rather than assumed (front matter of all four files):

- only `OWNER-RULING-gate-deadlocks-2026-12-01.md` carries an explicit `approver: Project Owner`
  plus `decision_date: "2026-12-01"` — and it is `modification_status: Pending-Reapproval`;
- the other three declare `decision_status: Approved` **with no signer field at all**;
- `OWNER-RULING-bmcp-1217-status-2026-12-01.md` additionally lists evidence references pointing at a
  local, non-versioned Windows path (`D:\code\opencode-supervisor\EVIDENCE_OWNER_RULING_20261201.md`),
  i.e. at the very file section A disqualifies, and declares `canonical_status: Canonical` about
  itself.

That is exactly why the four rulings are cited here as a `CANDIDATE` basis: versioned and pinned, but
unsigned (3 of 4) and unmerged.

**Status: 待撤回** (`DECIDED` → `CANDIDATE`). Not edited by this lane: not this work item's file, and
the main checkout is out of scope.

## B2. `13-engineering-decisions/decision-register.md` — third `DECIDED` site · 待撤回

The third site is not a mirror of `protocol-index.md`; it is its own committed claim, and it carries
two independent defects. Read from `origin/main` = `24fdbd6ab2` (`13-engineering-decisions/decision-register.md`).

**Defect 1 — the claim is duplicated.** `C-DEC-008` appears twice, at `:87` and `:99`, byte-identical,
both `DECIDED`. The duplication is not limited to that row: `C-DEC-007`…`C-DEC-011` are each present
twice (two consecutive copies of the same five-row block, `:85–:91` and `:97–:103`). Counted:
**16 `C-DEC-` rows for 11 distinct ids.** `C-DEC-009` (`1.3.0` → Phase 2) is duplicated the same way at
`:88` and `:100`.

Introduced by `3ed0f068f4` — `docs(owner): land the 2026-12-01 architecture rulings …` (`#2078`).
Verified by walking the file's history: the parent revision `6425a5f5e0` has 6 rows / 6 distinct ids;
`3ed0f068f4` has 16 rows / 11 distinct ids. So the duplication entered with the same commit that
landed the rulings, and it is still present at the current head.

**Defect 2 — pull-request numbers used as evidence anchors.** Both duplicated rows cite
`证据锚点：`#2062`、`#1999`、`#2022``. `C-DEC-009` cites the same three. Per the rule stated at the top of
this register, **a pull-request number is not approval** — it is a review artifact, not a decision
record. So the row asserts a `DECIDED` terminal state whose entire evidence is three PR numbers, one of
which (`#2062`) is the draft PR this work item's matrix compares candidate text against.

Both defects are register-only findings. This lane does **not** edit `decision-register.md`, does not
propose an edit, and does not decide the scope of the correction — the ruling's `§3.1` 适用范围 and
therefore the scope of any fix belong to the adjudication, not to this work item.

**Status: 待撤回** — one `C-DEC-008` row and, per the Lane E ruling, `DECIDED` → `CANDIDATE`. The
duplicate block and the PR anchors are reported, not repaired.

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
- `git grep -n "DECIDED" -- "14-ai-development/work-items/AID-2026-908/*"`: **7 hits in 3 files**
  (register 5, patch plan 1, session evidence 1). None of them asserts the status: five quote the
  disputed sentence in order to refute it, and the rest name the claim (`DECIDED 无效`, `R-6`). The
  earlier "0 hits" line was wrong and is replaced by this count — the honest statement is "no
  occurrence asserts it", not "no occurrence exists".
- The deviation matrix cites PR `#2062` **only** as the source of candidate text it was compared
  against, with a provenance note; it asserts no approval and no `DECIDED` status.
- No PR number is treated as approval anywhere in this work item.

## F. What would count instead

The Lane E rulings now satisfy one of the two conditions and only partly:

1. **Published in version control** — yes: `8415180cd5` on `origin/docs/owner-ruling-gate-deadlocks`,
   four ADR files, each pinned by content hash in its own front matter. Reproducible today via
   `8415180cd5:14-ai-development/adr/<file>`.
2. **Merged into `main`** — not yet. Until it is, the ruling is a `CANDIDATE` basis.
3. **Carries an identified signer** — only for one of the four (`gate-deadlocks`: `approver: Project
   Owner`). The other three declare `decision_status: Approved` without an `approver` field.

So the remaining gap is narrow and factual: merge into `main`, plus an explicit `approver` on the three
files that lack one (or an in-repository ADR restating the same decision with a signer). Until both
hold, BMCP 1.2.17 stays a **candidate** baseline in everything this lane writes, cited with the full
`8415180cd5:…` form.
