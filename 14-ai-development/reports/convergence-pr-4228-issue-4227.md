---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-4228-issue-4227.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-4228-issue-4227.md"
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
        - "14-ai-development/reports/convergence-pr-4228-issue-4227.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Records historical cherry-pick conflicts and exact main/release blob parity; the original commit is a release ancestor, not a main ancestor. The documentation-only combiner net diff was applied in a detached origin/main worktree with zero conflicts; this does not claim the historical source commit itself replays cleanly."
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
    canonical_scope: "Conflict-aware combine replay record for historical PR #4228 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-4228-issue-4227"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4228"
      - "release-2026-12-29"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# PR #4228 Conflict-Aware Combine Replay Record

## Scope and purpose

- **Historical target PR**: `#4228` — ci(governance): harden hotfix/* lineage anti-smuggling guard and codify §11.2 rules
- **Target commit**: `db375bfcd6bbeaac3171ba372d3a61ec5ec2ac46`
- **Attestation PR**: `#4638` (the 1-to-1 historical attestation carrier)
- **Related issue**: #4227
- **Verified `origin/main` baseline**: `0ddc325d33760f9c863a07938922958ec06d9444`
- **Verified `origin/release/2026-12-29` baseline**: `e9daece63d09f409519829e12d09fd2d702a0ab2`
- **Ancestry**: target commit is an ancestor of the release baseline; it is not an ancestor of the main baseline.

## Direct cherry-pick results

`git cherry-pick --no-commit db375bfcd6bbeaac3171ba372d3a61ec5ec2ac46` failed with conflicts on both tested baselines:

- `origin/main`: 5 unmerged paths.
- `origin/release/2026-12-29`: 5 unmerged paths. Because the target commit is already an ancestor of this release baseline, this is a reapplication onto a descendant whose files have subsequently evolved, not evidence that the commit is absent from release.

The following table records `(mode, blob_oid)` parity for every path conflicted by the direct cherry-pick on `origin/main`. Blob IDs are abbreviated to 12 hex characters; file modes were also checked. `EXACT_MATCH` means both refs have the same mode and blob. `DIFFERENT` means their current file states diverge.

| Conflict path | origin/main blob | origin/release/2026-12-29 blob | Parity |
| --- | --- | --- | --- |
| `.github/workflows/pr-gate.yml` | `295efef524e4` | `a31c3f375dd7` | `DIFFERENT` |
| `14-ai-development/PR-GOVERNANCE-001.md` | `752750d1b246` | `5e58ec7e9c0e` | `DIFFERENT` |
| `scripts/ci/check_pr_base_release_guard.py` | `3cdb6c63a917` | `84b390c81ae0` | `DIFFERENT` |
| `scripts/ci/test_check_pr_base_release_guard.py` | `6b750967612c` | `17e762a885e0` | `DIFFERENT` |
| `scripts/ci/test_check_release_boarding_preflight.py` | `ABSENT` | `f448ef32cec7` | `DIFFERENT` |

**Parity result**: 0/5 conflicted paths are byte-identical between main and release; 5 diverge. No 100% parity or zero-drift claim is made for the historical target commit.

## Reconciliation boundary and replay

This PR is a documentation-only combiner record. Its net diff adds exactly three LF-terminated, trilingual verification records (this file and its EN/zh-CN mirrors); it does not reapply or rewrite the historical source commit. The only replay claim for this PR is the independently tested application of that three-file net diff onto the stated `origin/main` baseline. This does **not** claim that the historical target commit itself cherry-picks cleanly onto main.

- Business / CI / production source edits in this combiner: `0`.
- `crates/**` edits: `0`.
- Historical source commit: unchanged and immutable.

## Combine directive

`Aimba-Combine-With-Commit: db375bfcd6bbeaac3171ba372d3a61ec5ec2ac46`
