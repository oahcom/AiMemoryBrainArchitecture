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
    canonical_scope: "Execution evidence for the path-independent absent-prompt sentinel predicate, its two checker call sites, regression tests, and measured validation results for AID-2026-383."
    canonical_scope_id: "ai-development/aid-2026-383-execution-evidence"
    canonical_scope_keywords:
      - "AID-2026-383"
      - "manifest blob pins"
      - "path-independent sentinel predicate"
      - "sentinel regression tests"
      - "checker validation"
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

PR #1570 made the manifest blob-pin gate green on main by exempting one
literal manifest path and one literal snapshot path. That exemption is
path-specific: an equivalent legitimate absent-prompt record in another
work item is still reported as `PATH_MISSING`. The checker also contains
no path-independent explanation for why AID-2026-261 alone receives the
exemption.

The defect is therefore the whitelist-based interpretation of an
unrecorded prompt snapshot, rather than the historical AID-2026-261 record.

## Implementation

The production change replaces the path-specific exemption with one
path-independent predicate recognizing the complete absent-prompt
sentinel tuple.

The predicate is used at two call sites:

- `walk_declarations`
- `extract_manifest_pins`

The `manifest_path` parameter is dropped because recognition no longer
depends on the identity or location of a manifest.

The change does not add a counting helper or a
`prompt_sentinels_skipped` summary field.

## Regression tests

The three sentinel tests establish the following properties:

| Test | Property pinned |
|---|---|
| `test_aid_2026_261_absent_prompt_sentinel_is_not_a_pin` | The pre-existing AID-2026-261 absent-prompt sentinel remains recognized as not being a content-integrity pin. |
| `test_different_aid_absent_prompt_sentinel_is_not_a_pin` | An equivalent absent-prompt sentinel in a different work item is recognized without a path-specific whitelist exemption. |
| `test_absent_prompt_path_with_nonzero_digest_still_fails` | An absent prompt path with a nonzero digest is not treated as an exempt sentinel and still fails closed. |

The first test predates this change and is unmodified. The latter two
are new.

## Red-before / green-after

### New cross-work-item regression test red-before

The new test `test_different_aid_absent_prompt_sentinel_is_not_a_pin`
was evaluated against the merged whitelist implementation. The
AID-2026-901 sentinel is not covered by the AID-2026-261 path exemption,
so the checker exits 1 and reports `PATH_MISSING` for that path.

The test assertions check the exit code and the absence of
`PATH_MISSING`, `UNBOUND_BLOB_SHA256`, and `prompt-v1.md` from the
output. No uncaptured command-output transcript is asserted here.

### Full test suite green-after

Measured on `84b1454bdd31914417c4ded3a46dab4a4396fc19` with the diff
applied:

```text
python -X utf8 -m unittest scripts.ci.test_check_manifest_blob_pins -v
Ran 35 tests in 35.348s
OK
```

### Whole-main gate green-after

Measured on the same commit with the diff applied:

```text
python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD
rc=0
main=84b1454bdd31914417c4ded3a46dab4a4396fc19 manifests=180 pins=330 ok=330 mismatch=0 path_missing=0 incomplete=0 unbound=0
ledger_records=2
```

## Scope and non-claims

- The historical AID-2026-261 manifest is not modified.
- No historical prompt snapshot is fabricated.
- The exemption is based on the complete sentinel predicate, not a
  work-item or manifest path whitelist.
- An absent prompt path with a nonzero digest remains a failure.
- No counting helper or `prompt_sentinels_skipped` summary field is
  introduced.
- The measured test suite contains 35 tests.
- The measured whole-main gate is green; no red gate on main is claimed.
- Prompt provenance remains `NOT_VERIFIED`.
- The measurements are operator-supplied execution results. Independent
  reproduction, independent review, and Owner acceptance are not claimed.
- These measurements do not establish that GitHub CI has run on a future
  pull-request head.
