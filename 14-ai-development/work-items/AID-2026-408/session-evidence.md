---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-11-29"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-408/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: Authoring output and coordinator execution are recorded as observed; CI execution, independent review and Owner acceptance are not verified by this record.
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-408"
      - "prompt digest coverage"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session Evidence

## Session role / use case

- Session role: authoring and design session for a CI coverage ratchet.
- Use case: #1463 requires proof that every supported prompt digest declaration is read and verified, not inferred from a total pin count.
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base commit: `d34f06467f03eb17755b3ae31df9522f7a2ab309`
- Work item: `AID-2026-408`

## Actual AI input

The dispatched prompt is pinned at `14-ai-development/work-items/AID-2026-408/prompt-v1.md`
(SHA-256 `8d6c88c8395302b785514c618b1e25b62b127b45e265a6a72e529945154cfebd`, 1746 bytes).

It asked for a fail-closed coverage assertion over every manifest in the target tree, covering
top-level and nested current prompt pairs, historical v1 and original-payload pairs, and
`session_evidence[]` executed-prompt pairs, with exact field and algorithm identity, and for
negative tests proving malformed or unrecognized shapes fail closed.

Three follow-up measurements were fed back to the same session: the first draft failed on 35
manifests that record a top-level digest without a byte count; the corrected rule allowed a
digest-only top-level declaration; and the final run failed on one manifest whose digest was
`NOT_VERIFIED` while its byte count was a number.

## AI-visible output

The session returned, in full: the coverage test method; `validate_current_prompt_pair()` with
the top-level `allow_digest_only=True` rule; two targeted regression tests (`test_top_level_digest_without_bytes_is_valid_and_verified`,
`test_top_level_bytes_without_digest_is_incomplete`); the rule table; and the decision to repair
`AID-2026-003` by recording the verified SHA-256 of its pinned prompt blob rather than relaxing
the checker.

## Verification

- Test command: `python scripts/ci/test_check_manifest_blob_pins.py`
- Result: `Ran 63 tests ... OK`, exit 0 (61 pre-existing, 2 added)
- Coverage scan: 193 manifests at the candidate tree; 0 mixed verified states, 0 byte-only declarations, 0 unsupported declarations inside a declaration scope (6 prompt-related keys under `measurements` and `renumbering` are provenance, not pins)
- Blob-pin gate: `python scripts/ci/check_manifest_blob_pins.py --commit HEAD` -> exit 0, `pins=548 ok=548 mismatch=0 path_missing=0 incomplete=0 unbound=0`
- Verified prompt SHA-256: `f797be6866b0127ea51efbcbf029f683c161429eb78739e0cb5b0b37e96a47d5`
- Verified prompt bytes: `3154`

## Deviation from the authored patch

The authored patch also made `check_manifest_blob_pins.py` enforce the pair rules at runtime. A
local run of the repository-hygiene gate showed why that cannot land as written: the gate measures
the base commit with the same checker, and `main` `9ff0221f1` still contains the mixed
`AID-2026-003` declaration, so the base measurement exits 2 before any candidate comparison. The
runtime change was therefore dropped and the rule is enforced by the coverage test, which runs on
the candidate tree only. The two authored tests that asserted checker exit codes for those rules
were dropped with it; the rule table and the `AID-2026-003` repair are kept unchanged.

## Limitations

- CI execution on this head is not verified by this record.
- Independent exact-head review is not recorded; `reviewer_identity` stays `NOT_ASSIGNED`.
- Owner acceptance is not recorded.
