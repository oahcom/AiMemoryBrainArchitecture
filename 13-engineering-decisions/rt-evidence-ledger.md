---
document_metadata:
  domain: architecture
  role: reference
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-09"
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
# RT-01–RT-20 证据台账

## 1. 权威映射、判定模型与保鲜规则

本台账提供 V3 冻结契约（`13-engineering-decisions/architecture-freeze-v3-contract.md` §4，涵盖 `OD-01`–`OD-04`、`BR-01`–`BR-05b`、`NT-02`–`NT-10`）中 `RT-01`–`RT-20` 与机读注册表（`scripts/ci/rt_gates.json`、`scripts/ci/rt_contract.json`，由 `scripts/ci/check_rt_gates.py` 与 `scripts/ci/check_rt_contract.py` 在 `.github/workflows/arch-gates.yml` 执行）之间的单一权威映射。

- **锚定基线 SHA**：`5dd3778303cdde9f59add7840b835cb4f4d0170d`（`2026-12-09`，`0 crates/**`；已纳入 `36b6d6d1f` 对 `check_rt_contract.py` 的 stdout/selector 隔离硬化，checker 单测 `29/29` 通过，`rt_gates.json` 静态审计 `path_missing=0`、`registered_pending=0`）。
- **关联跟踪单**：父单 `#2620`、Umbrella `#1865`–`#1873` 与 NT-10 基准单 `#1874`。
- **三档诚实覆盖判定（Fail-Closed）**：
  - `PROVEN`：基线 SHA 上可定位的测试与源码完整覆盖该 RT 全部 V3 冻结不变量，无同义反复、无假绿标记、无跳测、无生产路径绕过。
  - `PARTIAL`：存在有效部分测试或静态门禁，但至少一项 V3 冻结不变量仍有明确缺口或待解冻 Rust 侧债务。
  - `UNVERIFIED`：现有测试仅含同义反复或未触及被测生产转换，无论进程退出码是否为 `0` 均不构成独立契约证明。
- **DOC-TEST-001 BLOCKED 映射（Fail-Closed）**：完全阻塞且无有效证明 → `UNVERIFIED`；部分阻塞但存在可复核的部分证明 → `PARTIAL`；完整证明 → `PROVEN`；可复现失败反例 → `FAIL`。仅无效/同义反复证据而无反例仍为 `UNVERIFIED`。所有非 `PROVEN` 状态必须保持 `coverage_complete: false`。
- **保鲜与反假绿规则**：下方全部 20 条记录统一绑定基线 `5dd3778303cdde9f59add7840b835cb4f4d0170d`；任何改动引用测试、实现、注册表、checker 或 workflow 的 PR 必须在同 PR 内刷新对应条目。退出码 `0`、`SkipTest`、缺失 `case_names` 或超范围 stdout 标记（如 `rt_18_catalog_parity.rs:996`）均不得折算为 `PROVEN`。

## 2. RT-01–RT-20 单一权威证据矩阵

基线 `5dd3778303cdde9f59add7840b835cb4f4d0170d` 汇总：**独立判定 = `1 PROVEN`（`RT-04`）/ `18 PARTIAL` / `1 UNVERIFIED`（`RT-08`）**；**`rt_contract.json` = `PASS=1`（`RT-04`，`coverage_complete=true`）/ `FAIL=0` / `UNVERIFIED=19`（`coverage_complete=false`，退出码 `2`）**；**`rt_gates.json` = 20/20 注册路径全部可解析**（排除非证据文件 `crates/bmcp-server/tests/rt_scenarios.rs`；括号数字为文件级测试函数总数，`rt_gates.json` 通过 `case_names` 做子集筛选的条目均已显式标注）。

