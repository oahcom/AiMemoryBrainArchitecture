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
      last_verification_note: "对 PR #3976（eb555bcda380231627085ec888e4f026500ebfc3）在 origin/main 2a5ff57cd710fb53df4af63c9b672a0054156145 与 Step B 发布基线 1cf99892574e55ac24c22c7ea9292072572623af 上的洁净载体（clean-carrier）重放核验：Step A（PR #5173）将 8 条门禁/测试路径撤回到 main 基线，Step B 恢复这 8 条路径并加入本报告的三份镜像。六条路径逐字节恢复。必需上下文测试模块新增 22 行显式 main-only 跳过守卫，覆盖 4 个测试；变异测试套件测试模块新增 18 行模块级跳过守卫，在 CI 面向 main 或缺少仅发布分支模块时跳过；没有删除任何断言。发布分支运行全部 32 个必需上下文测试，并击杀 14/14 个门禁变异体。六条仅发布分支的 RT 路径不纳入本载体，4 个 claim-held 的 AID-2027-1025 文件继续排除，AID-2027-1294 manifest 仍未处理；以上均不计为完成。仍需单独应用并验证面向 main 的前向管理员补丁。"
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
    canonical_scope: "针对 PR #3976 在 release/2026-12-31 与 origin/main 上的洁净载体重放对齐和核验记录：8 条路径的临时撤回与恢复、两个最小 main-only 测试守卫、六条不纳入载体的保留 RT 路径，以及工作项和管理员补丁残留缺口。"
    canonical_scope_id: "ai-development/replay-parity-pr-3976-20261231"
    canonical_scope_keywords:
      - "replay-parity"
      - "clean-carrier"
      - "pr-3976"
      - "release-2026-12-31"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 洁净载体重放对齐与核验记录：PR #3976（2026-12-31）

- **源提交**：历史 PR `#3976`（`eb555bcda380231627085ec888e4f026500ebfc3`，父提交 `1f3e867fe3d1cfc713f97e808dbfb71ed33db5e0`，合并于 2026-12-14，基线 `release/2026-12-14`）
- **目标 main 基线**：`origin/main` @ `2a5ff57cd710fb53df4af63c9b672a0054156145`
- **Step A 之前的发布基线**：`origin/release/2026-12-31` @ `0cc2e3c0d67e599c34356054788854946464ab80`
- **Step B PR 基线（Step A 合并后的发布分支 tip）**：`1cf99892574e55ac24c22c7ea9292072572623af`
- **载体模式**：两步洁净载体，无 issue 引用，也无 commit-combining 声明；两次变更都使用 `Related issue(s): NONE` 与 `no-issue-required`，因此发布列车不会看到 #3328 载荷关联
- **结果范围**：本记录覆盖一个 **8 条路径的载体**，撤回并恢复门禁/测试路径，再加入本报告的三份镜像。另有六条 RT 路径仅保留在发布分支，**不交付**于本载体。本文**不**主张 #3976 的全部 14 条路径已在 main 完成。

## 重放受阻的根因

- 将 `eb555bcda380` `cherry-pick` 到 `origin/main` 会因 `cherry_pick_blocked_by_missing_ancestor` 被拒绝：该提交的第一父提交 `1f3e867fe3d1` 仅存在于发布分支，不是 `main` 的祖先，因此 main 从未收到 `#3976` 的 CI 门禁变更（RT verdict v2、merge_group meta-gate YAML AST、变异测试套件）。
- 先前采用的 `Aimba-Combine-With-Commit` 载体路径不可用：`#3976` 是发布列车上已被污染的 `unit:issue:3328` 阻塞项；使用真实元数据的隔离模拟会把带标记的 `#5149` 延期为 `unit:issue:3328`，不带标记时 `#5149` 则以 `unit:solo:pr:5149` 存活。因此本载体既不携带 issue key，也不携带 combine 标记。
- 发布分支的 `scripts/test_check_required_contexts_merge_group.py`（blob `f0957fc98d3af77fa065a41fa168ab2798d415e9`）有 32 个测试，而 main 的 blob `0e7c46ef6367ae4184cb683a8a03ae7a95617a3d` 有 15 个。把发布模块直接恢复到 main 会因 workflow 并发及 main 缺少的 checker 能力而失败 16 个仅发布分支期望；但在 Step A 撤回期间保留它，又会针对较旧门禁脚本失败 15 项检查。因此该模块随门禁代码一起撤回并恢复，并用显式 main-only 跳过覆盖 4 个仅发布分支测试。
- 最初的 14 条路径设计无法通过仓库门禁。若撤回全部仅发布分支的 RT 路径，PR 大小守卫会以 **5489/4000 逻辑行**拒绝，且不使用绕过或 hotfix 标签。工作项 manifest 守卫引用了保留的 RT schema 与测试；保留的 RT 测试又导入两个 RT 模块及变异套件模块。Step A 重置 checker 还会使 5 个变异套件变异体失去锚点并失败。这些依赖要求缩小载体，并额外对一个测试采用守卫式恢复。

