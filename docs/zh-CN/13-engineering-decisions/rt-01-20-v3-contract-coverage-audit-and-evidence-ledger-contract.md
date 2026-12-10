---
document_metadata:
  domain: architecture
  role: reference
  steward: NOT_ASSIGNED
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "中文镜像已同步至规范性英文原文 Blob 90fe03234acdf30fe1ce388a2be63edd3006d974（Issue #2620）。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "RT-01..RT-20 V3 契约覆盖率审查与证据台账治理契约中文镜像（Issue #2620）。"
    canonical_scope_id: "testing-acceptance/rt-01-20-v3-contract-coverage-audit-zh"
    canonical_scope_keywords:
      - rt-gates
      - v3-contract
      - evidence-ledger
      - coverage-audit
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "13-engineering-decisions/rt-01-20-v3-contract-coverage-audit-and-evidence-ledger-contract.md"
    en: "docs/en/13-engineering-decisions/rt-01-20-v3-contract-coverage-audit-and-evidence-ledger-contract.md"
---
> 双语镜像说明：
> - 源规范：[项目规范性原文](../../../13-engineering-decisions/rt-01-20-v3-contract-coverage-audit-and-evidence-ledger-contract.md)
> - 源版本：90fe03234acdf30fe1ce388a2be63edd3006d974
> - 对应英文版：[English mirror](../../en/13-engineering-decisions/rt-01-20-v3-contract-coverage-audit-and-evidence-ledger-contract.md)

# RT-01 至 RT-20 V3 契约覆盖率审查与证据台账契约

## 1. 范围与权威基线

本规范确立针对 `RT-01` 至 `RT-20` 运行时门禁对照 `13-engineering-decisions/architecture-freeze-v3-contract.md`（`§2 OD-01`–`OD-04`、`§3 #2180`–`#2186`、`BR-01`–`BR-07` 与 `NT-01`–`NT-10`）开展覆盖率审计及维护 `13-engineering-decisions/rt-evidence-ledger.md` 的独立治理契约，服务于 Issue `#2620`（Parent Umbrella `#1865`）。本文严格保持 24 条冻结架构不变量（`I-01`–`I-24`）。

- 每条门禁审计记录必须 (MUST) 将 `scripts/ci/rt_gates.json` 与 `scripts/ci/rt_contract.json` 中的门禁精确映射到对应的 V3 契约条款（`OD-01`–`OD-04`、`BR-01`–`BR-07`、`NT-01`–`NT-10`）及 Umbrella Issue（`#1865`–`#1874`）。
- 审计记录严禁 (MUST NOT) 将 `crates/bmcp-server/tests/rt_scenarios.rs` 引作 `RT-01` 至 `RT-17` 的 V3 红队验收证据，因为 `scripts/ci/rt_gates.json` 已明确将该文件作为独立命名空间排除。

## 2. Fail-Closed 覆盖率判定模型与反假绿规则

门禁验证必须 (MUST) 执行三档 Fail-Closed 分类（`PROVEN`、`PARTIAL`、`UNVERIFIED`）：

- `PROVEN`：锚定基线 SHA 上可定位的测试与生产代码完整覆盖该门禁的全部 V3 冻结不变量，零同义反复、零跳测且零生产路径绕过（`coverage_complete: true`）。
- `PARTIAL`：存在有效部分测试或静态检查，但至少一项 V3 不变量或 Rust 侧接线要求仍存在已记录的缺口（`coverage_complete: false`）。
- `UNVERIFIED`：现有测试属于同义反复或未触发被测生产状态转换（`coverage_complete: false`）。

测试进程退出码为 `0`、`SkipTest`、缺失 `case_names` 覆盖或超范围 stdout 标记（例如 `rt_18_catalog_parity.rs:996` 处的 `RT18_EIGHT_PARITY_DIMENSIONS_PASS`）严禁 (MUST NOT) 被折算或晋升为 `PROVEN`。任何仍存在未闭合生产路径绕过或未实现 Port 的门禁必须 (MUST) 维持 `PARTIAL` 或 `UNVERIFIED`，直至对应代码与测试证明在同一 PR 内闭合。

## 3. 全量 RT-01 至 RT-20 V3 契约覆盖率矩阵

