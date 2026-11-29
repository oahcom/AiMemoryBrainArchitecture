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
        - "14-ai-development/work-items/AID-2026-421/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt snapshot authored from the supplied task; repository application and execution are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      superseded_by: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-421"
      - "Issue #1700"
      - "Session Evidence reference parsing"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-421 — Fix reference-line parsing order

## Snapshot identity

This file is the prompt snapshot for the implementation task associated with GitHub Issue #1700. It preserves the requested task and constraints; it is not evidence that the implementation has been applied, tested, reviewed, or merged.

The applying operator must mechanically calculate and fill the prompt SHA-256, Git blob SHA, and byte count from the exact committed snapshot bytes. This snapshot does not invent or pre-populate those values.

## Repository and work-item identity

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Work item: `AID-2026-421`
- Issue: `#1700`
- Branch: `fix/aid-2026-421-evidence-ref-parsing`
- Base branch: `main`
- Base commit: `b6196c47da929d137e751671787484e489d7d23b`
- Implementing AI session: `6b0bebd1-35b8-83ec-8aac-71bd6c9c13f7`

## Observed defect

In `scripts/governance/session_evidence/validate.py`, `_parse_reference_lines` currently strips surrounding backticks before removing Markdown list markers. For the common PR/Issue declaration:

```text
Session evidence reference(s):
- `14-ai-development/work-items/AID-2026-XXX/session-evidence.md`
```

the first normalization step leaves the leading list marker in place, so the backtick stripping does not remove the opening backtick. The later list-marker removal then exposes that backtick as part of the path. `check_04` consequently reports a missing path whose name begins with a backtick.

The same helper parses both PR declarations and Issue declarations, so both forms are affected.

The supplied reproduction on PR #1676 changed only the reference declaration to same-line inline form:

```text
Session evidence reference(s): `path`
```

That form passed with `AI-SESSION-EVIDENCE: PRESENT`, exit 0.

## Required implementation

Change only the normalization order inside `_parse_reference_lines`:

1. Normalize HTML `<br>` variants to line breaks, preserving current behavior.
2. Split non-empty lines.
3. Remove a Markdown list marker (`- ` or `* `) before stripping backticks.
4. Preserve pipe-delimited table-cell handling.
5. Preserve the existing `N/A` behavior, including rejection when `N/A` is mixed with evidence paths.
6. Preserve duplicate-reference rejection.
7. Preserve the `no evidence references` error for empty input.

Do not change any check's acceptance criteria, effective-at policy, PR template, or unrelated parser behavior.

## Required regression tests

Append a `unittest.TestCase` class to `tests/session_evidence/test_validate.py`, using the existing `tests/session_evidence/support.py` fixture style and no new dependencies.

At minimum, prove that these three forms all parse to the same canonical path:

- Inline backticks: `` `path` ``
- Markdown bullet plus backticks: `- `path``
- Bare Markdown bullet: `- path`

Also prove:

- A single `N/A` line still returns `[]`.
- `N/A` combined with a path still raises `validate.ValidationError`.
- Empty input retains the `no evidence references` error.

## Required work-item artifacts

Create:

- `14-ai-development/work-items/AID-2026-421/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-421/session-evidence.md`
- `14-ai-development/work-items/AID-2026-421/manifest.yaml`
- One AID-2026-421 row in `14-ai-development/work-items/INDEX.md`

The manifest must identify Issue `#1700`, the supplied base SHA, the branch, and the exact implementing session. Its `session_evidence[].issue_refs` must use block form with no inline list value. The `documentation` paths must resolve in the PR Head tree; do not reference `14-ai-development/work-items/registry/work-item-claims.yaml`, which exists only on the separate `work-item-claims` branch.

Set `prompt_commit_trace_initial_registration: true`. The applying operator must fill prompt digest and blob identity mechanically from the exact snapshot bytes before relying on initial-registration eligibility.

## Session Evidence identity

The session evidence document must include the exact standalone line:

```text
implementing_ai_session: 6b0bebd1-35b8-83ec-8aac-71bd6c9c13f7
```

It must also include the nine session identity fields in a table. Do not claim the prompt digest or byte count before they have been mechanically calculated.

## Issue and PR evidence mapping

Issue #1700 predates `AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC=2026-12-01T00:00:00Z`. The PR's per-Issue mapping must therefore use:

```text
| #1700 | LEGACY_UNDECLARED | N/A |
```

Do not declare Issue #1700 as `YES` or invent an Issue declaration that is not present.

The PR-level declaration must use `AI-assisted work: YES` and a same-line inline evidence reference to the AID-2026-421 session-evidence document. The PR mapping table header must be exactly:

```text
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
```

## Delivery constraints

- Provide exact replacement/create/insert blocks for the requested files.
- The validator's decision criteria and the effective-at policy must remain unchanged.
- Do not modify the PR template.
- Do not claim that files have been applied, tests have run, CI has passed, a PR has been merged, independent review has occurred, or Owner acceptance has been granted.
- Keep this work scoped to the parser normalization order, regression tests, and the associated work-item records.
