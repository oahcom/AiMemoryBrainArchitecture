---
work_item_id: AID-2026-805
title: "fix(ci): give the RT gate a legal path to PASSED by running it in CI with a JSON artifact"
role: work-record
decision_status: Draft
verification_status: Unverified
canonical_status: Non-Canonical
normative_status: Informative
---

# AID-2026-805 — the RT gate had no lawful route to green

## 1. Work identification

本文件依任务书放置于 `14-ai-development/work-items/AID-2026-805/`，仅记录本工作项的执行证据与设计约束。目录存在不代表该 AID 已被批准或接受。

Repository: `oahcom/AiMemoryBrainArchitecture`
Base: `origin/main` at `c98d1d9c63552e52811d9914355da7bbc89bb664`
Branch: `fix/2026-12-03-rt-gates-run-and-report`

## 2. Prompt provenance

`prompt-v1.md` 是本任务书原文逐字快照，来源为**实际下发给子代理的任务书**。

- SHA-256: `e4e66eb3eca2748fe82ec6d8491fed6334b37ccbad1a8e120f0185b25629b637`
- bytes: `6377`
- git blob: `264aaec17cb97649d241b34b4c352124a75ab8fb`
- provenance: `RECORDED_SNAPSHOT`

ChatGPT 会话侧原始裁决文件 `chatgpt-session-ops/scripts/accounts/acct3/replies/reply-6b0ce1c9-110828.md` 在本会话内 **NOT_AVAILABLE**；只有它产出的 Owner 裁决结论（Q1 = A）进入任务书。

## 3. The defect

`#2341` 把 `scripts/ci/check_rt_gates.py` 改成四态分类：`PATH_MISSING(5)` / `NOT_RUNNABLE(4)` / `FAILED(3)` / `PASSED(0)`，并且只有 `run_test_path()`（只经 `--run` 可达）能产出 `PASSED`。

但 `.github/workflows/arch-gates.yml` 的 `rt-gates` 作业调用的是：

```yaml
run: python scripts/ci/check_rt_gates.py        # 没有 --run
```

于是存在一个**不可达的绿**：即使 RT-01..RT-20 二十条测试全部写完、全部通过，CI 只会得到 `not_runnable=20` → exit 4 → `rt-gates` 永远红。门禁没有任何合法路径通向 `PASSED`，因此它不是在报告事实，而是在报告"CI 从不运行测试"这个配置缺陷。

实测（base tree，改动前，`origin/main` c98d1d9c63）：

```text
$ python -X utf8 scripts/ci/check_rt_gates.py
...
RT SUMMARY: passed=0 failed=0 not_runnable=0 path_missing=15
```

注意：即使不带 `--run`，由于 RT-05/RT-07/RT-17 的 Rust 测试文件与 RT-19/RT-20 的 Python 测试文件**在当前树已存在**，它们也不是 `path_missing`，而是 `not_runnable`；不改 CI 就永远停在红。

## 4. What changed

### 4.1 `scripts/ci/check_rt_gates.py`

- `run_test_path()` 现在返回 `(state, detail, command, exit_code, duration_ms)`。`command` 用 `shlex.join()` 渲染**实际执行**的 argv；未启动进程时三条执行记录为 `(None, None, 0)`。
- `evaluate_gate()` 用 `(*runner(...), None, None, 0)` 解包，因此既有的 2 元组 runner（以及 `--self-test` 里的假 runner）继续可用，而真实 runner 的元数据被带上 gate 行。
- 新增 `git_commit_sha()` / `build_report()` / `write_report()`：`commit_sha` 来自 `git rev-parse HEAD`，git 不可用时返回字面量 `UNKNOWN`，**不伪造**；`generated_at` 是 UTC ISO8601（`Z` 结尾）。
- 新增 `--report <path>`：在评估之后、返回退出码之前写出 JSON。人类可读输出与 0/1/2/3/4/5 的语义**完全未改**。
- 报告**只写不读**：全文件没有任何"打开报告"的代码路径。

支持的两类测试（沿用既有实现，未改动）：

