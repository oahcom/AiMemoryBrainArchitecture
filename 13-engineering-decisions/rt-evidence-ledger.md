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
# RT-01–RT-20 证据台账（#3011 假绿清零校准版）

## 1. 边界、判定模型与保鲜规则

本台账记录 RT-01–RT-20 对照 V3 冻结契约（`13-engineering-decisions/architecture-freeze-v3-contract.md`）的实证覆盖判定、双注册器实测状态及 Rust 侧待解冻债务。本文件严格遵守诚实度铁律（Fail-Closed Integrity）：执行报告 `PASSED`、编译通过或 CI 绿灯均不等同于 V3 完整覆盖（`PROVEN`）。

- **关联单据**：父单 #2620、P0 治理校准子单 #3011、Umbrella Issues #1865–#1874。
- **Rust 源码审计基线 SHA**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`（`crates/**` 零改动；该历史基线原注册器为 20 `TRUE`，下文实测汇总为 PR #3015 校准后的实时状态）。
- **两档独立判定**：
  - `PROVEN`：在精确基线 SHA 上有可定位的真实测试与执行记录，完整覆盖该 RT 全部 V3 冻结要求，无同义反复、无跳测、无生产路径绕过。
  - `PARTIAL`：存在部分测试或静态证据，但至少一项 V3 要求存在明确缺口、局部/纯伪覆盖或 Rust 侧未闭合债务（旧 `NO-TEST-EXISTS` / `PENDING` 均归入 `PARTIAL` 并逐条登记缺口）。
- **保鲜与防腐烂规则**：
  1. 每条 `Last verified` 必须绑定完整 40 位 commit SHA；任何触及引用测试、实现、注册器、检查脚本或 workflow 的 PR 必须在同 PR 内刷新对应条目。
  2. 退出码 `0` 但执行 `0` 个测试、`SkipTest` 跳过、遗漏 `planned_test_path` 或不存在 `case_names` 均不得折算为通过。
  3. `rt_contract.json`（覆盖完整性三态契约）、`rt_gates.json`（实时门禁注册器）与本台账独立判定必须分开记录，严禁抹平差异。

## 2. Issue #3011 实证暴露的 6 项 P0 假绿根因与本轮治理状态

全量 20 条 RT 源码与独立冷启动对抗复核实证结论：**真覆盖 1 项（`RT-04`）、半覆盖 18 项（`RT-09`/`RT-10` 含局部伪覆盖）、纯伪覆盖 1 项（`RT-08`）**。

| 编号 | 暴露问题与源码证据 | 本轮纯架构阶段处理（0 `crates/**`） | 遗留 Rust 侧债务（待解冻） |
|---|---|---|---|
| P0-1 | `RT-08` 纯同义反复伪覆盖却标 `coverage_complete: true` / `PROVEN`（`crates/memory-context/tests/rt_08_history_ordering.rs:51-94` 直接 `assert_eq!(history, original)`） | `rt_contract.json` 降级为 `coverage_complete: false`；双语台账回退为 `PARTIAL`（标明纯伪覆盖） | 重写 `rt_08_history_ordering.rs` 接入真实生产 Stage 转换函数（#1870） |
| P0-2 | `RT-01` 缺失 `AdmissionLedgerPort`（仍为 `with_immediate_tx`），以 `SqliteVectorIndex::set_watermark` 冒充第 7 个 Port 却标 `coverage_complete: true` | `rt_contract.json` 降级为 `coverage_complete: false`；`rt_gates.json` 统一纳入两个 `rt_01_single_uow.rs` | 将 `AdmissionLedgerPort` 接入单一 `ActiveWriteTx` 并补齐 7-Port 回滚证明（#1867） |
| P0-3 | `check_rt_gates.py` 存在两处机制性静默跳测：`candidate_paths` 在存在 `planned_test_paths` 时丢弃 `planned_test_path`（导致 `RT-02`/`RT-06` 漏跑）；`discover_gate_tests` 未校验所有 `case_names` 必须存在（导致 `RT-07` 5/6 缺失仍 `PASSED`） | **已根因修复**：合并扫描 `planned_test_path` + `planned_test_paths`；任何声明的 `case_names` 或候选路径缺失直接 fail-closed 判 `NOT_RUNNABLE`；校准 `RT-02`/`RT-05`/`RT-06`/`RT-07` 注册项并补齐单测 | 补齐 `RT-07` zero-generation 等 Rust 侧边界断言（#1869） |
| P0-4 | `RT-20` 仅跑 `concurrency.rs --quick`，掩盖 `nt10.rs` 中长读 WAL、T2 物理清理延迟、崩溃恢复 3 项 `ScenarioOutcome::unsupported` 却标 `coverage_complete: true` | `rt_contract.json` 降级为 `coverage_complete: false` 并逐项登记 3 项 `unsupported` 缺口 | 实现 NT-10 三项生产 API 并接入强制全量执行的 CI job（#1874） |
| P0-5 | `bmcp-server` 生产读取绕过 `memory-runtime::VerifiedReadAuthority`（`crates/bmcp-server/Cargo.toml:7-12` 未依赖 `memory-runtime`，`sqlite_memory_read.rs:20-26,124-133` 直连 Storage 且硬编码 `signature_status: Unchecked`） | 在 `rt_contract.json` 与本台账中将受影响的 `RT-03`/`RT-05`/`RT-06`/`RT-15`/`RT-16`/`RT-17` 全部如实降级登记 | 解除架构冻结后将 `bmcp-server` 生产读路径切换至 `VerifiedReadAuthority`（#1872/#1866） |
| P0-6 | `.github/workflows/arch-gates.yml:59-74` 重复运行 `test_check_rt_contract.py` 两遍却从未执行 `check_rt_contract.py`；双注册器在 `RT-01`/`RT-05`/`RT-12`/`RT-14` 目标分裂；`test_rt_19_crate_layering.py:108-116` 不可解析 base 时 `SkipTest` 退出 0 | **已根因修复**：去重并接入 `check_rt_contract.py` 对账（`exit 1`/`3` 阻断 CI，`exit 0`/`2` 如实放行）；统一 `RT-01`/`RT-05`/`RT-12`/`RT-14` 目标（含防回滚 anchor 测试）；`test_rt_19_crate_layering.py` 改为 fail-closed `AssertionError`/`self.fail` | 待 Rust 侧债务全部闭合后将 `check_rt_contract.py` 收紧为仅 `exit 0` 放行 |

## 3. RT-01–RT-20 独立覆盖汇总（基于源码基线 `c9d28bb1faf96c562217fe6f2aa258799a106e40` 的 PR #3015 校准态）

- **独立覆盖裁决**：**`PROVEN=1`（仅 `RT-04`），`PARTIAL=19`（含 18 项半覆盖 + 1 项纯伪覆盖 `RT-08`）**。
- **`check_rt_contract.py` 对账状态**：**`PASS=1`（`RT-04`），`FAIL=0`，`UNVERIFIED=19`**（退出码 `2`：所有 20 条注册命令均实际执行且返回 0 与预期标记，19 条因 `coverage_complete: false` 如实保持 `UNVERIFIED`）。
- **`check_rt_gates.py --run` 门禁状态**：**`PASSED=20 / FAILED=0 / NOT_RUNNABLE=0 / PATH_MISSING=0`**（所有合并后的 `planned_test_path` + `planned_test_paths` 与 `case_names` 均严格存在并实际执行通过）。

| Gate | 独立 Verdict | 缺口数 | Umbrella | `rt_contract.json` | `rt_gates.json` | 真实缺口 / Rust 侧待解冻债务 |
|---|---|---:|---|---|---|---|
| RT-01 | `PARTIAL` | 2 | #1867 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 缺失 AdmissionLedgerPort（仍为 with_immediate_tx），以 SqliteVectorIndex::set_watermark 冒充第 7 个 Port（P0-2） |
| RT-02 | `PARTIAL` | 2 | #1867 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 原 candidate_paths 静默丢弃 rt_02_fts_authority.rs（已修 P0-3）；生产可触达 raw FTS 写入口全路径 D Authority 闭合待解冻 |
| RT-03 | `PARTIAL` | 1 | #1867 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | SQLite 存储层并发测试通过，但 bmcp-server 生产读取路径绕过 VerifiedReadAuthority（P0-5） |
| RT-04 | `PROVEN` | 0 | #1866 | `PASS` | `PASSED` | 无缺口（本基线唯一真覆盖项）：13 个测试完整证明私有构造、serde 拒绝、篡改拒绝与不可冒充 |
| RT-05 | `PARTIAL` | 1 | #1866 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 类型隔离与 runtime 重放拒绝通过（12 cases），但 bmcp-server 生产读取绕过 VerifiedReadAuthority（P0-5） |
| RT-06 | `PARTIAL` | 1 | #1872 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 原 candidate_paths 丢弃专用 4/5 cases（已修 P0-3）；bmcp-server 生产读取未接入 VerifiedReadAuthority（P0-5） |
| RT-07 | `PARTIAL` | 1 | #1869 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 原 rt_gates.json 声明 5/6 不存在 case 却判 PASSED（已修 P0-3）；zero-generation 保持 unknown 等 Rust 侧边界待补 |
| RT-08 | `PARTIAL` | 1 | #1870 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 【纯伪覆盖 P0-1】history 未传入任何被测 Stage 转换函数即 assert_eq!(history, original)；需解冻后重写为真实生产路径测试 |
| RT-09 | `PARTIAL` | 1 | #1870 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 含局部伪覆盖：单元测试覆盖隔离与摘要失效，缺少生产渲染/投影端到端绑定证明 |
| RT-10 | `PARTIAL` | 1 | #1870 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 含局部伪覆盖：三种 CachePolicy 测试始终使用 clean taint，未验证 Untrusted Taint 下的差分语义等价 |
| RT-11 | `PARTIAL` | 1 | #1870 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | memory-context 单元测试覆盖尾部轮转与 ToolCall/ToolResult 配对，缺少 runtime prompt 装配端到端证明 |
| RT-12 | `PARTIAL` | 1 | #1867 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 双注册器目标已统一（16 cases）；端到端 bmcp-server/runtime 在线 Forget 集成闭环待解冻补齐 |
| RT-13 | `PARTIAL` | 1 | #1867 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 存储层 6 cases 通过，但 NT-10 生产长读 WAL 与 T2 物理清理延迟基准仍为 unsupported（P0-4） |
| RT-14 | `PARTIAL` | 1 | #1867 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 双注册器目标已统一（19 cases，含防回滚 anchor 测试，已修 P0-6）；跨进程崩溃恢复完整审计待解冻 |
| RT-15 | `PARTIAL` | 1 | #1872 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 传输层身份测试通过，但 bmcp-server 生产读取路径绕过 VerifiedReadAuthority 且硬编码 signature_status: Unchecked（P0-5） |
| RT-16 | `PARTIAL` | 1 | #1872 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 跨租户拒绝测试通过，但 bmcp-server 生产读取路径直连 Storage 绕过 VerifiedReadAuthority（P0-5） |
| RT-17 | `PARTIAL` | 1 | #1869 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | 17 cases 覆盖污点传播，但生产读取绕过 VerifiedReadAuthority 且压缩链路端到端接线待解冻 |
| RT-18 | `PARTIAL` | 2 | #1873 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | Phase 1 维度测试通过，完整八维 parity 中的 OutputTaintPolicy 与 EffectParity 运行时证明待解冻补齐 |
| RT-19 | `PARTIAL` | 1 | #1868 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | test_rt_19 不可解析 base 已改 fail-closed（已修 P0-6）；纯架构冻结期全工作区解冻后复核待闭合 |
| RT-20 | `PARTIAL` | 4 | #1874 | `UNVERIFIED` (`coverage_complete=false`) | `PASSED` | test_rt_20 仅跑 concurrency.rs --quick，掩盖 nt10.rs 中长读 WAL、T2 物理清理延迟、崩溃恢复 3 项 ScenarioOutcome::unsupported（P0-4） |

## 4. 逐条证据与待解冻债务索引（Last verified: `c9d28bb1faf96c562217fe6f2aa258799a106e40`）

### RT-01 — `PARTIAL`（Umbrella #1867，缺口数 2）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/memory-storage-sqlite/tests/rt_01_single_uow.rs + crates/memory-event-store-sqlite/tests/rt_01_single_uow.rs`
- **核验结论与债务**：缺失 AdmissionLedgerPort（仍为 with_immediate_tx），以 SqliteVectorIndex::set_watermark 冒充第 7 个 Port（P0-2）

### RT-02 — `PARTIAL`（Umbrella #1867，缺口数 2）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs + crates/memory-storage-sqlite/tests/{rt02_single_uow_fence,uow_atomicity,sc12_projection_fail_closed}.rs`
- **核验结论与债务**：原 candidate_paths 静默丢弃 rt_02_fts_authority.rs（已修 P0-3）；生产可触达 raw FTS 写入口全路径 D Authority 闭合待解冻

### RT-03 — `PARTIAL`（Umbrella #1867，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs`
- **核验结论与债务**：SQLite 存储层并发测试通过，但 bmcp-server 生产读取路径绕过 VerifiedReadAuthority（P0-5）

### RT-04 — `PROVEN`（Umbrella #1866，缺口数 0）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/bmcp-server/tests/rt_04_evidence_construction.rs`
- **核验结论与债务**：无缺口（本基线唯一真覆盖项）：13 个测试完整证明私有构造、serde 拒绝、篡改拒绝与不可冒充

### RT-05 — `PARTIAL`（Umbrella #1866，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs + crates/memory-runtime/tests/rt_05_replay_rejection.rs`
- **核验结论与债务**：类型隔离与 runtime 重放拒绝通过（12 cases），但 bmcp-server 生产读取绕过 VerifiedReadAuthority（P0-5）

### RT-06 — `PARTIAL`（Umbrella #1872，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs + crates/memory-authorization/tests/epoch_monotonic_authorization.rs + crates/memory-runtime/tests/retrieval_suppression.rs`
- **核验结论与债务**：原 candidate_paths 丢弃专用 4/5 cases（已修 P0-3）；bmcp-server 生产读取未接入 VerifiedReadAuthority（P0-5）

### RT-07 — `PARTIAL`（Umbrella #1869，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/memory-runtime/tests/rt_07_watermark_conversion.rs`
- **核验结论与债务**：原 rt_gates.json 声明 5/6 不存在 case 却判 PASSED（已修 P0-3）；zero-generation 保持 unknown 等 Rust 侧边界待补

### RT-08 — `PARTIAL`（Umbrella #1870，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/memory-context/tests/rt_08_history_ordering.rs`
- **核验结论与债务**：【纯伪覆盖 P0-1】history 未传入任何被测 Stage 转换函数即 assert_eq!(history, original)；需解冻后重写为真实生产路径测试

### RT-09 — `PARTIAL`（Umbrella #1870，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/memory-context/tests/rt_09_thinking_readback_isolation.rs`
- **核验结论与债务**：含局部伪覆盖：单元测试覆盖隔离与摘要失效，缺少生产渲染/投影端到端绑定证明

### RT-10 — `PARTIAL`（Umbrella #1870，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/memory-context/tests/rt_10_cache_policy_equivalence.rs`
- **核验结论与债务**：含局部伪覆盖：三种 CachePolicy 测试始终使用 clean taint，未验证 Untrusted Taint 下的差分语义等价

### RT-11 — `PARTIAL`（Umbrella #1870，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/memory-context/tests/rt_11_conversation_turn_rotation.rs`
- **核验结论与债务**：memory-context 单元测试覆盖尾部轮转与 ToolCall/ToolResult 配对，缺少 runtime prompt 装配端到端证明

### RT-12 — `PARTIAL`（Umbrella #1867，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/memory-storage-sqlite/tests/rt_12_online_forget.rs + crates/memory-storage-sqlite/tests/forget_t1_t2.rs`
- **核验结论与债务**：双注册器目标已统一（16 cases）；端到端 bmcp-server/runtime 在线 Forget 集成闭环待解冻补齐

### RT-13 — `PARTIAL`（Umbrella #1867，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs`
- **核验结论与债务**：存储层 6 cases 通过，但 NT-10 生产长读 WAL 与 T2 物理清理延迟基准仍为 unsupported（P0-4）

### RT-14 — `PARTIAL`（Umbrella #1867，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/memory-event-store-sqlite/tests/rt_14_purge_state_audit.rs + crates/memory-storage-sqlite/tests/{rt_14_physical_purge_evidence,rt_14_anchor_auth_and_purge}.rs`
- **核验结论与债务**：双注册器目标已统一（19 cases，含防回滚 anchor 测试，已修 P0-6）；跨进程崩溃恢复完整审计待解冻

### RT-15 — `PARTIAL`（Umbrella #1872，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/bmcp-server/tests/rt_15_transport_identity.rs`
- **核验结论与债务**：传输层身份测试通过，但 bmcp-server 生产读取路径绕过 VerifiedReadAuthority 且硬编码 signature_status: Unchecked（P0-5）

### RT-16 — `PARTIAL`（Umbrella #1872，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs`
- **核验结论与债务**：跨租户拒绝测试通过，但 bmcp-server 生产读取路径直连 Storage 绕过 VerifiedReadAuthority（P0-5）

### RT-17 — `PARTIAL`（Umbrella #1869，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs`
- **核验结论与债务**：17 cases 覆盖污点传播，但生产读取绕过 VerifiedReadAuthority 且压缩链路端到端接线待解冻

### RT-18 — `PARTIAL`（Umbrella #1873，缺口数 2）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`crates/bmcp-server/tests/rt_18_catalog_parity.rs`
- **核验结论与债务**：Phase 1 维度测试通过，完整八维 parity 中的 OutputTaintPolicy 与 EffectParity 运行时证明待解冻补齐

### RT-19 — `PARTIAL`（Umbrella #1868，缺口数 1）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`scripts/ci/test_rt_19_crate_layering.py`
- **核验结论与债务**：test_rt_19 不可解析 base 已改 fail-closed（已修 P0-6）；纯架构冻结期全工作区解冻后复核待闭合

### RT-20 — `PARTIAL`（Umbrella #1874，缺口数 4）
- **Last verified**：`c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **统一测试目标**：`scripts/ci/test_rt_20_crate_graph.py + benchmarks/brain-bench/benches/nt10.rs`
- **核验结论与债务**：test_rt_20 仅跑 concurrency.rs --quick，掩盖 nt10.rs 中长读 WAL、T2 物理清理延迟、崩溃恢复 3 项 ScenarioOutcome::unsupported（P0-4）

## 5. 双注册器对账与双语同步结论

1. **双注册器分工清晰且消除分裂**：`scripts/ci/check_rt_gates.py --run` 负责验证所有已注册候选路径与 `case_names` 严格存在且实际执行通过（20/20 `PASSED`，零静默跳测）；`scripts/ci/check_rt_contract.py` 已接入 `.github/workflows/arch-gates.yml`，负责验证契约 schema 与 20 条命令零 `FAIL`，并以 `coverage_complete: false` 如实暴露 19 项待解冻 Rust 侧债务（`pass=1 fail=0 unverified=19`，退出码 `2`）。
2. **双语完全对称**：`13-engineering-decisions/rt-evidence-ledger.md` 与 `13-engineering-decisions/rt-evidence-ledger.en.md` 共享同一 40 位审计基线 `c9d28bb1faf96c562217fe6f2aa258799a106e40`、同一独立判定计数（**`1 PROVEN / 19 PARTIAL`**）、同一 6 项 P0 根因登记及同一 Umbrella Issue 归属。
3. **关闭条件**：待纯架构冻结解除后，逐项在 `crates/**` 闭合各 RT 的 Rust 侧债务（P0-1/P0-2/P0-4/P0-5 等）并在同 PR 内复测通过后，方可将该 RT 的 `coverage_complete` 升级为 `true` 并将台账判定升级为 `PROVEN`。
