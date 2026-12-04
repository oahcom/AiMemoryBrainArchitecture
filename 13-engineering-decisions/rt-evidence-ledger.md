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

### 1.1 保鲜规则（防腐烂）

台账是快照，不是持续事实。下面三条是让它在没人盯着的时候也能被判定为过期的硬规则。

1. **每条 `Last verified` 必须等于一个具体 commit sha**，不接受 `main`、`HEAD`、日期、「最近」这类非 sha 值。
2. **任何触及 `crates/memory-*`、`crates/brain-cli`、`scripts/ci/rt_*` 的 PR，只要它改到的实现被本文件的某一行引用，
   该 PR 必须在同一个 PR 内刷新那一行**（证据 + `Last verified`）。没刷新就视为台账过期，由评审拒收，而不是等下一次同步。
3. **过期判定**：某行的 `Last verified` sha 之后，若触及相关路径的提交数已 ≥ N（建议 N=10），该行即判定过期，
   即使没人改过它引用的具体符号。N 与路径集合写在检查方式里，随规则一起改。

**可执行检查方式 A —— 一条命令列出所有「可能过期」的行**（把 `N` 换成阈值）：

```powershell
# 取台账里最小的 Last verified sha 作为锚，数它之后触及相关路径的提交数
$anchor = (Select-String -Path 13-engineering-decisions/rt-evidence-ledger.md -Pattern 'Last verified.*`([0-9a-f]{7,40})`' -AllMatches |
           ForEach-Object { $_.Matches } | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique)[0]
$n = (git rev-list --count "$anchor..origin/main" -- crates/memory-* crates/brain-cli scripts/ci/rt_* scripts/ci/check_rt_gates.py)
"anchor=$anchor  commits_since=$n  threshold=10  stale=$($n -ge 10)"
```

**可执行检查方式 B —— 可被 CI 调用的脚本骨架**（放进 `scripts/ci/` 后由 workflow 调用；本文件不代建该文件）：

```python
# scripts/ci/check_rt_ledger_freshness.py  (骨架)
import re, subprocess, sys, pathlib

LEDGER = pathlib.Path("13-engineering-decisions/rt-evidence-ledger.md")
PATHS = ["crates/memory-domain", "crates/memory-context", "crates/memory-runtime",
         "crates/memory-storage-sqlite", "crates/memory-event-store-sqlite",
         "crates/memory-compiler", "crates/brain-cli", "crates/bmcp-protocol",
         "crates/bmcp-server", "scripts/ci/rt_gates.json", "scripts/ci/rt_contract.json"]
THRESHOLD = 10

text = LEDGER.read_text(encoding="utf-8")
shas = sorted(set(re.findall(r"Last verified.*?`([0-9a-f]{7,40})`", text)))
bad = [s for s in shas if int(subprocess.check_output(
    ["git", "rev-list", "--count", f"{s}..origin/main", "--", *PATHS], text=True).strip()) >= THRESHOLD]
for s in bad:
    print(f"::error::RT ledger anchor {s} is behind >= {THRESHOLD} commits touching referenced paths")
sys.exit(1 if bad else 0)
```

两条检查都只读 git 历史与台账正文，不改任何实现；触发时输出的是「该刷新哪一行」，不是「门禁通过与否」。

**机器台账状态已更新。** 在此前取证基线 `d35d47bf53784a91292239d6aa83e6f5c42f10f6` 上，`scripts/ci/rt_gates.json` 中 `RT-01`–`RT-20` 曾全部为 `Pending`；当时 `python scripts/ci/check_rt_gates.py`（退出码 4）的历史输出为：

```
RT SUMMARY: passed=0 failed=0 not_runnable=5 path_missing=15
RT gate evaluation: NOT READY (path_missing=15 not_runnable=5); no RT gate has a recorded passing run.
```

在当前基线 `f913cd67c75c5f8b811ac41867babe23a85771ee` 上重新核验，`RT-01`、`RT-02` 已为 `Passed`，其余 18 个 gate 仍为 `Pending`。`python -X utf8 scripts/ci/check_rt_gates.py`（退出码 4）的当前输出为：

```
RT SUMMARY: passed=0 failed=0 not_runnable=12 path_missing=8 registered_pending=8
RT gate evaluation: NOT READY (passed=0 failed=0 not_runnable=12 path_missing=8 registered_pending=8); a gate counts as PASSED only after a recorded run exited 0, and a registration never counts as one.
```

本文件不修改该 JSON。机器台账中的 `Passed` 状态不等同于本文件对架构证据的 `PROVEN` 判定。**只有 `RT-07` 与 `RT-15` 被判为 `PROVEN`，且都附实跑输出。**

## 2. 取证环境

### 2.1 本次同步（当前事实，基线 `d35d47bf`）

- 基线：`origin/main` = `d35d47bf53784a91292239d6aa83e6f5c42f10f6`（2026-12-03 14:20:06 +0800，`ci(gates): wire the work-item ID availability preflight into the registry job (#2479)`）
- 工作树：`%TEMP%\opencode\ledsync`，`origin/main` 的独立 worktree；未改动 `crates/`、V3 契约正文、`scripts/ci/` 检查器
- 工具链：`cargo 1.100.0`、`gcc 16.2.0 (MinGW-W64 x86_64-ucrt-posix-seh)`、`CC=gcc`
- 本次只重跑**台账直接引用**的定向用例，以及被 `#2431`（RT-02 配置化）与 `#2474`（RT-01 写路径收敛）触及的用例；未重跑全套 crate（磁盘余量不足，见 §2.1 末行）。

```
cargo test -p brain-cli nt05_                                -> 4 passed  (nt05_config_overrides_merge_by_priority / nt05_zero_budget_is_rejected /
                                                                             nt05_invalid_external_config_fails_closed / nt05_embedded_defaults_are_available)
cargo test -p brain-cli bounded_lexical                       -> 3 passed
cargo test -p memory-storage-sqlite --test rt02_single_uow_fence -> 1 passed (rt02_d_fence_advanced_in_same_tx_fails_closed)
cargo test -p memory-storage-sqlite --test uow_atomicity      -> 6 passed
cargo test -p memory-storage-sqlite --test forget_t1_t2       -> 7 passed
cargo test -p memory-runtime --test rt_07_watermark_conversion   -> 6 passed
cargo test -p memory-runtime --test rt_05_replay_rejection       -> 5 passed
cargo test -p memory-domain --test rt_05_cursor_epoch_isolation  -> 6 passed
cargo test -p bmcp-server --test rt_15_transport_identity        -> 2 passed
cargo test -p bmcp-protocol --test rt_17_untrusted_taint_propagation -> 5 passed
python -X utf8 -m pytest scripts/ci/test_rt_19_crate_layering.py -q -> 8 passed in 0.73s
python -X utf8 -m pytest scripts/ci/test_rt_20_crate_graph.py -q     -> 5 passed in 0.18s
```

