---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: architecture-decision-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate Layer-12 testing and acceptance governance contract addressing Issue #3112; awaiting Owner A and domain Owners B-I ratification."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Layer-12 testing and acceptance canonical entry, unified verdict state machine, and 01-10 invariant to RT-01..RT-20 traceability"
    canonical_scope_id: null
    canonical_scope_keywords:
      - layer-12
      - testing-acceptance
      - verdict-state-machine
      - rt-01-rt-20
      - invariant-traceability
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "13-engineering-decisions/layer-12-testing-and-acceptance-governance.en.md"
    zh-CN: "13-engineering-decisions/layer-12-testing-and-acceptance-governance.md"
---

# Layer-12 候选架构契约：测试与验收治理统一入口、裁决状态机与 01–10 不变量双向追踪矩阵

- **关联 Issue**：`#3112`（与父单 `#2620` 协同，严守 `0 crates/**` 纯架构红线）
- **状态**：`Draft` / `Non-Canonical` / `Informative`（候选纯架构治理契约，不宣称任何未执行测试为 `PASS` 或 `PROVEN`）
- **审计基线**：`origin/release/2026-12-09`（`36b6d6d1f6d469f480019e85dad4ece090461d46`）；`rt-evidence-ledger.md` 源码审计基线为 `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **治理协调**：Owner A（跨模块验收整合）；各测试套件与不变量终审权仍归属对应领域 Owners B–I。
- **英文对等件**：[`layer-12-testing-and-acceptance-governance.en.md`](layer-12-testing-and-acceptance-governance.en.md)

## 1. Layer-12 权威入口收敛与四处分散台账索引

当前仓库根目录缺失 `12-testing-and-acceptance/`，且 `scripts/check_bilingual_docs.py` 的 `NORMATIVE_ROOTS` 尚未注册 `12-testing-and-acceptance/`。在经授权的 CI/治理 PR 正式注册该根目录之前，本契约托管于受治理目录 `13-engineering-decisions/`，作为 Layer-12 测试与验收治理的唯一规范候选入口，并将全仓四处分散的验收资产纳入统一层级索引（不删除既有镜像或历史台账）：

| 资产层级 | 仓库路径 | 当前实测角色与状态 | 统一入口下的权威定位 |
|---|---|---|---|
| **L12-0 治理总入口** | `13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}` | Candidate `Draft`（本文档） | 定义统一裁决状态机、四资产优先级与 01–10 不变量双向追踪规则 |
| **L12-1 跨模块测试指南** | `docs/{en,zh-CN}/12-testing-and-acceptance/cross-module-conformance-guide.md`（`DOC-TEST-001`） | `TO_VALIDATE`；原标记 `NO_AUTHORITATIVE_SOURCE` | 由本入口承接规范根归属，保留其 `TC-*` 套件划分与证据字段要求，禁止作为独立无根规范漂移 |
| **L12-2 RT 实证台账** | `13-engineering-decisions/rt-evidence-ledger.{md,en.md}` | 绑定 `c9d28bb1...`；`PROVEN=1`（`RT-04`）、`PARTIAL=19`（含 `RT-08` 纯伪覆盖） | 记录 `RT-01..RT-20` 相对 V3 冻结契约的独立覆盖裁决与 Rust 侧待解冻债务 |
| **L12-3 对抗性测试矩阵** | `docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md` | `Draft` / `Unverified` | 补充跨层故障注入与对抗场景清单，作为 `DOC-TEST-001` 的对抗用例来源 |
| **L12-4 存储验收工作记录** | `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md` | `Draft` / `work-record` | 历史存储验收证据追踪工作记录，不构成当前规范批准或实时通过宣称 |

**目录提升路径**：待 Owner A 与 Architecture Governance 签批本契约后，通过独立 CI PR 将 `12-testing-and-acceptance/` 加入 `NORMATIVE_ROOTS`，并将 `DOC-TEST-001` 收敛至该规范根目录，消除无根源悬置状态。

## 2. 统一裁决状态机映射（消除多口径分裂）

为消除 `DOC-TEST-001`（5 态执行/设计模型）、`rt-evidence-ledger.md`（2 档覆盖模型）、`rt_contract.json`（三态覆盖完整性契约）与 `rt_gates.json`（门禁注册器）之间的口径分裂，所有 Layer-12 验收记录 MUST 拆分为三个正交维度并遵守唯一转换规则：

### 2.1 三正交维度映射表
| 维度 | 允许枚举 | 来源契约 | 语义定义与互转红线 |
|---|---|---|---|
| **Axis 1：设计就绪态** | `TO_VALIDATE` / `DESIGN_FROZEN` | `DOC-TEST-001` | `TO_VALIDATE` 表示测试契约待审或无可执行绑定，严禁直接跃迁为 `PASS` 或 `PROVEN` |
| **Axis 2：单次执行态** | `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS` | `DOC-TEST-001` + `rt_gates.json` | `PASS` 必须具备精确 40 位 SHA、完整命令、确定性夹具与 `test result: ok.`（或等价 `verification_kind` 实测产物）；`exit 0` 但跑 `0` 用例或 `SkipTest` 强制判为 `FAIL`/`NOT_RUNNABLE` |
| **Axis 3：V3 覆盖完整态** | `UNVERIFIED` / `PARTIAL` / `PROVEN` | `rt-evidence-ledger.md` + `rt_contract.json` | 仅当 `Axis 1 == DESIGN_FROZEN` **且** `Axis 2 == PASS` **且** `coverage_complete == true`（零同义反复、零跳测、零绕过生产路径）时，方可晋升为 `PROVEN` |

### 2.2 诚实度与防假绿不变量（Fail-Closed Integrity）
1. **CI 绿灯 ≠ `PROVEN`**：`rt_gates.json` 汇报 `PASSED`（如当前 20/20 可执行命令退出 0）仅证明 Axis 2，若 `rt_contract.json` 标记 `coverage_complete: false`，则 Axis 3 MUST 保持 `PARTIAL` / `UNVERIFIED`。
2. **SHA 绑定与防陈旧**：任何 `PROVEN` 或 `PASS` 宣称 MUST 绑定精确 40 位 `Last verified` SHA；触及目标规范、测试或实现路径的 PR 必须同步刷新对应条目，否则自动降级为 `UNVERIFIED`。
3. **证据脱敏**：测试日志与验收产物 MUST 遵循 Layer-11 零泄漏红线，严禁包含凭据或已遗忘目标明文。

## 3. 01–10 核心架构不变量 ↔ Layer-12 / `RT-01..RT-20` 双向可追踪矩阵

以下矩阵将 01–10 层核心架构不变量映射至 `TC-*` 与 `RT-01..RT-20`，如实标注当前覆盖态（沿用 `rt-evidence-ledger.md` 实测基线：`1/20 PROVEN`、`19/20 PARTIAL`）及每条缺口的可证伪纯架构验收判据：

| 架构域与核心不变量 | 归属 Owner | 关联 `TC` / `RT` | 当前覆态（实测基线） | 可证伪纯架构验收判据（待解冻 Rust / 跨层补齐） |
|---|---|---|---|---|
| **01/10 单 UoW 原子提交与 7-Port 回滚**（`B1`/`FC-01`） | D / A | `TC-04` / `RT-01` | `PARTIAL`（缺 `AdmissionLedgerPort` 纳入单一 `ActiveWriteTx`） | 任一 Port 注入故障时 7-Port 状态 100% 原子回滚，无部分提交或未确认成功回执 |
| **02 领域身份、版本引用与 8-ScopeKind 边界** | B / I | `TC-01`、`TC-02` / `RT-02`, `RT-04` | `RT-04: PROVEN`；`RT-02: PARTIAL` | 跨层引用缺失/越界作用域或非法实体引用在边界 100% Fail-Closed 拒绝 |
| **03/09 跨层 Forget 防回滚、独立 Witness 与 `RESTORE_FENCED`**（`B4`/`FC-05`） | D / I | `TC-05` / `RT-05`, `RT-06`, `RT-12`, `RT-14` | `PARTIAL`（含 `bmcp-server` 读路径未接 `VerifiedReadAuthority` 债务） | 旧快照重放、离线恢复与并发读均无法暴露已遗忘目标（暴露窗口 `== 0`）；Witness 校验失败保持 `NON-READY` |
| **04 写入接纳、幂等命名空间与无缺口游标交接** | E / D | `TC-03`、`TC-05` / `RT-03`, `RT-11` | `PARTIAL` | 重复事件严格幂等；Owner E 仅携带 Owner D 签发游标，零伪造游标或越序提交 |
| **05 检索水位线、缓存校验与 `VerifiedReadAuthority` 门控**（`B3`/`FC-04`） | F / D / I | `TC-05` / `RT-07`, `RT-15`, `RT-16` | `PARTIAL`（缺 zero-generation 断言与生产读路径接入） | `bmcp-server` 与运行时所有生产读 100% 经由 `VerifiedReadAuthority`；索引滞后超 `max_watermark_lag` 拒绝冒充规范事实 |
| **06 上下文 MVCC、历史序与预算/对账不变量** | G / C | `TC-05` / `RT-08`, `RT-09`, `RT-10` | `PARTIAL`（`RT-08` 纯同义反复伪覆盖；`RT-09`/`RT-10` 局部伪覆盖） | 移除同义反复断言，接入真实生产 Stage 转换函数验证历史序、CAS 栅栏提交与压缩防回流 |
| **07/08 Agent 投递、AppliedAttestation 与 BMCP/MCP 协议门禁** | C / H | `TC-03` / `RT-13`, `RT-17`, `RT-18` | `PARTIAL`（含 per-tool `OutputSchema` 与 `VerifiedReadAuthority` 债务） | 全部 19 类消息校验器、每工具 `OutputSchema` 与四层幂等元组通过负例注入验证，零未验签名放行 |
| **01/10 跨分区快照共同切面、Crate 分层与并发恢复**（`B2`/`B5`/`FC-02/03/06/07`） | A / D | `TC-05` / `RT-19`, `RT-20` | `PARTIAL`（`RT-20` `nt10.rs` 含 3 项 `ScenarioOutcome::unsupported`） | 跨分区缺参与者即 Fail-Closed；`nt10.rs` 长读 WAL、T2 物理清理延迟与崩溃恢复 3 项全量执行且 `0 unsupported` |

## 4. 非声明边界（Non-Claims）
- 本文件为 `Draft` / `Non-Canonical` / `Informative` 候选契约，不构成人工 Owner 签批，不宣称 `12-testing-and-acceptance/` 已注册入 `NORMATIVE_ROOTS`。
- 本 PR 严守 `0 crates/**`、`0 scripts/ci/**`、`0 .github/**` 红线，未修改 Rust 测试代码或 CI 脚本，亦不宣称 19 项 `PARTIAL` RT 已达成 `PROVEN`。
