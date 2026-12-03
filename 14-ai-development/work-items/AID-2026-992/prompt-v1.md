---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Executed prompt snapshot

One request produced this work item. Its binding constraints, verbatim:

- 背景：`#2423` 已合并（`216e8eba`），但它只带进了 registry 一行；
  `GOV-DOC-002` 的另外三处修复停在分支 `lane-gov/metadata2` 上（提交
  `7ca2e5c9a9`、`dfbc28553c`），没有 open PR 承接。三处是：
  - `DM-14` 计数不一致
  - `DM-10` 悬空 `approved_version`
  - `DM-02` 非法枚举
- 把这三处修复整理成一条干净的 PR 并合并。
- 剔除范围外内容：只要 `DM-14` / `DM-10` / `DM-02` 三处；分支上夹带的其它主题
  改动不得进入新 PR。
- 本地复现并验证：`python -X utf8 scripts/check_document_management.py
  --require-changed <base>` 退出 0；检查脚本自测全绿；
  `cargo fmt --all -- --check` 退出 0。
- 补 AID + claim（探空号，避开 AID-2026-986），push `lane-gov/metadata3`，
  开一条 PR，三绿后 squash 合并。
- 合并后验收：等下一个 push run 的 `GOV-DOC-002 metadata checks` 完成，
  确认 conclusion=success。
