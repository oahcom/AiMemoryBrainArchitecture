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

Claim registration is separate from independent review. Claim ref: `refs/heads/aid-claims/AID-2027-057` @ `193a33baa360995269d014201f11a0e694b8b8e7`; `CLAIMED` ledger projection: `refs/heads/work-item-claims` @ `4af5d776fbd540ae3f02f6b84b7930822ea2bbdd`, ledger row bound to PR `2848`. These claim references prove registration only; they are not review evidence. The independent bilingual attestation is separately recorded below and referenced by `manifest.yaml` `review.evidence_refs`. The INDEX current-evidence cell records claim registration separately from reviewer/acceptance state.

## Review-scope boundary and implementation status

The independent verdict recorded below is **PASS for bilingual parity only** across the six blob-pinned specification files and the five listed parity dimensions. It is not a Work Item-wide independent review, PR-wide review, architecture approval, or Owner acceptance. Accordingly, `manifest.yaml` records `review.status: PENDING`; its `reviewer_identity` and `blocker_reason` explicitly limit the PASS to the six-file bilingual parity review. No Work Item-wide independent review is recorded. The INDEX review cell uses the same distinction.

The Forget/final-submission serialization clause added in Wave 15 is normative design text only. implementation remains `OPEN / NOT_IMPLEMENTED` (manifest schema token: `NOT_STARTED`); both specification pairs retain `decision_status: Under-Review` and `verification_status: Unverified`. No production consistency, runtime enforcement, or production verification is claimed.

## Independent bilingual review attestation

An independent reviewer from a different account, operating in a cold-start session, reviewed the six specification-file byte sequences identified by the Git blob SHAs below. The review was performed at PR head `48cbaafbfe143e793850fc841ac6a213174ade40`; the attestation is pinned to the six reviewed blobs rather than to a moving commit. At the current evidence-correction base `73623d25c48a34f9553c7eee95399d5b8919fc8d`, all six paths resolve to the same Git blob SHAs, as shown by the reproducible command output below. The reviewer returned `PASS` for pairing, semantic parity, identifier parity, status parity, and reciprocal-link parity. This attestation is limited to those six files and those five bilingual checks; it does not assert that the whole PR review is complete, that GOV-DOC-001 approval is complete, or that Owner acceptance has been granted.

```yaml
reviewer_identity: "conversation:6b154a0b-3210-83ec-bc86-f93d385f469c (independent reviewer session, account acct3)"
reviewed_pr_head_at_review: "48cbaafbfe143e793850fc841ac6a213174ade40"
reviewed_spec_blobs:
  - path: "07-agent-integration/applied-evidence-contract.md"
    git_blob_sha1: "9ddf52ba388fc47893b7e023ec41baa9f262317a"
  - path: "docs/en/07-agent-integration/applied-evidence-contract.md"
    git_blob_sha1: "74f1e85ddffef57d254e193ab9c08422040716d2"
  - path: "docs/zh-CN/07-agent-integration/applied-evidence-contract.md"
    git_blob_sha1: "86388def2514b78ba286e04b78b4fc32f9ca03dd"
  - path: "07-agent-integration/inference-boundary-model.md"
    git_blob_sha1: "91099b06d94152e3a480a52a1b95919ab3177062"
  - path: "docs/en/07-agent-integration/inference-boundary-model.md"
    git_blob_sha1: "e53d6387b6bdab086035b2e3b4c71947a2d2072f"
  - path: "docs/zh-CN/07-agent-integration/inference-boundary-model.md"
    git_blob_sha1: "8d60ec6efe388e84f1c6007ba10bcc6b84925756"
verdict: PASS
reviewed_items:
  - pairing across the six files
  - semantic parity across the six files
  - identifier parity across the six files
  - status parity across the six files
  - reciprocal-link parity across the six files
reply_sha256: "814505ee22726995f66cbee7ebaae2e87f21fc0427189676fd8099a122612ba0"
reply_sha256_status: EXTERNALLY_SUPPLIED
prompt_sha256: "d848e86cabbbf15125c8e18979d2faa28c7f445b25b385faf45e5ff2488cee15"
prompt_sha256_status: EXTERNALLY_SUPPLIED
```

Current-head blob verification (base HEAD `73623d25c48a34f9553c7eee95399d5b8919fc8d`; Git object format SHA-1). Reproducible command executed in the repository root:

```sh
for f in \
  07-agent-integration/applied-evidence-contract.md \
  docs/en/07-agent-integration/applied-evidence-contract.md \
  docs/zh-CN/07-agent-integration/applied-evidence-contract.md \
  07-agent-integration/inference-boundary-model.md \
  docs/en/07-agent-integration/inference-boundary-model.md \
  docs/zh-CN/07-agent-integration/inference-boundary-model.md
do
  printf '%s ' "$f"
  git cat-file -p "73623d25c48a34f9553c7eee95399d5b8919fc8d:$f" | git hash-object --stdin
done
```

Recorded output:

```text
07-agent-integration/applied-evidence-contract.md 9ddf52ba388fc47893b7e023ec41baa9f262317a
docs/en/07-agent-integration/applied-evidence-contract.md 74f1e85ddffef57d254e193ab9c08422040716d2
docs/zh-CN/07-agent-integration/applied-evidence-contract.md 86388def2514b78ba286e04b78b4fc32f9ca03dd
07-agent-integration/inference-boundary-model.md 91099b06d94152e3a480a52a1b95919ab3177062
docs/en/07-agent-integration/inference-boundary-model.md e53d6387b6bdab086035b2e3b4c71947a2d2072f
docs/zh-CN/07-agent-integration/inference-boundary-model.md 8d60ec6efe388e84f1c6007ba10bcc6b84925756
```

The six output values exactly match `reviewed_spec_blobs`. Thus the reviewed content is unchanged at this recorded current head, even though the PR commit SHA advanced after review. The same command can be rerun against any later head to establish whether the pinned reviewed bytes remain present.
Reviewed files:
- `07-agent-integration/applied-evidence-contract.md`
- `docs/en/07-agent-integration/applied-evidence-contract.md`
- `docs/zh-CN/07-agent-integration/applied-evidence-contract.md`
- `07-agent-integration/inference-boundary-model.md`
- `docs/en/07-agent-integration/inference-boundary-model.md`
- `docs/zh-CN/07-agent-integration/inference-boundary-model.md`

The reviewer identity, account designation, frozen head, verdict, and artifact hashes above are recorded as supplied with the independent attestation. Both hash fields are explicitly `EXTERNALLY_SUPPLIED`: the original reviewer prompt and reply byte streams were not available in this operator workspace, so neither digest has been independently recomputed and neither is represented as verified. Reproduction procedure: obtain the original prompt and reply exports from the originating reviewer session without editing, rewrapping, or newline-normalizing them; save their exact byte streams as `reviewer-prompt.bin` and `reviewer-reply.bin`; run `sha256sum reviewer-prompt.bin reviewer-reply.bin`; compare the resulting digests byte-for-byte with `prompt_sha256` and `reply_sha256` above. Any export transformation must be resolved against the original byte streams before a match is claimed. An SMC deliverability lookup for the supplied reviewer conversation returned `SESSION_OWNERSHIP_UNKNOWN`; this operator does not claim independent SMC verification of that session's ownership. The attestation is limited to the stated six-file bilingual review and does not imply general PR approval.
