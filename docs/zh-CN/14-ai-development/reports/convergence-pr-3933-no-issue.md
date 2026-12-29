---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-3933-no-issue.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-3933-no-issue.md"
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
        - "14-ai-development/reports/convergence-pr-3933-no-issue.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Explicit-parent replay for PR #3933 onto main 35c6b43491: 7 conflicts (3/7 exact main/release parity), 5 merge-back paths aligned to release, final replay and merge-back clean; 150 targeted tests passed."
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
    canonical_scope: "Conflict-resolved combine replay verification record for PR #3933 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3933-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3933"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #3933

- **目标历史 PR**：`#3933`（`56e2a2129c31d237d4409067b85ac2a7c12522dd`）——`fix(ci): verify merged release-branch claim ancestry on release/* -> main promotions`
- **对应证明 PR**：`#4668`（已合并）
- **关联 Issue**：`NONE`（原 PR 标记为 `no-issue-required`；详见历史证明记录）
- **Track 分类**：`cherry_pick_conflict_after_main_hotfix`
- **核验基线**：`origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`；`origin/release/2026-12-29` @ `581c0aedec106ed79f073c2f8a256d673cc77664`
- **源提交父提交**：`c49af4bfafa3216387a992361f677c0c4aa250bc`
- **直接 cherry-pick**：退出码 `1`；7 个冲突路径：`.github/workflows/document-management.yml`、`scripts/ci/check_work_item_claims.py`、`scripts/ci/check_work_item_uniqueness.py`、`scripts/ci/test_work_item_uniqueness.py`、`scripts/ci/test_work_item_uniqueness_baselines.py`、`scripts/ci/test_work_item_uniqueness_ownership.py`、`scripts/ci/work_item_uniqueness_ledger_mixins.py`。
- **冲突路径比较**：main 与 release 在 `3/7` 个路径上 `(mode, blob)` 完全一致。不一致路径为 `.github/workflows/document-management.yml`、`scripts/ci/check_work_item_claims.py`、`scripts/ci/test_work_item_uniqueness.py` 与 `scripts/ci/test_work_item_uniqueness_ownership.py`；所有冲突路径均保留当前 main 版本，未回退任何 main 侧安全或工作流加固。
- **增量回合合并**：main 侧合成树初次回合时，5 个路径发生冲突：`.github/workflows/pr-gate.yml`、`.github/workflows/work-item-id-claim.yml`、`14-ai-development/work-items/AID-2027-950/manifest.yaml`、`14-ai-development/work-items/AID-2027-950/session-evidence.md` 与 `scripts/ci/run_pr_gate_segments_456.sh`。为保留 release 后续更新，已将这 5 个路径对齐到当前 release blob；最终回合合并冲突数为 `0`（树 `d2e164f3249b32421f2f2c940c82660a3d20ca2c`）。
- **main 侧合并净差异**：合成提交 `496423f1c377770950315991ddf975aef3e3572d`，树 `2e77f88a1f705c512896676bfc2e0d1b36549d4b`；7 个文件，新增 `1279` 行、删除 `8` 行：`.github/workflows/pr-gate.yml`、`.github/workflows/work-item-id-claim.yml`、3 个 `AID-2027-950` work-item 记录、`scripts/ci/run_pr_gate_segments_456.sh` 与 `scripts/ci/test_release_promotion_work_item_claims.py`。
- **回放核验**：`git diff --binary origin/main <synthetic-commit> | git apply --check --cached` 成功；实际应用后的树与 `2e77f88a1f705c512896676bfc2e0d1b36549d4b` 完全一致。未使用冲突标记或绕过手段。
- **定向测试**：`test_release_promotion_work_item_claims.py`、`test_work_item_uniqueness.py` 与 `test_work_item_uniqueness_ownership.py`——通过 150 项（15.316s）。
- **承载 PR 范围**：本协调 PR 仅新增本三语核验记录。上述 main 侧合成净差异是回放证据，不是承载 PR 分支中的生产代码修改。
