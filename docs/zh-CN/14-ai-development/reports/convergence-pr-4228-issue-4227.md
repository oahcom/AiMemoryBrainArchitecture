---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-4228-issue-4227.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-4228-issue-4227.md"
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
        - "14-ai-development/reports/convergence-pr-4228-issue-4227.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Records historical cherry-pick conflicts and exact main/release blob parity; the original commit is a release ancestor, not a main ancestor. The documentation-only combiner net diff was applied in a detached origin/main worktree with zero conflicts; this does not claim the historical source commit itself replays cleanly."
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
    canonical_scope: "Conflict-aware combine replay record for historical PR #4228 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-4228-issue-4227"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4228"
      - "release-2026-12-29"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# PR #4228 冲突感知 Combine 重放记录

## 范围与目的

- **历史目标 PR**：`#4228` — ci(governance): harden hotfix/* lineage anti-smuggling guard and codify §11.2 rules
- **目标提交**：`db375bfcd6bbeaac3171ba372d3a61ec5ec2ac46`
- **历史追溯认证 PR**：`#4638`（一对一历史认证载体）
- **关联 Issue**：#4227
- **已核验 `origin/main` 基线**：`0ddc325d33760f9c863a07938922958ec06d9444`
- **已核验 `origin/release/2026-12-29` 基线**：`e9daece63d09f409519829e12d09fd2d702a0ab2`
- **祖先关系**：目标提交是 release 基线的祖先，但不是 main 基线的祖先。

## 直接 Cherry-pick 结果

在两个已核验基线上执行 `git cherry-pick --no-commit db375bfcd6bbeaac3171ba372d3a61ec5ec2ac46` 均因冲突失败：

- `origin/main`：5 个未合并路径。
- `origin/release/2026-12-29`：5 个未合并路径。目标提交已经是该 release 基线的祖先，因此这里的冲突来自在后续文件已演进的后代提交上重复应用历史补丁，并不表示该提交未进入 release。

下表记录直接 cherry-pick 到 `origin/main` 时所有冲突路径的 `(mode, blob_oid)` 一致性。Blob ID 缩写为 12 位十六进制；同时核验了文件 mode。`EXACT_MATCH` 表示两个引用的 mode 与 blob 完全相同；`DIFFERENT` 表示当前文件状态存在差异。

| Conflict path | origin/main blob | origin/release/2026-12-29 blob | Parity |
| --- | --- | --- | --- |
| `.github/workflows/pr-gate.yml` | `295efef524e4` | `a31c3f375dd7` | `DIFFERENT` |
| `14-ai-development/PR-GOVERNANCE-001.md` | `752750d1b246` | `5e58ec7e9c0e` | `DIFFERENT` |
| `scripts/ci/check_pr_base_release_guard.py` | `3cdb6c63a917` | `84b390c81ae0` | `DIFFERENT` |
| `scripts/ci/test_check_pr_base_release_guard.py` | `6b750967612c` | `17e762a885e0` | `DIFFERENT` |
| `scripts/ci/test_check_release_boarding_preflight.py` | `ABSENT` | `f448ef32cec7` | `DIFFERENT` |

**一致性结果**：main/release 之间有 0/5 个冲突路径字节完全一致，另有 5 个路径不同。对历史目标提交不作 100% 一致或零漂移声明。

## 收敛边界与重放

本 PR 是纯文档 Combine 核验记录。其净差异仅新增三份 LF 换行的三语核验记录（本文及 EN/zh-CN 镜像），不会重新应用或改写历史源提交。本 PR 唯一的重放声明，是已在隔离工作树中对所述 `origin/main` 基线独立测试这三文件净差异的应用结果。这**不**表示历史目标提交本身能够无冲突地 cherry-pick 到 main。

- 本 Combine PR 的业务 / CI / 生产源代码修改：`0`。
- `crates/**` 修改：`0`。
- 历史源提交：保持不变且不可改写。

## Combine 指令

`Aimba-Combine-With-Commit: db375bfcd6bbeaac3171ba372d3a61ec5ec2ac46`