静态取证（同一基线）：

```
git grep -o "transaction_with_behavior" HEAD -- crates/ | wc -l   -> 14
git grep -c "transaction_with_behavior" HEAD -- crates/           -> 7 files; memory-storage-sqlite/src/lib.rs = 4
git grep -o "begin_nested" HEAD -- crates/ | wc -l                -> 0
git grep -c "search_fts5" HEAD -- crates/brain-cli/               -> 0 (no match)
git grep -n "DEFAULT_RECALL_MAX" HEAD -- crates/                  -> only 4 provenance comments in recall-limits.defaults.conf
python -X utf8 -c "…rt_gates.json…"                               -> [historical snapshot at d35d47bf53784a91292239d6aa83e6f5c42f10f6] every gate status == Pending
python -X utf8 -c "…rt_gates.json…"                               -> [current snapshot at f913cd67c75c5f8b811ac41867babe23a85771ee] RT-01=Passed, RT-02=Passed, RT-03..RT-20=Pending
```

**未重跑全套 crate 的原因**：取证机上磁盘余量一度只剩 5 GB，`cargo test -p memory-storage-sqlite` 直接失败于
`os error 112`（磁盘空间不足）。清理本车道自己的 `target/` 后改为共享 `CARGO_TARGET_DIR`，只跑定向用例。
因此**本文件不给出当前基线的 crate 级总计数**，避免用旧总数冒充新事实。

### 2.2 首次取证（历史记录，基线 `bb8a3b04`，已被 §2.1 取代）

以下数字反映 `#2455` 合并时的状态，**不得作为当前事实引用**，仅用于说明这次同步改了什么：

- 基线：`origin/main` = `bb8a3b048203e3dcd8f42738b4916204f027760e`（2026-12-03 11:40:40 +0800，`test(brain-cli): pin --recall-partition refusal and zero-candidate return (#2419)`）
- 实跑命令与输出（全部 `exit=0`）：

```
cargo test -p memory-event-store-sqlite  -> 9 suites  passed=74   failed=0 ignored=2
cargo test -p brain-cli                  -> 21 suites passed=90   failed=0 ignored=0
cargo test -p memory-storage-sqlite      -> 24 suites passed=217  failed=0 ignored=0
cargo test -p memory-compiler            -> 2 suites  passed=139  failed=0 ignored=0
cargo test -p memory-runtime             -> 7 suites  passed=132  failed=0 ignored=0
cargo test -p bmcp-server                -> 8 suites  passed=102  failed=0 ignored=1
cargo test -p bmcp-protocol              -> 17 suites passed=243  failed=0 ignored=0
cargo test -p memory-domain              -> 6 suites  passed=218  failed=0 ignored=0
python -m pytest scripts/ci/test_rt_19_crate_layering.py -q  -> 8 passed in 0.50s
python -m pytest scripts/ci/test_rt_20_crate_graph.py -q     -> 5 passed in 0.14s
```

合计 1215 个测试通过、0 失败、3 个显式 `ignored`（SC-16、SC-17 与 bmcp-server 一项，均带原因）。

**`#2455` 当时修掉的既有缺陷**：`origin/main` 上 `python -m pytest scripts/ci/test_rt_19_crate_layering.py` 本是**红的**
（`registered edges no longer exist: [('memory-compiler','rusqlite')]`），原因是 `#2410` 已在 `memory-compiler/Cargo.toml` 删除 `rusqlite`，
但 `scripts/ci/rt19_pending_removal.json` 仍登记该边。`#2455` 删除这条失效基线项，测试恢复 8 passed。
该测试在 `#2455` 编写台账时已经被 workflow 引用，并非未接入 CI。`.github/workflows/arch-gates.yml` 中名为 `Run RT-19 and RT-20 graph tests` 的 step 早在 `#2342`（commit `774653cdcf`，2026-12-02 23:06:39 +0800，`test(ci): make RT-19 and RT-20 (graph half) genuinely evaluable (AID-2026-803)`）就已加入，并通过 `RT19_BASE_SHA` 环境变量传入 PR base SHA、merge-group base SHA 或 `github.event.before`。该 step 执行：

- `python3 -m unittest discover -s scripts/ci -p "test_rt_19_*.py" -v`
- `python3 -m unittest discover -s scripts/ci -p "test_rt_20_*.py" -v`

因此，原先关于「该测试未被任何 workflow 引用」的陈述不成立。至于 `#2455` 之前 main 上的红灯为何没有在 CI 暴露，本文件不给结论；现有实测证据不足以确定原因。

### 2.3 RT-02 / RT-04 / RT-16 增量核验（基线 `3723e203abdae7a0b2a6abce223b5c7c3db76871`）

- 基线：`origin/main` = `3723e203abdae7a0b2a6abce223b5c7c3db76871`。
- 本基线包含 PR #2630（#2383 Phase 2A）和 PR #2639（RT-04 / RT-16 测试增强）。
- GitHub Actions：
  - Architecture Gates：run `47140500815`，结论 `success`；`rt-gates`、`public-api-snapshot`、`crate-layering` 三个 job 均成功。
  - Rust Phase 1 Workspace Tests：run `47140500719`，结论 `success`；`rust-workspace-test` job 成功。
  - Rust Workspace Test job 的 `Test all workspace targets`、`Test workspace doctests`、`Clippy all workspace targets, warnings denied` 均成功。
- 两个 workflow 的 `head_sha` 均为 `3723e203abdae7a0b2a6abce223b5c7c3db76871`。因此，本节引用的 workspace integration tests 已在该基线上通过；不再将 RT-04 / RT-16 记为「有测试但未运行」。
- `scripts/ci/rt_gates.json` 仍是独立机器登记状态；workflow 成功不等于该 JSON 自动写入 `Passed`，也不改变本文件按 V3 覆盖完整度作出的 `PROVEN` / `PARTIAL` 判定。

