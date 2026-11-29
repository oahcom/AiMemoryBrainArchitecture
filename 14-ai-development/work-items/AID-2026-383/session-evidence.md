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
      last_verification_note: "Session identity and executed-prompt provenance have not been independently established; the recorded input and output are limited to the supplied task material and implementation description."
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
    canonical_scope: "Session input/output record and evidence boundary for the AID-2026-383 implementation session."
    canonical_scope_id: "ai-development/aid-2026-383-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-383"
      - "implementation session"
      - "session input and output"
      - "prompt sentinel"
      - "execution evidence boundary"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Session role / use case

Implementation session for AID-2026-383: correct the manifest blob-pin
checker so that recognition of a legitimate absent-prompt sentinel is
path-independent, while an absent prompt path with a nonzero digest
continues to fail closed.

# Actual AI input

The session received the task specification and implementation context
supplied for AID-2026-383. The supplied material described:

- The path-specific AID-2026-261 manifest and snapshot exemptions in
  the merged checker.
- The defect whereby an equivalent absent-prompt record in another
  work item remains a `PATH_MISSING` result.
- The required path-independent sentinel predicate and its two
  checker call sites.
- The requirement to remove the `manifest_path` parameter.
- The required cross-work-item positive regression and nonzero-digest
  negative regression.
- The measured validation requirements and evidence boundaries.

The task specification is preserved in `prompt-v1.md`. The implementing
AI session identity is `NOT_RECORDED`. The authenticity and completeness
of the original platform input are not independently established.

# AI-visible output

The implementation output described by the supplied diff:

- Replaces the path-specific exemption with one path-independent
  absent-prompt sentinel predicate.
- Uses that predicate at `walk_declarations` and
  `extract_manifest_pins`.
- Drops the `manifest_path` parameter.
- Adds the cross-work-item absent-prompt sentinel regression test.
- Retains the existing AID-2026-261 sentinel test without modification.
- Adds the negative regression test proving that an absent prompt path
  with a nonzero digest still fails.
- Does not add a counting helper or a `prompt_sentinels_skipped`
  summary field.

The described test suite contains 35 tests.

# Execution evidence

The operator reports the following measurements on
`84b1454bdd31914417c4ded3a46dab4a4396fc19` with the diff applied:

Full checker test suite:

```text
python -X utf8 -m unittest scripts.ci.test_check_manifest_blob_pins -v
Ran 35 tests in 35.348s
OK
```

Whole-main checker gate:

```text
python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD
rc=0
main=84b1454bdd31914417c4ded3a46dab4a4396fc19 manifests=180 pins=330 ok=330 mismatch=0 path_missing=0 incomplete=0 unbound=0
ledger_records=2
```

The cross-work-item regression's red-before condition is established
against the merged whitelist implementation: the AID-2026-901 sentinel
is not exempt, so the gate exits 1 and reports `PATH_MISSING` for that
path. The test assertions check the exit code and the absence of
`PATH_MISSING`, `UNBOUND_BLOB_SHA256`, and `prompt-v1.md` from the
output. No uncaptured output transcript is reproduced.

# Evidence boundary

`implementing_ai_session` is `NOT_RECORDED`.
`executed_prompt_provenance` is `NOT_VERIFIED`.
`session_reference_status` is `NOT_RECORDED`.

This document records the supplied session role, input description,
implementation output description, and operator-reported execution
measurements. It does not independently authenticate the AI session,
the original platform input, or executed-prompt provenance.

This document does not claim independent reproduction, independent
review, Owner acceptance, or authenticated model-session provenance.
