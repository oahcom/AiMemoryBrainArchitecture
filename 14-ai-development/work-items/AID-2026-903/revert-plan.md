---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Superseded
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

> **SUPERSEDED:** This plan is superseded because #2080 rewrote the target files on `origin/main`, invalidating v1's deletion ranges and line-number assumptions (`commit 113b3885ac`; `08-bmcp-protocol/protocol-index.md`; `08-bmcp-protocol/protocol-index.zh-CN.md`).
> Use `revert-plan-v2.md` as the replacement plan. This file is retained as an audit record and must not be deleted.
> The executor must change this document's front matter `usage_status` from `Active` to `Superseded`.

# Revert Plan — BMCP 1.2.17 Phase 1 DECIDED Segment

## 1. Scope and Preconditions

This plan is conditional. It may be executed only after Lane E issues a ruling to return the 1.2.17 status to CANDIDATE. No execution is authorized before that ruling. Until then, this document remains Draft / Unverified.

Execution must occur in a separate commit, in the same commit as the ruling record. The ruling must specify the status wording, effective scope, and whether other files are included. If any of these details is absent, record `OPEN — evidence not supplied` and do not infer them.

The content targeted by this plan was introduced by `commit 779d3b51b1`, which changed three files by adding 15 lines each. The root Chinese index was not touched by that commit; this lane later added the matching 15-line segment for bilingual pairing (`commit 779d3b51b1`; `08-bmcp-protocol/protocol-index.zh-CN.md`).

## 2. Reversion Target

The planned operation is deletion of the 15-line Phase 1 segment from each of the four files below. The intended result is restoration of each file to its state before `commit 779d3b51b1` introduced the segment, including removal of the root Chinese paired copy (`commit 779d3b51b1`; `08-bmcp-protocol/protocol-index.zh-CN.md`).

| # | File | Current total lines | Planned deletion range | Segment heading line | First retained line after deletion | Planned total lines after deletion |
|---|---|---:|---|---|---|---:|
| 1 | `08-bmcp-protocol/protocol-index.md` | 339 | `:221-235` | `:221` `## Phase 1 Protocol Baseline (Owner decided, 2026-12-01)` | `:236` (becomes `:221`) `## Unified 1.2.17 Candidate Baseline Convergence Ledger (CANDIDATE)` | 324 |
| 2 | `docs/en/08-bmcp-protocol/protocol-index.md` | 337 | `:219-233` | `:219` same English heading | `:234` (becomes `:219`) same CANDIDATE ledger heading | 322 |
| 3 | `docs/zh-CN/08-bmcp-protocol/protocol-index.md` | 337 | `:219-233` | `:219` `## Phase 1 协议基线（Owner 裁决，2026-12-01）` | `:234` (becomes `:219`) `## Unified 1.2.17 候选基线收敛台账（CANDIDATE）` | 322 |
| 4 | `08-bmcp-protocol/protocol-index.zh-CN.md` | 335 | `:217-231` | `:217` same Chinese heading | `:232` (becomes `:217`) same CANDIDATE ledger heading | 320 |

Each deletion range consists of the segment heading through the blank line before the next `## ` heading, for 15 lines. After deletion, exactly one blank line must remain between the preceding paragraph and the next heading (`08-bmcp-protocol/protocol-index.md:221-236`; `docs/en/08-bmcp-protocol/protocol-index.md:219-234`; `docs/zh-CN/08-bmcp-protocol/protocol-index.md:219-234`; `08-bmcp-protocol/protocol-index.zh-CN.md:217-232`).

Item 4 is the paired copy added by this lane, not by `commit 779d3b51b1`. It corresponds to the Chinese mirror segment at `docs/zh-CN/08-bmcp-protocol/protocol-index.md:219-233`. It is included so that the root Chinese index returns to 320 lines (`docs/zh-CN/08-bmcp-protocol/protocol-index.md:219-233`; `08-bmcp-protocol/protocol-index.zh-CN.md:217-231`).

After deletion, `docs/en` and the root English file, and `docs/zh-CN` and the root Chinese file, are expected to differ only in the `bilingual_counterpart` front matter block (`08-bmcp-protocol/protocol-index.md`; `docs/en/08-bmcp-protocol/protocol-index.md`; `docs/zh-CN/08-bmcp-protocol/protocol-index.md`; `08-bmcp-protocol/protocol-index.zh-CN.md`).

## 3. `path:line` Reference Recalculation

