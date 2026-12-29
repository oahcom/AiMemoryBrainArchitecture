---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-3929-no-issue.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-3929-no-issue.md"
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
        - "14-ai-development/reports/convergence-pr-3929-no-issue.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Explicit-parent replay for PR #3929 onto main 35c6b43491: 6 conflicts (2/6 exact main/release parity), 0 merge-back conflicts, final replay clean; 79 targeted tests passed."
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
    canonical_scope: "Conflict-resolved combine replay verification record for PR #3929 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3929-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3929"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #3929

- **目标历史 PR**：`#3929`（`bd5dc5aa1664d9efb3f1e8c3eabc343156b3cd40`）——`fix(ci): fail-closed rollup PR work-item claim inheritance`
- **对应证明 PR**：`#4710`（已合并）
- **关联 Issue**：`NONE`（原 PR 标记为 `no-issue-required`；详见历史证明记录）
- **Track 分类**：`cherry_pick_conflict_after_main_hotfix`
- **核验基线**：`origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`；`origin/release/2026-12-29` @ `581c0aedec106ed79f073c2f8a256d673cc77664`
- **源提交父提交**：`51365149f2b4e9611b53e854caf693699264a8a4`
- **直接 cherry-pick**：退出码 `1`；6 个冲突路径：`.github/workflows/pr-gate.yml`、`.github/workflows/work-item-id-claim.yml`、`scripts/ci/check_work_item_claims.py`、`scripts/ci/check_work_item_uniqueness.py`、`scripts/ci/run_pr_gate_segments_456.sh`、`scripts/ci/work_item_claim_events.py`。
- **冲突路径比较**：main 与 release 在 `2/6` 个路径上 `(mode, blob)` 完全一致。不一致路径为 `.github/workflows/pr-gate.yml`、`.github/workflows/work-item-id-claim.yml`、`scripts/ci/check_work_item_claims.py` 与 `scripts/ci/run_pr_gate_segments_456.sh`；所有冲突路径均保留当前 main 版本，未回退任何 main 侧安全或工作流加固。
- **增量回合合并**：main 侧合成提交直接回合合并到 release，冲突数为 `0`（树 `d2e164f3249b32421f2f2c940c82660a3d20ca2c`）。
- **main 侧合并净差异**：合成提交 `5b2284817c7ff73df0605e2136913009a5107d8e`，树 `b69a7460b648474a43ccb2c69892a27d28bfa8a2`；8 个文件，新增 `2079` 行、删除 `5` 行：3 个 `AID-2027-884` work-item 记录、`scripts/ci/pr_context.py`、`scripts/ci/test_pr_context.py`、`scripts/ci/test_rollup_fetch_open_pr_work_items.py`、`scripts/ci/test_rollup_work_item_claim_inheritance.py` 与 `scripts/ci/test_rollup_work_item_claim_inheritance_legacy.py`。
- **回放核验**：`git diff --binary origin/main <synthetic-commit> | git apply --check --cached` 成功；实际应用后的树与 `b69a7460b648474a43ccb2c69892a27d28bfa8a2` 完全一致。未使用冲突标记或绕过手段。
- **定向测试**：`test_pr_context.py`、`test_rollup_fetch_open_pr_work_items.py`、`test_rollup_work_item_claim_inheritance.py` 与 `test_rollup_work_item_claim_inheritance_legacy.py`——通过 79 项（3.788s）。
- **承载 PR 范围**：本协调 PR 仅新增本三语核验记录。上述 main 侧合成净差异是回放证据，不是承载 PR 分支中的生产代码修改。
