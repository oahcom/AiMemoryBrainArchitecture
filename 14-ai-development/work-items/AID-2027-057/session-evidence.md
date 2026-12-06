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

`source_revision`: `64c75a0465531256c624005fc22817a17280af4d` (40-hex Git commit at which the six source files were read and hashed; no document content changed after that revision in this evidence-only round).

| Canonical source | English counterpart | Chinese counterpart | document_version (SHA-256 of exact file bytes) |
|---|---|---|---|
| `07-agent-integration/applied-evidence-contract.md` | `docs/en/07-agent-integration/applied-evidence-contract.md` | `docs/zh-CN/07-agent-integration/applied-evidence-contract.md` | source `347f841d788600b806825ae33241df0192542e4082cce17bd30aa46c4c9caf97`; EN `d53481d7505f1627d0f720ebcb8a3c2e3ea992c19f515c2de95ea1edfffa045e`; ZH `ad739614081628193d4e6aa852ea15beda6ab25223e61796a112676bc065150d` |
| `07-agent-integration/inference-boundary-model.md` | `docs/en/07-agent-integration/inference-boundary-model.md` | `docs/zh-CN/07-agent-integration/inference-boundary-model.md` | source `5e5fb365ac632f3b7e2e66a57604cb474382f780fb08fcf444146bae6018c363`; EN `bce1fb3038e2d9a1f62ad3f99b731cd437b58f1e07396ca10879e8e73897c053`; ZH `a10317705531baa169e67d6c8d3b98c83e6ffcaa30f50ac0ab48904b59822fce` |

Bilingual review record (2026-12-06T11:05:04Z): reviewer `ChatGPT GPT-6`, implementing session `6b150e60-0700-83e8-8f95-9b71abed31f8`, performed an authoring-session self-review by inspecting all six exact files at `source_revision`, including document metadata, counterpart paths, the Applied Evidence entry-span classifications, the Inference Boundary Model §6 Applied-attestation fields and boundaries, status tokens, stable identifiers, and reciprocal links; SHA-256 was recorded for every file. Results: counterpart existence PASS; semantic parity PASS (same requirements, caveats, boundaries and code predicates); identifier parity PASS (stable filenames, enum/error codes and field names unchanged); status parity PASS (Under-Review / Unverified / OPEN boundaries retained in both mirrors); reciprocal-link check PASS; six-file SHA-256 inventory PASS. Mechanical command: `BASE_SHA=40afc35eb83761aa0f64dac893198bb064542a49 HEAD_SHA=64c75a0465531256c624005fc22817a17280af4d PR_BODY="$(gh pr view 2848 --repo oahcom/AiMemoryBrainArchitecture --json body --jq .body)" python3 scripts/check_bilingual_docs.py` — exit `0`; `python3 scripts/ci/check_line_endings.py` — exit `0`; `git diff --check` — exit `0`. This is an implementing-session self-review, not an independent reviewer attestation. SMC lookup of the Round-7 reviewer session returned `SESSION_OWNERSHIP_UNKNOWN`; no independent reviewer identity or independent review is claimed. Therefore policy §7.2's independent bilingual-review confirmation remains `PENDING`; `BILINGUAL-MANIFEST: COMPLETE` means the six-file inventory and author self-check record are complete, not that independent review or Owner acceptance is granted.

Claim registration is separate from independent review. Claim ref: `refs/heads/aid-claims/AID-2027-057` @ `193a33baa360995269d014201f11a0e694b8b8e7`; `CLAIMED` ledger projection: `refs/heads/work-item-claims` @ `4af5d776fbd540ae3f02f6b84b7930822ea2bbdd`, ledger row bound to PR `2848`. `review.evidence_refs: []` is intentionally retained because no independent review artifact exists; the claim ref is not a review artifact and must not be misrepresented as one. The INDEX current-evidence cell records claim registration separately from reviewer/acceptance state.

## Independent bilingual review attestation

An independent reviewer from a different account, operating in a cold-start session, reviewed the six bilingual specification files listed below at the exact frozen head `48cbaafbfe143e793850fc841ac6a213174ade40`. The reviewer returned `PASS` for pairing, semantic parity, identifier parity, status parity, and reciprocal-link parity. This attestation is limited to those six files and those five bilingual checks; it does not assert that the whole PR review is complete, that GOV-DOC-001 approval is complete, or that Owner acceptance has been granted.

```yaml
reviewer_identity: "conversation:6b154a0b-3210-83ec-bc86-f93d385f469c (independent reviewer session, account acct3)"
reviewed_head: "48cbaafbfe143e793850fc841ac6a213174ade40"
verdict: PASS
reviewed_items:
  - pairing across the six files
  - semantic parity across the six files
  - identifier parity across the six files
  - status parity across the six files
  - reciprocal-link parity across the six files
reply_sha256: "814505ee22726995f66cbee7ebaae2e87f21fc0427189676fd8099a122612ba0"
prompt_sha256: "d848e86cabbbf15125c8e18979d2faa28c7f445b25b385faf45e5ff2488cee15"
```

Reviewed files:
- `07-agent-integration/applied-evidence-contract.md`
- `docs/en/07-agent-integration/applied-evidence-contract.md`
- `docs/zh-CN/07-agent-integration/applied-evidence-contract.md`
- `07-agent-integration/inference-boundary-model.md`
- `docs/en/07-agent-integration/inference-boundary-model.md`
- `docs/zh-CN/07-agent-integration/inference-boundary-model.md`

The reviewer identity, account designation, frozen head, verdict, and artifact hashes above are recorded as supplied with the independent attestation. The reply and prompt artifacts were not available in this operator workspace for independent byte-level hash recomputation; the hashes are therefore provenance values, not locally recalculated values. An SMC deliverability lookup for the supplied reviewer conversation returned `SESSION_OWNERSHIP_UNKNOWN`; this operator does not claim independent SMC verification of that session's ownership.
