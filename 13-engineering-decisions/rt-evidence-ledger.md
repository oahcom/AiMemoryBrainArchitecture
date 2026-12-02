---
document_metadata:
  domain: architecture
  role: reference
  steward: "Architecture Governance"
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

# RT-01–RT-20 证据台账（M20-RT-LEDGER-UPDATE）

## 1. 本台账的边界

本文件只登记**实测证据**，不改变任何门禁状态的定义，也不替代 V3 契约原文。
规范性依据仍是 `13-engineering-decisions/architecture-freeze-v3-contract.md` 的 §4 与各 `#2180`–`#2186` 条款。

判定只有四档，且每档都必须能追溯到本文件引用的实跑输出或静态取证命令：

| 判定 | 含义 |
|---|---|
| `PROVEN` | 有测试且测试实际跑过，贴输出；且该测试覆盖 V3 原文的全部要求 |
| `PARTIAL` | 部分要求有证据，其余缺失，缺口逐条列出 |
| `NO-TEST-EXISTS` | 没有任何测试覆盖 |
| `PENDING` | 有测试但未跑 / 跑不了（写明原因） |

**机器台账未同步。** `scripts/ci/rt_gates.json` 中 `RT-01`–`RT-20` 仍全部为 `Pending`；
`python scripts/ci/check_rt_gates.py` 在本次基线（退出码 4）输出：

```
RT SUMMARY: passed=0 failed=0 not_runnable=5 path_missing=15
RT gate evaluation: NOT READY (path_missing=15 not_runnable=5); no RT gate has a recorded passing run.
```

本文件不修改该 JSON，也不声称任何门禁已通过。**本次没有任何 RT 被判为 `PROVEN`。**

## 2. 取证环境

- 基线：`origin/main` = `b5f6f02df8239ba3d110b636f9412ddccb52ef5a`（2026-12-03 03:01:30 +0800，`refactor(l0): single type identity, one IndexWatermark owner and one watermark conversion (AID-2026-831) (#2390)`）
- 取证工作树：`origin/main` 的 detached worktree，未改动 `crates/`、V3 契约正文、baseline 与检查器
- 工具链：`cargo 1.100.0`、`gcc 16.2.0 (MinGW-W64 x86_64-ucrt-posix-seh)`、`CC=gcc`
- 实跑命令与输出（全部 `exit=0`）：

```
cargo test -p memory-event-store-sqlite   -> 8 suites  passed=72  failed=0 exit=0
cargo test -p brain-cli                   -> 20 suites passed=88  failed=0 exit=0
cargo test -p memory-storage-sqlite       -> 22 suites passed=213 failed=0 exit=0
cargo test -p memory-compiler             -> 8 suites  passed=200 failed=0 exit=0
python -m pytest scripts/ci/test_rt_19_crate_layering.py -q  -> 8 passed in 0.29s
python -m pytest scripts/ci/test_rt_20_crate_graph.py -q     -> 5 passed in 0.10s
```

合计 573 个测试通过、0 失败。

## 3. 四项工作项逐条定级

### RT-01 — `D Fence + Storage Projection + 7 Ports in single UoW; no 2nd conn / nested tx / full rollback proof`

V3 §4 原文（逐字）：

> `RT-01` | D Fence + Storage Projection + 7 Ports in single UoW; no 2nd conn / nested tx / full rollback proof

`#2180` §4 展开的原文（逐字）：

> One coordinator creates the `SqliteUnitOfWork`. One `BEGIN IMMEDIATE` establishes the active write transaction and exposes `&mut ActiveWriteTx` to the participating adapters. Adapters must not start nested transactions, implicitly open a second connection for the same logical write, or commit independently.

> The following are mandatory verification areas:
> - Lock-timeout behavior.
> - Busy-retry behavior.
> - WAL initialization.
> - Migration write-lock behavior.
> - Full-table rollback verification.

**Status**: `PARTIAL`

