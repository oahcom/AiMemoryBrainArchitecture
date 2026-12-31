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
      last_verification_note: "针对 PR #3976（eb555bcda380231627085ec888e4f026500ebfc3）在 origin/main 07e0823db286dcc1efe9316aa5fe7feb07e8774a 与 origin/release/2026-12-31 3d7e874ab1515f0e067fdc8c46287bec74c05e24 上的合并重放核验：_compute_combined_final_tree 返回 err=None，main 原有测试模块按字节保留。main 缺失的 17 个测试全部迁移到两个新测试模块并接入 CI：发布分支运行 32 passed / 26 subtests（基线 32 passed / 26 subtests），模拟的最终 main 树运行 28 passed / 4 个带明确原因的 skipped / 12 subtests，未出现失败。"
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
- **目标 main 基线**：`origin/main` @ `07e0823db286dcc1efe9316aa5fe7feb07e8774a`
- **发布分支基线**：`origin/release/2026-12-31` @ `3d7e874ab1515f0e067fdc8c46287bec74c05e24`
- **合并声明**：`Aimba-Combine-With-Commit: eb555bcda380231627085ec888e4f026500ebfc3`

## 重放受阻根因

- 在 `origin/main` 上执行 `cherry-pick eb555bcda380` 会以 `cherry_pick_blocked_by_missing_ancestor` 被拒绝：该提交的第一父提交 `1f3e867fe3d1` 是仅为发布分支所有的提交，并非 `main` 的祖先，因此重放无法到达 `#3976` 所基于的状态。`main` 从未收到 `#3976` 的 CI 门禁变更（RT verdict v2、merge_group 元门禁 YAML AST、变异测试套件）。
- main 的 `scripts/test_check_required_contexts_merge_group.py` 仍停留在 2026-11-29 的 blob `0e7c46ef6367ae4184cb683a8a03ae7a95617a3d`（293 行、15 个 GateTest 测试，最后修改于 `9d60851cdb`，PR #1664），并未继续演进；它从未合入 `#3945`、`#3976`、`#4030` 或 `#4234`，这些变更只存在于发布分支。这纠正了此前“main 删除了 `TestStandardizedWorkflowConcurrency`”的不准确说法。
- 对 `#3976` 的全部 19 条路径分别比对其父提交 `1f3e867fe3d1`、`#3976`、当前 `release/2026-12-31` 与 `main`：10 条路径在 `main` 上缺失（由 `#3976` 新增），7 条路径在 `main` 上仍为 `#3976` 之前的状态，1 条路径（`scripts/ci/hygiene_schema_rules.py`）在 `main` 上已与 `#3976` 相同，`scripts/test_check_required_contexts_merge_group.py` 是唯一冲突路径。发布分支该测试模块有 32 个测试，而 main 只有 15 个：main 缺失 17 个发布分支测试，其中 11 个由 `#3976` 自身新增（6 个 GateTest 用例与 5 个门禁函数用例）。
- 此前的载体尝试把发布分支测试模块覆写为 main 的旧 blob，因而删除了 17 个活跃测试。本设计已移除该回归。

## 载体设计

