---
document_metadata:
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
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-345/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Every verdict in this record was produced by running scripts/ci/verify_claim_carrier.py and the prompt-commit trace checker locally; they are not CI results. Five drifted anchors have been relocated by exact whole-line matching against a1533c67, while C-26 and C-28 remain structurally unreproducible. These results establish anchor and carrier verification status only and do not assert semantic completeness or AC6 closure."
    usage_status: Active
    modification_status: Active-Modified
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
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---
# #262 AC6 claim carrier

This record turns the 22-claim review in issue comment `7153382475` from "it exists in one comment" into **something the tree can re-run**. The carrier has three parts, and this record is the explanation plus the per-anchor results:

| File | Role |
|---|---|
| `reviews/architecture/claim-verification/claims.yaml` | Per-anchor data: `assertion` is a verbatim fragment of the comment, `quote` is the whole line at `path_line`, `verdict` is the finding |
| `scripts/ci/verify_claim_carrier.py` | Fail-closed validator (rules C1–C7) |
| `tests/claim_carrier/test_verify_claim_carrier.py` | 13 cases, 10 of them mutations, proving the validator is not a rubber stamp |

```console
$ python scripts/ci/verify_claim_carrier.py --root .
CLAIM CARRIER PASS  anchors=28  verified=24  mismatch=1  partial=1  not_reproducible=2  C1-C7 satisfied
```

## 1. What this carrier does and does not do

**Does**: pin every claim to a file, a line number and the whole line at that number, then re-read that line from the working tree on every run. A drifted anchor, an edited quote, an out-of-range line, a vanished path, or a `counts` block that disagrees with reality makes the validator exit 1.

**Does not**: re-derive the semantic verdict. `VERIFIED` / `MISMATCH` / `PARTIAL` are conclusions from reading the source; the validator can only prove that the line a conclusion rests on really says what was quoted. The semantic judgement stays human. See Non-claims.

## 2. Rules

| Rule | What it checks |
|---|---|
| `C1_SCHEMA` | Required fields present, `verdict` in the enumeration, `id` unique |
| `C2_PATH_EXISTS` | The file of `path_line` exists under `--root` and does not escape it |
| `C3_LINE_IN_RANGE` | `1 <= line <= number of lines in that file` |
| `C4_QUOTE_MATCHES_LINE` | `quote` equals that line as a **whole line** (NFKC, trailing whitespace ignored) — not a substring match |
| `C5_VERDICT_CONSISTENCY` | `VERIFIED`/`MISMATCH`/`PARTIAL` need a `path_line`; `NOT_REPRODUCIBLE` needs a `note` explaining why |
| `C6_COUNTS_DECLARED` | Header `counts:` must equal the tallies actually present |
| `C7_COMMENT_DECLARATION` | The comment's own `22 = 18+1+1+2` must be internally consistent, and `anchor_rows` must equal the rows on disk |

`C4` is the rule that matters. Under a containment test a true prefix passes — so mutation M2 truncates a quote to `pub struct C` (12 of 23 characters) and it must go red.

`C5` leaves one narrow opening for "no such symbol anywhere" claims: `VERIFIED` with `NO_PATH` is allowed, but only when the `note` records the `git grep` that established the absence. A `VERIFIED` row with neither an anchor nor a search record still fails.

### Fail-closed evidence (8 mutations, all exit 1)

| Mutation | Change | exit | First error line |
|---|---|---|---|
| M1 | one character of the `C-01` quote changed | 1 | `C4_QUOTE_MATCHES_LINE C-01 crates/memory-context/src/lib.rs:119 reads 'pub struct ContextEntry {', quote is 'pub struct ContextEntryZ {'` |
| M2 | `C-01` quote truncated to a true prefix | 1 | `C4_QUOTE_MATCHES_LINE C-01 crates/memory-context/src/lib.rs:119 reads 'pub struct ContextEntry {', quote is 'pub struct C'` |
| M3 | line number set to 999999 | 1 | `C3_LINE_IN_RANGE C-01 crates/memory-context/src/lib.rs has 4586 lines, cited 999999` |
| M4 | path set to a file that does not exist | 1 | `C2_PATH_EXISTS C-01 no such file: nope/not-here.md` |
| M5 | `verdict` set to `LOOKS_FINE` | 1 | `C1_SCHEMA C-01 \`verdict\` not in ['VERIFIED', 'MISMATCH', 'PARTIAL', 'NOT_REPRODUCIBLE']: 'LOOKS_FINE'` |
| M6 | `counts.verified` 24 -> 25 | 1 | `C6_COUNTS_DECLARED verified declared 25, actual 24` |
| M7 | `C-01` set to `VERIFIED` + `NO_PATH` | 1 | `C5_VERDICT_CONSISTENCY C-01 VERIFIED without a path_line` |
| M8 | `anchor_rows` 28 -> 29 | 1 | `C7_COMMENT_DECLARATION anchor_rows declared 29, actual 28` |

The unmutated baseline is `exit 0`.

## 3. 22 claims: what the comment declares vs. what is measurable