| Gate | V3 契约与 Umbrella | 判定 / `rt_contract.json` | 注册实证目标（`rt_gates.json`） | 已验证覆盖与诚实剩余缺口 |
|---|---|---|---|---|
| `RT-01` | `OD-01` / `#1867` | `PARTIAL` / `UNVERIFIED` | `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs` (8)、`crates/memory-event-store-sqlite/tests/rt_01_single_uow.rs` (6) | 单库 `ActiveWriteTx` 与回滚通过；缺失 `AdmissionLedgerPort`（仍用 `with_immediate_tx`），并以 `SqliteVectorIndex::set_watermark` 充当第 7 Port。 |
| `RT-02` | `BR-01` / `#1867` | `PARTIAL` / `UNVERIFIED` | `crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs` (5)、`crates/memory-storage-sqlite/tests/{rt02_single_uow_fence,uow_atomicity,sc12_projection_fail_closed}.rs` (13；`case_names`：11 选用 / 文件共 18) | 证明 D Authority 门控并拒绝局部 `canonical_forget_fences` 自授权；生产 raw FTS 写路径全量闭合待 Rust 解冻。 |
| `RT-03` | `BR-01` / `#1867` | `PARTIAL` / `UNVERIFIED` | `crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs` (4) | SQLite 并发 Forget/Read/Index 零脑裂通过；`bmcp-server` 生产读路径绕过 `VerifiedReadAuthority`（生产 `[dependencies]` 未依赖 `memory-runtime`，仅在 `[dev-dependencies]`；`sqlite_memory_read.rs` 硬编码 `signature_status: Unchecked`）。 |
| `RT-04` | `BR-02` / `#1866` | `PROVEN` / `PASS` | `crates/bmcp-server/tests/rt_04_evidence_construction.rs` (13) | 唯一完整覆盖项（`coverage_complete=true`）：完整证明四类 Evidence 结构体的私有构造、serde 反序列化拒绝、篡改拒绝与不可冒充。 |
| `RT-05` | `BR-02` / `#1866`, `#1869` | `PARTIAL` / `UNVERIFIED` | `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs` (6)、`crates/memory-runtime/tests/rt_05_replay_rejection.rs` (6) | 四域游标/纪元隔离与 7 维重放拒绝通过；`bmcp-server` 生产读路径绕过 `VerifiedReadAuthority`。 |
| `RT-06` | `BR-05` / `#1872`, `#1869` | `PARTIAL` / `UNVERIFIED` | `crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs` (5)、`crates/memory-authorization/tests/epoch_monotonic_authorization.rs` (5)、`crates/memory-runtime/tests/retrieval_suppression.rs` (14；`case_names`：12 选用 / 文件共 24) | 单元/存储层证明 `PermissionEpoch` 单调失效与幂等不可恢复；`bmcp-server` 生产读路径未接入 `VerifiedReadAuthority`。 |
| `RT-07` | `BR-02b` / `#1869` | `PARTIAL` / `UNVERIFIED` | `crates/memory-runtime/tests/rt_07_watermark_conversion.rs` (9) | 单点审计转换与 gap/unknown 保留通过；zero-generation 保持 unknown 与多分区边界断言待补。 |
| `RT-08` | `NT-02` / `#1870` | `UNVERIFIED` / `UNVERIFIED` | `crates/memory-context/tests/rt_08_history_ordering.rs` (1) | 同义反复：`rt_08_history_ordering.rs:52-53,98` 仅克隆 `original = history.clone()` 后断言 `assert_eq!(history, original)`，从未将 `history` 传入任何生产 Stage 转换函数。 |
| `RT-09` | `NT-04` / `#1870`, `#1871` | `PARTIAL` / `UNVERIFIED` | `crates/memory-context/tests/rt_09_thinking_readback_isolation.rs` (8) | 单元测试覆盖 `ThinkingView` 隔离与摘要失效；缺少生产渲染/投影端到端绑定证明。 |
| `RT-10` | `OD-03`, `NT-09` / `#1870`, `#1871` | `PARTIAL` / `UNVERIFIED` | `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs` (7) | 第 7 用例（`L473-568`）已覆盖单条 untrusted（direct/derived）三策略校验；缺少混合污点（`clean` + `untrusted`）同批差分等价与 runtime E2E 装配证明。 |
| `RT-11` | `BR-03` / `#1870`, `#1871` | `PARTIAL` / `UNVERIFIED` | `crates/memory-context/tests/rt_11_conversation_turn_rotation.rs` (5) | 单元测试覆盖整轮 `ConversationTurn` 尾部轮转与 `ToolCall`/`ToolResult` 配对；缺少 runtime prompt 装配与 Provider Wire E2E 证明。 |
| `RT-12` | `OD-02`, `BR-04` / `#1867` | `PARTIAL` / `UNVERIFIED` | `crates/memory-storage-sqlite/tests/rt_12_online_forget.rs` (5)、`crates/memory-storage-sqlite/tests/forget_t1_t2.rs` (11) | 存储层证明 T1 在线 Forget 不等待 `VACUUM` 或全局断连；`bmcp-server`/runtime 端到端在线 Forget 接线待解冻。 |
| `RT-13` | `OD-02` / `#1867` | `PARTIAL` / `UNVERIFIED` | `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs` (6) | 存储层覆盖长读阻塞下 `BUSY` 上报与 T2 退避重试；`nt10.rs` 中生产长读 WAL 与 T2 物理清理延迟基准仍为 `unsupported`。 |
| `RT-14` | `OD-02` / `#1867`, `#1872` | `PARTIAL` / `UNVERIFIED` | `crates/memory-event-store-sqlite/tests/rt_14_purge_state_audit.rs` (1)、`crates/memory-storage-sqlite/tests/{rt_14_physical_purge_evidence,rt_14_anchor_auth_and_purge}.rs` (18) | 单进程 WAL/SHM/Journal/Backup/Snapshot 擦除矩阵与防回滚 anchor 通过；缺少跨进程崩溃擦除审计（验证物理擦除中途 OS 进程崩溃重启后零残留与幂等恢复）。 |
| `RT-15` | `OD-04`, `BR-05` / `#1872`, `#1873` | `PARTIAL` / `UNVERIFIED` | `crates/bmcp-server/tests/rt_15_transport_identity.rs` (5) | 证明 `TransportContext` 身份来源并拒绝/忽略 `params.principal_id`；`bmcp-server` 生产读路径绕过 `VerifiedReadAuthority` 并硬编码 `Unchecked`。 |
| `RT-16` | `OD-04`, `BR-05` / `#1872`, `#1873` | `PARTIAL` / `UNVERIFIED` | `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs` (8) | 跨租户 fail-closed 拒绝测试通过；`bmcp-server` 生产读路径直连 Storage 绕过 `VerifiedReadAuthority`。 |
| `RT-17` | `BR-05b` / `#1869`, `#1866` | `PARTIAL` / `UNVERIFIED` | `crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs` (17) | 不可逆污点传播测试通过；生产读路径绕过 `VerifiedReadAuthority`，且完整压缩链路 E2E 接线待解冻。 |
| `RT-18` | `OD-04`, `NT-07`, `NT-08` / `#1873` | `PARTIAL` / `UNVERIFIED` | `crates/bmcp-server/tests/rt_18_catalog_parity.rs` (9) | Phase 1 目录/Schema/Dispatch/Authz/TCP 一致性通过；`rt_18_catalog_parity.rs:996` 输出超范围 `RT18_EIGHT_PARITY_DIMENSIONS_PASS`，缺失 `OutputTaintPolicy` 与 `EffectParity` 运行时证明。 |
| `RT-19` | `#2180` / `#1868`, `#1865` | `PARTIAL` / `UNVERIFIED` | `scripts/ci/test_rt_19_crate_layering.py` (11) | 强制 `memory-compiler` 移除 `rusqlite`/`default = ["sqlite"]` 且不可解析 base fail-closed；解冻后全工作区编译与依赖复核待闭合。 |
| `RT-20` | `#2180`, `NT-10` / `#1865`, `#1874` | `PARTIAL` / `UNVERIFIED` | `scripts/ci/test_rt_20_crate_graph.py` (10)、`benchmarks/brain-bench/benches/nt10.rs` | 14-crate（+ `brain-bench`）DAG 与 `concurrency.rs --quick` 通过；`nt10.rs` 仍有 3 项 `ScenarioOutcome::unsupported`（长读 WAL、T2 清理延迟、崩溃恢复）且缺强制全量 CI 门禁。 |

