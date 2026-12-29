---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-3927-issue-2025.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-3927-issue-2025.md"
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
        - "14-ai-development/reports/convergence-pr-3927-issue-2025.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Explicit-parent replay for PR #3927 onto main 35c6b43491: 7 conflicts (4/7 exact main/release parity), 1 merge-back path aligned to release, final replay and merge-back clean; 130 targeted tests passed."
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
    canonical_scope: "Conflict-resolved combine replay verification record for PR #3927 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3927-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3927"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #3927

- **目标历史 PR**：`#3927`（`742d5c3ed4de7c02f1e0f6dc4baa8f97124ae360`）——`chore(ci): retire in-tree ledger bootstrap and solidify origin/work-item-claims (#2025)`
- **对应证明 PR**：`#4666`（已合并）
- **关联 Issue**：`#2025`
- **Track 分类**：`cherry_pick_conflict_after_main_hotfix`
- **核验基线**：`origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`；`origin/release/2026-12-29` @ `581c0aedec106ed79f073c2f8a256d673cc77664`
- **源提交父提交**：`f5fb9444fe9b1b80b78c75b23f25af98ad74dd4a`
- **直接 cherry-pick**：退出码 `1`；7 个冲突路径：`.github/workflows/ci-docs-protocol-hygiene.yml`、`14-ai-development/work-items/AID-2027-083/manifest.yaml`、`14-ai-development/work-items/AID-2027-083/session-evidence-pr3927.md`、`14-ai-development/work-items/AID-2027-083/session-evidence.md`、`scripts/ci/run_pr_gate_segments_456.sh`、`scripts/ci/test_work_item_manifest_ownership.py`、`scripts/ci/test_work_item_uniqueness_baselines.py`。
- **冲突路径比较**：main 与 release 在 `4/7` 个路径上 `(mode, blob)` 完全一致。不一致路径为 `.github/workflows/ci-docs-protocol-hygiene.yml`、`scripts/ci/run_pr_gate_segments_456.sh` 与 `scripts/ci/test_work_item_manifest_ownership.py`；所有冲突路径均保留当前 main 版本，未回退任何 main 侧安全或工作流加固。
- **增量回合合并**：main 侧合成树初次回合时，1 个路径发生冲突：`scripts/ci/test_work_item_uniqueness_authority.py`。为保留 release 后续更新，已对齐到当前 release blob；最终回合合并冲突数为 `0`（树 `d2e164f3249b32421f2f2c940c82660a3d20ca2c`）。
- **main 侧合并净差异**：合成提交 `1fe7a55a3b2c2c246e6bb2d9d729ee73cefb1e59`，树 `d12f08a857cd362d436a4c6f3153a563465b4fcc`；5 个文件，新增 `1367` 行、删除 `208` 行：`.github/workflows/document-management.yml`、`scripts/ci/test_work_item_claims.py`、`scripts/ci/test_work_item_uniqueness_authority.py`、`scripts/ci/test_work_item_uniqueness_workflow_and_history.py` 与 `scripts/ci/work_item_claims_test_helpers.py`。
- **回放核验**：`git diff --binary origin/main <synthetic-commit> | git apply --check --cached` 成功；实际应用后的树与 `d12f08a857cd362d436a4c6f3153a563465b4fcc` 完全一致。未使用冲突标记或绕过手段。
- **定向测试**：`test_work_item_claims.py`、`test_work_item_uniqueness_authority.py`、`test_work_item_uniqueness_baselines.py`、`test_work_item_uniqueness_workflow_and_history.py` 与 `test_work_item_manifest_ownership.py`——通过 130 项（21.204s）。
- **承载 PR 范围**：本协调 PR 仅新增本三语核验记录。上述 main 侧合成净差异是回放证据，不是承载 PR 分支中的生产代码修改。
