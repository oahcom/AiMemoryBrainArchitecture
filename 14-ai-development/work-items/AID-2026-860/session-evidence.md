---
work_item_id: AID-2026-860
title: "fix(ci): REGISTERED_PENDING must not turn an unimplemented RT baseline green"
role: work-record
decision_status: Draft
verification_status: Unverified
canonical_status: Non-Canonical
normative_status: Informative
---

# AID-2026-860 — REGISTERED_PENDING 不是验收通过

## 1. Work identification

Repository: `oahcom/AiMemoryBrainArchitecture`
Base: `origin/main` at `b2c6667ab5158db64d2cf7d7219be03983e9ecac` (this branch merged `origin/main` twice while open)
Branch: `fix/2026-12-03-registered-pending-must-fail`

## Session role / use case

`implementation_authoring` — a coordinator-dispatched subagent lane was asked to fix one defect in
`scripts/ci/check_rt_gates.py` (the `REGISTERED_PENDING` state zeroed `path_missing` and the exit
code) plus its own test file, under a minimal-diff boundary, and to ship it as one PR.

## Actual AI input

The dispatch prompt is `prompt-v1.md` in this directory (SHA-256
`193422fe1a31fcd5a56ddbe1fb27c894342a6baf74535681b74436b28861c0aa`, 5683 bytes, blob
`828f4d8873439aa27680d4b7d8d89b155ceba89e`). Its operative text, verbatim:

```text
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。
**最小修复 PR，只动检查器与它的测试。**

缺陷（已实测，`origin/main` 干净 worktree）
$ python -X utf8 scripts/ci/check_rt_gates.py
RT SUMMARY: passed=0 failed=0 not_runnable=0 path_missing=0 registered_pending=20
RT gate evaluation: PENDING BASELINE (20/20 registered as approved-but-unimplemented) ...
$ echo $?
0
**20 条 RT 一条都没验收，退出码却是 0。** 来源是已合入的 `#2438`（`AID-2026-984`）：它往
`rt_gates.json` 加了顶层 `registered_pending` 块，并把该态的退出码定为 0。
副作用：`path_missing` 从 15 变成 0，而文件其实依然不存在——可计数信号被抹掉了。

Owner 裁决（Q1=A / Q2=A）：
> REGISTERED_PENDING 可以保留为独立的登记状态，供报告展示，但必须非零退出，与 PATH_MISSING 同级；
> 登记未实现项不等于验收通过。保留 registered_pending 的 path、reason、到期日及独立计数；
> 同时恢复缺失语义的可见性，报告必须明确显示 passed=0、registered_pending=20，
> 并以非零退出阻断 required check。不得把登记状态计入 PASSED，也不得用到期日豁免退出码。
> 由本 lane 提最小修复 PR；不回退登记内容，不改其他 lane 的测试文件。
```

## AI-visible output

```text
$ python -X utf8 scripts/ci/check_rt_gates.py
RT SUMMARY: passed=0 failed=0 not_runnable=9 path_missing=11 registered_pending=17
$ echo $?
4

$ python -X utf8 scripts/ci/check_rt_gates.py --self-test
SELF-TEST OK

$ python -X utf8 -m pytest scripts/ci/test_check_rt_gates.py -q
28 passed

$ python -X utf8 scripts/ci/check_test_reachability.py
Gate wiring: 47 gate scripts, 3 unwired, 3 baselined
$ echo $?
0
```

## 2. Prompt provenance

`prompt-v1.md` 是本任务书原文逐字快照，来源为**实际下发给子代理的任务书**。

- SHA-256: `193422fe1a31fcd5a56ddbe1fb27c894342a6baf74535681b74436b28861c0aa`
- bytes: `5683`
- git blob: `828f4d8873439aa27680d4b7d8d89b155ceba89e`
- provenance: `RECORDED_SNAPSHOT`

Owner 裁决原文（`reply-6b0ce1c9-133057.md`，Q1 = A / Q2 = A）位于本仓库之外，
在本会话中 **NOT_AVAILABLE**；只有它被任务书引用的要点进入本记录。

## 3. The defect

`AID-2026-984`（#2438）引入顶层 `registered_pending` 块后，`apply_registration()`
把 `PATH_MISSING` / `NOT_RUNNABLE` **改写**成 `REGISTERED_PENDING`，而
`state_counts()` 只按最终 `state` 计数。于是：

- 20 条 RT 的 `planned_test_path` 依然全部不存在，但 `path_missing` 从 15 变成 `0`；
- 汇总行 `RT SUMMARY: passed=0 ... path_missing=0 registered_pending=20`，
  退出码 `0`，required check 是绿的。

实测（base tree，未改动前）：

```text
$ python -X utf8 scripts/ci/check_rt_gates.py
RT SUMMARY: passed=0 failed=0 not_runnable=0 path_missing=0 registered_pending=20

RT gate evaluation: PENDING BASELINE (20/20 registered as approved-but-unimplemented); ...
$ echo $?
0
```

## 4. Design

登记是**标注**，不是状态替换，也不是退出码豁免：

1. `apply_registration()` 在改写 `state` 之前把被标注的真实状态存进
   `result["pending_state"]`；
2. `state_counts()` 同时计 `REGISTERED_PENDING` 标签与 `pending_state`，
   所以 `path_missing` / `not_runnable` 保持真实值（计数允许重叠，这正是
   "标签 + 真相"两个信号同时可见的含义）；
3. `state_exit_code()` 沿用既有表：被登记但路径缺失 → 5，被登记但文件存在未跑 → 4；
4. `print_summary()` 的 `RT gate evaluation:` 在 PASS 与 NOT READY 两种形态下
   都打印五个计数，删除了"登记即 PENDING BASELINE（绿）"这条不可达分支。

`rt_gates.json` 的 `registered_pending` 块（path / reason / owner_track / 到期日 /
数量）与 20 条 gate 行一字未动。

## 5. Evidence

见 `manifest.yaml` 的 `evidence` / `implementation.tests` 段，与 PR 正文
`## Verification` 的真实输出。要点：

```text
$ python -X utf8 scripts/ci/check_rt_gates.py
RT SUMMARY: passed=0 failed=0 not_runnable=9 path_missing=11 registered_pending=17
$ echo $?
4
```

`path_missing` 已恢复真实值（11 条缺失、9 条文件存在但无运行记录），
退出码非零，`registered_pending=17` 仍作为独立标注保留。17 而不是 20，是因为
本分支打开期间 `main` 上另有三条 gate 从基线里移除（`rt_gates.json` 由 `main`
拥有，本项一字未动）。

## 6. Not claimed

- 未实现任何 RT 测试；20 条仍 0 条可验收。
- 未修改 `crates/**`、`rt_gates.json`、`arch-gates.yml`。
- 未 merge、未 force push。
- 独立评审、精确 head 的 CI 结果与 Owner acceptance 未取得。
