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
      last_verification_note: "针对 PR #3976（eb555bcda380231627085ec888e4f026500ebfc3）在 origin/main 1d9344349016e1360b6f33b4ab74a65e5712f94c 与 origin/release/2026-12-31 cd8062c1550400a96073fe61066b7d2547dce3d6 上的合并重放核验：_compute_combined_final_tree 返回 err=None，main 原有测试模块按字节保留。main 缺失的 17 个测试全部迁移到两个新测试模块：发布分支运行 32 passed / 26 subtests（基线 32 passed / 26 subtests），模拟的最终 main 树运行 28 passed / 4 skipped / 12 subtests，未因 main 的旧工作流出现失败。"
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
    canonical_scope: "Combine replay parity verification record for PR #3976 against origin/main on release/2026-12-31, preserving release test coverage through relocated test modules."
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
- **发布分支基线**：`origin/release/2026-12-31` @ `cd8062c1550400a96073fe61066b7d2547dce3d6`
- **合并声明**：`Aimba-Combine-With-Commit: eb555bcda380231627085ec888e4f026500ebfc3`

## 重放受阻根因

- 在 `origin/main` 上执行 `cherry-pick eb555bcda380` 会以 `cherry_pick_blocked_by_missing_ancestor` 被拒绝：该提交的第一父提交 `1f3e867fe3d1` 是仅为发布分支所有的提交，并非 `main` 的祖先，因此重放无法到达 `#3976` 所基于的状态。`main` 从未收到 `#3976` 的 CI 门禁变更（RT verdict v2、merge_group 元门禁 YAML AST、变异测试套件）。
- main 的 `scripts/test_check_required_contexts_merge_group.py` 仍停留在 2026-11-29 的 blob `0e7c46ef6367ae4184cb683a8a03ae7a95617a3d`（293 行、15 个 GateTest 测试，最后修改于 `9d60851cdb`，PR #1664），并未继续演进；它从未合入 `#3945`、`#3976`、`#4030` 或 `#4234`，这些变更只存在于发布分支。这纠正了此前“main 删除了 `TestStandardizedWorkflowConcurrency`”的不准确说法。
- 对 `#3976` 的全部 19 条路径分别比对其父提交 `1f3e867fe3d1`、`#3976`、当前 `release/2026-12-31` 与 `main`：10 条路径在 `main` 上缺失（由 `#3976` 新增），7 条路径在 `main` 上仍为 `#3976` 之前的状态，1 条路径（`scripts/ci/hygiene_schema_rules.py`）在 `main` 上已与 `#3976` 相同，`scripts/test_check_required_contexts_merge_group.py` 是唯一冲突路径。发布分支该测试模块有 32 个测试，而 main 只有 15 个：main 缺失 17 个发布分支测试，其中 11 个由 `#3976` 自身新增（6 个 GateTest 用例与 5 个门禁函数用例）。
- 此前的载体尝试把发布分支测试模块覆写为 main 的旧 blob，因而删除了 17 个活跃测试。本设计已移除该回归。

## 载体设计

- 载体为位于当前发布分支头之上的单个提交，并声明 `Aimba-Combine-With-Commit: eb555bcda380231627085ec888e4f026500ebfc3`。
- 将 `scripts/test_check_required_contexts_merge_group.py` 设为 main 的精确 blob（`0e7c46ef6367ae4184cb683a8a03ae7a95617a3d`），以便列车的对齐解析原样保留 main 原有测试模块，不把 `#3976` 的测试改动应用到该文件。与被拒绝的尝试不同，本载体同时完整迁移了测试，因此发布分支测试覆盖没有丢失。
- 新增两个测试模块，迁移 main 缺失的全部 17 个发布分支测试：
  - `scripts/test_merge_group_meta_gate_regressions.py`：在普通 `unittest.TestCase` 上原样承载 `#3976` 的 6 个 GateTest 用例，并从 `GateTest` 复制 `run_gate` 辅助方法；不继承基类的测试方法。
  - `scripts/test_standardized_workflow_concurrency.py`：原样承载完整的 `TestStandardizedWorkflowConcurrency` 测试类（11 个测试）及其辅助方法。其中 4 个测试带兼容性跳过保护：3 个检查仓库工作流的测试仅在 `#3639` 标准化并发配置存在时运行；状态函数测试仅在 `#4234` 的 `always()`/`cancelled()` merge_group 语义存在时运行。发布分支运行全部 11 个；main 最终树运行其中 7 个并跳过 4 个。
- 其余 `#3976` 路径保持不变，因此合并净差异会将 17 条 `#3976` 路径连同两个迁移测试模块和本三语报告应用到 main。不触碰任何工作流或治理配置路径。

## 验证

- `git merge-base --is-ancestor eb555bcda380231627085ec888e4f026500ebfc3 origin/release/2026-12-31` 退出码为 `0`；对 `origin/main` 的同一检查退出码为 `1`。
- 在载体树的发布分支上运行 pytest：`scripts/test_check_required_contexts_merge_group.py` 15 passed / 8 subtests；新 GateTest 模块 6 passed / 4 subtests；迁移后的并发模块 11 passed / 14 subtests；合计 **32 passed / 26 subtests**，与载体前的发布分支基线（32 passed / 26 subtests）一致。
- 对精确载体树的发布列车合并仿真：`_compute_combined_final_tree(...)` 返回 `err=None`；最终树相对 `origin/main` 的差异为 17 条 `#3976` 路径、两个新测试模块及本报告的三份文件。`scripts/test_check_required_contexts_merge_group.py` 不在该差异中，因此保持 main 原有的 blob。
- 在模拟的最终 main 树上运行 pytest：旧模块 15 passed / 8 subtests；新 GateTest 模块 6 passed / 4 subtests；迁移后的并发模块 7 passed / 4 skipped；合计 **28 passed / 4 skipped / 12 subtests**，未因 main 的旧工作流发生失败。
- `check_document_management.py --require-changed` 与 `check_bilingual_docs.py` 在本报告的三文件镜像集上均通过。
- 范围：仅为重放对齐载体记录；载体仅新增测试迁移与本三语报告，不改变生产行为、工作流或治理配置。
