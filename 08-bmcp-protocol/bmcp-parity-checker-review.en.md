---
document_metadata:
  domain: protocol
  steward: "Architecture Governance"
  role: review-report
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Findings are measured on 2026-12-02 against feat/m20-bmcp-parity-checker at 7a0417189e, on copies under the temporary directory; the truth sources were not modified. No second party re-ran the cases."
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
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Review — BMCP message_type parity checker (`scripts/check_bmcp_message_type_parity.py`)

**Under review:** `feat/m20-bmcp-parity-checker` @ `7a0417189e`, the single added file `scripts/check_bmcp_message_type_parity.py` (1733 lines / 50,605 bytes).
**Method:** full static read + six adversarial constructions executed on temporary copies (truth sources untouched) + one independent external review given the full script and the full design document (conversation `6b0fea9b-59b0-83ee-b8a7-75093ede4597`).
**Review date:** 2026-12-02.

## Verdict

**Real defects: three "should fail but reports green" paths reproduced.** Two of them land on the five required directions (a commented-out constant, a `#[cfg(test)]` same-name array); the third is the other face of the same lexical blind spot (a block comment wrapping an entire `BranchSpec`).

Usable as a read-only advisory checker; not yet usable as a required CI gate — `exit 0` does not currently prove that production dispatch, the validator table and the conformance coverage are actually consistent.

| Item | Result |
|---|---|
| Positive run (truth sources) | `EXIT=0`, `S/D/B = 11/11/11`, `T = 5/5`, `Same ordering: YES` |
| Five required cases | 2 green (missed) / 3 red (as expected) |
| One extra case | 1 green (missed) |
| Recommendation | A one-line fix closes #1; #2 and #3 need comment stripping plus a "single declaration" rule |

## §A Extraction boundaries and misjudgement shapes

Ordered by risk. Line numbers refer to the 1733-line original.

| # | Location | Input shape | Actual behaviour | Direction |
|---:|---|---|---|---|
| A1 | `extract_dispatch` 447-460 | one array entry commented out with `//` | comments are stripped only for the `residual` syntax check; `findall` runs on the **uncommented** `match.group(1)`, so the commented literal still enters `D` | should fail, reports green |
| A2 | `extract_dispatch` 437 | a second same-name declaration in the same file (`#[cfg(test)]` / another scope) | `DISPATCH_SIGNATURE.search` takes the **first** textual match; no `cfg`, module or reachability awareness | should fail, reports green |
| A3 | `extract_branches` 490, 507 | a complete `BranchSpec { message_type: "..." }` inside a comment block | `BRANCH_MESSAGE_TYPE.finditer` scans the raw `body`, and `branch_spec_count` also counts the commented `BranchSpec {` — both inflate, so the count check cancels out | should fail, reports green |
| A4 | `inspect_conformance_test` 918-919 | a test iterating `schema["oneOf"]` directly with an empty loop body | the `direct_one_of_iteration` branch sets `branch_assertion = has_assertion` from the whole function and never extracts the loop body | should fail, reports green (latent: the current five tests do not take this path) |
| A5 | `compare_sequences` 1168-1300 | one entry dropped in S, D and B at once, order preserved | the script never asserts "the baseline has 11 entries"; a synchronised shrink still passes | should fail, reports green |
| A6 | 904-910 | loop body `assert!(true && x)` / `assert_eq!(x, x)` | `assertion_only_true` only `fullmatch`es a loop body that is exactly `assert!(true)` | should fail, reports green |
| A7 | 964-999 | tokens hidden inside string literals | `remove_rust_comments` keeps string content, and `required_tokens` / `has_assertion` are substring/regex hits; `let _ = "minimal_object payload_digest error_for_missing";` satisfies the §B5 tokens | should fail, reports green |
| A8 | 592-684 | a same-name test function earlier in the file | `find_test_function` returns the first match and never checks for duplicate definitions | should fail, reports green |
| A9 | 517-590, 686-749 | legal Rust raw strings `r#"..."#`, character literals `'{'` | the hand-written scanners only know ordinary strings; `{` and `]` are treated as structure | reports red (2) when the data is consistent |
| A10 | 1490-1518 | any `IndeterminateError` | `run()` stops at the first error, leaving `S/D/B/T` empty in the JSON | a consumer can misread that as "zero entries" rather than "undecidable" |
| A11 | 1312-1320 | `--allow-forward` | the file this flag requires, `08-bmcp-protocol/schema-parity-forward-declarations.json`, exists neither at `7a0417189e` nor on `origin/main`; the flag can only produce `exit 2` | dead path (see §C) |

