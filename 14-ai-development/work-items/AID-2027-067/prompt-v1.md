---
document_metadata:
  domain: ai-development
  role: work-record
  steward: NOT_ASSIGNED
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
        - "14-ai-development/work-items/AID-2027-067/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-08"
      last_verification_note: "Prepared implementation prompt snapshot. It has not been executed. SHA-256, byte count, and Git blob SHA must be measured after final file assembly."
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
    canonical_scope: "Prepared implementation prompt for AID-2027-067."
    canonical_scope_id: "ai-development/aid-2027-067-prompt-v1"
    canonical_scope_keywords:
      - "implementation-prompt"
      - "snapshot-canonicalization"
      - "sha256-migration"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---

# Implementation task: ContextSnapshotCanonicalization-V1

You are implementing AID-2027-067 in:

`oahcom/AiMemoryBrainArchitecture`

## Objective

Implement the normative ordered SHA-256 ContextSnapshotCanonicalization-V1 contract in the Rust memory-context runtime.

The normative documentation is the source of truth for canonical bytes and digest semantics.

## Mandatory source documents

Read and follow:

- `06-memory-context/context-versioning.md`
- `06-memory-context/context-version-immutability-decision.md`
- `docs/en/06-memory-context/context-versioning.md`
- `docs/zh-CN/06-memory-context/context-versioning.md`

Read the exact committed V1 field tables and fixed test vectors. Do not reconstruct or simplify the specification from prose summaries.

## Existing implementation discrepancy

The existing implementation:

- Sorts entries by `entry_id`.
- Serializes the resulting collection using `serde_json`.
- Computes FNV-1a 64.
- Contains a test asserting snapshot hash independence from Entry ordering.

These behaviors are legacy implementation behavior, not the normative V1 contract.

## Required implementation

1. Implement the exact V1 canonical byte encoder.
2. Implement the exact domain-separation prefix.
3. Preserve exact committed Entry order.
4. Encode all Snapshot and Entry fields according to the frozen V1 field tables.
5. Implement SHA-256 over the exact canonical bytes.
6. Match every normative fixed test vector.
7. Replace tests that assert order independence with tests that enforce ordered semantics.
8. Add negative tests for field-order changes, byte changes, domain-separation changes, and invalid canonical inputs.
9. Define compatibility behavior for previously generated FNV-1a digests.
10. Ensure all callers use the correct digest format and cannot confuse legacy and V1 digests.

## Mandatory invariants

- Do not sort Entries by entry_id.
- Do not use transport JSON serialization as the canonical byte representation.
- Do not use FNV-1a as the V1 digest.
- Do not normalize Unicode unless the normative byte specification explicitly requires it.
- Do not silently reinterpret an existing legacy digest as a V1 digest.
- Do not alter unrelated ContextVersion, ContextReadFence, or Entry content_hash semantics.

## Testing requirements

Add or update tests to establish:

- Exact canonical bytes.
- Exact domain separation.
- Exact committed Entry ordering.
- SHA-256 test-vector equality.
- Different Entry orders produce different canonical inputs and, where applicable, different digests.
- Legacy digest compatibility behavior.
- Rejection of invalid or ambiguous canonical inputs.

## Scope restrictions

- Do not modify `scripts/ci/**`.
- Do not modify `scripts/bilingual-baseline.txt`.
- Do not modify `scripts/ci/baselines/bilingual-docs.txt`.
- Do not change unrelated crates.
- Do not modify protected governance baselines.
- Keep the implementation focused on the normative V1 migration.

## Evidence requirements

Record:

- Exact base commit SHA.
- Exact implementation commit SHA.
- Changed files.
- Test commands and raw exit results.
- Canonical byte fixtures.
- SHA-256 vectors.
- Compatibility test results.
- Independent review findings and corrections.
- Final implementation head SHA.

Do not invent test results, commit hashes, reviewer identities, or acceptance decisions.

## Completion criteria

The work item may be marked IMPLEMENTED only after the implementation and tests satisfy the normative V1 byte-level contract.

The work item may be marked accepted only after the required independent review and applicable repository governance checks succeed.

Until then, retain the appropriate incomplete implementation status.

The prompt snapshot is prepared for future implementation and has not been executed.
