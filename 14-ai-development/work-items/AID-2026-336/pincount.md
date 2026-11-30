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
      last_verification_note: "Documents the supplied final candidate and immutable negative-fixture measurements and the counting semantics under sentinel-only exclusion. It does not contain independent review, acceptance, or approval evidence."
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
    canonical_scope: "Counting-field semantics and interpretation for the AID-2026-336 manifest blob-pin checker"
    canonical_scope_id: "ai-development/aid-2026-336-pincount"
    canonical_scope_keywords:
      - "manifest"
      - "blob-pin"
      - "counting"
      - "pins-checked"
      - "excluded"
      - "invalid"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Manifest Blob-Pin Count Semantics — AID-2026-336

## 1. Purpose and implementation boundary

This document explains the counting fields emitted by the incremental AID-2026-336 manifest blob-pin checker.

The implementation preserves three already-merged upstream capabilities:

1. `#1568` provides ledger V2 Option C reference behavior, including `reference_mode` in Pin identity, `allow_missing_reference_mode`, and `verify_reference_modes`.
2. `#1570` clears the baseline by removing the two AID-2026-261 `PATH_MISSING` sentinel entries.
3. `#1616` (AID-2026-033) introduces the failure-set mechanism: `Finding`, `add_finding`, `scan_failure_set`, `diff_failure_sets`, and `verify(..., findings=None)`.

Upstream `#1645` supplies the absent-prompt-snapshot sentinel recognition and skip behavior.

The governing semantic correction is:

**AID-2026-331 §4 snapshot-family exclusion is implemented by the upstream `#1645` sentinel rule. AID-2026-336 does not introduce an additional unconditional exclusion for the snapshot family.**

Only an entry recognized by:

`is_absent_prompt_snapshot_sentinel()`

is skipped without producing a pin.

Other prompt summaries remain subject to ordinary reference verification, including the applicable SHA-256 and byte-count checks for:

- `sha256`
- `bytes`
- `prompt-history-sha256`
- `prompt-history-bytes`

The incremental contribution preserves:

- `Pin.excluded`.
- Entry-level policy findings.
- Sentinel-only exclusion.
- The three required Option C diagnostic names.
- `pins`, `excluded`, `invalid`, and `pins_checked` accounting.
- Integration of failure-set recording and Option C accounting in `verify()`.

The primary purpose of the counting contract is to prevent misleading interpretations such as:

```text
pins=611 excluded=0 invalid=0 pins_checked=611 ok=611
```

In particular, `ok` describes successful evaluations, not an independent count of all declared pins regardless of classification.

Under the final measurement, all 611 declared pins were checked and all 611 passed.

The `excluded` counter remains part of the accounting contract. Its measured value is zero.

The failure-set mechanism is retained alongside these counters. The population-accounting fields do not replace or bypass failure-set recording.

## 2. Definitions

### `pins`

The total number of declared blob pins discovered across the manifests included in the scan.

This count includes:

- Pins belonging to ordinary prompt-summary declarations.
- Pins whose explicit `related_evidence` reference mode is missing or invalid.
- Pins eligible for ordinary verification.

An absent-prompt-snapshot sentinel recognized by `is_absent_prompt_snapshot_sentinel()` is skipped without producing a pin and therefore does not contribute to `pins`.

For the measured current tree:

```text
pins=611
```

This is the declaration population, not a count of successful evaluations.

### `excluded`

The number of declared pins classified as excluded from ordinary verification under the applicable sentinel-only exclusion behavior.

The counter is retained for explicit population accounting and compatibility.

Only entries recognized by the absent-prompt-snapshot sentinel predicate are skipped without producing a pin. The checker does not apply an additional unconditional exclusion to all prompt snapshots or prompt-summary entries.

For the measured current tree:

```text
excluded=0
```

For the immutable negative fixture:

```text
excluded=0
```

Excluded pins, when present in a measurement, remain part of the declared-pin total. They are neither successful evaluations nor invalid reference-mode declarations.

The current value of zero means that no declared pin in either supplied measurement was classified as excluded.

### `invalid`

The number of declared pins whose explicit `related_evidence` reference mode is missing or invalid.

