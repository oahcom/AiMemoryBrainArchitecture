---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-449/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The original platform prompt and its provenance have not been independently authenticated."
    usage_status: Active
    modification_status: Active-Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Task input and acceptance requirements for AID-2026-449."
    canonical_scope_id: "ai-development/aid-2026-449-prompt"
    canonical_scope_keywords:
      - "AID-2026-449"
      - "INDEX prompt placeholders"
      - "C5_INDEX_PROMPT_PLACEHOLDERS"
      - "prompt metadata"
      - "documentation-link checker"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Task prompt — AID-2026-449

## Repository and role

Repository: `oahcom/AiMemoryBrainArchitecture`

Work Item: `AID-2026-449`

Branch: `fix/aid-449-index-prompt-placeholders`

Base branch: `main`

Base commit:

`267733e311cff37c1c852d49343bdabfa1c1b0b0`

The task is to document and register the already-applied correction to
Work Item index prompt metadata and the candidate-tree-wide checker rule
that detects unresolved prompt placeholders.

The operator applies authored content verbatim, calculates prompt pins,
runs validation, commits, opens the PR, and reports CI and review outcomes.
Do not claim that unreported CI, review, merge, or Owner-acceptance steps
have occurred.

## Defect

The Work Item index contained unresolved prompt metadata placeholders in
the rows for AID-2026-385 and AID-2026-388.

The uncorrected index included these placeholders:

- AID-2026-385: `__PROMPT_BYTES__`
- AID-2026-388: `__PROMPT_SHA256__`
- AID-2026-388: `__PROMPT_BYTES__`

The documentation-link checker did not reject these unresolved values.

## Measured prompt metadata

The operator supplied the following measured values. Preserve them exactly.

### AID-2026-385

- Prompt file: `14-ai-development/work-items/AID-2026-385/prompt-v1.md`
- Bytes: `5525`
- SHA-256: `c93589fe20ef5de529c3e0b677d313c288576c9b897de924383d822ef0bbbd4d`
- Git blob: `58de051dbe647259a55099a5d4e6fed01b093f0f`

### AID-2026-388

- Prompt file: `14-ai-development/work-items/AID-2026-388/prompt-v1.md`
- Bytes: `9504`
- SHA-256: `e3994e46873ea3087646446f77ad5022b698b8fa12f0b0efd50d7c83ca4c0cdb`
- Git blob: `bb40fbe00a0187411c70b7b7fc497ff06a8db3ea`

The corresponding manifests receive top-level `prompt_bytes` fields:

- AID-2026-385: `prompt_bytes: 5525`
- AID-2026-388: `prompt_bytes: 9504`

The INDEX rows use the same measured SHA-256 and byte-count values.
The SHA-256 is enclosed in backticks; the byte count is not.

## Checker requirement

Add a candidate-tree-wide rule named:

`C5_INDEX_PROMPT_PLACEHOLDERS`

The rule detects unresolved placeholders matching:

`__PROMPT_[A-Za-z0-9_]+__`

The checker must:

1. Inspect `14-ai-development/work-items/INDEX.md` from the candidate
   Git tree.
2. Report each unresolved placeholder with its line number, index path,
   associated AID when present, and placeholder text.
3. Run independently of the manifest documentation ratchet.
4. Reject a placeholder that already exists in the baseline. It must not
   be grandfathered.
5. Avoid reading the working tree or baseline INDEX content for this check.
6. Preserve existing isolated manifest test fixtures: if the candidate
   tree does not contain `INDEX.md`, the C5 function returns no findings.
   Such a tree is an incomplete fixture or partial tree, not a C5 violation.

The implementation imports `re`, adds C5 to `RULE_ORDER`, defines
`validate_index_prompt_placeholders(...)`, and invokes it from `evaluate()`
outside the manifest ratchet loop.

## Regression coverage

Add three C5 tests:

1. An unresolved `__PROMPT_BYTES__` placeholder in a candidate INDEX
   causes exit code 1 and identifies the INDEX path, line, AID, and
   placeholder.
2. Replaced prompt metadata values cause exit code 0 and produce
   `violations=0`.
3. A placeholder already present in the baseline, with the INDEX unchanged
   in the candidate, still causes exit code 1. The test also establishes
   `grandfathered=1` and `enforced=0`, proving the C5 finding is not
   grandfathered by the manifest ratchet.

## Operator-reported execution results

The corrected implementation and tests were executed with:

`python -X utf8 scripts/test_check_work_item_documentation_links.py`

Result:

`Ran 25 tests ... OK`

Exit code: `0`.

The operator also ran the new checker against the uncorrected historical
tree using:

`--tree 267733e31 --baseline 267733e31`

Result: exit code `1`, with exactly these three findings:
