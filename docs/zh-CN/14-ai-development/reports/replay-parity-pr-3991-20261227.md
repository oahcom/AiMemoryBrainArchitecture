---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/replay-parity-pr-3991-20261227.md"
    en: "docs/en/14-ai-development/reports/replay-parity-pr-3991-20261227.md"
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
        - "14-ai-development/reports/replay-parity-pr-3991-20261227.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-27"
      last_verification_note: "release/2026-12-27 下 PR #3991（655baa6ab065）对 origin/main 的重放对齐冲突清单核验；记录 10 个冲突路径，不改写正文。"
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
    canonical_scope: "PR #3991 相对 origin/main 的重放对齐冲突清单记录。"
    canonical_scope_id: "ai-development/replay-parity-pr-3991-20261227"
    canonical_scope_keywords:
      - "replay-parity"
      - "pr-pr"
      - "release-2026-12-27"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 重放对齐冲突清单核验 — PR #3991（2026-12-27）

- **源提交**：PR `#3991`（`655baa6ab065d59a6a4e0f69d5d74b3ae3578c43`，父提交 `2e26c1a4689af9983cf9b617dfe7c529530c7d16`）
- **目标 Main 基线**：`origin/main`（`c44baccb30642f1b17e3bf8bd81142e51f2e2375`）
- **发布基线**：`release/2026-12-27`（`23f8733e924451ce7f54b2dfbc985272b63ca115`）

## 实测事实

- `git merge-tree --write-tree --merge-base=655baa6ab065d59a6a4e0f69d5d74b3ae3578c43^ origin/main 655baa6ab065d59a6a4e0f69d5d74b3ae3578c43` 退出码 `1`，共 `10` 个冲突路径：`7` 个内容冲突与 `3` 个修改/删除冲突。
- 内容冲突路径：`01-system-architecture/system-overview.md`、`docs/en/01-system-architecture/system-overview.md`、`docs/zh-CN/01-system-architecture/system-overview.md`、`docs/en/00-governance/bilingual-semantic-parity-and-v1.2-adoption-contract.md`、`docs/zh-CN/00-governance/bilingual-semantic-parity-and-v1.2-adoption-contract.md`、`docs/en/02-domain-model/belief-revision-and-evidence-retraction-protocol.md`、`docs/zh-CN/02-domain-model/belief-revision-and-evidence-retraction-protocol.md`。
- 修改/删除冲突路径（main 已删除、#3991 修改）：`01-system-architecture/cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md` 及其 `docs/en`、`docs/zh-CN` 对应文件。
- 根因：main 与 release 各自推进了相同的决策元数据行（`decision_status`、`steward`、`Source revision`、审批元数据）。在 main 上这些值较新；release 仍保留 `#3991` 的 `Under-Review` 元数据及后续 release 内容。两侧在这些路径上都不构成零漂移超集。
- 由于 `origin/main` 与 `release/2026-12-27` 在上述双语镜像路径上的 blob 不同，release 侧组合提交无法满足 `#3991` 所需的精确 `(mode, blob_oid)` 对齐回退；本记录不声称存在纯内容组合。

## 后续要求

- 需先在 main/release 上对账元数据分歧（采用权威状态与指针值），再记录新的组合绑定。本记录不修改任何正文内容。
