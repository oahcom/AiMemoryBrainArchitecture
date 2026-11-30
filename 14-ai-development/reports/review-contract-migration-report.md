---
document_metadata:
  domain: ai-development
  role: review-report
  steward: AI Development Governance Steward
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-466/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The migration was executed by the delegated operator and the local gates were run; CI, independent review and Owner acceptance remain unverified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: review-contract-migration-issue-1701
    canonical_scope_keywords:
      - "Issue #1701"
      - "Review contract migration"
      - "Frozen inventory retirement"
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Issue #1701 Review Contract 迁移报告（review-contract migration report）

## 1. 目的与范围（Purpose and scope）

本报告记录 `oahcom/AiMemoryBrainArchitecture` 中 Issue #1701 的 review-contract 迁移。报告区分历史冻结清单、`main` 上并行迁移后仍然存在的问题，以及本分支上的最终状态。

本次迁移修复的是 review 元数据结构，并未执行或证明独立审查。对于没有记录独立审查的迁移记录，其状态仍为 `PENDING`。

## 2. 仓库与修订版本固定信息（Repository and revision pins）

- 跟踪 Issue：`#1701`
- Work item：`AID-2026-466`
- Pull request：`#1818`
- 冻结清单 commit：`9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`
- 初始测量基线：`58668e08f967b5a3190786e3840f5c9d3c1c5159`
- 最终 gate 基线：`3f4c0e1132fce8cf532a7c077c6556b736b537fe`
- 迁移分支：`fix/1701-review-contract-migration`
- 落地时的 head：`747a2a5876b733c02c5e9e71ddbe91af9e43aad7`

## 3. 三阶段清单（Three-state inventory）

| 状态 | 树中的 manifest 数量 | 仍然有效的身份记录 | 携带问题的路径数 |
|---|---:|---:|---:|
| 测量基线 `58668e08f`（Issue 冻结清单） | 223 | 1,137 | 177 |
| `origin/main` `b3a8e7f62`（#1781 和 #1825 合并后） | 233 | 1,111 | 151 |
| 本分支 head `747a2a587` | 234 | 0 | 0 |

冻结清单仍包含 1,137 条身份记录。Pull request #1781 和 #1825 在本分支合并之前迁移了 26 个 manifest，使剩余问题减少至分布在 151 个 manifest 中的 1,111 条身份记录。本分支清理了剩余的 1,111 条身份记录。最终树中不再存在任何问题。

## 4. 最终核算（Final accounting）

| 度量项 | 最终值 |
|---|---:|
| 冻结的历史身份记录 | 1,137 |
| 由本分支清理的身份记录 | 1,111 |
| 从 main 保留：由 #1781 和 #1825 迁移的 manifest | 26 |
| 剩余问题 | 0 |
| 基线中的身份记录行数 | 0 |

在 `main` 上迁移的 26 个 manifest 均予以保留，不计入本分支执行的迁移数量。在落地 head 上，基线文件 `scripts/ci/baselines/review-contract.txt` 不包含任何身份记录行。

## 5. 检查器契约与迁移语义（Checker contract and migration semantics）

权威验证器是 `scripts/ci/check_repository_hygiene.py`。它要求以下九个 review 键：

- `required`
- `status`
- `implementation_identity`
- `reviewer_identity`
- `evidence_refs`
- `blocker_reason`
- `exception_ref`
- `reviewed_base_sha`
- `reviewed_head_sha`

可接受的状态为 `NOT_REQUIRED`、`PENDING`、`BLOCKED` 和 `PASSED`，并须满足检查器针对各状态规定的不变量。本次迁移没有修改检查器，也没有放宽这些不变量。

本分支的结构迁移将历史 review 节点内容保留为注释，并为剩余的 1,111 条身份记录补齐所要求的九键映射。对于没有记录独立审查的条目，映射使用 `required: true`、`status: PENDING`、`implementation_identity: NOT_RECORDED`、`reviewer_identity: NOT_RECORDED`、空的 `evidence_refs`，以及值为 null 的 blocker、exception 和 reviewed-SHA 字段。

`main` 上的并行迁移按合并后的内容予以保留，包括其明确设置的 `required: false`、`status: NOT_REQUIRED`、`implementation_identity: NOT_AVAILABLE` 和 `reviewer_identity: NOT_ASSIGNED` 值。本分支没有覆盖这 26 个 manifest，也没有将本分支的生成器输出应用到这些 manifest。

## 6. 并行迁移与 claim 残留（Parallel migration and claim residue）

