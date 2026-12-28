---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/replay-parity-pr-4218-20261228.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/replay-parity-pr-4218-20261228.md"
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
        - "14-ai-development/reports/replay-parity-pr-4218-20261228.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-28"
      last_verification_note: "Chained combine replay record for PRs #3977 and #4218: AID-2027-1068 work-item files are absent on main and merge cleanly from the chained combine group."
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
    canonical_scope: "Chained combine replay verification record for PRs #3977 and #4218 against origin/main."
    canonical_scope_id: "ai-development/replay-parity-pr-4218-20261228"
    canonical_scope_keywords:
      - "replay-parity"
      - "pr-4218"
      - "release-2026-12-28"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# Chained Combine Replay Record - PRs #3977 / #4218 (2026-12-28)

- **Source Commits**:
  - PR `#3977` (`1b90a7302cc674ace173ab3924290730d9c3bff1`, parent `4d1fdeac6dbbaf5582aeca8c3da6cb07528c2133`)
  - PR `#4218` (`486d7fb689779191e65fa43c69ae5d17e17d3302`, parent `32065907a625b448b989c163db7edbc05e34eee0`)
- **Target Main Baseline**: `origin/main` (`557d1ed4f17c56a993722c3954a088a8f7f6d6ca`)
- **Release Baseline**: `release/2026-12-28` (`0c130bd062746690b8c3f95b6c992508071657be`)
- **Combine Declaration**:
  - `Aimba-Combine-With-Commit: 1b90a7302cc674ace173ab3924290730d9c3bff1`
  - `Aimba-Combine-With-Commit: 486d7fb689779191e65fa43c69ae5d17e17d3302`

## Verified Facts

- Both source commits are reachable on `origin/release/2026-12-28` (`git merge-base --is-ancestor` exits `0`) and are not landed by SHA on `origin/main` (exits `1`).
- `#3977` adds the four AID-2027-1068 work-item files (`manifest.yaml`, `prompt-v1.md`, `prompt-v2.md`, `session-evidence.md`); its six telemetry document changes already match the current `origin/main` blobs.
- `#4218` refreshes the AID-2027-1068 `manifest.yaml` `base_branch` and `base_commit_sha` pins to `release/2026-12-14`.
- `origin/main` has no `14-ai-development/work-items/AID-2027-1068/` directory at the baseline; the chained combine group `[#3977, #4218]` adds the four work-item files with the corrected manifest and applies cleanly on main through the release-train combine path.
- The carrier adds only the three `replay-parity-pr-4218-20261228.md` report mirrors under `14-ai-development/reports`, `docs/en/14-ai-development/reports`, and `docs/zh-CN/14-ai-development/reports`; no source, CI, or normative contract files are changed.
