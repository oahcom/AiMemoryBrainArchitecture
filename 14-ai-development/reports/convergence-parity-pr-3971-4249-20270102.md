---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-parity-pr-3971-4249-20270102.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-parity-pr-3971-4249-20270102.md"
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
        - "14-ai-development/reports/convergence-parity-pr-3971-4249-20270102.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2027-01-02"
      last_verification_note: "Non-retroactive Schema V2 parity-aligned combine verification for #3971 (57752862f0ec) and #4249 (373399d3805b) onto origin/main (0c6efa519705) from origin/release/2027-01-02 (4731600fd2e4): verified combined final_tree materialization succeeds with 0 unresolved conflicts and 0 net-new errors across all 6 governance/hygiene/pointer/manifest/bilingual gates."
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
    canonical_scope: "Parity-aligned combine replay verification record for #3971 and #4249 onto origin/main within MAX_COMBINE_UNIT_COMMITS=6."
    canonical_scope_id: "ai-development/convergence-parity-pr-3971-4249-20270102"
    canonical_scope_keywords:
      - "convergence-verification"
      - "parity-combine"
      - "pr-3971"
      - "pr-4249"
      - "release-2027-01-02"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Parity-Aligned Combine Carrier Verification Record: #3971 & #4249

- **Overview**: Doc-only parity-aligned combine carrier targeting `release/2027-01-02` (unit size `3 <= MAX_COMBINE_UNIT_COMMITS=6`: `2` target commits + `1` carrier commit) binding historical `cherry_pick_conflict_after_main_hotfix` commits `#3971` (`57752862f0ec8f6a526a3575615e8c2d487c012e`) and `#4249` (`373399d3805bb56cea301a48a1cfb266fa1d0b3f`).
- **Eligibility & Zero-Collision Check**:
  - Both targets are verified `already_replayed=False` under `_find_already_replayed_shas`, `_has_hard_non_convergeable_label == False`, and have `0` overlap with open PRs (`#5305`–`#5309`, `#5198`, `#5114`, `#4959`, `#4958`).
  - Prior historical carriers `#5253` (`e3f52b1c15a0`) and `#5256` (`453e4daa937d`) are already present in `already_replayed_shas` on `origin/main` (`0c6efa519705`), leaving `0` active `Aimba-Combine-With-Commit` trailer collisions on `release/2027-01-02`.
- **Verification Baseline**: `origin/main` @ `0c6efa519705f3e4dcbc4ecadb51871fdfabdb94`, `origin/release/2027-01-02` @ `4731600fd2e43fdeff71b4046ed07e65d8976d81`.
- **Byte-for-Byte Parity Confirmation**:
  - `#3971` (`57752862f0ec8f6a526a3575615e8c2d487c012e`): all `13/13` conflicted paths match `origin/main` byte-for-byte (`main == rel`).
  - `#4249` (`373399d3805bb56cea301a48a1cfb266fa1d0b3f`): all `7/7` conflicted paths match `origin/main` byte-for-byte (`main == rel`).
- **Combined Final-Tree & 6-Gate Verification**: `_compute_combined_final_tree` onto detached `origin/main` succeeds with `err=None`, introducing only the work-item records `AID-2027-1071/*`, `AID-2027-1298/*`, and this trilingual verification report, with `0` net-new errors across `check_owner_governance_traceability.py --baseline`, `check_document_management.py`, `check_repository_hygiene.py`, `check_source_revision_pointers.py --root .`, `check_work_item_manifest_schema.py`, `check_work_item_documentation_links.py`, and `check_bilingual_docs.py`, and `0` merge-back conflicts against `origin/release/2027-01-02`.
- **Carrier Scope**: Trilingual convergence verification record only (`0` normative spec, source code, CI workflow, or `crates/**` changes).

## Combined Historical Commits

1. `#3971` (`57752862f0ec8f6a526a3575615e8c2d487c012e`) — `13/13` conflicted paths parity-aligned with `origin/main`; `already_replayed=False`, `hard_non_conv=False`.
2. `#4249` (`373399d3805bb56cea301a48a1cfb266fa1d0b3f`) — `7/7` conflicted paths parity-aligned with `origin/main`; `already_replayed=False`, `hard_non_conv=False`.