- 载体以无强推的快进方式更新分支：分支头是一个合并提交，其第一父提交为当前发布分支头，第二父提交为先前 PR #5149 载体头。相对发布分支头的有效载体差异为：对齐路径、两个迁移测试模块、下述变异测试套件与 CI 接线改动，以及本三语报告。
- 将 `scripts/test_check_required_contexts_merge_group.py` 设为 main 的精确 blob（`0e7c46ef6367ae4184cb683a8a03ae7a95617a3d`），以便列车的对齐解析原样保留 main 原有测试模块，不把 `#3976` 的测试改动应用到该文件。由于对齐要求字节相等，无法把发布分支才有的 `sys.path` 前导加回该文件；两个迁移模块均会自行把 `scripts/` 插入 `sys.path`，且所有 CI 调用均与 main 现有模块一样在 `scripts/` 目录运行。与被拒绝的尝试不同，本载体同时完整迁移了测试，因此发布分支测试覆盖没有丢失。
- 新增两个测试模块，迁移 main 缺失的全部 17 个发布分支测试：
  - `scripts/test_merge_group_meta_gate_regressions.py`：在普通 `unittest.TestCase` 上原样承载 `#3976` 的 6 个 GateTest 用例；通过把 `_base.GateTest.run_gate` 赋给类属性来复用夹具，而非重新复制，且不继承基类测试方法。
  - `scripts/test_standardized_workflow_concurrency.py`：原样承载完整的 `TestStandardizedWorkflowConcurrency` 测试类（11 个测试）及其辅助方法。其中 4 个发布分支专有测试使用 `_SKIP_RELEASE_ONLY_ON_MAIN`，它只读取标准 CI 目标变量（`GITHUB_BASE_REF`/`GITHUB_REF`），不调用被测行为、不解析被测工作流、也不捕获异常。面向发布分支运行时执行全部 11 个；面向 main 运行时只显式跳过这 4 个并写明原因，因此发布分支发生回归时不会把守卫变成静默跳过。
- `scripts/run_gate_mutation_suite.py` 已将 M04/M05/M06 指向迁移后的 GateTest 用例，并把新测试模块纳入其 support files。
- CI 接线现在在 `scripts/ci/run_pr_gate_segments_456.sh`、`.github/workflows/ci-docs-protocol-hygiene.yml` 和 `.github/workflows/repository-hygiene.yml` 中一起运行三个测试模块。两个工作流文件属于受治理保护路径，须按正常 Owner/受保护路径审批流程处理；本载体不绕过自动合并守卫。
- 其余 `#3976` 路径保持不变；除对齐路径与变异测试目标外，`#3976` 的生产载荷按原样应用。合并净差异会将 17 条 `#3976` 路径、两个迁移测试模块、变异测试/CI 接线及本三语报告应用到 main。

## 验证

- `git merge-base --is-ancestor eb555bcda380231627085ec888e4f026500ebfc3 origin/release/2026-12-31` 退出码为 `0`；对 `origin/main` 的同一检查退出码为 `1`。
- 发布分支精确 CI unittest 入口（`cd scripts && python3 -m unittest -v ...`）：`Ran 32 tests ... OK`。发布分支 pytest：旧模块 15 passed / 8 subtests；新 GateTest 模块 6 passed / 4 subtests；迁移后的并发模块 11 passed / 14 subtests；合计 **32 passed / 26 subtests**，与载体前发布分支基线一致。
- 在载体上运行 `scripts/ci/check_test_reachability.py`：**280 个测试文件，280 个可达，0 个不可达**。`pytest tests/merge_group/test_run_gate_mutation_suite.py`：**3 passed**（包含 14 个变异体、100% kill rate 的检查）。
- 对精确载体树的发布列车合并仿真：`_compute_combined_final_tree(...)` 返回 `err=None`；最终树相对 `origin/main` 的差异为 17 条 `#3976` 路径、两个迁移测试模块、变异测试/CI 接线及本报告的三份文件。`scripts/test_check_required_contexts_merge_group.py` 不在该差异中，因此保持 main 原有的 blob。
- 在设置 `GITHUB_REF=refs/heads/main` 的模拟最终 main 树上：精确 unittest 入口 `Ran 32 tests ... OK (skipped=4)`；pytest 旧模块 15/8、迁移 GateTest 6/4、迁移并发模块 7 passed / 4 个显式 skipped，合计 **28 passed / 4 skipped / 12 subtests**；`tests/merge_group/test_run_gate_mutation_suite.py` **3 passed**；可达性 **242 个测试文件，242 个可达，0 个不可达**。
- `check_document_management.py --require-changed` 与 `check_bilingual_docs.py` 在本报告的三文件镜像集上均通过。
- 范围：重放对齐载体记录；载体改动限于测试迁移、测试/CI 接线与本三语报告，不改变生产门禁行为或治理配置；受保护工作流改动须经正常审批。
