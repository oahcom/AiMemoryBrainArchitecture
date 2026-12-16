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
      last_verification_note: "PG2-06 (#3369) convergence over #3112: elevated normative_status to Normative to eliminate DOC-TEST-001 authority inversion, converged 3 orthogonal axes (Axis 3 -> UNVERIFIED/TESTED/DST_CHECKED/PROVEN), bound AV-01..AV-06 anti-vacuous redlines to verification-evidence-envelope.schema.yaml and formal/DST contract; awaiting Owner A and Owners B-I ratification."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Layer-12 testing and acceptance entry, three-axis verdict state machine, and 01-10 routing index"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Layer-12 候选架构契约：测试与验收治理入口、三轴裁决状态机与 01–10 路由索引

- **关联 Issue / 状态**：`#3369`（`PG2-06`，承接 `#3112` / 父单 `#2620`，`0 crates/**`）｜`Draft` / `Non-Canonical` / `Normative`（修正原 `Informative` 覆盖 `DOC-TEST-001` `Normative` 的权威倒挂；不宣称任何测试为 `PASS` 或 `PROVEN`）
- **单一权威引用**：`RT-01..RT-20` 实时裁决、审计基线 SHA 与 fail-closed 溯源以 [`rt-evidence-ledger.md`](rt-evidence-ledger.md)、`scripts/ci/rt_verdict_v2.py`、`scripts/ci/schemas/rt_verdict_v2.schema.json` 与 `scripts/ci/rt_gates_provenance.py` 为唯一权威源（原 Rust 时代 `scripts/ci/rt_gates.json`、`scripts/ci/rt_contract.json` 与 `scripts/ci/check_rt_gates.py` 已在 `#4131` De-Rust 中移除）；本文不复制逐条状态以杜绝双源漂移。
- **证据 Schema 与形式化/DST 契约**：[`verification-evidence-envelope.schema.yaml`](../00-governance/schemas/verification-evidence-envelope.schema.yaml)｜[`core-invariants-formal-verification-and-dst-contract.zh-CN.md`](core-invariants-formal-verification-and-dst-contract.zh-CN.md)
- **治理协调 / 英文对等件**：Owner A（跨模块整合），终审权归各领域 Owners B–I｜[`layer-12-testing-and-acceptance-governance.en.md`](layer-12-testing-and-acceptance-governance.en.md)

## 1. Layer-12 权威入口与四资产层级索引

依 `#4242` SSOT-1 仲裁，`12-testing-and-acceptance/` 已在仓库根建立（`cross-module-conformance-guide.md`、`invariant-coverage-matrix.md`）并已在 `scripts/bilingual_config.py`（`NORMATIVE_ROOTS`）与 `00-governance/document-scope-registry.yaml` 完成注册；本契约托管于 `13-engineering-decisions/` 作为 Layer-12 唯一规范治理总入口，统一 `PG2-06`（`#3369`）、`GOV-ACC-001`（`#3428`）、`DOC-TEST-001` 与 `rt_verdict_v2` 的四资产优先级（不删除历史台账）：

| 层级 | 仓库路径 | 权威定位与边界 |
|---|---|---|
| **L12-0 治理总入口** | `13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}` | 定义三轴裁决状态机、四资产优先级与 01–10 静态归属路由（本文档） |
| **L12-1 跨模块指南** | `docs/{en,zh-CN}/12-testing-and-acceptance/cross-module-conformance-guide.md`（`DOC-TEST-001`） | 候选待锚定指南（当前元数据仍标记 `NO_AUTHORITATIVE_SOURCE`）；拟在签批后由本入口承接规范根归属，保留 `TC-*` 套件与证据字段契约 |
| **L12-2 RT 实证台账** | `13-engineering-decisions/rt-evidence-ledger.{md,en.md}` | `RT-01..RT-20` 覆盖裁决、基线 SHA 与未闭环债务的唯一权威台账 |
| **L12-3 对抗测试矩阵** | `docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md` | 跨层故障注入与对抗场景清单（`Draft`/`Unverified`），作为 `DOC-TEST-001` 用例来源 |
| **L12-4 存储验收记录** | `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md` | 历史存储验收工作记录（`work-record`），不构成规范批准或实时通过宣称 |
| **L12-5 形式化与 DST 契约** | `13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.{md,zh-CN.md}` | 6 条核心不变量（`I-07`/`I-10`/`I-12`/`I-16`/`I-17`/`I-20`）的 `TLA+`/`Quint` 与 DST 双钥匙证明契约 |
| **L12-6 证据信封 Schema** | `00-governance/schemas/verification-evidence-envelope.schema.yaml` | 基于 `in-toto Statement v1` + `SLSA v1.0` 并复用 PG2-03 `DSSE-v1 + RFC 8785 JCS + Ed25519` 的机器可验证证据信封契约 |