| 后缀 | 实际命令 |
| --- | --- |
| `.rs`（`crates/<crate>/tests/<name>.rs`） | `cargo test --manifest-path crates/<crate>/Cargo.toml --test <name> -- --include-ignored` |
| `.py` | `<sys.executable> -X utf8 -m pytest <path> -q` |

### 4.2 `.github/workflows/arch-gates.yml`

`rt-gates` 作业新增/替换：

- `- name: Set up stable Rust` / `uses: dtolnay/rust-toolchain@stable`（与本仓库 `crate-layering`、`public-api-snapshot`、`rust-phase1.yml` 同一个 action 与版本）；
- 最后一步由 `python scripts/ci/check_rt_gates.py` 改为 `python scripts/ci/check_rt_gates.py --run --report rt-gates-report.json`；
- `actions/upload-artifact@v4`，`if: always()`，`name: rt-gates-report`，`path: rt-gates-report.json`；
- `--self-test` 与 `test_check_rt_gates.py` 两个步骤原样保留。

## 5. Report schema

```json
{
  "schema_version": 1,
  "commit_sha": "<git rev-parse HEAD 或 UNKNOWN>",
  "generated_at": "2026-12-03T03:25:37Z",
  "summary": {"passed": 5, "failed": 0, "not_runnable": 0, "path_missing": 15},
  "exit_code": 5,
  "gates": [
    {
      "id": "RT-01",
      "planned_test_path": "crates/memory-storage-sqlite/tests/rt_01_single_uow.rs",
      "command": null,
      "exit_code": null,
      "state": "PATH_MISSING",
      "duration_ms": 0
    }
  ]
}
```

## 6. Why the report is never an input

报告是**本次运行的输出**，不是判定依据。`check_rt_gates.py` 里没有任何读取报告的代码路径；`evaluate_gates()` 的所有输入只有注册表 `rt_gates.json` 与当前工作树。因此把一份 `PASSED` 的历史报告放进工作目录（正是 CI artifact 的同名文件名 `rt-gates-report.json`）不会改变任何一态——这一条有专门的反例测试。

## 7. Verification (real output)

```text
$ python -X utf8 scripts/ci/check_rt_gates.py --self-test
SELF-TEST OK

$ python -X utf8 -m pytest scripts/ci/test_check_rt_gates.py -q
.............                                                            [100%]
13 passed in 2.33s

$ python -X utf8 scripts/ci/check_rt_gates.py --run --report rt-gates-report.json
ID      STATE          KIND              PLANNED_TEST_PATH
RT-01   PATH_MISSING   integration_test  crates/memory-storage-sqlite/tests/rt_01_single_uow.rs
        note: planned_test_path does not exist
RT-02   PATH_MISSING   integration_test  crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs
        note: planned_test_path does not exist
RT-03   PATH_MISSING   fault_injection   crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs
        note: planned_test_path does not exist
RT-04   PATH_MISSING   unit_test         crates/bmcp-protocol/tests/rt_04_evidence_construction.rs
        note: planned_test_path does not exist
RT-05   PASSED         integration_test  crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs
        note: recorded run exited 0
RT-06   PATH_MISSING   unit_test         crates/bmcp-protocol/tests/rt_06_permission_epoch_invalidation.rs
        note: planned_test_path does not exist
RT-07   PASSED         unit_test         crates/memory-runtime/tests/rt_07_watermark_conversion.rs
        note: recorded run exited 0
RT-08   PATH_MISSING   integration_test  crates/memory-context/tests/rt_08_history_ordering.rs
        note: planned_test_path does not exist
RT-09   PATH_MISSING   integration_test  crates/memory-context/tests/rt_09_thinking_readback_isolation.rs
        note: planned_test_path does not exist
RT-10   PATH_MISSING   benchmark         crates/memory-context/tests/rt_10_cache_policy_equivalence.rs
        note: planned_test_path does not exist
RT-11   PATH_MISSING   integration_test  crates/memory-context/tests/rt_11_conversation_turn_rotation.rs
        note: planned_test_path does not exist
RT-12   PATH_MISSING   fault_injection   crates/memory-storage-sqlite/tests/rt_12_online_forget.rs
        note: planned_test_path does not exist
RT-13   PATH_MISSING   fault_injection   crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs
        note: planned_test_path does not exist
RT-14   PATH_MISSING   integration_test  crates/memory-event-store-sqlite/tests/rt_14_purge_state_audit.rs
        note: planned_test_path does not exist
RT-15   PATH_MISSING   integration_test  crates/bmcp-server/tests/rt_15_transport_identity.rs
        note: planned_test_path does not exist
RT-16   PATH_MISSING   fault_injection   crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs
        note: planned_test_path does not exist
RT-17   PASSED         integration_test  crates/bmcp-protocol/tests/rt_17_untrusted_taint_propagation.rs
        note: recorded run exited 0
RT-18   PATH_MISSING   ci_parity         crates/bmcp-server/tests/rt_18_catalog_parity.rs
        note: planned_test_path does not exist
RT-19   PASSED         ci_parity         scripts/ci/test_rt_19_crate_layering.py
        note: recorded run exited 0
RT-20   PASSED         benchmark         scripts/ci/test_rt_20_crate_graph.py
        note: recorded run exited 0

RT SUMMARY: passed=5 failed=0 not_runnable=0 path_missing=15
EXIT=5
```