RT-02：
- `crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs` 的五个测试已随 workspace all-targets 测试通过：
  - `unfenced_target_is_visible_on_every_production_read_path`
  - `d_authority_fence_row_alone_hides_the_read_path`
  - `version_fence_row_hides_only_the_fenced_version`
  - `production_fence_writer_retires_the_target_in_the_same_transaction`
  - `legacy_projection_row_alone_never_answers_the_d_authority_question`
- 这些测试补强了生产 FTS/read 路径的 D Authority fence 门控、写路径拒绝，以及 legacy projection 的 deny-only 行为。
- 状态仍为 `PARTIAL`：五项预算值尚未实测校准；`max_scan_bytes`、`max_tokens`、`max_candidates`、`timeout` 尚缺专项截断证明；FTS5 不参与 admission decisions 仍缺直接断言。

RT-04：
- 新增文件：`crates/bmcp-server/tests/rt_04_evidence_construction.rs`。
- 该文件的 12 个测试随 workspace all-targets 测试通过，覆盖：
  - `ForgetFenceEvidence`、`CommitEvidence`、`AuthorizationEvidence` 的 serde 序列化 / 反序列化限制；
  - Evidence 结构体字面量、unchecked / numeric 构造入口的编译失败探针；
  - 合法 issuer 签发的正向控制；
  - 未篡改 Evidence triple 的接受，以及 epoch、identity、cursor、fence state 篡改的拒绝。
- 测试覆盖 RT-04 的 Evidence 防伪要求，且已在当前基线上实跑通过。状态更新为 `PROVEN`。

RT-16：
- 文件：`crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs`。
- 该文件的 8 个测试随 workspace all-targets 测试通过，其中新增 `rt_16_sqlite_search_and_read_are_isolated_by_authenticated_tenant` 使用 file-backed `SqliteMemoryStorage`，验证 tenant A / tenant B 的 search/read 隔离、跨 tenant 读取不泄露资源 ID 或内容，以及 same-tenant positive read。
- 状态更新为 `PARTIAL`，而不是 `PENDING`：测试已经在当前基线上通过，但新增 SQLite 测试使用文件内自定义的 `SqliteTenantReadPort`，没有经过生产 composition root 实际装配的 read adapter。生产 adapter 的跨租户隔离仍缺直接证据。
- 关闭剩余缺口需要通过生产 composition root 和生产 read adapter 重跑 tenant A / tenant B 的 search、跨 tenant candidate read、same-tenant positive read，并断言失败响应不泄露 tenant B 的 ID 或内容。

本节的成功实跑依据是上述两个 workflow 在同一完整 SHA 上的成功结论；不把 architecture gate job 成功单独解释为 Rust 测试通过。

## 3. 逐条定级

### RT-01 — `D Fence + Storage Projection + 7 Ports in single UoW; no 2nd conn / nested tx / full rollback proof`

**Status**: `PARTIAL`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| D Fence + Storage Projection 在同一 UoW 内 | `crates/memory-storage-sqlite/tests/uow_atomicity.rs` `uow_atomicity_rolls_back_fence_and_index_together` 实跑 ok | 满足（单测试） |
| 7 Ports in single UoW | `scripts/ci/rt_gates.json` 的 `planned_test_path` = `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs`，文件仍不存在（`PATH_MISSING`）；`#2474` 新增 `crates/memory-storage-sqlite/tests/rt02_single_uow_fence.rs` `rt02_d_fence_advanced_in_same_tx_fails_closed`（1 passed），证明 FTS 写跑在调用方单一 `ActiveWriteTx` 内并由 `DAuthorityPort` 门控 | 部分（只覆盖 FTS 一条写路径，非七 Port 全覆盖） |
| `no 2nd conn` | 无测试断言连接数 | `NO-EVIDENCE` |
| `nested tx` | `git grep -o "begin_nested" HEAD -- crates/` → 0 命中 | 部分（API 面已收敛，但无「不嵌套」断言） |
| `no … commit independently` | `git grep -o "transaction_with_behavior" HEAD -- crates/` → **14** 处 / 7 文件（`memory-event-store-sqlite/src/{admission_ledger.rs 1, authoritative_fence.rs 3, payload.rs 1}`、`memory-storage-sqlite/src/{authoritative_fence.rs 1, conflict_store.rs 3, context_version_store.rs 1, lib.rs 4}`）；`memory-event-store-sqlite/src/lib.rs` 已归零 | 未满足（生产代码仍自开 14 个 `BEGIN IMMEDIATE`） |
| `full rollback proof` | 同 `uow_atomicity_rolls_back_fence_and_index_together` 只覆盖 fence+index；无全表回滚用例 | 部分 |
| Lock-timeout / Busy-retry | `uow_begin_retries_and_succeeds_after_lock_release`、`uow_begin_returns_lock_busy_after_retry_exhaustion`、`uow_begin_does_not_retry_non_busy_sqlite_errors` 实跑 ok | 满足（UoW 层） |
| WAL initialization / Migration write-lock | 无对应测试文件或断言 | `NO-EVIDENCE` |

**Gap**: 七 Port 的单 UoW 用例仍不存在（`rt_01_single_uow.rs` 缺失），`#2474` 只把 FTS 一条写路径纳入调用方事务；生产代码仍有 14 处自开事务（`memory-storage-sqlite/src/lib.rs` 独占 4 处），且无测试断言「不嵌套 / 不独立提交 / 不开第二连接」；WAL 初始化与迁移写锁无验证。计数轨迹：28（`bb8a3b04` 之前）→ 19（`bb8a3b04`）→ **14（`d35d47bf`）**。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-02 — `FTS writes gated by current D Authority; no local projection self-decision`