Comment `7153382475` declares **22 = VERIFIED 18 / MISMATCH 1 / main-holds-but-consequence-wrong 1 / NOT_REPRODUCIBLE 2**. But the body only spells out the seven groups in §二 and C3/C4/C5 in §三; `C11` appears only in the distribution table with no assertion text.

So this carrier expands **per anchor**: 28 rows, not a padded 22.

```
comment_declaration: total 22 = 18 + 1 + 1 + 2      (declared by the comment; C7 checks the arithmetic)
anchor_rows: 28
counts: verified 24 / mismatch 1 / partial 1 / not_reproducible 2
```

Neither number is adjusted: 22 is the comment's declaration, 28 is the number of anchors this carrier actually pins. The gap comes from claims that span several `path:line` anchors (§二.1 has three in one sentence) and from `C11` having no text to check. The counts above describe the current validator result, not closure of AC6; the two structurally unreproducible rows remain explicitly represented.

Reading of `VERIFIED`: **that anchor still lands on current main**. It is not "I re-derived the semantic conclusion".

## 4. Per-anchor results (28)

| id | Comment section | Anchor | Verdict |
|---|---|---|---|
| C-01 | §2.1 | `memory-context/src/lib.rs:119` | VERIFIED |
| C-02 | §2.1 | `memory-context/src/lib.rs:1808` | VERIFIED |
| C-03 | §2.1 | `memory-context/src/lib.rs:1584` | VERIFIED |
| C-04 | §2.2 | `memory-context/src/lib.rs:134` | VERIFIED |
| C-05 | §2.2 | `memory-context/src/lib.rs:1608` | VERIFIED |
| C-06 | §2.3 | `brain-cli/src/main.rs:747` | VERIFIED |
| C-07 | §2.3 | `brain-cli/src/main.rs:749` | VERIFIED |
| C-08 | §2.3 | `agent-integration/src/lib.rs:429` | VERIFIED |
| C-09 | §2.3 | `brain-cli/src/main.rs:387` | VERIFIED |
| C-10 | §2.4 | `memory-context/src/lib.rs:2291` | VERIFIED |
| C-11 | §2.4 | `memory-context/src/lib.rs:169` | VERIFIED |
| C-12 | §2.5 | `memory-storage-sqlite/src/lib.rs:249` | VERIFIED |
| C-13 | §2.5 | `brain-cli/src/main.rs:713` | VERIFIED |
| C-14 | §2.5 | `brain-cli/src/main.rs:846` | VERIFIED |
| C-15 | §2.6 | `brain-cli/src/main.rs:778` | VERIFIED |
| C-16 | §2.6 | `brain-cli/src/main.rs:217` | VERIFIED |
| C-17 | §2.7 | `NO_PATH` (decided by `git grep`) | VERIFIED |
| C-18 | §2.7 | `NO_PATH` (decided by `git grep`) | VERIFIED |
| C-19 | §2.7 | `memory-storage/src/lib.rs:7` | VERIFIED |
| C-20 | §3.1 | `memory-storage/src/lib.rs:11` | MISMATCH |
| C-21 | §3.1 | `memory-storage-sqlite/src/lib.rs:298` | VERIFIED |
| C-22 | §3.1 | `memory-storage-sqlite/src/lib.rs:317` | VERIFIED |
| C-23 | §3.2 | `memory-compiler/src/lib.rs:653` | PARTIAL |
| C-24 | §3.2 | `memory-compiler/src/publication_authority.rs:133` | VERIFIED |
| C-25 | §3.2 | `memory-compiler/src/publication_authority.rs:10` | VERIFIED |
| C-26 | §3.3 | `NO_PATH` | NOT_REPRODUCIBLE |
| C-27 | §4 quotation | `14-ai-development/PR-GOVERNANCE-001.md:139` | VERIFIED |
| C-28 | §1 distribution table | `NO_PATH` | NOT_REPRODUCIBLE |

All other rows retain their existing anchors and verdicts. In particular, `MISMATCH` and `PARTIAL` remain substantive verdicts; their anchor locations are reproducible and are not being reclassified as missing anchors.

Full per-row `note` text lives in `claims.yaml`.

## 5. Drift detail — repaired

The five previously drifted anchors have been repaired. Each original anchor line was read from `source.ref_read: a1533c67`, then searched as an exact whole line in the same-named file in HEAD. Every replacement has exactly one match.

| id | Original anchor | Current anchor | Whole-line matches |
|---|---|---|---:|
| C-02 | `memory-context/src/lib.rs:1789` | `memory-context/src/lib.rs:1808` | 1 |
| C-03 | `memory-context/src/lib.rs:1570` | `memory-context/src/lib.rs:1584` | 1 |
| C-05 | `memory-context/src/lib.rs:1594` | `memory-context/src/lib.rs:1608` | 1 |
| C-10 | `memory-context/src/lib.rs:2262` | `memory-context/src/lib.rs:2291` | 1 |
| C-27 | `PR-GOVERNANCE-001.md:140` | `PR-GOVERNANCE-001.md:139` | 1 |

