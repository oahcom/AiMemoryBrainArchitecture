---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: design-specification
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
        - "14-ai-development/work-items/AID-2027-083/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "Issue #2025 Owner Option B non-v1 governance specification (English mirror); pending independent review and approval."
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
    canonical_scope: "Out-of-tree work-item-claims ledger cutover and retirement of in-tree ledger bootstrap (Issue #2025 Owner Option B, English mirror)"
    canonical_scope_id: "ai-development/out-of-tree-claim-ledger-cutover-policy-en"
    canonical_scope_keywords:
      - work-item-claims
      - out-of-tree-ledger
      - issue-2025
      - fail-closed
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Out-of-Tree Work Item Claim Projection Ledger Cutover and In-Tree Bootstrap Retirement Policy (Issue #2025 Owner Option B)

- Source document: [OUT-OF-TREE-CLAIM-LEDGER-CUTOVER-POLICY.md](./OUT-OF-TREE-CLAIM-LEDGER-CUTOVER-POLICY.md)
- Source revision: `09be7bccc88c92d2f7901c3fdb30ed570c1615e1`
- Status: `Draft` / `Unverified` (Issue `#2025` / PR `#3927` / `AID-2027-083`)
- Authority order: Pursuant to ADR-010 and `WORK-ITEM-ID-CLAIM-CONSISTENCY-PROTOCOL-v1.en.md`, `refs/heads/aid-claims/<AID>` (created via HTTP 201 create-only ref creation) is the sole authoritative Work Item ID allocation source; `refs/heads/work-item-claims` and its `work-item-claims.yaml` serve strictly as a read-only projection and historical retention ledger.

## 1. Scope and Owner Option B Governance Objectives

1. Solidify `origin/work-item-claims` as the sole out-of-tree projection ledger source.
2. Formally retire the legacy unused in-tree ledger bootstrap path, eliminating implicit fallback or silent reads from stale in-tree copies.
3. Preserve `WORK-ITEM-ID-CLAIM-CONSISTENCY-PROTOCOL-v1.md` and `WORK-ITEM-ID-CLAIM-CONSISTENCY-PROTOCOL-v1.en.md` intact without rewriting v1 historical text.

## 2. Fail-Closed Validation and Diagnostic Contract

- In authoritative mode, `scripts/ci/check_work_item_uniqueness.py` MUST read the projection ledger exclusively from `origin/work-item-claims` and MUST NOT fall back to an in-tree bootstrap path.
- Whenever `origin/work-item-claims` is unreachable, missing, or unparseable, the validator MUST fail closed immediately with explicit diagnostics rather than passing silently or falling back to an empty ledger.
- Changes across `scripts/ci/check_work_item_uniqueness.py`, `scripts/ci/test_work_item_uniqueness.py`, and `scripts/ci/test_work_item_claims.py` MUST pass all unit tests and all 6 required local repository gates.

## 3. Boundaries and Invariants

- This policy does not modify `crates/**`, `.rs` source files, `14-ai-development/work-items/INDEX.md`, or branch protection rulesets.
- This English mirror maintains 1:1 semantic parity with its Chinese counterpart and pins the exact 40-character Git blob SHA above.