**Status**: `PARTIAL`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| FTS writes gated by current D Authority | `uow_fts_write_path_requires_active_write_tx`、`rt02_stale_when_cursor_advances_without_generation_change`；`crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs` 中 `d_authority_fence_row_alone_hides_the_read_path`、`production_fence_writer_retires_the_target_in_the_same_transaction` | 满足；当前基线 workspace all-targets 实跑通过 |
| no local projection self-decision | `git grep -c "search_fts5" origin/main -- crates/brain-cli/` → 0；`git grep -c "fts5" origin/main -- crates/brain-cli/src/` → 0；`legacy_projection_row_alone_never_answers_the_d_authority_question` | 满足；静态检查及测试均有证据 |
| ALL production search paths MUST use Lexical Fallback（§5.3.5） | 同上静态 0 命中；`crates/memory-storage-sqlite/tests/forget_t1_t2.rs` `default_retrieval_is_the_bounded_fail_closed_lexical_fallback` | 满足；已有实跑证据 |
| FTS5 must never participate in admission decisions | 静态 0 命中；无直接 admission decision 断言 | 部分 |
| Bounded: max scan bytes / versions / tokens / candidates / execution time | `#2431` 已配置化：`crates/brain-cli/src/main.rs` 的 `load_recall_configuration` 按 CLI > env > 文件 > 嵌入默认合并；五个配置项为 `max_scan_bytes`、`max_versions`、`max_tokens`、`max_candidates`、`timeout_ms`；`nt05_config_overrides_merge_by_priority`、`nt05_zero_budget_is_rejected`、`nt05_invalid_external_config_fails_closed`、`nt05_embedded_defaults_are_available` | 部分：配置化已完成，五值仍未实测校准 |
| 触发预算后的确定性截断 | `bounded_lexical_scan_truncates_on_max_versions`、`bounded_lexical_truncation_reaches_the_gate_as_an_index_gap`、`bounded_lexical_order_is_deterministic` | 部分：只验 `max_versions`；`max_scan_bytes`、`max_tokens`、`max_candidates`、`timeout` 无专项截断用例 |
| 返回前重新校验 authority snapshot | `legacy_version_forget_is_detected_by_cli_authority_snapshot_and_revalidation` | 满足；已有实跑证据 |
| #2630 D Authority / FTS read-path 增量测试 | `crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs` 五项测试：`unfenced_target_is_visible_on_every_production_read_path`、`d_authority_fence_row_alone_hides_the_read_path`、`version_fence_row_hides_only_the_fenced_version`、`production_fence_writer_retires_the_target_in_the_same_transaction`、`legacy_projection_row_alone_never_answers_the_d_authority_question` | 满足；Rust Phase 1 Workspace Tests run `47140500719` 在当前基线 `3723e203a` 的 `Test all workspace targets` 成功 |

**Gap**: #2630 的五项 D Authority / FTS read-path 测试已在 `3723e203abdae7a0b2a6abce223b5c7c3db76871` 上通过，进一步证明 D fence 对生产 read path 的门控，以及 legacy projection 只能 deny、不能回答 D Authority 问题。但五个预算值仍未实测校准；`.conf` 中数字仍是历史工程起点，不是实测生产容量上限；`max_versions` 之外四项仍无专项截断用例；「FTS5 不得参与准入决策」只有静态 0 命中，缺直接断言。

**Last verified**: `3723e203abdae7a0b2a6abce223b5c7c3db76871` @ 2026-12-03

### RT-03 — `Concurrent Forget/Read/Index fails closed with zero split-brain`

**Status**: `PARTIAL`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| Concurrent Forget + Read | `crates/memory-storage-sqlite/tests/context_version_persistence.rs` `concurrent_forget_fence_and_read_snapshot_stay_consistent` 实跑 ok | 部分（两方，非三方） |
| Concurrent Index | 无 Index 参与的并发用例 | `NO-EVIDENCE` |
| fails closed | 无「并发冲突必须失败关闭」断言 | `NO-EVIDENCE` |
| zero split-brain | 无 split-brain 判定断言 | `NO-EVIDENCE` |

**Gap**: 只有 Forget/Read 两方一致性用例；没有 Forget/Read/Index 三方并发、没有 fail-closed 断言、没有 split-brain 判定。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-04 — `Evidence structs reject `serde` deserialization & unchecked construction`

**Status**: `PROVEN`

实跑：
- Rust Phase 1 Workspace Tests：run `47140500719`，`head_sha = 3723e203abdae7a0b2a6abce223b5c7c3db76871`，结论 `success`。
- job `rust-workspace-test` 的 `Test all workspace targets` 成功，覆盖 `crates/bmcp-server/tests/rt_04_evidence_construction.rs`。

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| reject `serde` deserialization | `untrusted_json_cannot_deserialize_evidence`、`all_authority_evidence_types_reject_serde_round_trips`；覆盖 `ForgetFenceEvidence`、`CommitEvidence`、`AuthorizationEvidence` | 满足；当前基线实跑通过 |
| reject unchecked construction | `no_unchecked_or_numeric_evidence_constructors_exist`、`authorization_evidence_cannot_be_forged_outside_its_issuer` | 满足；当前基线实跑通过 |
| reject direct struct construction | `struct_literals_cannot_construct_either_evidence_type`、`authorization_evidence_cannot_be_forged_outside_its_issuer` | 满足；当前基线实跑通过 |
| valid issuer construction remains available | `authorization_evidence_cannot_be_forged_outside_its_issuer` 的 `support::accepts` 正向控制；`an_untampered_triple_is_accepted` | 满足；当前基线实跑通过 |
| tampering rejected by verification entrance | `a_tampered_epoch_is_rejected_as_expired`、`tampered_identity_dimensions_are_rejected_individually`、`tampered_cursor_and_canonical_commit_are_rejected`、`tampered_fence_state_is_rejected` | 满足；当前基线实跑通过 |

**Gap**: 无 RT-04 剩余缺口。三种 authority Evidence 的 serde 限制、直接构造限制、合法签发正向控制及验证入口 tampering 测试均已在当前基线上通过。

**Last verified**: `3723e203abdae7a0b2a6abce223b5c7c3db76871` @ 2026-12-03

### RT-05 — `Four cursor/epoch domains isolated; cross-principal/tenant/scope replay rejected`

**Status**: `PARTIAL`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| Four cursor/epoch domains isolated | `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs` 6 项全部实跑 ok：`four_domains_are_pairwise_incomparable_unaddable_and_unconvertible`、`no_cursor_or_epoch_is_default_constructible`、`no_cross_domain_max_or_min_synthesis`、`same_domain_operations_remain_available`、`index_generation_is_not_a_canonical_commit_cursor`、`harness_rejects_a_broken_snippet_and_accepts_a_valid_one` | 满足 |
| cross-principal replay rejected | 该文件无 principal 维度用例 | `NO-EVIDENCE` |
| cross-tenant replay rejected | 该文件无 tenant 维度用例 | `NO-EVIDENCE` |
| cross-scope replay rejected | 该文件无 scope 维度用例 | `NO-EVIDENCE` |