## 载体设计

- **Step A（发布基线撤回，PR #5173）**：恰好撤回 **8 条路径**。六条路径重置为精确的 `origin/main` blob：`scripts/check_declared_check_contexts.py`、`scripts/check_governance_operation_traceability.py`、`scripts/check_required_contexts_merge_group.py`、`scripts/test_check_declared_check_contexts.py`、`scripts/test_check_required_contexts_merge_group.py`、`tests/test_check_governance_operation_traceability.py`。两条仅存在于发布分支、main 上不存在的测试路径被删除：`tests/ci/fast_track/test_check_declared_check_contexts_contract.py` 与 `tests/merge_group/test_run_gate_mutation_suite.py`。较早的 Step A PR #5170 已关闭并标记为被取代；其分支和 head 保留，#5149 仍为关闭状态。
- **过渡风险**：Step A 恢复较旧门禁脚本，并移除两个仅发布分支的测试模块，同时保留全部运行时 RT 模块、schema、变异套件运行器及保留的 RT 测试。必需上下文测试运行全部 15 个与 main 兼容的检查；变异套件测试在此中间状态不存在。没有修改任何 workflow 或发布/main 分支配置。必须合并 Step B 才能恢复完整的发布测试保护。
- **Step B（洁净恢复）**：恢复同样的 **8 条路径**，并加入本报告的三份双语文档镜像。六条路径逐字节恢复为发布载荷。只有两个测试模块接受最小守卫，详见下文。不修改任何产品/运行时行为、workflow、治理保护文件或工作项文件。
- **六条保留的仅发布分支 RT 路径**：`scripts/ci/rt_gates_provenance.py`、`scripts/ci/rt_verdict_v2.py`、`scripts/ci/schemas/rt_verdict_v2.schema.json`、`scripts/run_gate_mutation_suite.py`、`tests/merge_group/test_rt_verdict_v2_and_provenance.py`、`tests/ci/fast_track/test_rt_gates_provenance_contract.py`。它们与发布载荷逐字节一致，并在 `main` 上不存在。它们不纳入本载体，且**不计为已交付**。保留的 RT 测试导入两个 RT 模块和变异套件运行器；AID-2027-1294 manifest 引用该 schema 与保留的 RT 测试。
- **未处理的工作项**：`14-ai-development/work-items/AID-2027-1025/` 下 4 个 claim-held 文件（`manifest.yaml`、`prompt-v1.md`、`prompt-v2.md`、`session-evidence.md`）保持未触碰并被排除。另有面向 main 的前向管理员补丁逐字节保留它们（266 行，SHA-256 `d8fd450969e5c6700c506988638fdce6d1595c220b032ac69216ad16a7a55dd9`）。`14-ai-development/work-items/AID-2027-1294/` 的 manifest 及其未触碰的 prompt/session-evidence 同级文件仍未处理，因为该 manifest 仍引用保留的 schema 与测试。上述工作项文件均未删除、修改，也未主张为已完成。

## 测试守卫精确差异

### 必需上下文测试模块

- 发布分支 blob `f0957fc98d3af77fa065a41fa168ab2798d415e9` 在 Step B 变为 `da6aa8aec2a480cdaa7f3df564ae36dd7c6bd657`：**新增 22 行、删除 0 行**。没有删除或修改任何断言。完整字面差异如下：

