---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Verified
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

# Session evidence — AID-2026-992

## What was observed before anything changed

`python -X utf8 scripts/check_document_management.py` on `origin/main` at
`bc0ff0a742`:

```text
13-engineering-decisions/decision-register.en.md: DM-02 role not in enumeration: 'governance-register'
13-engineering-decisions/decision-register.md: DM-02 role not in enumeration: 'governance-register'
14-ai-development/work-items/AID-2026-832/session-evidence.md: DM-02 modification_status not in enumeration: 'Added'
DM-14 categorized_scopes 'historical-archive' declares 261 documents but 264 unclassified governed documents match
FAIL: 4 error(s)
exit=1
```

The three repairs on `lane-gov/metadata2` (`7ca2e5c9a9`, `dfbc28553c`) were
written against `87924de323`. `#2444` (`63a827d3f5`) merged after them and
introduced two further DM-02 errors by setting `role: governance-register` in
both decision-register files; that value is not in the closed enumeration in
policy section 9. Carrying the three repairs alone would therefore still leave
the gate red.

## What was changed

- `00-governance/document-scope-registry.yaml`: `historical-archive` count
  261 -> 264. The value is recomputed against main's tree (the lane's 263 was
  computed before `#2444` and `#2450` added documents), not copied.
- `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`:
  `approved_version.value` `ec3472a654...` -> `a8cb09165f...`. The old pin is
  not an ancestor of `main` (it is the pre-squash lane commit);
  `a8cb09165f` is the commit that landed the same text on `main`, and the body
  hash is identical at both pins.
- `14-ai-development/work-items/AID-2026-832/session-evidence.md`:
  `modification_status: Added` -> `Modified`. `Added` is not in
  `MODIFICATION_STATUSES`.
- `13-engineering-decisions/decision-register.md` and `.en.md`:
  `role: governance-register` -> `decision-record`, restoring the value the
  files carried before `#2444` and the value the enumeration contains.

## Verification

```text
python -X utf8 scripts/check_document_management.py
GOV-DOC-002: ... 0 error(s)
exit=0

python -X utf8 scripts/check_document_management.py --require-changed origin/main
exit=0

python -m unittest scripts.test_check_document_management
OK

cargo fmt --all -- --check
exit=0
```

## What is not asserted

Exact-Head CI, independent review and Owner acceptance. The claim for
`AID-2026-992` is created as a create-only ref before the pull request opens.