### 1.1 `DOC-TEST-001` 权威倒挂消除与三阶段平滑迁移路径

此前本入口标记为 `Informative` 而下游 `DOC-TEST-001` 标记为 `Normative`（且 `NO_AUTHORITATIVE_SOURCE`），导致总入口反而缺乏规范约束力。本版本将本入口提升为 `normative_status: Normative`（保持 `Draft`/`Non-Canonical` 等待签批），并规定 `DOC-TEST-001` 三阶段平滑迁移路径：
1. **Stage 1（本 PR，零 Rust / 生产代码改动；仅含配套 CI Schema 校验器、单测与工作流接入）**：提升本入口为 `Normative`，确立三正交轴、六条反空洞红线（`AV-01..AV-06`）与证据信封 Schema，并同步落地配套 Python DSSE/JCS 校验脚本、单元测试与 CI 门禁接入；旧 `DOC-TEST-001` 暂保留原位并按第 2 节映射表 Fail-Closed 解释。
2. **Stage 2（规范根已注册，待 Owner A + Architecture Governance 签批）**：`12-testing-and-acceptance/` 已注册入 `scripts/bilingual_config.py`（`NORMATIVE_ROOTS`）与 `00-governance/document-scope-registry.yaml`，待 Owner A 与 Architecture Governance 签批后解除旧 `DOC-TEST-001`（`docs/{en,zh-CN}/12-testing-and-acceptance/cross-module-conformance-guide.md`）的 `NO_AUTHORITATIVE_SOURCE` 状态。
3. **Stage 3（正文收敛）**：将 `DOC-TEST-001` 正文中的单轴状态枚举迁移至本契约三正交轴与 `verification-evidence-envelope.schema.yaml`，并由独立授权 CI PR 落地自动化 `AV-01..AV-06` 门禁。

## 2. 统一三轴裁决状态机与诚实度不变量

依 `#4242` SSOT-1 对 `PG2-06`、`GOV-ACC-001`（`three-axis-acceptance-provenance-and-adr-closure-contract.md`）、`DOC-TEST-001` 与 `scripts/ci/rt_verdict_v2.py`（`scripts/ci/schemas/rt_verdict_v2.schema.json`）的统一仲裁，本契约定义 **唯一规范三正交轴判定模型** 并保持 Fail-Closed（**`GOV-ACC-001` 收口规则**：`Axis 3` 唯一定义为 **证明深度（Proof Depth）** `{UNVERIFIED, TESTED, DST_CHECKED, PROVEN}`；`GOV-ACC-001` 的证据新鲜度 `{EVIDENCE_MISSING, EVIDENCE_STALE, EVIDENCE_FRESH_VERIFIED}` / `rt_verdict_v2` `{FRESH, STALE}` 折叠为门控 Axis 2 `PASS` 与 Axis 3 晋升的强制 `AV-03`/`AV-06` 前置条件；冻结前 `(TO_VALIDATE, PASS, TESTED|DST_CHECKED)` 仅允许作为不可晋升的开发测试记录，而发布晋升严格执行 `VP-1`/`VP-2`/`VP-3` Fail-Closed 至 `BLOCKED`/`BLOCK_RELEASE`，确保具 `FRESH` 证据的 `(DESIGN_FROZEN, PASS, PROVEN)` 为唯一发布放行态；`GOV-ACC-001` 的 `aimba.acceptance-envelope.v1` 字段——含 `I-22` `hardware_workload_profile`——折叠为 `00-governance/schemas/verification-evidence-envelope.schema.yaml` 外层 `in-toto v1 + SLSA v1.0 + DSSE-v1` 信封的内部谓词负载配置）：

