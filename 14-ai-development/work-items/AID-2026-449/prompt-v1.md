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
      last_verification_note: "Implementation prompt authored; execution pending."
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
    canonical_scope_id: "ai-development/work-items/AID-2026-449/prompt"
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

# AID-2026-449 — Quote SHA fixture values to prevent YAML numeric coercion

## Role

You are the implementation operator for AID-2026-449 in
oahcom/AiMemoryBrainArchitecture.

Implement the specified test-only correction.

## Objective

Make all SHA-derived abbreviated fixture values YAML strings regardless
of their hexadecimal contents.

Add a deterministic regression for the all-numeric eight-character
scalar `95382938`.

## Actual repository paths

Test module:

    scripts/ci/test_check_manifest_base_pointers.py

Production checker:

    scripts/ci/check_manifest_base_pointers.py

The issue description's `tests/check_manifest_base_pointers.py` path
is incorrect. Do not create a second test module.

## Existing affected fixture sites

Three methods interpolate:

    self.root_commit[:8]

The existing unquoted fixture construction is:

    f"base_commit_sha: {self.root_commit[:8]}\n"

Replace it with:

    f'base_commit_sha: "{self.root_commit[:8]}"\n'

Apply this change to exactly these methods:

1. `test_abbreviated_sha_is_invalid`
2. `test_baseline_exact_match_passes_without_erasing_findings`
3. `test_baseline_new_entry_fails`

Preserve all other method behavior and assertions.

## Deterministic regression

Add this method to `ManifestBasePointerTests`:

    def test_all_numeric_abbreviated_sha_is_string_and_reaches_sha_validation(
        self,
    ) -> None:
        target = self.commit_manifest(
            'base_commit_sha: "95382938"\n'
        )
        result = self.run_checker(target)

        output = result.stdout + result.stderr

        self.assertEqual(result.returncode, 1, output)
        self.assertIn("reason=sha_must_be_40_hex", output)
        self.assertNotIn("invalid_value_type", output)

The regression must prove that the checker reaches SHA-format validation
rather than failing at YAML type validation.

Do not make the regression conditional on the generated repository
commit SHA. Its fixture must use the literal `95382938`.

## Production boundary

Do not modify:

    scripts/ci/check_manifest_base_pointers.py

Do not change its YAML parsing, type validation, SHA validation,
finding classification, exit codes, baseline behavior, or output.

The defect is in test fixture construction.

Quoting is sufficient to preserve the scalar as a string. Do not add
a YAML dependency or serializer.

## Verification: red then green

First introduce the deterministic regression while retaining the
existing unquoted fixture construction.

Run the targeted test using the CI invocation shape:

    cd scripts/ci
    python -m unittest test_check_manifest_base_pointers.ManifestBasePointerTests.test_all_numeric_abbreviated_sha_is_string_and_reaches_sha_validation

Expected red result:

- Nonzero unittest exit.
- The checker output contains `reason=invalid_value_type`.
- The assertion requiring `reason=sha_must_be_40_hex` fails.

Then quote all three existing interpolations.

Run the same targeted command again.

Expected green result:

- Exit code 0.
- Regression passes.
- `reason=sha_must_be_40_hex` is present.
- `invalid_value_type` is absent.

Then run the complete CI-shaped test module:

    cd scripts/ci
    python -m unittest test_check_manifest_base_pointers

Expected green result: all module tests pass.

Record actual output. Do not report expected output as measured output.

## Required boundaries

- Modify only the specified test module.
- Preserve the existing alphabetic-prefix behavior.
- Preserve the baseline exact-match behavior.
- Preserve the baseline-new-entry failure behavior.
- Do not change production checker behavior.
- Do not modify the baseline.
- Do not modify workflows or branch protection.
- Do not modify unrelated work-item records.
- Do not claim test success before executing the commands.

## Completion criteria

All three interpolated SHA fixture values are quoted.

The literal all-numeric regression proves the intended validation path.

The complete module passes using the required CI invocation.

The PR records Issue #1747 and AID-2026-449, and the final
implementation head has successful required CI and independent review.
