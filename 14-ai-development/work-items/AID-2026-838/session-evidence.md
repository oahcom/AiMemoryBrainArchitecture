---
work_item_id: AID-2026-838
title: "fix(ci): make the RT gate checker distinguish missing, not-runnable, failed and passed"
role: work-record
decision_status: Draft
verification_status: Unverified
canonical_status: Non-Canonical
normative_status: Informative
---

# AID-2026-838 — four-state RT gate report

## 1. Work identification

**AID-2026-838 未认领（UNCLAIMED）前** 本文件依任务书放置于
`14-ai-development/work-items/AID-2026-838/`，仅记录本工作项的执行证据与设计约束。
目录存在不代表该 AID 已被认领、批准或进入实施状态。

Repository: `oahcom/AiMemoryBrainArchitecture`
Base: `origin/main` at `944ee462afcff2e0ce99478c78d65c74e14194c2`
Branch: `fix/2026-12-02-rt-gate-four-state`

## 2. Prompt provenance

`prompt-v1.md` 是本任务书原文逐字快照，来源为**实际下发给子代理的任务书**。

- SHA-256: `f720b85689e0c48b8384a74b8620651ee548d3f1821a62cc50bf8ee2f786c1b2`
- bytes: `4489`
- git blob: `08431433e1248bbfe808562734e5686148f6aca7`
- provenance: `RECORDED_SNAPSHOT`

ChatGPT 会话侧原始裁决请求（`chatgpt-session-ops/scripts/accounts/acct3/replies/reply-6b0ce1c9-193758.md`）
在本会话中 **NOT_AVAILABLE**；只有它产出的 Owner 裁决原文（Q1 = C、Q2 = B）进入任务书。

## 3. The defect

`check_rt_gates.py` 原先只做**注册表结构校验**：`status` 字段是否属于
`{Pending, Passed, Failed}`、`Passed` 是否带 evidence 字段。它从不看
`planned_test_path` 指向的文件是否存在，也从不运行任何测试。于是：

- 20 条 `RT-01..RT-20` 的 `planned_test_path` 在 `origin/main` 上**逐条实测全部 ABSENT**；
- 门禁仍然输出 `RT gate registry validation: PASS` 并 `exit 0`；
- "路径缺失"、"测试存在但不可执行"、"测试失败"、"测试通过" 四种完全不同的现实
  被压成同一个绿字。

实测（base tree，未改动前）：

```text
$ python -X utf8 scripts/ci/check_rt_gates.py
...
Pending=20 Passed=0 Failed=0
RT gate registry validation: PASS
$ echo $?
0
```

`rt_scenarios.rs` 是第二个坑：`crates/bmcp-server/tests/rt_scenarios.rs` 里有
`rt_01..rt_17` 命名的 bmcp-server readiness 测试，名字与 V3 的 `RT-01..RT-17`
同形但不同命名空间。任何"按测试名发现证据"的逻辑都会把它们误计为 V3 证据。

## 4. Design

### 4.1 四态

| 状态 | 含义 | 产生条件 |
| --- | --- | --- |
| `PATH_MISSING` | `planned_test_path` 不存在 | 文件不存在，或该路径被 `exclusions` 排除 |
| `NOT_RUNNABLE` | 路径存在但不可执行 | 未加 `--run`（没有记录过运行）、工具链缺失、或文件内测试全部 `#[ignore]` 且未显式运行 |
| `FAILED` | 实际运行且失败 | `--run` 下 runner 返回非零 |
| `PASSED` | 实际运行且通过 | `--run` 下 runner 返回 0，**唯一入口** |

`run_test_path()` 是唯一能产出 `PASSED`/`FAILED` 的函数；`evaluate_gates()` 在没有
runner 时**不可能**返回 `PASSED`。这是"文件存在不等于门禁通过"的代码级保证。

### 4.2 退出码

```text
0  every gate PASSED from a recorded run
1  registry validation errors (schema/evidence)
2  registry file missing, unreadable or invalid JSON
3  at least one FAILED
4  no FAILED, at least one NOT_RUNNABLE
5  no FAILED/NOT_RUNNABLE, at least one PATH_MISSING
```

1/2 保持原语义；3/4/5 新增，且优先级 `FAILED > NOT_RUNNABLE > PATH_MISSING`，
报告永远指向最可操作的问题。

### 4.3 排除机制

`rt_gates.json` 增加顶层 `exclusions`（`path` + `reason` + `not_evidence_for`），
schema 校验（`E_EXCLUSION_*`）保证它是结构化声明而不是注释。
`check_rt_gates.py` 侧两处生效：

1. `exclusion_paths()` 收集被排除路径，`mentioned_outside_exclusions()` 把它们从
   "发现"结果里剔除 —— `rt_scenarios.rs` 即使正文匹配 `rt_01..rt_17`，也不会出现在
   任何 RT 的 `mentions` 里；
2. `evaluate_gate()` 对 `planned_test_path` 落在排除表内的 gate 直接判
   `PATH_MISSING`，连 `NOT_RUNNABLE` 都不给 —— 没有可采信测试，就没有"未就绪"。

## 5. Evidence

见 `manifest.yaml` 的 `evidence` / `implementation.tests` 段，与 PR 正文
`## Verification` 的真实输出。

## 6. Not claimed

- 未实现任何 RT 测试；当前仍 0 条可验收。
- 未修改 `crates/**`，未新增任何 `rt_*.rs` / `test_rt_*.py`。
- 未 merge、未 force push。
- 独立评审与 Owner acceptance 未取得。
