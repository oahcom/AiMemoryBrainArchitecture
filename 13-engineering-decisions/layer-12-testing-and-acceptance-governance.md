---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: decision-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "Candidate Layer-12 testing and acceptance governance contract for Issue #3112; awaiting Owner A and Owners B-I ratification."
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Layer-12 testing and acceptance entry, three-axis verdict state machine, and 01-10 routing index"
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Layer-12 候选架构契约：测试与验收治理入口、三轴裁决状态机与 01–10 路由索引

- **关联 Issue / 状态**：`#3112`（父单 `#2620`，`0 crates/**`）｜`Draft` / `Non-Canonical` / `Informative`（不宣称任何测试为 `PASS` 或 `PROVEN`）
- **单一权威引用**：`RT-01..RT-20` 实时覆态、审计基线 SHA 与 Rust 债务以 [`rt-evidence-ledger.md`](rt-evidence-ledger.md)、`scripts/ci/rt_gates.json` 与 `scripts/ci/rt_contract.json` 为唯一权威源，本文不复制逐条状态或门禁命令以杜绝双源漂移。
- **治理协调 / 英文对等件**：Owner A（跨模块整合），终审权归各领域 Owners B–I｜[`layer-12-testing-and-acceptance-governance.en.md`](layer-12-testing-and-acceptance-governance.en.md)

## 1. Layer-12 权威入口与四资产层级索引

因仓库根尚未建置且 `NORMATIVE_ROOTS`（`scripts/check_bilingual_docs.py`）尚未注册 `12-testing-and-acceptance/`，本契约暂托管于 `13-engineering-decisions/` 作为 Layer-12 唯一规范候选入口，统一四资产优先级（不删除历史台账）：

| 层级 | 仓库路径 | 权威定位与边界 |
|---|---|---|
| **L12-0 治理总入口** | `13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}` | 定义三轴裁决状态机、四资产优先级与 01–10 静态归属路由（本文档） |
| **L12-1 跨模块指南** | `docs/{en,zh-CN}/12-testing-and-acceptance/cross-module-conformance-guide.md`（`DOC-TEST-001`） | 候选待锚定指南（当前元数据仍标记 `NO_AUTHORITATIVE_SOURCE`）；拟在签批后由本入口承接规范根归属，保留 `TC-*` 套件与证据字段契约 |
| **L12-2 RT 实证台账** | `13-engineering-decisions/rt-evidence-ledger.{md,en.md}` | `RT-01..RT-20` 覆盖裁决、基线 SHA 与未闭环债务的唯一权威台账 |
| **L12-3 对抗测试矩阵** | `docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md` | 跨层故障注入与对抗场景清单（`Draft`/`Unverified`），作为 `DOC-TEST-001` 用例来源 |
| **L12-4 存储验收记录** | `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md` | 历史存储验收工作记录（`work-record`），不构成规范批准或实时通过宣称 |

待 Owner A 与 Architecture Governance 签批后，由独立授权 CI PR 将 `12-testing-and-acceptance/` 注册入 `NORMATIVE_ROOTS` 并收敛 `DOC-TEST-001`。

## 2. 统一三轴裁决状态机与诚实度不变量

为消除 `DOC-TEST-001`、`rt-evidence-ledger.md`、`rt_contract.json` 与 `rt_gates.json` 的口径分裂，本候选契约定义目标三正交轴判定模型并保持 Fail-Closed（**旧版 `DOC-TEST-001` 兼容与迁移说明**：现行 `cross-module-conformance-guide.md` 仍将 `TO_VALIDATE` 与 `NOT_RUN`/`BLOCKED`/`FAIL`/`PASS` 并列为单轴结果态且对 `NOT_RUN` 定义更宽泛；其正文迁移留待独立授权 PR 完成。在迁移前，旧 `DOC-TEST-001` 的 `TO_VALIDATE` 映射至本契约 Axis 1 `TO_VALIDATE`，旧 `NOT_RUN` 在 `check_rt_gates.py` 汇报 `NOT_RUNNABLE` 时统一 Fail-Closed 映射为 Axis 2 `BLOCKED`，仅在目标 SHA 未触发执行时映射为 `NOT_RUN`）：

