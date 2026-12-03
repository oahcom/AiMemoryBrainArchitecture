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
`Session Evidence self-test (base)` and `(head)` both failed on main with
`R10_QUOTE_MATCHES_LINE R-01 quote does not equal the complete source line:
03-memory-brain/forget-fence-operation-and-publication-gate.md:101`. It reproduced the failure locally,
re-pinned the citations, and then found that #2427 had already merged the same re-pins. The only
remaining durable value is the drift pin, which the Owner disposition on the superseded PR explicitly
invited as a standalone change.

implementing_ai_session: 9router-hermes-subagent (AID-2026-987)

## Actual AI input

`prompt-v1.md` in this directory.

The session's stated rationale: the citations were re-pinned by hand once; a test that re-reads the real
carrier is what stops the next normative-doc insertion from turning the same two self-tests red again.

## AI-visible output

- `tests/session_evidence/test_aid_2026_345_carriers.py`: one test,
  `test_real_carrier_citations_survive_doc_line_shifts`, which walks every `path_line`/`quote` pair in the
  committed carrier and requires the cited line to start with the quote's first 40 normalized characters.

## Coordinator verification (measured, not asserted)

- Main before the change: `python -m unittest discover -s tests/session_evidence -p "test_*.py"` ran
  270 tests, `OK` (the #2427 re-pins are already in the tree).
- With the drift pin: the same command ran 271 tests, `OK`.
- `cargo fmt --all -- --check`: exit 0 (no Rust source touched).

## Not verified

- Exact-Head CI, independent review and Owner acceptance are not asserted here.
- The pin is line-sensitive by design: it fails when a source line moves, and it does not attempt to
  locate the quote elsewhere.
