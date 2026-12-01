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
    usage_status: Active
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

# Revert Plan v2

## 1. Base and scope

This plan is computed exclusively against `origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`. All line numbers and working-tree expectations below refer to that base unless explicitly identified as post-revert. (`origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

Commit `113b3885ac` is an ancestor of the base, and the two root protocol-index files have no diff between that commit and the base. The parent-version line numbers in the replaced regions therefore match the current base line numbers. (`commit 113b3885ac`; `origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

This plan covers only the six line-level edits in the two root files listed in §3. It does not authorize citation edits, changes to any other file, or broader restoration of commit `113b3885ac`. (`commit 113b3885ac`)

Base line counts:

| File | Lines at base |
|---|---:|
| `08-bmcp-protocol/protocol-index.md` | 331 |
| `08-bmcp-protocol/protocol-index.zh-CN.md` | 329 |
| `docs/en/08-bmcp-protocol/protocol-index.md` | 329 |
| `docs/zh-CN/08-bmcp-protocol/protocol-index.md` | 329 |

The two docs mirrors contain zero `DECIDED` occurrences at the base and were not touched by `113b3885ac`. They are outside this plan's scope. (`origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`; `commit 113b3885ac`)

## 2. Relationship to `revert-plan.md`

The earlier `revert-plan.md` is superseded as an execution plan and must be retained as an audit record, not deleted. Its `usage_status` field is `Active` on line 11 within `document_metadata.lifecycle`; the executor changes that line to `usage_status: Superseded` and inserts the SUPERSEDED banner after the closing `---` on line 21, before the `#` title on line 23. (`14-ai-development/work-items/AID-2026-903/revert-plan.md:11`; `14-ai-development/work-items/AID-2026-903/revert-plan.md:21`; `14-ai-development/work-items/AID-2026-903/revert-plan.md:23`)

Do not execute the earlier plan's deletion ranges or reference-recalculation instructions. This v2 plan is based on the measured base SHA stated in §1 and the unchanged target-file regions since `113b3885ac`. (`commit 113b3885ac`; `origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

## 3. Hunks

### 3.1 Hunk A — root English index

Apply the four replacements below verbatim. The file remains 331 lines. (`08-bmcp-protocol/protocol-index.md:203`; `08-bmcp-protocol/protocol-index.md:207`; `08-bmcp-protocol/protocol-index.md:209`; `08-bmcp-protocol/protocol-index.md:215`; `commit 113b3885ac`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

| file:line | before (current main) | after (restored) |
|---|---|---|
| `08-bmcp-protocol/protocol-index.md:203` | `**Status: DECIDED.** BMCP 1.2.17 is the sole authoritative Phase 1 protocol baseline. This decision establishes the Phase 1 protocol baseline and does not claim production readiness.` | `**Status: CANDIDATE — PENDING H OWNER & ARCHITECTURE OWNER RATIFICATION.** This section is a proposal only and does not establish an approved protocol decision, canonical baseline, supersession, or archival decision.` |
| `08-bmcp-protocol/protocol-index.md:207` | `### Phase 1 DECIDED Baseline` | `### Proposed Candidate Baseline` |
| `08-bmcp-protocol/protocol-index.md:209` | `` `bmcp.coc-jf10-unified-1.2.17.schema.json`: DECIDED; sole authoritative Phase 1 BMCP protocol baseline. Versions and features beyond BMCP 1.2.17 are `CANDIDATE (Phase-2)` evolution items and are not Phase 1 blocking requirements. `` | `` Proposed candidate baseline: `bmcp.coc-jf10-unified-1.2.17.schema.json`. Its highest observed version number establishes artifact ordering only, not canonical authority or production readiness. `` |
| `08-bmcp-protocol/protocol-index.md:215` | `` - `bmcp.coc-jf10-unified-1.2.17.schema.json`: DECIDED; sole authoritative Phase 1 BMCP protocol baseline. `` | `` - `bmcp.coc-jf10-unified-1.2.17.schema.json`: proposed candidate baseline only; canonical-current status remains undeclared pending the same approvals. `` |

### 3.2 Hunk B — root Chinese index

Apply the replacement and deletion below verbatim. The file decreases from 329 to 327 lines. (`08-bmcp-protocol/protocol-index.zh-CN.md:199`; `08-bmcp-protocol/protocol-index.zh-CN.md:219-220`; `commit 113b3885ac`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

| file:line | before (current main) | after (restored) |
|---|---|---|
| `08-bmcp-protocol/protocol-index.zh-CN.md:199` | `**状态：DECIDED。** BMCP 1.2.17 是 Phase 1 唯一权威协议基线。本裁决确立 Phase 1 协议基线，不代表生产就绪或实现符合性已经验证。` | `**状态：CANDIDATE — 等待 H OWNER 与 ARCHITECTURE OWNER 正式批准。** 本节仅为提案，不构成已批准的协议决策、规范基线声明、版本取代或归档决定。` |
| `08-bmcp-protocol/protocol-index.zh-CN.md:219-220` | `BMCP 1.2.17 是 Phase 1 唯一 \`DECIDED\` 协议基线。超出 BMCP 1.2.17 的协议版本及特性统一标记为 \`CANDIDATE (Phase-2)\`，属于 Phase-2 演进项，不得作为 Phase 1 冻结的阻塞条件。` followed by one blank line | Delete both lines. |

After the deletion, `### 正式批准门禁` moves from line 221 to line 219. (`08-bmcp-protocol/protocol-index.zh-CN.md:219-221`; `commit 113b3885ac`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

### 3.3 Chinese lines explicitly out of scope

Do not change root Chinese lines `:203`, `:205`, or `:211`. They already contain candidate-proposal wording and are not part of the measured hunk set. Mirroring the English edits onto these lines would be unsupported and could regress existing text. (`08-bmcp-protocol/protocol-index.zh-CN.md:203`; `08-bmcp-protocol/protocol-index.zh-CN.md:205`; `08-bmcp-protocol/protocol-index.zh-CN.md:211`; `commit 113b3885ac`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

## 4. Implementation paths and recommendation

Two implementation paths were measured:

| Path | Operation | Measured risk | What remains if it goes wrong |
|---|---|---|---|
| (a) Broad inverse plus checkout | Run `git revert --no-commit 113b3885ac`, then `git checkout 113b3885ac^ --` the other 20 files. | The commit touched 22 files. Four of the 20 non-target files have later modifications at the base: `ARCHITECTURE_ROADMAP.md` (113 additions/20 deletions), `10-storage-consistency/storage-physical-consistency-contract.md` (22 additions/3 deletions), `docs/en/10-storage-consistency/storage-physical-consistency-contract.md` (22 additions/3 deletions), and `14-ai-development/work-items/INDEX.md` (11 additions/3 deletions). Restoring their parent versions would discard that later work. (`commit 113b3885ac`; `origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`) | A failed or incomplete broad operation can leave changes or conflicts spanning the 22 touched files; the subsequent checkout can also replace later content in the four identified files. The working tree would require inspection and recovery beyond the two intended targets. (`commit 113b3885ac`; `origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`) |
| (b) Manual line-level restoration | Apply only the six edits in §3, copying each restored value verbatim. | Limited to the two target files and the measured hunk set. No other file needs to be restored. (`commit 113b3885ac`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`) | A partial or mistyped edit leaves only the two target files modified, with an incomplete or unexpected diff that can be inspected and corrected before commit. (`commit 113b3885ac`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`) |

**Recommendation: use path (b).** It expresses the measured scope directly and avoids reverting unrelated files. Path (a) is not acceptable for this task because its measured checkout step risks discarding subsequent work in four non-target files. (`commit 113b3885ac`; `origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

## 5. Post-change self-checks

Run all checks against the resulting working tree based on `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`.

1. Confirm the two docs mirrors remain unchanged and each still has zero `DECIDED` occurrences. (`docs/en/08-bmcp-protocol/protocol-index.md`; `docs/zh-CN/08-bmcp-protocol/protocol-index.md`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)
2. Confirm the root English file's four `DECIDED` occurrences at base lines `:203`, `:207`, `:209`, and `:215`, and the root Chinese file's two occurrences at `:199` and `:219`; these are exactly the four replacement sites in §3.1 and the replacement/deletion sites in §3.2. Confirm that both docs mirrors contain zero occurrences. After the six edits, all four files must contain zero `DECIDED` occurrences; no residual occurrence is acceptable or justified. (`08-bmcp-protocol/protocol-index.md:203`; `08-bmcp-protocol/protocol-index.md:207`; `08-bmcp-protocol/protocol-index.md:209`; `08-bmcp-protocol/protocol-index.md:215`; `08-bmcp-protocol/protocol-index.zh-CN.md:199`; `08-bmcp-protocol/protocol-index.zh-CN.md:219`; `docs/en/08-bmcp-protocol/protocol-index.md`; `docs/zh-CN/08-bmcp-protocol/protocol-index.md`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)
3. Confirm `git diff --stat` names exactly these two files:
   - `08-bmcp-protocol/protocol-index.md`
   - `08-bmcp-protocol/protocol-index.zh-CN.md`

   Confirm `git diff --stat origin/main -- docs/` is empty. (`commit 113b3885ac`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)
4. Confirm line counts are 331 for root English and 327 for root Chinese. (`08-bmcp-protocol/protocol-index.md`; `08-bmcp-protocol/protocol-index.zh-CN.md`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)
5. Run both checks and require success:
   - `scripts/check_document_management.py --require-changed origin/main`
   - `08-bmcp-protocol/scripts/check_protocol_index.py`

   (`scripts/check_document_management.py`; `08-bmcp-protocol/scripts/check_protocol_index.py`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

Do not expand this self-check into citation repair. Citation drift is a separate change governed by `citation-drift-fix.md`. (`citation-drift-fix.md`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

## 6. Ruling constraints

The restored status is `CANDIDATE` only. BMCP 1.2.17 may be used as a Phase 1 comparison baseline, but this plan does not describe it as normatively approved or authoritative. (`08-bmcp-protocol/protocol-index.md:203-215`; `08-bmcp-protocol/protocol-index.zh-CN.md:199`; `commit 113b3885ac`)

The restoration copies the pre-#2080 wording verbatim and introduces no new normative sentence. (`commit 113b3885ac`)

The phrase `canonical current version: NOT DECLARED` remains in force. This plan does not declare a current canonical version. (`08-bmcp-protocol/protocol-index.md:122`; `08-bmcp-protocol/protocol-index.zh-CN.md:118`; `commit 113b3885ac`)

## 7. Execution order

1. Confirm that the executor is using base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`. (`origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)
2. Apply only the six edits in §3, preserving all other content. (`commit 113b3885ac`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)
3. Run the post-change checks in §5. (`scripts/check_document_management.py`; `08-bmcp-protocol/scripts/check_protocol_index.py`)
4. Review the diff and confirm that it contains only the two root files and the six specified line-level operations. (`commit 113b3885ac`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)
5. Commit only after all checks pass. Commit message and resulting commit SHA: OPEN — evidence not supplied.

## 8. Non-claims

This document is a plan, not evidence that any edit, check, or commit has occurred. Resulting check output and commit SHA are OPEN — evidence not supplied.

This plan does not modify citation targets, either docs mirror, any schema, or any file outside the two root protocol-index files. (`commit 113b3885ac`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

**Status: PLAN ONLY — NOT EXECUTED**
