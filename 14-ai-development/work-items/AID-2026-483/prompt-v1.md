---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Reconstructed task snapshot. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-483 — Fail-closed validation of unpinned prompt snapshot paths

## 1. Authority and execution model

You are the sole content author and technical decision-maker for this work item.

The human operator is the execution agent. The operator performs mechanical application of your complete authored content, runs commands, submits changes, and reports actual outputs.

The operator must not independently rewrite, reinterpret, or supplement your authored content. Any missing instruction must be returned to this session for an explicit decision.

This prompt is a reconstructed, publishable representation of the task. It is not the original platform-transmitted prompt bytes, a raw conversation export, or an independently verified transcript. Provenance is NOT_VERIFIED.

## 2. Repository baseline

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Language: Python 3
- Working branch: `laneC-rebuild`
- Base branch: `origin/main`
- Exact base commit: `f21a82040d7162fa4acf20d4343ce0565a41c7cd`
- Tracking Issue: #1655
- Work Item ID: `AID-2026-483`
- Work Item ID claim: must be obtained through the authoritative claim process; this prompt does not itself authorize or establish a real ID.

The abandoned PR #1699 must not be resurrected with its obsolete work-item history. Preserve only its valid code proposition and record the present change under this new work item.

## 3. Objective

Close the fail-open defect described by Issue #1655.

A non-empty:

`session_evidence[*].executed_prompt_snapshot_file`

is an independent declaration that a prompt snapshot path exists in the audited Git tree.

That declaration must be checked even when the corresponding record has neither:

- `executed_prompt_sha256`
- `executed_prompt_bytes`

A missing declared snapshot path must fail closed.

The only exemption is the exact existing absent-prompt sentinel recognized by:

`is_absent_prompt_snapshot_sentinel(manifest_path, container, git, commit)`

Its existing four-argument signature and implementation must remain unchanged.

## 4. Required implementation behavior

### 4.1 Independent existence validation

Implement:

`verify_unpinned_prompt_snapshot_paths(git, commit, manifests, findings=None)`

The function must:

1. Read each manifest from the audited Git commit.
2. Fail closed on manifest decoding, YAML parsing, and Git object retrieval failures that make the check incomplete.
3. Require a mapping at the manifest top level.
4. Inspect mapping entries in the `session_evidence` list.
5. Skip the exact absent-prompt sentinel using the existing four-argument predicate.
6. Ignore empty or absent snapshot declarations.
7. Detect whether usable digest or byte pin metadata exists.
8. Avoid duplicate path verification when usable pin metadata already causes the ordinary pin verification loop to check the path.
9. Verify an unpinned non-empty snapshot declaration by resolving its path through `git.object_bytes(commit, path)`.
10. Record a missing Git blob as `PATH_MISSING`.
11. Include the manifest path, field name, and declared path in the diagnostic.
12. Return missing count, incomplete count, and problems.

The intended diagnostic form is:

`PATH_MISSING prompt_snapshot path=<path> field=session_evidence[<index>].executed_prompt_snapshot_file`

A Git object lookup that is incomplete must be reported as INCOMPLETE, not silently accepted as present.

### 4.2 Preserve pin accounting

The new existence check must not turn an unpinned snapshot declaration into a digest or byte pin.

Keep the six-class classification population unchanged for this independent existence check.

In particular:

- Do not inject an unpinned snapshot existence finding into `classified`.
- Do not increment `pins_checked` for an unpinned existence-only declaration.
- Do not alter `Tally.candidate_instances`.
- Preserve the existing equation:

`candidate_instances == pins_checked`

The new check may increment the ordinary `missing` counter and must expose its diagnostic independently.

### 4.3 Diagnostic visibility

The checker currently prints non-VERIFIED classified findings and filters duplicate diagnostic categories from the separate `problems` list.

The independent prompt snapshot diagnostic is not a `ClassifiedFinding`. Consequently, the existing blanket suppression of `PATH_MISSING` problems hides the new diagnostic.

Correct the renderer so that:

- Ordinary pin `PATH_MISSING` output continues to come from `classified`.
- Independent `PATH_MISSING prompt_snapshot` output is printed from `problems`.
- Ordinary pin diagnostics are not printed twice.
- `MISMATCH` and `UNBOUND_BLOB_SHA256` duplicate suppression remains intact.

Do not modify the six-class tally or create a synthetic pin merely to obtain output.

### 4.4 Diagnostic filtering

The existing diagnostic filter must recognize:

`PATH_MISSING prompt_snapshot ...`

as blob scope.

Keep the exact second field `prompt_snapshot` in the diagnostic format because the filter uses the second whitespace-separated field to identify this kind.

### 4.5 Existing sentinel behavior

Do not broaden, weaken, or rewrite the absent-prompt sentinel predicate.

The sentinel is the sole exception to independent snapshot existence validation.

Do not introduce path-prefix, work-item-ID, all-zero-digest-only, or generic missing-file exemptions.

## 5. Historical AID-2026-261 correction

Remove only the dangling:

`session_evidence[0].executed_prompt_snapshot_file`

declaration from:

`14-ai-development/work-items/AID-2026-261/manifest.yaml`

The referenced snapshot blob does not exist in the audited tree.

Preserve all other AID-2026-261 fields, including its existing evidence and status declarations.

Clarify the historical disposition in:

`scripts/ci/baselines/manifest-blob-pins.txt`

The baseline edit is comment-only.

Do not add, remove, regenerate, or change any baseline pin entry. Do not claim the historical prompt was recovered or verified.

## 6. Required regression coverage

Preserve and add coverage for:

1. A declared unpinned snapshot path that does not exist fails closed.
2. A declared unpinned snapshot path that exists passes.
3. The missing snapshot diagnostic is classified as blob scope.
4. The exact absent-prompt sentinel remains exempt.
5. Ordinary pinned prompt snapshot verification remains unchanged.
6. Existing six-class accounting and conservation remain unchanged.
7. Ordinary pin diagnostic output does not become duplicated.
8. The independent unpinned snapshot diagnostic is present in stdout.
9. Incomplete Git object access is not treated as successful existence verification.

The supplied test suite currently reports:

- 79 tests total.
- 78 passing.
- 1 failing.

The failure is:

`test_unpinned_prompt_snapshot_path_missing_fails_closed`

Its observed failure is that `path_missing=1` is counted but the expected `PATH_MISSING prompt_snapshot ...` diagnostic is absent from stdout.

The renderer correction must resolve that output defect without changing the pin conservation population.

Do not represent the current 78/79 result as passing.

## 7. Scope and prohibited changes

The supplied working-tree change covers these existing files:

- `14-ai-development/work-items/AID-2026-261/manifest.yaml`
- `scripts/ci/baselines/manifest-blob-pins.txt`
- `scripts/ci/check_manifest_blob_pins.py`
- `scripts/ci/filter_manifest_blob_pin_diagnostics.py`
- `scripts/ci/test_check_manifest_blob_pins.py`

The new work-item record consists of:

- `manifest.yaml`
- `prompt-v1.md`
- `evidence.md`
- `session-evidence.md`

The registry receives one corresponding INDEX row.

Do not modify:

- `.github/workflows/`
- Branch protection or rulesets.
- Required contexts.
- Merge queue settings.
- Baseline pin entries.
- Sentinel recognition semantics.
- Unrelated manifest fields.
- Unrelated work-item records.
- Historical claim records.

## 8. Issue mapping

Tracking Issue #1655 remains OPEN unless an independent authorized disposition changes it.

The Issue mapping is:

`LEGACY_UNDECLARED`

with reference:

`N/A`

Do not invent a path for this mapping.

Do not assert that the Issue has been closed or that its acceptance criteria have been accepted.

## 9. Prompt snapshot and trace requirements

The final `prompt-v1.md` file must be committed in the same commit as the manifest that references it.

The operator must calculate:

- Git blob SHA using `git hash-object`.
- SHA-256 over the exact prompt file bytes.
- Exact prompt byte count.

The following values must be synchronized:

- `manifest.yaml` `prompt_file_blob_sha`
- `manifest.yaml` `prompt_sha256`
- `manifest.yaml` `prompt_bytes`
- `session_evidence[0].executed_prompt_sha256`
- `session_evidence[0].executed_prompt_bytes`
- `INDEX.md` prompt SHA and byte count

The SHA-256 and byte count in `session_evidence` describe the prompt snapshot file, not proof of original platform-transmitted prompt provenance.

The manifest must retain:

`executed_prompt_provenance: NOT_VERIFIED`

The session identifier must not be invented.

## 10. Verification and reporting

The operator must execute and report actual results for:

1. `python scripts/ci/test_check_manifest_blob_pins.py`
2. `python scripts/ci/check_manifest_blob_pins.py --commit <exact-tested-commit>`
3. The applicable upstream manifest blob-pin diagnostic ratchet.
4. Manifest schema validation.
5. Documentation-link validation.
6. Repository hygiene validation.
7. Line-ending validation.
8. Prompt-to-commit trace validation.
9. Work-item uniqueness and claim validation.

Every command must be reported with its actual exit status and relevant output.

Do not claim:

- CI success without a successful run on the exact tested Head.
- CodeQL success without its actual result.
- Independent review without a recorded exact-Head review.
- Owner acceptance without an authorized acceptance record.
- Issue closure without an observed Issue disposition.

## 11. Review and acceptance

Independent exact-Head review is required.

The reviewer must assess the implementation against the exact reviewed base and Head, including:

- Fail-closed path existence.
- Exact sentinel exemption.
- No duplicate pin verification.
- Independent diagnostic visibility.
- Six-class accounting conservation.
- No baseline entry changes.
- AID-2026-261 historical correction boundary.

No review result is presumed.

Owner acceptance is a separate authority and is not conferred by implementation, local tests, CI, merge, or this prompt.

## 12. Completion conditions

This work item may be represented as verified only after the required checks have actually been executed and their outputs recorded.

The current state is implementation in progress. The single known local test failure must be resolved and retested.

The work item's status, review state, and acceptance state must reflect the evidence actually obtained, not intended future outcomes.