The four `memory-context/src/lib.rs` shifts were caused by #1443 (`257736c0f`), which changed that file by +36/−7 lines. The resulting anchor offsets are +19, +14, +14, and +29 for C-02, C-03, C-05, and C-10 respectively. The `PR-GOVERNANCE-001.md` shift was caused by changes to that document itself (+15/−6); the former line 140 became blank.

The original review read at `a1533c67` had all four Rust source anchors hit. The current relocation therefore repairs line drift; it does not change the original review evidence or rewrite the assertion text. The `assertion` fields keep the comment's own line numbers verbatim, because they are quotations, not anchors.

Two rows remain structurally unreproducible:

- **C-26 — out-of-tree object:** The assertion concerns the absence of a state-machine count assertion in the full R29 comment. The comment body (`_live_7149369280.md`) is not present in the repository tree. `git grep -l "_live_7149369280"` finds 3 files and 6 references, all prose references in AID-2026-066/067/068 `session-evidence-r44.md` files. No copy of the comment body is available to anchor.
- **C-28 — B-group C11 has no assertion body:** The distribution row declares B-group C11, but the comment does not provide its assertion text. The carrier's `C-11` anchor is a different item: the second anchor in §2.4. Without the original C11 assertion body or a verifiable original comment record, there is no assertion to anchor or validate. The carrier does not fabricate or draft that assertion; the gap is recorded in `unresolvable_anchor` in `claims.yaml`.

## 6. prompt -> commit measurement

The correction that followed comment `7153382475` (`7231404682`, on issue #265) tightened the predicate to "digest verified + immutable pin + commit actually reachable", giving **0/144**. That number reproduces at the baseline it declares:

```console
$ python scripts/ci/check_prompt_commit_trace.py --root . --commit 4e56895c --base 4e56895c \
    --emit-baseline "$T/snap.json"
$ python scripts/ci/check_prompt_commit_trace.py --root . --commit 4e56895c --base 4e56895c \
    --baseline 14-ai-development/work-items/AID-2026-291/baseline.json \
    --base-snapshot "$T/snap.json" --json
manifest_count 144
primary_status {"NO_TRACE": 136, "DIGEST_UNPINNED": 5, "DIGEST_MISMATCH": 1,
                "COMMIT_UNREACHABLE": 2, "TRACEABLE": 0}
matrix PINNED_OK x REACHABLE = 0 ; HEAD_MATCH x REACHABLE = 3
```

`HEAD_MATCH x REACHABLE = 3` is exactly the weak figure once reported as "end-to-end 3/138": it only means "file bytes match and the commit is reachable", with no immutable pin. The strict `TRACEABLE` count is **0/144**.

**But main has moved.** At `3b2456d28`, the base this measurement was taken on, the same two commands give:

```console
manifest_count 175
primary_status {"NO_TRACE": 161, "DIGEST_UNPINNED": 5, "DIGEST_MISMATCH": 1,
                "COMMIT_UNREACHABLE": 4, "TRACEABLE": 4}
matrix PINNED_OK x REACHABLE = 4 ; HEAD_MATCH x REACHABLE = 3
```

Strict `TRACEABLE` is now **4/175**, not 0/144. Four days earlier at `f732d3a4` the same command gave **4/172**: the numerator did not move while the denominator grew, because the new manifests arrived without new pins. So "0/144" is a **fact tied to a baseline**, not a number to quote as the present state; cite it with `4e56895c`.

## 7. What this means for AC6

The current anchor-reproducibility result is **26/28**:

- 24 rows are `VERIFIED`.
- 1 row is `MISMATCH`.
- 1 row is `PARTIAL`.
- These 26 rows have reproducible anchors. `MISMATCH` and `PARTIAL` are substantive verification verdicts, not anchor failures.
- `C-17` and `C-18` are supported by the recorded `git grep` evidence and retain `VERIFIED` verdicts.
- 2 rows are structurally `NOT_REPRODUCIBLE`: `C-26` refers to an out-of-tree comment body, and `C-28` refers to B-group `C11` for which the original assertion body is absent.

This is an anchor-reproducibility count, not a claim that all 28 rows are verified or that AC6 is satisfied.

AC6 remains unchecked (`[ ]`). Two rows remain unreproducible, and AC6 additionally requires execution-level evidence. This change does not close AC6 and does not claim that the carrier alone satisfies its acceptance criteria.

## 8. Reproduce

```console
$ python scripts/ci/verify_claim_carrier.py --root .
CLAIM CARRIER PASS  anchors=28  verified=24  mismatch=1  partial=1  not_reproducible=2  C1-C7 satisfied   exit 0

$ python -m unittest tests.claim_carrier.test_verify_claim_carrier -v
Ran 13 tests ... OK                                                                                      exit 0

$ git grep -n list_changes -- crates/     # 30 matches in 4 files; production call sites 0
$ git grep -c AlreadyExists -- crates/    # rc=1, no output: 0 matches under crates/
$ git grep -l AlreadyExists -- .          # 7 files, all prose references
```