```json
{
  "schema_version": 1,
  "commit_sha": "c98d1d9c63552e52811d9914355da7bbc89bb664",
  "generated_at": "2026-12-03T03:25:37Z",
  "summary": {
    "passed": 5,
    "failed": 0,
    "not_runnable": 0,
    "path_missing": 15
  },
  "exit_code": 5,
  "gates": [
    {
      "id": "RT-01",
      "planned_test_path": "crates/memory-storage-sqlite/tests/rt_01_single_uow.rs",
      "command": null,
      "exit_code": null,
      "state": "PATH_MISSING",
      "duration_ms": 0
    }
  ]
}
```

```text
$ python -X utf8 scripts/ci/check_test_reachability.py
::error::Test reachability: 1 of 136 test files are executed by no workflow. Wire them, or the next one arrives silently.
scripts/ci/test_check_fence_issuer.py
EXIT=1
```

`check_test_reachability.py` 的 exit 1 是**既有红**，不是本改动造成的：在 `origin/main` c98d1d9c63 上（`git stash -u` 后实测）同样报 `1 of 136`、同一个文件。本改动没有新增测试文件，只在一个已被工作流调用的测试文件里追加用例，计数前后都是 `1 of 136`。

## 8. Six new test cases

`scripts/ci/test_check_rt_gates.py::RunReportTest`：

1. `test_report_records_real_head_and_schema` — `--report` 结构合法，`commit_sha` 等于 `git rev-parse HEAD`，`summary`/`exit_code`/`gates[]` 键集正确。
2. `test_missing_git_reports_unknown_sha` — 无 git 的目录产出 `commit_sha = "UNKNOWN"`，不伪造 SHA。
3. `test_unexecuted_gates_have_no_command_and_are_not_passed` — 不带 `--run` 时每条 `command`/`exit_code` 为 `null`，`state` 不为 `PASSED`，整体 exit 4。
4. `test_real_passing_test_is_passed` — 真实执行一个必过的 pytest 文件 → `PASSED`、`exit_code=0`、`command` 含 `pytest`。
5. `test_real_failing_test_is_failed_and_exits_three` — 真实执行一个必失败的 pytest 文件 → `FAILED`、`exit_code!=0`、整体退出码 3。
6. `test_planted_passed_report_is_never_an_input` — 把一份 20 条全 `PASSED` 的报告放在 `rt-gates-report.json`（CI artifact 同名位置）并作为 `--report` 输出目标，当前树仍判 `path_missing=20`、exit 5，无一条 `PASSED`。

## 9. Not claimed

- 未实现任何 RT 测试。当前十五个 `planned_test_path` 仍然 `PATH_MISSING`，因此 `rt-gates` 在本 PR 上仍然是红的——红的原因是测试还不存在，而不是"CI 不跑测试"。
- 未改动 `scripts/ci/rt_gates.json` 的任何 gate 行、未改任何退出码语义、未放宽任何一态。
- 未声称 exact-head GitHub Actions 结果、独立评审或 Owner 接受。
