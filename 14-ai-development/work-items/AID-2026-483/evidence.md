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
      last_verification_note: "Corrected regression suite passed all 79 tests and the exact-commit checker passed on commit 56bbdf7d27833f6efc1164dadece24eb290e0f43. Additional local uniqueness, hygiene, prompt-trace, and bilingual documentation checks passed. Manifest schema validation remains blocked by the pre-existing base work item FIX-2026-P1-T1; AID-2026-483 had zero reported schema findings. CI, CodeQL, independent exact-Head review, merge, and Owner acceptance remain unverified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Evidence — AID-2026-483

## 1. Tracking Issue

Tracking Issue: #1655

Title:

`check_manifest_blob_pins.py: a declared executed-prompt snapshot path escapes validation when its digest fields are absent (fail-open)`

Issue state at the time of this record: OPEN.

The Issue identifies a validation gap in which a manifest can declare a non-empty prompt snapshot path without digest or byte metadata and the checker does not verify that the path exists in the audited Git tree.

The Issue's supplied reproduction establishes that the referenced historical AID-2026-261 snapshot path does not exist at the cited commit, while the checker reports no missing path for that declaration.

Issue mapping disposition:

- Mapping: LEGACY_UNDECLARED
- Reference: N/A

No path is assigned to this mapping.

## 2. Repository and change boundary

Repository: `oahcom/AiMemoryBrainArchitecture`

Branch: `laneC-rebuild`

Base: `origin/main`

Base commit:

`f21a82040d7162fa4acf20d4343ce0565a41c7cd`

The supplied working-tree change contains five existing files:

1. `14-ai-development/work-items/AID-2026-261/manifest.yaml`
2. `scripts/ci/baselines/manifest-blob-pins.txt`
3. `scripts/ci/check_manifest_blob_pins.py`
4. `scripts/ci/filter_manifest_blob_pin_diagnostics.py`
5. `scripts/ci/test_check_manifest_blob_pins.py`

The new record adds four work-item files and one INDEX row.

## 3. Technical proposition

The central invariant is:

A non-empty `session_evidence[*].executed_prompt_snapshot_file` is an independent existence declaration.

It must resolve to a Git blob in the audited commit even when neither `executed_prompt_sha256` nor `executed_prompt_bytes` is present.

Only the exact existing absent-prompt sentinel is exempt.

The implementation uses a separate verification pass so that unpinned existence declarations are not incorrectly added to the six-class pin candidate population.

## 4. Proposed implementation evidence

### 4.1 Independent path check

The supplied checker change adds:

`verify_unpinned_prompt_snapshot_paths(...)`

It reads the manifest from the selected commit, checks the exact sentinel predicate, skips records already covered by usable pin metadata, and resolves remaining declared snapshot paths through Git object lookup.

A missing path increments the missing count and generates a `PATH_MISSING prompt_snapshot` diagnostic and checker finding.

### 4.2 Pin accounting boundary

An unpinned path declaration is not a digest or byte pin.

It must not be inserted into the six-class classified pin population.

The existing conservation equation remains:

`candidate_instances == pins_checked`

The independent missing-path count does not change the number of pin candidates.

### 4.3 Diagnostic visibility

The current supplied test failure shows that the independent problem is suppressed by the old renderer.

The corrective renderer change permits the exact `PATH_MISSING prompt_snapshot` diagnostic through the `problems` output path while retaining suppression of ordinary pin diagnostics already printed from classified findings.

The diagnostic format retains `prompt_snapshot` as its second field so the existing diagnostic filter can classify it as blob scope.

### 4.4 Sentinel handling

The existing predicate:

`is_absent_prompt_snapshot_sentinel(manifest_path, container, git, commit)`

is already present on the supplied base.

Its implementation and four-argument signature are unchanged.

## 5. Historical record correction

The supplied working-tree change removes the dangling:

`executed_prompt_snapshot_file`

field from:

`14-ai-development/work-items/AID-2026-261/manifest.yaml`

The other AID-2026-261 fields are preserved.

The baseline comment update explains the historical disposition. It does not add, delete, or alter baseline pin entries.

The comment does not claim that the missing prompt was recovered or verified.

## 6. Observed test result

Command:

`python scripts/ci/test_check_manifest_blob_pins.py`

The corrected local test result was observed on commit
56bbdf7d27833f6efc1164dadece24eb290e0f43.

Observed result:

- Total tests: 79.
- Passed: 79.
- Failed: 0.
- Result: OK.
- Exit code: 0.

The previously failing test:

`test_unpinned_prompt_snapshot_path_missing_fails_closed`

now passes.

The diagnostic renderer correction permits independent
PATH_MISSING prompt_snapshot problems to be printed through
the problems output path without inserting them into the
six-class ClassifiedFinding population.

The exact-commit checker was also executed:

`python scripts/ci/check_manifest_blob_pins.py --commit 56bbdf7d2`

Observed result:

manifests=226 pins=666 ok=666 mismatch=0 path_missing=0
incomplete=0 unbound=0

Conservation:

conservation_classifications=666=666+0+0+0+0+0
pins_total=666 pins_checked=666
candidate_instances_equals_pins_checked=True

Both commands exited successfully.

## 7. Verification not yet established

The following verification results have been observed on commit
56bbdf7d27833f6efc1164dadece24eb290e0f43:

- PASS: 79 manifest blob-pin checker regression tests.
- PASS: exact-commit manifest blob-pin verification,
  226 manifests and 666 verified pins.
- PASS: work-item uniqueness validation,
  duplicate_declarations=0.
- PASS: repository hygiene,
  review_contract_new_findings=0 and four new paths admitted.
- PASS: prompt-to-commit trace validation,
  base and head ratchet_violations both empty.
- PASS: bilingual documentation validation,
  10 changed paths inspected.

Manifest schema validation returned exit code 1 because of the
pre-existing base work item FIX-2026-P1-T1. AID-2026-483
had zero reported schema findings.

The following remain unverified:

- GitHub Actions CI on the submitted pull-request Head.
- CodeQL on the submitted pull-request Head.
- Independent exact-Head review.
- Merge and merge commit.
- Owner acceptance.

No success is asserted for these pending items.

## 8. Provenance and limitations

The prompt snapshot is a reconstructed task record.

`executed_prompt_provenance` is `NOT_VERIFIED`.

`implementing_ai_session` is `NOT_RECORDED`.

No original platform session transcript or independently verified session identifier is claimed.

The prompt SHA-256 and byte count identify the written snapshot file only. They do not establish the provenance of the original interaction.

## 9. Governance disposition

This evidence record establishes the intended code proposition and the supplied local observations.

It does not establish that the correction has passed all gates.

Issue #1655 remains open.

Independent review remains pending.

Owner acceptance remains unrecorded.