## 3. Umbrella Issues（`#1865`–`#1873`）反向追踪

| Umbrella | 模块域 | V3 不变量 | 关联 RT | 状态 |
|---|---|---|---|---|
| `#1865` | System Architecture (`01-system-architecture`) | `#2180` 14-crate DAG、单向分层 | `RT-19`, `RT-20`（联动 `#1874`） | `PARTIAL` |
| `#1866` | Domain Model (`02-domain-model`) | `BR-02`、`#2185` 游标/纪元隔离、`BR-05b` | `RT-04`, `RT-05`, `RT-17` | `PARTIAL`（`1 PROVEN / 2 PARTIAL`） |
| `#1867` | Memory Brain & Storage (`03/10`) | `OD-01`、`BR-01`、`OD-02`、`BR-04` | `RT-01`, `RT-02`, `RT-03`, `RT-12`, `RT-13`, `RT-14` | `PARTIAL` |
| `#1868` | Memory Compiler (`04-memory-compiler`) | `#2180` 移除 `rusqlite` 与依赖棘轮 | `RT-19` | `PARTIAL` |
| `#1869` | Memory Runtime (`05-memory-runtime`) | `BR-02b`、`BR-05b`、检索抑制 | `RT-05`, `RT-06`, `RT-07`, `RT-17` | `PARTIAL` |
| `#1870` | Memory Context (`06-memory-context`) | `NT-02`、`NT-04`、`OD-03`/`NT-09`、`BR-03` | `RT-08`, `RT-09`, `RT-10`, `RT-11` | `UNVERIFIED` / `PARTIAL`（`1 UNVERIFIED / 3 PARTIAL`） |
| `#1871` | Agent Integration (`07-agent-integration`) | `BR-03` Provider Wire 与 prompt 装配 | `RT-09`, `RT-10`, `RT-11` | `PARTIAL` |
| `#1872` | Security Governance (`09-security-governance`) | `BR-05` 零信任身份、`PermissionEpoch`、物理擦除 | `RT-06`, `RT-14`, `RT-15`, `RT-16` | `PARTIAL` |
| `#1873` | BMCP Protocol (`08-bmcp-protocol`) | `OD-04`、`NT-07`、`NT-08` | `RT-15`, `RT-16`, `RT-18` | `PARTIAL` |