**Evidence**:

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| D Fence + Storage Projection 在同一 UoW 内 | `crates/memory-storage-sqlite/tests/uow_atomicity.rs:128` `uow_atomicity_rolls_back_fence_and_index_together` 实跑通过（含在 `memory-storage-sqlite` 的 213 passed 中） | 满足（单测试） |
| 7 Ports in single UoW | `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs`（`scripts/ci/rt_gates.json` 的 `planned_test_path`）不存在；`check_rt_gates.py` 报 `PATH_MISSING` | 缺失 |
| `Adapters must not start nested transactions … or commit independently` | 静态反证：`git grep -c "transaction_with_behavior" origin/main -- crates/` 共 **28** 处、9 个文件（`memory-compiler/src/admission.rs` 8、`memory-event-store-sqlite/src/{admission_ledger.rs 1, authoritative_fence.rs 3, lib.rs 1, payload.rs 1}`、`memory-storage-sqlite/src/{authoritative_fence.rs 1, conflict_store.rs 3, context_version_store.rs 1, lib.rs 9}`），全部为自开 `TransactionBehavior::Immediate` | 未满足（无测试证明其不嵌套/不独立提交） |
| 嵌套事务 API 已移除（`#2357` 的一半） | `git grep -c "begin_nested" origin/main -- crates/` → 0 命中 | 部分（API 面收敛，但 28 处自开事务仍在） |
| full rollback proof | 同 `uow_atomicity_rolls_back_fence_and_index_together` 覆盖 fence+index 回滚；未覆盖「全表」回滚 | 部分 |
| Lock-timeout / Busy-retry behavior | `uow_atomicity.rs:311` `uow_begin_retries_and_succeeds_after_lock_release`、`:372` `uow_begin_returns_lock_busy_after_retry_exhaustion`、`:433` `uow_begin_does_not_retry_non_busy_sqlite_errors` 实跑通过 | 满足（UoW 层） |
| WAL initialization / Migration write-lock behavior | 无对应测试文件或断言 | `NO-EVIDENCE` |

**Gap**: 7 Ports 的单 UoW 用例仍不存在；9 个文件（含 `memory-storage-sqlite/src/lib.rs` 9 处）仍自开 28 个 `BEGIN IMMEDIATE`，且无测试断言「适配器不嵌套事务、不独立提交、不开第二连接」；WAL 初始化与迁移写锁无验证。

**Last verified**: `b5f6f02df8239ba3d110b636f9412ddccb52ef5a` @ 2026-12-03

### RT-02 — `FTS writes gated by current D Authority; no local projection self-decision`

V3 §4 原文（逐字）：

> `RT-02` | FTS writes gated by current D Authority; no local projection self-decision

`#2182` §4 / §5 与 §5 硬约束第 5 条展开的原文（逐字）：

> Until FTS5 clears SC-04–SC-18, TAB-G1–G5, and the applicable erasure gates, ALL production search paths MUST use Lexical Fallback.

> FTS5 must never return production search results.
> FTS5 must never participate in admission decisions.
> No feature flag, environment variable, or alternate execution path may bypass this restriction.

> Lexical Fallback must enforce bounded resource consumption. The following limits remain `[pending empirical calibration]`:
> - Maximum scan bytes.
> - Maximum versions.
> - Maximum tokens.
> - Maximum candidates.
> - Maximum execution time.

> Before returning results, it must re-verify the authority snapshot. If the Epoch or Fence changes during the scan, the operation must abort or fail closed; it must not return results based on a stale authority snapshot.

**Status**: `PARTIAL`

**Evidence**:

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| ALL production search paths MUST use Lexical Fallback | `git grep -c "search_fts5" origin/main -- crates/brain-cli/` → 0；`git grep -c "fts5" origin/main -- crates/brain-cli/src/` → 0 | 满足（静态取证） |
| FTS writes gated by current D Authority | `crates/memory-storage-sqlite/tests/uow_atomicity.rs:237` `uow_fts_write_path_requires_active_write_tx` 实跑通过；`:476` `rt02_stale_when_cursor_advances_without_generation_change` 实跑通过 | 满足（写路径 + stale 判定） |
| FTS5 must never participate in admission decisions | 同上静态 0 命中；无测试断言「FTS5 不参与 admission」 | 部分 |
| Bounded: max scan bytes / versions / tokens / candidates / execution time | `crates/brain-cli/src/main.rs:57-61` 五个常量 `DEFAULT_RECALL_MAX_SCAN_BYTES`、`DEFAULT_RECALL_MAX_VERSIONS`、`DEFAULT_RECALL_MAX_TOKENS`、`DEFAULT_RECALL_MAX_CANDIDATES`、`DEFAULT_RECALL_TIMEOUT_MS`，均带 `// [待实测校准]`；CLI 覆盖在 `main.rs:566-694`；执行点在 `collect_lexical_candidates`（`main.rs:1610`）与 `main.rs:1638/1657/1682/1747` | 部分：五项均为**代码字面量常量**，非配置驱动且未校准 |
| 触发预算后的确定性截断 | `main.rs:3702` `bounded_lexical_scan_truncates_on_max_versions`（断言 `!complete`、`stop_reason == MaxVersions`、`scanned_versions == 1`）；`main.rs:3741` `bounded_lexical_truncation_reaches_the_gate_as_an_index_gap`（截断不得作为完整结果被准入） | 部分：只验了 `max_versions`；`max_scan_bytes`/`max_tokens`/`max_candidates`/`timeout` 无专项用例 |
| deterministic ordering and a deterministic tie-breaker | `main.rs:3797` `bounded_lexical_order_is_deterministic`（score desc、commit sequence desc、memory id asc，重复扫描结果一致） | 满足 |
| 返回前重新校验 authority snapshot；Epoch/Fence 变化须 fail closed | `main.rs:1029`、`main.rs:1116` 调用 `revalidate_cli_authority_snapshot`（实现 `main.rs:2112`）；`main.rs:3081` `legacy_version_forget_is_detected_by_cli_authority_snapshot_and_revalidation` 断言扫描期间 fence 前进后 revalidate 返回 `Err` | 满足（有测试） |