Pull request #1781（`46e125cca`）迁移了 M0-01 review-contract 债务，pull request #1825（`b3a8e7f62`）迁移了 M0-02 review-contract 债务。两者合计在本分支合并更新后的 `main` 之前迁移了 26 个 manifest。

在 GitHub REST API 配额耗尽期间，本分支创建了 `refs/heads/aid-claims/AID-2026-458`，其 `pull_request_number: null`。该未绑定 claim 从未授权任何 pull request。唯一性检查器以 `AID_ALREADY_CLAIMED` 和 `(pull request None)` 拒绝了该标识符。该 create-only claim ref 仍作为未绑定的 tombstone 保留；它不授予任何权限，也不阻碍 PR #1818。

随后，本分支通过 PR 绑定 claim 了 AID-2026-466：

- Claim ref：`refs/heads/aid-claims/AID-2026-466`
- Claim commit：`0230fbeee04b2486e90987acbbdb95327f69abb9`
- `pull_request_number`：`1818`
- Ledger：`work-item-claims`，位于 `422fc0ff1`

同一时间窗口内由并行会话占用的其他标识符包括 AID-2026-444、AID-2026-452、AID-2026-457、AID-2026-460、AID-2026-462、AID-2026-463、AID-2026-464 和 AID-2026-465。

## 7. 已执行的 gate 记录（Executed gate transcript）

以下结果是在推送的 head `747a2a5876b733c02c5e9e71ddbe91af9e43aad7` 上，以基线 `3f4c0e1132fce8cf532a7c077c6556b736b537fe` 为对照测得：

```text
check_line_endings.py                                  2504 files, 0 violations, rc 0
check_manifest_parse.py .                              235 manifests, 235 parsed, 0 failed, rc 0
check_repository_hygiene.py --base 3f4c0e11 --head 747a2a587
    review_contract_base_findings=1111  head_findings=0
    new_findings=0  baseline_growth=0  violation_count=0
    index membership directories=245 linked=245
    rc 0
check_session_identity.py --preflight --base-ref origin/main
    PASS, 0 violations
check_work_item_claims.py --pull-request 1818
    PASS, violations=0
check_work_item_uniqueness.py --pull-request 1818 --remote origin
    PASS, introduced=1 shared=234 duplicate_declarations=0 historical_reserved=0
precheck_pr_body.py --work-item AID-2026-466 --pull-request 1818
    PASS
```

`check_work_item_manifest_schema.py` 和 `check_work_item_documentation_links.py` 最近一次运行是在再早一个 merge 之前，结果均为 clean（`new regressions: 0`, `violations: 0`）。在最后两次 merge 之后，没有重新运行这两个检查。

## 8. 源文件位置（Source locations）

- `scripts/ci/baselines/review-contract.txt`
- `scripts/ci/check_repository_hygiene.py`
- `scripts/ci/migrate_review_contract.py`
- `scripts/ci/tests/test_migrate_review_contract.py`
- `14-ai-development/work-items/AID-2026-466/manifest.yaml`
- `14-ai-development/work-items/AID-2026-466/evidence.md`
- `14-ai-development/work-items/AID-2026-466/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-466/session-evidence.md`
- `14-ai-development/reports/review-contract-migration-report.md`

## 9. Post-merge amendment (2026-12-01)

The branch was merged with `origin/main` before landing, and the review contract was tightened in the same change. The measurements above were taken at the pre-merge head `747a2a587`; the landing tree retires the identity set of the then-current `main` instead (1,095 identities over 135 manifests), with the same outcome: `review_contract_head_findings=0`, `new_findings=0`, `baseline_growth=0`, `violation_count=0`.

Three corrections were applied on top of the original migration:

1. **One identity vocabulary.** `implementation_identity` records `NOT_AVAILABLE` and `reviewer_identity` records `NOT_ASSIGNED`; the retired literal `NOT_RECORDED` is no longer emitted anywhere in the tree. The earlier draft used `NOT_RECORDED` for both fields, which the gate could not distinguish from a real identity name.
2. **The gate reads the field.** `check_repository_hygiene.py` now rejects the retired literal and the other field's sentinel in every status, and rejects `NOT_ASSIGNED`, `NOT_AVAILABLE`, `NOT_RECORDED` and the invalid marker as identities under `PASSED`.
3. **Evidence and SHAs are resolved, not parsed.** `evidence_refs` entries must resolve to a blob in the reviewed tree, or to a `pull`/`issues`/`commit` URL under this repository; a review SHA must resolve to a real commit object. Text that merely looks like a reference is a violation.

Consequence for the record: the claim in the earlier draft that the change carries "no checker change" no longer holds. The checker and its tests are part of this change, and they are what keeps the retired literal from returning.