The scan found 108 references to the four target files, counted before this file existed; the references listed in this file are not included in that number. After deletion, every reference whose target line is greater than the deleted segment's final line must be reduced by 15. A reference targeting a line within a deleted segment will no longer resolve in the working tree and must instead point to the historical version under `commit 779d3b51b1`, using that commit's blob and line numbers. It must not point to the current working tree (`commit 779d3b51b1`; `14-ai-development/work-items/AID-2026-903/recount-report.md`).

### 3.1 Directly Invalidated References — 7 Occurrences

All seven references are in `recount-report.md`. References into deleted segments must be redirected to the corresponding historical blob under `commit 779d3b51b1`.

| Reference location | Current target | Planned handling |
|---|---|---|
| `recount-report.md:352` | `08-bmcp-protocol/protocol-index.zh-CN.md:217-231` | Point to that file's blob under `commit 779d3b51b1`, lines `:219-233` |
| `recount-report.md:352` | `08-bmcp-protocol/protocol-index.zh-CN.md:221` | Point to the corresponding line in that historical blob |
| `recount-report.md:356` | `08-bmcp-protocol/protocol-index.zh-CN.md:217-231` | Point to that file's blob under `commit 779d3b51b1`, lines `:219-233` |
| `recount-report.md:360` | `docs/zh-CN/08-bmcp-protocol/protocol-index.md:219-233` | Point to that file's blob under `commit 779d3b51b1`, where the segment exists |
| `recount-report.md:362` | `08-bmcp-protocol/protocol-index.zh-CN.md:217-231` | Point to that file's blob under `commit 779d3b51b1`, lines `:219-233` |
| `recount-report.md:362` | `docs/zh-CN/08-bmcp-protocol/protocol-index.md:219-233` | Point to that file's blob under `commit 779d3b51b1` |
| `recount-report.md:364` | `08-bmcp-protocol/protocol-index.md:221-235` | Point to that file's blob under `commit 779d3b51b1`, lines `:221-235` |

The exact blob identifiers for any historical references not listed above are `OPEN — evidence not supplied` and must be resolved from `commit 779d3b51b1` before execution (`commit 779d3b51b1`; `recount-report.md:352-364`).

### 3.2 Numeric Line-Number Adjustments — 6 Occurrences

The following targets lie after the deletion range in the root English index. Their line numbers must be reduced by 15, except where the reference is explicitly to a historical commit and must retain that commit context (`recount-report.md:91-150`; `recount-report.md:336`).

| Reference location | Current target | Planned target |
|---|---|---|
| `recount-report.md:91` | `08-bmcp-protocol/protocol-index.md:288` | `:273` |
| `recount-report.md:93` | `08-bmcp-protocol/protocol-index.md:288` | `:273` |
| `recount-report.md:97` | `08-bmcp-protocol/protocol-index.md:269-284` | `:254-269` |
| `recount-report.md:99` | `08-bmcp-protocol/protocol-index.md:288` | `:273` |
| `recount-report.md:150` | `08-bmcp-protocol/protocol-index.md:288` | `:273` |
| `recount-report.md:336` | `08-bmcp-protocol/protocol-index.md:340-341` | `:325-326`, explicitly marked as belonging to `commit 1de64cdcab` |

The last reference already exceeds the current 339-line root English file. It refers to lines under `commit 1de64cdcab`; the historical commit context must remain explicit after recalculation (`recount-report.md:336`; `commit 1de64cdcab`).

### 3.3 Reference-Location Movement Within the Four Files — 68 Occurrences

There are 68 internal cross-references among the four files. Most referenced target lines fall between `:23` and `:215` and are not affected by the deletions. However, the line numbers where references occur will move if those reference lines are after a deletion point.

Examples include root English `:244→:229`, `:312→:297`, and `:336→:321`; root Chinese `:240→:225`, `:308→:293`, and `:332→:317`. The execution order must therefore be: delete the segment first, then rescan each file and recalculate reference locations. Do not perform bulk replacements using the old reference-location line numbers (`08-bmcp-protocol/protocol-index.md`; `08-bmcp-protocol/protocol-index.zh-CN.md`).

### 3.4 Unaffected References — 92 Occurrences

The remaining 92 references target lines before the deletion points and require no change (`08-bmcp-protocol/protocol-index.md`; `docs/en/08-bmcp-protocol/protocol-index.md`; `docs/zh-CN/08-bmcp-protocol/protocol-index.md`; `08-bmcp-protocol/protocol-index.zh-CN.md`).

