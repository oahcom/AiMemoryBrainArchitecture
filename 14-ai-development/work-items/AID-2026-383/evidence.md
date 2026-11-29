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
        - "14-ai-development/work-items/AID-2026-383/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Measurements are operator-supplied execution results; independent reproduction and review are not claimed."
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
    canonical_scope: "Execution and audit evidence for AID-2026-383."
    canonical_scope_id: "ai-development/aid-2026-383-execution-evidence"
    canonical_scope_keywords:
      - "AID-2026-383"
      - "manifest blob pins"
      - "sentinel regression"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-383 — implementation evidence

## Finding

The repository hygiene hard gate fails on pristine `origin/main` because
AID-2026-261 declares an explicitly unrecorded prompt snapshot using a
zero-digest/zero-byte sentinel while its prompt snapshot path does not exist.

The defect is in the checker interpretation, not in the historical record.
The selected correction recognizes the entire sentinel tuple and leaves the
historical manifest unchanged.

## Baseline evidence

Command:

```text
python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD
```

Measured on pristine `origin/main`:

```text
rc=1
PATH_MISSING path=14-ai-development/work-items/AID-2026-261/prompt-v1.md; declared=0000000000000000000000000000000000000000000000000000000000000000
PATH_MISSING path=14-ai-development/work-items/AID-2026-261/prompt-v1.md; declared=0
```

The manifest contains:

| Field | Value |
|---|---|
| `prompt_status` | `NOT_RECORDED` |
| `executed_prompt_provenance` | `NOT_VERIFIED` |
| `session_reference_status` | `NOT_RECORDED` |
| `executed_prompt_sha256` | 64 zeroes |
| `executed_prompt_bytes` | 0 |
| `executed_prompt_snapshot_file` | `prompt-v1.md` |

The path is absent by design and the zero values are explicitly described as
sentinels rather than digest claims.

## Implementation

Two files are changed:

- `scripts/ci/check_manifest_blob_pins.py`
- `scripts/ci/test_check_manifest_blob_pins.py`

The checker:

1. Defines the complete sentinel predicate.
2. Counts recognized sentinel entries.
3. Skips those entries during prompt snapshot pin extraction.
4. Reports `prompt_sentinels_skipped` in the summary.

The test suite adds:

- A positive test proving the complete sentinel is skipped and counted.
- A negative control proving a nonzero verified digest with an absent path
  still fails closed.

The historical AID-2026-261 manifest is not modified.

## Red-before / green-after

### Positive regression test red-before

With the checker patch reverted and the new tests retained:

```text
AssertionError: 1 != 0
main=... manifests=1 pins=2 ok=0 mismatch=0 path_missing=2 incomplete=0 unbound=0

PATH_MISSING path=absent-prompt.md; declared=0000000000000000000000000000000000000000000000000000000000000000
PATH_MISSING path=absent-prompt.md; declared=0
```

### Full suite green-after

```text
python -X utf8 -m unittest scripts.ci.test_check_manifest_blob_pins -v
Ran 34 tests in 89.619s
OK
```

### Whole-main gate

| Measurement | Before | After |
|---|---:|---:|
| Manifests | 180 | 180 |
| Pins | 330 | 328 |
| OK | 328 | 328 |
| Mismatch | 0 | 0 |
| Path missing | 2 | 0 |
| Incomplete | 0 | 0 |
| Unbound | 0 | 0 |
| Prompt sentinels skipped | Not reported | 1 |
| Exit code | 1 | 0 |

The positive sentinel is excluded from the pin total rather than counted as
a successful content-integrity check.

## Scope and non-claims

- AID-2026-261 is not edited.
- No historical prompt snapshot is fabricated.
- No nonzero digest or ordinary missing path is exempted.
- Prompt provenance remains NOT_VERIFIED.
- No independent review is claimed.
- No Owner acceptance is claimed.
- The supplied measurements are not a claim that GitHub CI has run on a
  future pull-request head.
