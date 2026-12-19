---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/conflict-reconciliation-wave-c6-4046-4338-2026-12-19.md"
    en: "docs/en/14-ai-development/reports/conflict-reconciliation-wave-c6-4046-4338-2026-12-19.md"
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
        - "14-ai-development/reports/conflict-reconciliation-wave-c6-4046-4338-2026-12-19.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-19"
      last_verification_note: "Wave C6 针对 #4046 与 #4338 在 release/2026-12-19 上的零丢失 supersedes 对账证据；PR 正文验签证据仍须由新对账 PR 的检查独立绑定。"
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
    canonical_scope: "Wave C6（#4046、#4338）在 release/2026-12-19 上的零丢失 supersedes 对账审计记录。"
    canonical_scope_id: "ai-development/conflict-reconciliation-wave-c6-4046-4338-2026-12-19"
    canonical_scope_keywords:
      - "conflict-reconciliation"
      - "supersedes"
      - "release-train"
      - "release-2026-12-19"
      - "pr-4046"
      - "pr-4338"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 零丢失 Supersedes 对账审计记录 — Wave C6（#4046 与 #4338）（`release/2026-12-19`）

## 1. 核验基线

- 已在 `vm-43-ubuntu` 上，针对 `origin/release/2026-12-19`（`49351a7ffdd586c28c49c0720d3aca98c5c6519c`）与 `origin/main`（`b1a7655e65f71af5e8c4ae68e69ef16acb66e988`）完成本地核验；release 比 main 超前 305 个提交、落后 0 个提交。
- 两个被替代提交均为 release tip 的祖先，且不是 main 的祖先：#4046 `4aacef5c8a50af418d4ca5565c2a06a7b8d02cd8`；#4338 `ede6ed2f0bbcb26656a922be7a37aa06cc5ed4fe`。
- 本审计严格限定于上述精确合并提交及 `aimba-release-train` 的 `4ce2814e0dd6` 实现；不授权修改任何冻结的 `ready-for-release` PR。

## 2. #4046 — 完整内容保留

- #4046 的第一父差异恰好包含 10 个路径：两个 BMCP 规范正文、对应的四份 EN/zh-CN 镜像、一份一致性测试，以及三份 Work Item 证据文件。该提交不修改 `crates/**`、`benchmarks/**`、Rust 源码、Cargo 清单或 workflow 路径。
- 精确 blob 对比显示：10 个路径中有 7 个 #4046 提交 blob 与 `origin/main` 完全一致，分别是规范根目录、EN、zh-CN 三份 `production-read-path-authority-and-restore-fence-gating-contract.md`、一致性测试及三份 Work Item 证据文件。
- 其余 3/10 个路径是根目录、EN、zh-CN 三份 `bmcp-operation-registry-and-error-crosswalk-contract.md`。它们当前在 `origin/release/2026-12-19` 与 `origin/main` 上的 blob 完全一致（依次为 `0c4be1caae1b36c10ee45333b39da9faf74453a5`、`99eb5b61645afddb50b1d99e9c6cc0bdf54706a7`、`a6042c0b5c6e3e1a4ea1b0c3d5e6a5902f29c657`）。这些演进后的 blob 虽不同于 #4046 提交 blob，但后续 #4251/#4257 更新的是幂等 6 元组与 `-32020` 定义，并未移除 #4046 的新增内容。对三份当前 blob 的直接检查确认：Owner D/E 条目、`-32033` 的 Owner I/D/G/H 与披露前拒绝语义，以及 `-32035` 的 Owner H/G 与可重试存储锁/准入语义均仍然存在；协议错误与工具执行错误的区分也得到保留。因此，7 个 commit-to-main 精确一致路径，加上 3 个已演进但 release/main 完全一致的 registry 镜像，完整保留了 #4046 的全部 10 个路径语义。

## 3. #4338 — 路径级冲突与零丢失重放

