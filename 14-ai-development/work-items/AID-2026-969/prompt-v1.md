---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Executed prompt snapshot

One request produced this work item. Its binding constraints, verbatim:

- Repository `oahcom/AiMemoryBrainArchitecture`, worktree `D:\code\_aimb_md3`.
- Windows PowerShell, WSL forbidden. `crates/**` is out of scope.
- Goal: land the three GOV-DOC-002 residuals that exist on
  `lane-gov/metadata2` (`7ca2e5c9a9`, `dfbc28553c`) as one pull request against
  `main`, then merge it:
  - `DM-14` scope count inconsistency;
  - `DM-10` dangling `approved_version` on
    `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`;
  - `DM-02` illegal `modification_status` enum value.
- Only those three changes may travel: no registry churn beyond the DM-14 line,
  no other AID manifest, no claim content in the diff.
- Verification: `python -X utf8 scripts\check_document_management.py
  --require-changed <base>` must exit 0, the matching self-tests must be green,
  and `cargo fmt --all -- --check` must exit 0.
- Delivery: register this work as an AID with a create-only claim, push
  `lane-gov/metadata3`, open exactly one pull request, and squash-merge it once
  the required checks are green.
- Acceptance: after the merge, the next `push` run of the
  `GOV-DOC-002 metadata checks` job on `main` must be inspected and its run id
  recorded; if it is still red, the failure text is reported verbatim.
