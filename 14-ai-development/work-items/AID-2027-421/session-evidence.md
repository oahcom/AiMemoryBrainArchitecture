---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-421/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Worker-session provenance record for PR #3238 (Closes #3100, #3104, #3122; umbrella #1873); not Owner approval or remote CI verdict."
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
    canonical_scope: "Informative worker-session provenance for PR #3238 (Closes #3100, #3104, #3122; umbrella #1873) and AID-2027-421."
    canonical_scope_id: "ai-development/AID-2027-421-session-evidence"
    canonical_scope_keywords:
      - session-evidence
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---
# Session Evidence
## Work item
AID-2027-421 — PR #3238 (Closes #3100, #3104, #3122; umbrella #1873) for `08-bmcp-protocol`: P0 baseline, bundle manifest, AppliedAttestation range-index, 4-layer idempotency & MCP auth order.
## Session role / use case
AI-assisted provenance registration of AID-2027-421 for PR #3238, overlap stripping of `h-idempotency-namespace-and-replay-boundary-contract.md`, local validator execution, and PR metadata binding.
## Session identity
- Effective timestamp: 2026-12-11T06:20:00Z
implementing_ai_session: de137faa-ccda-45e1-a49e-fbd341c2ab56
## Actual AI input
Captured verbatim in `14-ai-development/work-items/AID-2027-421/prompt-v1.md` (SHA-256 `63fc3402e1d2d123981df0b14048c0d7ed41e2ed6125e9772f9f921eaf7a4a33`, 580 bytes, blob `da49637dce655fbba3e2b7c5dcb70ee235bff27c`).
## AI-visible output
- Base: `release/2026-12-11` @ `base_commit_sha` `1f8951c616543f016acb9291eaf81462b4ef7876`.
- Claim: `AID-2027-421` claimed and bound to PR #3238 (Closes `#3100`, `#3104`, `#3122`; umbrella `#1873` `LEGACY_UNDECLARED`).
- Scope: `08-bmcp-protocol/protocol-baseline-bundle-manifest-and-cross-layer-contract.md` (+ EN/ZH mirrors) and `14-ai-development/work-items/AID-2027-421/{manifest.yaml,prompt-v1.md,session-evidence.md}` (6 files total, zero overlap with PR #3350 and PR #3597).

- Rollup PR #3915 P1-01 alignment: synchronized `08-bmcp-protocol/protocol-baseline-bundle-manifest-and-cross-layer-contract.md` (and EN/zh-CN mirrors, `Source revision`, and `manifest.yaml` `blob_sha`) to the authoritative six-field `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`.