| 维度 | 允许枚举 | 权威来源 | 判定与晋升红线 |
|---|---|---|---|
| **Axis 1：设计就绪态** | `TO_VALIDATE` / `DESIGN_FROZEN` | `DOC-TEST-001` | 与 Axis 2 正交：`TO_VALIDATE` 允许 Axis 2 独立记录 `PASS`，但严禁（MUST NEVER）将 Axis 3 晋升为 `PROVEN`；仅经对应域 Owner 与 Architecture Governance 签批并绑定精确 40 位规范提交 SHA 后，方可由 `TO_VALIDATE` 转为 `DESIGN_FROZEN` |
| **Axis 2：单次执行态** | `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS` | `DOC-TEST-001` + `rt_gates.json` | 唯一确定映射（现行 `check_rt_gates.py` → Axis 2）：`PASSED`（退出码 0 且匹配用例全部执行）→ `PASS`；`FAILED`（已记录运行失败）→ `FAIL`；`PATH_MISSING`（缺失候选测试文件）→ `BLOCKED`；`NOT_RUNNABLE`（现行检查器将“未发现匹配用例”与“已发现用例但无执行记录/未实际执行，含 `exit 0` 跑 `0` 用例、`SkipTest`”合并为此单态，未细分原因）统一 Fail-Closed → `BLOCKED`；`NOT_RUN` 仅适用于目标 SHA 尚未触发任何 `check_rt_gates.py` 执行的场景（所有非 `PASS` 态在 CI 均非零 Fail-Closed 阻断）。**现行 CI 基线**记录 `commit_sha`（Git 不可读时允许 `UNKNOWN`）、执行命令、退出码 `0` 与匹配用例执行；**目标治理要求**（留待独立授权 CI PR）进一步强制非 `UNKNOWN` 精确 40 位 SHA、确定性夹具与 `test result: ok.` 校验 |
| **Axis 3：V3 覆盖完整态** | `UNVERIFIED` / `PARTIAL` / `PROVEN` | `rt-evidence-ledger.md`（人工可读覆态与债务映射） + `rt_contract.json`（机器可验证覆盖契约；`rt_gates.json` 仅负责测试路径与用例注册） | 仅当 `Axis 1 == DESIGN_FROZEN`、`Axis 2 == PASS` 且 `coverage_complete == true`（零同义反复、零跳测、零绕过生产路径）时方可晋升 `PROVEN` |

1. **CI 绿灯 ≠ `PROVEN`**：`check_rt_gates.py` 汇报 `PASSED` 仅证明 Axis 2；若 `rt_contract.json` 为 `coverage_complete: false`，Axis 3 MUST 保持 `PARTIAL`/`UNVERIFIED`。
2. **40 位 SHA 防陈旧（目标治理规则）**：`PASS`/`PROVEN` 宣称 MUST 绑定精确 40 位 `Last verified` SHA；改动引用规范、测试或实现而未同步刷新时，该条目在语义上视为陈旧（`UNVERIFIED`），不得（MUST NOT）继续作为有效覆盖证明（注：自动化 CI 陈旧度降级校验尚未在现行脚本中实现，留待后续独立授权 CI PR 落地）。
3. **证据脱敏**：验收日志与产物 MUST 遵守 Layer-11 零泄漏红线，严禁包含凭据或已遗忘目标明文。

## 3. 01–10 架构域 ↔ Layer-12 静态路由索引

下表**仅交付架构域（Layer 01–10）粒度的静态归属与 `TC-*`/`RT-01..RT-20` 路由索引**，不宣称交付逐条不变量（`I-01..I-24`）双向覆盖证明矩阵；各 `RT-01..RT-20` 实时覆态、缺口与可执行门禁以 `rt-evidence-ledger.md`、`rt_contract.json` 与 `scripts/ci/rt_gates.json` 为唯一权威源，未显式映射的不变量一律按 `UNMAPPED`/`UNVERIFIED` Fail-Closed 处理：

| 架构域（Layer 01–10） | Owner | 关联 `TC` | 关联 `RT` / 门禁权威项 |
|---|---|---|---|
| **01/03/10** 单 UoW 原子提交与 7-Port 回滚（`B1`/`FC-01`） | D / A | `TC-04` | `RT-01` |
| **02/09** 领域身份、证据防绕过与授权边界 | B / I | `TC-01`, `TC-02`, `TC-10` | `RT-04`, `RT-06` |
| **03/05/09/10** D 权威门控、并发遗忘/读/索引、游标隔离与 T1/T2/WAL 清理（`B4`/`FC-05`） | D / F / I | `TC-04`, `TC-05`, `TC-06` | `RT-02`, `RT-03`, `RT-05`, `RT-12..RT-14` |
| **04** 事件接纳、幂等命名空间与编译意图持久化 | E | `TC-03` | 无 `RT-*`（独立 `DOC-TEST-001` 套件，待补落盘/幂等/DLQ 门禁） |
| **05** 检索水位线单点转换与跨租户未授权拦截（`B3`/`FC-04`） | F / H / I | `TC-07`, `TC-02` | `RT-07`, `RT-16` |
| **06** 多轮历史序、Thinking 隔离、三档缓存等价与尾轮转 | G / C | `TC-08` | `RT-08..RT-11` |
| **07/08/09** BMCP 传输身份、Untrusted 污点传播与协议/Schema 门禁 | H / I / F / G | `TC-02`, `TC-09`, `TC-11` | `RT-15`, `RT-17`, `RT-18` |
| **01/04/10** Compiler 去存储分层隔离与 14-Crate（+`brain-bench`）依赖图/压力收敛（`B2`/`B5`/`FC-02/03/06/07`） | A / D / E | `TC-12` + 分层/依赖图门禁 | `RT-19`, `RT-20` + `crate-layering` |

## 4. 非声明边界（Non-Claims）
- 本文件为 `Draft` / `Non-Canonical` / `Informative` 候选契约，不构成人工 Owner 签批，亦不宣称 `12-testing-and-acceptance/` 已注册入 `NORMATIVE_ROOTS`。
- 本 PR 严守 `0 crates/**`、`0 scripts/ci/**`、`0 .github/**` 红线，未修改 Rust 测试或 CI 脚本，不宣称任何 `RT` 已达成 `PROVEN`，亦不宣称已完成 `DOC-TEST-001` 正文迁移或逐条不变量（`I-01..I-24`）双向覆盖矩阵。
