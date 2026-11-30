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
      last_verified_date: "2026-11-30"
      last_verification_note: "Issue evidence and implementation specification recorded; local regression verification pending."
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
    canonical_scope: null
    canonical_scope_id: "ai-development/work-items/AID-2026-449/evidence"
    canonical_scope_keywords:
      - "yaml"
      - "sha-fixtures"
      - "test-determinism"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Evidence — AID-2026-449

## Issue

Issue #1747:

test(ci): quote SHA fixture values to prevent YAML numeric coercion

Created: 2026-11-30T06:21:29Z.

The issue predates 2026-12-01T00:00:00Z and is therefore historical
under the supplied Session Evidence policy.

## Path correction

The issue description identifies:

    tests/check_manifest_base_pointers.py

The measured actual repository path is:

    scripts/ci/test_check_manifest_base_pointers.py

The actual production checker is:

    scripts/ci/check_manifest_base_pointers.py

The test module imports the production checker through its SCRIPT path.

## Root cause

The test fixture constructs YAML using an unquoted abbreviated SHA:

    f"base_commit_sha: {self.root_commit[:8]}\n"

PyYAML interprets an all-numeric scalar such as:

    95382938

as an integer.

Consequently, the checker receives an integer rather than the intended
string and emits:

    reason=invalid_value_type value=95382938

instead of the intended abbreviated-SHA diagnostic:

    reason=sha_must_be_40_hex

The issue author measured an approximate probability of:

    (10/16)^8 ≈ 2.33%

## Affected test methods

Three existing methods contain the affected interpolation:

1. test_abbreviated_sha_is_invalid
2. test_baseline_exact_match_passes_without_erasing_findings
3. test_baseline_new_entry_fails

All three must quote their interpolated scalar.

## Regression

Add a deterministic regression using:

    base_commit_sha: "95382938"

The test must assert:

- Exit code 1.
- `reason=sha_must_be_40_hex` is present.
- `invalid_value_type` is absent.

## Production boundary

The production checker must remain unchanged.

PyYAML can also coerce an unquoted all-numeric full-length hexadecimal
scalar in a production manifest. Manifest authors must preserve the
string representation through YAML quoting.

The checker must retain strict type validation rather than converting
arbitrary integers back into strings.

## Verification status

- Issue reproduction: supplied by issue author.
- Actual repository paths: measured by operator.
- Three affected fixture locations: measured by operator.
- Production checker modification: NOT AUTHORIZED.
- Regression test execution: NOT RUN.
- Red-phase output: NOT RECORDED.
- Green-phase output: NOT RECORDED.
- Full module test result: NOT RUN.
- CI: NOT RUN.
- Independent review: NOT RECORDED.
- Merge: NOT MERGED.