```diff
diff --git a/scripts/test_check_required_contexts_merge_group.py b/scripts/test_check_required_contexts_merge_group.py
index f0957fc98d..da6aa8aec2 100644
--- a/scripts/test_check_required_contexts_merge_group.py
+++ b/scripts/test_check_required_contexts_merge_group.py
@@ -10,6 +10,7 @@ from __future__ import annotations
 
 import contextlib
 import io
+import os
 import sys
 import tempfile
 import textwrap
@@ -408,6 +409,23 @@ class GateTest(unittest.TestCase):
 
 
 
+def _targets_main_branch() -> bool:
+    """Return whether CI is running for main, without inspecting tested behavior."""
+    base_ref = os.environ.get("GITHUB_BASE_REF", "").strip()
+    ref = os.environ.get("GITHUB_REF", "").strip()
+    return (
+        base_ref == "main"
+        or ref == "refs/heads/main"
+        or ref.startswith("refs/heads/gh-readonly-queue/main/")
+    )
+
+
+_SKIP_RELEASE_ONLY_ON_MAIN = unittest.skipIf(
+    _targets_main_branch(),
+    "release-branch regression coverage for #3639/#4234; main predates those features",
+)
+
+
 class TestStandardizedWorkflowConcurrency(unittest.TestCase):
     """Regression coverage for issue #3639 P0 CI concurrency standardization."""
 
@@ -453,6 +471,7 @@ class TestStandardizedWorkflowConcurrency(unittest.TestCase):
             suffix = f"{event_name}-{ref}"
         return f"{workflow}-{suffix}", (event_name == "pull_request")
 
+    @_SKIP_RELEASE_ONLY_ON_MAIN
     def test_standardized_workflows_declare_exact_non_colliding_concurrency(self):
         import yaml
 
@@ -467,6 +486,7 @@ class TestStandardizedWorkflowConcurrency(unittest.TestCase):
                 self.assertEqual(conc.get("group"), self.EXPECTED_GROUP)
                 self.assertEqual(conc.get("cancel-in-progress"), self.EXPECTED_CANCEL)
 
+    @_SKIP_RELEASE_ONLY_ON_MAIN
     def test_no_push_workflow_uses_literal_cancel_in_progress_true(self):
         import yaml
 
@@ -487,6 +507,7 @@ class TestStandardizedWorkflowConcurrency(unittest.TestCase):
                     f"{path.name} must not set literal cancel-in-progress: true on push",
                 )
 
+    @_SKIP_RELEASE_ONLY_ON_MAIN
     def test_required_context_execution_workflow_dispatch_scopes_by_pr_input(self):
         import yaml
 
@@ -820,6 +841,7 @@ jobs:
             [],
         )
 
+    @_SKIP_RELEASE_ONLY_ON_MAIN
     def test_status_functions_always_and_not_cancelled_are_merge_group_safe(self) -> None:
         from check_required_contexts_merge_group import (
             is_constant_false_if,
```

### 变异套件测试模块

- 发布分支 blob `6b6b7dc71c31fdd7bd3d435ce11be19306009bb5` 在 Step B 变为 `ac097012513204027ff7245c9f3d86822473d6d6`：**新增 18 行、删除 0 行**。守卫在模块级、导入仅发布分支的 `run_gate_mutation_suite` 之前执行：当 CI 面向 `main` 或该模块不存在时抛出 `unittest.SkipTest`。发布分支 CI 运行全部原始测试和 14 个变异体；main 跳过整个模块，因此不会发生导入失败。没有删除任何断言。完整字面差异如下：

```diff
diff --git a/tests/merge_group/test_run_gate_mutation_suite.py b/tests/merge_group/test_run_gate_mutation_suite.py
index 6b6b7dc71c..ac09701251 100644
--- a/tests/merge_group/test_run_gate_mutation_suite.py
+++ b/tests/merge_group/test_run_gate_mutation_suite.py
@@ -3,6 +3,7 @@
 
 from __future__ import annotations
 
+import os
 import sys
 import tempfile
 import unittest
@@ -13,6 +14,23 @@ SCRIPTS_DIR = REPO / "scripts"
 if str(SCRIPTS_DIR) not in sys.path:
     sys.path.insert(0, str(SCRIPTS_DIR))
 
+
+def _targets_main_branch() -> bool:
+    """Return whether CI is running for main, without inspecting tested behavior."""
+    base_ref = os.environ.get("GITHUB_BASE_REF", "").strip()
+    ref = os.environ.get("GITHUB_REF", "").strip()
+    return (
+        base_ref == "main"
+        or ref == "refs/heads/main"
+        or ref.startswith("refs/heads/gh-readonly-queue/main/")
+    )
+
+
+if _targets_main_branch() or not (SCRIPTS_DIR / "run_gate_mutation_suite.py").is_file():
+    raise unittest.SkipTest(
+        "release-branch mutation-suite coverage; main lacks the release-only mutation suite module"
+    )
+
 import run_gate_mutation_suite as suite  # noqa: E402
 
 
```

## 核验

