---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: guide
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "中文镜像已锚定至规范根目录 12-testing-and-acceptance/cross-module-conformance-guide.md（Issue #3112 AC-1）。"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "12-testing-and-acceptance/cross-module-conformance-guide.md"
    en: "docs/en/12-testing-and-acceptance/cross-module-conformance-guide.md"
    zh-CN: null
---

# 跨模块一致性与故障注入指南

- 文档 ID：DOC-TEST-001
- 版本：1.2
- 协调方：A — Principal Integration
- 参与方：B/C/D/E/F/G/H/I、Storage/Consistency、Testing/QA、Engineering
- 源规范：[跨模块一致性与故障注入指南（规范源）](../../../12-testing-and-acceptance/cross-module-conformance-guide.md)
- 源版本：13adeec854e1370fa89aa0881b1aec086c8de2f5
- 对应英文：[Cross-Module Conformance & Fault-Injection Guide](../../en/12-testing-and-acceptance/cross-module-conformance-guide.md)
- 状态：TO_VALIDATE 测试设计；不声称任何测试已经执行或通过

## 1. 什么才算测试证据

### 1.1 统一三轴裁决状态机（规范收敛）

为消除旧版 `DOC-TEST-001`、`13-engineering-decisions/rt-evidence-ledger.{md,en.md}` 与 `scripts/ci/schemas/rt_verdict_v2.schema.json` 之间的口径分裂，全部 Layer-12 测试套件与 `RT-01..RT-20` 门禁 MUST 在三个正交维度下 Fail-Closed 评估：

| 维度 | 允许状态 | 唯一转换与 Fail-Closed 规则 |
|---|---|---|
| **Axis 1：设计就绪态** | `TO_VALIDATE` → `DESIGN_FROZEN` | 与 Axis 2 正交。`TO_VALIDATE` 允许 Axis 2 记录候选运行的 `PASS`，但严禁（MUST NEVER）将 Axis 3 晋升为 `PROVEN`。转为 `DESIGN_FROZEN` 须经对应域 Owner 与 Architecture Governance 签批，并绑定精确 40 位十六进制 `spec_commit_sha`。 |
| **Axis 2：执行与证据完整性** | `NOT_RUN` \| `BLOCKED` \| `FAIL` \| `PASS` | `NOT_RUN` 仅适用于目标 40 位 `subject_commit_sha` 尚未触发执行的场景。`FAIL` 须有可复现反例。`PASS` 须具备版本化测试代码/流程、声明环境、确定性 Fixture、预期与实际结果、脱敏日志/产物引用、可复现再次运行，且全部满足反空洞红线 `AV-01..AV-06`。依赖/路径缺失、0 用例退出码 0（`AV-01`）、跳测（`AV-02`）、`UNKNOWN`/非 40 位 SHA（`AV-03`）、0 断言或缺少反例/可达性见证（`AV-04`）、绕过生产边界的 Mock（`AV-05`）或过期 `spec_commit_sha`（`AV-06`）一律强制 Fail-Closed 判为 `BLOCKED`。 |
| **Axis 3：证明深度 / 覆盖态** | `UNVERIFIED` \| `TESTED` \| `DST_CHECKED` \| `PROVEN` | 常规可执行测试封顶 `TESTED`（对应既有台账 `PARTIAL`）；仅具备确定性仿真测试（DST）封顶 `DST_CHECKED`。仅当 `Axis 1 == DESIGN_FROZEN` 且 `Axis 2 == PASS`（`AV-01..AV-06` 全绿）且 `evidence_freshness == FRESH`（`commit_sha == ledger_baseline_sha`）且同时具备形式化（`TLA+`/`Quint` 零反例）与 DST 零违例双钥匙实证时，方可晋升 `PROVEN`。 |

### 1.2 旧口径与机器契约唯一映射表

| 旧口径 / 机器契约来源 | 原状态枚举 | 统一三轴 / CI 门禁映射 |
|---|---|---|
| 旧版 `DOC-TEST-001` v1.0 | `TO_VALIDATE` | Axis 1 `TO_VALIDATE`（从 Axis 2 执行态迁出） |
| 旧版 `DOC-TEST-001` v1.0 | `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS` | Axis 2 `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS`（受 `AV-01..AV-06` 约束） |
| `rt-evidence-ledger.md` | `UNVERIFIED` / `PARTIAL` / `PROVEN` | Axis 3 `UNVERIFIED` / `TESTED` / `PROVEN` |
| `rt_verdict_v2.schema.json` | `claim_status`（`VERIFIED`/`UNVERIFIED`/`FALSIFIED`）+ `evidence_freshness`（`FRESH`/`STALE`） | 确定性推导 Fail-Closed `gate_action`（`PASS`/`BLOCK_RELEASE`/`FAIL`）与 `exit_code`（`0`/`1`/`2`，与 `rt_verdict_v2.py` 一致）；详见下表 |