在基线提交 `5dd3778303cdde9f59add7840b835cb4f4d0170d` 上，全部 20 条门禁的诚实审计汇总为 `1 PROVEN`（`RT-04`）/ `18 PARTIAL` / `1 UNVERIFIED`（`RT-08`），与 `scripts/ci/rt_contract.json`（`PASS=1`、`FAIL=0`、`UNVERIFIED=19`，退出码 `2`）及 `scripts/ci/rt_gates.json`（`20/20` 路径可解析）一致。

| 门禁 | V3 条款 / Umbrella | 判定 | 注册目标 | 已验证覆盖与剩余缺口 |
|---|---|---|---|---|
| `RT-01` | `OD-01` / `#1867` | `PARTIAL` | `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs` (8), `crates/memory-event-store-sqlite/tests/rt_01_single_uow.rs` (6) | 单库 `ActiveWriteTx` 与回滚通过；缺失 `AdmissionLedgerPort`（仍用 `with_immediate_tx`），并以 `SqliteVectorIndex::set_watermark` 充当第 7 Port。 |
| `RT-02` | `BR-01` / `#1867` | `PARTIAL` | `crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs` (5), `crates/memory-storage-sqlite/tests/{rt02_single_uow_fence,uow_atomicity,sc12_projection_fail_closed}.rs` (11/18) | 证明 D Authority 门控并拒绝局部 `canonical_forget_fences` 自授权；生产 raw FTS 写路径全量闭合待 Rust 解冻。 |
| `RT-03` | `BR-01` / `#1867` | `PARTIAL` | `crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs` (4) | SQLite 并发 Forget/Read/Index 零脑裂通过；`bmcp-server` 生产读路径绕过 `VerifiedReadAuthority` 并硬编码 `signature_status: Unchecked`。 |
| `RT-04` | `BR-02` / `#1866` | `PROVEN` | `crates/bmcp-server/tests/rt_04_evidence_construction.rs` (13) | 唯一 `coverage_complete: true` 项：完整证明四类 Evidence 结构体的私有构造、serde 反序列化拒绝、篡改拒绝与不可冒充。 |
| `RT-05` | `BR-02` / `#1866`, `#1869` | `PARTIAL` | `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs` (6), `crates/memory-runtime/tests/rt_05_replay_rejection.rs` (6) | 四域游标/纪元隔离与 7 维重放拒绝通过；`bmcp-server` 生产读路径仍绕过 `VerifiedReadAuthority`。 |
| `RT-06` | `BR-05` / `#1872`, `#1869` | `PARTIAL` | `crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs` (5), `crates/memory-authorization/tests/epoch_monotonic_authorization.rs` (5), `crates/memory-runtime/tests/retrieval_suppression.rs` (12/24) | 证明 `PermissionEpoch` 单调失效与幂等不可恢复；`bmcp-server` 生产读路径未接入 `VerifiedReadAuthority`。 |
| `RT-07` | `BR-02b` / `#1869` | `PARTIAL` | `crates/memory-runtime/tests/rt_07_watermark_conversion.rs` (9) | 单点审计转换与 gap/unknown 保留通过；zero-generation unknown 保留与多分区边界断言待补。 |
| `RT-08` | `NT-02` / `#1870` | `UNVERIFIED` | `crates/memory-context/tests/rt_08_history_ordering.rs` (1) | 同义反复：仅克隆 `original = history.clone()` 并断言 `assert_eq!(history, original)`，从未调用任何生产 Stage 转换函数。 |
| `RT-09` | `NT-04` / `#1870`, `#1871` | `PARTIAL` | `crates/memory-context/tests/rt_09_thinking_readback_isolation.rs` (8) | 单元测试覆盖 `ThinkingView` 隔离与摘要失效；缺少生产渲染/投影端到端绑定证明。 |
| `RT-10` | `OD-03`, `NT-09` / `#1870`, `#1871` | `PARTIAL` | `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs` (7) | 覆盖单条 untrusted 的三策略校验；缺少混合污点（`clean` + `untrusted`）同批差分等价与 runtime E2E 装配证明。 |
| `RT-11` | `BR-03` / `#1870`, `#1871` | `PARTIAL` | `crates/memory-context/tests/rt_11_conversation_turn_rotation.rs` (5) | 单元测试覆盖整轮 `ConversationTurn` 尾部轮转与 `ToolCall`/`ToolResult` 配对；缺少 runtime prompt 装配与 Provider Wire E2E 证明。 |
| `RT-12` | `OD-02`, `BR-04` / `#1867` | `PARTIAL` | `crates/memory-storage-sqlite/tests/rt_12_online_forget.rs` (5), `crates/memory-storage-sqlite/tests/forget_t1_t2.rs` (11) | 存储层证明 T1 在线 Forget 不等待 `VACUUM` 或全局断连；`bmcp-server`/runtime E2E 接线待 Rust 解冻。 |
| `RT-13` | `OD-02` / `#1867` | `PARTIAL` | `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs` (6) | 覆盖长读阻塞下 `BUSY` 上报与 T2 退避重试；`nt10.rs` 中生产长读 WAL 与 T2 物理清理延迟基准仍为 `unsupported`。 |
| `RT-14` | `OD-02` / `#1867`, `#1872` | `PARTIAL` | `crates/memory-event-store-sqlite/tests/rt_14_purge_state_audit.rs` (1), `crates/memory-storage-sqlite/tests/{rt_14_physical_purge_evidence,rt_14_anchor_auth_and_purge}.rs` (18) | 单进程 WAL/SHM/Journal/Backup/Snapshot 擦除矩阵与防回滚 anchor 通过；缺少跨进程崩溃擦除审计以验证中途崩溃恢复。 |
| `RT-15` | `OD-04`, `BR-05` / `#1872`, `#1873` | `PARTIAL` | `crates/bmcp-server/tests/rt_15_transport_identity.rs` (5) | 证明 `TransportContext` 身份来源并拒绝 `params.principal_id`；`bmcp-server` 生产读路径绕过 `VerifiedReadAuthority`（`Unchecked`）。 |
| `RT-16` | `OD-04`, `BR-05` / `#1872`, `#1873` | `PARTIAL` | `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs` (8) | 跨租户 fail-closed 拒绝测试通过；`bmcp-server` 生产读路径直连 Storage 绕过 `VerifiedReadAuthority`。 |
| `RT-17` | `BR-05b` / `#1869`, `#1866` | `PARTIAL` | `crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs` (17) | 不可逆污点传播测试通过；生产读路径绕过 `VerifiedReadAuthority`，完整压缩 E2E 接线待解冻。 |
| `RT-18` | `OD-04`, `NT-07`, `NT-08` / `#1873` | `PARTIAL` | `crates/bmcp-server/tests/rt_18_catalog_parity.rs` (9) | Phase 1 目录/Schema/Dispatch/Authz/TCP 一致性通过；缺少 `OutputTaintPolicy` 与 `EffectParity` 超越 stdout 标记的运行时证明。 |
| `RT-19` | `#2180` / `#1868`, `#1865` | `PARTIAL` | `scripts/ci/test_rt_19_crate_layering.py` (11) | 强制 `memory-compiler` 移除 `rusqlite`/`default = ["sqlite"]` 且不可解析 base fail-closed；解冻后全工作区依赖复核待闭合。 |
| `RT-20` | `#2180`, `NT-10` / `#1865`, `#1874` | `PARTIAL` | `scripts/ci/test_rt_20_crate_graph.py` (10), `benchmarks/brain-bench/benches/nt10.rs` | 14-crate (+ `brain-bench`) DAG 与 `concurrency.rs --quick` 通过；`nt10.rs` 仍有 3 项 `ScenarioOutcome::unsupported` 且缺强制全量 CI 门禁。 |

