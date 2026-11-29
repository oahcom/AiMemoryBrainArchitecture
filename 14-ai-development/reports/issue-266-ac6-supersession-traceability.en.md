---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "AID-2026-345 delegated operator session"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Measurement report produced by executing the commands it quotes on 4ddb06a6e; the counts are tool output, not an approval. Owner acceptance is not recorded."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Issue #266 AC6 — Superseded Documents Retain Historical References

Baseline: `origin/main` = `4ddb06a6e`.
Measurement date: 2026-11-29.

## Verdict

`[ ]` **PARTIAL** — forward `supersedes` validation exists and both targets resolve (2/2), but reverse historical traceability holds for only 1/2 pairs, and the CI-derived `superseded_by` index the policy promises does not exist.

## What is missing

| Acceptance link | Measured |
|---|---:|
| Structured supersession declarations | 2/1339 |
| `supersedes` target existence | 2/2 |
| `supersession_reason` populated | 4/1339 |
| `effective_date` populated | 4/1339 |
| Structured reverse reference | 0/1339 |
| Superseded document traceable to successor | 1/2 |
| Superseded document carries `usage_status: Superseded` | 0/2 |
| Policy-promised generated index actually exists | 0/1 |

The core gaps are: reverse traceability missing for 1/2 pairs, the generation mechanism missing 1/1, and lifecycle state missing 2/2.

## Mechanism

`00-governance/architecture-document-metadata.schema.yaml:190-198` declares `lifecycle.supersession` and its three fields. None of the four is `required`:

- `supersession` (`:190`) — `kind: mapping`, no `required:` key
- `supersedes` (`:193`) — `kind: sequence`, `items: string`, no `required`, no `enum`
- `supersession_reason` (`:196`) — `kind: nullable-string`, no `required`, no `enum`
- `effective_date` (`:198`) — `kind: nullable-string`, no `required`, no `enum`

Only `lifecycle` (`:72`) and `lifecycle.approval` (`:76`) are `required: true`.

The gate reads exactly one of the three fields. DM-13 (`scripts/check_document_management.py:1789-1826`) reads `supersedes` at `:1792` and fails closed on a non-list value (`:1795-1796`), a self-reference (`:1805-1806`), a target that does not exist (`:1808-1811`), and a cycle (`:1816-1826`). `supersession_reason` and `effective_date` are read by no rule: `SUPERSESSION_KEYS` at `:205` reaches only `unknown_keys()` at `:1051`, which is a spelling whitelist, not value semantics.

The reverse field is prohibited rather than merely absent. `00-governance/architecture-document-metadata.schema.yaml:273-276` lists `lifecycle.supersession.superseded_by` under `forbidden:`, and DM-08 (`scripts/check_document_management.py:1132-1150`) rejects any document that writes it.

## Reverse traceability

`00-governance/architecture-document-management-policy.md:249` states that `superseded_by` is CI-derived and "lives only in the generated index"; `:329` repeats that derived relations "live only in generated artifacts". No such generator and no such artifact exist. `git grep -n "superseded_by" origin/main -- "scripts/*"` returns 15 lines, all of them comments and test assertions; `.github/*` returns 0.

Both declared pairs were checked for a reverse reference inside the superseded document:

1. `14-ai-development/adr/OWNER-DECISION-AUTHORIZATION-TYPE-STATE-001.md` supersedes `14-ai-development/work-items/I-OWNER-DECISION-AUTHORIZATION-DECISION-001.md`. The superseded document carries six references back to its successor, including a dedicated section `:368 ## Amendment — supersession by OWNER-DECISION-AUTHORIZATION-TYPE-STATE-001`. Traceable 1/1.
2. `14-ai-development/work-items/AID-2026-284/scope-confirmation.md` supersedes `14-ai-development/work-items/AID-2026-260/scope-confirmation.md`. `git grep -n -i "AID-2026-284"` against the superseded file returns 0 matches (exit 1). Traceable 0/1.

Neither superseded document declares `usage_status: Superseded`; both remain `Active`. Across all 1339 governed documents, `usage_status: Superseded` has zero members.

## Owner decision required

`BLOCKED(needs-owner-ruling)`. A data-only patch cannot close this. Adding `supersedes` declarations to further documents establishes forward relations only; reverse traceability needs either a generated index or a schema change, and both are outside a data patch.

Options for the Owner:

- **A — CI-derived.** Keep the prohibition on hand-written `superseded_by`, add a governed reverse-relation generator and its generated index, and verify bidirectional consistency.
- **B — Explicit structured.** Change the reverse-relation design by Owner ruling, adopting an explicit structured reverse reference with its own consistency check and maintenance ownership.
- **C — Prose historical reference.** Accept body prose as the only reverse-tracking mechanism, and define a verifiable reference format, completeness requirement and lifecycle-state requirement.

Until the Owner rules, none of A, B or C may be selected, and the existing prose references must not be treated as complete structured historical tracking.

Two documents also need disposition under whichever option is chosen:

1. `14-ai-development/work-items/I-OWNER-DECISION-AUTHORIZATION-DECISION-001.md` — confirm whether it should be marked `Superseded`.
2. `14-ai-development/work-items/AID-2026-260/scope-confirmation.md` — confirm whether it should be marked `Superseded`, and how a traceable relation to AID-2026-284 is established.

`#1257` remains applicable only if its scope explicitly covers reverse-reference generation and lifecycle-state reconciliation; otherwise the missing reverse-traceability mechanism and its ownership decision need a separate issue.

## Reproduction

```
# governed-document parse (read_metadata, not a text grep)
python -c "import sys,io;from pathlib import Path;sys.path.insert(0,'scripts');import check_document_management as dm;docs,_=dm.collect_governed(Path('.'));print(len(docs))"
-> 1339

# non-empty supersedes / reason / effective_date, and usage_status counts
-> supersedes 2, supersession_reason 4, effective_date 4, Superseded 0, Deprecated 2

# target existence, per target
git cat-file -e origin/main:14-ai-development/work-items/I-OWNER-DECISION-AUTHORIZATION-DECISION-001.md      -> exit 0
git cat-file -e origin/main:14-ai-development/work-items/AID-2026-260/scope-confirmation.md                   -> exit 0

# reverse reference inside the superseded document
git grep -n -i "AUTHORIZATION-TYPE-STATE-001" origin/main -- "14-ai-development/work-items/I-OWNER-DECISION-AUTHORIZATION-DECISION-001.md"   -> 6 hits
git grep -n -i "AID-2026-284" origin/main -- "14-ai-development/work-items/AID-2026-260/scope-confirmation.md"                                 -> 0 hits, exit 1

# no reverse-relation generator anywhere
git grep -n "superseded_by" origin/main -- "scripts/*"   -> 15 lines, all comments/tests
git grep -n "superseded_by" origin/main -- ".github/*"   -> 0

# prose references (context, not mechanism)
git grep -l -i "superseded by" origin/main -- "*.md"     -> 69 files
```

## Non-claims

This document does not change any schema, gate rule or governed document. It does not establish that any supersession pair is correct or complete, does not select option A, B or C, and does not assert Owner acceptance. It records one measurement of AC6 at `4ddb06a6e` and the decision the Owner has to make before the criterion can be judged.