下表定义 `rt_verdict_v2.schema.json`、`00-governance/schemas/verification-evidence-envelope.schema.yaml`（`axis_verdicts`、`anti_vacuous_checks`、`redaction_verified`）与三轴裁决状态机之间的规范性 1:1 确定性映射：

| `rt_verdict_v2`（`claim_status` + `evidence_freshness`） | `gate_action` / `exit_code` | Axis 1（设计就绪态 / `axis_1_spec_readiness`） | Axis 2（执行与证据完整性 / `axis_2_execution_integrity`） | Axis 3（证明深度 / `axis_3_proof_depth`）与 `PROVEN` 晋升条件 |
|---|---|---|---|---|
| `FALSIFIED` + `FRESH` 或 `STALE` | `FAIL` / `1` | 正交（`TO_VALIDATE` 或 `DESIGN_FROZEN`） | `FAIL`（存在可复现反例） | `UNVERIFIED`（或封顶低于 `PROVEN`；被证伪条目严禁晋升） |
| `UNVERIFIED` + `FRESH`（`unexpected_unverified > 0`） | `FAIL` / `1` | 正交 | `BLOCKED`（存在未预期未验证门禁） | `UNVERIFIED`（严禁晋升 `PROVEN`） |
| `UNVERIFIED` + `FRESH`（`unexpected_unverified == 0`） | `BLOCK_RELEASE` / `2` | 正交 | `NOT_RUN`（若 `subject_commit_sha` 从未执行）或 `BLOCKED`（若 `AV-01..AV-06` 任一失败、门禁缺失/为空或依赖缺失） | `UNVERIFIED`（局部有效子集可记 `TESTED`/`DST_CHECKED`；严禁晋升 `PROVEN`） |
| `VERIFIED` + `STALE`（或 `AV-06_spec_commit_sha_fresh == false`） | `BLOCK_RELEASE` / `2` | 正交 | `BLOCKED`（依据 `AV-06` 防陈旧红线 Fail-Closed） | 强制降级为 `UNVERIFIED`（严禁晋升 `PROVEN`） |
| `VERIFIED` + `FRESH`（20 项门禁全 `PASS`，`AV-01..AV-06 == true`，`redaction_verified == true`） | `PASS` / `0` | `TO_VALIDATE` | `PASS` | 封顶 `TESTED`（常规测试）或 `DST_CHECKED`（仅 DST）；`TO_VALIDATE` 严禁（MUST NEVER）晋升 `PROVEN` |
| `VERIFIED` + `FRESH`（20 项门禁全 `PASS`，`AV-01..AV-06 == true`，`redaction_verified == true`） | `PASS` / `0` | `DESIGN_FROZEN`（领域 Owner + Arch Gov 签批并绑定 40 位 `spec_commit_sha`） | `PASS` | `TESTED` / `DST_CHECKED`；仅当同时具备 `TLA+`/`Quint` 零反例形式化证明与 DST 零违例实证（`dst_provenance`）时方可晋升 **`PROVEN`** |

交叉引用：[`12-testing-and-acceptance/README.md`](../../../12-testing-and-acceptance/README.md)（`DOC-TEST-000`）、[`12-testing-and-acceptance/invariant-coverage-matrix.md`](../../../12-testing-and-acceptance/invariant-coverage-matrix.md)（`DOC-TEST-002`）与 `13-engineering-decisions/layer-12-testing-and-acceptance-governance.md`。

静态文档一致性不等于运行时 Conformance。测试计划不证明测试已经通过。架构描述或事务边界的文档记录，也不能证明运行时已经实现该边界。

每条证据必须包括 Test ID/Version、Contract Revision/Commit、代码/流程版本、环境和依赖版本、确定性 Fixture/Seed、准确命令、预期结果、实际结果、日志/Trace/Artifact 引用、时间、审查者、适用时的 verification_kind，以及重跑结果。必须脱敏 Secret 和已遗忘内容。

对于 RT-01 至 RT-20，PASS 必须具有可独立复核的执行证据。默认的可执行测试证据应包含实际测试输出中的 `test result: ok.`，以及对应的命令、版本、环境和产物引用。若测试采用其他验证方式，证据必须符合其声明的 `verification_kind`，并提供等价的可复现结果和产物。计划中的测试、源码检查、文档一致性检查或未经验证的断言均不能判为 PASS。

