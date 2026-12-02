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

# Session role / use case

Builder implementation session for AID-2026-736, repairing the fifteen work-item manifests that
regressed the manifest schema AC4 ratchet on `--tree HEAD` and returning the tree gate to green.

implementing_ai_session: 9router_hermes (Little Code Sauce, opencode 2.4, Windows PowerShell)

## Actual AI input

Repair the fifteen manifests listed in the carrier prompt, one class at a time, without changing
`schema_version`, `relationship_enum`, the AC4 baseline or any exemption; verify with the same
command the gate runs, plus the batch report and the checker's unit suite.

## AI-visible output

- Before: `Manifest schema v2: total=316 compliant=182`; `AC4 violations: 15 manifest(s)`;
  `Legacy ratchet new regressions: 170`; gate exit 1.
- After: `Manifest schema v2: total=316 compliant=197`; `AC4 violations: 0 manifest(s)`;
  `Legacy ratchet new regressions: 0`; gate exit 0.
- `check_work_item_manifest_schema.py --batch-report`: exit 0, `new regressions: 0`.
- `python scripts/test_check_work_item_manifest_schema.py`: 39 tests, OK.
- No schema byte, no baseline byte and no exemption was changed: the diff touches manifest content
  only, plus this carrier and its INDEX row.
