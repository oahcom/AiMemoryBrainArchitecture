---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-472/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt recorded from the operator-supplied authorization for Issue #1498 Fix B; repository application, local validation, CI, independent review, merge, and Owner acceptance are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-472"
      - "Issue #1498"
      - "session identity preflight"
      - "declaration identity"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-472 — Issue #1498 Session Identity preflight Fix B

## 1. 授权目标

本工作项承接 Issue #1498 的审计与第一批修复。
本批只实施 Fix B：修复声明身份完整性 preflight 的三处缺口。
实现目标是让声明引用、证据对象变化和条目删除均进入正确的重验路径。
不得将本批描述为 Fix A，也不得扩大到未授权的字段族覆盖工作。

## 2. 固定基线与执行对象

- 仓库：`oahcom/AiMemoryBrainArchitecture`。
- 交付分支：`fix/aid-446-identity-preflight`。
- 已提供分支 Head：`6051cc2ef4f69ef848e1543d1e3d1e671d861002`。
- Claim ref：`refs/heads/aid-claims/AID-2026-472`。
- Claim commit：`c1cac1cd983a8284d25fdfe92782f70a473a9bc7`。
- 基线参考：`b3a8e7f625872bdfb26882aa9596db202183d53a`。
- 若 PR 实际 base 与该参考不同，以 PR 实际 base 为准。
- 目标 Issue：`#1498`。
- 日期：`2026-11-30`。

## 3. 本批实现范围

- 修改 `scripts/ci/check_session_identity.py`。
- 修改 `scripts/ci/test_check_session_identity.py`。
- `_identity_pair()` 必须把 `session_evidence_ref` 纳入身份元组。
- 通过 Git 对象身份比较 evidence 文件，不读取未提交工作树字节。
- 区分 evidence 路径不存在与 evidence blob 内容不同。
- preflight 比较 base 与 head 的条目键并集。
- base 有条目而 head 删除该条目时，产生 `SESSION_EVIDENCE_ENTRY_REMOVED`。
- 整个 manifest 从 head 树删除时，产生 manifest 级 `SESSION_EVIDENCE_ENTRY_REMOVED`。
- 对 head 中每个 `RECORDED` 条目比较 base/head evidence blob identity。
- evidence 新增、删除或内容变化时，强制重新验证相应声明。
- head evidence 不存在或引用无效时，产生 `SESSION_EVIDENCE_REF_INVALID`。
- 相同 base/head 状态不得产生虚假的 changed entry。
- 删除检测属于 preflight 专用语义，不得改变 baseline ratchet 语义。

## 4. 不得改变的既有契约

- 不改变 `_entry_violations()` 的语义。
- 不改变兼容函数签名。
- 不修改 `scripts/ci/baselines/session-identity.txt` 的任何既有条目。
- 不修改 workflow、job、required context 或 branch protection。
- 不增加第三方依赖。
- 不把未提交工作树内容当作 Git evidence blob。
- 不改变既有两行 preflight 结果输出格式。

## 5. 回归测试与验收

新增七项回归测试，覆盖：
1. `session_evidence_ref` 变化触发重验。
2. 整条 session-evidence entry 删除可见。
3. 整个 manifest 删除可见。
4. evidence 内容改写并删除身份声明行时可见。
5. evidence 仅换行表示变化时触发重验但不误报缺失身份。
6. base 无 evidence、head 新增 evidence 时触发重验。
7. base/head 完全相同时返回零 changed entries、零 violations。

验收使用执行代理提供的实测记录：
- `python -m unittest scripts.ci.test_check_session_identity`：48 tests，OK。
- `check_document_management.py --require-changed <base>`：exit 0。
- `check_manifest_blob_pins.py --commit 6051cc2e`：exit 0，671 pins verified。
- `check_repository_hygiene.py --base <base> --head 6051cc2e`：exit 0，0 new paths，0 review-contract violations。
- `check_test_reachability.py`：exit 0，108/108。
- `check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json`：exit 0，new regressions 0。
- `check_session_identity.py --baseline scripts/ci/baselines/session-identity.txt`：exit 0，89 baselined，0 new。
- `check_session_identity.py --preflight --base-ref <branch base>`：exit 0，0 changed entries，0 violations。

以上为执行代理报告的本地结果；不得将其改写成 GitHub Actions 已通过或独立复验。

## 6. 审计结论与明确延期

- blob-pin 检查器六类守恒成立，671 个已识别 pin 全部 VERIFIED。
- 当前 blob-pin 检查器只枚举 `*blob_sha256*` 字段。
- `blob_sha`、`prompt_file_blob_sha`、`source_blob_sha`、`restored_blob_sha`、`frontmatter_blob_sha`、`git_blob_sha`、`en_mirror_blob`、`zh_cn_mirror_blob` 等字段族尚未纳入覆盖闭包。
- 上述字段族覆盖、未知字段 fail-closed 与 `coverage:` 汇总属于 Fix A，留待下一批。
- exact-set ratchet 的 `fixed → FAIL` 是定义行为，不作为本批缺陷。
- `precheck_pr_body.py` 的本地文件存在性不等于已提交树存在性，登记为后续批次。
- 本批不改变任何 baseline 既有条目。
- 本批不修改 workflow。
- 本批不声称 Issue #1498 已关闭。

## 7. 避让清单

本批不得吸收、改写或顺带处理以下 Issue 的工作范围：
`#1499`、`#1613`、`#1743`、`#1763`、`#1747`、`#1704`、`#1746`、`#1750`、`#1765`、`#1752`、`#1772`、`#1753`、`#1736`、`#1735`、`#1580`。

交付边界仅为两个既有脚本文件、本工作项三件套与 `INDEX.md` 新增一行。
所有未明确列入本批的实现、审计扩展和治理动作均不在授权范围内。

