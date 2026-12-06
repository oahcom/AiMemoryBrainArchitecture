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

The three normative contract mirrors contain the region/index/entry-span failure classifications and precedence, including the mutually exclusive `ENTRY_SPAN_INVALID` / `ENTRY_SPAN_LENGTH_MISMATCH` predicates and the independent `ENTRY_BYTES_UNLOCATABLE` trigger. This evidence file records the supplied conversation ID and is referenced by the manifest's `session_evidence` entry.

## Bilingual change manifest

BILINGUAL-MANIFEST: COMPLETE

The work-item manifest schema (`14-ai-development/work-items/work-item-manifest.schema.yaml`, schema version 2) has no `bilingual_manifest` field. This detailed record therefore resides in this `session-evidence.md` artifact, explicitly referenced by `manifest.yaml` as `session_evidence_ref` and `documentation.relationship: evidence`.

Policy mapping: GOV-DOC-001 §2.1 lines 52-56 requires stable identifiers, decision status, open issues, evidence references, exact source revision, reciprocal links, and a bilingual change manifest before completion. §3 lines 83-89 requires compatible document versions, semantic/normative parity, status parity, reciprocal links and exact source revision. §4 lines 99-106 requires paired-document list, source revision, version information, terminology/status parity and link/diagram validation. §7 lines 141-147 requires both linked language versions, bilingual reviewer confirmation, exact identifiers, matching open items/status, checked links/tables/diagrams/examples, and recorded source revision/review evidence.

`source_revision`: `6b938783f51ec470e422b473fb9f85bcf51afae3` (frozen inventory snapshot; all six SHA-256 values below are computed from the exact file bytes at this commit). This inventory makes no assertion that the documents were unchanged before this snapshot. For this correction, the six specification files are required to remain byte-identical across the explicitly bounded interval `6b938783f51ec470e422b473fb9f85bcf51afae3` → this evidence-correction commit; their Git blob SHAs are checked before and after the correction.

| Canonical source | English counterpart | Chinese counterpart | document_version (SHA-256 of exact file bytes) |
|---|---|---|---|
| `07-agent-integration/applied-evidence-contract.md` | `docs/en/07-agent-integration/applied-evidence-contract.md` | `docs/zh-CN/07-agent-integration/applied-evidence-contract.md` | source `347f841d788600b806825ae33241df0192542e4082cce17bd30aa46c4c9caf97`; EN `d53481d7505f1627d0f720ebcb8a3c2e3ea992c19f515c2de95ea1edfffa045e`; ZH `8e0e4eb9ff5ba0e0ec2812cd331359365abc03f6eb3bb111b34a19729449e3e7` |
| `07-agent-integration/inference-boundary-model.md` | `docs/en/07-agent-integration/inference-boundary-model.md` | `docs/zh-CN/07-agent-integration/inference-boundary-model.md` | source `5e5fb365ac632f3b7e2e66a57604cb474382f780fb08fcf444146bae6018c363`; EN `bce1fb3038e2d9a1f62ad3f99b731cd437b58f1e07396ca10879e8e73897c053`; ZH `a10317705531baa169e67d6c8d3b98c83e6ffcaa30f50ac0ab48904b59822fce` |

Implementing-session self-review record (2026-12-06T11:05:04Z): implementing session `6b150e60-0700-83e8-8f95-9b71abed31f8` inspected all six exact files at `source_revision`, including document metadata, counterpart paths, Applied Evidence entry-span classifications, Inference Boundary Model §6 Applied-attestation fields and boundaries, status tokens, stable identifiers, and reciprocal links. Results: counterpart existence PASS; semantic parity PASS; identifier parity PASS; status parity PASS; reciprocal-link check PASS; six-file SHA-256 inventory PASS. The original mechanical checks were run against the then-current source revision. This paragraph records only the implementing-session self-review. It is distinct from the independent bilingual attestation immediately below; the two evidence classes are not interchangeable. `BILINGUAL-MANIFEST: COMPLETE` describes completion of the six-file inventory and bilingual review record, not Owner acceptance or whole-PR approval.

Claim registration is separate from independent review. Claim ref: `refs/heads/aid-claims/AID-2027-057` @ `193a33baa360995269d014201f11a0e694b8b8e7`; `CLAIMED` ledger projection: `refs/heads/work-item-claims` @ `4af5d776fbd540ae3f02f6b84b7930822ea2bbdd`, ledger row bound to PR `2848`. These claim references prove registration only; they are not review evidence. The manifest review references are the immutable reviewed-head commit and PR #2848. The independently supplied bilingual attestation is recorded below as context, not as a substitute for the Review Contract's permitted exact-head evidence. The INDEX current-evidence cell records claim registration separately from reviewer/acceptance state.

