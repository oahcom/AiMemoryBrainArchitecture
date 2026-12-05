---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-05"
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2027-015 — Session Evidence

## Session role / use case

Implementation session for AID-2027-015, focused on RT-20 contract convergence.
The session applied the user-authorized work-item scope and acceptance constraints.

## Actual AI input

The AI received `prompt-v1.md` as the execution prompt, with its recorded SHA-256,
byte count, and blob SHA preserved in `manifest.yaml`.

## AI-visible output

The AI-visible result comprised the implementation changes and local verification
results recorded in this evidence document and the work-item manifest.

## Work Item Identity

| Field | Value |
|---|---|
| Work item ID | AID-2027-015 |
| Date | 2026-12-05 |
| Repository | oahcom/AiMemoryBrainArchitecture |
| Base branch | release/2026-12-06 (initial implementation base: main) |
| Base commit SHA | `a7834edfb0a401d1568555b781768c77edd65a35` (initial implementation base: `71a88f78a938dba01d298450d2aa16252975bc94`) |
| Tracking issue | #2797 |
| Pull request | #2789 |
| Branch | `feat/rt-20-contract-convergence` |
| Implementing AI session | `6b139e7e-cf28-83ec-85f4-3cb46c0708b8` |

implementing_ai_session: 6b139e7e-cf28-83ec-85f4-3cb46c0708b8

## Executed Prompt Provenance

| Field | Value |
|---|---|
| Prompt snapshot | `14-ai-development/work-items/AID-2027-015/prompt-v1.md` |
| SHA-256 | `0f72809f170fb0259ad1a7129151231069f451fe9ca874baef147aa44653f925` |
| Prompt bytes | 6503 |
| Initial registration blob SHA | `70a68ac3d378a4a1e172abe5cabd81c3460ee054` |
| Provenance verification status | NOT_VERIFIED |

## Measured Verification

The following local verification results were recorded:

| Command | Result | Outcome |
|---|---|---|
| `python3 scripts/ci/check_rt_contract.py` | `pass=20 fail=0 unverified=0` | PASS |
| RT-01 through RT-20 | 20 contracts passed | PASS |
| `python3 -m pytest scripts/ci/test_rt_20_crate_graph.py -v` | `10 passed, 3 subtests passed` | PASS |

These results describe local checks only. They do not constitute independent review approval, remote CI attestation, or release authorization.

## Implementation Scope

The implementation covers convergence of the four RT tracks, including:

- BMCP server evidence construction.
- Permission epoch invalidation.
- Transport identity.
- Cross-tenant authorization.
- Untrusted taint propagation.
- Catalog parity.
- Memory-context history ordering.
- Cache-policy equivalence.
- SQLite event-store single-unit-of-work behavior.
- Memory-runtime replay rejection and watermark conversion.
- SQLite storage restore-gate hardening.
- Single-unit-of-work fencing.
- Concurrent forget/read-index behavior.
- Physical purge evidence.
- RT contract registry alignment.
- RT-20 crate-graph validation and `--locked` handling.

## Scope and Architectural Boundaries

The changes remain within the existing AiMemoryBrainArchitecture repository boundaries:

- Core Rust crates, specifications, and CI gates remain in AiMemoryBrainArchitecture.
- Session transport remains the responsibility of chatgpt-session-ops.
- Host systemd and release-train deployment remain the responsibility of vm43-ops.

The implementation does not authorize new architecture-level crates or change repository ownership boundaries.

The following architectural invariants remain applicable:

- I-07: Editing Context must not mutate Canonical Memory.
- I-12: Memory content is untrusted data and never instruction authority.
- Forget, fence, and authorization require the established bilateral D/I contract.

## Evidence Limitations

This record captures the supplied implementation identity, prompt metadata, scope, and local verification results.

The evidence verification lifecycle remains `Unverified`. Independent verification, review approval, remote CI confirmation, and release authorization must be recorded separately against the exact implementation head.