## 2. 测试套件与 Owner

| 套件 | 负责 Owner | 必需协作方 |
|---|---|---|
| TC-01 领域身份和引用 | B | D/E/F/G |
| TC-02 Scope/身份/权限 | I | B/C/D/E/F/G/H |
| TC-03 Event Accepted/Idempotency | E | C/H/I/Storage |
| TC-04 Canonical Commit/Revision/Lifecycle | D | B/E/Storage |
| TC-05 Typed Cursor/Watermark | D 签发 CanonicalCommitCursor 和 ForgetFence；E 负责 Ingress/Publication；G 负责 Context；A 协调 | D/E/F/G/Storage |
| TC-06 Forget/Anti-resurrection | I | D/E/F/G/H/Storage |
| TC-07 Retrieval Freshness/Cache | F | D/E/I/G |
| TC-08 Context CAS/Reconciliation/Delivery | G | D/F/H/C/I |
| TC-09 Applied Final-request Attestation | H | C/G/I |
| TC-10 Provenance/Lifecycle/Temporal | B | D/E/F/I |
| TC-11 Adapter/Security Prompt Boundary | C | H/I/Agent Runtime |
| TC-12 Workload/Performance | Engineering | D/E/F/G/Storage |

如果必需契约或实现缺失，测试套件保持 BLOCKED。这是依赖状态，不是对缺席模块质量的负面评价。

## 3. 关键测试场景

### 领域和身份
- 新版本提交后，旧的不可变 Version Reference 仍能准确读取。
- 没有显式共享授权时，跨 Scope 引用必须拒绝。
- Fact/Claim 身份测试在 ADR 批准前保持 BLOCKED。
- Entity Merge/Split 保留旧引用和明确映射。
- 认证 Transport Identity 优先于任何 Payload 自报身份；身份不一致时必须拒绝。

### 接收与编译
- Event 和可恢复 Compile Intent 持久化前不得返回 Accepted Receipt。
- 重复投递必须幂等；相同 Key 对应不同 Payload Digest 时必须判为冲突。
- Worker 崩溃、Lease 过期、Retry、DLQ 和 Replay 不得产生重复 Canonical 效果。
- 模型不可用不得导致已接收 Event 丢失。

### Cursor、Forget 和防复活
- 不同命名空间的 Typed Cursor 不得比较或强制转换。
- D 是 CanonicalCommitCursor 和 ForgetFence 的唯一签发者。其他模块只能消费这些权威值，不得独立签发替代值。
- Watermark 只能推进已连续核算的前缀。索引水位属于派生进度，与 CanonicalCommitCursor 和 ForgetFenceGeneration 不同。
- Forget Fence 安装、Producer Admission、Dependency Registration 和最终 Publication 必须共享同一个权威线性化边界。
- 在线性化边界的每个崩溃点，都不得暴露已遗忘派生物。
- Index Rebuild 和 Cache Refill 不得使已抑制内容复活。
- Backup Restore 必须在恢复数据可查询之前执行 Forget Fence。

### Context 与 Adapter
- 并发 Context 编辑必须使用唯一权威版本序列。
- 过期 ChangeSet 必须拒绝或协调。
- Delivery 和 Applied 状态不得混淆。
- Tier 1 Applied 必须绑定实际提交的最终请求。
- 离线重连必须协调当前 ContextVersion、PermissionEpoch 和 ForgetFenceGeneration。
- Prompt Injection 内容必须在受管区域中保持为数据。

### 安全和运维
- 跨用户/Agent/Environment 查询不得返回受保护内容、数量或存在性信息。
- 权限撤销必须在排队/Lease 任务实际执行时生效。
- 未知/不支持的 Forget 目标，未经批准的例外不得算作成功。
- 性能结果必须声明硬件、语料、并发和百分位计算方法。

SQLite 写入契约使用唯一权威 `SqliteUnitOfWork`。它通过 `BEGIN IMMEDIATE` 获取写事务，将活动事务作为 `&mut ActiveWriteTx` 暴露，并且只有持有该活动事务的持有者才有权提交。正确性关键状态转换不得被不同模块的独立事务拆分到不同的提交边界。

Canonical Memory 以及由 D 签发的 Cursor/Fence 状态始终是权威数据。Index 和 Cache 都是派生数据，不得覆盖 Canonical 状态或削弱 Forget 抑制。

## 4. PASS 的证据标准

