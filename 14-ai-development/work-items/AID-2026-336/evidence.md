---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-336/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Records the supplied final candidate measurements, immutable negative-fixture observations, regression test results, and targeted gate results under the sentinel-only exclusion semantics. It does not contain independent review, acceptance, or approval evidence."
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
    canonical_scope: "Incremental implementation evidence and final measurements for AID-2026-336 on top of merged Option C, sentinel-only exclusion, and failure-set changes"
    canonical_scope_id: "ai-development/aid-2026-336-evidence"
    canonical_scope_keywords:
      - "implementation"
      - "evidence"
      - "local-measurements"
      - "blob-pin"
      - "failure-set"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Implementation Evidence — AID-2026-336

## 1. Work-item identity and implementation position

- Work item: `AID-2026-336`
- Title: Implement Manifest Blob Pin Reference Verification
- Class: `CODE/CI`
- Risk: `R2`
- Status: `IMPLEMENTED`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Baseline branch: `main`
- Original implementation base commit: `695040001604bc7555a4cb763b1fe370b021b740`
- Final measured candidate commit: `52ba0286e4bd36807399192101449c33c809b578`
- Implementation branch: `aid-2026-336`
- Original pull request: `#1530`
- Related issue: `#1350` (still open)

AID-2026-336 is an incremental implementation on top of changes already merged into `main`.

The final measurements in this document refer to the supplied candidate commit:

`52ba0286e4bd36807399192101449c33c809b578`

The implementation preserves three upstream capabilities:

1. PR `#1568` merged ledger V2 Option C. `reference_mode` participates in Pin identity, `allow_missing_reference_mode` supports compatibility with missing modes, and `verify_reference_modes` supplies the reference-mode verification framework.
2. PR `#1570` cleared the baseline by removing the two historical AID-2026-261 `PATH_MISSING` sentinel references.
3. PR `#1616` (AID-2026-033) introduced the failure-set mechanism: `Finding`, `add_finding`, `scan_failure_set`, `diff_failure_sets`, and the optional `findings` parameter of `verify()`.

The upstream sentinel-only exclusion rule is supplied by PR `#1645`.

An important semantic correction applies to the snapshot-family exclusion behavior:

**AID-2026-331 §4 snapshot-family exclusion is implemented by the upstream `#1645` sentinel rule. This increment does not introduce an additional unconditional exclusion for the snapshot family.**

Only entries recognized by:

`is_absent_prompt_snapshot_sentinel()`

are skipped without producing a pin.

All other prompt summaries remain subject to ordinary verification, including their applicable:

- `sha256`
- `bytes`
- `prompt-history-sha256`
- `prompt-history-bytes`

The presence of a prompt-related field or membership in a prompt snapshot family is not, by itself, grounds for exclusion.

The incremental implementation preserves:

- `Pin.excluded`.
- Entry-level policy findings.
- Historical/current/missing-mode diagnostic separation.
- Sentinel-only exclusion.
- Explicit `pins`, `excluded`, `invalid`, and `pins_checked` accounting.
- The accounting identity `pins == pins_checked + excluded + invalid`.
- Failure-set integration without removing existing checker verification behavior.

The `excluded` counter is retained for accounting compatibility and explicit classification. Under the final measured candidate, its value is zero.

This increment does not redefine the Option C reference semantics already merged by `#1568`. It does not restore the two deleted baseline sentinel entries, modify the baseline to reintroduce them, or remove the sentinel recognition supplied by `#1645`.

It preserves the failure-set implementation introduced by `#1616`, rather than replacing or bypassing that mechanism.

## 2. Changed files

The implementation and associated work-item records cover the following files:

