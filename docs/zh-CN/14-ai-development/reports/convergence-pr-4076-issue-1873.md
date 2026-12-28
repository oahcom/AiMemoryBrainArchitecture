---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-4076-issue-1873.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-4076-issue-1873.md"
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
        - "14-ai-development/reports/convergence-pr-4076-issue-1873.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-27"
      last_verification_note: "PR #4076（2bba3b192b18b99d3620fb552a4d401d19dc3c20）的非回溯 Schema V2 合并收敛验证：4 个冲突路径的 main/release mode 与 blob 完全一致；其余 5 个路径已存在于 release；采用 release 侧解决冲突后的 merge-tree 结果与 release tree 完全相同。"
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
    canonical_scope: "PR #4076 合入 release/2026-12-27 的合并重放收敛验证记录。"
    canonical_scope_id: "ai-development/convergence-pr-4076-issue-1873"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4076"
      - "issue-1873"
      - "release-2026-12-27"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# 合并重放收敛验证 — PR #4076（Issue #1873）

- **跟踪 Issue**：#1873（当前 `OPEN`；仅保留 `Refs #1873`，本记录不关闭 Issue）
- **关联提交**：PR #4076（`2bba3b192b18b99d3620fb552a4d401d19dc3c20`）
- **提交父节点**：`80de0d3468c9c8c862da560b0fb3bf64e9c46640`
- **目标 Main 基线**：`origin/main`（`579d047f57f3f370af9b919e02e9bc47eaed16f3`）
- **目标 Release 分支**：`origin/release/2026-12-27`（`7b5019500d199aa75ae0d2ff17e4b06e56fbfd8b`）
- **目标 Release Tree**：`001e89f15f420ffaaf9a71f74f7ea417d3a18216`

## 验证摘要

- 显式三方 merge-tree 检查识别出 **4 个冲突路径**。每个冲突路径在 `origin/main` 与 `origin/release/2026-12-27` 之间均具有完全一致的 `(mode, blob_oid)`；保留当前共同版本，不重放较旧源提交中的文件版本。

| 冲突路径 | Mode | Main blob = release blob |
|---|---|---|
| `08-bmcp-protocol/protocol-index.md` | `100644` | `3c2b2c600c57cc23c3c25e253093a7582f29faff` |
| `08-bmcp-protocol/protocol-index.zh-CN.md` | `100644` | `d350cfc181cbb6a3b90779a605269f7d741bca59` |
| `docs/en/08-bmcp-protocol/protocol-index.md` | `100644` | `22836eafd775cca585aae3cf6f24829d599751e9` |
| `docs/zh-CN/08-bmcp-protocol/protocol-index.md` | `100644` | `558617b001972da2e28f98fb439a33bd3c370ebb` |

- 其余 **5 个非冲突路径**已在目标 Release 中存在：两份 Umbrella #1873 台账文件在 main/release/source 中 blob 完全一致（`b0b671bceb21d2ee8f81d6850ac6add6ddff25b3`、`f2a32def4360e9ad5ae0844106a7ef04d9f5e82d`）；三个 `AID-2027-1243` 工作项文件不在当前 `origin/main` 中，但与 release blob 完全一致（`d609642a350b919fc0b272f8fad77d8387aecdcf`、`25b6e52124f5d1a2c14acf31350f82a2c6b24020`、`1bab973f249480052511986900a4f31427f96b9a`）。明确保留这些仅存在于 release 的记录。
- 使用 Release 侧冲突解决（`-X ours`）重新运行 merge-tree，退出码为 `0`，结果 tree 为 `001e89f15f420ffaaf9a71f74f7ea417d3a18216`，与目标 Release tree 完全相同。由此验证净 tree 漂移为零（`+0/-0`），无需修改业务文件。
- 本验证 PR 仅新增三份镜像工作记录；不修改业务/源代码文件，也不触碰 `crates/**`。
