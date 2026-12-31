---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/replay-parity-pr-3976-20261231.md"
    en: "docs/en/14-ai-development/reports/replay-parity-pr-3976-20261231.md"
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
        - "14-ai-development/reports/replay-parity-pr-3976-20261231.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-31"
      last_verification_note: "针对 PR #3976（eb555bcda380231627085ec888e4f026500ebfc3）在 origin/main 1d9344349016e1360b6f33b4ab74a65e5712f94c 与 origin/release/2026-12-31 43f6539a1f191e16ea1645d518436d5eee8b10cf 上的合并重放核验：_compute_combined_final_tree 返回 err=None，最终树向 main 应用 17 条 #3976 路径及本三语报告，其中 scripts/test_check_required_contexts_merge_group.py 与 main 的 blob 对齐。"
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
    canonical_scope: "Combine replay parity verification record for PR #3976 against origin/main on release/2026-12-31."
    canonical_scope_id: "ai-development/replay-parity-pr-3976-20261231"
    canonical_scope_keywords:
      - "replay-parity"
      - "combine-with-commit"
      - "pr-3976"
      - "release-2026-12-31"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 合并重放对齐记录：PR #3976（2026-12-31）

- **源提交**：历史 PR `#3976`（`eb555bcda380231627085ec888e4f026500ebfc3`，父提交 `1f3e867fe3d1cfc713f97e808dbfb71ed33db5e0`，合并于 2026-12-14，基线 `release/2026-12-14`）
- **目标 main 基线**：`origin/main` @ `1d9344349016e1360b6f33b4ab74a65e5712f94c`
- **发布分支基线**：`origin/release/2026-12-31` @ `43f6539a1f191e16ea1645d518436d5eee8b10cf`
- **合并声明**：`Aimba-Combine-With-Commit: eb555bcda380231627085ec888e4f026500ebfc3`

## 重放受阻根因

- 在 `origin/main` 上执行 `cherry-pick eb555bcda380` 会以 `cherry_pick_blocked_by_missing_ancestor` 被拒绝：该提交的第一父提交 `1f3e867fe3d1` 是仅为发布分支所有的提交，并非 `main` 的祖先，因此重放无法到达 `#3976` 所基于的状态。`main` 从未收到 `#3976` 的 CI 门禁变更（RT verdict v2、merge_group 元门禁 YAML AST、变异测试套件）。
- 对 `#3976` 的全部 19 条路径分别比对其父提交 `1f3e867fe3d1`、`#3976`、当前 `release/2026-12-31` 与 `main`：10 条路径在 `main` 上缺失（由 `#3976` 新增），7 条路径在 `main` 上仍为 `#3976` 之前的状态，1 条路径（`scripts/ci/hygiene_schema_rules.py`）在 `main` 上已与 `#3976` 相同，另有 1 条路径（`scripts/test_check_required_contexts_merge_group.py`）在 `main` 上有无关演进（`TestStandardizedWorkflowConcurrency` 测试类在 main 上被删除），与 `#3976` 新增测试冲突。

## 载体设计

- 载体提交位于当前发布分支头之上，并通过 `Aimba-Combine-With-Commit` 声明目标为 `eb555bcda380231627085ec888e4f026500ebfc3`。
- 它只改动一个源码文件：将 `scripts/test_check_required_contexts_merge_group.py` 设置为与 `origin/main` 完全一致的 blob（`0e7c46ef6367ae4184cb683a8a03ae7a95617a3d`）。这是唯一冲突路径；这样列车的一致性对齐解析（`_try_parity_aligned_merge`，main 树条目 == 合并器树条目）会将该路径解析为 main 版本，从而保留 main 自己的测试版本，`#3976` 对该测试文件的增量不会应用到 main。
- 其余 18 条 `#3976` 路径在载体中保持不变，因此合并净差异会把 `#3976` 的 CI 门禁、schema、测试与工作项变更干净地应用到 main。
- 仅新增本三语报告（`14-ai-development/reports/` 及 `docs/en`、`docs/zh-CN` 镜像）；不触碰任何工作流或治理配置路径。

## 验证

- `git merge-base --is-ancestor eb555bcda380231627085ec888e4f026500ebfc3 origin/release/2026-12-31` 退出码为 `0`；对 `origin/main` 的同一检查退出码为 `1`。
- 对精确载体树的发布列车合并仿真：`_compute_combined_final_tree(...)` 返回 `err=None`；最终树相对 `origin/main^{tree}` 的差异为 17 条 `#3976` 路径加本报告的三份新文件。`scripts/test_check_required_contexts_merge_group.py` 保持为 main 的 blob。
- 范围：仅为重放对齐载体记录；本报告不改变任何 CI 或生产行为。
