---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "13-engineering-decisions/rt-evidence-gap-followup-traceability-contract.md"
    en: "docs/en/13-engineering-decisions/rt-evidence-gap-followup-traceability-contract.md"
---

# RT-01–RT-20 非 PROVEN 缺口后续追踪契约（`#2620`）

- 文档 ID：DEC-RT-GAP-TRACE-001
- 状态：`DRAFT / CANDIDATE`（Issue `#2620`；待独立 Owner 评审）
- Owner：A — Architecture Authority + Layer-12 验证治理
- 锚定发布基线：`origin/release/2026-12-10`（`919f5a4d8dec095c9116619367aca8551ef5342f`）
- 源规范：[13-engineering-decisions/rt-evidence-gap-followup-traceability-contract.md](../../../13-engineering-decisions/rt-evidence-gap-followup-traceability-contract.md)
- 源版本：0c956a769c63e5221365c22adff9189a091adb42
- 对应英文：[RT-01–RT-20 Non-PROVEN Gap Follow-Up Traceability Contract (#2620)](../../en/13-engineering-decisions/rt-evidence-gap-followup-traceability-contract.md)

## 1. 目标与零碰撞边界

已合入 PR `#3161`（`919f5a4d8dec095c9116619367aca8551ef5342f`）建立了 `13-engineering-decisions/rt-evidence-ledger.md` 与 `.en.md`，并在基线 `919f5a4d8dec095c9116619367aca8551ef5342f` 上确立了诚实汇总 `1 PROVEN`（`RT-04`）/ `18 PARTIAL` / `1 UNVERIFIED`（`RT-08`）。本独立增补契约用于收口 Issue `#2620` 的剩余验收缺口：将全部 19 条非 `PROVEN` 门禁（`RT-01`–`RT-03`、`RT-05`–`RT-20`）拆分为明确的逐项缺口后续追踪项，并映射至既有架构大伞单（`#1865`–`#1874`）及对应跟踪 Issue。

为与并行开放 PR `#3512`（修改 `13-engineering-decisions/rt-evidence-ledger.md` 与 `.en.md`）保持严格零文件碰撞，并遵守 `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE`，本契约对 `crates/**` 保持 `0` 修改，且将 `rt-evidence-ledger.md` 内机械交叉链接延后至 `#3512` 合入后完成。

## 2. Fail-Closed 非 PROVEN 保留不变量

1. **诚实汇总锚定**：`RT-04`（`BR-02`、`#1866`）仍是唯一 `PROVEN`（`coverage_complete: true`）门禁；其余 19 项门禁（`18 PARTIAL` + `1 UNVERIFIED` `RT-08`）在下方 Rust/运行时证明补齐并在新提交 SHA 上重验前，MUST 在 `13-engineering-decisions/rt-evidence-ledger.md` 与 `scripts/ci/rt_verdict_v2.py` 中维持 `coverage_complete: false`。
2. **反同义反复与反假绿**：`RT-08`（`rt_08_history_ordering` 克隆相等同义反复）MUST 维持 `UNVERIFIED`；`RT-18`（`rt_18_catalog_parity` 超范围 stdout 标记）在补齐运行时 `OutputTaintPolicy` 与 `EffectParity` 证明前 MUST NOT 计为 `PROVEN`。
3. **禁止静默销项**：关闭 `#2620` 仅代表纯架构审查与后续缺口拆解义务完成，MUST NOT 将任何 Umbrella（`#1865`–`#1873`）勾选框或 Rust 工程债务标记为已解决。

## 3. 逐项缺口后续拆解矩阵（`RT-01`–`RT-20`）

| 门禁 | 判定 | Umbrella | 关联后续跟踪 Issue | 明确未解决缺口与关闭条件 |
|---|---|---|---|---|
| `RT-01` | `PARTIAL` | `#1867` | `#2914`, `#3112` | 实现 `AdmissionLedgerPort`（替换 `with_immediate_tx`），将第 7 Port 与 `SqliteVectorIndex::set_watermark` 分离。 |
| `RT-02` | `PARTIAL` | `#1867` | `#2914`, `#3112` | 工程解冻后闭合 D Authority 门控下的全部生产 raw FTS 写路径。 |
| `RT-03` | `PARTIAL` | `#1867` | `#2914`, `#3112` | 将 `bmcp-server` 生产读路径接入 `VerifiedReadAuthority`（移除硬编码 `signature_status: Unchecked`）。 |
| `RT-04` | `PROVEN` | `#1866` | N/A（`#3161` 已闭合） | 唯一完整覆盖项（`coverage_complete: true`），保持回归门禁即可。 |
| `RT-05` | `PARTIAL` | `#1866`, `#1869` | `#2915`, `#3112` | `bmcp-server` 生产读路径接入 `VerifiedReadAuthority` 以强制四域游标/纪元隔离。 |
| `RT-06` | `PARTIAL` | `#1872`, `#1869` | `#3368`, `#3381`, `#3112` | `bmcp-server` 生产读路径接入 `VerifiedReadAuthority` 与 `PermissionEpoch` 单调级联校验。 |
| `RT-07` | `PARTIAL` | `#1869` | `#3112`, `#3428` | 补齐 zero-generation 保持 `unknown` 与多分区水位边界断言。 |
| `RT-08` | `UNVERIFIED` | `#1870` | `#3112`, `#3428` | 以真实生产 Stage 转换测试替换 `rt_08_history_ordering.rs` 克隆相等同义反复。 |
| `RT-09` | `PARTIAL` | `#1870`, `#1871` | `#3112`, `#3428` | 补齐 `ThinkingView` 隔离的生产渲染/投影端到端绑定证明。 |
| `RT-10` | `PARTIAL` | `#1870`, `#1871` | `#3112`, `#3428` | 补齐混合污点（`clean` + `untrusted`）同批差分等价与 runtime E2E 装配证明。 |
| `RT-11` | `PARTIAL` | `#1870`, `#1871` | `#3112`, `#3428` | 补齐整轮 `ConversationTurn` 轮转的 runtime prompt 装配与 Provider Wire E2E 证明。 |
| `RT-12` | `PARTIAL` | `#1867` | `#3383`, `#3112` | 接入 `bmcp-server`/runtime 端到端在线 T1 Forget，不等待 `VACUUM` 或全局断连。 |
| `RT-13` | `PARTIAL` | `#1867` | `#3147`, `#3112` | 在 NT-10 一致性基准套件中落地非 `unsupported` 的长读日志压缩与 T2 物理清理延迟基准。 |
| `RT-14` | `PARTIAL` | `#1867`, `#1872` | `#3380`, `#3383`, `#3112` | 补齐跨进程 OS 崩溃擦除审计，证明物理擦除中途崩溃重启后零残留与幂等恢复。 |
| `RT-15` | `PARTIAL` | `#1872`, `#1873` | `#2915`, `#3112` | 消除 `bmcp-server` 生产 `Unchecked` 读绕过，端到端绑定 `TransportContext`。 |
| `RT-16` | `PARTIAL` | `#1872`, `#1873` | `#2915`, `#3368`, `#3112` | 将跨租户 `bmcp-server` 生产存储读取经由 `VerifiedReadAuthority` 执行。 |
| `RT-17` | `PARTIAL` | `#1869`, `#1866` | `#2915`, `#3112` | 生产读路径接入 `VerifiedReadAuthority` 并打通完整压缩链路污点传播 E2E。 |
| `RT-18` | `PARTIAL` | `#1873` | `#3112`, `#3428` | 移除超范围 `RT18_EIGHT_PARITY_DIMENSIONS_PASS` 标记，补齐运行时 `OutputTaintPolicy` 与 `EffectParity` 证明。 |
| `RT-19` | `PARTIAL` | `#1868`, `#1865` | `#3043`, `#3112` | Rust 解冻后复核全工作区编译与 `memory-compiler` 依赖棘轮。 |
| `RT-20` | `PARTIAL` | `#1865`, `#1874` | `#3147`, `#3634`, `#3112` | 替换 `nt10.rs` 中 3 处 `ScenarioOutcome::unsupported` 桩并启用强制全量 CI 压测门禁。 |

## 4. 验收门禁（`GATE-RT-TRACE-01..04`）

- `GATE-RT-TRACE-01`：全部 20 条 `RT-01`–`RT-20` 行项齐全，且与 `13-engineering-decisions/rt-evidence-ledger.md` 判定汇总（`1 PROVEN / 18 PARTIAL / 1 UNVERIFIED`）逐项一致。
- `GATE-RT-TRACE-02`：全部 19 条非 `PROVEN` 行项均映射至明确 Umbrella ID（`#1865`–`#1874`）及已核验后续跟踪 Issue ID。
- `GATE-RT-TRACE-03`：对 `crates/**`、`scripts/ci/rt_verdict_v2.py` 与 `rt-evidence-ledger.md` 保持 `0` 修改（与 `#3512` 零重叠）。
- `GATE-RT-TRACE-04`：权威源与 `docs/en/`、`docs/zh-CN/` 镜像全部通过双语、源版本指针、文档管理与断链校验且 0 新增违规。