| 维度 | 允许枚举 | 权威来源 | 判定与晋升红线 |
|---|---|---|---|
| **Axis 1：设计就绪态** | `TO_VALIDATE` / `DESIGN_FROZEN` | `DOC-TEST-001` | 与 Axis 2 正交：`TO_VALIDATE` 允许 Axis 2 独立记录 `PASS`，但严禁（MUST NEVER）将 Axis 3 晋升为 `PROVEN`；仅经对应域 Owner 与 Architecture Governance 签批并绑定精确 40 位规范提交 SHA 后，方可由 `TO_VALIDATE` 转为 `DESIGN_FROZEN` |
| **Axis 2：执行与证据完整性** | `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS` | `DOC-TEST-001` + `rt_verdict_v2.py` + `verification-evidence-envelope.schema.yaml` | 唯一确定映射：`PASSED`（退出码 0、匹配用例全部执行且 `AV-01..AV-06` 全通过）→ `PASS`；`FAILED` → `FAIL`；`PATH_MISSING`、`NOT_RUNNABLE`（含 0 用例退出 0 或 `SkipTest`）以及 `UNKNOWN`/非 40 位十六进制 SHA **必须（MUST）独立区分归因，且均统一 Fail-Closed 判为 `BLOCKED`**；`NOT_RUN` 仅适用于目标 SHA 尚未触发任何执行的场景。任何违反 `AV-01..AV-06` 的运行一律强制降级为 `BLOCKED` |
| **Axis 3：证明深度（Proof Depth）** | `UNVERIFIED` / `TESTED` / `DST_CHECKED` / `PROVEN` | `rt-evidence-ledger.md` + `rt_verdict_v2.schema.json` + `core-invariants-formal-verification-and-dst-contract.zh-CN.md` | **过渡映射**：既有台账中的 `PARTIAL` 在本契约中映射为 `TESTED`（仅具备单元/集成测试，未完成 DST 或形式化验证）。**双钥匙红线**：仅具备常规测试封顶 `TESTED`；仅具备确定性仿真测试（DST）封顶 `DST_CHECKED`；仅当 `Axis 1 == DESIGN_FROZEN`、`Axis 2 == PASS`（`AV-01..AV-06` 全绿）且同时具备 `TLA+`/`Quint` 零反例形式化证明与 DST 零违例实证时，方可晋升 `PROVEN` |

1. **CI 绿灯 ≠ `PROVEN`**：`scripts/ci/rt_verdict_v2.py` 汇报 `PASS` 仅证明 Axis 2；若 `rt-evidence-ledger.md` / `rt_verdict_v2.schema.json` 显示覆盖未完备、证据 `STALE` 或缺失形式化 + DST 双钥匙证据，Axis 3 MUST 保持 `UNVERIFIED`/`TESTED`/`DST_CHECKED`。
2. **40 位 SHA 防陈旧（`AV-03` / `AV-06`）**：`PASS`/`PROVEN` 宣称 MUST 绑定精确 40 位 `subject_commit_sha` 与 `spec_commit_sha`；改动引用规范、测试或实现而未同步刷新时，该条目强制失效并降级为 `UNVERIFIED`（注：自动化 CI 陈旧度降级校验留待后续独立授权 CI PR 落地）。
3. **证据脱敏**：验收日志与证据信封 MUST 遵守 Layer-11 零泄漏红线（`redaction_verified: true`），严禁包含凭据或已遗忘目标明文。