| File | Change |
|---|---|
| `scripts/ci/check_manifest_blob_pins.py` | Implements `Pin.excluded`, entry-level policy findings, sentinel-only exclusion, distinct diagnostic names, declaration/evaluation population accounting, and integration of failure-set recording with Option C accounting in `verify()`. Preserves upstream Option C and sentinel behavior. |
| `scripts/ci/filter_manifest_blob_pin_diagnostics.py` | Filters manifest blob-pin diagnostics into `blob` and `unresolved` scopes, assigns the three reference-policy diagnostics to blob scope, and supports both old and new summary formats. |
| `scripts/ci/test_check_manifest_blob_pins.py` | Contains 60 tests covering checker behavior, sentinel recognition, prompt-summary verification, reference-mode diagnostics, population accounting, and failure-set regression behavior. |
| `scripts/ci/test_filter_manifest_blob_pin_diagnostics.py` | Contains 18 tests covering diagnostic filtering, scope assignment, and old/new summary compatibility. |
| `scripts/ci/assert_manifest_blob_pin_negative.py` | Synchronizes immutable negative-sample expectations with the actual summary, diagnostic-line semantics, and negative-fixture findings. |
| `scripts/ci/baselines/manifest-blob-pins.txt` | No baseline change is made by this increment. The baseline was already cleared by `#1570`. |
| `.github/workflows/repository-hygiene.yml` | Includes the three Option C diagnostic names in the repository-hygiene ratchet filtering integration and runs the diagnostic-filter regression tests in the self-check step. |
| `14-ai-development/work-items/AID-2026-336/manifest.yaml` | Records the work-item identity, implementation status, scope, final measurements, and associated metadata. |
| `14-ai-development/work-items/AID-2026-336/prompt-v1.md` | Preserves the implementation-session input snapshot. |
| `14-ai-development/work-items/AID-2026-336/evidence.md` | Records implementation identity, final measurements, test evidence, gate results, and verification boundaries. |
| `14-ai-development/work-items/AID-2026-336/session-evidence.md` | Records AI-session input, output, provenance, and review status. |
| `14-ai-development/work-items/AID-2026-336/pincount.md` | Defines declaration, sentinel exclusion, invalid-reference, and evaluated-pin counting semantics. |
| `14-ai-development/work-items/INDEX.md` | Maintains the AID-2026-336 inventory entry. |

The baseline file is listed to make the baseline boundary explicit: this increment does not update or repopulate it.

The two AID-2026-261 sentinel entries remain absent as established by `#1570`. The sentinel recognition and corresponding skip behavior are supplied by upstream `#1645`.

## 3. Governing reference-semantics and failure-set contracts


The governing reference-semantics contract is:

`14-ai-development/work-items/AID-2026-331/reference-semantics.md`

The implementation follows its relevant provisions:

1. §2 — `authored_indexes` retains its established historical reference semantics.
2. §3 — `related_evidence` uses an explicit reference mode.
3. §4 — Snapshot-family exclusion is implemented through the upstream absent-prompt-snapshot sentinel rule. Only entries recognized by `is_absent_prompt_snapshot_sentinel()` are skipped.
4. §5 — The checker distinguishes the contractually required diagnostic outcomes.

The three Option C diagnostic names are:

- `HISTORICAL_REFERENCE_NOT_FOUND`
- `REFERENCE_MODE_MISSING_OR_INVALID`
- `CURRENT_REFERENCE_MISMATCH`

The checker also preserves the existing `MISMATCH` and `PATH_MISSING` behavior for other declaration families and the `UNBOUND_BLOB_SHA256` diagnostic.

The distinction between the semantic contract and the implementation boundary is important:

- AID-2026-331 §4 defines the snapshot-family exclusion semantics.
- Upstream `#1645` implements the relevant exclusion through sentinel recognition.
- AID-2026-336 does not independently exclude all prompt snapshots or all prompt-summary entries.
- Non-sentinel prompt summaries are subject to ordinary digest and byte-count verification.

The applicable sentinel predicate is:

`is_absent_prompt_snapshot_sentinel()`

Only a matching absent-snapshot sentinel is skipped without producing a pin.

The `#1568` implementation's Option C behavior remains upstream behavior. AID-2026-336 integrates its policy findings and counting behavior without replacing the upstream Pin identity or reference-mode handling.

The failure-set implementation originates in:

`#1616` — `AID-2026-033`

Its relevant capabilities are:

- `Finding`
- `add_finding`
- `scan_failure_set`
- `diff_failure_sets`
- `verify(..., findings=None)`

The final checker preserves these capabilities and integrates failure-set recording with the Option C counting behavior in `verify()`.

No replacement reference-semantics or failure-set contract is introduced by this increment.

## 4. Baseline progression and final checker measurements

The evidence has three distinct stages. They must not be conflated.

### 4.1 Before the `#1570` baseline change

The historical main state before `#1570` contained two AID-2026-261 `PATH_MISSING` sentinel references.

The original checker reported:

```text
main=73b3ebbee1a77b05e361990e0fd9f0911e00f097 manifests=170 pins=304 ok=302 mismatch=0 path_missing=2 incomplete=0 unbound=0
ledger_records=2
rc=1
```

