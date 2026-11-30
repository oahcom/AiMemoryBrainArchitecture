---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-484/prompt-v1.md"
        - "Pull request #1828"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring session record. Repository application is measured locally; GitHub Actions, independent review and Owner acceptance are not recorded."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-484"
      - "work-item claim projection repair"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session Evidence — AID-2026-484

## Session identity

- Work item: `AID-2026-484`
- Role: `IMPLEMENTER`
- Implementing AI session: `6b0a1fba-10a4-83ec-af85-8b199b214178` (ChatGPT session)
- Identity declaration, verbatim:

```yaml
implementing_ai_session: 6b0a1fba-10a4-83ec-af85-8b199b214178
```
- Session reference status: `RECORDED`
- Session provenance: `NOT_VERIFIED`

The session identity is the ChatGPT session supplied by the operator for this
Work Item. Recording it here does not claim independent system verification of
the identifier; session provenance remains `NOT_VERIFIED`.

## Actual AI input

The implementation instructions for this Work Item are archived verbatim in
`14-ai-development/work-items/AID-2026-484/prompt-v1.md`
(SHA-256 `084fff62d1c87ce08214d7162d33ee4a52cda26ceec8030a420e5306e6327c28`,
5654 bytes, Git blob `745b6825c80d624ab7430eca60d4e63b353c2ad0`).

The delivered instructions required: a read-only probe of an existing A claim
ref, validation of the canonical claim record schema, idempotent repair of a
missing B projection, fail-closed behaviour on conflicting or duplicate rows,
allocation only when no A claim exists, and unambiguous success output that
distinguishes a created claim from a repaired or verified projection.

## AI-visible output

- `scripts/ci/claim_work_item.py`: `read_existing_a_claim()`, the repair path
  in `main()`, `project_a_claim()` returning `created` / `already_present`,
  `format_a_claim_owner()` and `_projection_status()`.
- `scripts/ci/test_claim_work_item_projection_repair.py`: 13 regression tests
  covering the repair path, legacy records without `provenance.claim_ref`,
  conflicting and duplicate rows, invalid records, allocator fallback and the
  success-output semantics; the existing claim-writer test for created claims
  was aligned with the new output contract.
- `.github/workflows/document-management.yml`: the claim self-test step now
  runs the new regression test.

## Verification

Measured on the rebased branch (base `2ca9bcaabede40b33267b12ba77ab48c8252b391`):

- `python -X utf8 scripts/ci/test_claim_work_item_projection_repair.py`
  - 13 tests, exit code 0.
- `python -X utf8 scripts/ci/test_work_item_claims.py`
  - 24 tests, exit code 0.
- `python -X utf8 scripts/ci/check_test_reachability.py`
  - 111 test files, 111 reachable, 0 unreachable.
- Gate wiring reported by the same run: 36 gate scripts, 2 unwired,
  2 baselined, matching the inspected main baseline.

These are local results. GitHub Actions results for the pull-request head are
not recorded and are not claimed.

## Authority boundary

- A claim ref remains the sole allocation authority.
- B ledger remains the sole projection ledger.
- No A claim ownership transfer is performed.
- No conflicting or duplicate B row is automatically rewritten.
- Independent review: `NOT_ASSIGNED` until recorded.
- Owner acceptance: `NOT_RECORDED` until attributable evidence exists.
- Merge commit: `NOT_RECORDED` until a merge occurs.