### 2.1 六条反空洞通过红线（Anti-Vacuous Pass Redlines，`AV-01..AV-06`）

以下 6 条红线与 [`verification-evidence-envelope.schema.yaml`](../00-governance/schemas/verification-evidence-envelope.schema.yaml) 中的 `anti_vacuous_checks` 字段严格 1:1 绑定；**任一条违例均触发 Fail-Closed，强制将 Axis 2 置为 `BLOCKED` 并禁止 Axis 3 晋升**：

| 红线 ID | 禁止的空洞通过形态 | 机器可验证字段约束（`verification-evidence-envelope.schema.yaml`） | 违例裁决 |
|---|---|---|---|
| **AV-01** | 严禁运行 `0` 个测试用例却以退出码 `0` 宣称通过 | `AV-01_nonzero_executed_tests == true` 且 `executed_test_count >= 1` | Fail-Closed → `BLOCKED` |
| **AV-02** | 严禁将 `SkipTest`、条件跳过或 `#[ignore]` 视为通过 | `AV-02_zero_skipped_tests == true` 且 `skipped_test_count == 0` | Fail-Closed → `BLOCKED` |
| **AV-03** | 严禁使用 `UNKNOWN`、缩略 SHA 或分支名代替精确提交 SHA | `AV-03_exact_40hex_commit_sha == true` 且 `subject_commit_sha` 匹配 `^[0-9a-f]{40}$` | Fail-Closed → `BLOCKED` |
| **AV-04** | 严禁 0 断言测试；强制要求反例测试与 Stateright 风格 `sometimes` 可达性见证 | `AV-04_assertions_negative_and_reachability_witnesses == true` 且 `assertion_count >= 1`、`negative_witness_count >= 1`、`reachability_witness_count >= 1` | Fail-Closed → `BLOCKED` |
| **AV-05** | 严禁绕过生产边界或通过 Mock 屏蔽核心不变量检查 | `AV-05_no_production_boundary_bypass == true` 且 `production_boundary_bypass_detected == false` | Fail-Closed → `BLOCKED` |
| **AV-06** | 严禁沿用绑定过期 `spec_commit_sha` 的历史证据 | `AV-06_spec_commit_sha_fresh == true` 且 `spec_sha_fresh == true` | Fail-Closed → `BLOCKED`（历史证据降级 `UNVERIFIED`） |

## 3. 01–10 架构域 ↔ Layer-12 静态路由索引

下表**仅交付架构域（Layer 01–10）粒度的静态归属与 `TC-*`/`RT-01..RT-20` 路由索引**，不宣称交付逐条不变量（`I-01..I-24`）双向覆盖证明矩阵；各 `RT-01..RT-20` 实时裁决、保鲜校验与缺口以 `rt-evidence-ledger.md`、`scripts/ci/rt_verdict_v2.py`、`scripts/ci/schemas/rt_verdict_v2.schema.json` 与 `scripts/ci/rt_gates_provenance.py` 为唯一权威源，未显式映射的不变量一律按 `UNMAPPED`/`UNVERIFIED` Fail-Closed 处理：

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
- 本文件为 `Draft` / `Non-Canonical` / `Normative` 候选契约，不构成人工 Owner 签批（注：`12-testing-and-acceptance/` 已在仓库根建立并在 `scripts/bilingual_config.py` 与 `00-governance/document-scope-registry.yaml` 注册，但本契约仍待人工 Owner 签批）。
- 本契约迭代严守 `0 crates/**`、`0 benchmarks/**`、`0 *.rs`、`0 Cargo.*` 红线，未修改 Rust 生产或测试代码（仅配套落地了 `verification-evidence-envelope.schema.yaml` 的 CI 校验脚本、单测及其可达性接入），不宣称任何 `RT` 已达成 `PROVEN`，亦不宣称已完成 `DOC-TEST-001` 正文迁移或逐条不变量（`I-01..I-24`）双向覆盖矩阵。
