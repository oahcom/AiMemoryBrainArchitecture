---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-3987-issue-3249.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-3987-issue-3249.md"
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
        - "14-ai-development/reports/convergence-pr-3987-issue-3249.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "3-way semantic reconciliation for PR #3987 (2795077c5ffb) onto release/2026-12-29: verified is_ancestor_of_rel=True and retained complete release-side MC-DEDUP-001 supersession and .governance/supersession-index.json entries; 0 regressions to origin/main."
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
    canonical_scope: "3-way semantic convergence verification record for PR #3987 (Issue #3249 / #3250) on release/2026-12-29."
    canonical_scope_id: "ai-development/convergence-pr-3987-issue-3249-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3987"
      - "issue-3249"
      - "release-2026-12-29"
      - "mc-dedup-001"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Convergence Verification Record: PR #3987 (Issues #3249, #3250)

- **Target Historical PR**: `#3987` (`2795077c5ffb4204cd02807d8f69c19d49985461`) — `docs(arch): Track 2 00-05 core architecture contract convergence (#3249, #3250, DM-14, slimming ledger)`
- **Related issue(s)**: `#3249`, `#3250`
- **Track classification**: `cherry_pick_conflict_after_main_hotfix`
- **Verification baseline**: `origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`; `origin/release/2026-12-29` @ `581c0aedec106ed79f073c2f8a256d673cc77664`
- **Source parent**: `7c02f848cdda76d759d0e41b3922b55edf4e0f8f`
- **Ancestry status**: `is_ancestor_of_rel=True`, `is_ancestor_of_main=False`

## 3-Way Semantic Reconciliation Findings

1. **Direct Replay Conflict Analysis**:
   - Replaying `7c02f848cdda..2795077c5ffb` directly onto `origin/main` hits conflicts on `.governance/supersession-index.json`, `04-memory-compiler/decision-change-log*.md`, `docs/{en,zh-CN}/02-domain-model/domain-model-overview.md`, `docs/{en,zh-CN}/05-memory-runtime/index-healing-authority-refresh-and-bounded-cutover-contract.md`, and `modify/delete` conflicts on `04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md` (and EN/zh-CN mirrors, absent on `origin/main`).
   - `12` of the `30` touched paths differ between `origin/release/2026-12-29` and `origin/main` (including `3` `AID-2027-1076` work-item files absent on `origin/main`).
2. **Release-Side Supersession & Index State Preserved (No Regression)**:
   - `.governance/supersession-index.json`: `origin/release/2026-12-29` carries the 3 additional supersession mappings (`02-domain-model/phase-2-domain-extension.zh-CN.md`, `04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md`, `04-memory-compiler/phase-1-event-store-contract-zh-CN.md`) matching the landed `MC-DEDUP-001` convergence.
   - `04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md` (and EN/zh-CN mirrors): retains `decision_status: Under-Review` and the explicit `supersedes` link to `compiler-deduplication-ssot-and-partition-isolation-contract.md` (`effective_date: 2026-12-12`).
   - `04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md` (and EN/zh-CN mirrors): retained intact on `origin/release/2026-12-29` as the superseded historical target referenced by `MC-DEDUP-001` and `.governance/supersession-index.json`.
3. **Owner Rejection / Gate Check**:
   - `ori=False`, `0` `CHANGES_REQUESTED` reviews, `0` unresolved owner-reject comments.
   - Scope: pure documentation convergence record (`0` `crates/**`, `0` production code edits).