**Gap**: 五个 NT-05 预算仍是带 `[待实测校准]` 的代码字面量，不是配置驱动、也未校准；只有 `max_versions` 有截断用例，`max_scan_bytes`/`max_tokens`/`max_candidates`/`timeout` 无专项测试；「FTS5 不得参与准入决策」只有静态 0 命中，无断言。

**Last verified**: `b5f6f02df8239ba3d110b636f9412ddccb52ef5a` @ 2026-12-03

### RT-19 — `memory-compiler` removes `rusqlite` & `default = ["sqlite"]`

V3 §4 原文（逐字）：

> `RT-19` | `memory-compiler` removes `rusqlite` & `default = ["sqlite"]`

`#2180` §3 对该 crate 的原文（逐字）：

> `memory-compiler` | L4 | Depends on `memory-domain`, `memory-context`, `memory-authorization`, `memory-store`, and `memory-event-store`. Removes `rusqlite`, `memory-event-store-sqlite`, and `default = ["sqlite"]`. Moves the eight `AdmissionStore` SQLite table DDL definitions to `memory-event-store-sqlite`, while retaining `final_publication_gate` through Ports.

**Status**: `PARTIAL`

**Evidence**:

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| removes `default = ["sqlite"]` | `crates/memory-compiler/Cargo.toml`：`[features] default = []` | 满足 |
| removes `rusqlite` | 同文件仍有 `rusqlite = { version = "0.43.0", features = ["bundled"], optional = true }`；`crates/memory-compiler/src/admission.rs:140` 仍有 `impl From<rusqlite::Error> for AdmissionError`（`#[cfg(feature = "sqlite")]` 门控） | 未满足（`optional = true` 只门控 feature 激活，不构成移除） |
| removes `memory-event-store-sqlite` | 同文件仍有 `memory-event-store-sqlite = { path = "...", optional = true }` | 未满足 |
| Moves the eight `AdmissionStore` SQLite table DDL definitions to `memory-event-store-sqlite` | `crates/memory-compiler/src/admission.rs` 中 `CREATE TABLE` 命中 0；`crates/memory-event-store-sqlite/src/` 中承载 8 张准入表：`admission_meta`、`producer_registry`、`producer_work`、`dependency_edges`、`publication_receipts`、`canonical_commits`、`authorization_decisions`、`i_attestations` | 满足 |
| retaining `final_publication_gate` through Ports | `crates/memory-event-store/src/admission.rs:224` `pub trait AdmissionLedgerPort`（16 个方法，含 `with_immediate_tx`）；`:99` `pub trait AdmissionTx`（19 个方法）；`crates/memory-event-store-sqlite/src/admission_ledger.rs` 以 996 行实现 | 满足 |
| 门禁测试本身是否证明「已移除」 | `python -m pytest scripts/ci/test_rt_19_crate_layering.py -q` → 8 passed；但该测试是**待移除基线的棘轮**：`scripts/ci/rt19_pending_removal.json` 仍登记 `memory-compiler -> rusqlite`（`V3-COMPILER-RUSQLITE`）与 `memory-compiler -> memory-event-store-sqlite`（`DEP-ADAPTER-02`），文件头写明 “Nothing here claims RT-19 passed gate acceptance.” | 通过的是「不新增」，不是「已移除」 |

