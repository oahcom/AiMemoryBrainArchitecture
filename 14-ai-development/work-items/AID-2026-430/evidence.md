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
        - "14-ai-development/work-items/AID-2026-430/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "This record preserves PR #1704 facts and author-reported measurements. It does not independently reproduce the PR's tests, CI checks, or negative fixtures."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Evidence record for AID-2026-430; it does not establish normative requirements, independent review, or Owner acceptance."
    canonical_scope_id: "ai-development/aid-2026-430-evidence"
    canonical_scope_keywords:
      - "AID-2026-430"
      - "T-09"
      - "INDEX prompt parity"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-430 — Evidence

## E1 — Work-item identity and PR scope

- Work item: `AID-2026-430`.
- Repository: `oahcom/AiMemoryBrainArchitecture`.
- Pull request: #1704.
- PR title: `fix(gov): enforce INDEX prompt evidence parity with manifests`.
- Supplied PR head: `fbbfca1084d8532d5ad77964120b868667408af0`.
- Base branch: `main`.
- Base commit: `f1313bbe6783535518889ee0aa77a9e130a287b1`.
- Tracking issue preserved from the current PR body: #1540.

The PR head's reported changed-file set is:

```text
.github/workflows/repository-hygiene.yml
14-ai-development/work-items/INDEX.md
scripts/check_traceability.py
scripts/ci/baselines/t09-index-prompt.txt
scripts/test_check_traceability_index_prompt.py
```

The work-item files in this directory are governance records for the PR and
are not part of the original five-file implementation diff.

## E2 — Defect statement

The PR description reports that six INDEX `Prompt` cells and one `Status`
cell contained stale values after an earlier INDEX correction. T-03 checked
requirement membership and T-04 checked row/manifest existence, but neither
checked the content parity of a Prompt cell against the corresponding
manifest's top-level prompt declarations.

T-09 adds the missing comparison:

- INDEX `Prompt` byte count against manifest top-level `prompt_bytes`;
- INDEX `Prompt` SHA-256 against manifest top-level `prompt_sha256`.

The comparison is intentionally against the manifest declaration. Existing
prompt/blob-pin checks remain responsible for comparing manifest pins to the
committed prompt file and Git blob.

## E3 — Baseline evidence reported by PR #1704

The PR description reports the following pre-existing findings on its base:

```text
95 total
41 INCOMPLETE
39 UNDECLARED
15 BYTES_MISSING
```

The PR adds:

```text
scripts/ci/baselines/t09-index-prompt.txt
```

The stated baseline contract is shrink-only:

- a finding not listed in the baseline fails;
- a listed finding that stops reproducing fails;
- historical findings are not silently suppressed;
- the seven corrected INDEX cells are not included in the baseline.

These counts and the baseline behavior are PR-author-reported and have not
been independently reproduced by this evidence record.

## E4 — Test and measurement statements reported by PR #1704

The PR description reports:

```text
cd scripts && python -m unittest test_check_traceability_index_prompt
Ran 14 tests
OK
```

It also reports:

```text
python -m unittest test_check_traceability test_check_traceability_sanitize
Ran 47 tests
OK
```

And:

```text
python scripts/ci/check_test_reachability.py
Test reachability: 106 test files, 106 reachable, 0 unreachable
```

The PR description reports negative fixtures for:

- changing an INDEX byte count from 4370 to 4428;
- changing the final digit of an INDEX SHA-256;
- removing manifest `prompt_sha256` while retaining the INDEX digest;
- wrapping an INDEX row in an HTML comment.

The described expected behavior is a non-zero exit with the corresponding
T-09 or T-04 diagnostic.

All results in this section are preserved as claims from the PR description.
They are not represented as independently executed by this work-item record.

## E5 — Scope exclusions preserved

This work item does not claim to:

- repair the 95 baseline findings;
- edit the approximately 80 manifests containing historical findings;
- fix the separate manifest blob-pin checker implementation;
- resolve every prompt-provenance issue;
- authorize changes to unrelated Review or Acceptance cells;
- establish independent review or Owner acceptance merely because a PR
  merges or CI passes.

The INDEX header, separator, row layout, unrelated rows, and the missing
trailing pipe on AID-2026-071 are explicitly outside the authorized change.

## E6 — Separate Session Evidence body-digest diagnostic

The supplied Session Evidence log reports:

```text
echo "::error::could not compute the PR body digest"
exit 1
```

This message establishes that the digest-computation step failed. By itself,
it does not identify whether the underlying cause was an HTTP/API response,
transport failure, malformed response, or JSON parsing failure.

This diagnostic is separate from T-09 correctness and must be investigated
without weakening the fail-closed PR-body validation.

Required diagnostic evidence, if this failure persists:

- HTTP status code;
- response body or a safely bounded diagnostic excerpt;
- transport/curl stderr;
- JSON parser error, if parsing was attempted;
- exact workflow run and PR head identity.

Do not treat the addition of this work-item record as proof that the
PR-body digest failure is fixed.

## E7 — Review and acceptance boundary

At the time this record is authored:

- independent exact-Head review is not claimed;
- Owner acceptance is not claimed;
- required GitHub Actions checks are not independently certified here;
- no merge commit is claimed.

These statuses must be updated only from their respective authoritative
evidence.
