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

# Work Item Prompt: AID-2026-983

## Objective

Repair the three reproducible content/CI reds measured on
`oahcom/AiMemoryBrainArchitecture` at base commit:

`16565bb1ada8aa547511be2cc0e2ce63e18310ab`

Repository worktree: `D:\code\wt-3red`.

The repair is limited to the following three findings.

## 1. Work Item manifest schema

The check is already green on the supplied baseline.

Evidence:
- `check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json` exits 0.
- AC4 violations: 0.
- Regressions: 0.
- GitHub check-run for `16565bb1ad` concludes `success`.
- Upstream PR #2386 (AID-2026-964) fixed the original invalid documentation path.

Constraint:
- Do not modify this checker, its baseline, or unrelated manifests.
- Do not create an artificial change to manufacture a commit.

## 2. Repository hygiene

The measured failure is exactly:

`index membership violation: directory present, no index entry: 14-ai-development/work-items/AID-2026-963`

The AID-2026-963 directory and its manifest, prompt snapshot and session evidence are legitimate.

Required repair:
- Regenerate `14-ai-development/work-items/INDEX.md` using the official generator:
  `python -X utf8 scripts/render_work_item_index.py --write`
- Do not manually edit generated INDEX content.
- Verify with:
  `python -X utf8 scripts/render_work_item_index.py --check`

Expected result: exit 0, covering 367 work-item directories.

## 3. Session Evidence citation line drift

Two tests failed before repair:

- `test_aid_2026_345_carriers.CarrierRulesTest.test_positive`
- `test_aid_2026_345_register_quotes.RegisterCitationTest.test_every_section4_quote_equals_its_cited_line`

Root cause:
- Commit `e93f1a8dfa` (#2373) expanded frontmatter in two normative documents.
- `03-memory-brain/forget-fence-operation-and-publication-gate.md` body shifted by 3 lines.
- `01-system-architecture/forget-fence-and-completion-contract.md` body shifted by 2 lines.
- Citation line numbers in AID-2026-345 and SYS-RISK-001 were not updated.
- Original quote text remains unchanged and uniquely matches its source line.

Required repair:
- Update only stale line numbers in:
  - `14-ai-development/work-items/AID-2026-345/carrier-data.yaml`
  - `reviews/architecture/SYS-RISK-001.en.md`
  - `reviews/architecture/SYS-RISK-001.zh-CN.md`
- Update both occurrences of R-01/R-03/R-05 references in each review file: the opening risk table and §4 register.
- Preserve every quote exactly.
- Preserve every assertion exactly.
- Do not change the normative source documents.

## Mandatory constraints

- Do not weaken assertions.
- Do not skip tests.
- Do not add tautological assertions.
- Do not modify the manifest schema checker, repository hygiene checker, test implementation, or baseline.
- Do not change quote text.
- Do not modify the two normative source documents.
- Keep the three repairs independently attributable in separate commits.
- Do not claim exact-Head CI, independent review, or Owner acceptance without evidence.

## Expected changed implementation files

1. `14-ai-development/work-items/INDEX.md`
2. `14-ai-development/work-items/AID-2026-345/carrier-data.yaml`
3. `reviews/architecture/SYS-RISK-001.en.md`
4. `reviews/architecture/SYS-RISK-001.zh-CN.md`

The three AID-2026-983 registration files are additional work-record files, not implementation changes.

## Verification

Run the manifest schema check, repository hygiene check, INDEX consistency check, both focused Session Evidence tests, the complete Session Evidence test suite, and `cargo fmt --all -- --check`.

Record actual exit codes and outputs. Never substitute expected results for measured results.
