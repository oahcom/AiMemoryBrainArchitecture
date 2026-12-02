---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-834/prompt-v1.md"
        - "14-ai-development/work-items/AID-2026-834/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-834 — `--check` 拒绝已提交的冲突标记

## 1. Work identification

**AID-2026-834 未认领（UNCLAIMED）。** 本文件依任务书放置于
`14-ai-development/work-items/AID-2026-834/`，仅记录执行证据与设计约束；
目录存在不代表该 AID 已被认领、批准或进入实施状态。

Repository: `oahcom/AiMemoryBrainArchitecture`
Base: `origin/main` at `9def2dd2e8a06abf80885460d47792d43b079dac`
Branch: `fix/2026-12-02-index-check-conflict-markers`

## Session role / use case

Implementation authoring: a dispatched subagent adds conflict-marker rejection
to the work-item index `--check` gate, with tests, and records its own work item.

## Actual AI input

NOT_AVAILABLE

本会话只持有实际下发的任务书（原文快照见 `prompt-v1.md`）；上游
ChatGPT 侧原始裁决请求在本会话不可见，因此不声称已核验其全文。

## AI-visible output

`scripts/render_work_item_index.py` 与 `scripts/test_render_work_item_index.py`
的改动、`--check` 的四类真实输出、以及本工作项目录，均记录在本文件中并随分支提交。

## 2. Prompt provenance

`prompt-v1.md` 是实际下发给本子代理的任务书原文逐字快照。

- SHA-256: `c0f771d49d9f42dfc71233d9f4a5fda944d8c49ebcf8a8292cf083d0683793cd`
- bytes: `4866`
- git blob: `dbf83d1f6f43be0dd66aeba301601b9bfca406fa`
- provenance: `NOT_AVAILABLE`（manifest 字段值；快照本身逐字来自本任务书，
  但上游 ChatGPT 侧原始裁决请求在本会话不可见，故不声称 `VERIFIED`）

来源：本子代理收到的任务书。上游 ChatGPT 会话侧原始裁决请求
（`chatgpt-session-ops/scripts/accounts/acct3/replies/reply-6b0ce1c9-182213.md`
Q5 = A）在本会话中 **NOT_AVAILABLE**；只有其被引用的执行约束进入任务书。

## 3. The defect

`render()` 把非表格行原样复制，`--check` 比较的两侧来自同一份文本，
因此 `<<<<<<<` / `=======` / `>>>>>>>` 独立行既不会被改写也不会让比较失配：
`--check` 对已含 11 行冲突标记的 INDEX 返回 exit 0。该缺陷真实发生过：
PR #2177 把标记合入 main，直到 #2239 才清掉。

## 4. Design

- 匹配以**整行**为单位：行首允许空格/制表符，随后是 7 个 `<`、7 个 `=` 或
  7 个 `>`。
- `<<<<<<<` / `>>>>>>>` 允许携带 git 写入的标签（`HEAD`、提交号与标题）；
  `=======` 只允许行尾空白。
- 行中出现（表格单元、正文、围栏）不匹配：正则要求标记占据整行。
- 命中时逐个打印 `14-ai-development/work-items/INDEX.md:<行号>: unresolved
  conflict marker: <内容前 160 字符>`，然后 **exit 4**（脚本既有 0/1/2/3，
  取下一个空闲码）。
- 扫描只在 `--check` 下、比较之前执行；`--write` 与 `--prune` 的代码路径
  未改动。

## 5. Verification (real output)

```text
$ python -X utf8 -m pytest scripts/test_render_work_item_index.py -q
.....................                                                    [100%]
21 passed in 0.92s
(exit 0; 15 pre-existing + 6 new)

$ python -X utf8 scripts/render_work_item_index.py --check
INDEX.md is up to date with 348 work-item directories
(exit 0)

$ python -X utf8 scripts/ci/check_test_reachability.py
::error::Test reachability: 2 of 130 test files are executed by no workflow.
scripts/ci/test_red_required_merges_debt.py
scripts/ci/test_roadmap_crate_topology.py
(exit 1)
```

`check_test_reachability.py` 的唯一红项在**同一 base commit 的纯净 detached
worktree** 上复现，与本改动无关；新增测试放在既有的
`scripts/test_render_work_item_index.py`（已由 `document-management.yml` 执行），
未新建测试文件，因此不触发接线规则。

## 6. Claim

待 PR 建立后执行 `claim_work_item.py --id AID-2026-834 --pull-request <PR>`；
认领结果为 `refs/heads/aid-claims/AID-2026-834` 或明确失败原因，记录在 PR
验证段与最终回报中。