The `exit_code` precedence itself is correct: once `ERROR` sets 2, `FAIL` never lowers it. The problem is not precedence, it is that the **judged input** is polluted by lexical blind spots.

## §B Adversarial constructions: measured results

Copies live under `%TEMP%\opencode\pr_rev\cases2\`; each case is a full copy of `base` with one file changed. `scripts/check_bmcp_message_type_parity.py` is byte-identical in every copy (SHA-256 `7FC0EC68…5DD1F2`).

| Case | Construction | Expected | Measured | Match? |
|---|---:|---|---|---|
| B1 | in `lib.rs`, turn `"C_PROVIDER_OUTCOME_RECORDED",` inside `UNIFIED_1_2_17_MESSAGE_TYPES` into `// "C_PROVIDER_OUTCOME_RECORDED",` | 1 / `MISSING_IMPL` | **0**, `D=11` with the type still in `D` | No (missed) |
| B2 | insert an eleven-entry `#[cfg(test)]` same-name constant before the real one, and drop the last entry from the production array (10 entries) | 2 (or a deterministic 1) | **0**, `D=11` (it read the test copy) | No (missed) |
| B3 | in the schema, drop `const` from `/oneOf/0/allOf/1/properties/message_type` and replace it with `$ref` + `$defs` | 2 / `INDETERMINATE` | **2**, `/oneOf/0/allOf/1/properties/message_type/const is missing.` | Yes |
| B4 | duplicate `"C_PROVIDER_OUTCOME_RECORDED",` inside the `lib.rs` array | 1 / `DUPLICATE_MESSAGE_TYPES` | **1**, `DUPLICATE_MESSAGE_TYPES` + `ORDER_DRIFT` (`D=12`) | Yes |
| B5 | in `unified_1_2_17_conformance.rs`, keep `for branch in branches(&schema) {` in `deleting_payload_digest_fails_for_every_branch` and empty the loop body | 2 / `CONFORMANCE_TEST_UNRECOGNIZABLE` | **2**, four checks failed together | Yes |
| B6 (extra) | wrap the eleventh `BranchSpec` in `unified_1_2_17_specs.rs` in `/* */` | 1 (`B` loses an entry) | **0**, `B=11` | No (missed) |

`run_output.txt` and the `--json` output for B1, B2 and B6 sit in the respective case directories; B1's `D` explicitly contains the commented type, B2's production array has ten entries, and B6's `B` explicitly contains the commented branch.

One supporting fact: the external review, reading source only, judged B1 to be "detected" because "the `//` comments are removed before extraction". The run refutes that — comments are stripped only for the residual check, not for `findall`. This boundary is easy to read backwards, which is why it had to be executed.

## §C YAGNI: deletable code and line counts

| Block | Lines | Judgement |
|---|---:|---|
| `check_forward_declarations` 1312-1446 + `find_schema_message_type` 1448-1488 + `FORWARD_RELATIVE_PATH` 67-70 + `--allow-forward` 1692-1699 + the `result` key 1541 | **~190** | High confidence. The forward-declaration file does not exist at `7a0417189e` or on `origin/main`, so the flag can only yield `exit 2`; Phase 2 forward declarations are also outside the Phase 1 parity loop |
| three hand-written scanners: `extract_rust_array_body` 517-590, `find_test_function` 592-684, `remove_rust_comments` 686-749 | 231 → ~70 | Converge. Three state machines maintain the same "string / escape / line comment / block comment" logic, and none of them knows raw strings; one scanner with a `skip_comments` mode saves **~150** lines and removes the three causes of A9 |
| `print_text_report` 1561-1663 | **103** | Conditionally deletable. If the consumer is CI (reading only `--json`), make JSON the default and drop the text layout; keep it if humans read stdout |
| `if len(self.tests) != 5` 1052-1055 | 4 | Dead check: the `tests` dict is filled with five names, so its length is always 5 |
| `check_phase2_presence` 1302-1310 | 9 | Keep (nine lines for one real signal) |