**Gap**: `rusqlite` 与 `memory-event-store-sqlite` 仍是 `memory-compiler` 的可选直接依赖；RT-19 的门禁测试只在既有待移除基线上做 `head ⊆ base` 棘轮，未证明移除完成。

**Last verified**: `b5f6f02df8239ba3d110b636f9412ddccb52ef5a` @ 2026-12-03

### RT-20 — Full 14-crate (+ `brain-bench`) dependency graph & concurrent stress checks pass CI

V3 §4 原文（逐字）：

> `RT-20` | Full 14-crate (+ `brain-bench`) dependency graph & concurrent stress checks pass CI

`#2180` §1 / §5 原文（逐字）：

> The frozen workspace consists of all 14 workspace crates plus `benchmarks/brain-bench`. The dependency graph and the responsibility boundaries below are normative.

> The benchmark and test suite must include, at minimum: Concurrent Forget, Read, and Index operations. Multi-tenant scans. Oversized scopes. Long-reader WAL growth. T1 and T2 latency. Crash recovery. Idempotent retry. These scenarios must exercise the runtime and authorized transaction boundaries.

**Status**: `PARTIAL`

**Evidence**:

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| Full 14-crate (+ `brain-bench`) dependency graph | `python -m pytest scripts/ci/test_rt_20_crate_graph.py -q` → 5 passed；断言 `len(members) == EXPECTED_LAYERED_PACKAGES + 1`（“14 crates plus brain-bench”）与 `out_of_scope == {"brain-bench"}` | 满足（图与成员） |
| 依赖矩阵对账：`DEP-UP-04` 收窄为单边例外 | `scripts/ci/crate_layers.json:4` `rules_version: 4`；`:77` `DEP-UP-04` 仍为 `kind: layer`、`source_layers: ["L3"]`、`target_layers: ["L4"]`，并新增 `exceptions` 单条：`:88` `from: agent-integration` → `to: memory-runtime`，理由 “This single edge is permitted by ruling; every other L3 -> L4 edge stays forbidden.”（`#2367` 已合入） | 满足（单边例外已落地） |
| concurrent stress checks pass CI | `scripts/ci/test_rt_20_crate_graph.py:3` 自述 “The stress half of RT-20 is not covered here and is not claimed.”；`benchmarks/brain-bench` 只有 `benches/`、`src/`、`Cargo.toml`，无 tests；`.github/workflows/` 无任何 `brain-bench` 或 `stress` 引用 | `NO-EVIDENCE` |

**Gap**: 图与 14+1 成员已由测试固定，`DEP-UP-04` 单边例外已落地；并发压力半场（并发 Forget/Read/Index、多租户扫描、超大 scope、长读者 WAL 增长、T1/T2 时延、崩溃恢复、幂等重试）没有任何 CI 证据，`brain-bench` 未接入 CI。

**Last verified**: `b5f6f02df8239ba3d110b636f9412ddccb52ef5a` @ 2026-12-03

## 4. 汇总

| 门禁 | 此前 | 现在 | 依据 |
|---|---|---|---|
| `RT-01` | `Pending`（无证据） | `PARTIAL` | 单 UoW 回滚 + busy-retry 有用例；7 Ports 单 UoW 无测试；28 处自开事务未消除（`begin_nested` 已移除） |
| `RT-02` | `Pending`（无证据） | `PARTIAL` | 生产路径无 FTS5（静态 0 命中）+ D Authority 写门控、截断、确定性、authority 复验均有用例；五预算为未校准字面量且仅 `max_versions` 被测 |
| `RT-19` | `Pending`（无证据） | `PARTIAL` | `default = []` 与 8 表 DDL 移交已完成；`rusqlite`/`memory-event-store-sqlite` 未移除，棘轮测试只防新增 |
| `RT-20` | `Pending`（无证据） | `PARTIAL` | 14+1 依赖图测试通过、`DEP-UP-04` 单边例外已落地；并发压力半场无任何证据 |

- `PROVEN`：0 项
- `PARTIAL`：4 项（RT-01、RT-02、RT-19、RT-20）
- `NO-TEST-EXISTS`：0 项（本次四项）
- 结论：**没有任何 RT 被判为 `PROVEN`**；本文件所有 `PARTIAL` 均附实跑输出或静态取证命令，缺口逐条列出。
