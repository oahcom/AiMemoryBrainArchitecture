---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-423/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt snapshot authored from the supplied task; repository application and execution are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-423"
      - "DEF-gates-28"
      - "Session Evidence field extraction"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-423 — Skip Markdown code when extracting Session Evidence fields

## Snapshot identity

This file is the prompt snapshot for the implementation task associated with the new tracking Issue for AID-2026-423. It preserves the requested task and constraints; it is not evidence that the implementation has been applied, tested, reviewed, or merged.

The applying operator must mechanically calculate and fill the prompt SHA-256, Git blob SHA, and byte count from the exact committed snapshot bytes. This snapshot does not invent or pre-populate those values.

## Repository and work-item identity

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Work item: `AID-2026-423`
- Issue: `PLACEHOLDER_ISSUE`
- Branch: `fix/aid-2026-423-fenced-field-extraction`
- Base branch: `main`
- Base commit: `430cd6f730f2c92f1afc5ccfa794f13992f27a54`
- Implementing AI session: `6b0bebd1-35b8-83ec-8aac-71bd6c9c13f7`

## Observed defect

`scripts/governance/session_evidence/validate.py::_extract_field` scans Markdown bodies without excluding code examples. A field-looking line inside a fenced example can therefore be mistaken for an actual Issue declaration.

This can cause a false incomplete-declaration error when an example contains only one of the expected fields. It can also create a false positive when an example contains a status declaration that the Issue author never made. The same extraction path is used when processing Issue declarations linked from a pull request.

Inline backtick-delimited examples can cause the same category of false field recognition.

## Required implementation

Change only field extraction so that field-label scanning ignores:

1. Fenced Markdown code blocks opened by at least three backticks.
2. Fenced Markdown code blocks opened by at least three tildes.
3. Unclosed fences, which exclude the remainder of the body.
4. Same-line inline-code spans delimited by backticks.

Preserve existing field semantics outside code:

- Both Markdown heading fields (`## Label`) and inline label/value fields (`Label: value`) remain supported.
- Existing `FIELD_ALIASES` normalization remains unchanged.
- A hash-prefixed token such as `#101` must not become a Markdown heading.
- `_field_value_from_lines` continuation behavior remains unchanged for `N/A`, multi-line references, and table cells.
- A valid declaration before an unclosed fence remains discoverable.
- A field-looking example inside a fence or inline-code span must not be treated as a declaration.

Do not change any acceptance criteria, the effective-at boundary, PR templates, workflows, or unrelated parser behavior.

## Required regression tests

Append a `unittest.TestCase` class to `tests/session_evidence/test_validate.py`, using the existing `tests/session_evidence/support.py` fixtures and no new dependencies.

Cover:

- A fenced Issue example containing the evidence-reference field label is not extracted.
- A real declaration immediately after a closed fence is still extracted.
- A field label wrapped in inline backticks is not extracted.
- A valid declaration before an unclosed fence remains extracted.
- A field-looking label after an unclosed fence is ignored.

Test both backtick and tilde fenced blocks.

## Required work-item artifacts

Create:

- `14-ai-development/work-items/AID-2026-423/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-423/session-evidence.md`
- `14-ai-development/work-items/AID-2026-423/manifest.yaml`
- One AID-2026-423 row in `14-ai-development/work-items/INDEX.md`

The manifest must identify the supplied base SHA, branch, and implementing session. The tracking Issue number remains `PLACEHOLDER_ISSUE` until the new Issue is opened. Its `session_evidence[].issue_refs` must use block form with no inline list value. Documentation paths must resolve in the PR Head tree; do not reference `14-ai-development/work-items/registry/work-item-claims.yaml`.

Set `prompt_commit_trace_initial_registration: true`. The applying operator must mechanically fill the prompt digest and blob identity from the exact snapshot bytes before relying on initial-registration eligibility.

## Session Evidence identity

The session evidence document must include the exact standalone line:

```text
implementing_ai_session: 6b0bebd1-35b8-83ec-8aac-71bd6c9c13f7
```

It must also include the nine session identity fields in a table. Do not claim the prompt digest or byte count before they have been mechanically calculated.

## Issue and PR evidence mapping

The Issue body must describe the defect and required behavior without placing either declaration-field label as a bare field line. Use equivalent descriptive wording or inline-code quoting for examples.

The PR body must include the overall AI-assisted declaration and a same-line inline reference to the AID-2026-423 session-evidence document. Its per-Issue mapping must use `LEGACY_UNDECLARED` and `N/A` for the Issue predating the effective-at boundary, once the tracking Issue number is known.

## Delivery constraints

- Provide exact replacement/create/insert blocks for the requested files.
- Do not change the Session Evidence gate's decision criteria or the effective-at policy.
- Do not modify the PR template or workflow.
- Do not claim files have been applied, tests have run, CI has passed, a PR has merged, independent review has occurred, or Owner acceptance has been granted.
- Keep the work scoped to field extraction, regression tests, and the associated work-item records.