## Review-scope boundary and implementation status

The independent verdict recorded below is **PASS for bilingual parity only** across the six blob-pinned specification files and the five listed parity dimensions. It is not a Work Item-wide independent review, PR-wide review, architecture approval, or Owner acceptance. Accordingly, `manifest.yaml` records `review.status: PENDING`; its `reviewer_identity` identifies the supplied reviewer session, while `blocker_reason` explicitly limits the PASS to the six-file bilingual parity review. `review.evidence_refs` point to the immutable reviewed-head commit and PR #2848; this session-evidence file is contextual only. No Work Item-wide independent review is recorded. The INDEX review cell uses the same distinction.

The Forget/final-submission serialization clause added in Wave 15 is normative design text only. implementation remains `OPEN / NOT_IMPLEMENTED` (manifest schema token: `NOT_STARTED`); both specification pairs retain `decision_status: Under-Review` and `verification_status: Unverified`. No production consistency, runtime enforcement, or production verification is claimed.

## Independent bilingual review attestation

An independent reviewer from a different account, operating in a cold-start session, reviewed the six specification files at frozen PR head 6fe006f69e81df458918a5604011a0348bb95248 and returned PASS for pairing, semantic parity, identifier parity, status parity, and reciprocal-link parity. This attestation is limited to bilingual parity across these six files only; it is not a Work Item-wide independent review, PR-wide review, architecture approval, or Owner acceptance.

The reviewer identity, reviewed head, six blob SHAs, verdict, and artifact hashes below are recorded as supplied with the independent attestation. The six Git blob SHAs were independently checked against git ls-tree at the reviewed head and matched exactly.

reviewer_identity: "conversation:6b155c8a-0d18-83ee-af77-0dc090c304d1 (independent reviewer, different account, cold-start session)"
reviewed_pr_head_at_review: "6fe006f69e81df458918a5604011a0348bb95248"
reviewed_spec_blobs:
  - path: "07-agent-integration/applied-evidence-contract.md"
    git_blob_sha1: "f313c9f1c4e1cc906e659aa135664b11330ac82c"
  - path: "07-agent-integration/inference-boundary-model.md"
    git_blob_sha1: "a6e661684656bbb820b68591203d206914283435"
  - path: "docs/en/07-agent-integration/applied-evidence-contract.md"
    git_blob_sha1: "83f52b1b36639c669ef2a9a6918567a0e64ccdd2"
  - path: "docs/en/07-agent-integration/inference-boundary-model.md"
    git_blob_sha1: "c38aa54fff00a29eb210fd0ceef9f40d192d51a5"
  - path: "docs/zh-CN/07-agent-integration/applied-evidence-contract.md"
    git_blob_sha1: "400c23cdc874ba2e43c46a3dbdd35baff67be67b"
  - path: "docs/zh-CN/07-agent-integration/inference-boundary-model.md"
    git_blob_sha1: "ae034ded3b2882b5f70fc53cb4a86df5d3256e51"
verdict: PASS
reviewed_items:
  - pairing across the six files
  - semantic parity across the six files
  - identifier parity across the six files
  - status parity across the six files
  - reciprocal-link parity across the six files
reply_sha256: "602be482163c850528d690018c5ddb1638af0b602074a9de778e8e77dab486fe"
reply_sha256_status: EXTERNALLY_SUPPLIED
prompt_sha256: "1723c9bf6eb38b95918f55929a9e298e548b593ce9de1c40fa3a31801c199566"
prompt_sha256_status: EXTERNALLY_SUPPLIED

The two SHA-256 values above remain EXTERNALLY_SUPPLIED: the original prompt and reply byte streams were not provided in this operator workspace and have not been independently recomputed. Exact recomputation procedure: obtain the original prompt and reply exports from the originating reviewer session without editing, rewrapping, or newline-normalizing; save their exact byte streams as reviewer-prompt.bin and reviewer-reply.bin; run sha256sum reviewer-prompt.bin reviewer-reply.bin; compare the output byte-for-byte with prompt_sha256 and reply_sha256 above. Resolve any export transformation against the original byte streams before claiming a match.

The reviewed spec blobs were verified at the reviewed head with git ls-tree 6fe006f69e81df458918a5604011a0348bb95248 -- <six paths>. The output matched all six reviewed_spec_blobs values above. This is a Git object identity check, not recomputation of the external artifact hashes.
