---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-4123-issue-4125.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-4123-issue-4125.md"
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
        - "14-ai-development/reports/convergence-pr-4123-issue-4125.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-27"
      last_verification_note: "PR #4123（350c0e6dd946f7a8a85c594cc19d5306d821de84）的非回溯 Schema V2 合并收敛验证：2 个冲突路径的 main/release mode 与 blob 完全一致；其余 3 个工作项路径已存在于 release；采用 release 侧解决冲突后的 merge-tree 结果与 release tree 完全相同。"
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
    canonical_scope: "PR #4123 合入 release/2026-12-27 的合并重放收敛验证记录。"
    canonical_scope_id: "ai-development/convergence-pr-4123-issue-4125"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4123"
      - "issue-4125"
      - "release-2026-12-27"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# 合并重放收敛验证 — PR #4123（Issue #4125）

- **跟踪 Issue**：#4125（当前 `OPEN`；仅保留 `Refs #4125`，本记录不关闭 Issue）
- **关联提交**：PR #4123（`350c0e6dd946f7a8a85c594cc19d5306d821de84`）
- **提交父节点**：`db7896ac731e0b89a29425bfbfc15b740c0d928e`
- **目标 Main 基线**：`origin/main`（`579d047f57f3f370af9b919e02e9bc47eaed16f3`）
- **目标 Release 分支**：`origin/release/2026-12-27`（`7b5019500d199aa75ae0d2ff17e4b06e56fbfd8b`）
- **目标 Release Tree**：`001e89f15f420ffaaf9a71f74f7ea417d3a18216`

## 验证摘要

- 显式三方 merge-tree 检查识别出 **2 个冲突路径**。每个冲突路径在 `origin/main` 与 `origin/release/2026-12-27` 之间均具有完全一致的 `(mode, blob_oid)`；保留当前共同版本，不重放较旧源提交中的文件版本。

| 冲突路径 | Mode | Main blob = release blob |
|---|---|---|
| `scripts/ci/fast_track/owner_ack_validator.py` | `100644` | `e60b8d5813ed062f68847c027d95069314c63964` |
| `tests/ci/fast_track/test_owner_ack_validator_http406.py` | `100644` | `15448c95bf50794e86688503bc87436b3c772079` |

- 其余 **3 个非冲突路径**为 `AID-2026-1874` 工作项记录。它们不在当前 `origin/main` 中，但与目标 Release blob 完全一致（`1818cb5f7366096ccc7368e0aad3c3f68002d379`、`5fa8379f0664815d40e15aed062c4ab1948d3f82`、`85c1f5e8c7d41658a351d50136c0af6cf261dbc0`）。明确保留这些仅存在于 release 的记录。
- 使用 Release 侧冲突解决（`-X ours`）重新运行 merge-tree，退出码为 `0`，结果 tree 为 `001e89f15f420ffaaf9a71f74f7ea417d3a18216`，与目标 Release tree 完全相同。由此验证净 tree 漂移为零（`+0/-0`），无需修改业务文件。
- 本验证 PR 仅新增三份镜像工作记录；不修改业务/源代码文件，也不触碰 `crates/**`。
