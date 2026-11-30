# AID-2026-432 Session Evidence

## Session role / use case

IMPLEMENTER — repair the Session Evidence validator so that legal input is
not rejected, without relaxing any rule the gate enforces.

## Actual AI input

The executed prompt is committed verbatim at
`14-ai-development/work-items/AID-2026-432/prompt-v1.md` (1866 bytes,
SHA-256 `a1e69759767608b1abbeaad953eb269f4d167f71c7c98d52da628c305df7f1c1`,
Git blob `0263fced87e322c8bd52be692c67b68dcaf2249b`).

In summary the prompt assigned this session to: fetch the raw `MISSING:` lines
from seven failing `Session Evidence` jobs, classify each failure, obtain a
ruling from the adjudication session, implement only the accepted validator
fixes inside this package's own scope, and open a pull request reporting the
head SHA.

## AI-visible output

The visible outputs produced from that input:

- Raw failure lines recovered from job logs for #1724, #1723, #1722, #1721,
  #1710, #1699 and #1685.
- A minimal reproduction of the `duplicate field issue_refs` defect:

  ```
  session_evidence:
    - role: "implementer"
      issue_refs: []
      status: "DONE"
  → ValidationError: duplicate field issue_refs
  ```

- Validator changes in `scripts/governance/session_evidence/validate.py`:
  `issue_refs_seen` state machine, outer-emphasis stripping in
  `_normalise_label` plus an offset-preserving match line in `_extract_field`,
  the `session evidence` inline-only alias, and required-format guidance on
  field and mapping-table errors.
- 19 regression tests in `tests/session_evidence/test_validate.py`
  (`SessionEvidenceBlockerRegressionTests`); the full suite reports
  `Ran 182 tests ... OK`.
- Re-running the patched parser over the seven real pull-request bodies and the
  AID-2026-356 manifest: #1710 now parses, #1721 now recognises its fields, and
  #1685 / #1722 / #1723 / #1724 / #1699 remain owner data repairs as ruled.

## Execution boundary

No effective date, mapping-table structure, evidence-heading rule, workflow
file or other pull request's branch was changed. The `NOT_APPLICABLE` policy
was not touched.