## 4. 升级与关闭条件

1. **双注册表分工**：`check_rt_gates.py --run` 验证全部注册路径与 `case_names` 存在且执行（零静默跳测）；`check_rt_contract.py` 在真实证明补齐前将 19 项未完成门禁维持在 `coverage_complete: false`（`UNVERIFIED`，退出码 `2`）。
2. **Rust 侧解冻闭合**：任一非 `PROVEN` 门禁升格前，必须在 `crates/**` 闭合对应 Rust 债务（重写 `RT-08` 接入真实 Stage 转换、接入 `RT-01` `AdmissionLedgerPort`、补齐 `RT-10` 混合污点差分等价、`RT-14` 跨进程崩溃擦除审计、`RT-18` `OutputTaintPolicy`/`EffectParity`、`RT-20` NT-10 基准及 `bmcp-server` `VerifiedReadAuthority` 读取）并在同 PR 重验通过，方可置为 `coverage_complete: true` 与 `PROVEN`。
3. **双语对称**：`13-engineering-decisions/rt-evidence-ledger.md` 与 `13-engineering-decisions/rt-evidence-ledger.en.md` 必须在基线 SHA、判定计数、RT-01–RT-20 行项与 Umbrella 映射上保持严格镜像一致。
## 5. Layer-12 收敛：裁决口径映射与 `I-01`–`I-24` 覆盖对齐（`#3112`）

- **文档收敛基线**：`3f63f546a4313f268290abcd1398d328d57a6cdd`（Rust/RT 实测基线仍严格锚定 `5dd3778303cdde9f59add7840b835cb4f4d0170d`，不虚增任何运行态通过声明）。
- **受控收敛总索引**：`13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.md` 定义四源验收索引、`DOC-TEST-001` 五态（`TO_VALIDATE` / `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS`）与本台账 `UNVERIFIED` / `PARTIAL` / `PROVEN` 的唯一映射，以及 `I-01`–`I-24` 双向追踪矩阵。
- **01–10 层核心收口优先级**：`RT-08`（重写同义反复伪测试）、`RT-03`/`RT-05`/`RT-06`/`RT-15`/`RT-16`/`RT-17`（`bmcp-server` 生产读接入 `VerifiedReadAuthority`）、`RT-14`（Forget 防回流跨进程崩溃擦除审计）与 `RT-07`（跨分区零代际/共同切面断言）。
