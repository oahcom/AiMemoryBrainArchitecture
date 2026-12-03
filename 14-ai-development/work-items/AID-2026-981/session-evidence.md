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

## Work Item

- ID: AID-2026-981
- Class: CODE/ARCH
- Risk: R2
- Status: DISPATCHED
- ID status: CLAIMED
- Repository: oahcom/AiMemoryBrainArchitecture

## Branch and commits

- Branch: `feat/runtime-sealed-evidence`
- Base branch: `main`
- Base commit: `d73bd1df7e382da59aa9cf84bb28af41ca4dae6f`
- Implementation commit: `bf276f7b06c603a59d24975764c86cb9d51bb3a6`

This work-item file was added by a subsequent commit on the same branch. The implementation commit contains only crate changes.

The implementation commit message uses the old work-item ID `AID-2026-955`. The observed CI configuration contains no gate comparing commit messages against the work-item ID in the manifest. Accordingly, the commit message is not rewritten. The authoritative work-item ID is `AID-2026-981`, as recorded in the manifest and this session-evidence file.

## Implementing session

- Implementing AI session: `NOT_RECORDED`
- Frozen task snapshot: `14-ai-development/work-items/AID-2026-981/prompt-v1.md`
- Frozen task snapshot size: `34048` bytes

The coordination party was another supervisory session. It did not provide a session identifier. No session identity is inferred or fabricated.

## Actual AI input

The actual AI input record is the round2 prompt snapshot from ChatGPT conversation `6b10098d-4428-83ec-a050-1ae3d5774cd9`.

The round2 decisions were:

1. Define `GapState` in `lib.rs`, with three states, and do not implement `Default` or `From<bool>`.
2. Make all seven `DerivedIndexWatermark` fields private and provide seven getters.
3. Permit production construction only through `convert_index_watermark_single_audited`.
4. Add `MissingVerifiedCommitCursor` so that missing commit proof is not incorrectly classified as a watermark being ahead.
5. Do not implement generation or schema comparisons for fields that do not exist.

Scope restrictions:

- Do not add modules.
- Do not modify Cargo configuration.
- Do not modify `memory-domain`.
- Do not modify the storage crate.

## AI-visible output

The implementation changed two source files, two integration-test files, and one test module, totaling 341 insertions and 57 deletions, or 398 changed lines.

Per-file changes:

- `crates/memory-runtime/src/lib.rs`
  - Introduced the three-state `GapState`.
  - Replaced `IndexWatermark.has_gap` with `IndexWatermark.gap_state`.
  - Added `RuntimeSuppressionError::IndexGapUnknown`.
  - Updated `candidate_generation` to handle all three gap states with fail-closed behavior.

- `crates/memory-runtime/src/verified_read.rs`
  - Made all seven `DerivedIndexWatermark` fields private and added seven getters.
  - Added `WatermarkConvertError` with seven variants.
  - Added the unique production conversion function `convert_index_watermark_single_audited`.
  - Added the batch entry point `convert_persisted_watermarks`.
  - Added `VerifiedReadError::IndexGapUnknown`.
  - Added a compile-fail doctest.

- `crates/memory-runtime/src/evidence_verify.rs`
  - Changed test fixture construction to conform to the sealed watermark construction model.

- `crates/memory-runtime/tests/retrieval_suppression.rs`
  - Changed test fixture construction to use the updated gap-state representation.

- `crates/memory-runtime/tests/verified_read_context.rs`
  - Changed test fixture construction to conform to the audited conversion path.

## Deviations

Three implementation deviations from the original plan are recorded:

1. The planned `#[cfg(test)] test_derived_watermark` helper constructor was removed. Tests now exercise the production construction path instead of relying on a separate test-only constructor.

2. Because the sole conversion function `convert_index_watermark_single_audited` is `pub(crate)`, the public function `convert_persisted_watermarks` was added to provide the batch entry point and avoid a `dead_code` warning.

3. The construction-point count assertion was changed to use `include_str!` to count occurrences of `Ok(DerivedIndexWatermark {` and assert that the count equals exactly one. It also asserts that neither `Default` nor `From` implementations exist.

No `#[allow]` attributes were added. No tests were deleted. No assertions were downgraded.

## Not done in this PR

- C4.5 `GenerationMismatch` and `UnknownSchemaVersion` were not implemented because `crate::IndexWatermark` currently has no `generation` or `schema_version` fields. These checks remain assigned to LC-06.
- No three additional Evidence types were introduced.
- `memory-domain` was not modified.
- Write paths and transaction behavior were not modified.

## Local validation

Validation was performed locally on Windows using WinLibs mingw64 with `CC=gcc`.

All four commands completed successfully on the implementation head:

| Command | Result |
|---|---|
| `cargo test -p memory-runtime` | Exit 0; all 11 doctests passed |
| `cargo test --workspace --no-fail-fast` | Exit 0 |
| `cargo clippy --workspace --all-targets -- -D warnings` | Exit 0 |
| `cargo fmt --all -- --check` | Exit 0 |

These are local execution results only. They do not constitute independent verification or acceptance.

Final-head rerun results are recorded in the PR body.

## Tracking issue

- tracking_issue: `"#2180"`

The status of Issue #2180 itself has not been re-verified specifically for this work item.

## Review and acceptance

- Independent reviewer: `NOT_ASSIGNED`
- Review status: `PENDING`
- Reviewed base SHA: `NOT_AVAILABLE`
- Reviewed head SHA: `NOT_AVAILABLE`
- Acceptance authority: `USER-PRINCIPAL-DELEGATED`
- Acceptance status: `PENDING`
- PR status: `NOT_OPENED_YET`
