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
      last_verified_date: "2026-12-06"
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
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

# AID-2027-057 Session Evidence — PR #2848 Applied Evidence Contract

## Session role / use case

Register the documentation-only Applied Evidence contract review correction for PR #2848 and its traceability to Issue #1871. The contract now defines exhaustive, ordered failure classifications for logical-region spans, fragment/entry indices, entry-span field presence and type, checked arithmetic overflow, bounds, declared-length consistency, rendered-byte counts, and byte equality in the canonical contract and both language mirrors. This work item does not claim runtime implementation.

conversation:6b150e60-0700-83e8-8f95-9b71abed31f8
implementing_ai_session: 6b150e60-0700-83e8-8f95-9b71abed31f8

## Actual AI input

The Owner explicitly assigned AID-2027-057 and authorized creation of its three work-item files and one INDEX row on the PR branch, plus execution of the repository's `scripts/ci/claim_work_item.py` to create the dedicated immutable claim ref and project it to `refs/heads/work-item-claims`. The Owner required PR #2848 binding, Issue #1871 traceability, the exact conversation identifier above, and real Session Evidence validation. The complete prompt, including the P0 tool reminder, is captured in `prompt-v1.md`; its SHA-256 and byte count are pinned in `manifest.yaml`.

## AI-visible output

The assistant inspected `ALL_TOOLS`, used GitHub MCP to read PR #2848 and verify its branch, used RMC on `vm-43-ubuntu` to inspect the repository and the actual claim/session validators, and used SMC to query session availability. SMC returned `SESSION_OWNERSHIP_UNKNOWN` for the supplied conversation UUID; the repository's `check_session_identity.py` accepts UUID v4/v8 syntax and does not query SMC. This distinction is retained rather than claiming SMC ownership.

The three normative contract mirrors already contain the independent `INVALID_REGION_SPAN` trigger definition and precedence. This evidence file records the supplied conversation ID and is referenced by the manifest's `session_evidence` entry.

## Bilingual change manifest

BILINGUAL-MANIFEST: COMPLETE

The work-item manifest schema (`14-ai-development/work-items/work-item-manifest.schema.yaml`, schema version 2) defines required top-level keys and does not define a `bilingual_manifest` field. To avoid adding an unrecognized manifest key, this auditable manifest is recorded here in the `session-evidence.md` file, which is an explicitly referenced evidence artifact in the manifest.

Policy basis: `00-governance/bilingual-documentation-policy.md:56` requires a bilingual change manifest and counterpart/semantic/identifier/status/link verification before completion; `:77` repeats that requirement in Chinese; `:83-90` defines semantic, identifier, status, reciprocal-link and exact-source-revision parity; `:99-108` requires both languages, paired-document list, source revision/version, terminology/status checks, and rejects one-language semantic changes.

| Canonical source | English counterpart | Chinese counterpart | Verification scope |
|---|---|---|---|
| `07-agent-integration/applied-evidence-contract.md` | `docs/en/07-agent-integration/applied-evidence-contract.md` | `docs/zh-CN/07-agent-integration/applied-evidence-contract.md` | counterpart existence; failure-code semantic parity; stable code/field identifier parity; status/authority parity; reciprocal links |
| `07-agent-integration/inference-boundary-model.md` | `docs/en/07-agent-integration/inference-boundary-model.md` | `docs/zh-CN/07-agent-integration/inference-boundary-model.md` | counterpart existence; Applied boundary semantic parity; stable code/field identifier parity; status/authority parity; reciprocal links |

The three locations in each row are the six-file, two-document bilingual change set. The contract's canonical, English, and Chinese files are updated in the same PR change set. `BILINGUAL-MANIFEST: COMPLETE` records the complete six-file inventory. Checker results are reported with the PR verification results and are not represented as approval or Owner acceptance.