## 4. 高风险门禁审计发现

以下三组高风险门禁在任一受影响项晋升为 `PROVEN` 前必须先完成明确修复：

1. **Single-UoW 与权威路径（`RT-01`、`RT-02`、`RT-03`）**：生产写路径必须 (MUST) 接入 `AdmissionLedgerPort`，不得继续依赖 `with_immediate_tx` 或以 `SqliteVectorIndex::set_watermark` 充当第 7 Port；且 `bmcp-server` 生产读路径必须 (MUST) 经由 `VerifiedReadAuthority` 执行，不得直连存储并硬编码 `signature_status: Unchecked`。
2. **在线 Forget 与物理擦除（`RT-12`、`RT-13`、`RT-14`）**：存储层 `T1`/`T2` 测试必须 (MUST) 补齐跨进程崩溃擦除恢复验证，以及 `nt10.rs` 中不再标记 `unsupported` 的长读 WAL 与物理清理延迟基准。
3. **零信任调用方鉴权与污点（`RT-04`、`RT-06`、`RT-15`、`RT-16`、`RT-17`）**：虽然 `RT-04` 已就 Evidence 构造达成 `PROVEN`，`RT-06` 与 `RT-15`–`RT-17` 仍必须 (MUST) 在 `bmcp-server` 接通 `VerifiedReadAuthority` 与压缩端到端链路，使 `PermissionEpoch`、`TransportContext` 绑定与 `Untrusted` 污点在生产执行中生效。

