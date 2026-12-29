---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-4250-issue-4243.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-4250-issue-4243.md"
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
        - "14-ai-development/reports/convergence-pr-4250-issue-4243.md"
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
    canonical_scope: "Conflict-aware combine replay record for historical PR #4250 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-4250-issue-4243"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4250"
      - "release-2026-12-29"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# PR #4250 冲突感知 Combine 重放记录

## 范围与目的

- **历史目标 PR**：`#4250` — docs(ssot-2): arbitrate phase1 crypto verification, grace, canonical framing & snapshot/managed-region hashes
- **目标提交**：`899fb01f542c67667729b2d34357600cb077a056`
- **历史追溯认证 PR**：`#4646`（一对一历史认证载体）
- **关联 Issue**：#4243
- **已核验 `origin/main` 基线**：`0ddc325d33760f9c863a07938922958ec06d9444`
- **已核验 `origin/release/2026-12-29` 基线**：`e9daece63d09f409519829e12d09fd2d702a0ab2`
- **祖先关系**：目标提交是 release 基线的祖先，但不是 main 基线的祖先。

## 直接 Cherry-pick 结果

在两个已核验基线上执行 `git cherry-pick --no-commit 899fb01f542c67667729b2d34357600cb077a056` 均因冲突失败：

- `origin/main`：11 个未合并路径。
- `origin/release/2026-12-29`：16 个未合并路径。目标提交已经是该 release 基线的祖先，因此这里的冲突来自在后续文件已演进的后代提交上重复应用历史补丁，并不表示该提交未进入 release。

下表记录直接 cherry-pick 到 `origin/main` 时所有冲突路径的 `(mode, blob_oid)` 一致性。Blob ID 缩写为 12 位十六进制；同时核验了文件 mode。`EXACT_MATCH` 表示两个引用的 mode 与 blob 完全相同；`DIFFERENT` 表示当前文件状态存在差异。

| Conflict path | origin/main blob | origin/release/2026-12-29 blob | Parity |
| --- | --- | --- | --- |
| `09-security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract.md` | `7d116c24d7de` | `7d116c24d7de` | `EXACT_MATCH` |
| `docs/en/06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md` | `6fdb9c55df7c` | `6fdb9c55df7c` | `EXACT_MATCH` |
| `docs/en/06-memory-context/context-versioning.md` | `8e8a2c5b7f07` | `8e8a2c5b7f07` | `EXACT_MATCH` |
| `docs/en/07-agent-integration/applied-evidence-contract.md` | `aaa5d072864c` | `e2105f8e82b5` | `DIFFERENT` |
| `docs/en/07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md` | `0a5b11defc2d` | `e30e804e803a` | `DIFFERENT` |
| `docs/en/09-security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract.md` | `14a005f1dc45` | `14a005f1dc45` | `EXACT_MATCH` |
| `docs/zh-CN/06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md` | `d9552cf9e129` | `d9552cf9e129` | `EXACT_MATCH` |
| `docs/zh-CN/06-memory-context/context-versioning.md` | `d2dce4b47dbb` | `d2dce4b47dbb` | `EXACT_MATCH` |
| `docs/zh-CN/07-agent-integration/applied-evidence-contract.md` | `8af13add39c0` | `7477ab7d53c0` | `DIFFERENT` |
| `docs/zh-CN/07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md` | `05fa755b624a` | `0c5ca1dd4b1a` | `DIFFERENT` |
| `docs/zh-CN/09-security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract.md` | `9c8900138df1` | `9c8900138df1` | `EXACT_MATCH` |

**一致性结果**：main/release 之间有 7/11 个冲突路径字节完全一致，另有 4 个路径不同。对历史目标提交不作 100% 一致或零漂移声明。

## 收敛边界与重放

本 PR 是纯文档 Combine 核验记录。其净差异仅新增三份 LF 换行的三语核验记录（本文及 EN/zh-CN 镜像），不会重新应用或改写历史源提交。本 PR 唯一的重放声明，是已在隔离工作树中对所述 `origin/main` 基线独立测试这三文件净差异的应用结果。这**不**表示历史目标提交本身能够无冲突地 cherry-pick 到 main。

- 本 Combine PR 的业务 / CI / 生产源代码修改：`0`。
- `crates/**` 修改：`0`。
- 历史源提交：保持不变且不可改写。

## Combine 指令

`Aimba-Combine-With-Commit: 899fb01f542c67667729b2d34357600cb077a056`