The two `PATH_MISSING` results corresponded to those two sentinel references.

This is historical evidence for the pre-`#1570` state, not a measurement against the final candidate.

### 4.2 After the `#1570` baseline change

PR `#1570` removed the two AID-2026-261 sentinel entries from the baseline.

The baseline was cleared, and the historical two-entry `PATH_MISSING` failure was eliminated.

The resulting checker state had:

- Two historical sentinel entries removed.
- Zero remaining `PATH_MISSING` results attributable to those entries.
- Checker exit code `0`.

The sentinel recognition behavior is subsequently supplied by upstream `#1645`.

The baseline change is upstream and is not repeated by AID-2026-336.

### 4.3 After the AID-2026-336 increment

Final measured candidate commit:

`52ba0286e4bd36807399192101449c33c809b578`

Measured output:

```text
main=52ba0286e4bd36807399192101449c33c809b578 manifests=223 pins=656 ok=656 mismatch=0 path_missing=0 incomplete=0 unbound=0 excluded=0 invalid=0 pins_checked=656
ledger_records=2
rc=0
```

| Metric | Measured value |
|---|---:|
| Manifests | 223 |
| Declared pins | 656 |
| Excluded pins | 0 |
| Invalid pins | 0 |
| Pins checked | 656 |
| OK | 656 |
| Mismatch | 0 |
| Path missing | 0 |
| Incomplete | 0 |
| Unbound | 0 |
| Ledger records | 2 |
| Checker exit code | 0 |

The accounting identity holds:

```text
656 == 656 + 0 + 0
```

All 656 declared pins were evaluated.

All 656 evaluations passed.

No pin was excluded under the measured candidate. The `excluded` field remains part of the accounting contract and is explicitly reported as zero.

The final result establishes that ordinary prompt-summary verification is active alongside the other reference checks. Prompt-summary entries that do not match the absent-snapshot sentinel are not silently removed from the verification population.

The three-stage progression is therefore:

| Stage | Sentinel-related `PATH_MISSING` results | Checker exit code |
|---|---:|---:|
| Before `#1570` | 2 | 1 |
| After `#1570` | 0 | 0 |
| AID-2026-336 candidate | 0 | 0 |

The final candidate additionally establishes the complete measured population:

```text
pins=656
ok=656
excluded=0
invalid=0
pins_checked=656
```

The successful Option C summary must not be interpreted as evidence that the failure-set implementation was removed or bypassed.

## 5. Immutable negative-fixture evidence

Fixture commit:

`9a2063ae1fa5d905b3817cd4eddba065a06daa73`

The fixture was checked without the `--allow-missing-reference-mode` option.

Measured output:

```text
main=9a2063ae1fa5d905b3817cd4eddba065a06daa73 manifests=108 pins=305 ok=153 mismatch=146 path_missing=0 incomplete=0 unbound=4 excluded=0 invalid=3 pins_checked=302
```

The accounting identity holds:

```text
305 == 302 + 0 + 3
```

The negative fixture produced the following observations:

| Result | Measured value |
|---|---:|
| Manifests | 108 |
| Declared pins | 305 |
| Excluded pins | 0 |
| Invalid pins | 3 |
| Pins checked | 302 |
| OK | 153 |
| Summary mismatch counter | 146 |
| Path missing | 0 |
| Incomplete | 0 |
| Unbound | 4 |
| `MISMATCH` diagnostic rows | 145 |
| `REFERENCE_MODE_MISSING_OR_INVALID` diagnostic rows | 1 |
| `UNBOUND_BLOB_SHA256` diagnostic rows | 4 |
| Checker exit code | 1 |

The distinction between the summary mismatch counter and diagnostic rows must be retained:

- The summary reports `mismatch=146`.
- The diagnostic output contains 145 rows beginning with `MISMATCH `.
- The missing or invalid reference mode is reported as one `REFERENCE_MODE_MISSING_OR_INVALID` entry-level policy finding.
- Four unbound blob SHA-256 results are reported as `UNBOUND_BLOB_SHA256` rows.

The negative assertion helper counts ordinary mismatch diagnostic rows using:

```python
line.startswith("MISMATCH ")
```

Therefore its expected mismatch-line count is:

```python
EXPECTED_MISMATCHES = 145
```

It must not use the summary mismatch counter as the expected number of ordinary diagnostic rows.