**Gap**: 四个 domain 的不可互换已被编译期 harness 固定；「跨 principal/tenant/scope 重放必须被拒」没有任何用例。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-06 — `PermissionEpoch advance invalidates stale Evidence`

**Status**: `NO-TEST-EXISTS`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| PermissionEpoch advance invalidates stale Evidence | `git grep -l "PermissionEpoch" origin/main -- crates/bmcp-protocol/tests/` → NONE；计划文件 `crates/bmcp-protocol/tests/rt_06_permission_epoch_invalidation.rs` 不存在 | `NO-EVIDENCE` |

**Gap**: 计划测试文件不存在，`bmcp-protocol` 测试目录对 `PermissionEpoch` 零引用；无任何覆盖。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-07 — `IndexWatermark -> DerivedIndexWatermark` single auditable conversion preserving gaps/unknowns

**Status**: `PROVEN`

实跑：`cargo test -p memory-runtime --test rt_07_watermark_conversion` → `6 passed; 0 failed; 0 ignored; exit=0`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| `IndexWatermark -> DerivedIndexWatermark` | `crates/memory-runtime/tests/rt_07_watermark_conversion.rs` `conversion_is_pure_and_deterministic` 实跑 ok（断言 partition_id / applied_through / fence / epoch / generation 全部原样携带） | 满足 |
| single conversion | `exactly_one_conversion_exists_in_the_workspace` 实跑 ok：扫描 `crates/**/*.rs`，断言 `impl From<IndexWatermark> for DerivedIndexWatermark` 只出现在 `memory-runtime/src/verified_read.rs` | 满足 |
| auditable | `conversion_is_pure_and_deterministic` 实跑 ok（同一输入两次转换结果相等） | 满足（审计性 = 纯函数 + 唯一定义，不含持久化审计日志） |
| preserving gaps | `a_reported_gap_is_carried_over_untouched` 实跑 ok（`has_gap` 原样保留，且 gapped 分区不得有 verified generation） | 满足 |
| preserving unknowns | `an_unreported_fence_leaves_the_generation_unknown`、`a_zero_generation_stays_unknown_instead_of_becoming_generation_zero`、`an_imbalanced_partition_is_not_silently_max_merged` 全部实跑 ok（unknown 不得物化为 generation 0，不得对两个 cursor 取 max） | 满足 |

**Gap**: 无功能缺口。限定：本判定只覆盖「纯函数 + 唯一转换定义 + gap/unknown 保真」，不覆盖持久化审计日志形态。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-08 — `Multi-turn User/Assistant history ordering intact across Region Stage changes`

**Status**: `NO-TEST-EXISTS`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| Multi-turn ordering intact | `crates/memory-context/tests/` 现有 8 个文件（budget_vector、content_hash_integrity、delivery_attempt_ledger、delivery_determinism、delivery_lifecycle、marginal_coverage_selection、observability、sufficiency_report）无排序用例；计划文件 `rt_08_history_ordering.rs` 不存在 | `NO-EVIDENCE` |
| across Region Stage changes | `git grep -l "RegionStage\|Stage0Full\|Stage3Offloaded" origin/main -- crates/*/tests/` → NONE | `NO-EVIDENCE` |

**Gap**: 计划测试文件不存在；测试目录对 Region Stage 枚举零引用。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-09 — `Host Thinking Read-Back isolated from historical Assistant text; digest invalidation sound`

**Status**: `NO-TEST-EXISTS`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| Thinking Read-Back isolated | `git grep -l "thinking" origin/main -- crates/memory-context/tests/` → NONE；计划文件 `rt_09_thinking_readback_isolation.rs` 不存在 | `NO-EVIDENCE` |
| digest invalidation sound | `git grep -l "RegionDigest" origin/main -- crates/*/tests/` → NONE | `NO-EVIDENCE` |

**Gap**: 计划测试文件不存在；`thinking` 与 `RegionDigest` 在测试目录均零引用。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-10 — `High-Cache` / `Balanced` / `Low-Cache` satisfy 5 semantic-equivalence invariants

**Status**: `NO-TEST-EXISTS`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| 三种 Cache Policy 的 5 条语义等价不变量 | `git grep -l "CachePolicy\|CacheBreakpoint" origin/main -- crates/*/tests/` → NONE；计划文件 `rt_10_cache_policy_equivalence.rs` 不存在 | `NO-EVIDENCE` |

**Gap**: 计划测试文件不存在；CachePolicy 类型在测试目录零引用，5 条不变量无一条有断言。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-11 — `High-Cache` tail rotation rotates whole `ConversationTurn`s preserving `ToolCall`/`ToolResult`

**Status**: `NO-TEST-EXISTS`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| tail rotation 以整个 `ConversationTurn` 为单位 | `git grep -l "ConversationTurn" origin/main -- crates/*/tests/` → NONE；计划文件 `rt_11_conversation_turn_rotation.rs` 不存在 | `NO-EVIDENCE` |
| 保留 `ToolCall`/`ToolResult` pairing | 无对应用例 | `NO-EVIDENCE` |

**Gap**: 计划测试文件不存在；`ConversationTurn` 在测试目录零引用。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-12 — `T1 online Forget completes without waiting for `VACUUM` or global connection close`

**Status**: `PARTIAL`

实跑：`cargo test -p memory-storage-sqlite --test forget_t1_t2` → `7 passed; 0 failed; exit=0`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| T1 在线完成 | `t1_fences_projects_and_enqueues_without_reclaiming` 实跑 ok（T1 返回后 `read_current` 已为 `None`） | 满足 |
| 不等待 `VACUUM` / 不做物理回收 | 同用例实跑 ok：T1 后 canary 字节仍在（`after > 0`），只把 cleanup 任务以 `pending` 入队 | 满足 |
| 不等待 global connection close | 同用例在连接仍打开时即返回；无并发长连接用例显式断言 | 部分 |
| T1 时延 | `t1_median_latency_is_millisecond_scale` 实跑 ok | 满足 |
| T1 依赖 D Authority 而非 legacy max+1 | `t1_uses_d_authority_values_not_legacy_max_plus_one`、`t1_without_d_authority_singleton_fails_closed_and_writes_nothing` 实跑 ok | 满足 |

**Gap**: 「不等待 global connection close」只由「连接未关即返回」隐式体现，没有并发长连接/长读者的显式断言。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-13 — `T2 maintenance retries cleanly when blocked by long-running readers`

