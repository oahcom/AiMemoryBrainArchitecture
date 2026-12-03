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

# AID-2027-006 session evidence

## Session

- Implementing session: `9router-hermes-subagent`, spawned as a subagent of the
  coordinator session for lane `lane-gov/docmeta4`.
- Working tree: `D:\code\_aimb_gd`, a git worktree of
  `oahcom/AiMemoryBrainArchitecture` on branch `lane-gov/docmeta4`, cut from
  `origin/main` 35ad6257554d2e1903fec8ce64613b2f1547eb3d.
- Prompt executed: `14-ai-development/work-items/AID-2027-006/prompt-v1.md`,
  SHA-256 `7aa6efa884752028db7c0a2c6bc34b3db3402cb4a10de62a9de6cafcd8eba986`,
  2436 bytes, git blob `215621c8c0c184d256ea2c45ca39edbc4d13997c`.

## What was measured first

The whole-tree run of `scripts/check_document_management.py` on the untouched
branch head reported exactly 21 findings: 20 under DM-10 (ten governed documents,
two findings each) and one under DM-14. The incremental results therefore could
not be read from the truncated CI excerpt; the local whole-tree run is the
authority used here.

The ten DM-10 documents are the four normative roots
(`01-system-architecture/forget-fence-and-completion-contract.md`,
`03-memory-brain/forget-fence-operation-and-publication-gate.md`,
`06-memory-context/README.md`, `09-security-governance/README.md`) plus their
`docs/en/` and `docs/zh-CN/` mirrors, except `03-memory-brain`, which has no
mirror. For every one of them the recorded `approved_version` content hash and
the hash of the current body were compared before any edit; all ten differed.

## What was changed

- DM-10, status fields only, in the ten files: `lifecycle.modification_status`
  `Modified` -> `Pending-Reapproval`, and
  `lifecycle.approval.approval_applicability` `Applicable-To-Current-Version` ->
  `Not-Applicable-To-Current-Version`. Bodies, `approved_version` values,
  `decision_status`, `decision_date` and every other field are byte-identical.
- DM-14, registry only: `scripts/check_document_management.py --pin` re-pinned
  both measured scopes; the only byte change is three lines appended to the
  `baseline:` list of `categorized_scopes.historical-archive`
  (`14-ai-development/work-items/AID-2026-970/{evidence,prompt-v1,session-evidence}.md`).
  No removed line, no `include`/`exclude` change, no allowlist entry.

## Limits

Exact-Head CI, independent review and Owner acceptance are not asserted by this
record. The checker self-test was run locally on a Windows host: the suite
reports 413 executed and 1 registered skip, and its aggregate assertion expects
415 counted cases, which is a Linux-only count. The pristine `origin/main` tree
produces the same local result, so the local aggregate mismatch is a platform
artifact and not an effect of this change; the Ubuntu CI job is the authority for
that step.