The summary `mismatch=146` and diagnostic-row count `145` are not contradictory. They represent different measurement surfaces. The additional mismatch count corresponds to the entry-level reference-mode policy finding.

The three invalid pins are associated with the historical `AID-2026-100` fixture, whose `related_evidence[0]` lacks a valid explicit `reference_mode`.

The checker returns exit code 1 because the immutable negative fixture contains policy and verification findings. This is the expected rejection behavior.

The four unbound declarations are counted exactly. They are not tolerated or silently discarded.

The negative assertion regression tests are included in the 15-test resolver and negative-assertion test run. Their passing result is recorded separately from the checker exit code.

The checker exit code and the negative assertion test outcome must not be conflated.

## 6. Test results

All five supplied test targets passed.

### 6.1 Checker tests

Target:

`scripts/ci/test_check_manifest_blob_pins.py`

Measured result:

```text
Ran 60 tests
OK
```

These tests cover the checker behavior, including the sentinel-only exclusion rule, ordinary prompt-summary verification, reference-mode policy findings, diagnostic behavior, population accounting, and failure-set regression behavior.

### 6.2 Diagnostic-filter tests

Target:

`scripts/ci/test_filter_manifest_blob_pin_diagnostics.py`

Measured result:

```text
Ran 18 tests
OK
```

These tests cover diagnostic scope filtering, assignment of reference-policy diagnostics to blob scope, and compatibility with old and new summary formats.

### 6.3 Manifest pin ledger regression tests

Target:

`tests/test_manifest_pin_ledger.py`

Measured result:

```text
Ran 10 tests
OK
```

### 6.4 Resolver and negative-assertion regression tests

Target:

```text
python -m unittest scripts.ci.test_resolve_manifest_blob_pin_base scripts.ci.test_assert_manifest_blob_pin_negative
```

Measured result:

```text
Ran 15 tests
OK
```

### 6.5 Consolidated test results

| Test target | Tests | Result |
|---|---:|---|
| `scripts/ci/test_check_manifest_blob_pins.py` | 60 | PASS |
| `scripts/ci/test_filter_manifest_blob_pin_diagnostics.py` | 18 | PASS |
| `tests/test_manifest_pin_ledger.py` | 10 | PASS |
| Resolver and negative-assertion unittest targets | 15 | PASS |
| Total across the four reported targets | 103 | PASS |

The total of 103 is the sum of the four reported test-target counts, not a claim that every repository test was executed.

These results establish the outcomes of the specified test targets. They do not establish that the entire repository test suite or every CI workflow passed.

## 7. Verification gates

The following final gate results were supplied for the candidate state.

| Verification gate | Result | Measured detail |
|---|---|---|
| `check_manifest_blob_pins.py --commit HEAD` | PASS | 223 manifests, 656 pins, 0 excluded, 0 invalid, 656 checked, 656 OK; rc 0 |
| `test_check_manifest_blob_pins.py` | PASS | 60 tests, OK |
| `test_filter_manifest_blob_pin_diagnostics.py` | PASS | 18 tests, OK |
| `tests/test_manifest_pin_ledger.py` | PASS | 10 tests, OK |
| Resolver and negative-assertion unittest targets | PASS | 15 tests, OK |
| Immutable negative-sample checker | EXPECTED REJECTION | rc 1; 145 ordinary MISMATCH rows, one reference-mode policy finding, four unbound findings |
| `filter_manifest_blob_pin_diagnostics.py --scope blob` | PASS | rc 0 |
| `filter_manifest_blob_pin_diagnostics.py --scope unresolved` | PASS | rc 0 |
| `gate_ratchet.py` for `manifest-blob-pins` | PASS | current=0, regressions=0, remaining_fixed=0 |
| `gate_ratchet.py` for `manifest-blob-pins-unresolved` | PASS | current=0, regressions=0, remaining_fixed=0 |
| `check_traceability.py --index-only` | PASS | Zero errors |
| `check_document_management.py --require-changed origin/main` | PASS | Incremental document-management gate passed |
| `check_manifest_parse.py` | PASS | Zero failed |
| `check_line_endings.py` | PASS | Zero violations |
| `check_work_item_manifest_schema.py` | PASS | rc 0 |
| Hygiene gate | PASS | rc 0 |

The negative fixture's checker rc 1 is an expected rejection, not a failed verification of the negative fixture. Its expected observations are exercised by the passing negative-assertion regression tests.

