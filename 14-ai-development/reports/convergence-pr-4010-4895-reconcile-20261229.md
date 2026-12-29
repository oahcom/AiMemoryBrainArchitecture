---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-4010-4895-reconcile-20261229.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-4010-4895-reconcile-20261229.md"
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
        - "14-ai-development/reports/convergence-pr-4010-4895-reconcile-20261229.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Follow-up Schema V2 combine reconciliation for PR #4010 (4e5c18d1bb47aa31ada2279ea08dd5410911709d) and prior combiner PR #4895 (f5e193ff9e2f24ec1a1ecd93ac1901fb8c77a073) against origin/main (0ddc325d3376): all 5 conflicted 02-domain-model paths match origin/main byte-for-byte on release/2026-12-29 with 0 business edits and 0 crates changes."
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
    canonical_scope: "Follow-up combine replay parity reconciliation for PR #4010 + PR #4895 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-4010-4895-reconcile-20261229"
    canonical_scope_keywords:
      - "convergence-verification"
      - "issue-1866"
      - "pr-4010"
      - "pr-4895"
      - "release-2026-12-29"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Combine Replay Parity Reconciliation — PR #4010 + PR #4895 (Issue #1866)

- **Open Tracking Issue**: `#1866`
- **Combined Target Commit**: PR `#4010` (`4e5c18d1bb47aa31ada2279ea08dd5410911709d`)
- **Prior Combiner Commit**: PR `#4895` (`f5e193ff9e2f24ec1a1ecd93ac1901fb8c77a073`, merged on `release/2026-12-27`)
- **Target Main Baseline**: `origin/main` (`0ddc325d33760f9c863a07938922958ec06d9444`)
- **Target Release Branch**: `release/2026-12-29` (`e9daece63d09f409519829e12d09fd2d702a0ab2`)

## Root Cause & Parity Verification

- **Why `#4010` + `#4895` Failed `combine_with_commit_head_conflict`**: `#4895` was merged on `release/2026-12-27` when `docs/en/02-domain-model/relationships-and-provenance.md` (`2bcde391a6`) and `docs/zh-CN/02-domain-model/relationships-and-provenance.md` (`9378621de1`) predated subsequent updates that have since landed identically on both `origin/main` and `origin/release/2026-12-29`. Because `_try_parity_aligned_merge` checks `(mode, blob_oid)` parity between `origin/main` and the latest verified combiner commit (`last_sha`), `#4895` failed parity on those 2 paths.
- **Current Parity on `origin/release/2026-12-29`**: All `5` conflicted `02-domain-model` paths (`02-domain-model/core-entities.md` `97846eb1e2`, `docs/en/02-domain-model/core-entities.md` `68e0c48f64`, `docs/zh-CN/02-domain-model/core-entities.md` `d201eb3ede`, `docs/en/02-domain-model/relationships-and-provenance.md` `f5a8f80abb`, and `docs/zh-CN/02-domain-model/relationships-and-provenance.md` `00b7b43d20`) already have exact `(mode, blob_oid)` parity between `origin/main` and `origin/release/2026-12-29`.
- **Scope**: Adds `3` pure-LF trilingual reconciliation report files only (`0` business-document edits, `0` `crates/**` changes).
