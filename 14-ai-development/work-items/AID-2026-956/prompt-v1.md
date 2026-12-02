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

One request produced this work item. Its binding constraints, verbatim (condensed):

- 本轮只修 `scripts/ci/check_work_item_manifest_schema.py` 里两个已取证、上一轮未被裁决覆盖的缺陷：
  `is_ac4()` 用 `"documentation"` 子串做 AC4 分类（约 `:429-430`），以及 `paths =
  args.root.glob(GLOB)` 让 `--tree` 只影响内容校验、文件集合仍来自工作区（约 `:1392`，配合 `:1482`）。
- 先取证：两个缺陷各写一个修复前失败、修复后通过的最小复现（测试文件，不是脚本注释）。
  缺陷 1 断言 `is_ac4()` 只对「缺 `documentation` 键」返回 True，对
  `documentation[4].path not in git tree` 返回 False；缺陷 2 造「工作区有 A、`--tree HEAD` 树里没有 A」
  的场景，断言 `--tree` 模式文件集合只来自该树。
- `is_ac4()` 改成结构化判定（按错误对象类型/字段），不得继续用子串匹配。
- 文件集合改为从 `--tree` 解析，工作区模式保持向后兼容。
- 回归：`--tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json` 的
  `AC4 violations` / `Other schema violations` / `regressions` 三个数字必须逐条可解释。
- `python -X utf8 scripts/test_check_work_item_manifest_schema.py` 必须全绿，新增复现测试在其中。
- 不得借这次修改消掉 AID-2026-823 / AID-2026-946 的 8 条 `new_manifest_noncompliance`。
- 共享 checkout 只读；`git worktree add --force -B fix/manifest-schema-gate <目录> origin/main`；
  不改 baseline / allowlist / required-context / `.github/**` / 任何 work item 的 manifest；
  不 push、不开 PR、不 merge。
- 设计判断（结构化判定怎么做、向后兼容怎么保）交 ChatGPT（`chatgpt-session-ops`）。