## 4. Post-Reversion Contradiction Check

The current files already contain mutually inconsistent status descriptions. The planned deletion removes the Phase 1 segment containing the `DECIDED` statements and leaves the existing CANDIDATE descriptions. This is intended to eliminate the existing contradiction, not introduce a new one (`08-bmcp-protocol/protocol-index.md:195-240`; `docs/en/08-bmcp-protocol/protocol-index.md:193-238`; `docs/zh-CN/08-bmcp-protocol/protocol-index.md:193-238`; `08-bmcp-protocol/protocol-index.zh-CN.md:191-236`).

| File | Existing CANDIDATE / proposal-only statements | Statements in the planned deletion range |
|---|---|---|
| `08-bmcp-protocol/protocol-index.md` | `:195` (`Status: CANDIDATE — PENDING …`, including “does not establish an approved protocol decision”); `:236` (CANDIDATE ledger heading); `:240` (`Status: CANDIDATE — PENDING …`); `:336` (“the existing status remains CANDIDATE”) | `:225` (`BMCP 1.2.17 \| DECIDED`); `:228` (“the sole DECIDED protocol baseline for Phase 1”) |
| `docs/en/08-bmcp-protocol/protocol-index.md` | `:193`, `:234`, `:238`, `:334` | `:223`, `:226` |
| `docs/zh-CN/08-bmcp-protocol/protocol-index.md` | `:193`, `:234`, `:238`, `:334` | `:223`, `:226` |
| `08-bmcp-protocol/protocol-index.zh-CN.md` | `:191`, `:232`, `:236`, `:332` | `:221`, `:224` |

The two audit files, `08-bmcp-protocol/schema-nonempty-audit.md` and `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md`, have zero `DECIDED` matches. Each has one 1.2.17 status line at `:5732`: `## Convergence state for the 1.2.17 candidate (CANDIDATE)`. No changes to these audit files are included in this plan (`08-bmcp-protocol/schema-nonempty-audit.md:5732`; `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:5732`).

Changing only the `DECIDED` table entries at `:225`, `:223`, and `:221` while retaining the rest of the segment is not an option in this plan. That would leave the “sole DECIDED protocol baseline” wording at `:228` and `:226` in conflict with the CANDIDATE heading. The planned operation is deletion of the entire 15-line segment; rewriting the segment would require separate authorization and is outside this plan (`08-bmcp-protocol/protocol-index.md:221-236`; `docs/en/08-bmcp-protocol/protocol-index.md:219-234`; `docs/zh-CN/08-bmcp-protocol/protocol-index.md:219-234`; `08-bmcp-protocol/protocol-index.zh-CN.md:217-232`).

## 5. Execution Sequence — After the Required Ruling Only

| Step | Planned action | Required check |
|---|---|---|
| 1 | Obtain the Lane E ruling record. | Confirm its status wording, effective scope, and whether other files are included. |
| 2 | Delete the four 15-line ranges in §2, English files first and Chinese files second. | After each deletion, rescan that file's `path:line` references. |
| 3 | Recalculate the references in `recount-report.md` listed in §§3.1 and 3.2. | Invalidated references must point to historical blobs under `commit 779d3b51b1`; numeric references must be adjusted as specified. |
| 4 | Rescan internal cross-references in all four index files. | Recalculate reference-location line numbers after deletion; do not rely on old line positions. |
| 5 | Run the required gates. | `scripts/check_document_management.py --require-changed origin/main` and `08-bmcp-protocol/scripts/check_protocol_index.py` must both report PASS. |
| 6 | Prepare the execution commit. | The commit message must cite the ruling record and all four deletion ranges. |

The exact Lane E ruling-record path and line numbers are `OPEN — evidence not supplied`. The exact historical blob identifiers needed for the invalidated references are also `OPEN — evidence not supplied` until resolved from `commit 779d3b51b1`.

## 6. Explicit Non-Claims

This document is a plan only. It does not claim that any file has been changed, any segment has been deleted, or any status has been altered.

No PR is to be opened, no shared branch is to be pushed, and no other contributor's text is to be changed by this plan. Execution is to be triggered by the holder of the required ruling.

This plan does not assert the current status of 1.2.17. `canonical current version: NOT DECLARED` remains the stated position (`08-bmcp-protocol/protocol-index.md`).

**Status: PLAN ONLY — NOT EXECUTED**
