# SYS-RISK-001 Independent Review Record

- Work item: AID-2026-345
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Tracking issue: #262 (AC8 — Owner review of the final assessment result)
- Reviewer session: `6b0a4c67-d6e4-83ec-b877-6696d8452de8` (independent reviewer; not the producer of AID-2026-345)
- Final disposition: **ACCEPT_WITH_FINDINGS** — one open finding remains (finding 5, `BASELINE_NOT_AVAILABLE`); AC8 stays `OUT-OF-SCOPE(dev-baseline)`
- Rounds recorded: 4 exchanges — round 1 reviewed `b8e71782a` (REJECT); round 2 reviewed the 2026-11-29 correction pass (ACCEPT_WITH_FINDINGS); round 2 supplementary evidence (disposition unchanged, correction 9 closed); round 3 re-reviewed the AC8 findings pass at PR #1630 head `17cc5b920` (ACCEPT_WITH_FINDINGS; findings 1–4 and 6 closed; finding 5 open)
- Round 4 (§E) closes the boundary D-06 left open. The reviewer's re-judgment on finding 5 is **`NOT_APPLICABLE`**, the disposition is **`ACCEPT`**, and `REMAINING` is **`0`**; finding 5's `BASELINE_NOT_AVAILABLE` wording is unchanged. The reviewer's two replies are quoted verbatim in §E.6.
- Authority: the round bodies are the reviewer's replies, stored verbatim. The sender's wrapper line (`# reply for <conv> (prompt <file>)`) is stripped; the document-level headings (`## A.` / `## B.` / `## C.`) and the round-1 `Reviewed objects` table (replaced by the reviewer's own required correction 9) are editorial.

## A. Round 1 — independent review of `b8e71782a` (2026-11-28) — disposition REJECT

## 1. Review metadata

| Field | Value |
|---|---|
| Work item | AID-2026-293 |
| Acceptance criterion | AC8 — Independent review |
| Review status | **COMPLETED_WITH_FINDINGS** |
| Review date | 2026-11-28 |
| Reviewed HEAD | `b8e71782a` |
| Branch | `pr1487` |
| Risk-register baseline | `31c1e5d83e7dad326dbd4b69d4a8e19534718ff1` |
| Reviewer identity | Independent reviewer; no GitHub account identity or authorship is asserted |
| Reviewer role | Independent architecture and evidence reviewer; not the work-item implementer, risk owner, or CI operator |

## Reviewed objects

| Path | Blob SHA (reviewed HEAD b8e71782a) |
|---|---|
| `reviews/architecture/SYS-RISK-001.en.md` | `df5c05f4d26e5048bdd72e729a945380a4816322` |
| `reviews/architecture/SYS-RISK-001.zh-CN.md` | `0a00ea2d486c294e1721e502b635af9508e1a9c3` |
| `reviews/complexity/architecture-complexity-assessment.en.md` | `58f378108e9461c19ae606ac43768aa27f3f189a` |
| `reviews/complexity/architecture-complexity-assessment.zh-CN.md` | `7dbb512db8a192f86aa455ffff2edcb9f1dda119` |
| `14-ai-development/work-items/AID-2026-293/carrier-data.yaml` | `91eb79ef9f5051e747b89e48477b7f354c5007e6` |
| `scripts/ci/check_aid_2026_293_carriers.py` | `a51da04b3d3aa9ca91e0203a9d187ca300d80d33` |
| `scripts/ci/test_check_aid_2026_293_carriers.py` | `d90c8c0028c02257f81bdc4d5762f19bf99f6bb7` |
| `reviews/architecture/SYS-RISK-001-REVIEW.md` | `d2dda76b3c9d200e7e4c9b144847125c10e4da9e` |

**Version boundary:** This review treats `b8e71782a` as the reviewed HEAD. The earlier `2c96fb76` reference is stale and is not used as the reviewed HEAD.

## 3. Review scope

| # | Scope item | Status | Review note |
|---:|---|---|---|
| 1 | Verify the ten risk-register entries against their stated alternatives and risk claims | 已核对 | Reviewed the supplied R-01 through R-10 source lines and assessed whether each cited line substantively supports its associated claim. |
| 2 | Verify source paths, line references, whole-line quotations, and search evidence | 已核对 | The supplied source quotations were checked for equivalence; R-09 was re-adjudicated against the supplied raw search hits and variants. The search itself was not independently rerun by this reviewer. |
| 3 | Review the complexity assessment and its scoring rubric | 已核对 | Reviewed the supplied English and Chinese §2.1 material, including the four dimensions, five rubric bands, ten module scores, and evidence-gap qualifications. The complete historical score column was not supplied for independent byte-level comparison. |
| 4 | Verify bilingual parity and preservation of historical scores | 未核对 | The supplied §2.1 excerpts are semantically aligned, but the complete documents and corresponding Chinese risk-register rows were not supplied for a full-document parity check. |
| 5 | Review the AC6 checker and test fixtures without treating a reported run as reviewer execution | 已核对 | Reviewed the supplied checker and test-module source and inspected the supplied command outputs. Runtime execution is attributed to the review environment, not to this reviewer. |

## 4. Per-risk evidence assessment

**Verdict definitions:** Quote-equivalence assesses whether the cited quotation matches the identified source line. Substantive support assesses whether that line actually establishes the risk claim. A matching quotation does not by itself prove the claim.

| Risk | Quote-equivalence | Substantive support | Assessment |
|---|---|---|---|
| R-01 | PASS | FAIL | `03-memory-brain/forget-fence-operation-and-publication-gate.md:104` and `03-memory-brain/forget-fence-operation-and-publication-gate.md:123` support fence serialization and linearization concepts. They do not establish the risk's central claim that no physical serialization topology has been selected, nor establish the stated ADR/topology status. |
| R-02 | PASS | FAIL | `01-system-architecture/component-interactions.md:138` supports the distinction between conflict proposals and final canonical authority unless delegated. It does not establish the asserted Fact/Claim distinction or the blocked ADR condition. |
| R-03 | PASS | PARTIAL | `03-memory-brain/forget-fence-operation-and-publication-gate.md:123` supports a canonical transaction, serializable commit, and fence linearization. It does not prove complete end-to-end no-resurrection behavior across lifecycle, derivatives, caches, restore, and backup paths. |
| R-04 | PASS | PARTIAL | `01-system-architecture/data-flows.md:230` supports asynchronous Adapter Applied acknowledgement; `01-system-architecture/component-interactions.md:275` supports adapter failure, missing acknowledgement, and retry. These establish some participant acknowledgement/retry semantics, not a unified cross-owner terminal proof chain. |
| R-05 | PASS | FAIL | `01-system-architecture/forget-fence-and-completion-contract.md:56` establishes source-revision provenance. `01-system-architecture/component-interactions.md:289` identifies H BMCP/Adapter interface concerns. Neither establishes the claimed exact-version drift. |
| R-06 | PASS | PARTIAL | `01-system-architecture/component-interactions.md:52` supports boundary checks involving identity, scope, permission, schema, and resource. It does not prove a unified end-to-end security context or an adversarial confused-deputy analysis. |
| R-07 | PASS | PARTIAL | `01-system-architecture/data-flows.md:54` supports asynchronous work being observable, retryable, and replay-safe, including protection against downstream unavailability. It does not establish recovery cutoffs, cursor/revision/manifest consistency, or a crash/replay model. |
| R-08 | PASS | PARTIAL | `01-system-architecture/system-boundaries.md:251` expressly requires versioned authorization/revocation and enforcement evidence at each affected boundary, and says a policy record alone is not proof. This supports an evidence requirement, but does not establish an actual TOCTOU interleaving proof. |
| R-09 | PASS | PARTIAL | `reviews/architecture/SYS-RISK-001.en.md:109` is the risk-register entry. The supplied search hits include direct statements that RPO/RTO, deployment assumptions, and physical restore drills remain unresolved. These support the risk's operational-readiness concern. They do not prove the absolute absence of every deployment or recovery model, and some hits describe other work items or broader architecture context. |
| R-10 | PASS | PARTIAL | `reviews/architecture-breakthrough/memory-ir-compiler/memory-ir-compiler-en.md:143` says the IR transformation complexity benefit is not proven and identifies additional stages/version-governance costs. This supports uncertainty and added cost, but does not prove that governance/contract complexity exceeds the value. |

### R-09 reassessment

The supplied search output changes the earlier assessment that the `NO_SUPPORTING_LINE` result could not be independently evaluated from the record.

The case-sensitive hit list contains direct and relevant support for R-09, including:

- `01-system-architecture/system-quality-attributes.md:153` — RTO/RPO require workload and deployment assumptions and should not be invented at architecture stage.
- `01-system-architecture/system-quality-attributes.md:239` — QA-03 remains OPEN for defining RTO/RPO and auditing availability requirements for intended deployment modes.
- `01-system-architecture/system-quality-attributes.md:253` — workload corpus, SLO/RTO/RPO, evaluation labels, and backup erasure semantics remain OPEN.
- `docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md:41` — an old-backup restore scenario calls for a physical restore drill.
- `docs/architecture-convergence/ARCH-CONVERGENCE-001-FORGET-AUTHORIZATION-RECOVERY.md:189` — a complete Forget race campaign, real multi-process concurrency test, physical restore drill, global recipient purge, and production authorization audit are not claimed.
- `docs/architecture-convergence/ARCH-CONVERGENCE-001-INTEGRATION-REVIEW.md:170` — physical restore/anti-rollback remains unexecuted.
- `docs/architecture-convergence/ARCH-CONVERGENCE-001-MINIMUM-RUNNABLE-ARCHITECTURE.md:104` — physical engine/deployment details and restore drills remain unresolved.
- `reviews/architecture/SYS-RISK-001.en.md:109` — the R-09 row itself says no deployment architecture, tested DR drill, RPO/RTO, or production evidence was established in that pass.
- `reviews/architecture/SYS-RISK-001.en.md:836` — R-09 remains High / partially specified, with production readiness not proven.

The variants returned 90 case-sensitive matches and 87 case-insensitive whole-word matches. The 392 case-insensitive substring matches are broader and include additional incidental matches; they should not be treated as 392 independent pieces of R-09 evidence.

**Revised interpretation:** `NO_SUPPORTING_LINE` is not an accurate description of the supplied search result. There are supporting lines. The more precise conclusion is that the search results contain relevant support for the stated R-09 operational and disaster-recovery gap, but the search is not itself a complete proof of absence or a complete assessment of every deployment/recovery artifact. R-09 remains a legitimate risk; its evidence state should not be justified by claiming that no supporting lines exist.

## 5. Complexity assessment

### 5.1 Dimensions and rubric

The supplied English and Chinese §2.1 excerpts identify the same four assessment dimensions:

1. Change surface — 改动面
2. Coupling — 耦合度
3. Irreversibility — 不可逆性
4. Concurrency and state — 并发与状态

The supplied excerpts also present the same five rubric bands, 1–5, in both languages. No semantic divergence was identified in those supplied definitions.

### 5.2 Module scores and evidence status

The supplied material scores ten modules (A–I and Storage) across the four dimensions. The entries are explicitly qualified as `EVIDENCE_GAP`; the scores therefore remain assessments with stated evidence limitations, not verified implementation measurements.

The historical eight-number score is described as retained and distinct from the supplementary four-dimension assessment. The complete prior column and full document history were not supplied for an independent comparison. I therefore do not certify that its values are byte-for-byte unchanged.

### 5.3 Review finding

The complexity assessment is internally coherent in the supplied excerpts: the dimensions and rubric are aligned across languages, and the evidence-gap qualification is visible. The record must not imply that the scores are fully evidence-backed measurements or that the historical score column was independently verified in full.

## 6. Bilingual parity

**Result: PARTIALLY VERIFIED; no discrepancy identified in the supplied comparison material.**

- The English and Chinese complexity §2.1 excerpts preserve the same four dimensions.
- The five rubric bands are semantically aligned in the supplied excerpts.
- The ten module score rows and their `EVIDENCE_GAP` qualifications are represented consistently in the supplied excerpts.
- The supplied English and Chinese R-09 rows at `reviews/architecture/SYS-RISK-001.en.md:109` and `reviews/architecture/SYS-RISK-001.zh-CN.md:109` express materially equivalent risk, impact, mitigation, ownership, evidence status, and production-blocking consequence.
- The complete Chinese risk-register rows R-01 through R-10 and the remaining complexity sections were not supplied for comparison. Full-document bilingual parity is therefore not certified.
- The historical eight-number score column was not supplied in full for independent preservation verification.

## 7. AC6 checker and test assessment

### 7.1 Checker rule coverage

The supplied checker implements ten distinct rule identifiers, R1–R10:

| Rule | Structural/evidence check | Review assessment |
|---|---|---|
| R1 | Work-item identity | Checks the carrier's work-item identifier. |
| R2 | Required risk register | Checks required risk entries are present. |
| R3 | Evidence state and search metadata | Checks required fields and state-dependent metadata, but does not independently verify the actual execution or output of the declared search. |
| R4 | Module coverage | Checks required module entries. |
| R5 | Score fields and range | Checks the four score fields and their permitted range. |
| R6 | Module evidence-gap representation | Checks the required evidence-gap/path-line structure, but does not establish that a cited line substantively supports the module assessment. |
| R7 | Status enum and keys | Checks accepted status values and expected structure. |
| R8 | Source path existence and root containment | Checks that referenced source files exist within the allowed root. |
| R9 | Line-range validity | Checks that referenced line ranges are valid. |
| R10 | Whole-line quote comparison | Checks normalized whole-line quote equivalence. |

### 7.2 Evidentiary limits

The checker is useful as a structural and source-reference validator, but its PASS result must not be interpreted as independent proof that all risk claims are substantively supported.

In particular:

- For `NO_EVIDENCE_FOUND`, R3 accepts nonempty `search_command`, nonempty `search_scope`, and `search_executed: true`. It does not independently establish that the command was executed, that its output was retained, that the search scope was adequate, or that the result supports the asserted absence.
- A declared `PENDING_SEARCH_EXECUTION` state can be structurally accepted when the required planned-search metadata is present. That is a representation check, not evidence that the search has been completed.
- R6 checks the evidence-gap/path-line representation. It does not establish that a cited line proves the relevant module-specific proposition.
- R8–R10 verify path existence, line validity, and normalized quote equivalence. Those checks do not determine whether the cited source line is semantically relevant to the risk claim.
- The quote comparison normalizes text (including Unicode normalization, punctuation substitutions, zero-width characters, and whitespace). It is therefore a normalized equivalence check, not byte-for-byte identity.

The checker docstring at `scripts/ci/check_aid_2026_293_carriers.py:2` describes the program as a structural and source-evidence validator. The actual R1–R10 coverage should be described more narrowly: it verifies carrier structure and certain source-reference/quote properties, not the substantive truth of every risk assertion.

### 7.3 Test module

The supplied test module contains eleven tests: one positive test and ten negative tests. The numbered index confirms the following locations:

| Test | Verified line |
|---|---:|
| `test_positive` | `scripts/ci/test_check_aid_2026_293_carriers.py:66` |
| `test_negative_r1_wrong_work_item` | `scripts/ci/test_check_aid_2026_293_carriers.py:81` |
| `test_negative_r2_missing_risk` | `scripts/ci/test_check_aid_2026_293_carriers.py:86` |
| `test_negative_r3_no_evidence_without_executed_search` | `scripts/ci/test_check_aid_2026_293_carriers.py:91` |
| `test_negative_r4_missing_module` | `scripts/ci/test_check_aid_2026_293_carriers.py:102` |
| `test_negative_r5_out_of_range_score` | `scripts/ci/test_check_aid_2026_293_carriers.py:107` |
| `test_negative_r6_missing_module_evidence` | `scripts/ci/test_check_aid_2026_293_carriers.py:112` |
| `test_negative_r7_false_pending_state` | `scripts/ci/test_check_aid_2026_293_carriers.py:117` |
| `test_negative_r8_source_file_missing` | `scripts/ci/test_check_aid_2026_293_carriers.py:122` |
| `test_negative_r9_line_out_of_range` | `scripts/ci/test_check_aid_2026_293_carriers.py:132` |
| `test_negative_r10_quote_not_equal_to_whole_line` | `scripts/ci/test_check_aid_2026_293_carriers.py:144` |

The negative R3 test checks the declared executed-search condition. It does not close the separate weakness that a fabricated or otherwise unverifiable search declaration can satisfy the metadata checks.

## 8. Command log

The following results were supplied as raw output from the review environment at `C:\tmp\v293`, branch `pr1487`, HEAD `b8e71782a`. They were not executed by this reviewer. They are recorded as supplied-output evidence, not as reviewer execution.

| # | Command | Record status | Supplied result |
|---:|---|---|---|
| 1 | `python scripts/ci/check_aid_2026_293_carriers.py --root . --data 14-ai-development/work-items/AID-2026-293/carrier-data.yaml` | **SUPPLIED_OUTPUT_INSPECTED** | `AID-2026-293 CARRIER CHECK PASS`; `R1-R10: 10/10 structural and source-evidence rules satisfied`; exit code 0. |
| 2 | `python -m unittest scripts.ci.test_check_aid_2026_293_carriers -v` | **SUPPLIED_OUTPUT_INSPECTED** | Eleven tests reported `ok`; `Ran 11 tests in 0.020s`; `OK`; exit code 0. |
| 3 | `git grep -n -i -E "RPO|RTO|disaster recovery|restore drill" 31c1e5d83e7dad326dbd4b69d4a8e19534718ff1 -- 01-system-architecture 03-memory-brain 04-memory-compiler 05-memory-runtime 06-memory-context 09-security-governance reviews docs` | **SUPPLIED_OUTPUT_INSPECTED** | Supplied record: 392 matching lines, exit code 0. |
| 4 | Case-sensitive variant: `git grep -n -E "RPO|RTO|disaster recovery|restore drill" 31c1e5d83e7dad326dbd4b69d4a8e19534718ff1 -- 01-system-architecture 03-memory-brain 04-memory-compiler 05-memory-runtime 06-memory-context 09-security-governance reviews docs` | **SUPPLIED_OUTPUT_INSPECTED** | Supplied raw hit list: 90 matching lines, exit code 0. Relevant hits include `system-quality-attributes.md:153`, `:239`, `:253`; `ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md:41`; `ARCH-CONVERGENCE-001-FORGET-AUTHORIZATION-RECOVERY.md:189`; `ARCH-CONVERGENCE-001-INTEGRATION-REVIEW.md:170`; and `SYS-RISK-001.en.md:109`, `:836`. |
| 5 | Case-insensitive whole-word variant: `git grep -n -i -w -E "RPO|RTO|disaster recovery|restore drill" 31c1e5d83e7dad326dbd4b69d4a8e19534718ff1 -- 01-system-architecture 03-memory-brain 04-memory-compiler 05-memory-runtime 06-memory-context 09-security-governance reviews docs` | **SUPPLIED_OUTPUT_INSPECTED** | Supplied result: 87 matching lines, exit code 0. |

**Execution attribution:** None of the above commands is represented as executed by this reviewer. The reported successful runs belong to the supplied review-environment output. The supplied outputs are accepted as evidence that those commands reportedly completed successfully in that environment; they do not eliminate the semantic limitations identified in the checker or establish the substantive support of each risk.

## 9. Independent negative case

### 9.1 Proposed mutation

Mutate the R-09 evidence metadata in a copy of the carrier to the following values, leaving unrelated carrier fields unchanged:

```yaml
  - id: R-09
    evidence_state: NO_EVIDENCE_FOUND
    search_command: "echo nothing"
    search_scope: "docs/one-unrelated-file.md"
    search_executed: true
```

### 9.2 Expected fail-closed behavior

A validator intended to establish a verifiable `NO_EVIDENCE_FOUND` result should reject this mutation unless the carrier includes independently inspectable search evidence, such as the actual command/result artifact and enough scope information to assess the search.

### 9.3 Expected versus current checker behavior

Under the R3 behavior reviewed, this mutation appears able to satisfy the `NO_EVIDENCE_FOUND` metadata conditions: the command and scope are nonempty, and `search_executed` is true. The checker does not independently verify that `echo nothing` was executed or that it searched the declared architecture scope.

**Finding:** The current R3 rule verifies a declaration of search execution, not verifiable search execution. The supplied successful checker and test runs do not resolve this gap. The existing negative R3 test at `scripts/ci/test_check_aid_2026_293_carriers.py:91` tests a missing/false execution declaration, not a fabricated positive declaration with an irrelevant command and scope.

## 10. Closed findings

1. The reviewed HEAD is `b8e71782a`; the earlier `2c96fb76` reference is stale and is not used as the reviewed revision.
2. The supplied English and Chinese complexity §2.1 excerpts are semantically aligned for the four dimensions, five rubric bands, ten module scores, and `EVIDENCE_GAP` qualifications.
3. The supplied R-09 search output contains relevant supporting lines. The earlier `NO_SUPPORTING_LINE` characterization is not sustained by the supplied case-sensitive hit list.
4. The supplied command output reports a successful carrier checker run and eleven passing unit tests. These results are recorded as supplied-output evidence, not reviewer execution.
5. The test-module line references in this record have been checked against the supplied numbered index and corrected to the listed line numbers.

## 11. Open findings

1. **Substantive support gaps in risk citations.** R-01, R-02, and R-05 have matching quotations, but the cited lines do not establish the core propositions asserted by those risks. R-03, R-04, R-06, R-07, R-08, and R-10 receive only partial substantive support. The supporting source lines are identified in §4.
2. **R-09 search-state verification is declaration-based.** R3 does not require independently inspectable search output or validate the adequacy of the search command and scope. The independent negative case in §9 illustrates how an irrelevant command and scope can satisfy the metadata conditions.
3. **Checker PASS wording can be overread.** The supplied output says `10/10 structural and source-evidence rules satisfied`, but the rules do not establish substantive support for every risk claim. In particular, whole-line quote equivalence is not semantic relevance.
4. **Full bilingual parity remains unverified.** The complete Chinese risk-register rows R-01 through R-10 and the remaining complexity sections were not supplied for comparison. `EVIDENCE_GAP: full bilingual source sections were not included in the supplied review material`.
5. **Historical score preservation remains unverified.** The complete historical eight-number score column was not supplied for independent comparison. `EVIDENCE_GAP: complete historical score column and its prior baseline were not included in the supplied review material`.
6. **Reviewed-objects table in the review template is stale.** The template table contains four older blob SHAs rather than the eight reviewed-object SHAs recorded in §2. `EVIDENCE_GAP: the supplied review material identifies the stale table values but does not provide a numbered line reference for that table`.

## 12. Required corrections

1. Revisit the R-01, R-02, and R-05 evidence citations and either supply source lines that substantively establish the risk claims or narrow the claims to what the existing lines actually prove.
2. For R-03, R-04, R-06, R-07, R-08, and R-10, distinguish explicitly between the portion supported by the cited line and the remaining proposition that is not established.
3. Strengthen R3 so `NO_EVIDENCE_FOUND` requires verifiable search evidence rather than only nonempty metadata and a boolean declaration. At minimum, validate or retain the actual command, exact searched revision and scope, and inspectable result artifact.
4. Add a negative test for a fabricated `NO_EVIDENCE_FOUND` declaration using an irrelevant command and unrelated scope. The test should assert rejection.
5. Clarify the checker success wording so that it cannot reasonably be read as certifying semantic support for every risk. State that R1–R10 validate carrier structure and specified source-reference properties, not the truth or completeness of risk claims.
6. Retain the R-09 supporting search lines and revise any `NO_SUPPORTING_LINE` description to reflect the supplied hits. Do not equate the existence of search hits with proof that every R-09 requirement is resolved.
7. Complete the full-document bilingual comparison, including Chinese R-01 through R-10 rows and the remaining complexity sections, before claiming full bilingual parity.
8. Compare the historical eight-number score column against its prior baseline before claiming its values are preserved.
9. Refresh the `Reviewed objects` table in `reviews/architecture/SYS-RISK-001-REVIEW.md` so it lists the eight blob SHAs in §2 rather than stale values.

## 13. Review conclusion

<badge color="danger">REJECT</badge>

**REJECT — the supplied checker and unit-test outputs pass, but they do not establish AC8 evidentiary adequacy.** The R-09 search output does contain relevant supporting lines, so the earlier `NO_SUPPORTING_LINE` reading is withdrawn. However, R-01, R-02, and R-05 still have substantive-support failures; the remaining partial-support risks are not fully established by their cited lines; and R3 permits a `NO_EVIDENCE_FOUND` declaration without independently verifiable search evidence. Full bilingual parity and historical score preservation are also not verified. These are material review findings, not failures of the supplied command executions.

A subsequent revision can be reviewed against the required corrections above, with particular attention to R3's negative test and the substantive replacement evidence for R-01, R-02, and R-05.

## B. Round 2 — review of the correction pass (2026-11-29) — disposition ACCEPT_WITH_FINDINGS

## 1. DISPOSITION

**ACCEPT_WITH_FINDINGS**

本轮整改已实质收窄 R-01、R-02、R-05 的证据主张，为 R-03、R-04、R-06、R-07、R-08、R-10 明确划分支持范围，并修正 R-09 的检索判读。但校验器措辞、R3 检索证据加固、双语实际逐格核对及历史八列基线对比仍未完成或无法验证，因此不能作无保留 AC8 通过结论。

## 2. CLOSED FINDINGS

1. **原 Finding 1：风险主张与引用证据范围不匹配。**  
   就本轮提供的风险登记册文本，R-01、R-02、R-05 已收窄为引用实际支持的命题，并明确保留未被引用证明的部分。依据：§4 的 R-01、R-02、R-05；§27 的对应整改记录。R-03、R-04、R-06、R-07、R-08、R-10 也已增加支持范围与未支持剩余命题，依据：§4 对应行及 §27 R-03、R-04、R-06、R-07、R-08、R-10。

2. **原 Finding 6：Reviewed objects 信息过时。**  
   §26.4 明确记载 Correction 9 已落盘至 `reviews/architecture/SYS-RISK-001-REVIEW.md`。但本轮没有提供更新后的 REVIEW 表格正文，因此这里只能确认文本作出了已落盘声明，不能独立核验八个对象是否全部正确刷新。此项仍列为部分未闭合，详见 Correction Status。

## 3. OPEN FINDINGS

1. **R3 检索证据仍未加固。**  
   §26.4 明确记载 Correction 3 未落盘，且当前生效校验器是 `scripts/ci/aid_2026_345_carrier_validation.py`。本轮没有提供可验证的检索证据产物、检索范围充分性验证或对应实现。

2. **伪造 `NO_EVIDENCE_FOUND` 的负例测试仍缺失。**  
   §26.4 明确记载 Correction 4 未落盘。当前材料没有展示能够拒绝无关命令、无关范围或伪造检索结果的负例测试。

3. **校验器成功措辞仍未修正。**  
   §26.4 明确记载 Correction 5 未落盘，并说明成功输出仍位于 `scripts/ci/aid_2026_345_carrier_validation.py:625`。现有文本没有给出新的成功输出，因而仍不能排除将结构校验误读为风险主张语义证明的问题。

4. **双语逐字段实际核对未完成。**  
   §26.2 给出了 10 行 × 9 字段的核对方法和结论规则，但没有提供 90 个字段格的实际结果。§26.4 也明确表示不代为断言一致性结论。

5. **历史八列分数保留尚未验证。**  
   §26.3 明确表示没有取得完整历史基线，故不能判断历史八列是否保留。

6. **R-09 风险标题仍有超出所列证据的表述。**  
   R-09 行写明“尚无选定物理拓扑”，但其证据说明仅称所列来源“不能证明已选定部署架构”，这不能逻辑推出“尚无选定物理拓扑”。应将标题进一步改为证据边界表述，例如“**现有证据尚未建立与安全声明相匹配的部署拓扑和运维恢复模型。**”依据：§4 R-09 的风险标题与同一行的验证证据段。

## 4. REQUIRED CORRECTIONS

1. 完成 Correction 3：针对当前生效校验器加固 `NO_EVIDENCE_FOUND`，要求保存可检查的命令、精确 revision、搜索范围和命中结果，并验证检索范围与风险命题的相关性。
2. 完成 Correction 4：增加伪造或无关检索声明的负例测试，证明校验器拒绝不相关命令、范围或结果。
3. 完成 Correction 5：修正当前生效校验器的成功输出，使其明确只认证载体结构和指定的来源引用属性，不认证风险主张的真实性、语义支撑或完整性。
4. 完成 Correction 7：实际执行 R-01 至 R-10 的 90 格双语核对，记录每格结果及差异；在完成前不得声明完整双语一致。
5. 完成 Correction 8：取得本次评审前的历史基线，逐模块、逐列比较八列历史分数；未取得基线时继续明确标注 `BASELINE_NOT_AVAILABLE`。
6. 修正 R-09 风险标题，避免把“所列证据不能证明存在”写成“已证明不存在”。
7. 提供更新后的 REVIEW `Reviewed objects` 表格正文，以便核验 Correction 9 的实际内容和 SHA。

## 5. CORRECTION STATUS

| Correction | 状态 | 理由 |
|---|---|---|
| 1 | APPLIED | R-01、R-02、R-05 已按引用证据收窄命题，并明确引用未证明的内容。依据：§4 对应行、§27 R-01/R-02/R-05。 |
| 2 | APPLIED | R-03、R-04、R-06、R-07、R-08、R-10 已明确写出支持范围与未支持剩余命题。依据：§4 对应行、§27 对应整改记录。 |
| 3 | NOT_APPLIED | §26.4 明确记载未落盘；当前生效校验器及其位置已被指出，但没有实现或可验证的检索证据产物。 |
| 4 | NOT_APPLIED | §26.4 明确记载未落盘；没有展示针对伪造 `NO_EVIDENCE_FOUND` 的负例测试。 |
| 5 | NOT_APPLIED | §26.4 明确记载保留原措辞；没有提供当前生效校验器的修正输出。 |
| 6 | PARTIAL | R-09 登记册行已采纳支撑行并纠正 `NO_SUPPORTING_LINE` 判读；但本轮没有提供 carrier YAML 的更新正文，无法核验载体字段也已同步修正。 |
| 7 | PARTIAL | §26.2 已产出完整核对方法、90 格模板和判定规则；没有实际逐格结果，且 §26.4 明确不作一致性结论。 |
| 8 | PARTIAL | §26.3 已产出基线比较方法，并正确声明 `BASELINE_NOT_AVAILABLE`；没有历史基线及实际数值比较。 |
| 9 | PARTIAL | §26.4 声称已更新 REVIEW 文件，但本轮没有提供更新后的 `Reviewed objects` 表格，无法核验完整性及 SHA。 |

## 6. BILINGUAL PARITY

<badge color="warning">PARITY_INCOMPLETE</badge>

已检查的范围：

- 中文 §4 的 R-01 至 R-10 风险登记册。
- 中文 §26.2 的双语核对规则、90 格表格模板及最终结论定义。
- 中文 §27 对 R-01 至 R-10 的整改记录与所声明的改后行号。
- 英文风险登记册的对应内容只能依据本轮前已提供的审查上下文；当前材料没有同时呈现两份完整文档及其全部对应行，不能据此完成逐格复核。

**尚无可据以确认的 90 格实际核对结果，因此不能判定 `FULL_PARITY_PASS`。** 当前也没有足够的成对英文、中文行文本和行号，能够可靠列出一个具体的双语 `DIFF` 及其双方行号。这里的 `PARITY_INCOMPLETE` 表示核对证据不足，不代表已确认存在双语差异。

另有一项中文文本内部的证据范围问题：§4 R-09 的“尚无选定物理拓扑”强于同一行证据段“不能证明已选定部署架构”的表述。该问题是风险主张与证据之间的范围问题；在未核对英文对应行前，不将其认定为双语 `DIFF`。

## 7. HISTORICAL SCORE

**是。`BASELINE_NOT_AVAILABLE` 是当前所提供材料的正确结论。**

§26.3 明确说明没有提供完整历史八列基线及其 prior baseline，并规定未取得历史基线时不得判定 `PRESERVED` 或 `PASS`。因此当前不得声称历史八列已保留。

## 8. AC8 SIGN-OFF

**OUT-OF-SCOPE(dev-baseline)**

本轮材料足以支持部分整改项关闭，但 R3 检索证据、负例测试、校验器成功措辞、实际双语逐格核对和历史八列基线验证仍未完成或不可验证。不能据此签署完整 AC8 通过。

## 9. REVIEWED OBJECTS

本轮给定的两个风险登记册 Blob SHA：

| 文件 | Blob SHA |
|---|---|
| `reviews/architecture/SYS-RISK-001.en.md` | `df5c05f4d26e5048bdd72e729a945380a4816322` |
| `reviews/architecture/SYS-RISK-001.zh-CN.md` | `0a00ea2d486c294e1721e502b635af9508e1a9c3` |

## C. Round 2 supplementary evidence — blob SHAs and the review record's `Reviewed objects` table — disposition ACCEPT_WITH_FINDINGS (unchanged)

## 1. DISPOSITION

**ACCEPT_WITH_FINDINGS**（不变）

针对同一份未改动的登记册字节，补充材料没有改变登记册本身的证据范围问题，也没有完成尚未执行的校验器整改、双语逐格核对或历史分数比较。因此维持上一轮结论。

## 2. CORRECTION STATUS 变更

| Correction | 上轮状态 | 更新状态 | 理由 |
|---|---|---|---|
| 9 | PARTIAL | **APPLIED** | 已提供 `SYS-RISK-001-REVIEW.md` 中实际落盘的 `Reviewed objects` 小节。表头明确限定为 `reviewed HEAD b8e71782a`，八个对象均列出对应 Blob SHA。该表记录的是 round-1 被审对象，不要求其 SHA 等于本轮 round-2 登记册 SHA。 |

**其余 Correction 1–8：不变。**

Correction 9 表中的 AID-2026-293 文件在当前 `main` 上不存在，不妨碍该表作为 `b8e71782a` 历史评审对象清单的准确记录；不能把历史评审对象清单误解为当前 `main` 文件清单。

## 3. CLOSED FINDINGS

1. **风险主张与引用证据范围不匹配：已关闭。**  
   R-01、R-02、R-05 已收窄主张；R-03、R-04、R-06、R-07、R-08、R-10 已区分支持范围与未支持剩余命题。依据：§4 对应风险行、§27 对应整改记录。

2. **Reviewed objects 表未按 Correction 9 刷新：已关闭。**  
   已提供实际落盘正文，表头明确标识 `reviewed HEAD b8e71782a`，并列出八个对象及其 Blob SHA。依据：`SYS-RISK-001-REVIEW.md` §A 的 `Reviewed objects` 小节。

## 4. OPEN FINDINGS

1. **R3 检索证据加固未完成。**  
   Correction 3 未落盘。依据：§26.4。

2. **伪造 `NO_EVIDENCE_FOUND` 的负例测试缺失。**  
   Correction 4 未落盘。依据：§26.4。

3. **当前生效校验器的成功措辞未修正。**  
   Correction 5 未落盘；当前成功行仍指向 `scripts/ci/aid_2026_345_carrier_validation.py:625`。依据：§26.4。

4. **双语逐字段实际核对未完成。**  
   §26.2 仅提供方法、模板和判定规则，没有提供 90 格实际核对结果；§26.4 明确不代为断言一致性。

5. **历史八列分数保留尚未验证。**  
   未取得完整历史基线，不能判定 `PRESERVED`。依据：§26.3。

6. **R-09 风险标题仍强于所列证据。**  
   “尚无选定物理拓扑”不能由“所列证据不能证明已选定部署架构”推出。建议改为“现有证据尚未建立与安全声明相匹配的部署拓扑和运维恢复模型”。依据：§4 R-09 的风险标题及同一行验证证据段。

## 5. REVIEWED OBJECTS

本轮实际被审字节的 Blob SHA：

| 文件 | Blob SHA |
|---|---|
| `reviews/architecture/SYS-RISK-001.en.md` | `66d0737e4780fa3dca1705bc6a2ae5dd1446af53` |
| `reviews/architecture/SYS-RISK-001.zh-CN.md` | `f362764aefb392aa1c945d87e9e040926a66a043` |

此前的 `df5c05f4d26e5048bdd72e729a945380a4816322` 和 `0a00ea2d486c294e1721e502b635af9508e1a9c3` 是 round-1 被审字节，不是本轮对象 SHA。

## D. Round 3 — re-review of the AC8 findings pass (2026-11-29) — disposition ACCEPT_WITH_FINDINGS

PR #1630 was merged as squash `c67ef50ae` before this record landed. The re-review had already been completed against head `17cc5b920`; this section is that review's record, added afterwards. The PR body's statement that the review was recorded here was therefore ahead of the tree at merge time.

The six findings recorded in Round C were addressed on branch `fix/262-ac8-findings-2026-11-29`, delivered as PR #1630. The review was re-requested against the delivered bytes rather than the Round C bytes.

### 1. REVIEWED OBJECTS

Delivered bytes at PR #1630 head `17cc5b920`:

| File | Blob SHA |
|---|---|
| `reviews/architecture/SYS-RISK-001.en.md` | `4d9862c7d1f83581e99bf96ad1df161bdd29b150` |
| `reviews/architecture/SYS-RISK-001.zh-CN.md` | `abaa0bfb5839b34d05df36fef6f792cc93794199` |
| `tests/session_evidence/test_aid_2026_345_register_quotes.py` | `0cf0fa7e5b3252182017ca39fef8d48032b7693c` |
| `scripts/ci/aid_2026_345_carrier_validation.py` | `49ddfd12be5e1510d156148fac6e2c6b5f1f3b0a` |
| `tests/session_evidence/test_aid_2026_345_carriers.py` | `1413d999dcee063e0f6b0a895d3448a5221b2b69` |

### 2. First re-request — response cited the pre-change bytes

The first response returned a disposition whose `REVIEWED OBJECTS` table listed `66d0737e4780fa3dca1705bc6a2ae5dd1446af53` and `f362764aefb392aa1c945d87e9e040926a66a043`. Those are the `origin/main` blobs, i.e. the bytes before this pass, and its findings repeated the Round C text (including the claim that the success line still pointed at `:625`). The response was therefore not a review of the delivered bytes and is not recorded as this round's disposition.

### 3. Re-issued disposition against the delivered register bytes

Verbatim response to the re-request that named the delivered blobs:

```text
**本轮已按 PR #1630 的 head `17cc5b920` 重新读取，不沿用上一轮字节。** 三个 Blob SHA 均与本次指定值一致：

## 1. REVIEWED OBJECTS

| 文件 | 实际读取的 Blob SHA |
|---|---|
| `reviews/architecture/SYS-RISK-001.en.md` | `4d9862c7d1f83581e99bf96ad1df161bdd29b150` |
| `reviews/architecture/SYS-RISK-001.zh-CN.md` | `abaa0bfb5839b34d05df36fef6f792cc93794199` |
| `tests/session_evidence/test_aid_2026_345_register_quotes.py` | `0cf0fa7e5b3252182017ca39fef8d48032b7693c` |

## 2. Findings 1–6

1. **OPEN** — R3/R11 的职责划分在登记册中已具体记录：EN `SYS-RISK-001.en.md:1073-1081`。但本轮三个已读 Blob 不包含 `scripts/ci/aid_2026_345_carrier_validation.py`，因此我不能从实际读取的实现字节确认 `:531`、`:500-510` 及 `:68-189` 的执行行为。登记册中的说明本身不能替代实现核验。

2. **OPEN** — EN `SYS-RISK-001.en.md:1083-1091` 列出了两条 CLI 负例测试及 exit `1` 断言；但实际测试实现位于 `tests/session_evidence/test_aid_2026_345_carriers.py`，不在本轮三个已读 Blob 中。第三个已读 Blob 是 `test_aid_2026_345_register_quotes.py`，不能证明那两条 CLI 负例存在并执行。

3. **CLOSED** — EN `SYS-RISK-001.en.md:1096-1106` 已将成功输出引用更正为 `aid_2026_345_carrier_validation.py:642-643`，并将 Manifest 引用更正为 `:170-172`、`:288-290`；`:1106` 明确说明旧版 `:625` 和旧 Manifest 行号已纠正。此项关闭的是登记册中的错误引用修正；本轮没有读取 validator 或 manifest Blob，故不把它扩大解释为独立验证了输出与 Manifest 的运行时一致性。

4. **CLOSED** — EN `SYS-RISK-001.en.md:1160-1178` 给出 90 格逐格矩阵及初次 `88 PASS / 2 DIFF / 0 MISSING`；`:1264-1287` 记录两格修正后的 `90 PASS / 0 DIFF / 0 MISSING` 和 `FULL_PARITY_PASS`。中文对应结果见 ZH `SYS-RISK-001.zh-CN.md:1250-1290`。本轮读取的两份登记册字节中，最终结果和 §27 的引用一致。

5. **OPEN** — EN `SYS-RISK-001.en.md:1130-1136` 明确保留 `BASELINE_NOT_AVAILABLE`，并明确说无法建立历史八列分数是否保留，也不作 `PRESERVED` 判定。缺失的具体内容是完整历史八列基线及其可比较数据；当前字节没有提供它们。因此这项历史分数保留核验仍未完成。

6. **CLOSED** — EN `SYS-RISK-001.en.md:109` 已改为 “Operational architecture and disaster recovery are under-specified relative to safety claims”；ZH `SYS-RISK-001.zh-CN.md:109` 已改为“相对于安全声明，运维架构和灾难恢复定义不足”。两处都不再把“引用证据未建立拓扑”写成“已证明不存在已选拓扑”。

## 3. Disposition

**DISPOSITION: `ACCEPT_WITH_FINDINGS`**

**REMAINING: 2**

仍开放的两项是 Finding 1（R3/R11 实现行为未由本轮读取的实现 Blob 直接核验）和 Finding 2（两条 CLI 负例测试的测试实现未包含在本轮读取的 Blob 中）；另有 Finding 5 的历史基线仍不可用。
```

### 4. Findings 1 and 2 — implementation bytes supplied, findings closed

Findings 1 and 2 remained open in the response above only because the submission had not included `scripts/ci/aid_2026_345_carrier_validation.py` and `tests/session_evidence/test_aid_2026_345_carriers.py`. Those two blobs and the executed command output were supplied, and the findings were re-judged.

Verbatim response:

```text
1. **Finding 1 — CLOSED**
   - `scripts/ci/aid_2026_345_carrier_validation.py:493-510`：R3 的 `PATH_LINE` 分支调用 `validate_source_evidence`；`NO_EVIDENCE_FOUND` 分支检查检索命令、范围及 `search_executed is True`。
   - 同文件 `:192-215`：R11 对 `NO_EVIDENCE_FOUND` 执行式零命中检索进行校验。
   - 同文件 `:68-73`：来源证据校验声明了路径、行号或整行引文无效时 fail closed 的语义。
   - 同文件 `:531`：每个 risk 均调用 `validate_no_evidence_search`。
   - 成功输出位置为同文件 `:642-643`，与登记材料所引位置一致。

2. **Finding 2 — CLOSED**
   - `tests/session_evidence/test_aid_2026_345_carriers.py:303-320`：`run_cli` 通过子进程实际运行 validator，并捕获输出及退出码。
   - 同文件 `:322-338`：伪造 `PATH_LINE` 引文的负向测试，断言退出码为 `1` 且包含 `R10_QUOTE_MATCHES_LINE`。
   - 同文件 `:340-364`：声明 `NO_EVIDENCE_FOUND` 但检索命中的负向测试，断言退出码为 `1` 且输出包含 `expected zero`。
   - 提供的执行记录显示 150 项测试通过；validator 实际运行输出 PASS、退出码 `0`。

3. **DISPOSITION:** `ACCEPT_WITH_FINDINGS`

   **REMAINING:** `1` — 仍 OPEN：
   - **Finding 5**：`BASELINE_NOT_AVAILABLE`；历史八列基线及可比较数据仍不可用，历史分数是否保留尚未得到证明。
```

### 5. Result

- Findings 1, 2, 3, 4 and 6: `CLOSED`.
- Finding 5: `OPEN`. `BASELINE_NOT_AVAILABLE` was retained unchanged; no historical eight-column baseline was obtained, so no `PRESERVED` determination is made.
- Disposition: `ACCEPT_WITH_FINDINGS`.
- Remaining findings: 1 (finding 5 only).

The disposition and the remaining count are the reviewer's. This record does not restate them as an Owner acceptance, and PR #1630 is not merged by this record.

## E. Round 4 — the D-06 boundary: a repository-wide search for the eight-column baseline (2026-11-29)

Owner ruling D-06 (issue #262 comment `7252151622`) re-classified finding 5 as `NOT_APPLICABLE` on the strength of a scan confined to `reviews/architecture/SYS-RISK-001.en.md` and its `.zh-CN.md` counterpart. D-06 §4 states its limit explicitly: if an eight-column score table exists in **another** file — an AC4 carrier, or a deleted report — D-06's evidence does not cover it, and finding 5 returns to `OPEN`. This section closes that boundary.

`BASELINE_NOT_AVAILABLE` is left byte-identical in both register files. Nothing in this section rewrites it, and nothing in this section re-classifies finding 5: that is the reviewer's call, recorded verbatim in §6.

### 1. Criterion, its blind spot, and the controls

D-06's criterion: a table row carrying **≥10 cells of which ≥5 are single numbers** (`^-?\d+(?:\.\d+)?$`, after stripping `*`, backticks and spaces).

That threshold has a blind spot, raised by the reviewer of this section's first submission and accepted here: an exactly eight-column row has **8 cells**, so a literal eight-column score table is excluded by `≥10` before the numeric test runs. Every threshold from 6 cells up is therefore reported below, and every hit class is enumerated by hand rather than only counted.

Detector controls:

| Control | Input | Result |
|---|---|---|
| Positive | synthetic row, 10 cells, 9 single numbers | 1 hit |
| Negative | synthetic row, 10 cells, 0 numbers | 0 hits |
| Threshold | synthetic row, 9 cells, 8 numbers | 1 hit at `cells≥9 & nums≥5`, 0 at `cells≥10` — i.e. the D-06 threshold does drop it |
| Not blind to wide rows | `SYS-RISK-001.en.md` at `origin/main` | 33 rows with ≥10 cells, 0 of them with ≥5 numeric cells |

### 2. Scope scanned

Scan date 2026-11-29; `origin/main` = `349e840281b2af99b944bac6e9a5eea738ab0040`.

| Scope | Paths | Blobs (all revisions) |
|---|---|---|
| `reviews/architecture/SYS-RISK-001.en.md` | 1 | 21 |
| `reviews/architecture/SYS-RISK-001.zh-CN.md` | 1 | 21 |
| `14-ai-development/work-items/AID-2026-345/**` | 7 | 42 |
| `reviews/architecture/*.md` | 19 | 87 |
| `reviews/**/*.md` | 408 | 1,467 |
| `14-ai-development/work-items/**` | 1,316 | 5,568 |
| paths deleted at some point (`--diff-filter=D`, 459 names) | 447 | 1,409 |
| paths whose name contains score / baseline / matrix / rating / grade | 123 | 495 |
| **entire repository (every object reachable from any ref)** | **4,034** | **15,329** |

Blob accounting: 54,920 objects carry a path, of which 15,329 are blobs and the remainder are trees. 15,320 blobs are valid UTF-8 and were scanned as text. The other 9 are not valid UTF-8 (five `.pyc`, three `.log`, one `.md`, one `.txt`); all nine were rescanned with `gb18030` and `latin-1` fallbacks and produced 0 candidates. No `.xlsx`, `.xls`, `.docx`, `.doc`, `.pdf`, `.ods` or `.csv` exists anywhere in the reachable history, so no binary office document can be hiding a score table.

Commands — every number above comes from these:

```text
git rev-list --all --objects
    54,920 path-bearing objects; 15,329 blobs
git log --all --diff-filter=D --name-only --pretty=format:
    459 deleted path names (447 still have a reachable blob)
git ls-tree -r --name-only origin/main 14-ai-development/work-items/AID-2026-345/
    7 paths
git ls-tree -r --name-only origin/main reviews/architecture/
    19 .md files
```

Pinned re-run, so the number does not drift with other lanes' pushes: `git rev-list f31cd40ec --objects` (the base this section was written on) gives 2,850 paths / 8,257 blobs.

### 3. Results at every width, and what the hits are

| Threshold | Rows | What the rows are |
|---|---:|---|
| `cells ≥ 6 & nums ≥ 4` | 392 | 139 six-cell + 17 seven-cell + 7 eight-cell + 108 nine-cell + 121 eleven-cell |
| `cells ≥ 8 & nums ≥ 4` | 236 | 7 + 108 + 121 |
| `cells ≥ 8 & nums ≥ 5` | 108 | the nine-cell rows only |
| `cells ≥ 10 & nums ≥ 5` (D-06) | **0** | — |

Enumerated by hand, the 236 rows at `cells ≥ 8 & nums ≥ 4` are:

- **7 eight-cell rows**, all in `14-ai-development/work-items/AID-2026-012/session-evidence.md:40-49`. Columns are round id, timestamp, file name, byte counts, epoch, HTTP status, capture state — a capture log, not a score matrix.
- **108 nine-cell rows**, all in nine files: `14-ai-development/work-items/AID-2026-190|191|198/evidence.md` and their `docs/en` and `docs/zh-CN` mirrors, 12 rows each. Columns are path, character count, character count, ratio, mirror path, byte count — the bilingual parity table, not a score matrix.
- **121 eleven-cell rows**, all in `14-ai-development/work-items/AID-2026-358/evidence.md`. Columns are key, counts and blob SHAs — manifest parity counts, four numbers per row.

Two further shape checks, because an eight-column score could also be a bare numeric row or a structured file:

| Check | Result |
|---|---|
| rows of exactly 8 numeric cells, anywhere in reachable history | **0** |
| blobs with ≥4 `score|weight|probability|impact|severity|rating|grade|points: <number>` lines (YAML/JSON/TOML carriers) | **0** |
| Markdown table headers with ≥7 columns containing a score word | 117 rows over 12 paths — registers and indices with categorical columns (severity/grade/status), no numeric score matrix among them |

The only numeric score matrix in the repository is `reviews/complexity/architecture-complexity-assessment.en.md:86-97` and its `.zh-CN.md` mirror: ten module rows × **four** score columns (change surface, coupling, irreversibility, concurrency/state). It is four columns, not eight, and §26.3 point 3 explicitly excludes the added four-dimension scores from the historical eight columns.

### 4. On D-06's `revisions 11`

Re-running the criterion over `SYS-RISK-001.en.md`'s own history reproduces 0 candidates, but not the literal `11`: 7 commits touch that path on `main` (9 distinct blobs), and 27 commits / 21 distinct blobs across all refs. Each of those counts yields 0 candidates, so the D-06 conclusion is unchanged, and this re-check is wider than D-06's, not narrower. `SYS-RISK-001.zh-CN.md` gives the same 9 / 21 / 0.

### 5. What this establishes

- An eight-column score table has **no carrier anywhere in the reachable history**: 15,329 blobs, every width from 6 cells up enumerated, hits at the eight-column shape = 0, structured score keys = 0, binary carriers = 0.
- D-06's stated boundary — "only `SYS-RISK-001.en.md` and its `.zh-CN.md` counterpart were scanned" — is therefore closed by this section: no file outside those two carries the table either.
- `BASELINE_NOT_AVAILABLE` remains a factual statement in both register files and is not edited here.

What this does not establish: it does not re-classify finding 5 by itself, and it does not claim the eight-column form is the only admissible comparison basis.

### 6. Reviewer disposition

Recorded verbatim, in the order the two submissions were made.

### 6.1 First submission — the ≥10-cell blind spot (finding 5 still `OPEN`)

The section above was first submitted with only the D-06 `cells ≥ 10 & nums ≥ 5` threshold. The reviewer rejected that as insufficient and named the reason precisely: an eight-column row has 8 cells, so the threshold excludes the target shape before the numeric test runs. Verbatim reply:

```text
1. **Finding 5 — OPEN**

   本轮扫描显著扩大了 D-06 的覆盖范围，但还不足以排除历史八列基线存在于其他载体中的可能性。关键缺口是判据与待查对象之间不匹配：

   - 待排除的对象是“八列”分数表。
   - 实际候选判据要求 Markdown 表行 **至少 10 个单元格**，并且至少 5 格为单个数字。
   - 因此，恰好 8 格或 9 格的表行会被直接排除；你提供的阈值反例也确认了 9 格、8 个数字仍计为 0 命中。

   所以，`15,329 blobs / 0 hits` 证明的是：按当前 ≥10 格判据，没有找到候选行；它尚不能证明八列基线不存在于全部历史载体中。扫描范围扩大并不能弥补这个判据盲区。

   要支持改判，至少需要补充覆盖 **8 格及 9 格表行** 的扫描，并说明八列基线的结构判定方式确实不会漏掉目标表；若目标也可能以非 Markdown 表格形式保存，还需覆盖相应载体格式。现有扫描对非 UTF-8 文件的兜底处理和对可达历史对象的覆盖是有价值的，但不能替代这项证明。

2. **DISPOSITION:** `ACCEPT_WITH_FINDINGS`

3. **REMAINING:** `1` — 仍 OPEN：
   - **Finding 5** — 历史八列基线是否存在及其分数是否保留，尚未得到充分证明。
```

### 6.2 Resubmission after the blind spot was fixed — finding 5 `NOT_APPLICABLE`, `ACCEPT`, `REMAINING: 0`

Every threshold from 6 cells up was then reported and each hit class was enumerated by hand (§3), plus the structured-key and bare-numeric-row sweeps. Verbatim reply:

```text
1. **Finding 5 — `NOT_APPLICABLE`**

   本轮已补足上一轮指出的判据盲区，证据足以支持改判：

   - **八列及以上的 Markdown 表格**：`cells ≥ 8 & nums ≥ 4` 共 236 行，已逐类全部归属到捕获日志、双语字数对照表和 Manifest 一致性计数表；没有历史八列分数矩阵。
   - **更宽的候选范围**：`cells ≥ 6 & nums ≥ 4` 的 392 行也已分类；没有发现遗漏的八列评分载体。
   - **数字行形状**：全量可达历史中，恰好 8 个数字单元格的行数为 0。
   - **结构化键值载体**：YAML/JSON/TOML 中符合所述评分键模式的候选 blob 为 0。
   - **评分词表头**：117 行、12 个路径均已识别为登记册或索引分类字段，没有数字评分矩阵。
   - 唯一找到的数字评分矩阵是四个评分维度，不是历史八列；登记册 §26.3 也明确区分两者。

   因此，D-06 原先留下的“其他文件或已删除报告可能承载八列基线”的边界，已由这轮更宽的历史扫描和逐类核验补齐。`BASELINE_NOT_AVAILABLE` 的措辞仍可保留：它描述的是历史八列基线不可获得，而不是证明历史分数已保留。Finding 5 不再构成待修复的交付缺陷，判为 `NOT_APPLICABLE`。

2. **DISPOSITION:** `ACCEPT`

3. **REMAINING:** `0` — 无仍 OPEN 的 finding。
```

### 6.3 Result

- Finding 5: `NOT_APPLICABLE` — the reviewer's re-judgment, not the sender's.
- Disposition: `ACCEPT`.
- Remaining findings: **0**.
- AC8's review disposition is now an `ACCEPT` with no remaining findings. This record does not restate it as an Owner acceptance, does not edit issue #262, and does not merge anything.
- `BASELINE_NOT_AVAILABLE` keeps its original wording in both register files; the reviewer's re-judgment is about the finding's premise, not about that verdict line.