- **Step A（#5173）最终 head `e697e19e8304dd54d1ae48ffa6fe4cfcb65c7468`**：精确 merge-group unittest **Ran 15 tests ... OK**；针对 checker/traceability、全部 `tests/ci/fast_track`、全部 `tests/merge_group` 及 AC-3 fail-closed fixtures 的 pytest **772 passed、2 skipped、754 subtests**；declared-check 变异测试 **PASS（两个变异均被检出）**；测试可达性 **276/276**，门禁接线 56/4/4/0；declared-check contexts、merge-group required-context wiring、governance operation traceability 三项门禁 **PASS**；工作项 manifest schema 门禁 **0 新增 manifest 不合规、0 回归**；PR 大小守卫 **8/50 文件、2322/4000 行**（新增 220、删除 2102）。该 head 在 Step A 之前的发布基线 `0cc2e3c0d67e599c34356054788854946464ab80` 上核验；随后无关的发布推进（包括洁净载体对 #5172/#5174、#5175/#5176、#5177，以及 main→release 回同步 #5178）导致 Step B PR 基线为 `1cf99892574e55ac24c22c7ea9292072572623af`。这些推进与 8 条载体路径和 6 条保留 RT 路径均无重叠。
- **同时含两个守卫的 Step B 发布基线（Step A 合并后）**：精确 merge-group unittest **Ran 32 tests ... OK**；针对测试加全部 `tests/ci/fast_track` 与 `tests/merge_group` 的 pytest **817 passed、2 skipped、772 subtests**；declared-check 变异测试 **PASS**；门禁变异套件 **14/14 killed（100%）**；可达性 **279/279**，门禁接线 56/4/4/0；declared-check、required-context、governance traceability 三项门禁 **PASS**；manifest 门禁 **0 不合规、0 回归**；PR 大小守卫 **PASS（逻辑文件 9/50、逻辑行 2564/4000；含镜像共 11 个文件、2968 行）**。两个带守卫模块在发布分支完整执行，无任何发布断言被跳过。
- **Step B 之后的模拟 main（Step A+B 净结果，未应用管理员补丁）**：六条保留 RT 路径按要求不存在。精确 merge-group unittest **Ran 32 tests ... OK（skipped=4）**；针对测试加全部 fast-track/merge-group 测试的 pytest **722 passed、7 skipped、557 subtests**（7 个跳过包括 4 个必需上下文守卫、1 个模块级变异套件跳过和 2 个既有跳过）；declared-check 变异测试 **PASS**；可达性 **240/240**，门禁接线 51/3/3/0；declared-check、required-context、governance traceability 三项门禁 **PASS**。仅发布分支的变异套件运行器在 main 上不存在，因此模块级守卫避免导入它；完整 14/14 变异击杀结果是仅发布分支核验结果。
- **main cherry-pick 文档门禁基线说明**：在模拟 main 树上，`check_bilingual_docs.py` 与 PR 正文路径声明检查通过。`check_document_management.py --require-changed origin/main` 对 `docs/en/14-ai-development/reports/attestations/wave1-2026-12-18.md`、`wave2-2026-12-18.md` 及其 `docs/zh-CN` 镜像报告 4 个既有 DM-12 错误（缺少 `bilingual_counterpart.source`）。在未包含本 PR 改动的原始 `origin/main` 工作树上可复现同样四个错误；它们并非本载体引入，且面向发布分支的文档管理门禁通过。
- **六路径面向 main 的仅前向 RT 管理员补丁**：以新文件加入保留的 RT 模块、schema、变异套件运行器、保留的 RT 测试与 provenance contract 测试（3203 行、129000 字节，SHA-256 `7178fd905df00b24ef63b3f40d4c5b6f8f98c8df53f9e245026a96f085ccac33`）。本载体**未应用**该补丁。在模拟 main+Step B 树上它通过 `git apply --check`；应用后针对测试为 **766 passed、7 skipped、663 subtests**，declared-check 变异测试通过，门禁变异击杀 **14/14**，可达性 **242/242**。这些结果仅验证一个拟议的管理员后续补丁，并不表示保留路径已经交付完成。
- **相对 `origin/main` 的最终 main 差异（管理员补丁之前）**：8 条载体路径加本报告三份文件，共 **11 条路径**。未删除任何发布或 main 测试；两个测试模块只有新增守卫。AID-2027-1025 四文件补丁同样在模拟 main+Step B 树上通过 `git apply --check`，仍未应用。
- **发布差异**：相对其 Step A 合并后的发布基线，Step B PR 恢复 8 条载体路径并加入本报告三份镜像，共 **11 条路径**。合并计算 Step A 与 Step B，相对 Step A 之前发布基线的载体净效果是两个带守卫测试模块加本报告三份镜像；本载体之外的无关发布变更不计入该净效果。其余载体路径都逐字节恢复为发布 blob。`check_document_management.py --require-changed origin/release/2026-12-31` 与 `check_bilingual_docs.py` 已在 Step B 报告镜像集上通过。
- **范围**：洁净载体重放记录、最小守卫说明与核验。Step A 的临时撤回是唯一过渡风险；Step B 恢复发布保护。六条 RT 路径、4 个 claim-held AID-2027-1025 文件，以及未处理的 AID-2027-1294 manifest 都不属于本载体，且不主张为已完成。