The supplied diagnostic-filter scope results are both rc 0. The corresponding ratchets report `current=0 regressions=0 remaining_fixed=0` for both `manifest-blob-pins` and `manifest-blob-pins-unresolved`.

The manifest parse result is zero failed manifests.

All listed targeted gates passed. No result is inferred for an unlisted command or unexecuted repository-wide workflow.

## 8. Governance adjudication and upstream decisions


The relevant adjudication is:

`BLOB-PIN-LANE-COLLISION-002`

Date:

`2026-11-28`

This adjudication supersedes `BLOB-PIN-LANE-COLLISION-001`, specifically its first and third provisions, within the following limited scope:

- AID-2026-101
- AID-2026-102
- The two AID-2026-261 sentinel references

This is a scoped supersession, not a wholesale replacement of the earlier adjudication.

The following established decisions are preserved:

- `PROMPT-SNAPSHOT-REFERENCE-SEMANTICS-001`
- Option C
- Session Evidence check 11

The upstream implementation boundaries are also preserved:

- `#1568` supplies the merged ledger V2 Option C Pin identity and reference-mode behavior.
- `#1570` supplies the cleared baseline, removing the two historical sentinel entries.
- `#1616` supplies the failure-set mechanism.
- `#1645` supplies the absent-prompt-snapshot sentinel recognition and corresponding skip behavior.
- AID-2026-336 adds policy-finding, diagnostic, and counting behavior while retaining ordinary prompt-summary verification and failure-set integration.

The accepted main-ledger transition is:

```text
4470 -> 4412
```

It is anchored by:

```text
repin_commit = 2ab66153d
```

The accepted transition is not rolled back and receives neither a compensation row nor a revocation record.

The implementation does not use the adjudication to authorize general exclusion of unrelated historical references outside its stated scope.

It does not reverse the upstream PRs or redefine their established behavior.

In particular, the snapshot-family rule must not be interpreted as unconditional exclusion of all prompt snapshots. Only the absent-snapshot sentinel recognized by `is_absent_prompt_snapshot_sentinel()` is skipped without producing a pin. Other prompt summaries undergo ordinary SHA-256 and byte-count verification.

## 9. Verification and lifecycle boundaries

The following status distinctions apply:

| Area | Status |
|---|---|
| Implementation | `IMPLEMENTED` |
| Final candidate checker | Passed |
| Specified checker unit tests | Passed, 60 tests |
| Manifest pin ledger tests | Passed, 10 tests |
| Resolver and negative-assertion tests | Passed, 15 tests |
| Immutable negative fixture | Expected checker rejection verified |
| Failure-set ratchet | Passed |
| Traceability gate | Passed |
| Document-management gate | Passed |
| Manifest parse gate | Passed |
| Line-ending gate | Passed |
| Work-item manifest schema gate | Passed |
| Hygiene gate | Passed |
| Independent review | Not recorded |
| Acceptance | Not recorded |
| Merge of the AID-2026-336 implementation | Not established by this evidence |
| Repository-wide CI success | Not established |
| Related issue `#1350` | Open |

The measured checker and test results establish the supplied behavior at the identified candidate and fixture commits.

They do not establish independent review, acceptance, merge, or completion of every repository CI workflow.

The work item therefore records an implemented incremental change with passing specified verification targets without claiming independent review, acceptance, merge, closure of `#1350`, or full repository CI success.

## 10. Evidence limitations and provenance

This document records supplied implementation facts, measurements, test results, and gate outcomes.

It does not claim that the authoring session independently inspected the repository, reproduced the measurements, executed the commands, or verified the resulting GitHub state.

The implementing AI session provenance remains:

`NOT_VERIFIED`

The prompt snapshot identity remains:

- File: `prompt-v1.md`
- Bytes: `20112`
- SHA-256: `a8ab8e80fe15cf2cbbc7e3c94ac11cccd7791bc01096333b062873e4d5c5242c`

The byte count and digest identify the supplied snapshot. They are not an independent attestation of its creation or execution history.

The candidate measurements identify the supplied candidate commit:

`52ba0286e4bd36807399192101449c33c809b578`

The historical pre-`#1570` output is retained solely as a historical comparison and must not be treated as a measurement against the final candidate.

The negative-fixture measurements identify:

`9a2063ae1fa5d905b3817cd4eddba065a06daa73`

The evidence is limited to the stated commands, outputs, commits, and test targets. No unreported execution, approval, review, merge, or CI result is implied.