## 5. 证据台账刷新与溯源规则

为防止 `13-engineering-decisions/rt-evidence-ledger.md` 滞留于过期基线：

- 每条台账记录必须 (MUST) 绑定精确的提交 SHA 与可核验的测试实测输出；当引用代码发生变更时，记录严禁 (MUST NOT) 继续停留在过期基线上。
- 任何修改被引用门禁测试、生产实现、`scripts/ci/rt_gates.json`、`scripts/ci/rt_contract.json` 或 `.github/workflows/arch-gates.yml` 的 PR 必须 (MUST) 在同 PR 内刷新对应的台账条目。
- `13-engineering-decisions/rt-evidence-ledger.md` 与 `13-engineering-decisions/rt-evidence-ledger.en.md` 必须 (MUST) 在基线 SHA、判定计数、`RT-01`–`RT-20` 行项及 Umbrella 映射上保持严格 1:1 等价。

## 6. Umbrella Issue 修复与晋升映射

所有 `PARTIAL` 与 `UNVERIFIED` 缺口均精确追踪至 `#1865`–`#1874` Umbrella 体系：

| Umbrella | 模块域 | V3 不变量 | 关联门禁 | 状态 |
|---|---|---|---|---|
| `#1865` | System Architecture (`01-system-architecture`) | `#2180` 14-crate DAG、单向分层 | `RT-19`, `RT-20`（联动 `#1874`） | `PARTIAL` |
| `#1866` | Domain Model (`02-domain-model`) | `BR-02`、`#2185` 游标/纪元隔离、`BR-05b` | `RT-04`, `RT-05`, `RT-17` | `PARTIAL`（`1 PROVEN` / `2 PARTIAL`） |
| `#1867` | Memory Brain & Storage (`03/10`) | `OD-01`、`BR-01`、`OD-02`、`BR-04` | `RT-01`, `RT-02`, `RT-03`, `RT-12`, `RT-13`, `RT-14` | `PARTIAL` |
| `#1868` | Memory Compiler (`04-memory-compiler`) | `#2180` 移除 `rusqlite` 与依赖棘轮 | `RT-19` | `PARTIAL` |
| `#1869` | Memory Runtime (`05-memory-runtime`) | `BR-02b`、`BR-05b`、检索抑制 | `RT-05`, `RT-06`, `RT-07`, `RT-17` | `PARTIAL` |
| `#1870` | Memory Context (`06-memory-context`) | `NT-02`、`NT-04`、`OD-03`/`NT-09`、`BR-03` | `RT-08`, `RT-09`, `RT-10`, `RT-11` | `UNVERIFIED` / `PARTIAL` |
| `#1871` | Agent Integration (`07-agent-integration`) | `BR-03` Provider Wire 与 prompt 装配 | `RT-09`, `RT-10`, `RT-11` | `PARTIAL` |
| `#1872` | Security Governance (`09-security-governance`) | `BR-05` 零信任身份、`PermissionEpoch`、物理擦除 | `RT-06`, `RT-14`, `RT-15`, `RT-16` | `PARTIAL` |
| `#1873` | BMCP Protocol (`08-bmcp-protocol`) | `OD-04`、`NT-07`、`NT-08` | `RT-15`, `RT-16`, `RT-18` | `PARTIAL` |
| `#1874` | Performance & Concurrency Benchmarks | `NT-10` 并发压力与 WAL/清理延迟 | `RT-13`, `RT-20` | `PARTIAL` |

在映射的 Umbrella 修复项闭合对应 Rust 侧债务并通过 CI 重验之前，任何门禁严禁 (MUST NOT) 在 `scripts/ci/rt_contract.json` 中晋升为 `coverage_complete: true`（`PROVEN`）。
