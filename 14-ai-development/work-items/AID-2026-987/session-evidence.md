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

# Session role / use case

Repair authoring session for AID-2026-987. The session was given the measured defect that
`Session Evidence self-test (base)` and `(head)` both fail on main. The job itself is healthy: it installs
Python 3.13 and PyYAML 6.0.2 and runs `python3 -m unittest discover -s tests/session_evidence`, which
fails 2 of 270 tests. Both failures name the same citation: the AID-2026-345 carrier and the
SYS-RISK-001 registers still cite lines that a later normative-doc commit moved.

implementing_ai_session: 9router-hermes-subagent (AID-2026-987)

## Actual AI input

`prompt-v1.md` in this directory.

The session's stated rationale: the quotes are unchanged and still exist in the sources, so the evidence
is intact and only the line numbers are stale. Repairing the numbers restores the gate without touching a
single assertion; editing the sources or relaxing the validator would destroy the evidence they carry.

## AI-visible output

- `14-ai-development/work-items/AID-2026-345/carrier-data.yaml`: eight `path_line` numbers re-pinned
  (operation gate 101->104, 120->123; completion contract 54->56, 67->69, 71->73, 79->81, 166->168,
  169->171). Quotes, states and scores unchanged.
- `reviews/architecture/SYS-RISK-001.en.md` and `.zh-CN.md`: the same six re-pins in each register's §4
  and revision rows, in both language versions.
- `tests/session_evidence/test_aid_2026_345_carriers.py`: one regression test that re-reads the real
  carrier and requires every citation to begin the line it points at.

## Coordinator verification (measured, not asserted)

- Pre-fix: `python -m unittest discover -s tests/session_evidence -p "test_*.py"` ran 270 tests,
  `FAILED (failures=2)`, first failure
  `R10_QUOTE_MATCHES_LINE R-01 quote does not equal the complete source line: 03-memory-brain/forget-fence-operation-and-publication-gate.md:101`.
- Post-fix: the same command ran 271 tests, `OK`.
- `cargo fmt --all -- --check`: exit 0 (no Rust source touched).

## Not verified

- Exact-Head CI, independent review and Owner acceptance are not asserted here.
- The gate remains line-sensitive by design: any future insert above one of these quoted lines will turn
  the two self-tests red again, and the regression test will name the citation to re-pin.
