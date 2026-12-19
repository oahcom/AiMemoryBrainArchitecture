---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/reconcile-4044-bmcp-fence-scope-key-2026-12-19.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/reconcile-4044-bmcp-fence-scope-key-2026-12-19.md"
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
        - "14-ai-development/reports/reconcile-4044-bmcp-fence-scope-key-2026-12-19.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-19"
      last_verification_note: "Verified byte-identical convergence on origin/main and origin/release/2026-12-19 for #4044."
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
    canonical_scope: "Supersedes reconciliation audit record for #4044 on release/2026-12-19."
    canonical_scope_id: "ai-development/reconcile-4044-bmcp-fence-scope-key-2026-12-19"
    canonical_scope_keywords:
      - "conflict-reconciliation"
      - "supersedes"
      - "release-train"
      - "release-2026-12-19"
      - "pr-4044"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Supersedes Reconciliation Audit Record — `#4044` (`release/2026-12-19`)

## 1. Verification Baseline

- Verified in an isolated `/tmp` workspace on `vm-43-ubuntu` against `origin/release/2026-12-19` (`c862553ea3ad53339837afb3aa94e633b6776de3`) and `origin/main` (`b1a7655e65f71af5e8c4ae68e69ef16acb66e988`).
- Target superseded merge commit: `858b0ca823d97bb715ff71c214cf31b658b41359` (`#4044`, `docs(08-bmcp-protocol): align ForgetFenceCursor 4-tuple across H-RJ-HW-01 contracts`).

## 2. Conflict Analysis and Semantic Preservation

- Direct diff between `origin/main` and `origin/release/2026-12-19` across all four core protocol files (`08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`, `.zh-CN.md`, `-derivation-appendix.md`, `-derivation-appendix.zh-CN.md`) is `0` bytes (byte-identical).
- Direct content verification on `origin/main` confirms all `#4044` semantics are already landed: `ForgetFenceCursor` 4-tuple with canonical `fence_scope_key`, schema and proof binding rules, judgment order step 2, and conformance test vectors `V01–V27` (`V25`, `V26`, `V27`).

## 3. Superseded Commit Inventory

| PR | Superseded SHA | Resolution |
|---|---|---|
| `#4044` | `858b0ca823d97bb715ff71c214cf31b658b41359` | 100% landed and byte-identical between `origin/main` and `origin/release/2026-12-19`. |

## 4. Scope and Replay Safety

- Adds only this canonical report and its EN/zh-CN mirrors with zero conflicting paths, ensuring clean cherry-pick onto `origin/main`.
