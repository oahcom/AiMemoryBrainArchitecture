---
document_metadata:
  domain: ai-development
  role: reference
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
        - "14-ai-development/work-items/AID-2026-386/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Snapshot bytes are pinned in the adjacent manifest; provenance is recorded as NOT_VERIFIED."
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
    canonical_scope: "Original task input for the AID-2026-386 absent-prompt snapshot sentinel implementation; this historical prompt snapshot predates and does not encode the subsequent exact-path corrective ruling."
    canonical_scope_id: "ai-development/aid-2026-386-prompt-snapshot"
    canonical_scope_keywords:
      - "AID-2026-386"
      - "original task input"
      - "historical path-independent sentinel objective"
      - "absent-prompt snapshot sentinel"
      - "prompt snapshot"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-386-PROMPT v1 — unrecorded prompt snapshot sentinel

## Authoritative task

Repository: `oahcom/AiMemoryBrainArchitecture`

Base commit:
`e26dbd95d77773561e0a1871e7f0d14c34dba6c7`

Implement the previously adjudicated option (c): teach
`scripts/ci/check_manifest_blob_pins.py` to recognize the complete explicit
NOT_RECORDED prompt-snapshot sentinel. Do not modify the historical
AID-2026-261 manifest.

## Measured baseline

On pristine `origin/main`, with no local modifications:

```text
python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD

rc=1
PATH_MISSING path=14-ai-development/work-items/AID-2026-261/prompt-v1.md; declared=0000000000000000000000000000000000000000000000000000000000000000
PATH_MISSING path=14-ai-development/work-items/AID-2026-261/prompt-v1.md; declared=0
```

The historical manifest declares:

- `prompt_status: NOT_RECORDED`
- `executed_prompt_provenance: NOT_VERIFIED`
- `session_reference_status: NOT_RECORDED`
- `executed_prompt_sha256`: 64 zeroes
- `executed_prompt_bytes: 0`
- `executed_prompt_snapshot_file`: `prompt-v1.md`

That prompt file has never existed in the historical directory. The manifest
explicitly describes the zero values and absent path as not-recorded sentinels,
not as content digest claims.

## Required implementation

1. Add `is_unrecorded_prompt_snapshot(document, item)`.
2. Recognize only the complete conjunction:
   - manifest `prompt_status == NOT_RECORDED`;
   - session `executed_prompt_provenance == NOT_VERIFIED`;
   - session `session_reference_status == NOT_RECORDED`;
   - session `executed_prompt_sha256 == "0" * 64`;
   - session `executed_prompt_bytes == 0`.
3. Add a function that counts recognized sentinels across discovered manifests.
4. Skip only recognized sentinel entries during session prompt-pin extraction.
5. Include `prompt_sentinels_skipped=N` in the checker summary.
6. Preserve all other blob-pin verification behavior.
7. Do not rewrite historical manifests, create synthetic historical prompts,
   weaken ordinary missing-path validation, or convert nonzero digests into
   exemptions.

## Required regression tests

Positive case:

- A manifest with the complete sentinel tuple and an absent prompt path.
- Expected exit code: zero.
- Expected `path_missing=0`.
- Expected `prompt_sentinels_skipped=1`.
- Expected absence of `PATH_MISSING`.

Negative control:

- A manifest with `prompt_status: RECORDED`.
- A nonzero 64-character digest.
- A nonzero byte count.
- `executed_prompt_provenance: VERIFIED`.
- `session_reference_status: RECORDED`.
- The referenced prompt path is absent.
- Expected exit code: one.
- Expected `PATH_MISSING` naming the absent path and nonzero digest.

## Exact implementation boundary

Apply the supplied implementation to:

- `scripts/ci/check_manifest_blob_pins.py`
- `scripts/ci/test_check_manifest_blob_pins.py`

The implementation adds the complete sentinel predicate, sentinel counting,
pin-extraction exclusion and summary field. The two regression tests establish
the positive and negative cases.

Do not change `AID-2026-261/manifest.yaml`.

## Acceptance evidence

The measured red-before baseline is the pristine-main hard-gate failure above.

The positive test was measured red when the checker patch was reverted while
the new tests remained present.

The green-after full suite is:

```text
python -X utf8 -m unittest scripts.ci.test_check_manifest_blob_pins -v
Ran 34 tests in 89.619s
OK
```

The full pristine-main gate after the fix was measured:

```text
before:
manifests=180 pins=330 ok=328 mismatch=0 path_missing=2 incomplete=0 unbound=0
rc=1

after:
manifests=180 pins=328 ok=328 mismatch=0 path_missing=0 incomplete=0 unbound=0 prompt_sentinels_skipped=1
rc=0
```

## Constraints

- Preserve fail-closed behavior for every non-sentinel declaration.
- Do not modify unrelated checkers, tests, manifests or historical evidence.
- Do not claim that prompt provenance has been verified.
- Do not claim independent review or Owner acceptance.
- The work item remains IN_PROGRESS until the appropriate integration and
  acceptance steps occur.
