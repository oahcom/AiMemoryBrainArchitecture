---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/reconcile-3934-3970-offline-witness-lease-2026-12-19.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/reconcile-3934-3970-offline-witness-lease-2026-12-19.md"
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
        - "14-ai-development/reports/reconcile-3934-3970-offline-witness-lease-2026-12-19.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-19"
      last_verification_note: "Verified byte-identical convergence on origin/main and origin/release/2026-12-19 for #3934 and #3970."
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
    canonical_scope: "Merged supersedes reconciliation audit record for #3934 and #3970 on release/2026-12-19."
    canonical_scope_id: "ai-development/reconcile-3934-3970-offline-witness-lease-2026-12-19"
    canonical_scope_keywords:
      - "conflict-reconciliation"
      - "supersedes"
      - "release-train"
      - "release-2026-12-19"
      - "pr-3934"
      - "pr-3970"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Supersedes Reconciliation Audit Record — Merged `#3934` & `#3970` (`release/2026-12-19`)

## 1. Verification Baseline and Same-File Merge Rationale

- Verified in an isolated `/tmp` workspace on `vm-43-ubuntu` against `origin/release/2026-12-19` (`c862553ea3ad53339837afb3aa94e633b6776de3`) and `origin/main` (`b1a7655e65f71af5e8c4ae68e69ef16acb66e988`).
- **Same-file merge rationale**: PR `#3934` (`6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`) and PR `#3970` (`b215d378f9b45cf82b0e633b2b93dbe2ce55b84c`) both modify the exact same trilingual contract set (`10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` and its `docs/en/` and `docs/zh-CN/` mirrors), with `#3970` directly building on `#3934`. They are merged into a single reconciliation PR to prevent same-file conflict chaining.

## 2. Conflict Analysis and Semantic Preservation

- Direct diff between `origin/main` and `origin/release/2026-12-19` across all three contract files is `0` bytes (byte-identical).
- Direct content verification on `origin/main` confirms both PRs' full normative semantics are already landed and preserved alongside subsequent `#4247` (SSOT-6) evolution:
  - `#3934`: `TIER_3_OS_KEYCHAIN_ONLY = 0` ms fail-closed offline lease ceiling.
  - `#3970`: `TIER_1_HW_MONOTONIC_NV = [TO_VALIDATE]` and `TIER_2_HW_KEY_ATTESTED_NO_NV = [TO_VALIDATE]` uncalibrated ceilings (`calibrated Tiers 1–2 only; Tiers 3–4 prohibited`).

## 3. Superseded Commit Inventory

| PR | Superseded SHA | Resolution |
|---|---|---|
| `#3934` | `6981b9e68e08f44008cd4b823d2a2f4e0d14cde4` | 100% landed and byte-identical between `origin/main` and `origin/release/2026-12-19`. |
| `#3970` | `b215d378f9b45cf82b0e633b2b93dbe2ce55b84c` | 100% landed and byte-identical between `origin/main` and `origin/release/2026-12-19`. |

## 4. Scope and Replay Safety

- Adds only this canonical report and its EN/zh-CN mirrors with zero conflicting paths, ensuring clean cherry-pick onto `origin/main`.