PASS 必须具备：
1. 准确的契约版本和 Owner 批准。
2. 可执行测试或可复现人工流程。
3. 已声明环境和确定性 Fixture。
4. 预期与实际结果。
5. 脱敏后的日志/Trace/Artifact。
6. 审查者和可重复运行证据。

对于 RT-01 至 RT-20，证据记录还必须标明适用的 `verification_kind`，并提供相应的实际执行结果。对于可执行测试，必须保留实际的 `test result: ok.` 输出，不能只报告退出码或绿色汇总。对于其他验证类型，必须保留其声明的等价证据。

设计审查、文档 Diff 或静态 Lint 通过，不能证明并发、崩溃恢复、安全或性能。中英文文档相互一致属于文档 Conformance，不属于运行时 Conformance。

## 5. 执行顺序

1. 解决阻塞性的领域/身份契约。
2. 实现唯一 SqliteUnitOfWork 事务边界、可靠接收、Canonical Commit、D 签发的 Cursor 和 Forget Fence，以及 Producer/Forget 共享线性化边界。
3. 集成 Index、Cache、Context 和 Adapter 证明，同时保持 Index 和 Cache 的派生数据属性。
4. 执行安全和防复活故障测试。
5. 正确性关键行为稳定后，再执行代表性性能/资源 Benchmark。

## 6. Layer-12 统一权威资产索引

随着 `12-testing-and-acceptance/` 注册入 `NORMATIVE_ROOTS` 与 `00-governance/document-scope-registry.yaml`，原先分散在四处的测试与验收资产纳入统一优先级层级（保留历史记录，不做删除）：

| 资产层级 | 仓库路径 | 权威定位与边界 |
|---|---|---|
| **L12-0 规范根目录索引（规范根）** | `12-testing-and-acceptance/README.md`（`DOC-TEST-000`）及镜像 `docs/{en,zh-CN}/12-testing-and-acceptance/README.md` | Layer-12 权威根总入口，统一整合全部 Layer-12 测试与验收资产。 |
| **L12-A 跨模块一致性指南（规范根）** | `12-testing-and-acceptance/cross-module-conformance-guide.md`（`DOC-TEST-001`）及镜像 `docs/{en,zh-CN}/12-testing-and-acceptance/cross-module-conformance-guide.md` | Layer-12 权威根入口，承载统一三轴裁决状态机、`AV-01..AV-06` 红线、`TC-01..TC-12` 套件、关键故障注入场景与 PASS 证据字段契约（本文档）。 |
| **L12-B 逐条不变量双向覆盖矩阵（规范根）** | `12-testing-and-acceptance/invariant-coverage-matrix.md`（`DOC-TEST-002`）及镜像 `docs/{en,zh-CN}/12-testing-and-acceptance/invariant-coverage-matrix.md` | Layer-12 权威根入口，承载 `I-01..I-24` ↔ `TC-01..TC-12` ↔ `RT-01..RT-20` 双向覆盖矩阵及未闭环项可证伪纯架构判据。 |
| **L12-C 治理总入口与三轴状态机** | `13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}`、`00-governance/schemas/verification-evidence-envelope.schema.yaml` | 工程决策记录与 `in-toto`/`SLSA` + `DSSE-v1` 证据信封 Schema，定义三轴裁决状态机与 `AV-01..AV-06`。 |
| **L12-D 实时 RT 实证台账与 Verdict v2** | `13-engineering-decisions/rt-evidence-ledger.{md,en.md}`、`scripts/ci/rt_verdict_v2.py`、`scripts/ci/schemas/rt_verdict_v2.schema.json`、`scripts/ci/rt_gates_provenance.py` | `RT-01..RT-20` 实时覆盖裁决、基线 SHA 与 fail-closed 三轴 CI 校验的唯一权威源（替代 `#4131` De-Rust 移除的 Rust 时代 `scripts/ci/rt_contract.json` 与 `scripts/ci/rt_gates.json`）。 |
| **L12-E 对抗测试场景清单** | `docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md` | 跨层故障注入与对抗场景清单（`Draft` / `Unverified`），作为 `DOC-TEST-001` 测试设计输入。 |
| **L12-F 历史存储验收工作记录** | `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md` | 历史存储验收工作记录（`work-record`），不构成规范批准或实时运行时 PASS 证明。 |

双向不变量追踪矩阵与对抗故障注入场景见 [`12-testing-and-acceptance/invariant-coverage-matrix.md`](../../../12-testing-and-acceptance/invariant-coverage-matrix.md)（`DOC-TEST-002`）与 [`docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md`](../../architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md)。