**Total: ~190 lines at high confidence; ~150 more from converging the scanners; another 103 if output is JSON-only.** That is roughly 10%–25% of 1733 lines.

Do not delete: the three-state exit code, `check_duplicates`, the S/D/B ordering comparison, and the structural equality check in `check_embedded_schema` — those are the only deterministic parts of the script.

## §D Overlap with `08-bmcp-protocol/scripts/check_protocol_index.py`

`check_protocol_index.py` (291 lines) does **repository-level** reconciliation: it scans all 32 files in `schemas/*.json`, recursively collects `const`/`enum` under a property named `message_type`, deduplicates to 22 types, then diffs both ways against the table rows in `protocol-index.md` and checks that referenced paths exist. It only fails with exit 1, and it is already wired into `gates.yml`.

This checker does **version-level** reconciliation: it pins `bmcp.coc-jf10-unified-1.2.17.schema.json`, takes values precisely from `/oneOf/{n}/allOf/1/properties/message_type/const`, recognises exactly 11 entries, and compares them against the `lib.rs` constant, the generated `BRANCHES` table and five test structures, distinguishing 1 from 2.

The overlap is 20–30 lines: JSON reading, non-empty string validation, duplicate counting, diagnostics shapes.

- **Do not merge.** 22 is a repository-wide aggregate; 11 is the Phase 1 authority. Using 22 as the baseline erases the legacy and `$defs` boundaries. The index table is documentation; `D`/`B` are code, and documentation cannot be their authority.
- **Do not reuse its extractor.** The recursive scan in `check_protocol_index.py` also collects conditional guards, `$defs` and non-envelope structures — exactly what this checker's JSON Pointer restriction exists to exclude. Reusing it would weaken the judgement.
- **Only the ~30 lines of business-free helpers could be shared**, but there are two consumers on different release cadences; extracting a module would couple the two gates. Recommendation: **do not extract now**; revisit when a third consumer appears.

Conclusion: the responsibility boundary is correct; keep two independent entry points. The overlap is not a reason to merge.

## Defects and minimal fixes (description only, no patch)

1. **`extract_dispatch` counts commented-out entries (A1, reproduced)**
   Minimal fix: evaluate `RUST_STRING.findall` on the `//`-stripped `body` instead of `match.group(1)`, so the text used for the residual check and the text used for extraction are the same text.

2. **Same-name declarations resolve to the first textual match (A2, reproduced)**
   Minimal fix: count `DISPATCH_SIGNATURE` matches and report `exit 2` when the count is not 1; or inspect the 200 characters before the match for `#[cfg(` and treat that as "not reachable / not decidable".

3. **`extract_branches` regexes over the raw `body` (A3, reproduced)**
   Minimal fix: strip comments from `body` once, then count both `BRANCH_MESSAGE_TYPE` matches and `BranchSpec {` on the stripped text.

4. **`direct_one_of_iteration` bypasses the loop-body assertion (A4)**
   Minimal fix: remove that special case so every recognition path goes through "extract the loop body → the body must contain a failing assertion"; the `elif` is currently the only weakened path.

5. **No baseline length criterion (A5)**
   Minimal fix: add "`len(S) == len(D) == len(B) == 11`, otherwise `exit 1`", with the 11 declared next to `PHASE1_PROTOCOL_BASELINE` and sourced from the design document rather than from the script's own observation.

6. **Tokens can be satisfied by strings (A7)**
   Minimal fix: run `required_tokens` and `has_assertion` against text with comments and string contents removed. `remove_rust_comments` keeps strings on purpose, so this needs a token-matching variant rather than a change to that function.

## Reproduction

```
Copies: %TEMP%\opencode\pr_rev\cases2\{B1..B6}
Each:   cd <case>; python scripts\check_bmcp_message_type_parity.py
Truth:  C:\Users\...\Temp\opencode\parity  (= feat/m20-bmcp-parity-checker @ 7a0417189e, untouched during review)
```

The `base` copy and the worktree agree on the SHA-256 of `scripts/` and `crates/bmcp-protocol/src/lib.rs`, which confirms the copies started from the same point.