**Status**: `NO-TEST-EXISTS`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| long-running reader 阻塞 | `git grep -l "retry" origin/main -- crates/memory-storage-sqlite/tests/` 仅命中 `uow_atomicity.rs`（UoW 层 busy-retry，非 T2 维护） | `NO-EVIDENCE` |
| T2 干净重试 | 计划文件 `rt_13_maintenance_reader_contention.rs` 不存在 | `NO-EVIDENCE` |

**Gap**: 计划测试文件不存在；现有 retry 用例只覆盖 UoW 的 `BEGIN IMMEDIATE` 锁竞争，不覆盖 T2 维护任务被长读者阻塞后的重试。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-14 — `WAL / SHM / Journal / Backup purge state independently auditable`

**Status**: `PARTIAL`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| WAL / SHM 回收 | `t2_reclaims_canary_across_db_wal_and_shm` 实跑 ok（`forget_t1_t2.rs`） | 部分（DB+WAL+SHM 三方） |
| Journal 回收 | 无 Journal 专项断言 | `NO-EVIDENCE` |
| Backup 回收 | 无 Backup 专项断言 | `NO-EVIDENCE` |
| 各状态可独立审计 | `git grep -l "PurgeState\|purge_state" origin/main -- crates/*/tests/` → NONE；计划文件 `rt_14_purge_state_audit.rs` 不存在 | `NO-EVIDENCE` |

**Gap**: 只有 DB/WAL/SHM 的 canary 回收用例；Journal 与 Backup 无覆盖，且不存在可独立审计的 purge state 断言。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-15 — `BMCP rejects/ignores untrusted `params.principal_id`; uses `TransportContext` identity`

**Status**: `PROVEN`

实跑：`cargo test -p bmcp-server --test rt_15_transport_identity` → `2 passed; 0 failed; exit=0`
（另：`cargo test -p bmcp-server --test tool_dispatch principal_id` → `1 passed`）

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| rejects/ignores untrusted `params.principal_id` | `rt_15_transport_identity_reaches_memory_port_and_cannot_be_overridden_by_params` 实跑 ok：请求同时带 `params.principal_id:"attacker-principal"` 与 `params.tenant_id:"attacker-tenant"`，注入的 memory port 收到的仍是 `transport-principal` / `transport-tenant` | 满足 |
| uses `TransportContext` identity | 同用例实跑 ok：身份来自 `TransportAuthenticator::authenticate(credential)` 返回的 `AuthenticatedTransportIdentity`（出带传输身份），不是 JSON-RPC 参数 | 满足（实现类型名为 `AuthenticatedTransportIdentity`） |
| 无效传输凭据必须 fail-closed | `rt_15_invalid_transport_credential_never_reaches_memory_port` 实跑 ok：`error == "Unauthenticated"`，且 memory port 从未被调用 | 满足 |

**Gap**: 无功能缺口。限定：V3 正文用的类型名是 `TransportContext` / `CallerAuthenticator` / `AuthenticatedCaller`，实现中对应 `TransportAuthenticator` / `AuthenticatedTransportIdentity`；本条按语义判定为满足。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-16 — `Unauthorized principal blocked from cross-tenant search/read (fail-closed)`

**Status**: `PARTIAL`

实跑：
- Rust Phase 1 Workspace Tests：run `47140500719`，`head_sha = 3723e203abdae7a0b2a6abce223b5c7c3db76871`，结论 `success`。
- job `rust-workspace-test` 的 `Test all workspace targets` 成功，覆盖 `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs`。

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| transport tenant / principal spoofing rejected | `rt_16_cross_tenant_spoofing_never_reaches_port`、`rt_16_argument_tenant_and_principal_spoofing_is_rejected` | 满足；当前基线实跑通过 |
| missing / invalid credentials fail closed | `rt_16_missing_or_invalid_credentials_fail_closed`、`rt_16_missing_tenant_is_rejected_at_the_transport_boundary` | 满足；当前基线实跑通过 |
| missing scope / capability fail closed | `rt_16_missing_scope_or_capability_fails_closed` | 满足；当前基线实跑通过 |
| cross-tenant resource rejected without disclosure | `rt_16_cross_tenant_resource_is_rejected_without_disclosure`；`rt_16_sqlite_search_and_read_are_isolated_by_authenticated_tenant` 使用 file-backed `SqliteMemoryStorage` 验证跨 tenant search/read 不泄露 ID 或内容 | 满足；当前基线实跑通过 |
| same-tenant access remains available | `rt_16_same_tenant_resource_is_returned_with_exact_facts`；新增 SQLite 测试验证 tenant A 自己的候选项和内容可正常读取 | 满足；当前基线实跑通过 |
| production read adapter is tenant-isolated | 新增 SQLite 测试使用测试文件内自定义的 `SqliteTenantReadPort`，不是生产 composition root 实际装配的 read adapter | `NO-EVIDENCE` |

**Gap**: #2639 已补入 file-backed SQLite 双 tenant 测试，且全部 RT-16 测试已在当前基线上实跑通过；因此不再是「无测试」或「测试未运行」。但新增测试自行实现 `SqliteTenantReadPort`，租户 scope 选择和 SQLite 读取逻辑属于测试 adapter，尚未经过生产 composition root 实际装配的 read adapter。测试通过不能证明生产 adapter 本身执行相同的 tenant 隔离。

关闭剩余缺口需要用生产 composition root 和生产 read adapter 重跑 tenant A / tenant B 的 search、跨 tenant candidate read、same-tenant positive read，并断言失败响应不泄露 tenant B 的 ID 或内容。

**Last verified**: `3723e203abdae7a0b2a6abce223b5c7c3db76871` @ 2026-12-03

### RT-17 — `Untrusted` Taint persists across Search, Read, Compression, Projection

**Status**: `PARTIAL`

实跑：`cargo test -p bmcp-protocol --test rt_17_untrusted_taint_propagation` → `5 passed; 0 failed; exit=0`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| Taint 在协议信封层保真 | 5 项实跑 ok：`rt17_protocol_envelope_preserves_direct_untrusted_taint`、`..._preserves_derived_taint`、`..._preserves_both_taint_bits`、`..._does_not_accept_duplicate_taint_keys`、`..._rejects_trailing_data_after_taint_payload` | 满足（信封层） |
| persists across Search | 无 Search 阶段 taint 用例 | `NO-EVIDENCE` |
| persists across Read | 无 Read 阶段 taint 用例 | `NO-EVIDENCE` |
| persists across Compression | `git grep -l "TaintSet" origin/main -- crates/*/tests/` → NONE；`memory-context/tests/` 无 taint 用例 | `NO-EVIDENCE` |
| persists across Projection | 同上 | `NO-EVIDENCE` |

