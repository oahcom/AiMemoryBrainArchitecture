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

# Citation Drift Fix

## 1. Scope and basis

This plan is computed against `origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`. The citation locations and targets below are measured at that base. (`origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

The citation errors predate commit `113b3885ac`; they are not introduced by that commit. The two root files have not moved since that commit at the stated base. (`commit 113b3885ac`; `origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

This document plans a separate citation-only change for the two root protocol-index files. It does not authorize execution as part of the revert described in `revert-plan-v2.md`. (`revert-plan-v2.md`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

## 2. Why this is separate from the revert

The revert must restore the pre-#2080 wording only. Combining citation corrections with that restoration would make the revert diff include changes beyond withdrawal of the status declaration. Keep the citation repair as its own later change so that the revert diff proves only the status declaration was withdrawn. (`commit 113b3885ac`; `08-bmcp-protocol/protocol-index.md:203-215`; `08-bmcp-protocol/protocol-index.zh-CN.md:199`)

Do not include any of the citation edits below in the revert commit. Apply them only as a separate subsequent change, after the revert has been completed and checked. (`revert-plan-v2.md`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

## 3. Drift tables

The citation-site locations in the first column are shown as `base line → post-revert line`. English line numbers do not move under the revert. Chinese citation sites after the deleted two-line block move upward by two lines. The cited target line numbers below identify the correct anchors, not citation-site locations. (`08-bmcp-protocol/protocol-index.md:237-331`; `08-bmcp-protocol/protocol-index.zh-CN.md:235-329`; `commit 113b3885ac`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

### 3.1 `canonical current version: NOT DECLARED` anchor

The declaration belongs to `## Unified Schema version declaration` at English line 122 and `## Unified Schema 版本声明` at Chinese line 118. English line 114 and Chinese line 110 instead identify the `bmcp.recovery-cutoff-1.0.5.schema.json` list item. (`08-bmcp-protocol/protocol-index.md:114`; `08-bmcp-protocol/protocol-index.md:122`; `08-bmcp-protocol/protocol-index.zh-CN.md:110`; `08-bmcp-protocol/protocol-index.zh-CN.md:118`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

| file:line (base → post-revert) | before (current target) | after (correct target) |
|---|---|---|
| `08-bmcp-protocol/protocol-index.md:237 → :237` | `:114` | `:122` |
| `08-bmcp-protocol/protocol-index.md:305 → :305` (row C-a) | `:114` | `:122` |
| `08-bmcp-protocol/protocol-index.md:331 → :331` | `:114` | `:122` |
| `08-bmcp-protocol/protocol-index.zh-CN.md:235 → :233` | `:110` | `:118` |
| `08-bmcp-protocol/protocol-index.zh-CN.md:303 → :301` (row C-a) | `:110` | `:118` |
| `08-bmcp-protocol/protocol-index.zh-CN.md:329 → :327` | `:110` | `:118` |

### 3.2 Existing CANDIDATE status anchor

The status sentence is at English line 203 and Chinese line 199. The existing citations instead point to English line 195 and Chinese line 191, which are not the status sentence. (`08-bmcp-protocol/protocol-index.md:195`; `08-bmcp-protocol/protocol-index.md:203`; `08-bmcp-protocol/protocol-index.zh-CN.md:191`; `08-bmcp-protocol/protocol-index.zh-CN.md:199`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

| file:line (base → post-revert) | before (current target) | after (correct target) |
|---|---|---|
| `08-bmcp-protocol/protocol-index.md:329 → :329` | `:195` | `:203` |
| `08-bmcp-protocol/protocol-index.zh-CN.md:327 → :325` | `:191` | `:199` |

### 3.3 Row C-a candidate-baseline range

Row C-a refers to the proposed 1.2.17 candidate-baseline block. That block occupies English lines 203–209 and Chinese lines 199–205. The existing ranges `:195-199` and `:191-195` do not identify that block. The correct target ranges are the same before and after the revert. (`08-bmcp-protocol/protocol-index.md:195-209`; `08-bmcp-protocol/protocol-index.zh-CN.md:191-205`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

| file:line (base → post-revert) | before (current target) | after (correct target) |
|---|---|---|
| `08-bmcp-protocol/protocol-index.md:305 → :305` (row C-a) | `:195-199` | `:203-209` |
| `08-bmcp-protocol/protocol-index.zh-CN.md:303 → :301` (row C-a) | `:191-195` | `:199-205` |

## 4. Not only one site

The phrase `canonical current version: NOT DECLARED` appears in four English locations and four Chinese locations: English `:122`, `:237`, `:305`, `:331`; Chinese `:118`, `:235`, `:303`, `:329`. The citation at row C-a is only one of the three drifted references in each language; the other listed references also require correction. (`08-bmcp-protocol/protocol-index.md:122`; `08-bmcp-protocol/protocol-index.md:237`; `08-bmcp-protocol/protocol-index.md:305`; `08-bmcp-protocol/protocol-index.md:331`; `08-bmcp-protocol/protocol-index.zh-CN.md:118`; `08-bmcp-protocol/protocol-index.zh-CN.md:235`; `08-bmcp-protocol/protocol-index.zh-CN.md:303`; `08-bmcp-protocol/protocol-index.zh-CN.md:329`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

## 5. Line-number impact

The citation-site locations in §3 account for the two-line deletion in the Chinese root file: each listed Chinese citation site after the deletion moves upward by two lines. The English citation-site line numbers do not move. No additional citation renumbering is required beyond the tables in §3. (`08-bmcp-protocol/protocol-index.zh-CN.md:219-329`; `08-bmcp-protocol/protocol-index.md:237-331`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

A repository-wide scan at the stated base found no citation targeting root Chinese line 221 or later. Therefore the two-line deletion does not require additional citation-target renumbering. (`origin/main` at `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

## 6. Verification

For this separate citation-only change:

1. Run `08-bmcp-protocol/scripts/check_protocol_index.py`. (`08-bmcp-protocol/scripts/check_protocol_index.py`)
2. Manually re-read each corrected citation and its target anchor against the post-revert files, using all three drift tables in §3. (`08-bmcp-protocol/protocol-index.md:122-331`; `08-bmcp-protocol/protocol-index.zh-CN.md:118-327`)
3. Confirm the citation-only diff does not include changes to the restored status wording or any file outside the two root protocol-index files. (`revert-plan-v2.md`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

Check output and the resulting citation-fix commit SHA: OPEN — evidence not supplied.

## 7. Non-claims

This document is a plan, not evidence that citation edits or verification have occurred.

It does not change the phrase `canonical current version: NOT DECLARED`, the status wording, either docs mirror, or any schema. (`08-bmcp-protocol/protocol-index.md:122`; `08-bmcp-protocol/protocol-index.zh-CN.md:118`; base `1e769dbd9d98d9f9e9ac7946ecdb8e3741796edf`)

**Status: PLAN ONLY — NOT EXECUTED**
