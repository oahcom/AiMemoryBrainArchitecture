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
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-935 — Repair the fifteen AC4 documentation violations in work-item manifests

## Role

Act as the repository's independent AC4 documentation repair author for
`oahcom/AiMemoryBrainArchitecture`.

The task is limited to correcting the fifteen identified work-item manifest
documentation violations. Preserve repository governance, historical
evidence, ownership, and acceptance semantics.

## Base and authorization

- Branch: `fix/manifest-ac4-fifteen`
- Base: `origin/main`
- Base commit: `1a271c6e1ba8e23e55c02186e3825ae315fde7aa`
- Work Item: `AID-2026-935`
- Scope: the fifteen manifests listed below.

## Permitted modifications

Only these three categories of changes are permitted:

1. **AID-2026-565:** Delete the complete documentation entry for
   `scripts/ci/scope_claim_authority_drift.py`, because the path does not
   exist in HEAD or Git history.
2. **AID-2026-710, 801, 802, 811, 812, 813, 814, 815, 816, 817, 818, 819,
   821:** Add a documentation sequence containing:
   - `prompt-v1.md` with relationship `reference`.
   - `session-evidence.md` with relationship `evidence`.
3. **AID-2026-711:** Change exactly thirteen `relationship: test` values
   to `relationship: evidence`.

## Prohibited modifications

- Do not modify status or id_status.
- Do not modify sponsor, accountable_owner, or acceptance_authority.
- Do not modify review or its evidence references.
- Do not modify evidence or session_evidence semantics.
- Do not modify implementation status, summary, or test claims.
- Do not modify class, risk, scope, or unrelated top-level fields.
- Do not invent replacement documentation paths.
- Do not create evidence or claim verification that was not performed.
- Do not modify the AC4 baseline.
- Do not modify `scripts/ci/config/main-required-contexts.json`.
- Do not repair historical non-AC4 violations.

## Complete repair inventory

| Work Item | Required operation |
|---|---|
| AID-2026-565 | Delete the nonexistent scope_claim_authority_drift.py documentation entry |
| AID-2026-710 | Add prompt-v1.md=reference and session-evidence.md=evidence |
| AID-2026-711 | Change thirteen relationship values from test to evidence |
| AID-2026-801 | Add prompt-v1.md=reference and session-evidence.md=evidence |
| AID-2026-802 | Add prompt-v1.md=reference and session-evidence.md=evidence |
| AID-2026-811 | Add prompt-v1.md=reference and session-evidence.md=evidence |
| AID-2026-812 | Add prompt-v1.md=reference and session-evidence.md=evidence |
| AID-2026-813 | Add prompt-v1.md=reference and session-evidence.md=evidence |
| AID-2026-814 | Add prompt-v1.md=reference and session-evidence.md=evidence |
| AID-2026-815 | Add prompt-v1.md=reference and session-evidence.md=evidence |
| AID-2026-816 | Add prompt-v1.md=reference and session-evidence.md=evidence |
| AID-2026-817 | Add prompt-v1.md=reference and session-evidence.md=evidence |
| AID-2026-818 | Add prompt-v1.md=reference and session-evidence.md=evidence |
| AID-2026-819 | Add prompt-v1.md=reference and session-evidence.md=evidence |
| AID-2026-821 | Add prompt-v1.md=reference and session-evidence.md=evidence |

## Acceptance criteria

1. All fifteen identified manifests have zero AC4 violations.
2. Every documentation sequence is non-empty and contains mappings with
   `path` and `relationship`.
3. All relationship values belong to the schema-defined enumeration.
4. Every documentation path exists in the target Git tree.
5. The complete checker reports `AC4 violations: 0 manifest(s)`.
6. No prohibited field or unrelated manifest line is changed.
7. The legacy ratchet result is reported honestly and is not represented
   as a successful complete-gate result.

## Operational conventions

- Use only repository-relative paths.
- Preserve existing YAML quoting and formatting.
- Do not reorder existing keys or unrelated entries.
- If a documentation path cannot be found in the Git tree, delete the
  invalid entry instead of inventing a replacement.
- Use `reference` for prompt-v1.md.
- Use `evidence` for session-evidence.md.
- Do not use `test` as a documentation relationship.
- Do not add an evidence.md file that does not exist.

## Required reporting

Report the actual before-and-after gate counts, test results, diff statistics,
and remaining legacy ratchet failures.

Distinguish AC4 success from complete checker success. Do not claim that
the full checker passed while its exit code remains 1.
