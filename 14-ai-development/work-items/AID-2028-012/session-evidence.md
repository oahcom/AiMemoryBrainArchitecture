---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2028-012/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Records Issue #4132 NFC/NFD byte-span coordinate basis clarification and AID-2028-012 registration; not Owner ratification."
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
    canonical_scope: "Informative worker-session provenance for Issue #4132 and AID-2028-012."
    canonical_scope_id: "ai-development/aid-2028-012-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-4132"
      - "aid-2028-012"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2028-012 (Issue #4132)

## Work item

- **Work Item ID:** `AID-2028-012`
- **Issue:** `#4132` (`spec(memory-compiler): clarify NFC/NFD coordinate basis for span_start_byte/span_end_byte in canonical_candidate_digest`)
- **Base Branch / SHA:** `release/2026-12-13` (`6a87ec68d3d8808e7edb35796521662a64ec644e`)
- **Source Branch:** `docs/issue-4100-canonical-span-basis`
- **Claim Ref:** `refs/heads/aid-claims/AID-2028-012`
- **Date:** `2026-12-13`

## Session role / use case

AI-assisted normative documentation clarification and bilingual mirror synchronization for Issue `#4132` (`AID-2028-012`) targeting `release/2026-12-13`.

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2028-012/prompt-v1.md` (SHA-256 `0b76b1597e78893697595fc657333cfd87f3a6b74b2badbc864db9374a9b408e`, 1175 bytes, Git blob `147da997ed92497ba9e29c6791c83050bce995e3`).

- **Issue #4100 -> #4132 Provenance Carry-Over Note:** `prompt-v1.md` is preserved verbatim and unmodified as the original execution prompt drafted under superseded Issue `#4100` (subsequently closed as `not_planned`). The resulting branch (`docs/issue-4100-canonical-span-basis`) and work product were carried forward directly into active tracking Issue `#4132` / PR `#4133` under Work Item `AID-2028-012` without rewriting historical prompt provenance.

## AI-visible output

1. Clarified the dual-track byte-span coordinate basis across `04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md` and its `docs/en/` and `docs/zh-CN/` mirrors:
   - `04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md` (blob `ed9b52bbc2ae0d32430c9f97db6686ee18a842a0`)
   - `docs/en/04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md` (blob `0d7b2601157a35e96321c6cfcaa361f82018ec0e`, `Source revision` updated to `ed9b52bbc2ae0d32430c9f97db6686ee18a842a0`)
   - `docs/zh-CN/04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md` (blob `31d295cd888b3575d63c9a9c5f5b25b508d0f6b0`, `源版本` updated to `ed9b52bbc2ae0d32430c9f97db6686ee18a842a0`)
2. Registered Work Item bundle `14-ai-development/work-items/AID-2028-012/manifest.yaml`, `14-ai-development/work-items/AID-2028-012/prompt-v1.md`, and `14-ai-development/work-items/AID-2028-012/session-evidence.md`.
