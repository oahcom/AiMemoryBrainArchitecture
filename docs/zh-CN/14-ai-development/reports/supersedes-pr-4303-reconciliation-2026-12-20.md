---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/supersedes-pr-4303-reconciliation-2026-12-20.md"
    en: "docs/en/14-ai-development/reports/supersedes-pr-4303-reconciliation-2026-12-20.md"
    zh-CN: null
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
        - "14-ai-development/reports/supersedes-pr-4303-reconciliation-2026-12-20.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-20"
      last_verification_note: "已针对 origin/release/2026-12-20 (315b6920b11f23fe67dfb79f51588558fcd81096) 核验：#4303 及干净的替代记录 #4330、#4356、#4357 均为其祖先；已合并的 PR #4388（0debcf2985c26a038dba686df8e26794be792417）同时包含针对 27cfd2cf2da0508a7efb6a5e746615be8608c1e1 的 supersedes 与 retroactive-attestation 声明，因此不将其作为无条件退役证据。"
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 对账记录：在 `release/2026-12-20` 正式替代 PR `#4303`（`5355e4de8876`）

- **代码仓库：** `oahcom/AiMemoryBrainArchitecture`
- **目标分支：** `release/2026-12-20`
- **基线提交：** `315b6920b11f23fe67dfb79f51588558fcd81096`
- **日期：** `2026-12-20`（`2026-12-19` UTC）
- **被替代提交：** `5355e4de8876f83e02e752d1e234cef8873b0fb4`（PR `#4303`）
- **范围：** 纯治理文档对账记录，正式替代 PR `#4303`，使发布列车停止将 `#4303` 与已回退的裸提交 `27cfd2cf2da0508a7efb6a5e746615be8608c1e1` 配对（`attested_pair_a_ejected_atomic_rollback:#bare`）。本 PR **不包含** `aimba-retroactive-attestation` 标记，且不修改任何既有文件。

## 1. 替代 PR `#4303` 的原因

PR `#4303`（`5355e4de8876f83e02e752d1e234cef8873b0fb4`，合入于 `2026-12-18T15:01:35Z`）在其 `aimba-retroactive-attestation` 区块中将以下三笔提交捆绑在一起：

- `541538165238398efff9a42b5ea66b3158a9ec80`（PR `#4102`）
- `70feb7d628adfb6a7e0369904de0df52be3304a2`（PR `#4192`）
- `27cfd2cf2da0508a7efb6a5e746615be8608c1e1`（裸提交）

由于发布列车仍将 `#4303` 视为 `27cfd2cf2da0508a7efb6a5e746615be8608c1e1` 的有效背书提交，列车反复将 `#4303` 与该已回退裸提交配对并触发弹回（`attested_pair_a_ejected_atomic_rollback:#bare`）。

## 2. `#4303` 原捆绑提交的处置明细

| 40 位提交 SHA | 原始来源 | 是否为 `release/2026-12-20` 祖先 | 当前处置状态 |
| --- | --- | --- | --- |
| `541538165238398efff9a42b5ea66b3158a9ec80` | PR `#4102` | `true`（`rc=0`） | 已由合入的 PR `#4385`（`60d38f1fe5e4bf95847b8597fa5c2bc45b0c8036`）干净回溯背书。 |
| `70feb7d628adfb6a7e0369904de0df52be3304a2` | PR `#4192` | `true`（`rc=0`） | 已由合入的 PR `#4385`（`60d38f1fe5e4bf95847b8597fa5c2bc45b0c8036`）干净回溯背书。 |
| `27cfd2cf2da0508a7efb6a5e746615be8608c1e1` | 裸提交 | `true`（`rc=0`） | 干净的替代记录为：`#4330`（`9483a79ca80f978c43ff25d6b5b2af1793ed6015`）、`#4356`（`c3269549db1323dc6c554f14304e1e366f24a019`）及 `#4357`（`a311d4f7ad26aec47ea121e726e616fa0cfb45b6`）。PR `#4388`（`0debcf2985c26a038dba686df8e26794be792417`）另行说明其证据限定，不计作干净证据。**严禁再次应用。** |

## 3. PR `#4388` 的证据限定

已合并的 PR `#4388`（`0debcf2985c26a038dba686df8e26794be792417`）针对同一历史提交 `27cfd2cf2da0508a7efb6a5e746615be8608c1e1` 作出了两项声明：其包含 `aimba-supersedes-commit: 27cfd2cf2da0508a7efb6a5e746615be8608c1e1`，同时其 `aimba-retroactive-attestation` 区块的 `"attested_commits"` 条目也列出了 `27cfd2cf2da0508a7efb6a5e746615be8608c1e1`。本记录明确披露这两项并存的声明，因此本 PR **不将** `#4388` 作为无条件、干净的退役证据。

对 `27cfd2cf2da0508a7efb6a5e746615be8608c1e1` 的退役依据是干净的替代记录 `#4330`、`#4356`、`#4357`，以及下述明确的禁止重新应用规则，而不是 `#4388`。

## 4. 不重复背书声明

本对账记录刻意省略任何 `aimba-retroactive-attestation` trailer 或 HTML 注释。PR `#4399` 本身仅严格登记 `aimba-supersedes-commit: 5355e4de8876f83e02e752d1e234cef8873b0fb4`，以正式替代 PR `#4303`；它不包含 `aimba-retroactive-attestation` 区块，也不会对 `27cfd2cf2da0508a7efb6a5e746615be8608c1e1` 重新背书或重新应用。明确规则是：不得通过本对账记录重新应用或重新背书该历史提交。
