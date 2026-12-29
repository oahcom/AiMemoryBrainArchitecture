---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-4042-no-issue.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-4042-no-issue.md"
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
        - "14-ai-development/reports/convergence-pr-4042-no-issue.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Explicit-parent replay for PR #4042 onto main 35c6b43491: 5 conflicts (3/5 exact main/release parity), 4 merge-back paths aligned to release, final replay and merge-back clean; 104 targeted tests passed."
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
    canonical_scope: "Conflict-resolved combine replay verification record for PR #4042 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-4042-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4042"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #4042

- **目标历史 PR**：`#4042`（`8bd3c5d363bf5ae6ae7a27505b407592f3b72fbe`）——`fix(ci): use merge-base for manifest ownership diff and wire GITHUB_TOKEN in PR-Issue lifecycle validation`
- **对应证明 PR**：`#4624`（已合并）
- **关联 Issue**：`NONE`（原 PR 标记为 `no-issue-required`；详见历史证明记录）
- **Track 分类**：`cherry_pick_conflict_after_main_hotfix`
- **核验基线**：`origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`；`origin/release/2026-12-29` @ `1c03425c2fdd65b71c10414f4dd5c52feff49e5e`
- **源提交父提交**：`df3c79e317923c0870084dc8c824b2e7fabfb4f9`
- **直接 cherry-pick**：退出码 `1`；5 个冲突路径：`.github/workflows/pr-gate.yml`、`scripts/ci/check_work_item_uniqueness.py`、`scripts/ci/run_pr_gate_segments_456.sh`、`scripts/ci/work_item_claim_refs.py`、`scripts/ci/work_item_uniqueness_core.py`。
- **冲突路径比较**：main 与 release 在 `5` 个路径中有 `3` 个 `(mode, blob)` 完全一致。两个不一致路径是 `pr-gate.yml` 与 `run_pr_gate_segments_456.sh`，保留当前 main 版本；三个 work-item helper 模块已由 main 后续版本承载。
- **增量回合合并**：main 侧合成树初次回合时，4 个路径发生冲突：`14-ai-development/work-items/AID-2027-1205/manifest.yaml`、`14-ai-development/work-items/AID-2027-1205/prompt-v1.md`、`14-ai-development/work-items/AID-2027-1205/session-evidence.md`、`scripts/ci/test_work_item_manifest_ownership.py`。为保留 release 后续更新，将这 4 个路径对齐到当前 release blob。最终回合合并冲突数为 `0`；回合树：`17678e3a1303bdec52195769174778e3fe9bc3e6`。
- **main 侧合并净差异**：合成提交 `1df9a950a512b1bc708f6f92f9c040e77a87cadb`，树 `b8831d7b2f03079d535125d86859bb640c8ba16f`；5 个文件，新增 `499` 行、删除 `0` 行：`.github/workflows/document-management.yml`、3 个 `AID-2027-1205` work-item 记录，以及 `scripts/ci/test_work_item_manifest_ownership.py`。
- **回放核验**：`git diff origin/main <synthetic-commit> | git apply --check --index` 成功；实际应用后的树与 `b8831d7b2f03079d535125d86859bb640c8ba16f` 完全一致。未使用冲突标记或绕过手段。
- **定向测试**：`test_work_item_manifest_ownership.py` 通过 16 项；`scripts.ci.test_work_item_uniqueness` 通过 88 项。
- **承载 PR 范围**：本协调 PR 仅新增本三语核验记录。上述 main 侧合成净差异是回放证据，不是承载 PR 分支中的生产代码修改。
