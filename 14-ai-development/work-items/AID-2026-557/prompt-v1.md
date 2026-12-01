---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-11-29"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-557/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Owner-authored task input for PR #1883. Its exact file-byte pins must be computed after this file is committed; implementation, CI, independent review and acceptance are not certified by this prompt."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "Owner-authored implementation task input for AID-2026-557: enforce INDEX prompt evidence parity with work-item manifests."
    canonical_scope_id: "ai-development/aid-2026-557-prompt-v1"
    canonical_scope_keywords:
      - "AID-2026-557"
      - "INDEX"
      - "prompt parity"
      - "manifest"
      - "T-09"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-557 — Enforce INDEX prompt evidence parity with manifests

## 1. Assignment and objective

You are implementing the Owner-authorized work item for PR #1883 in
`oahcom/AiMemoryBrainArchitecture`.

The objective is to make the work-item INDEX's prompt evidence declarations
consistent with the corresponding manifest's top-level prompt declarations.

The required check is T-09, implemented in
`scripts/check_traceability.py` and run by the existing repository-hygiene
workflow context. It must detect inconsistent, incomplete, malformed, or
undeclared prompt evidence claims without silently accepting them.

This work item covers the change already proposed by PR #1883:

- PR: #1883
- Title: `fix(gov): enforce INDEX prompt evidence parity with manifests`
- Head commit supplied for this task: `fbbfca1084d8532d5ad77964120b868667408af0`
- Base branch: `main`
- Base commit: `f1313bbe6783535518889ee0aa77a9e130a287b1`
- Tracking issue: #1540

The task is to document and govern this exact scope. Do not broaden the
implementation merely because related governance findings exist elsewhere.

## 2. Defect and intended invariant

The INDEX `Prompt` cell is a projection of the corresponding work-item
manifest's top-level `prompt_bytes` and `prompt_sha256`.

The repository already has checks that compare manifest prompt declarations
with the prompt snapshot and its Git blob. T-09 must enforce the remaining
consistency edge: INDEX cell to manifest declaration.

The invariant is:

1. A concrete INDEX byte declaration must agree with the manifest's
   top-level `prompt_bytes`.
2. A concrete INDEX SHA-256 declaration must agree with the manifest's
   top-level `prompt_sha256`.
3. Neither half may be silently omitted when the other half is concrete.
4. A malformed or conflicting declaration must fail closed.
5. A nested `session_evidence[].executed_prompt_sha256` is not a substitute
   for a top-level `prompt_sha256`.
6. An INDEX prompt claim must not pass when the manifest has no corresponding
   top-level declaration.
7. The check must not select one duplicate INDEX row and treat that choice as
   a valid unique declaration; duplicate-row diagnosis remains T-04's
   responsibility.

## 3. Required implementation scope

Implement and maintain the T-09 prompt parity validation in
`scripts/check_traceability.py`, in `validate_index_and_manifests()`.

The check must run from both supported entry paths:

- `python scripts/check_traceability.py --index-only`
- `python scripts/check_traceability.py`

Keep the check in the existing required repository-hygiene context:
`Check INDEX rows against the work-item tree`, in
`.github/workflows/repository-hygiene.yml`.

The check must compare the INDEX cell to the manifest's top-level fields,
not directly to prompt file bytes. The existing prompt/blob-pin checks remain
responsible for comparing manifest declarations with the committed prompt
snapshot and Git blob.

The implementation must reject at least:

- INDEX byte count differs from manifest `prompt_bytes`;
- INDEX digest differs from manifest `prompt_sha256`;
- conflicting digests in one INDEX cell;
- a missing half of the INDEX byte/digest pair;
- an incomplete manifest top-level byte/digest pair;
- an unparseable digest;
- an INDEX prompt claim for which the manifest has no top-level declaration;
- malformed or unsupported placeholder declarations outside the explicitly
  closed placeholder set.

The placeholder set must remain closed and explicit (including values such
as `PENDING` and `NOT_VERIFIED`). Do not add fuzzy inference or broad
substring-based acceptance.

Rows without a trailing pipe must continue to be parsed. Duplicate INDEX
rows must remain a T-04 finding; T-09 must not turn duplicate rows into a
pass by arbitrarily selecting one.

## 4. Baseline and historical findings

The supplied PR description reports 95 pre-existing T-09 findings on the
base tree:

- 41 `INCOMPLETE`;
- 39 `UNDECLARED`;
- 15 `BYTES_MISSING`.

Those findings are tracked in
`scripts/ci/baselines/t09-index-prompt.txt`.

The baseline is a ratchet, not a suppression mechanism:

- an unlisted finding must fail;
- a listed finding that no longer reproduces must fail;
- the baseline may shrink as canonical manifest pins are restored;
- the seven INDEX cells corrected by this PR must not be hidden in the
  baseline.

Do not edit approximately 80 unrelated manifests to clear the historical
findings in this work item. Restoring canonical prompt pins is a separate
change.

## 5. Required regression coverage

Maintain regression tests in
`scripts/test_check_traceability_index_prompt.py`.