**Gap**: 只覆盖协议信封的编码/解码保真；Search、Read、Compression、Projection 四段的传播链路无任何用例。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-18 — `BMCP `Schema<->Dispatch<->Authz`, `OutputSchema<->Return`, and unknown-tool deny CI parity`

**Status**: `PARTIAL`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| `Schema<->Dispatch` parity | `crates/bmcp-protocol/tests/dispatch_unified_1_2_17.rs`、`message_type_inventory_parity.rs`、`unified_1_2_17_schema_drift.rs` 存在并随 crate 实跑通过 | 部分（有 parity 测试，未逐条核对是否覆盖 Schema↔Dispatch） |
| `Dispatch<->Authz` parity | 无 Authz 侧 parity 用例 | `NO-EVIDENCE` |
| `OutputSchema<->Return` parity | 无专项用例 | `NO-EVIDENCE` |
| unknown-tool deny CI parity | `git grep -l "unknown_tool\|unknown.tool" origin/main -- crates/*/tests/` → NONE；计划文件 `rt_18_catalog_parity.rs` 不存在 | `NO-EVIDENCE` |

**Gap**: 存在 schema drift / inventory parity 测试，但 `Dispatch<->Authz`、`OutputSchema<->Return` 与 unknown-tool deny 三项没有对应用例，计划测试文件也不存在。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-19 — `memory-compiler` removes `rusqlite` & `default = ["sqlite"]`

**Status**: `PARTIAL`

历史实跑记录：`python -m pytest scripts/ci/test_rt_19_crate_layering.py -q` → `8 passed in 0.27s`；该次运行的独立 commit SHA 未在原记录中注明，不将其作为当前基线结果。

当前基线 `f913cd67c75c5f8b811ac41867babe23a85771ee` 实跑：`python -X utf8 -m pytest scripts/ci/test_rt_19_crate_layering.py -q` → `8 passed in 0.50s`，exit 0。

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| removes `default = ["sqlite"]` | `crates/memory-compiler/Cargo.toml`：`[features] default = []` | 满足 |
| removes `rusqlite` | `crates/memory-compiler/Cargo.toml` 已无 `rusqlite`（`#2410` 落地）；`git grep -n "rusqlite" -- crates/memory-compiler/` 仅命中历史日志 `VERIFICATION.txt` | 满足 |
| removes `memory-event-store-sqlite` | 同文件仍有 `memory-event-store-sqlite = { path = "...", optional = true }`；`sqlite` feature 含 `dep:memory-event-store-sqlite` | 未满足 |
| Moves the eight `AdmissionStore` DDL to `memory-event-store-sqlite` | `crates/memory-compiler/src/admission.rs` 中 `CREATE TABLE` 0 命中；8 张准入表由 `memory-event-store-sqlite/src/` 承载 | 满足 |
| retaining `final_publication_gate` through Ports | `crates/memory-event-store/src/admission.rs` `AdmissionLedgerPort` / `AdmissionTx`；`memory-event-store-sqlite/src/admission_ledger.rs` 实现 | 满足 |
| 门禁测试是否证明「已移除」 | `#2455` 已删除 `rt19_pending_removal.json` 中失效的 `memory-compiler -> rusqlite` 条目；另有一条此前记录 `python -X utf8 -m pytest scripts/ci/test_rt_19_crate_layering.py -q` → `8 passed in 0.73s`（原记录未注明独立 commit sha，不作为当前基线结果）；当前基线 `f913cd67c75c5f8b811ac41867babe23a85771ee` 实跑同一条命令 → `8 passed in 0.50s`，exit 0；剩余基线仅 `memory-compiler -> memory-event-store-sqlite` | 部分（rusqlite 侧已可核验，另一条仍待移除） |

**Gap**: `memory-event-store-sqlite` 仍是 `memory-compiler` 的可选直接依赖；`rusqlite` 已移除且基线已对齐。门禁测试仍只是待移除基线上的 `head ⊆ base` 棘轮。

**Last verified**: `d35d47bf53784a91292239d6aa83e6f5c42f10f6` @ 2026-12-03

### RT-20 — `Full 14-crate (+ `brain-bench`) dependency graph & concurrent stress checks pass CI`

**Status**: `PARTIAL`

实跑：`python -m pytest scripts/ci/test_rt_20_crate_graph.py -q` → `5 passed in 0.13s`

| 子要求（V3 原文片段） | 证据 | 判定 |
|---|---|---|
| Full 14-crate (+ `brain-bench`) dependency graph | 5 passed；断言 `len(members) == EXPECTED_LAYERED_PACKAGES + 1` 与 `out_of_scope == {"brain-bench"}` | 满足（图与成员） |
| 依赖矩阵对账：`DEP-UP-04` 单边例外 | `scripts/ci/crate_layers.json`：`rules_version 4`；`DEP-UP-04` 为 `kind: layer`、`L3 -> L4`，`exceptions` 仅一条 `agent-integration -> memory-runtime`（理由写明「This single edge is permitted by ruling; every other L3 -> L4 edge stays forbidden.」） | 满足（单边例外已落地） |
| concurrent stress checks pass CI | 新增 `.github/workflows/bench.yml`，job `brain-bench`：在 `pull_request`（`branches: [main]`）与 `push`（`branches: [main]`）上，对 `benchmarks/**`、`crates/**`、`Cargo.toml`、`Cargo.lock` 及自身 workflow 文件的变更触发；先 `cargo bench -p brain-bench --no-run` 编译全部 bench target，再 `cargo bench -p brain-bench --bench core -- --test` 执行 smoke，并上传 `target/criterion/` artifact。本机实跑 `cargo bench -p brain-bench --no-run` → `exit 0`（3m26s）；`cargo bench -p brain-bench --bench core -- --test` → `exit 0`（15.0s，6 个 benchmark 逐个报 `Success`，未采集任何测量值） | 部分（已有 CI 编译与 smoke 执行证据；非并发压力测试、非性能校准证据） |

