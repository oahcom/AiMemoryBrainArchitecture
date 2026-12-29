---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-3933.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-3933.md"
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
        - "14-ai-development/reports/convergence-pr-3933.md"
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
    canonical_scope: "Conflict-aware combine replay record for historical PR #3933 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3933"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3933"
      - "release-2026-12-29"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# PR #3933 Conflict-Aware Combine Replay Record

## Scope and purpose

- **Historical target PR**: `#3933` — fix(ci): verify merged release-branch claim ancestry on release/* -> main promotions
- **Target commit**: `56e2a2129c31d237d4409067b85ac2a7c12522dd`
- **Attestation PR**: `#4668` (the 1-to-1 historical attestation carrier)
- **Related issue**: NONE (no linked issue in the historical PR)
- **Verified `origin/main` baseline**: `0ddc325d33760f9c863a07938922958ec06d9444`
- **Verified `origin/release/2026-12-29` baseline**: `e9daece63d09f409519829e12d09fd2d702a0ab2`
- **Ancestry**: target commit is an ancestor of the release baseline; it is not an ancestor of the main baseline.

## Direct cherry-pick results

`git cherry-pick --no-commit 56e2a2129c31d237d4409067b85ac2a7c12522dd` failed with conflicts on both tested baselines:

- `origin/main`: 7 unmerged paths.
- `origin/release/2026-12-29`: 12 unmerged paths. Because the target commit is already an ancestor of this release baseline, this is a reapplication onto a descendant whose files have subsequently evolved, not evidence that the commit is absent from release.

The following table records `(mode, blob_oid)` parity for every path conflicted by the direct cherry-pick on `origin/main`. Blob IDs are abbreviated to 12 hex characters; file modes were also checked. `EXACT_MATCH` means both refs have the same mode and blob. `DIFFERENT` means their current file states diverge.

| Conflict path | origin/main blob | origin/release/2026-12-29 blob | Parity |
| --- | --- | --- | --- |
| `.github/workflows/document-management.yml` | `7e36e79fae86` | `47319a9a8cea` | `DIFFERENT` |
| `scripts/ci/check_work_item_claims.py` | `1328507d7329` | `2449da02aaa0` | `DIFFERENT` |
| `scripts/ci/check_work_item_uniqueness.py` | `abfbac1b813e` | `abfbac1b813e` | `EXACT_MATCH` |
| `scripts/ci/test_work_item_uniqueness.py` | `ce6f91e74899` | `e5dd56c834b9` | `DIFFERENT` |
| `scripts/ci/test_work_item_uniqueness_baselines.py` | `83ef4ab3d9d2` | `83ef4ab3d9d2` | `EXACT_MATCH` |
| `scripts/ci/test_work_item_uniqueness_ownership.py` | `b8bb03aa6266` | `847d4d7b57cd` | `DIFFERENT` |
| `scripts/ci/work_item_uniqueness_ledger_mixins.py` | `09d1c58a12f7` | `09d1c58a12f7` | `EXACT_MATCH` |

**Parity result**: 3/7 conflicted paths are byte-identical between main and release; 4 diverge. No 100% parity or zero-drift claim is made for the historical target commit.

## Reconciliation boundary and replay

This PR is a documentation-only combiner record. Its net diff adds exactly three LF-terminated, trilingual verification records (this file and its EN/zh-CN mirrors); it does not reapply or rewrite the historical source commit. The only replay claim for this PR is the independently tested application of that three-file net diff onto the stated `origin/main` baseline. This does **not** claim that the historical target commit itself cherry-picks cleanly onto main.

- Business / CI / production source edits in this combiner: `0`.
- `crates/**` edits: `0`.
- Historical source commit: unchanged and immutable.

## Combine directive

`Aimba-Combine-With-Commit: 56e2a2129c31d237d4409067b85ac2a7c12522dd`