The tests must exercise the parity check's success and failure boundaries,
including the mismatch, incomplete-pair, conflicting-digest, malformed-digest,
placeholder, undeclared-claim, and row-parsing cases.

The new tests must remain reachable through the repository's existing
`Self-check the traceability gate` workflow step. Do not replace the existing
test entry point with a new optional or advisory step.

## 6. Scope boundary

In scope:

- `scripts/check_traceability.py`;
- `scripts/test_check_traceability_index_prompt.py`;
- `scripts/ci/baselines/t09-index-prompt.txt`;
- `.github/workflows/repository-hygiene.yml`;
- the six corrected prompt declarations and one corrected status cell in
  `14-ai-development/work-items/INDEX.md`;
- the AID-2026-557 work-item records and its INDEX registration.

The INDEX changes must remain limited to the six corrected `Prompt` cells and
the one corrected `Status` cell described by PR #1883.

## 7. Explicit exclusions

Do not:

- repair the 95 historical findings or bulk-edit the approximately 80
  manifests that contain them;
- modify unrelated work-item `Review` or `Acceptance` cells;
- treat a merge as an independent review or Owner acceptance;
- change the INDEX header, separator, column count, row-block layout, row
  order, or unrelated rows;
- add a trailing pipe to AID-2026-071;
- change unrelated repository hygiene or governance checks;
- claim that this PR fixes the separate manifest blob-pin checker;
- claim that this PR resolves every prompt-provenance or registry finding;
- weaken any existing check, make T-09 advisory, or suppress its failures;
- change branch protection, required contexts, or merge-queue policy;
- claim independent review, CI success, merge, or Owner acceptance without
  the corresponding evidence and authority.

## 8. Acceptance criteria

AC1 — INDEX bytes parity

Given a work-item INDEX row with a concrete byte declaration, when its
manifest's top-level `prompt_bytes` differs, the checker fails and identifies
the work item and mismatch.

AC2 — INDEX digest parity

Given a work-item INDEX row with a concrete digest, when its manifest's
top-level `prompt_sha256` differs, the checker fails and identifies the
work item and mismatch.

AC3 — Pair completeness

A missing byte or digest half in either the INDEX declaration or the
manifest declaration must fail when the other half is concrete.

AC4 — Malformed and conflicting declarations

An unparseable digest or conflicting digests in one cell must fail. The
checker must not select a convenient value and pass.

AC5 — No nested-field substitution

A nested `session_evidence[].executed_prompt_sha256` must not satisfy a
missing top-level `prompt_sha256`.

AC6 — Closed placeholder handling

Only the explicit placeholder set is recognized. Unknown placeholder-like
values must not be accepted by fuzzy matching.

AC7 — Parser compatibility

Rows without a trailing pipe continue to be parsed. Duplicate-row diagnosis
remains T-04's responsibility.

AC8 — Baseline ratchet

The 95 supplied historical findings are represented by the baseline.
Unlisted findings and resolved-but-still-listed findings both fail.

AC9 — Required workflow reachability

T-09 runs through the existing required repository-hygiene context, and the
new regression tests run through the existing self-check step.

AC10 — No unrelated INDEX edits

The INDEX diff is limited to the six `Prompt` cell corrections and the one
`Status` cell correction described in PR #1883.

AC11 — No overclaiming

The work-item records and PR description distinguish author-reported test
results from independently verified CI, independent review, and Owner
acceptance.

## 9. Verification commands

Run and record the exact outputs and commit identity for:

```text
python scripts/check_traceability.py --index-only
python -m unittest scripts.test_check_traceability_index_prompt -v
python -m unittest scripts.test_check_traceability scripts.test_check_traceability_sanitize -v
python scripts/ci/check_test_reachability.py
```

Also run the repository's required repository-hygiene workflow context on
the exact PR head.

Negative verification must cover the cases documented in the PR description,
including byte mismatch, digest mismatch, incomplete manifest declaration,
and an INDEX row hidden inside an HTML comment. Each negative fixture must
fail for the intended diagnostic, and the working tree must be restored
after each fixture.

Do not convert an author-reported result into a newly executed result. Record
the commit, command, exit status, and captured output for each actual run.

## 10. Delivery and governance requirements

- Register this work item as `AID-2026-557`.
- Keep the manifest's `work_item_id`, directory name, INDEX row, PR body, and
  authoritative claim record consistent.
- Record the supplied implementing session UUID exactly.
- Pin the exact bytes of this `prompt-v1.md` after it is committed. Compute
  SHA-256 from the file bytes and the Git blob OID from the committed object;
  do not estimate or transcribe a digest.
- Keep prompt provenance marked `NOT_VERIFIED` unless the exact transmission
  and byte provenance have actually been verified.
- Keep review and acceptance unassigned until their separate authorization
  evidence exists.
- Keep the PR body evidence path as a standalone unquoted line and ensure
  that the path exists in the PR head tree before updating the body.
- Preserve fail-closed behavior in the Session Evidence validation. Diagnose
  any PR-body digest/API failure separately; do not bypass it.

This prompt defines the authorized task boundary. Any material scope change
requires a separate explicit Owner decision.