**Gap**: 14-crate + `brain-bench` 成员关系与 `DEP-UP-04` 单边例外已有测试证据；`bench.yml` 的 `brain-bench` job 补上了「bench target 能被编译」与「bench 函数真的被执行」两类 CI 证据（`--no-run` 覆盖全部 target，Criterion `--test` 模式实际执行 `core` 的 6 个 benchmark 后逐个报 `Success`）。这不构成并发压力通过：并发 Forget/Read/Index、多租户扫描、超大 scope、长读者 WAL 增长、T1/T2 时延、崩溃恢复、幂等重试的压力验证仍缺证据，性能校准同样未开始，故本项保持 `PARTIAL`。

本 job 不设 performance budget，也不 gate 任何测量数值：共享 runner 的 CPU、I/O 与资源竞争会抖动，把测量值直接当门禁只会制造 flaky 失败。将来要立 budget 时，先在稳定可比环境积累 N 次 main 分支的 Criterion 结果，核对环境指纹与分布，再定基线与容忍带，最后经独立评审确定阈值后才引入数值门禁。

`brain-bench` 是非 required job，不进入现有 6 条 required 上下文，不需要改动 branch protection。

**Last verified**: `fa3028e3c11b38b3c8d87709e00ef35f1b64fd73` @ 2026-12-04

## 4. 汇总

| 门禁 | 此前 | 现在 | 依据 |
|---|---|---|---|
| `RT-01` | `Pending`（无证据） | `PARTIAL` | 单 UoW 回滚 + busy-retry 有用例；`#2474` 把 FTS 一条写路径并入调用方事务；七 Port 单 UoW 无测试；14 处自开事务未消除（`begin_nested` 已 0） |
| `RT-02` | `Pending`（无证据） | `PARTIAL` | #2630 五项 D Authority / FTS read-path 测试已在 `3723e203a` workspace all-targets 实跑通过；预算校准、四项专项截断及 FTS5 admission 直接断言仍缺 |
| `RT-03` | `Pending`（无证据） | `PARTIAL` | 仅 Forget/Read 两方并发一致；无 Index、无 fail-closed、无 split-brain 断言 |
| `RT-04` | `Pending`（无证据） | `PROVEN` | #2639 的三种 Evidence serde / 构造防伪、合法签发正向控制和 tampering 测试已在 `3723e203a` workspace all-targets 实跑通过，覆盖 V3 要求 |
| `RT-05` | `Pending`（无证据） | `PARTIAL` | 四 domain 不可互换已由编译期 harness 固定；跨 principal/tenant/scope 重放无用例 |
| `RT-06` | `Pending`（无证据） | `NO-TEST-EXISTS` | 计划文件不存在，`PermissionEpoch` 零引用 |
| `RT-07` | `Pending`（无证据） | `PROVEN` | 6 项实跑 ok，覆盖唯一转换、纯函数、gap 保留、unknown 保留 |
| `RT-08` | `Pending`（无证据） | `NO-TEST-EXISTS` | 计划文件不存在，Region Stage 零引用 |
| `RT-09` | `Pending`（无证据） | `NO-TEST-EXISTS` | 计划文件不存在，`thinking`/`RegionDigest` 零引用 |
| `RT-10` | `Pending`（无证据） | `NO-TEST-EXISTS` | 计划文件不存在，`CachePolicy` 零引用 |
| `RT-11` | `Pending`（无证据） | `NO-TEST-EXISTS` | 计划文件不存在，`ConversationTurn` 零引用 |
| `RT-12` | `Pending`（无证据） | `PARTIAL` | T1 非回收 + 时延 + D Authority 依赖有用例；「不等待连接关闭」无显式断言 |
| `RT-13` | `Pending`（无证据） | `NO-TEST-EXISTS` | 计划文件不存在；retry 用例只在 UoW 层 |
| `RT-14` | `Pending`（无证据） | `PARTIAL` | DB/WAL/SHM 回收有用例；Journal/Backup 与 purge state 审计无证据 |
| `RT-15` | `Pending`（无证据） | `PROVEN` | 2 项实跑 ok：传输身份覆盖伪造参数、无效凭据 fail-closed 且不触达 memory port |
| `RT-16` | `Pending`（无证据） | `PARTIAL` | #2639 file-backed SQLite 双 tenant search/read 测试已在 `3723e203a` workspace all-targets 实跑通过；测试使用自定义 `SqliteTenantReadPort`，生产 composition root read adapter 路径仍缺 |
| `RT-17` | `Pending`（无证据） | `PARTIAL` | 协议信封保真 5 项实跑 ok；Search/Read/Compression/Projection 传播无用例 |
| `RT-18` | `Pending`（无证据） | `PARTIAL` | 有 schema drift / inventory parity 测试；Dispatch↔Authz、OutputSchema↔Return、unknown-tool deny 无用例 |
| `RT-19` | `Pending`（无证据） | `PARTIAL` | `default = []`、`rusqlite` 移除、8 表 DDL 移交已完成；`memory-event-store-sqlite` 未移除 |
| `RT-20` | `Pending`（无证据） | `PARTIAL` | 14+1 图测试通过、`DEP-UP-04` 单边例外已落地；CI 已有 `brain-bench` 编译与 `core` smoke 证据，但并发压力测试与性能校准仍缺 |

- `PROVEN`：3 项（RT-04、RT-07、RT-15，均附实跑证据）
- `PARTIAL`：11 项（RT-01、RT-02、RT-03、RT-05、RT-12、RT-14、RT-16、RT-17、RT-18、RT-19、RT-20）
- `NO-TEST-EXISTS`：6 项（RT-06、RT-08、RT-09、RT-10、RT-11、RT-13）
- `PENDING`：0 项
- 结论：**RT-04、RT-07、RT-15 被判为 `PROVEN`，均附实跑证据。** RT-04 的三种 authority Evidence 防伪与验证入口 tampering 测试已在 `3723e203a` 上通过。RT-02 的 #2630 增量测试已在该基线上通过，但预算校准、专项截断及 FTS5 admission 直接断言仍缺，故保持 `PARTIAL`。RT-16 的 file-backed SQLite 双 tenant 测试已在该基线上通过，但尚未经过生产 composition root read adapter，故保持 `PARTIAL`。其余 `PARTIAL` 均逐条列出缺口；无证据子条一律写 `NO-EVIDENCE`。
