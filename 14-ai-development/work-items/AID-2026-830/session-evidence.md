---
work_item_id: AID-2026-830
title: "fix(ci): add --prune to the work-item index renderer"
role: work-record
decision_status: Draft
verification_status: Unverified
canonical_status: Non-Canonical
normative_status: Informative
---

# AID-2026-830 — `--prune` for the work-item index renderer

## 1. Work identification

**AID-2026-830 未认领（UNCLAIMED）。** 本文件依任务书放置于
`14-ai-development/work-items/AID-2026-830/`，仅记录本工作项的执行证据与设计约束；
目录存在不代表该 AID 已被认领、批准或进入实施状态。

Repository: `oahcom/AiMemoryBrainArchitecture`
Base: `origin/main` at `9e9aa5312f73d95ee08eb85c78c7fa78ca183e7b`
Branch: `fix/2026-12-02-render-index-prune`

## 2. Prompt provenance

`prompt-v1.md` 是本任务书原文逐字快照，来源为**实际下发给子代理的任务书**。

- SHA-256: `af206aaefe9e1c13d139e4570cb3e25019caab7692767b15d41d9b0ac44c809a`
- bytes: `4360`
- git blob: `6bb6a449bb538d3dafe61829661c6e5a1fd2b4a4`
- provenance: `RECORDED_SNAPSHOT`

ChatGPT 会话侧原始裁决请求（`chatgpt-session-ops/scripts/accounts/acct3/replies/reply-6b0ce1c9-145330.md`）
在本会话内 **NOT_AVAILABLE**；只有它产出的 Owner 裁决（Q1 = 增加 `--prune`；
Q2 = B，与 #2189 保持两个独立 PR）进入任务书。

## 3. The defect

`render()` 是单向的：它收集已有行，算出 `missing`（有目录无行）并追加；
`missing` 为空时直接 `return text`。**"有行无目录"永远不会被处理**，而 `--check`
比较的两侧来自同一次只增不减的渲染，所以也检测不到。

实际证据（origin/main）：

```text
rows 332  uniq 332  dirs 331
phantom ['AID-2026-823']
missing []
```

`AID-2026-823` 是改号为 `AID-2026-828` 后留下的行，目录不存在；
`render_work_item_index.py --check` 返回 0，只有 `check_repository_hygiene.py` 抓到。

## 4. Design of `--prune`

- 判定集合是**目录**：`14-ai-development/work-items/AID-*`（`is_dir()`）。
  行 ID 不在该集合内 → 待删；在集合内 → 永不删除，无论单元格内容如何。
- 只删整行，不重排、不改格式、不动表头；删除后重新扫描，再走原有追加逻辑，
  因此一次调用可以同时删幻影行、补缺失行。
- `--prune` 单独出现 = 干跑：只打印 diff，`--write` 才落盘（退出码 1 表示有差异）。
- `--check` + `--prune` = 用法错误（退出码 2）：`--check` 永远只报缺失，语义不漂移。
- 安全阀 `MAX_PRUNE_ROWS = 5`：单次待删行数 > 5 抛 `PruneRefused`，CLI 打印
  `refusing to prune: ...` 并以 **退出码 3** 结束，文件一字节不改。

## 5. Verification (real output)

```text
$ python -X utf8 -m pytest scripts/test_render_work_item_index.py -q
...............                                                          [100%]
15 passed in 0.30s

$ python -X utf8 scripts/render_work_item_index.py --check
INDEX.md is up to date with 331 work-item directories
(exit 0)

$ python -X utf8 scripts/render_work_item_index.py --prune     # dry run, before --write
--- 14-ai-development/work-items/INDEX.md
+++ 14-ai-development/work-items/INDEX.md (rendered)
@@ ...
-| [AID-2026-823](AID-2026-823/manifest.yaml) | ... |
```

默认行为零变化的证据：`test_phantom_row_survives_the_default_render` 断言
`render(root) == 原文`（含幻影行）；`render_work_item_index.py --check` 在本分支
改动前后都是 exit 0，`render()` 无 `--prune` 时走的是同一条追加路径。

`python -X utf8 -m pytest scripts/ci/tests -k render -q` 在 `scripts/ci/tests`
下收集不到 render 测试（63 deselected）：该目录只有 review-contract 两个文件，
渲染器测试自仓库建立以来就在 `scripts/test_render_work_item_index.py`，
由 `.github/workflows/document-management.yml:218` 执行。因此新增测试放进该既有文件，
而不是新开文件（新文件还会触发 `check_test_reachability.py` 的 stem 冲突规则）。

`python -X utf8 scripts/ci/check_test_reachability.py` 在**本分支与干净 origin/main
上都** exit 1，唯一红项是 `scripts/ci/test_red_required_merges_debt.py`（#2151 引入时
未接线），与本改动无关，已用 `git stash` 在纯净树上复现。

## 6. Claim

见 PR 建立后的 claim 记录；`refs/heads/aid-claims/AID-2026-830`。
