Track 80 Wave 1 zero-conflict root-cause implementation for P0 Issue #3327 targeting release/2026-12-12 (6981b9e68e08f44008cd4b823d2a2f4e0d14cde4):

1. Fix scripts/gov_doc_fail_closed.py (L107-110) to forward all check_scope_and_relations violations (DM-07, DM-11, DM-12, DM-13) fail-closed and add real positive/negative fixture tests in tests/test_gov_doc_fail_closed.py.
2. Add GOV-DOC-002 document_metadata frontmatter to 00-governance/bilingual-documentation-policy.md; verify ARCHITECTURE_ROADMAP.md compliance.
3. Align three-way V3 SSOT across 13-engineering-decisions/decision-register.{md,en.md}, 13-engineering-decisions/architecture-freeze-v3-contract.{md,en.md}, and .ai/BASELINE_PROMPT.md on OD-01..OD-04, FC-3, C-DEC-007, and 14-crate (+ brain-bench), with regression tests in tests/test_doc_gov_ssot_alignment.py.
4. Claim AID-2027-1133 atomically, author manifest.yaml, prompt-v1.md, and session-evidence.md, verify all local CI gates pass with 0 violations, and open PR targeting release/2026-12-12 while deferring files overlapping #3930/#3954/#3955 to Wave 2.