- #4338 的第一父差异恰好修改三个路径：`.github/workflows/pr-gate.yml`、`scripts/check_bilingual_docs.py` 和 `scripts/test_check_bilingual_docs.py`。
- 在 `origin/main` 上真实执行 `git cherry-pick --no-commit ede6ed2f0bbcb26656a922be7a37aa06cc5ed4fe`，唯一未合并路径为 `.github/workflows/pr-gate.yml`；两个 Python 路径均自动合并且无冲突。
- 仅将 `.github/workflows/pr-gate.yml` 从 main 侧 HEAD 恢复（与 ART 实现的路径级 `ours` 操作一致）后，暂存重放结果仍保留两个 Python 路径，共 32 行新增、1 行删除。随后双语检查器回归套件通过：38 项测试，结果 `OK`。
- 被丢弃的 workflow hunk 已由 main 当前 gate 架构取代。#4338 修改的旧 `trusted_ref` / `Release Boarding Preflight` bootstrap 代码块已不存在于 main 的 `.github/workflows/pr-gate.yml`；main 改由 `PR Base Release Guard` 条件（workflow 第 688–705 行）及 `scripts/ci/check_pr_base_release_guard.py`（第 304–314 行）执行显式 `allow-main-base` 例外。对应专项测试通过：56 项测试，结果 `OK`。因此，丢弃旧 bootstrap 的两行调整不会移除 main 当前的 main-base 例外行为。
- 保留的 `check_bilingual_docs.py` 变更使 `push` 事件跳过仅依赖 PR 正文的 normative-root departure 检查；新增测试同时确保未经批准的 `pull_request` 删除仍严格失败。这些保留变更在模拟重放树上通过了 38 项测试。

## 4. ART 冲突对账语义

- 在 `4ce2814e0dd6:scripts/ci/_release_train_conflict_reconciliation.py` 中，`apply_conflict_reconciliation()` 仅将排序后的 `unmerged_files` 从当前 `HEAD` 恢复（第 191–218 行）。它会确认索引中不再存在未解决路径，然后提交剩余暂存变更（第 209–240 行）；只有暂存差异为空时才执行 `cherry-pick --skip`（第 219–229 行）。
- ART 回归测试 `test_verified_supersedes_evidence_still_reconciles_ours_with_audit` 明确断言：冲突文件保留 main 的 hotfix 内容，而 victim 的非冲突文件及 superseder 文件仍然落地（第 494–533 行）。这与 #4338 实际 cherry-pick 形态一致：丢弃一个 workflow 路径，保留两个 Python 路径。
- supersedes 标记不能单独作为可信依据。ART 将 review evidence 绑定到 PR head 与 merge commit，校验 PR 正文 SHA-256 摘要后才提取被替代提交引用（`_evidence_matches_item` / `_extract_verified_pr_body`，第 376–430 行；`_extract_superseded_commit_refs`，第 444–474 行）。只有 superseder 实际落地，被丢弃的 victim 才能作为已对账项保留；否则 ART 会 eject 未获支撑的 drop 并重建 staging（`eject_unbacked_supersedes_replays`，第 243–260 行）。

## 5. Wave C6 被替代提交清单

| PR | 被替代合并提交 | 对账证据 |
|---|---|---|
| `#4046` | `4aacef5c8a50af418d4ca5565c2a06a7b8d02cd8` | 7/10 个 #4046 提交 blob 与 `origin/main` 逐字节一致（其中 4 个在 `#4046`/`origin/main`/`origin/release/2026-12-19` 三方一致：一致性测试及 3 份 AID-2027-1211 Work Item 文件；3 个与 `origin/main` 一致：根目录/EN/zh-CN 的 `production-read-path-authority-and-restore-fence-gating-contract.md`）；其余 3/10（根目录/EN/zh-CN 的 `bmcp-operation-registry-and-error-crosswalk-contract.md`）在 `origin/release/2026-12-19` 与 `origin/main` 上经 #4251/#4257 演进为一致 blob，且完整保留 #4046 新增语义（Owner D/E、`-32033`、`-32035` 以及协议错误与工具执行错误区分）。 |
| `#4338` | `ede6ed2f0bbcb26656a922be7a37aa06cc5ed4fe` | 真实重放仅在 `.github/workflows/pr-gate.yml` 冲突；两个 Python 路径保留并通过测试；被丢弃的 workflow hunk 在 main 上已过时，且其 `allow-main-base` 行为由 main 当前 guard 覆盖。 |

Wave C6 PR 正文包含两个完整提交 ID 的 `aimba-supersedes-commit` 标记，并使用 `no-issue-required` 标签。ART 是否接受仍取决于独立验签的 review-evidence 绑定及 superseding PR 最终落地。

## 6. 范围与安全

- 本次对账仅新增规范报告及其 EN/zh-CN 镜像。不修改 `.github/workflows/pr-gate.yml`、脚本、生产源码、`crates/**`、`benchmarks/**`、`*.rs` 或 `Cargo.*`。
- 本报告不执行合并、workflow 重跑、特权命令或发布晋级。Wave C6 仅为审计记录；晋级仍由 Release Train 负责。