An absent or invalid explicit mode is treated as an invalid reference declaration rather than silently assigning a default mode.

For the measured current tree:

```text
invalid=0
```

The immutable historical negative fixture produces:

```text
invalid=3
```

The three invalid pins are associated with the historical `AID-2026-100` fixture, whose `related_evidence[0]` lacks a valid explicit `reference_mode`.

These declarations are not silently reinterpreted as valid current references.

The associated policy finding is recorded at the entry level. It is not duplicated once per associated pin.

### `pins_checked`

The number of declared pins remaining eligible for ordinary verification after excluded and invalid declarations have been accounted for.

For the measured current tree:

```text
pins_checked=611
```

For the immutable negative fixture:

```text
pins_checked=302
```

This is the actual ordinary verification population.

It does not include excluded pins or invalid declarations.

## 3. Required accounting identity and derivation

Every declared pin must be accounted for exactly once.

The accounting categories are:

1. `pins_checked`: eligible pins actually evaluated.
2. `excluded`: declared pins classified as excluded under the applicable sentinel-only accounting behavior.
3. `invalid`: declarations rejected because the required explicit reference mode is missing or invalid.

Therefore:

```text
pins == pins_checked + excluded + invalid
```

Equivalently:

```text
pins_checked == pins - excluded - invalid
```

For the measured current tree:

```text
611 == 611 + 0 + 0
```

For the immutable negative fixture:

```text
305 == 302 + 0 + 3
```

The categories are mutually exclusive for this accounting purpose, and their sum equals the complete declared-pin population.

A violation of this identity would indicate that the declaration population has not been fully or consistently classified.

The identity is independent of the verification outcome counters. It describes population classification, not whether every evaluated pin passed.

## 4. Meaning of verification counters

The following counters describe the verification results associated with the actual checked population and its reported findings:

- `ok`
- `mismatch`
- `path_missing`
- `incomplete`
- `unbound`

They must not be interpreted as a replacement for the declaration-population accounting fields.

For example, the final current-tree result is:

```text
pins=611
excluded=0
invalid=0
pins_checked=611
ok=611
mismatch=0
path_missing=0
incomplete=0
unbound=0
```

The correct interpretation is:

- 611 pins were declared.
- Zero pins were excluded.
- Zero pins had missing or invalid reference modes.
- All 611 pins were eligible and evaluated.
- All 611 evaluated pins passed.
- No mismatch, missing path, incomplete verification, or unbound blob SHA-256 result was reported.

The following interpretation is incorrect:

> The checker always verifies every declaration, regardless of its classification.

The population identity explicitly separates checked, excluded, and invalid declarations.

For the supplied final candidate, all three population classifications are unambiguous:

```text
pins=611
pins_checked=611
excluded=0
invalid=0
```

The zero values for `mismatch`, `path_missing`, `incomplete`, and `unbound` apply to the reported verification result. They do not independently establish that unexecuted repository checks passed.

## 5. Why the verification population is 611

The governing contract is:

`14-ai-development/work-items/AID-2026-331/reference-semantics.md`

Its §4 defines snapshot-family exclusion.

The implementation of the relevant absent-snapshot behavior is supplied by upstream `#1645`.

The operative predicate is:

`is_absent_prompt_snapshot_sentinel()`

Its behavior is limited to recognizing an absent prompt-snapshot sentinel.

This means:

- A matching absent-snapshot sentinel is skipped without producing a pin.
- Other prompt-summary declarations remain in the ordinary declaration and verification process.
- Their applicable SHA-256 and byte-count fields are checked normally.
- Membership in a prompt snapshot family does not independently justify skipping verification.

The historical lane-collision adjudication is:

`BLOB-PIN-LANE-COLLISION-002`

Date:

`2026-11-28`

That adjudication supersedes provisions 1 and 3 of `BLOB-PIN-LANE-COLLISION-001` within its explicitly limited scope:

- AID-2026-101
- AID-2026-102
- The two AID-2026-261 sentinel references

It is a scoped supersession rather than a wholesale replacement.

The following decisions remain preserved:

- `PROMPT-SNAPSHOT-REFERENCE-SEMANTICS-001`
- Option C
- Session Evidence check 11

The current implementation also retains the upstream boundaries:

- `#1568` provides the merged Option C Pin identity and reference-mode semantics.
- `#1570` provides the cleared baseline.
- `#1616` provides the failure-set mechanism.
- `#1645` provides sentinel recognition and the corresponding absent-snapshot skip behavior.
- AID-2026-336 adds policy-finding and population-accounting behavior while retaining ordinary prompt-summary verification and failure-set recording.

The two AID-2026-261 sentinel entries remain absent from the baseline. This increment does not restore them.

The `excluded` counter is retained but is zero in the supplied current-tree measurement. There is no additional unconditional exclusion of snapshot-family declarations.

The remaining 611 pins form the complete ordinary verification population for the final candidate measurement.

## 6. Final current-tree measurement

Candidate commit:

`e0fe0238da4a63c955fefccbb6b667c7a25d8006`

Measured checker output:

```text
main=e0fe0238da4a63c955fefccbb6b667c7a25d8006 manifests=212 pins=611 ok=611 mismatch=0 path_missing=0 incomplete=0 unbound=0 excluded=0 invalid=0 pins_checked=611
ledger_records=2
rc=0
```

Accounting:

| Field | Value | Interpretation |
|---|---:|---|
| `manifests` | 212 | Manifests scanned |
| `pins` | 611 | Total declared pins |
| `excluded` | 0 | Retained exclusion counter; no declared pins excluded |
| `invalid` | 0 | Missing or invalid reference modes |
| `pins_checked` | 611 | Pins actually evaluated |
| `ok` | 611 | Successful evaluations |
| `mismatch` | 0 | Mismatches reported |
| `path_missing` | 0 | Missing paths reported |
| `incomplete` | 0 | Incomplete checks reported |
| `unbound` | 0 | Unbound blob SHA-256 results |
| `ledger_records` | 2 | Ledger records |
| `rc` | 0 | Checker exit code |

The accounting identity is:

```text
611 == 611 + 0 + 0
```

The checker returned zero because all 611 declared pins were evaluated and no verification or policy findings were reported.

The result establishes that ordinary prompt-summary verification is active. Prompt-summary entries that do not match the absent-snapshot sentinel are not silently excluded.

The result also retains the integrated failure-set behavior. It does not mean that the failure-set mechanism was evaluated or replaced by the population-accounting counters.

## 7. Immutable negative-fixture measurement


Fixture commit:

`9a2063ae1fa5d905b3817cd4eddba065a06daa73`

The fixture was checked without `--allow-missing-reference-mode`.

Measured output:

```text
main=9a2063ae1fa5d905b3817cd4eddba065a06daa73 manifests=108 pins=305 ok=153 mismatch=146 path_missing=0 incomplete=0 unbound=4 excluded=0 invalid=3 pins_checked=302
```

Accounting identity:

```text
305 == 302 + 0 + 3
```

The population is:

| Field | Value | Interpretation |
|---|---:|---|
| `manifests` | 108 | Manifests scanned |
| `pins` | 305 | Total declared pins |
| `excluded` | 0 | Retained exclusion counter; no declared pins excluded |
| `invalid` | 3 | Missing or invalid reference modes |
| `pins_checked` | 302 | Pins actually evaluated |
| `ok` | 153 | Successful evaluations |
| `mismatch` | 146 | Summary mismatch counter |
| `path_missing` | 0 | Missing paths reported |
| `incomplete` | 0 | Incomplete checks reported |
| `unbound` | 4 | Unbound blob SHA-256 results |

The diagnostic rows were:

| Diagnostic | Row count |
|---|---:|
| `MISMATCH` | 145 |
| `REFERENCE_MODE_MISSING_OR_INVALID` | 1 |
| `UNBOUND_BLOB_SHA256` | 4 |

The summary counter `mismatch=146` must not be confused with the number of diagnostic rows named `MISMATCH`, which is 145.

The distinction is required because the additional summary-level mismatch is associated with an entry-level policy finding:

`REFERENCE_MODE_MISSING_OR_INVALID`

It is not emitted as an ordinary `MISMATCH` diagnostic row.

The negative assertion helper counts lines using:

```python
line.startswith("MISMATCH ")
```

Its expected value is therefore:

```python
EXPECTED_MISMATCHES = 145
```

The helper separately asserts the expected summary, including `mismatch=146`, and the expected unbound count of four.

The three invalid pins are associated with the historical `AID-2026-100` fixture, where `related_evidence[0]` lacks a valid explicit `reference_mode`.

The checker returned:

```text
rc=1
```

This is the expected rejection of the immutable negative fixture.

The 15-test resolver and negative-assertion regression target passed.

## 8. Interpretation rules

Readers and downstream records must follow these rules:

1. `pins` describes the complete declaration population produced by the checker.
2. Only an entry recognized by `is_absent_prompt_snapshot_sentinel()` is skipped without producing a pin.
3. `excluded` is a retained accounting field. Its measured value is currently zero.
4. There is no additional unconditional exclusion of prompt snapshots or other members of a snapshot family.
5. Non-sentinel prompt summaries undergo ordinary SHA-256 and byte-count verification.
6. `invalid` describes declarations rejected for missing or invalid explicit reference mode.
7. `pins_checked` describes the actual ordinary verification population.
8. `ok` describes successful evaluations within the checked population only.
9. Verification outcome counters must not be confused with declaration-population accounting.
10. The required accounting identity is:

    ```text
    pins == pins_checked + excluded + invalid
    ```

11. A zero mismatch count does not independently establish that excluded or unexecuted material was verified.
12. A zero checker exit code applies to the checker result and its applicable population; it does not establish that unexecuted or unmeasured repository gates passed.
13. The summary `mismatch` counter and the number of diagnostic rows named `MISMATCH` are distinct observations and must be reported separately when they differ.
14. Entry-level policy findings must not be multiplied by the number of associated pins.
15. Failure-set recording remains an independent, preserved checker capability and is not replaced by the population-accounting counters.

## 9. Scope, verification, and limitations

This document explains the counting semantics and supplied final measurements for the incremental AID-2026-336 implementation.

It does not:

- Introduce a replacement Option C reference-semantics contract.
- Duplicate or roll back the `#1568` implementation.
- Restore the two AID-2026-261 baseline entries removed by `#1570`.
- Remove the sentinel recognition supplied by `#1645`.
- Introduce unconditional exclusion of prompt snapshot families.
- Exclude non-sentinel prompt summaries from ordinary SHA-256 and byte-count verification.
- Remove or bypass the failure-set mechanism introduced by `#1616`.
- Expand the scope of `BLOB-PIN-LANE-COLLISION-002`.
- Claim that every possible repository artifact was evaluated.
- Claim that the full repository CI workflow passed.

The supplied verification results are:

| Verification gate | Result |
|---|---|
| `check_manifest_blob_pins.py --commit HEAD` | Passed; 212 manifests, 611 pins, 0 excluded, 0 invalid, 611 checked, 611 OK |
| `test_check_manifest_blob_pins.py` | Passed, 60 tests |
| `tests/test_manifest_pin_ledger.py` | Passed, 10 tests |
| Resolver and negative-assertion unittest targets | Passed, 15 tests |
| Immutable negative-sample checker | Expected rejection; rc 1 |
| `gate_ratchet.py` for `manifest-blob-pins` | Passed |
| `check_traceability.py --index-only` | Passed, zero errors |
| `check_document_management.py --require-changed origin/main` | Passed |
| `check_manifest_parse.py` | Passed, 212 manifests parsed |
| `check_line_endings.py` | Passed, zero violations |
| `check_work_item_manifest_schema.py` | Passed, rc 0 |
| Hygiene gate | Passed, rc 0 |

The negative fixture's checker rc 1 is an expected rejection, not a failed verification of the negative fixture. Its expected observations are covered by the passing negative-assertion regression tests.

The counts in this document are supplied measurements at the stated commits. They are not guarantees about later repository states.

Independent review, acceptance, and merge are not established by these measurements. Related issue `#1350` remains open.
